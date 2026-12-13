# Pipeline

These scripts document how the data were collected, extracted and coded. They are published for transparency; re-running them requires re-retrieving the handbooks from their sources (`data/handbooks.csv`) and a local language-model server. Paths refer to the working layout of the original run (`data/01_rahmen/`, `data/04_pdf/`, …); comments are in German.

| Stage | Script | Purpose |
|---|---|---|
| 1 Frame | `01_rahmen_aus_elias.py` | build the frame from the accreditation database export; rule-based scope |
| | `01b_llm_klassifikation.py`, `01d_rahmen_final.py` | local model classifies borderline programmes; merge into the final frame |
| 3 Candidates | `03a_domains.py` | official institution websites (Wikidata) |
| | `03b_crawl.py` | polite crawl (robots.txt, ≥ 2 s per host) for handbook links |
| | `03c_zuordnung.py`, `03d_llm_bewertung.py` | match links to programmes; local model rates candidates |
| 4 Download | `04_download.py` | retrieval with provenance (URL, date, SHA-256) |
| 5 Verification | `05a_text_merkmale.py`, `05b_llm_pruefung.py`, `05c_ampel.py` | text features, model check of type/programme/degree/version, traffic-light rating |
| 7 Extraction | `07b_extraktion.py`, `07c_extraktion_pruefen.py` | modules and learning outcomes with verbatim check; review interface for the audit |
| 8 Units | `08a_einheiten.py` | split outcomes into sentences and bullet points |
| 9 Enrichment and coding | `09a_anreicherung.py` | subject area, teaching/assessment forms, digital and AI reference |
| | `09b_llm_kodierung_v4.py` | coding with the frozen prompt (unchanged since freeze, see `validation/models.md`) |
| | `09c_datensatz.py` | assemble the analysis tables |
| | `local_llm.py` | minimal client for the local model server |

Dependencies: see `requirements-pipeline.txt` in the repository root.
