"""Stufe 8a: Kodiereinheiten (ein Lernergebnissatz bzw. Spiegelstrich-Punkt) aus den extrahierten Modulen erzeugen -> data/08_kodierung/einheiten.csv.
Aufruf: python scripts/08a_einheiten.py   (liest data/07_module/*-*.json; beliebig oft wiederholbar, ueberschreibt die Ausgabe)
Als Modul importierbar: units() liefert die Zeilen. Nebeneintraege ohne Lernergebnis werden nicht uebernommen.
Satzgrenzen: Punkt/Ausrufezeichen/Fragezeichen + Grossbuchstabe, Aufzaehlungszeichen, nummerierte Listen."""
import glob, json, os, re
import pandas as pd

ABK = r"(?<!\bz\.B)(?<!\bz\. B)(?<!\bd\.h)(?<!\bbzw)(?<!\bu\.a)(?<!\bggf)(?<!\bca)(?<!\bvgl)(?<!\bz\.T)(?<!\bsog)(?<!\bNr)(?<!\busw)(?<!\bevtl)"
SPLIT = re.compile(ABK + r"(?<=[.!?])\s+(?=[A-ZÄÖÜ„\"(])|\s*[•▪◦●■]\s+|\n\s*[-–—*]\s+|\n\s*\d+[.)]\s+")


def sentences(text):
    t = re.sub(r"[ \t]+", " ", text.replace("\r", "")).strip()
    out = []
    for s in SPLIT.split(t):
        s = re.sub(r"\s+", " ", s or "").strip(" -–—•")
        if len(s) >= 12 and re.search(r"[A-Za-zÄÖÜäöü]{4}", s): out.append(s)
    return out


def units():
    rows = []
    for f in sorted(glob.glob("data/07_module/*-*.json")):
        try: J = json.load(open(f, encoding="utf-8")); meta = J["meta"]
        except Exception: continue   # Datei wird gerade vom Extraktionslauf geschrieben
        for k, m in enumerate(J["module"]):
            le = (m.get("lernergebnisse") or "").strip()
            if not le: continue
            mid = f"{meta['elias_id'][:8]}-{k:03d}"
            for j, s in enumerate(sentences(le), 1):
                rows.append(dict(einheit_id=f"{mid}-{j:02d}", modul_id=mid, elias_id=meta["elias_id"], hochschule=meta["hochschule"], studiengang=meta["studiengang"],
                                 abschluss=meta["abschluss"], modulnummer=m.get("modulnummer", ""), modulname=m.get("modulname", ""), pflicht_wahl=m.get("pflicht_wahl", ""),
                                 ects=m.get("ects", ""), lehrform=m.get("lehrform", ""), pruefungsform=m.get("pruefungsform", ""), seite=m.get("seite", ""), satz=s))
    return rows


if __name__ == "__main__":
    os.makedirs("data/08_kodierung", exist_ok=True)
    D = pd.DataFrame(units()); D.to_csv("data/08_kodierung/einheiten.csv", index=False, encoding="utf-8-sig")
    print("Einheiten:", len(D), "| Studiengaenge:", D.elias_id.nunique() if len(D) else 0, "| Module:", D.modul_id.nunique() if len(D) else 0,
          "| Pflicht P:", (D.pflicht_wahl == "P").sum(), "WP:", (D.pflicht_wahl == "WP").sum(), "unklar:", (D.pflicht_wahl == "unklar").sum())
