"""Lokales LLM klassifiziert 'unklar'-Studiengaenge (nur Name/Felder, kein Dokumenttext). Idempotent, Cache in jsonl."""
import json, os, sys, time, pandas as pd
from local_llm import ask_json
MODEL = sys.argv[1]; OUT = f"data/01_rahmen/llm_klassifikation_{MODEL.replace(':','_')}.jsonl"
SCHEMA = {"type": "object", "properties": {
    "kategorie": {"type": "string", "enum": ["kern", "erweitert", "angrenzend", "raus"]},
    "begruendung": {"type": "string"}}, "required": ["kategorie", "begruendung"]}
PROMPT = """Du ordnest einen deutschen Studiengang für eine Studie zur Bauingenieurausbildung ein.
kern = Bauingenieurwesen im engeren Sinn (Konstruktiver Ingenieurbau, Bauingenieurwesen B/M, inkl. Vertiefungen).
erweitert = Bau-nah: Umwelt-/Wasser-/Verkehrsingenieurwesen, Wirtschaftsingenieurwesen Bau, Baumanagement, Holzbau, BIM, Infrastruktur.
angrenzend = Nachbarfach mit Bauanteil: Geodäsie/Geoinformatik, Gebäudetechnik/TGA, Immobilien/Facility Management, Raum-/Stadtplanung, Computational Engineering mit Bau.
raus = kein erkennbarer Bezug zum Bauwesen (z. B. Maschinenbau, Biotechnologie, Nautik, reine Energietechnik).
Entscheide nur anhand von Name und Studienfeldern. Antworte knapp (Begründung max. 12 Wörter)."""
d = pd.read_csv("data/01_rahmen/rahmen_entwurf.csv", dtype=str)
d = d[d.umfang == "unklar"]
done = set()
if os.path.exists(OUT): done = {json.loads(l)["elias_id"] for l in open(OUT, encoding="utf-8")}
t0 = time.time(); n = 0
for _, r in d.iterrows():
    if r.elias_id in done: continue
    txt = f"Hochschule: {r.hochschule}\nStudiengang: {r.studiengang} ({r.abschluss})\nStudienfelder: {r.Studienfelder}"
    try: res = ask_json(PROMPT, txt, SCHEMA, model=MODEL)
    except Exception as e: res = {"kategorie": "FEHLER", "begruendung": str(e)[:80]}
    with open(OUT, "a", encoding="utf-8") as f: f.write(json.dumps({"elias_id": r.elias_id, **res}, ensure_ascii=False) + "\n")
    n += 1
    if n % 20 == 0: print(f"{MODEL}: {n}/{len(d)-len(done)} nach {time.time()-t0:.0f}s", flush=True)
print(f"{MODEL}: fertig, {n} neu in {time.time()-t0:.0f}s", flush=True)
