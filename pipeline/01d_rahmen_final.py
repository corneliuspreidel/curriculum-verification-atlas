"""Fuehrt LLM-Einstufung (Qwen+Gemma) in rahmen.csv zusammen. Uneinig -> inklusivere Stufe + Flag. Nichts wird geloescht."""
import pandas as pd
vg = pd.read_csv("data/01_rahmen/llm_vergleich.csv", dtype=str, index_col=0)
ORD = {"kern": 0, "erweitert": 1, "angrenzend": 2, "raus": 3}
d = pd.read_csv("data/01_rahmen/rahmen_entwurf.csv", dtype=str)
def pick(i):
    if i not in vg.index: return None, None
    a, b = vg.loc[i, "qwen"], vg.loc[i, "gemma"]
    return (a if ORD[a] <= ORD[b] else b), a != b
res = d.elias_id.apply(pick)
m = d.umfang == "unklar"
d.loc[m, "umfang_quelle"] = "llm"; d.loc[~m, "umfang_quelle"] = "regel"
d.loc[m, "llm_uneinig"] = [str(res[i][1]) for i in d[m].index]
d.loc[m, "umfang"] = [res[i][0] or "unklar" for i in d[m].index]
d["gueltig_stichtag"] = d.gueltig_stichtag.astype(str)
d.to_csv("data/01_rahmen/rahmen.csv", index=False, encoding="utf-8-sig")
g = d[d.gueltig_stichtag == "True"]
print("rahmen.csv:", len(d), "Studiengaenge | gueltig am 01.10.2026:", len(g))
print(g.umfang.value_counts().to_string()); print("llm_uneinig (gueltig):", (g.llm_uneinig == "True").sum())
print("Hochschulen (gueltig, ohne raus):", g[g.umfang != "raus"].hochschule.nunique())
