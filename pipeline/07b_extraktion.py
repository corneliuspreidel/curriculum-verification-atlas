"""Stufe 7b: Module + Lernergebnisse aus Modulhandbuch-PDFs extrahieren (lokales LLM, Seiten werden vorgefiltert, Ergebnis wird gegen den Originaltext geprueft).
Aufruf:  python scripts/07b_extraktion.py --pilot | --alle | <elias_id> ...   [--force]
Ausgabe: data/07_module/<elias_id>.json (Meta + Module) und data/07_module/extraktion_log.csv. Idempotent (vorhandene Ausgaben werden uebersprungen).
Nichts erfinden: Lernergebnisse muessen woertlich im Seitentext stehen; 'verbatim_score' (0-100) misst das und markiert Abweichungen."""
import csv, datetime, json, os, re, sys, time
import pandas as pd
import pymupdf
from rapidfuzz import fuzz
from local_llm import ask_json

MODEL = os.environ.get("EXTRACT_MODEL", "gemma4:26b-a4b")
OUT = "data/07_module"
EOUT = os.environ.get("EXTRACT_OUTDIR", OUT)   # Ausgabeordner (Tests schreiben in einen anderen Ordner)
RMIN = int(os.environ.get("RELEVANT_MIN", "1"))   # Mindestzahl Modul-Merkmale je Seite
MARK = re.compile(r"Lernergebnis|Qualifikationsziel|Kompetenz|Lernziel|Modulziel|Learning Outcome|ECTS|Credits|Leistungspunkt|Prüfungsform|Prüfungsleistung|Lehrform|Modulverantwortlich|Workload", re.I)
SCHEMA = {"type": "object", "properties": {"module": {"type": "array", "items": {"type": "object", "properties": {
    "modulname": {"type": "string"}, "modulnummer": {"type": "string"}, "ects": {"type": "string"},
    "pflicht_wahl": {"type": "string", "enum": ["P", "WP", "unklar"]}, "semester": {"type": "string"},
    "lernergebnisse": {"type": "string"}, "lehrform": {"type": "string"}, "pruefungsform": {"type": "string"},
    "inhalte": {"type": "string"}, "sws": {"type": "string"}, "sprache": {"type": "string"}, "arbeitsaufwand": {"type": "string"},
    "seite": {"type": "integer"}, "abgeschnitten": {"type": "boolean"}},
    "required": ["modulname", "modulnummer", "ects", "pflicht_wahl", "semester", "lernergebnisse", "inhalte", "lehrform", "pruefungsform", "sws", "sprache", "arbeitsaufwand", "seite", "abgeschnitten"]}}},
    "required": ["module"]}
PROMPT = """Du extrahierst Modulbeschreibungen aus dem Text eines deutschen Modulhandbuchs (Seitenmarker: [[SEITE n]]).
Gib jedes Modul aus, dessen Beschreibung im Text beginnt. Felder:
- modulname, modulnummer (Kürzel/Nummer; leer wenn keine), ects (Zahl als Text), pflicht_wahl (P = Pflicht, WP = Wahl/Wahlpflicht, unklar), semester (leer wenn nicht angegeben)
- lernergebnisse: der Text der Rubrik 'Lernergebnisse', 'Kompetenzen', 'Qualifikationsziele', 'Lernziele', 'Modulziele', 'Ziele des Moduls', 'Kompetenzziele' oder 'Learning Outcomes' WÖRTLICH und vollständig kopiert (nicht zusammenfassen, nicht übersetzen); leer, wenn keine solche Rubrik vorhanden ist
- inhalte: der Text der Rubrik 'Inhalte', 'Modulinhalte', 'Lehrinhalte', 'Lerninhalte' oder 'Inhalt' WÖRTLICH kopiert, höchstens die ersten 1200 Zeichen; leer, wenn keine solche Rubrik vorhanden ist
- lehrform (z. B. Vorlesung, Übung, Seminar), pruefungsform (z. B. Klausur, Hausarbeit, mündliche Prüfung), sws (Semesterwochenstunden als Text), sprache (Lehrsprache, z. B. Deutsch, Englisch), arbeitsaufwand (Workload in Stunden als Text), seite (Nummer aus dem Marker)
- abgeschnitten = true, wenn die Beschreibung am Textende abbricht.
Regeln: Nichts erfinden und nichts ergänzen. Fehlende Angaben leer lassen. Inhaltsverzeichnisse, Vorworte, Tabellen ohne Modulbeschreibung ignorieren. Gibt es keine Modulbeschreibung im Text, gib eine leere Liste zurück."""


def norm(s): return re.sub(r"\s+", " ", s or "").strip()


def pages_of(path):
    d = pymupdf.open(path); P = [(i + 1, d[i].get_text()) for i in range(d.page_count)]; d.close(); return P


def relevant(t):
    if len(t) < 400 or len(re.findall(r"\.{6,}", t)) > 4: return False   # leer / Inhaltsverzeichnis
    return len(MARK.findall(t)) >= RMIN


def chunks(P, limit=7000):
    """Abschnitte von ~7000 Zeichen; jeder Abschnitt beginnt mit der letzten Seite des vorigen (1 Seite Ueberlappung), damit Modulbeschreibungen ueber Seitengrenzen vollstaendig werden."""
    cur, size, out = [], 0, []
    for n, t in P:
        if cur and size + len(t) > limit: out.append(cur); cur = [cur[-1]]; size = len(cur[0][1])
        cur.append((n, t)); size += len(t)
    if cur: out.append(cur)
    return out


def key(m): return (norm(m.get("modulnummer")).lower() or norm(m.get("modulname")).lower())


def run(row, force=False):
    eid = row["elias_id"]; out = f"{EOUT}/{eid}.json"
    if os.path.exists(out) and not force: print(eid, "bereits erledigt", flush=True); return
    t0 = time.time(); path = f"data/04_pdf/{row['bestes_dokument']}"
    P = pages_of(path); R = [(n, t) for n, t in P if relevant(t)]; C = chunks(R)
    print(f"{eid[:8]} {row['hochschule'][:30]} | {len(P)} Seiten, {len(R)} relevant, {len(C)} Abschnitte", flush=True)
    found, fehler = {}, 0
    for k, ch in enumerate(C, 1):
        text = "\n\n".join(f"[[SEITE {n}]]\n{t}" for n, t in ch); flat = norm(" ".join(t for _, t in ch))
        try: res = ask_json(PROMPT, text, SCHEMA, model=MODEL)["module"]
        except Exception as e: fehler += 1; print("  Fehler Abschnitt", k, str(e)[:60], flush=True); continue
        for m in res:
            le = norm(m.get("lernergebnisse"))
            ih = norm(m.get("inhalte"))
            m["verbatim_score"] = round(fuzz.partial_ratio(le[:1500], flat)) if le else None
            m["verbatim_score_inhalte"] = round(fuzz.partial_ratio(ih[:1200], flat)) if ih else None
            kk = key(m)
            if not kk: continue
            if kk not in found or len(le) + len(ih) > len(norm(found[kk].get("lernergebnisse"))) + len(norm(found[kk].get("inhalte"))): found[kk] = m
        if k % 5 == 0: print(f"  Abschnitt {k}/{len(C)} | Module bisher {len(found)} | {time.time()-t0:.0f}s", flush=True)
    mods = sorted(found.values(), key=lambda m: m.get("seite", 0))
    meta = dict(elias_id=eid, hochschule=row["hochschule"], studiengang=row["studiengang"], abschluss=row["abschluss"], datei=row["bestes_dokument"], url=row.get("url", ""),
                stand_jahr=row.get("stand_jahr", ""), elias_ids_alle=row.get("elias_ids_alle", row["elias_id"]), modell=MODEL, datum=datetime.date.today().isoformat(), seiten=len(P), seiten_relevant=len(R), seiten_relevant_liste=[n for n, _ in R], schema="v3", abschnitte=len(C), fehler_abschnitte=fehler, sekunden=round(time.time() - t0))
    json.dump(dict(meta=meta, module=mods), open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ects = sum(float(re.sub(",", ".", m["ects"])) for m in mods if re.fullmatch(r"\d+([.,]\d+)?", norm(m.get("ects")) or "x"))
    withle = [m for m in mods if norm(m.get("lernergebnisse"))]; vs = [m["verbatim_score"] for m in withle if m["verbatim_score"] is not None]
    new = not os.path.exists(f"{EOUT}/extraktion_log.csv")
    with open(f"{EOUT}/extraktion_log.csv", "a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        if new: w.writerow(["elias_id", "hochschule", "studiengang", "abschluss", "seiten", "seiten_relevant", "module", "ects_summe", "module_mit_lernergebnissen", "verbatim_mittel", "verbatim_unter80", "sekunden", "fehler_abschnitte"])
        w.writerow([eid, row["hochschule"][:40], row["studiengang"][:40], row["abschluss"], len(P), len(R), len(mods), round(ects), len(withle), round(sum(vs) / len(vs)) if vs else "", sum(v < 80 for v in vs), round(time.time() - t0), fehler])
    print(f"  fertig: {len(mods)} Module, ECTS-Summe {ects:.0f}, mit Lernergebnissen {len(withle)}, Verbatim-Mittel {sum(vs)/len(vs) if vs else 0:.0f}, {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--") and not a.endswith(".csv")]; force = "--force" in sys.argv
    liste = sys.argv[sys.argv.index("--liste") + 1] if "--liste" in sys.argv else f"{OUT}/stichprobe.csv"
    S = pd.read_csv(liste, dtype=str).fillna("")
    if "--pilot" in sys.argv: S = S[S.pilot == "True"]
    elif "--alle" not in sys.argv: S = S[S.elias_id.isin(args)]
    if "--teil" in sys.argv:   # parallele Arbeiter: --teil i/n bearbeitet jedes n-te Dokument ab i
        i, n = map(int, sys.argv[sys.argv.index("--teil") + 1].split("/")); S = S.iloc[i::n]
    for r in S.to_dict("records"): run(r, force)
    print("ALLE FERTIG", flush=True)
