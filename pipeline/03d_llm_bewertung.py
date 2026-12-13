"""Stufe 3d: lokales LLM bewertet je Studiengang die besten Kandidaten (Dokumenttyp + passt ja/vielleicht/nein). Nur Linktexte/URLs, keine Dokumente.
Aufruf: python scripts/03d_llm_bewertung.py <kandidaten.csv> <ausgabe.jsonl> [modell]. Idempotent (elias_id wird uebersprungen)."""
import json, os, re, sys, time, pandas as pd
from local_llm import ask_json
SRC, OUT = sys.argv[1], sys.argv[2]; MODEL = sys.argv[3] if len(sys.argv) > 3 else "gemma4:26b-a4b"; TOPN = 12
SCHEMA = {"type": "object", "properties": {"bewertungen": {"type": "array", "items": {"type": "object", "properties": {
    "nr": {"type": "integer"}, "dokumenttyp": {"type": "string", "enum": ["modulhandbuch", "modulkatalog_online", "studienverlaufsplan", "pruefungsordnung", "sonstiges"]},
    "passt": {"type": "string", "enum": ["ja", "vielleicht", "nein"]}}, "required": ["nr", "dokumenttyp", "passt"]}}}, "required": ["bewertungen"]}
PROMPT = """Du prüfst Links einer deutschen Hochschulwebseite. Gesucht werden Unterlagen für genau EINEN Studiengang (Name, Abschluss, Hochschule unten).
Bestimme je Link den Dokumenttyp: modulhandbuch (Modulbeschreibungen als PDF), modulkatalog_online (Online-Modulkatalog/Moduldatenbank), studienverlaufsplan, pruefungsordnung (Studien-/Prüfungsordnung dieses Studiengangs), sonstiges (z. B. Zulassungs-, Zugangs-, Satzungs-, Gebührenordnung, anderer Studiengang).
passt = ja, wenn der Link sich eindeutig auf diesen Studiengang UND Abschluss bezieht; vielleicht, wenn er für mehrere Studiengänge/Abschlüsse gilt oder unklar ist; nein sonst. Bewerte jeden Link mit seiner Nummer."""
K = pd.read_csv(SRC, dtype=str).fillna("")
t = (K.url + " " + K.anchor).str.lower()
K["pre"] = K.score.astype(float) / 20 + t.str.contains(r"modulhandb|modulkatalog|modulbeschr|modulux|moduldatenbank").astype(int) * 3 + K.abschluss_im_text.eq("True").astype(int) * 1 \
           + t.str.contains(r"studienverlauf|studienplan|prüfungsordnung|pruefungsordnung|spo|studienordnung").astype(int) * 1.5 - t.str.contains(r"zulassung|zugangs|immatrik|gebühr|satzung").astype(int) * 4
done = set()
if os.path.exists(OUT): done = {json.loads(l)["elias_id"] for l in open(OUT, encoding="utf-8")}
ids = [i for i in K.elias_id.unique() if i not in done]; t0 = time.time()
for n, i in enumerate(ids, 1):
    g = K[K.elias_id == i].sort_values("pre", ascending=False).head(TOPN).reset_index(drop=True)
    lst = "\n".join(f"{j+1}. Text: {r.anchor[:100]} | URL: ...{r.url[-90:]} | Seite: {r.quelle_seite[-60:]}" for j, r in g.iterrows())
    head = f"Hochschule: {g.hochschule[0]}\nStudiengang: {g.studiengang[0]}\nAbschluss: {g.abschluss[0]}\n\nLinks:\n{lst}"
    try: res = ask_json(PROMPT, head, SCHEMA, model=MODEL)["bewertungen"]
    except Exception as e: res = []
    urls = {j + 1: r.url for j, r in g.iterrows()}
    with open(OUT, "a", encoding="utf-8") as f:
        f.write(json.dumps({"elias_id": i, "modell": MODEL, "bewertungen": [{**b, "url": urls.get(b["nr"], "")} for b in res]}, ensure_ascii=False) + "\n")
    if n % 20 == 0: print(f"{n}/{len(ids)} nach {time.time()-t0:.0f}s", flush=True)
print(f"fertig: {len(ids)} Studiengaenge in {time.time()-t0:.0f}s", flush=True)
