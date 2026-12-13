"""Stufe 5c: Ampel je Studiengang (Kriterien siehe METHOD.md): Kriterien 1-7, Alter mit Quellenangabe. Eingaben: llm_pruefung.jsonl, merkmale_dateien.csv, downloads.csv, rahmen.csv.
Ausgabe: data/05_pruefung/pruefung_paare.csv (Dokument x Studiengang) und pruefung.csv (bestes Dokument je Studiengang + Ampel)."""
import json, re, pandas as pd
from urllib.parse import urlparse
reg = lambda h: ".".join(h.lower().split(".")[-2:])
R = pd.read_csv("data/01_rahmen/rahmen.csv", dtype=str); R = R[(R.gueltig_stichtag == "True") & R.umfang.isin(["kern", "erweitert"])].set_index("elias_id")
Hd = pd.read_csv("data/03_kandidaten/hochschul_domains.csv", dtype=str).dropna(subset=["domain"]).set_index("hochschule").domain.to_dict()
L = pd.read_csv("data/04_pdf/downloads.csv", dtype=str).fillna(""); L = L[L.file != ""].drop_duplicates("file").set_index("file")
M = pd.read_csv("data/05_pruefung/merkmale_dateien.csv", dtype=str).fillna("").set_index("file")
J = pd.DataFrame([json.loads(l) for l in open("data/05_pruefung/llm_pruefung.jsonl", encoding="utf-8")]); J = J[J.get("fehler", pd.Series(index=J.index, dtype=str)).isna()] if "fehler" in J else J
TXT = lambda f: open(f"data/05_pruefung/text/{f.rsplit('.',1)[0]}.txt", encoding="utf-8").read()[:6000] if __import__("os").path.exists(f"data/05_pruefung/text/{f.rsplit('.',1)[0]}.txt") else ""
def ebene(t):  # Abschlussebene aus Text/URL: 'B', 'M', 'beide', ''
    t = t.lower().replace(".", "").replace(" ", ""); b = bool(re.search(r"beng|bsc|ba|bachelor|bsc|-bsc|bauing_ba|_ba_|_ba\.|bachelorstudiengang", t)); m = bool(re.search(r"meng|msc|mba|master|-msc|_ma_|_ma\.|masterstudiengang", t))
    return "beide" if b and m else "B" if b else "M" if m else ""
def abschluss_regel(ab, url, txt):
    ziel = "B" if re.search(r"b\.?\s?(eng|sc|a)|bachelor", ab, re.I) else "M" if re.search(r"m\.?\s?(eng|sc|a|ba)|master|mba|llm", ab, re.I) else ""
    e_url = ebene(url); e_txt = ebene(txt[:3000])
    for e in (e_url, e_txt):
        if e == ziel and ziel: return "ja"
        if e in ("B", "M") and ziel and e != ziel: return "nein"
    return "unklar"
def jahr(*txts):
    ys = [int(y) for t in txts for y in re.findall(r"(?<!\d)(20[12]\d)(?!\d)", str(t))]; return max(ys) if ys else None
rows = []
for r in J.itertuples():
    if r.elias_id not in R.index or r.file not in L.index: continue
    s = R.loc[r.elias_id]; l = L.loc[r.file]; m = M.loc[r.file] if r.file in M.index else {}
    host = urlparse(l.final_url or l.url).netloc; dom = Hd.get(s.hochschule, "")
    k1 = bool(dom) and (reg(host) == reg(dom) or reg(urlparse(l.url).netloc) == reg(dom))
    k2 = r.dokumenttyp in ("modulhandbuch", "modulkatalog_ausschnitt"); k3 = r.studiengang_passt; k4_llm = r.abschluss_passt; k4_reg = abschluss_regel(s.abschluss, l.url, TXT(r.file))
    k4 = k4_reg if k4_reg != "unklar" else (k4_llm if k4_llm == "ja" else "unklar")  # Regel hat Vorrang; LLM nur bestaetigend
    quellen = [("LLM-Stand", r.stand_text), ("PO", r.po_version), ("Regex", m.get("stand_treffer", "") if isinstance(m, pd.Series) else ""), ("PDF-Erstellung", l.pdf_creation), ("Last-Modified", l.last_modified)]
    quelle, y = "", None
    for q, t in quellen:
        y = jahr(t)
        if y: quelle = q; break
    k5 = bool(jahr(r.stand_text, r.po_version, m.get("stand_treffer", "") if isinstance(m, pd.Series) else ""))
    rows.append(dict(elias_id=r.elias_id, file=r.file, url=l.url, hochschule=s.hochschule, studiengang=s.studiengang, abschluss=s.abschluss, umfang=s.umfang, dokumenttyp=r.dokumenttyp,
                     k1_domain=k1, k2_typ=k2, k3_studiengang=k3, k4_abschluss=k4, k4_llm=k4_llm, k4_regel=k4_reg, kw_pro_seite=(m.get('kw_pro_seite','') if isinstance(m, pd.Series) else ''), k5_stand=k5, stand_text=r.stand_text, po_version=r.po_version, stand_jahr=y, alter_quelle=quelle,
                     modulbeschr=r.enthaelt_modulbeschreibungen, mehrere=r.mehrere_studiengaenge, seiten=m.get("seiten", "") if isinstance(m, pd.Series) else "", sha256=l.sha256))
P = pd.DataFrame(rows)
P["gut"] = P.k2_typ & P.k3_studiengang.isin(["ja", "teilweise"]) & P.k4_abschluss.isin(["ja", "unklar"])
P["rang"] = P.gut * 100 + P.k1_domain * 10 + (P.k3_studiengang == "ja") * 5 + (P.modulbeschr == "ja") * 4 + P.k5_stand * 3 + P.stand_jahr.fillna(0).astype(float) / 10000
P.to_csv("data/05_pruefung/pruefung_paare.csv", index=False, encoding="utf-8-sig")
out = []
for eid, s in R.iterrows():
    g = P[P.elias_id == eid].sort_values("rang", ascending=False)
    if g.empty: out.append(dict(elias_id=eid, hochschule=s.hochschule, studiengang=s.studiengang, abschluss=s.abschluss, umfang=s.umfang, ampel="rot", grund="kein Dokument gefunden/geprueft")); continue
    b = g.iloc[0]; konk = g[(g.gut) & (g.file != b.file) & g.dokumenttyp.isin(["modulhandbuch", "modulkatalog_ausschnitt"])]
    k6 = konk.empty or all((b.stand_jahr or 0) >= (y or 0) for y in konk.stand_jahr)
    eindeutig = konk.empty or konk.sha256.nunique() == 0
    if not b.gut: amp, grund = "rot", f"Typ/Studiengang unsicher ({b.dokumenttyp}, Studiengang {b.k3_studiengang}, Abschluss {b.k4_abschluss})"
    elif b.k1_domain and b.k3_studiengang == "ja" and b.k4_abschluss == "ja" and b.k5_stand and k6 and konk.empty and b.dokumenttyp == "modulhandbuch": amp, grund = "gruen", "Kriterien 1-6 erfuellt, eindeutiger Kandidat"
    else:
        gr = [x for x, c in (("Stand unklar", not b.k5_stand), ("mehrere Versionen", not konk.empty), ("Domain", not b.k1_domain), ("Studiengang nur teilweise", b.k3_studiengang != "ja"), ("Abschluss unklar", b.k4_abschluss != "ja"), ("Katalogseite statt Handbuch", b.dokumenttyp != "modulhandbuch"), ("neuere Version moeglich", not k6)) if c]
        amp, grund = "gelb", ", ".join(gr)
    out.append(dict(elias_id=eid, hochschule=s.hochschule, studiengang=s.studiengang, abschluss=s.abschluss, umfang=s.umfang, ampel=amp, grund=grund, bestes_dokument=b.file, url=b.url, dokumenttyp=b.dokumenttyp,
                    stand_jahr=b.stand_jahr, alter_quelle=b.alter_quelle, stand_text=b.stand_text, po_version=b.po_version, seiten=b.seiten, modulbeschreibungen=b.modulbeschr, kandidaten_anzahl=len(g), k7_vollstaendigkeit="offen"))
O = pd.DataFrame(out); O.to_csv("data/05_pruefung/pruefung.csv", index=False, encoding="utf-8-sig")
print("Studiengaenge:", len(O)); print(O.ampel.value_counts().to_string()); print(O.groupby(["umfang", "ampel"]).size().unstack(fill_value=0).to_string())
print("\nGruende (Top 8):"); print(O.grund.value_counts().head(8).to_string())
