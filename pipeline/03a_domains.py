"""Stufe 3a: offizielle Hochschul-Webseiten aus Wikidata (SPARQL, offene Daten) -> data/03_kandidaten/hochschul_domains.csv"""
import re, requests, pandas as pd
from urllib.parse import urlparse
from rapidfuzz import fuzz
UA = "curriculum-verification-atlas/1.0 (academic research crawler; contact via project repository)"
Q = """SELECT ?item ?label ?url WHERE { ?item wdt:P31/wdt:P279* wd:Q3918; wdt:P17 wd:Q183; wdt:P856 ?url.
 ?item rdfs:label ?label. FILTER(LANG(?label)="de") }"""
r = requests.get("https://query.wikidata.org/sparql", params={"query": Q, "format": "json"}, headers={"User-Agent": UA}, timeout=120)
r.raise_for_status()
w = pd.DataFrame([{"label": b["label"]["value"], "url": b["url"]["value"]} for b in r.json()["results"]["bindings"]]).drop_duplicates("label")
print("Wikidata-Hochschulen DE:", len(w))
R = pd.read_csv("data/01_rahmen/rahmen.csv", dtype=str)
hs = R[R.gueltig_stichtag == "True"].groupby("hochschule").size().reset_index(name="n")
def best(h):
    s = w.label.map(lambda x: fuzz.token_set_ratio(x, h)); i = s.idxmax(); return pd.Series([w.label[i], w.url[i], s[i]])
hs[["wd_label", "url", "score"]] = hs.hochschule.apply(best)
hs["domain"] = hs.url.map(lambda u: urlparse(u).netloc.lower().removeprefix("www."))
hs.to_csv("data/03_kandidaten/hochschul_domains.csv", index=False, encoding="utf-8-sig")
print("Hochschulen im Rahmen (gueltig):", len(hs), "| Score>=90:", (hs.score >= 90).sum(), "| 80-89:", hs.score.between(80, 89.9).sum(), "| <80:", (hs.score < 80).sum())
print(hs[hs.score < 90].sort_values("score")[["hochschule", "wd_label", "score"]].head(14).to_string(index=False, max_colwidth=45))
