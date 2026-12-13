# Codebuch v4 – Lernergebnisse nach dem GVA-Kompetenzprofil

Stand: 11.12.2026 · gilt für Lauf 2 (LLM) · Änderungen gegenüber v3 sind mit **[v4]** markiert.
Kodiereinheit: ein Lernergebnissatz. Kodiert wird nur, was im Satz steht.

## Vorgehen je Satz (für Mensch und Modell identisch)
1. **Tätigkeiten:** Welche der fünf Tätigkeiten verlangt der Satz ausdrücklich? Alle zutreffenden angeben (Mehrfachauswahl). Keine → `[]` (= Phase 0).
2. **Hauptphase** wird NICHT vom Modell gewählt, sondern per Regel berechnet: höchste genannte Tätigkeit (1 < 2 < 3 < 4 < 5); keine → 0. **[v4]**
3. **Niveau** der Hauptphase nach Signalwörtern: 3, 2, 1 oder 0 = kein Hinweis.
4. **Unklar:** Fragment ohne erkennbare Handlung (kein Verb), reine Formalia („Erwerb eines Scheins“).
5. **KI:** nur bei ausdrücklicher Nennung (KI, künstliche Intelligenz, maschinelles Lernen, neuronale Netze, LLM, generative KI).

## Tätigkeiten
| Nr | Tätigkeit | zählt | zählt nicht |
|---|---|---|---|
| 1 | Aufgabe klären | Zweck, Anforderungen, Randbedingungen, Problemstellung, Zielkonflikte, Anforderungsstand (Normenlage) erfassen, ermitteln, analysieren, klären, strukturieren; Projektziele definieren | **[v4]** Rechengrößen ermitteln (Lasten, Spannungen, Schnittgrößen, Erddruck), dimensionieren, bemessen, Bauteile/Bewehrung wählen, Pläne/Zeitpläne erstellen → 2; Informationen recherchieren, sich einarbeiten → 0 |
| 2 | Ergebnis erarbeiten | berechnen, bemessen, dimensionieren, entwerfen, konstruieren, modellieren, planen, erstellen, Größen ermitteln, Verfahren anwenden, Versuche/Messungen durchführen | Wissen über Verfahren („kennen Verfahren zur Bemessung“) → 0 |
| 3 | Gegenprüfen | an einem Ergebnis eine Kontrolle ausführen oder wählen: verifizieren, validieren, plausibilisieren, gegenrechnen, überschlägig prüfen, kontrollieren, gegen Anforderungen/Normen prüfen, Ergebnisse vergleichen (Methodenvergleich), Nachweis führen | Überblick über Qualitätssicherung → 0; Versuche, die ein Ergebnis erst erzeugen → 2 |
| 4 | Beurteilen | Gültigkeit, Eignung, Qualität eines fachlichen Ergebnisses, einer Lösung, Maßnahme, eines Zustands beurteilen, bewerten, interpretieren, abwägen, kritisch einordnen; Entscheidungen vorbereiten | eigenes Wissen/Lernstand bewerten, Arbeitsprozess reflektieren → 0 |
| 5 | Entscheiden, dokumentieren | entscheiden, begründet auswählen, festlegen, freigeben, verantworten; Ergebnisse/Nachweise nachvollziehbar dokumentieren | **[v4]** präsentieren, vorstellen, Bericht/Arbeit verfassen, Ergebnisse darstellen, kommunizieren, diskutieren, verteidigen (Vortrag) → 0, sofern keine Entscheidung genannt ist |

## Regeln
- **R1** Hauptphase = höchste genannte Tätigkeit; alle übrigen sind „weitere“. Wissensverben neben einer Tätigkeit zählen nicht: **[v4]** „verstehen und anwenden“ → nur Tätigkeit 2, nicht 0.
- **R6** Allgemeine Kompetenzen (Teamarbeit, Kommunikation, Präsentieren, wissenschaftliches Schreiben, Recherche, sich einarbeiten, Reflexion des eigenen Lernens) → keine Tätigkeit (0), außer der Satz verlangt ausdrücklich eine Tätigkeit an einem fachlichen Ergebnis.
- **R7** Niveau nach stärkstem Signal: 3 = neuartig, unbekannt, Zielkonflikt, widersprüchlich, unvollständig, unter Unsicherheit · 2 = selbstständig, eigenständig, begründet, eigenverantwortlich · 1 = nach Anleitung, nach Norm/Verfahren, anhand, einfach, grundlegend, standardisiert · 0 = kein Hinweis.
- Englische Sätze werden genauso kodiert.

## Anker (aus Handbüchern; Lösung)
- „Die Studierenden verstehen die Grundlagen des Projektmanagements und können diese erläutern.“ → [] (0)
- „Anforderungen nach DIN 18041 ermitteln und Nachhallzeiten berechnen“ → [1,2] → 2, Niveau 1
- „Erddruckverteilungen bei einfachen Randbedingungen … ermitteln“ → [2] → 2, Niveau 1
- **[v4]** „Baukonstruktionen zu dimensionieren …“ → [2] → 2
- **[v4]** „für einfache Stahlbetonbauteile eine Betonstahlbewehrung zu wählen, die die Konstruktionsregeln nach DIN EN 1992-1-1 einhält“ → [2] → 2, Niveau 1
- „das Berechnungskonzept anhand numerischer Beispielrechnungen verifizieren“ → [3] → 3, Niveau 1
- „Die Studierenden können die Ergebnisse von FEM-Berechnungen auf Plausibilität überprüfen sowie zweckdienlich auswerten“ → [3,4] → 4
- „Tauwassergefahr … nach DIN 4108-3 beurteilen“ → [4] → 4, Niveau 1
- „Risiken und Störungen im Bauablauf zu beurteilen und geeignete Gegenmaßnahmen zu entwickeln“ → [2,4] → 4, Niveau 0
- „Alternativen eigenständig zu bewerten und sich zwischen Alternativen zu entscheiden“ → [4,5] → 5, Niveau 2
- „eigene Nachweise nachvollziehbar dokumentieren“ → [5] → 5
- **[v4]** „die Ergebnisse Ihrer Arbeit in geeigneter Form darstellen und präsentieren“ → [] (0)
- **[v4]** „einen zusammenhängenden Bericht verfassen“ → [] (0)
- „Sie können Modelle für neuartige Fragestellungen selbstständig aufbauen, bewerten und validieren.“ → [2,3,4] → 4, Niveau 3

## Ausgabe (JSON je Satz)
`{"taetigkeiten":[…], "niveau":0-3, "unklar":true|false, "ki":true|false, "beleg":"kurzes wörtliches Zitat der entscheidenden Wendung"}`
Hauptphase und „weitere“ berechnet das Skript.
