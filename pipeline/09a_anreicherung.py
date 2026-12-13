"""Stufe 9a: Anreicherung je Modul (lokales LLM, Temperatur 0, JSON-Schema): Fachgebiet, normalisierte Lehr- und Pruefungsformen, Digital-Bezug, KI-Bezug (mit woertlichem Beleg).
Eingabe: data/07_module/<elias_id>.json (Schema v3). Ausgabe: data/09_analyse/anreicherung.jsonl (Schluessel modul_id = <elias_id[:8]>-<laufende Nr im Dokument>). Idempotent.
Reihenfolge: Dokumente mit Kern-Studiengang zuerst. Aufruf: python scripts/09a_anreicherung.py [--max N]   (Umgebung: PYTHONPATH, LOCAL_LLM_CTX=4096)"""
import glob, json, os, sys, time
import pandas as pd
from local_llm import ask_json

MODEL = os.environ.get("ENRICH_MODEL", "gemma4:26b-a4b")
OUT = "data/09_analyse/anreicherung.jsonl"
FACH = ["mathematik_naturwissenschaften", "mechanik_statik", "konstruktiver_ingenieurbau", "geotechnik", "wasser_umwelt", "verkehr_infrastruktur", "baustoffe_bauphysik",
        "baubetrieb_recht_wirtschaft", "digitales_informatik", "projekt_praxis_abschluss", "schluesselkompetenzen", "architektur_planung_gebaeude", "sonstiges"]
SCHEMA = {"type": "object", "properties": {
    "fachgebiet": {"type": "string", "enum": FACH},
    "lehrform_kat": {"type": "array", "maxItems": 4, "items": {"type": "string", "enum": ["vorlesung", "uebung", "seminar", "praktikum_labor", "projekt", "exkursion", "selbststudium", "e_learning", "sonstige"]}},
    "pruefung_kat": {"type": "array", "maxItems": 4, "items": {"type": "string", "enum": ["klausur", "muendlich", "hausarbeit_bericht", "projektarbeit_entwurf", "referat_praesentation", "portfolio", "studienleistung_testat", "praktikumsbericht", "abschlussarbeit", "sonstige"]}},
    "digital_bezug": {"type": "string", "enum": ["keiner", "software_nutzung", "bim_modellierung", "programmierung_datenanalyse", "sonstiges_digital"]},
    "ki_bezug": {"type": "string", "enum": ["keiner", "gegenstand", "werkzeug", "pruefobjekt"]},
    "ki_beleg": {"type": "string", "maxLength": 200}},
    "required": ["fachgebiet", "lehrform_kat", "pruefung_kat", "digital_bezug", "ki_bezug", "ki_beleg"]}
PROMPT = """Du ordnest ein Modul aus einem deutschen Bauingenieur-Modulhandbuch ein. Entscheide nur anhand des Textes unten.
- fachgebiet: das inhaltlich dominierende Fachgebiet (mathematik_naturwissenschaften; mechanik_statik; konstruktiver_ingenieurbau = Massiv-, Stahl-, Holz-, Mauerwerksbau; geotechnik; wasser_umwelt; verkehr_infrastruktur; baustoffe_bauphysik; baubetrieb_recht_wirtschaft = Baubetrieb, Projektmanagement, Recht, Wirtschaft; digitales_informatik = BIM, CAD, Programmierung, Datenverarbeitung als Hauptinhalt; projekt_praxis_abschluss = Projekt, Praxisphase, Bachelor-/Masterarbeit, Kolloquium; schluesselkompetenzen = Sprachen, Kommunikation, Ethik, Methoden; architektur_planung_gebaeude; sonstiges).
- lehrform_kat und pruefung_kat: alle zutreffenden Kategorien der angegebenen Lehr- bzw. Prüfungsform (leer, wenn nichts angegeben).
- digital_bezug: Rolle digitaler Werkzeuge im Modul (keiner; software_nutzung = Anwendung von Fachsoftware; bim_modellierung; programmierung_datenanalyse; sonstiges_digital).
- ki_bezug: nur wenn der Text ausdrücklich KI, Künstliche Intelligenz, maschinelles Lernen, neuronale Netze, generative KI oder ähnliches nennt: gegenstand (KI wird als Thema vermittelt), werkzeug (KI wird eingesetzt), pruefobjekt (KI-Ergebnisse sind zu prüfen/beurteilen); sonst keiner. ki_beleg = die wörtlich zitierte Textstelle (kurz), sonst leer. Nichts erfinden; 'Digitalisierung', 'BIM' oder 'Software' allein sind keine KI."""


def modules():
    L = pd.read_csv("data/07_module/lauf_alle.csv", dtype=str).fillna("") if os.path.exists("data/07_module/lauf_alle.csv") else pd.DataFrame(columns=["elias_id", "umfang"])
    kern = set(L[L.umfang == "kern"].elias_id)
    files = sorted(glob.glob("data/07_module/*-*.json"), key=lambda f: (os.path.basename(f)[:-5] not in kern, f))
    for f in files:
        try: J = json.load(open(f, encoding="utf-8"))
        except Exception: continue
        eid = J["meta"]["elias_id"]
        for k, m in enumerate(J["module"]):
            yield f"{eid[:8]}-{k:03d}", J["meta"], m


if __name__ == "__main__":
    os.makedirs("data/09_analyse", exist_ok=True)
    done = {json.loads(l)["modul_id"] for l in open(OUT, encoding="utf-8")} if os.path.exists(OUT) else set()
    mx = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 10**9
    n = 0; t0 = time.time()
    for mid, meta, m in modules():
        if mid in done or n >= mx: continue
        txt = (f"Modul: {m.get('modulname','')}\nLehrform (roh): {m.get('lehrform','')[:300]}\nPrüfungsform (roh): {m.get('pruefungsform','')[:300]}\n"
               f"Lernergebnisse: {(m.get('lernergebnisse') or '')[:900]}\nInhalte: {(m.get('inhalte') or '')[:900]}")
        try: res = ask_json(PROMPT, txt, SCHEMA, model=MODEL)
        except Exception as e: res = {"fehler": str(e)[:80]}
        with open(OUT, "a", encoding="utf-8") as f: f.write(json.dumps({"modul_id": mid, "modell": MODEL, **res}, ensure_ascii=False) + "\n")
        n += 1
        if n % 100 == 0: print(f"{n} Module nach {time.time()-t0:.0f}s", flush=True)
    print(f"fertig: {n} Module in {time.time()-t0:.0f}s", flush=True)
