"""Stufe 3c: Crawl-Links -> Studiengaenge zuordnen (Fuzzy auf Name/Abschluss in URL, Anker, Seitentitel). Ergebnis: kandidaten.csv (mehrere je Studiengang erlaubt)."""
import glob, os, re, sys, pandas as pd
from rapidfuzz import fuzz
R = pd.read_csv("data/01_rahmen/rahmen.csv", dtype=str); R = R[(R.gueltig_stichtag == "True") & R.umfang.isin(["kern", "erweitert"])]
_h = pd.read_csv("data/03_kandidaten/hochschul_domains.csv", dtype=str).dropna(subset=["domain"])
H = _h.groupby("domain").hochschule.apply(list).to_dict()
rows = []
for f in sorted(glob.glob("data/03_kandidaten/crawl/*.csv")):
    dom = os.path.basename(f)[:-4]
    c = pd.read_csv(f, dtype=str).fillna(""); c["text"] = (c.url + " " + c.anchor + " " + c.seitentitel).str.lower().str.replace(r"[_\-/.]", " ", regex=True)
    for _, s in R[R.hochschule.isin(H.get(dom, []))].iterrows():
        hs = s.hochschule
        name = re.sub(r"\(.*?\)", "", s.studiengang).lower().strip(); ab = re.sub(r"[^a-z]", "", s.abschluss.lower())
        sc = c.text.map(lambda t: fuzz.partial_token_set_ratio(name, t))
        m = c[sc >= 90].copy(); m["score"] = sc[sc >= 90]
        for _, k in m.iterrows():
            rows.append(dict(elias_id=s.elias_id, hochschule=hs, studiengang=s.studiengang, abschluss=s.abschluss, url=k.url, typ=k.typ, anchor=k.anchor,
                             quelle_seite=k.quelle_seite, score=k.score, abschluss_im_text=bool(re.search(r"\b(b\.?\s?eng|b\.?\s?sc|m\.?\s?eng|m\.?\s?sc|bachelor|master)\b", k.text)) and ab[:1] in k.text, abrufdatum=k.abrufdatum))
K = pd.DataFrame(rows); K.to_csv("data/03_kandidaten/kandidaten.csv", index=False, encoding="utf-8-sig")
tot = R[R.hochschule.isin([x for f in glob.glob("data/03_kandidaten/crawl/*.csv") for x in H.get(os.path.basename(f)[:-4], [])])]
hit = K.elias_id.nunique() if len(K) else 0
print(f"Pilot-Studiengaenge (kern/erweitert, gueltig): {len(tot)} | mit >=1 Kandidat: {hit} ({hit/len(tot):.0%}) | Kandidaten gesamt: {len(K)}")
g = tot.assign(hit=tot.elias_id.isin(K.elias_id)).groupby("hochschule").hit.agg(["sum", "count"]); print(g.to_string())
print("\nStichprobe (12):"); print(K.sample(12, random_state=4)[["studiengang", "abschluss", "typ", "anchor", "url"]].to_string(index=False, max_colwidth=48))
