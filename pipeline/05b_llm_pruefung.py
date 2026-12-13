"""Stufe 5b: lokales LLM prueft je (Dokument, Studiengang): Dokumenttyp, Studiengang-/Abschluss-Passung, Stand/PO, Modulbeschreibungen enthalten?
Eingabe: Textanfang (max ~5000 Zeichen) aus data/05_pruefung/text. Idempotent (Schluessel file|elias_id). Aufruf: python scripts/05b_llm_pruefung.py [modell] [ausgabe]"""
import json, os, sys, time, pandas as pd
from local_llm import ask_json
MODEL = sys.argv[1] if len(sys.argv) > 1 else "gemma4:26b-a4b"; OUT = sys.argv[2] if len(sys.argv) > 2 else "data/05_pruefung/llm_pruefung.jsonl"
SCHEMA = {"type": "object", "properties": {
    "dokumenttyp": {"type": "string", "enum": ["modulhandbuch", "modulkatalog_ausschnitt", "pruefungsordnung", "studienverlaufsplan", "einzelmodulbeschreibung", "sonstiges"]},
    "studiengang_passt": {"type": "string", "enum": ["ja", "teilweise", "nein", "unklar"]},
    "abschluss_passt": {"type": "string", "enum": ["ja", "nein", "unklar"]},
    "mehrere_studiengaenge": {"type": "boolean"},
    "stand_text": {"type": "string"}, "po_version": {"type": "string"},
    "enthaelt_modulbeschreibungen": {"type": "string", "enum": ["ja", "nein", "unklar"]}},
    "required": ["dokumenttyp", "studiengang_passt", "abschluss_passt", "mehrere_studiengaenge", "stand_text", "po_version", "enthaelt_modulbeschreibungen"]}
PROMPT = """Du prüfst ein Hochschuldokument (Textanfang unten) für eine Datenerhebung zu Bauingenieur-Studiengängen.
Zielstudiengang: {sg} ({ab}) an {hs}.
Bestimme: dokumenttyp (modulhandbuch = vollständige Modulbeschreibungen des Studiengangs; modulkatalog_ausschnitt = Online-Katalogseite; einzelmodulbeschreibung = nur ein Modul; pruefungsordnung; studienverlaufsplan; sonstiges),
studiengang_passt (ja/teilweise/nein/unklar) und abschluss_passt (Bachelor/Master/Abschluss des Zielstudiengangs), mehrere_studiengaenge (behandelt das Dokument mehrere Studiengänge?),
stand_text (wörtlich zitierter Stand, z. B. 'Stand: 01.10.2024' oder 'WS 2025/26'; leer wenn nicht gefunden - NICHT raten), po_version (z. B. 'PO 2023'; leer wenn nicht gefunden),
enthaelt_modulbeschreibungen (Module mit Lernergebnissen/Kompetenzen/ECTS im sichtbaren Text?). Nur auf Basis des Textes entscheiden; bei Zweifel 'unklar'."""
L = pd.read_csv("data/04_pdf/downloads.csv", dtype=str).fillna(""); L = L[(L.status.isin(["ok", "manuell_ok"])) & (L.file != "")]
R = pd.read_csv("data/01_rahmen/rahmen.csv", dtype=str).set_index("elias_id")
pairs = [(r.file, i) for r in L.itertuples() for i in r.elias_ids.split(";") if i in R.index and R.loc[i, "umfang"] in ("kern", "erweitert") and R.loc[i, "gueltig_stichtag"] == "True"]
pairs = list(dict.fromkeys(pairs)); done = set()
if os.path.exists(OUT): done = {j["key"] for j in map(json.loads, open(OUT, encoding="utf-8"))}
todo = [p for p in pairs if f"{p[0]}|{p[1]}" not in done]; print(len(pairs), "Paare,", len(todo), "offen", MODEL, flush=True); t0 = time.time()
for n, (f, i) in enumerate(todo, 1):
    tf = f"data/05_pruefung/text/{f.rsplit('.',1)[0]}.txt"; txt = open(tf, encoding="utf-8").read()[:5000] if os.path.exists(tf) else ""
    r = R.loc[i]
    try: res = ask_json(PROMPT.format(sg=r.studiengang, ab=r.abschluss, hs=r.hochschule[:60]), "TEXTANFANG:\n" + txt, SCHEMA, model=MODEL)
    except Exception as e: res = {"fehler": str(e)[:80]}
    with open(OUT, "a", encoding="utf-8") as fo: fo.write(json.dumps({"key": f"{f}|{i}", "file": f, "elias_id": i, "modell": MODEL, **res}, ensure_ascii=False) + "\n")
    if n % 50 == 0: print(f"{n}/{len(todo)} nach {time.time()-t0:.0f}s", flush=True)
print(f"fertig: {len(todo)} in {time.time()-t0:.0f}s", flush=True)
