"""Stufe 9c: Analysedatensatz zusammenstellen -> data/09_analyse/ (Tabellen als CSV, UTF-8 mit BOM, Trennzeichen Komma) + data_manifest.json.
Beliebig oft wiederholbar (Zwischenstaende moeglich: es werden die bis dahin vorhandenen Extraktions-/Anreicherungs-/Kodierungsergebnisse verwendet).
Aufruf: python scripts/09c_datensatz.py"""
import datetime, glob, json, os, re, shutil
import pandas as pd

OUT = "data/09_analyse"; os.makedirs(OUT, exist_ok=True)
rd = lambda p, **k: pd.read_csv(p, dtype=str, **k).fillna("")
R = rd("data/01_rahmen/rahmen.csv"); P = rd("data/05_pruefung/pruefung.csv"); D = rd("data/04_pdf/downloads.csv"); PP = rd("data/05_pruefung/pruefung_paare.csv")
M = rd("data/05_pruefung/merkmale_dateien.csv") if os.path.exists("data/05_pruefung/merkmale_dateien.csv") else pd.DataFrame()
HD = rd("data/03_kandidaten/hochschul_domains.csv")

# ---------- Hochschulen ----------
def typ(h):
    if re.search(r"Universität|RWTH|Karlsruher Institut", h) and not re.search(r"University of Applied|Fachhochschule", h): return "Universität"
    if re.search(r"Fachhochschule|Hochschule|University of Applied|Technische Hochschule|\bTH\b|\bHAW\b|\bFH\b", h, re.I): return "Hochschule/HAW"
    return "sonstige"
HS = HD[["hochschule", "domain"]].drop_duplicates("hochschule").copy(); HS["hochschultyp_regel"] = HS.hochschule.map(typ)
if os.path.exists(f"{OUT}/hochschulen_meta.csv"):   # optionale Anreicherung (Bundesland), erzeugt von 09d_hochschule_meta.py
    HM = rd(f"{OUT}/hochschulen_meta.csv"); HS = HS.merge(HM[["hochschule", "bundesland"]], on="hochschule", how="left").fillna("")
else: HS["bundesland"] = ""
HS.to_csv(f"{OUT}/hochschulen.csv", index=False, encoding="utf-8-sig")

# ---------- Module (aus Extraktions-JSON) ----------
KI = re.compile(r"\bKI\b|künstliche[nr]? intelligenz|machine learning|maschinelle[sn]? lernen|deep learning|neuronale[ns]? netz|generative[rn]? KI|large language|\bLLM\b|ChatGPT|data science", re.I)
BIM = re.compile(r"\bBIM\b|building information|\bIFC\b|Revit|Archicad|digitale[rs]? zwilling|digital twin", re.I)
DIG = re.compile(r"digital|\bCAD\b|software|programmier|python|matlab|\bFEM\b|Finite[- ]Elemente|simulation|datenanalyse|algorithm", re.I)
PLAUS = re.compile(r"plausibil|überschlag|überschläg|kontrollrechnung|gegenrechnung|verifi|validier|gegenprobe|qualitätssicherung|\bprüfen\b|überprüf", re.I)
rows = []; docs = {}
for f in sorted(glob.glob("data/07_module/*-*.json")):
    try: J = json.load(open(f, encoding="utf-8"))
    except Exception: continue
    meta = J["meta"]; eid = meta["elias_id"]; docs[meta["datei"]] = meta
    for k, m in enumerate(J["module"]):
        le, ih, nm = (m.get("lernergebnisse") or ""), (m.get("inhalte") or ""), (m.get("modulname") or ""); txt = " ".join([nm, le, ih])
        rows.append(dict(modul_id=f"{eid[:8]}-{k:03d}", elias_id=eid, dokument=meta["datei"], elias_ids_alle=meta.get("elias_ids_alle", eid), laufnr=k, modulname=nm, modulnummer=m.get("modulnummer", ""),
                         ects=m.get("ects", ""), pflicht_wahl=m.get("pflicht_wahl", ""), semester=m.get("semester", ""), lehrform_roh=m.get("lehrform", ""), pruefungsform_roh=m.get("pruefungsform", ""),
                         sws=m.get("sws", ""), sprache=m.get("sprache", ""), arbeitsaufwand=m.get("arbeitsaufwand", ""), seite=m.get("seite", ""), abgeschnitten=m.get("abgeschnitten", ""),
                         lernergebnisse=le, inhalte=ih, hat_lernergebnisse=bool(le.strip()), verbatim_score_le=m.get("verbatim_score", ""), verbatim_score_inhalte=m.get("verbatim_score_inhalte", ""),
                         schema=meta.get("schema", "v2"),
                         regex_ki=bool(KI.search(txt)), regex_bim=bool(BIM.search(txt)), regex_digital=bool(DIG.search(txt)), regex_plausibilisieren=bool(PLAUS.search(le)),
                         nebeneintrag=(not le.strip()) and m.get("pflicht_wahl", "") == "unklar"))
MO = pd.DataFrame(rows)
ENR = f"{OUT}/anreicherung.jsonl"
if os.path.exists(ENR) and not MO.empty:
    E = pd.DataFrame([json.loads(l) for l in open(ENR, encoding="utf-8")]).drop_duplicates("modul_id", keep="last")
    E = E[[c for c in E.columns if c != "fehler"]] if "fehler" in E else E
    for c in ("lehrform_kat", "pruefung_kat"):
        if c in E: E[c] = E[c].map(lambda v: ";".join(dict.fromkeys(v)) if isinstance(v, list) else "")
    E = E.rename(columns={"modell": "anreicherung_modell"}); MO = MO.merge(E, on="modul_id", how="left")
MO.to_csv(f"{OUT}/module.csv", index=False, encoding="utf-8-sig")

# ---------- Einheiten (+ LLM-Vorkodierung) ----------
import importlib.util
spec = importlib.util.spec_from_file_location("einh", "scripts/08a_einheiten.py"); einh = importlib.util.module_from_spec(spec); spec.loader.exec_module(einh)
U = pd.DataFrame(einh.units())
if not U.empty:
    U["nr"] = U.einheit_id.str[-2:].astype(int)
    KOD = f"{OUT}/kodierung_llm.jsonl"; K = []
    if os.path.exists(KOD):
        for l in open(KOD, encoding="utf-8"):
            j = json.loads(l)
            for s in j.get("saetze", []):
                if "nr" in s: K.append(dict(modul_id=j["modul_id"], nr=s["nr"], kod_phase_haupt=s.get("phase_haupt"), kod_phasen=";".join(map(str, [] if s.get("phase_haupt") == 0 else s.get("phasen", []))), kod_niveau=s.get("niveau"),
                                            kod_niveau_implizit=s.get("niveau_implizit"), kod_bezugsobjekt=s.get("bezugsobjekt"), kod_ki_nennung=s.get("ki_nennung"), kod_ki_rolle=s.get("ki_rolle"),
                                            kod_rand_merkmale=";".join(s.get("rand_merkmale", []) or []), kod_stichwort=s.get("stichwort"), kod_modell=j.get("modell"), kod_status="maschinell, nicht validiert"))
    if K: U = U.merge(pd.DataFrame(K).drop_duplicates(["modul_id", "nr"], keep="last"), on=["modul_id", "nr"], how="left")
    U = U.drop(columns=[c for c in ("lehrform", "pruefungsform", "ects", "pflicht_wahl", "modulname", "modulnummer", "hochschule", "studiengang", "abschluss") if c in U], errors="ignore").rename(columns={"seite": "seite_modul"})

# ---------- Lexikon-Marker (deterministisch, unabhaengig vom LLM; Triangulation) ----------
LEX = dict(
    lex_p1_klaeren=r"anforderung|randbedingung|zielkonflikt|aufgabenstellung|anforderungsstand|rahmenbedingung|zielsetzung|bedarf|auftraggeber|lastenheft|pflichtenheft|projektdefinition",
    lex_p2_erarbeiten=r"entwerf|berechn|bemess|konstru|modellier|plan|erstell|dimensionier|nachweis|entwickel|ermittel",
    lex_p3_gegenpruefen=r"plausib|überschlag|überschläg|kontroll|gegenprobe|gegenrechn|verifi|validier|qualitätssicher|überprüf|nachprüf|vergleichsrechn|unabhängig",
    lex_p4_beurteilen=r"beurteil|bewert|interpretier|abwäg|einordn|reflektier|kritisch|unsicherheit|eignung",
    lex_p5_entscheiden=r"entscheid|freigab|dokumentier|verantwort|empfehlung|zuständig|genehmig",
    lex_formalisieren=r"formalisier|regelbasiert|regelprüf|prüfkette|pseudocode|automatisiert[e]? prüf|modellprüf|model checking|IDS",
)
LEXC = {k: re.compile(v, re.I) for k, v in LEX.items()}
if not U.empty:
    for k, rx in LEXC.items(): U[k] = U.satz.map(lambda t: bool(rx.search(t)))
    U["lex_ki"] = U.satz.map(lambda t: bool(KI.search(t)))
    for k, rx in LEXC.items(): U[k] = U[k].astype(bool)
if not MO.empty:
    MO["regex_plausibilisieren_inhalte"] = MO.inhalte.map(lambda t: bool(PLAUS.search(t or "")))
    MO["regex_formalisieren"] = (MO.lernergebnisse.fillna("") + " " + MO.inhalte.fillna("")).map(lambda t: bool(LEXC["lex_formalisieren"].search(t)))
    MO.to_csv(f"{OUT}/module.csv", index=False, encoding="utf-8-sig")
U.to_csv(f"{OUT}/einheiten.csv", index=False, encoding="utf-8-sig")

# ---------- Dokumente ----------
DD = D[D.file != ""].drop_duplicates("file").set_index("file")
dok = []
for fn, g in DD.iterrows():
    mt = M[M.file == fn].iloc[0].to_dict() if len(M) and (M.file == fn).any() else {}
    dok.append(dict(dokument=fn, sha256=g.sha256, url=g.url, final_url=g.final_url, abrufdatum=g.abrufdatum, last_modified=g.last_modified, pdf_creation=g.pdf_creation, pdf_mod=g.pdf_mod,
                    pdf_title=g.pdf_title, seiten=g.pages, content_type=g.content_type, bytes=g.bytes,
                    extrahiert=fn in docs, extraktion_modell=docs.get(fn, {}).get("modell", ""), extraktion_datum=docs.get(fn, {}).get("datum", ""), extraktion_schema=docs.get(fn, {}).get("schema", ""),
                    seiten_verarbeitet=len(docs.get(fn, {}).get("seiten_relevant_liste", [])) if fn in docs else "", kw_pro_seite=mt.get("kw_pro_seite", "")))
pd.DataFrame(dok).to_csv(f"{OUT}/dokumente.csv", index=False, encoding="utf-8-sig")

# ---------- Studiengang-Dokument-Zuordnung (lang) ----------
ZP = PP[["elias_id", "file", "dokumenttyp", "k1_domain", "k2_typ", "k3_studiengang", "k4_abschluss", "k4_llm", "k4_regel", "k5_stand", "stand_text", "po_version", "stand_jahr", "alter_quelle", "modulbeschr", "mehrere", "rang"]].rename(columns={"file": "dokument", "dokumenttyp": "dokumenttyp_llm"})
ZP["ist_bestes_dokument"] = ZP.apply(lambda r: P.set_index("elias_id").bestes_dokument.get(r.elias_id, "") == r.dokument, axis=1)
ZP["extrahiert"] = ZP.dokument.isin(docs.keys())
ZP.to_csv(f"{OUT}/studiengang_dokument.csv", index=False, encoding="utf-8-sig")

# ---------- Studiengaenge ----------
S = R[R.gueltig_stichtag.isin(["True"]) & R.umfang.isin(["kern", "erweitert"])].copy()
S["abschlussebene"] = S.abschluss.map(lambda a: "Bachelor" if re.search(r"^B\.|Bachelor", a) else ("Master" if re.search(r"^M\.|Master|MBA|LL\.M", a) else ("Diplom" if re.search(r"Dip", a) else "sonstige")))
S = S.merge(HS[["hochschule", "hochschultyp_regel", "bundesland", "domain"]], on="hochschule", how="left").fillna("")
S = S.merge(P[["elias_id", "ampel", "grund", "bestes_dokument", "url", "dokumenttyp", "stand_jahr", "alter_quelle", "stand_text", "po_version", "seiten", "modulbeschreibungen", "kandidaten_anzahl", "k7_vollstaendigkeit"]].rename(columns={"url": "dokument_url", "dokumenttyp": "dokumenttyp_llm", "seiten": "dokument_seiten"}), on="elias_id", how="left").fillna("")
if not MO.empty:
    agg = MO[~MO.nebeneintrag].groupby("elias_id").agg(module_n=("modul_id", "size"), module_mit_le_n=("hat_lernergebnisse", "sum")).reset_index()
    alle = []
    for _, r in MO.drop_duplicates("dokument").iterrows():
        for e in str(r.elias_ids_alle).split(";"): alle.append((e, r.dokument, r.elias_id))
    A = pd.DataFrame(alle, columns=["elias_id", "dokument_extrahiert", "haupt_elias_id"])
    cnt = MO[~MO.nebeneintrag].groupby("dokument").agg(module_n=("modul_id", "size"), module_mit_le_n=("hat_lernergebnisse", "sum")).reset_index().rename(columns={"dokument": "dokument_extrahiert"})
    A = A.merge(cnt, on="dokument_extrahiert", how="left"); S = S.merge(A, on="elias_id", how="left")
else:
    for c in ("dokument_extrahiert", "haupt_elias_id", "module_n", "module_mit_le_n"): S[c] = ""
S = S.fillna("")
def status(r):
    if r.dokument_extrahiert: return "extrahiert"
    if r.ampel in ("gruen", "gelb") and str(r.bestes_dokument).endswith(".html"): return "nur_html_nicht_extrahiert"
    if r.ampel in ("gruen", "gelb"): return "noch_nicht_extrahiert"
    return "kein_belastbares_dokument" if r.ampel == "rot" else "unbekannt"
S["extraktion_status"] = S.apply(status, axis=1)
cols = [c for c in S.columns if c not in ("gueltig_stichtag", "quelle", "abrufdatum", "treffer_art", "_merge")]
S[cols].to_csv(f"{OUT}/studiengaenge.csv", index=False, encoding="utf-8-sig")

# ---------- Vorstudie (2020-24), tidy ----------
try:
    V = pd.read_excel(glob.glob("data/00_db/*.xlsx")[0], sheet_name="Ergebnisse_Analysieren", header=None).iloc[5:]
    names = {0: "land", 1: "plz", 2: "ort", 3: "hochschule", 4: "abschluss", 5: "studiengang", 6: "modulname", 7: "pflicht_wahl", 9: "stunden", 10: "ects", 48: "studiengang_kategorie"}
    for i in range(8): names[12 + i] = f"pruefungsform_{i+1}"
    for i in range(5): names[21 + i] = f"lehrform_{i+1}"
    for i in range(4): names[27 + i] = f"inhalt_{i+1}"
    for i in range(10): names[32 + i] = f"programm_{i+1}"
    for i in range(3): names[43 + i] = f"schlagwort_{i+1}"
    V = V[list(names)].rename(columns=names); V = V[V.modulname.notna()].copy()
    for c in ("land", "plz", "ort", "hochschule", "abschluss", "studiengang", "studiengang_kategorie"): V[c] = V[c].ffill()
    V.astype(str).replace("nan", "").to_csv(f"{OUT}/vorstudie_module_2020_24.csv", index=False, encoding="utf-8-sig")
except Exception as e: print("Vorstudie nicht verarbeitet:", e)

# ---------- Soll-Profile ----------
pd.DataFrame([dict(abschlussebene=a, phase=p, phase_name=n, soll_niveau=v) for a, vals in (("Bachelor", (2, 2, 1, 1, 1)), ("Master", (3, 3, 3, 2, 2)))
              for (p, n), v in zip(((1, "Aufgabe klaeren"), (2, "Ergebnis erarbeiten"), (3, "Gegenpruefen"), (4, "Beurteilen"), (5, "Entscheiden, dokumentieren")), vals)]).assign(
    quelle="Zielprofile, siehe codebook/README.md").to_csv(f"{OUT}/soll_profile.csv", index=False, encoding="utf-8-sig")

# ---------- Validierungsergebnisse (Kopien) ----------
os.makedirs(f"{OUT}/validierung", exist_ok=True)
for src in ("data/06_review/review_ergebnis.csv", "data/06_review/review_stichprobe_ergebnis.csv", "data/07_module/extraktion_pruefung_ergebnis.csv"):
    if os.path.exists(src): shutil.copy(src, f"{OUT}/validierung/{os.path.basename(src)}")

man = dict(erstellt=datetime.datetime.now().isoformat(timespec="seconds"), studiengaenge=len(S), studiengaenge_extrahiert=int((S.extraktion_status == "extrahiert").sum()), dokumente=len(dok), dokumente_extrahiert=len(docs),
           module=len(MO), module_mit_lernergebnissen=int(MO.hat_lernergebnisse.sum()) if len(MO) else 0, module_angereichert=int(MO.fachgebiet.notna().sum()) if "fachgebiet" in MO else 0,
           einheiten=len(U), einheiten_kodiert_llm=int(U.kod_phase_haupt.notna().sum()) if "kod_phase_haupt" in U else 0)
json.dump(man, open(f"{OUT}/data_manifest.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False); print(json.dumps(man, ensure_ascii=False))
