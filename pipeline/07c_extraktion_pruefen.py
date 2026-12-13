"""Stufe 7c: Klick-Oberflaeche zur Pruefung der Extraktion: 20 zufaellige Module (4 je Pilot-Handbuch, seed fix), Extraktion + Originalseitentext nebeneinander.
Ausgabe: data/07_module/extraktion_pruefen.html (Urteile im Browser gespeichert, Export als extraktion_pruefung_ergebnis.csv).
Nutzt das HTML-Geruest von data/06_review/review_tool.html (Daten, Texte und Speicherschluessel werden ersetzt)."""
import json, re
import pandas as pd
import pymupdf

S = pd.read_csv("data/07_module/stichprobe.csv", dtype=str).set_index("elias_id")
log = pd.read_csv("data/07_module/extraktion_log.csv", sep=";", encoding="utf-8-sig", dtype=str).drop_duplicates("elias_id", keep="last")
cases = []
for eid in log.elias_id:
    J = json.load(open(f"data/07_module/{eid}.json", encoding="utf-8")); meta = J["meta"]
    doc = pymupdf.open("data/04_pdf/" + S.loc[eid, "bestes_dokument"])
    mods = pd.DataFrame(J["module"]); pick = mods.sample(min(4, len(mods)), random_state=2026) if len(mods) else mods
    for _, m in pick.iterrows():
        pg = int(m["seite"]) if str(m["seite"]).isdigit() else 1
        orig = doc[max(0, min(pg - 1, doc.page_count - 1))].get_text()
        orig = re.sub(r"\n{2,}", "\n", orig).strip()[:3200]
        ex = (f"MODUL: {m['modulname']}  [{m['modulnummer']}]\nECTS: {m['ects']} · {m['pflicht_wahl']} · Semester: {m['semester']}\n"
              f"Lehrform: {m['lehrform']}\nPrüfungsform: {m['pruefungsform']}\n\nLERNERGEBNISSE (extrahiert):\n{m['lernergebnisse'] or '(leer)'}")
        cases.append(dict(id=f"{eid}|{m['modulname'][:40]}", hs=meta["hochschule"][:60], sg=m["modulname"][:80], ab=f"S. {pg}", umfang=meta["abschluss"],
                          datei=f"../04_pdf/{S.loc[eid, 'bestes_dokument']}#page={pg}", ext="pdf", url="",
                          text=ex + "\n\n──────── ORIGINALSEITE ────────\n" + orig,
                          intern=dict(ampel=str(m["verbatim_score"]), dokumenttyp=meta["studiengang"], zweit="", grund="extraktion")))
doc.close() if False else None
html = open("data/06_review/review_tool.html", encoding="utf-8").read()
data = json.dumps(cases, ensure_ascii=False).replace("</", "<\\/")
html, n = re.subn(r"const C=.*?;\nconst K=", lambda m: "const C=" + data + ";\nconst K=", html, count=1, flags=re.S)
assert n == 1
html = (html.replace("ec3_review_v1", "ec3_extraktion_v1").replace("review_ergebnis.csv", "extraktion_pruefung_ergebnis.csv").replace("<title>EC3 Review</title>", "<title>EC3 Extraktion prüfen</title>")
        .replace("Ist das Dokument das <b>Modulhandbuch genau dieses Studiengangs</b> (mit Modulbeschreibungen, passender Abschluss)?",
                 "Stimmt die <b>Extraktion</b> mit der Originalseite überein? (Name, ECTS, Pflicht/Wahl, Prüfungsform und vor allem die Lernergebnisse: vollständig, wörtlich, nichts erfunden)")
        .replace("Textanfang des Dokuments (Auszug):", "Oben: Extraktion · darunter: Text der Originalseite").replace("max-height:260px", "max-height:520px")
        .replace("Teilweise<small>[T] z. B. mehrere Studiengänge</small>", "Teilweise<small>[T] kleine Fehler/unvollständig</small>").replace("Dokument öffnen (", "PDF an der Stelle öffnen ("))
open("data/07_module/extraktion_pruefen.html", "w", encoding="utf-8").write(html)
print(len(cases), "Module zur Pruefung")
