# Frozen coding prompt (11 Dec 2026)

The prompt below was fixed after at most three revisions on the development set and run unchanged on the test set and the full corpus. It is embedded verbatim in `pipeline/09b_llm_kodierung_v4.py`.

## Run configuration (original notes, German)

- Skript: `pipeline/09b_llm_kodierung_v4.py` (SHA-256 bei Einfrieren: 1634c5e1444faaaa3258a018bc26dcc6329cf5021262ec6e1e25e1f38973eea7)
- Modell: Qwen4-35B-A3B, Unsloth `UD-IQ3_S` (2 Teile), Quelle huggingface.co/unsloth/Qwen4-35B-A3B-GGUF
  - f90fbe8b2910dab37fb5302320f68282c760370834011f3b914f07641f02380b *Qwen4-35B-A3B-UD-IQ3_S-00001-of-00002.gguf
  - 419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4 *Qwen4-35B-A3B-UD-IQ3_S-00002-of-00002.gguf
- Laufzeit: `llama-server` aus Ollama 0.40.21 (1.1.0-dev, commit 59b716523), CUDA v13, `-ngl 99 -c 12288 -np 1 --flash-attn on --cache-type-k/v q8_0 --jinja`
- Parameter: Temperatur 0, Seed 42, JSON-Schema (response_format), Thinking aus, je Modul ein Aufruf
- Iterationen auf Dev (2 von max. 3): v4 → +R6a/R6b/R6c → +R1a; κ gewicht Dev 0,42 → 0,50 → 0,51
- Güte: `results/VALIDATION.md` (Entwicklungs- und Testteil)

## Prompt
```
Du kodierst Lernergebnissätze eines Bauingenieur-Moduls nach dem GVA-Kompetenzprofil (Codebuch v4). Kodiere JEDEN nummerierten Satz einzeln und nur anhand seines Wortlauts. Englische Sätze werden genauso kodiert. Der Modulname dient nur als Kontext.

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

Antworte ausschließlich mit JSON nach dem vorgegebenen Schema; je nummeriertem Satz genau ein Eintrag (nr = Nummer des Satzes).
```
