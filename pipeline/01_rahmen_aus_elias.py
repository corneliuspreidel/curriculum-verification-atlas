"""Stufe 1: rahmen_entwurf.csv aus ELIAS-Export. Breit erfassen, mit Kennzeichen (umfang, lehramt, weiterbildend, form).
Stufen: kern > erweitert > angrenzend (eindeutig per Name/Hauptfeld); 'unklar' = nur Nebenfeld-Treffer -> lokales LLM."""
import re, hashlib, pandas as pd
SRC = "data/01_rahmen/akkreditiertestudiengange.csv"; STICHTAG = pd.Timestamp("2026-10-01")
df = pd.read_csv(SRC, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False, na_values=[""])
for c in ["Akkreditiert ab", "Akkreditiert bis"]: df[c] = pd.to_datetime(df[c], errors="coerce")
sha = hashlib.sha256(open(SRC, "rb").read()).hexdigest()
KERN = re.compile(r"bauingenieur|bau- und umweltingenieur|civil|konstruktiver ingenieurbau|bauwesen|ingenieurbau|baukonstruktion|tragwerk|structural", re.I)
ERW = re.compile(r"umweltingenieur|umwelt.?ingenieur|wirtschaftsingenieur\w*[ /-]*(bau|immobil|infrastr)|baumanagement|bau-?projektmanagement|baubetrieb|bauwirtschaft|infrastruktur|verkehrsingenieur|verkehrswesen|bauen im bestand|holzbau|holzingenieur|bautechnik|construction|baulogistik|baustoff|geotechnik|wasserbau|wasserwirtschaft|siedlungswasser|building information|\bBIM\b|baurecht|bauphysik|stahlbau|massivbau|brückenbau|tiefbau|hochbau|baudenkmal|denkmalpflege|nachhaltiges bauen|sustainable building", re.I)
ANG = re.compile(r"geod[aä]sie|geoinformatik|geomatik|vermessung|gebäudetechnik|gebäudeausrüstung|energie.{0,12}gebäude|immobilien|facility|raumplanung|stadtplanung|urban|baukultur|\bTGA\b", re.I)
def stufe(r):
    name, felder = str(r["Studiengangbezeichnung"] if pd.notna(r["Studiengangbezeichnung"]) else ""), str(r["Studienfelder"] if pd.notna(r["Studienfelder"]) else "")
    haupt = felder.split(",")[0]; alle = name + " | " + felder
    for lab, rx in (("kern", KERN), ("erweitert", ERW), ("angrenzend", ANG)):
        if rx.search(name) or rx.search(haupt): return lab, "name/hauptfeld"
    for lab, rx in (("kern", KERN), ("erweitert", ERW), ("angrenzend", ANG)):
        if rx.search(alle): return "unklar", "nebenfeld"
    return "", ""
df[["umfang", "treffer_art"]] = df.apply(lambda r: pd.Series(stufe(r)), axis=1)
b = df[df.umfang != ""].copy()
b = b.sort_values("Akkreditiert bis").groupby("Studiengangs-ID (Stammdaten)").tail(1)
b["gueltig_stichtag"] = b["Akkreditiert bis"] >= STICHTAG
txt = (b.Studiengangbezeichnung.fillna("") + " " + b.Studienfelder.fillna("") + " " + b.Lehramtstyp.fillna("") + " " + b.Studienbereiche.fillna(""))
b["lehramt"] = txt.str.contains("lehramt", case=False) | b.Lehramtstyp.notna()
b["weiterbildend"] = b.Abschlussbezeichnung.fillna("").str.contains(r"MBA|LL\.M|M\.B\.E|MBE|MPM|weiterbild", case=False) | b.Mastertyp.fillna("").str.contains("weiterbild", case=False)
b["form"] = b.Studienformen.fillna("").apply(lambda s: ",".join(k for k, w in (("dual", "Dual"), ("berufsbegleitend", "Berufsbegleitend"), ("fern", "Fern")) if w in s))
b["teilstudiengang"] = b.Studiengangart.eq("Teilstudiengang")
print("Studiengaenge gesamt:", len(b), "| gueltig am 01.10.2026:", b.gueltig_stichtag.sum())
a = b[b.gueltig_stichtag]
print(a.groupby(["umfang", "treffer_art"]).size().to_string())
print("lehramt:", a.lehramt.sum(), "| weiterbildend:", a.weiterbildend.sum(), "| dual/bb/fern:", (a.form != "").sum(), "| Hochschulen:", a.Hochschule.nunique())
out = b.rename(columns={"Studiengangbezeichnung": "studiengang", "Hochschule": "hochschule", "Abschlussbezeichnung": "abschluss", "Abschlussgrad": "abschlussgrad", "Akkreditiert bis": "akkreditiert_bis", "Akkreditiert ab": "akkreditiert_ab", "Studienformen": "studienformen", "Standorte": "standorte", "Studiengangs-ID (Stammdaten)": "elias_id"})
out["quelle"] = "ELIAS-Export"; out["quelle_sha256"] = sha; out["abrufdatum"] = "2026-10-25"
cols = ["elias_id", "hochschule", "studiengang", "abschluss", "abschlussgrad", "umfang", "treffer_art", "lehramt", "weiterbildend", "form", "teilstudiengang", "studienformen", "standorte", "Studienfelder", "akkreditiert_ab", "akkreditiert_bis", "gueltig_stichtag", "quelle", "quelle_sha256", "abrufdatum"]
out[cols].sort_values(["hochschule", "studiengang"]).to_csv("data/01_rahmen/rahmen_entwurf.csv", index=False, encoding="utf-8-sig")
print("\nStichprobe 'unklar' (10):"); print(a[a.umfang == "unklar"].sample(10, random_state=3)[["Hochschule", "Studiengangbezeichnung", "Studienfelder"]].to_string(index=False, max_colwidth=40))
