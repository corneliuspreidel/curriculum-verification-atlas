"""Lauf 2, Stufe 9b (v4): LLM-Kodierung der Lernergebnissaetze nach docs/lauf2/CODEBUCH_v4.md.
Je Satz: taetigkeiten (Mehrfachauswahl 1-5), niveau 0-3, unklar, ki, beleg. Hauptphase = hoechste Taetigkeit (R1), "weitere" = uebrige:
beides wird HIER berechnet, nicht vom Modell gewaehlt. Je Modul ein Aufruf mit allen Saetzen des Moduls (Modulname als Kontext).
Temperatur 0, fester Seed, JSON-Schema. Idempotent: Module, die in --ausgabe schon stehen, werden uebersprungen.
Eingabe: data/10_paket_auswertung/tabellen/einheiten.csv + module.csv (Paket vom 28.10.).
Ausgabe: JSONL, eine Zeile je Modul; Log in logs/.
Beispiele:
  python scripts/09b_llm_kodierung_v4.py --modell gemma4:26b-a4b --nur-ids docs/lauf2/goldstandard_FK_split.csv --split dev --ausgabe data/12_lauf2/dev_gemma.jsonl
  python scripts/09b_llm_kodierung_v4.py --modell <name> --think 1 --ausgabe data/12_lauf2/voll_<name>.jsonl   (Volllauf, alle Module)"""
import argparse, concurrent.futures as cf, json, os, re, sys, time
import pandas as pd
import requests

TAB = "data/10_paket_auswertung/tabellen"
URL = os.environ.get("LOCAL_LLM_URL", "http://localhost:11434").rstrip("/")
MAX_SATZ = 1500   # Zeichen je Satz (Ausreisser kuerzen)

SCHEMA = {"type": "object", "properties": {"saetze": {"type": "array", "items": {"type": "object", "properties": {
    "nr": {"type": "integer"},
    "taetigkeiten": {"type": "array", "items": {"type": "integer", "enum": [1, 2, 3, 4, 5]}},
    "niveau": {"type": "integer", "enum": [0, 1, 2, 3]},
    "unklar": {"type": "boolean"},
    "ki": {"type": "boolean"},
    "beleg": {"type": "string"}},
    "required": ["nr", "taetigkeiten", "niveau", "unklar", "ki", "beleg"]}}}, "required": ["saetze"]}

PROMPT = """Du kodierst Lernergebnissätze eines Bauingenieur-Moduls nach dem GVA-Kompetenzprofil (Codebuch v4). Kodiere JEDEN nummerierten Satz einzeln und nur anhand seines Wortlauts. Englische Sätze werden genauso kodiert. Der Modulname dient nur als Kontext.

VORGEHEN JE SATZ
1. taetigkeiten: Welche der fünf Tätigkeiten verlangt der Satz ausdrücklich? Alle zutreffenden angeben (Mehrfachauswahl). Keine → leere Liste [].
2. Eine Hauptphase wählst du NICHT; sie wird später berechnet.
3. niveau: nach Signalwörtern (3, 2, 1 oder 0 = kein Hinweis), bezogen auf die höchste genannte Tätigkeit; bei leerer Liste 0.
4. unklar: true bei Fragment ohne erkennbare Handlung (kein Verb) oder reinen Formalia („Erwerb eines Scheins“).
5. ki: true nur bei ausdrücklicher Nennung von KI, künstlicher Intelligenz, maschinellem Lernen, neuronalen Netzen, LLM, generativer KI (BIM, Digitalisierung, Software allein sind keine KI).
6. beleg: kurzes wörtliches Zitat der entscheidenden Wendung aus dem Satz (leer, wenn taetigkeiten leer).

TÄTIGKEITEN
1 Aufgabe klären – zählt: Zweck, Anforderungen, Randbedingungen, Problemstellung, Zielkonflikte, Anforderungsstand (Normenlage) erfassen, ermitteln, analysieren, klären, strukturieren; Projektziele definieren. Zählt nicht: Rechengrößen ermitteln (Lasten, Spannungen, Schnittgrößen, Erddruck), dimensionieren, bemessen, Bauteile/Bewehrung wählen, Pläne/Zeitpläne erstellen → 2; Informationen recherchieren, sich einarbeiten → keine Tätigkeit.
2 Ergebnis erarbeiten – zählt: berechnen, bemessen, dimensionieren, entwerfen, konstruieren, modellieren, planen, erstellen, Größen ermitteln, Verfahren anwenden, Versuche/Messungen durchführen. Zählt nicht: Wissen über Verfahren („kennen Verfahren zur Bemessung“) → keine Tätigkeit.
3 Gegenprüfen – zählt: an einem Ergebnis eine Kontrolle ausführen oder wählen: verifizieren, validieren, plausibilisieren, gegenrechnen, überschlägig prüfen, kontrollieren, gegen Anforderungen/Normen prüfen, Ergebnisse vergleichen (Methodenvergleich), Nachweis führen. Zählt nicht: Überblick über Qualitätssicherung → keine Tätigkeit; Versuche, die ein Ergebnis erst erzeugen → 2.
4 Beurteilen – zählt: Gültigkeit, Eignung, Qualität eines fachlichen Ergebnisses, einer Lösung, Maßnahme, eines Zustands beurteilen, bewerten, interpretieren, abwägen, kritisch einordnen; Entscheidungen vorbereiten. Zählt nicht: eigenes Wissen/Lernstand bewerten, Arbeitsprozess reflektieren → keine Tätigkeit.
5 Entscheiden, dokumentieren – zählt: entscheiden, begründet auswählen, festlegen, freigeben, verantworten; Ergebnisse/Nachweise nachvollziehbar dokumentieren. Zählt nicht: präsentieren, vorstellen, Bericht/Arbeit verfassen, Ergebnisse darstellen, kommunizieren, diskutieren, verteidigen (Vortrag) → keine Tätigkeit, sofern keine Entscheidung genannt ist.

REGELN
- R1: Wissensverben („kennen, verstehen, erklären, beschreiben, wiedergeben“) neben einer Tätigkeit zählen nicht: „verstehen und anwenden“ → nur Tätigkeit 2, nicht leer. Reines Wissen/Verstehen ohne Tätigkeit → [].
- R6: Allgemeine Kompetenzen (Teamarbeit, Kommunikation, Präsentieren, wissenschaftliches Schreiben, Recherche, sich einarbeiten, Reflexion des eigenen Lernens) → keine Tätigkeit, außer der Satz verlangt ausdrücklich eine Tätigkeit an einem fachlichen Ergebnis.
- R7 (Niveau nach stärkstem Signal): 3 = neuartig, unbekannt, Zielkonflikt, widersprüchlich, unvollständig, unter Unsicherheit · 2 = selbstständig, eigenständig, begründet, eigenverantwortlich · 1 = nach Anleitung, nach Norm/Verfahren, anhand, einfach, grundlegend, standardisiert · 0 = kein Hinweis.
- R6a: Tätigkeit 4 (Beurteilen) nur, wenn ein fachliches Ergebnis, eine Lösung, Maßnahme oder ein Zustand beurteilt wird. Literatur/Quellen/Texte kritisch bewerten, „Einordnung der Bedeutung“ von Themen, Aspekte oder Zusammenhänge „einordnen“, „Befähigung zur Einordnung/Kenntnis“ → keine Tätigkeit.
- R6b: Gruppenarbeit, gemeinsames Dokumentieren, Vorstellen oder Präsentieren („im Team“, „in der Gruppe“) → keine Tätigkeit 5 und keine Tätigkeit 3; „vorstellen“ ist nie Gegenprüfen.
- R1a: Eine Situation, einen Bestand, ein Problem, Anforderungen oder Randbedingungen analysieren, untersuchen, erfassen, aufnehmen, abgrenzen, bestimmen oder bewerten, um die Aufgabe zu verstehen, ist Tätigkeit 1 (nicht 2); Tätigkeit 2 nur, wenn ein Ergebnis berechnet, entworfen, erstellt oder entwickelt wird.
- R6c: „beherrschen“, „kennen“, „Überblick“, „vertraut sein“ und Organisation (Versuche organisieren, Termine koordinieren) sind keine Tätigkeit 2.
- Kodiere nur, was im Satz steht; nichts hineindeuten. Im Zweifel weniger Tätigkeiten.

ANKER (Satz → taetigkeiten, niveau)
- „Die Studierenden verstehen die Grundlagen des Projektmanagements und können diese erläutern.“ → [], 0
- „Anforderungen nach DIN 18041 ermitteln und Nachhallzeiten berechnen“ → [1,2], 1
- „Erddruckverteilungen bei einfachen Randbedingungen … ermitteln“ → [2], 1
- „Baukonstruktionen zu dimensionieren …“ → [2], 0
- „für einfache Stahlbetonbauteile eine Betonstahlbewehrung zu wählen, die die Konstruktionsregeln nach DIN EN 1992-1-1 einhält“ → [2], 1
- „das Berechnungskonzept anhand numerischer Beispielrechnungen verifizieren“ → [3], 1
- „Die Studierenden können die Ergebnisse von FEM-Berechnungen auf Plausibilität überprüfen sowie zweckdienlich auswerten“ → [3,4], 0
- „Tauwassergefahr … nach DIN 4108-3 beurteilen“ → [4], 1
- „Risiken und Störungen im Bauablauf zu beurteilen und geeignete Gegenmaßnahmen zu entwickeln“ → [2,4], 0
- „Alternativen eigenständig zu bewerten und sich zwischen Alternativen zu entscheiden“ → [4,5], 2
- „eigene Nachweise nachvollziehbar dokumentieren“ → [5], 0
- „die Ergebnisse Ihrer Arbeit in geeigneter Form darstellen und präsentieren“ → [], 0
- „einen zusammenhängenden Bericht verfassen“ → [], 0
- „Sie können Modelle für neuartige Fragestellungen selbstständig aufbauen, bewerten und validieren.“ → [2,3,4], 3

Antworte ausschließlich mit JSON nach dem vorgegebenen Schema; je nummeriertem Satz genau ein Eintrag (nr = Nummer des Satzes)."""


def r1(taet):
    """R1: Hauptphase = hoechste genannte Taetigkeit (keine -> 0); weitere = uebrige."""
    t = sorted({int(x) for x in taet if str(x).isdigit() and 1 <= int(x) <= 5})
    return (t[-1] if t else 0), t[:-1]


def lade(args):
    E = pd.read_csv(f"{TAB}/einheiten.csv", dtype=str, usecols=["einheit_id", "modul_id", "satz", "nr"]).fillna("")
    M = pd.read_csv(f"{TAB}/module.csv", dtype=str, usecols=["modul_id", "modulname", "pflicht_wahl"]).fillna("")
    E["_n"] = pd.to_numeric(E["nr"], errors="coerce")
    E = E.merge(M.drop_duplicates("modul_id"), on="modul_id", how="left").fillna("")
    if args.nur_ids:
        ids = pd.read_csv(args.nur_ids, dtype=str)
        if args.split and "split" in ids.columns: ids = ids[ids.split == args.split]
        E = E[E.modul_id.isin(set(E[E.einheit_id.isin(set(ids.einheit_id))].modul_id))]   # ganze Module (Kontext)
    return E.sort_values(["modul_id", "_n", "einheit_id"], kind="stable")


def frage(args, user):
    """Ollama (/api/chat) oder, mit --server, ein llama.cpp-Server (OpenAI-Schnittstelle, Schema per response_format)."""
    msgs = [{"role": "system", "content": PROMPT}, {"role": "user", "content": user}]
    if args.server:
        body = {"model": args.modell, "messages": msgs, "temperature": 0, "seed": args.seed, "max_tokens": args.num_predict,
                "response_format": {"type": "json_schema", "json_schema": {"name": "kodierung", "strict": True, "schema": SCHEMA}},
                "chat_template_kwargs": {"enable_thinking": args.think == 1}}
        r = requests.post(args.server.rstrip("/") + "/v1/chat/completions", json=body, timeout=1800); r.raise_for_status()
        return json.loads(r.json()["choices"][0]["message"]["content"])["saetze"]
    body = {"model": args.modell, "stream": False, "think": args.think == 1, "format": SCHEMA, "keep_alive": "30m", "messages": msgs,
            "options": {"temperature": 0, "seed": args.seed, "num_ctx": args.ctx, "num_predict": args.num_predict}}
    r = requests.post(f"{URL}/api/chat", json=body, timeout=1800); r.raise_for_status()
    return json.loads(r.json()["message"]["content"])["saetze"]


def modul(args, mid, g):
    r0 = g.iloc[0]
    user = f"Modul: {r0.modulname}\nPflicht/Wahl: {r0.pflicht_wahl}\n\nSätze:\n" + "\n".join(f"{i}. {s[:MAX_SATZ]}" for i, s in enumerate(g.satz, 1))
    t0 = time.time(); fehler = ""; res = []
    for versuch in range(2):
        try:
            res = frage(args, user)
            if len(res) == len(g): break
            fehler = f"anzahl {len(res)}!={len(g)}"
        except Exception as e:
            fehler = str(e)[:120]; time.sleep(3)
    sek = time.time() - t0
    by = {x.get("nr"): x for x in res if isinstance(x, dict)}
    sätze = []
    for i, (_, z) in enumerate(g.iterrows(), 1):
        x = by.get(i)
        if x is None: sätze.append({"einheit_id": z.einheit_id, "status": "fehlt"}); continue
        haupt, weitere = r1(x.get("taetigkeiten", []))
        sätze.append({"einheit_id": z.einheit_id, "status": "ok", "taetigkeiten": sorted(set(x.get("taetigkeiten", []))), "haupt": haupt,
                      "weitere": weitere, "niveau": x.get("niveau", 0) if haupt else 0, "unklar": bool(x.get("unklar")), "ki": bool(x.get("ki")),
                      "beleg": str(x.get("beleg", ""))[:300]})
    return {"modul_id": mid, "modell": args.modell, "think": args.think, "n_saetze": len(g), "sek": round(sek, 2), "fehler": fehler, "saetze": sätze}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modell", required=True, help="Ollama-Modellname")
    ap.add_argument("--nur-ids", help="CSV mit Spalte einheit_id (es werden die ganzen Module dieser Einheiten kodiert)")
    ap.add_argument("--split", help="nur Zeilen mit dieser Spalte split (z. B. dev) aus --nur-ids")
    ap.add_argument("--ausgabe", required=True, help="JSONL (Anhaengen, idempotent)")
    ap.add_argument("--server", help="URL eines llama.cpp-Servers (statt Ollama), z. B. http://127.0.0.1:8081")
    ap.add_argument("--think", type=int, default=0, choices=[0, 1], help="Denkmodus (Standard aus)")
    ap.add_argument("--ctx", type=int, default=12288)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--num-predict", type=int, default=8192, help="Antwortlimit je Aufruf (Schutz vor Endlosschleifen)")
    ap.add_argument("--parallel", type=int, default=1, help="gleichzeitige Anfragen (nur sinnvoll mit OLLAMA_NUM_PARALLEL)")
    ap.add_argument("--max", type=int, default=10**9)
    ap.add_argument("--trockenlauf", action="store_true", help="nur Prompt/Module zaehlen, kein LLM-Aufruf")
    args = ap.parse_args()
    os.makedirs(os.path.dirname(args.ausgabe) or ".", exist_ok=True); os.makedirs("logs", exist_ok=True)
    log = open(f"logs/{os.path.splitext(os.path.basename(args.ausgabe))[0]}.log", "a", encoding="utf-8")
    def P(s):
        s = f"{time.strftime('%H:%M:%S')} {s}"; print(s, flush=True); log.write(s + "\n"); log.flush()
    E = lade(args)
    done = set()
    if os.path.exists(args.ausgabe):
        for l in open(args.ausgabe, encoding="utf-8"):
            try:
                z = json.loads(l)
                if not z["fehler"] and all(s["status"] == "ok" for s in z["saetze"]): done.add(z["modul_id"])
            except Exception: pass
    todo = [(m, g) for m, g in E.groupby("modul_id", sort=False) if m not in done][:args.max]
    P(f"Start modell={args.modell} think={args.think} ctx={args.ctx} seed={args.seed} parallel={args.parallel} | Module gesamt={E.modul_id.nunique()} erledigt={len(done)} offen={len(todo)}")
    if args.trockenlauf:
        m, g = todo[0]; P(f"Prompt-Zeichen={len(PROMPT)}; Beispielmodul {m} mit {len(g)} Saetzen"); return
    t0 = time.time(); n = 0
    with cf.ThreadPoolExecutor(args.parallel) as ex, open(args.ausgabe, "a", encoding="utf-8") as out:
        for z in ex.map(lambda mg: modul(args, *mg), todo):
            out.write(json.dumps(z, ensure_ascii=False) + "\n"); out.flush(); n += 1
            if z["fehler"] or n % 25 == 0: P(f"{n}/{len(todo)} Module, {time.time()-t0:.0f}s" + (f" | FEHLER {z['modul_id']}: {z['fehler']}" if z["fehler"] else ""))
    P(f"fertig: {n} Module in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
