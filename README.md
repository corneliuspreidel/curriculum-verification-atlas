# Curriculum Verification Atlas

**How AI-ready is civil engineering education?** This repository measures how far the intended learning outcomes of accredited civil engineering programmes in Germany cover the competences that AI-assisted engineering work requires: clarifying the task, cross-checking results, judging their validity and deciding responsibly.

It contains the coded data, the codebook and frozen coding prompt, the validation against blind human coding, the analysis scripts behind every number of the accompanying paper, and an interactive atlas for exploring the coded data.

[![Data: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-2b59c3)](LICENSE-DATA.md) [![Code: MIT](https://img.shields.io/badge/code-MIT-151e3d)](LICENSE)

**Atlas:** [`docs/`](docs/index.html) – to run it locally: `python -m http.server -d docs 8000`, then open <http://localhost:8000>.

Author names are withheld while the accompanying paper is under double-blind review.

---

## Key findings

| | |
|---|---|
| Corpus | 253 programmes at 68 institutions (half of the 501 programmes in scope), 231 module handbooks, 59,435 coded learning-outcome sentences |
| Breadth | 68 % of programmes address all five phases; judging appears in 98 %, deciding in 88 % |
| Depth | cross-checking appears somewhere in 82 % of programmes, in a compulsory module in 51 %, at level ≥ 2 in 27 %; it concerns a median of 5 % of a programme's modules |
| Building blocks | an independent or alternative check is named in 5 % of programmes, reviewing results produced by others in 2 %, separating declared values from evidence in none |
| Gap | 15 % of bachelor and no master programme reach the proposed target profile; the master gap persists when the targets are lowered |
| Validation | two open-weight models reach κ = 0.60 (six-class main phase) and κ = 0.70–0.71 (phases 3–5 vs. rest) against blind human coding on a held-out test set, and κ = 0.77 against each other |

In short: students learn to judge results, but rarely to verify them independently, and almost never to check results they did not produce themselves.

## Repository structure

```
├── data/                 coded corpus (CSV, no full texts)
├── validation/           gold standard and raw model outputs
├── codebook/             codebook (German original, English summary) and frozen prompt
├── pipeline/             scripts of the data collection and coding pipeline
├── analysis/             scripts that reproduce all results, figures and the atlas data
├── results/              generated results (Markdown, JSON, figures)
├── docs/                 atlas (static site for GitHub Pages)
├── METHOD.md             method in detail
├── CITATION.cff          how to cite
├── LICENSE               MIT (code)
└── LICENSE-DATA.md       CC BY 4.0 (data and documentation)
```

## Reproducing the results

Python ≥ 3.10.

```bash
pip install -r requirements.txt
make all          # or run the four scripts below in this order
```

| Script | Output |
|---|---|
| `analysis/validation.py` | `results/VALIDATION.md`, `results/validation.json` – agreement with the gold standard and between models |
| `analysis/results.py` | `results/RESULTS.md`, `results/results.json` – coverage, depth, gap to targets, subject areas, sensitivity analyses |
| `analysis/figures.py` | `results/figures/` – result figures |
| `analysis/build_atlas.py` | `docs/data/atlas.json` – module-level data for the atlas |

To view the atlas locally: `python -m http.server -d docs 8000` and open <http://localhost:8000>.

`results.py` uses a cluster bootstrap over handbooks (300 resamples, fixed seed); a full run takes about a minute.

## Data

All tables are UTF-8 CSV with a header row. The data dictionary is in [`data/README.md`](data/README.md).

| File | Rows | Content |
|---|---|---|
| `data/programmes.csv` | 501 | programmes in scope with institution, degree, federal state, handbook link and verification rating |
| `data/institutions.csv` | 113 | institutions with location and number of programmes in scope / analysed |
| `data/handbooks.csv` | 1,341 | retrieved documents with source URL, retrieval date and SHA-256 |
| `data/modules.csv` | 13,839 | modules with credits, compulsory status, subject area, teaching and assessment forms |
| `data/outcome_codes.csv` | 59,448 | codes per learning-outcome sentence: activities, main phase, level, AI reference, dictionary flags |
| `validation/gold_standard_codes.csv` | 300 | human reference codes with development/test split and stratum weights |

**Not included.** The module handbooks and the wording of their learning outcomes are not redistributed, because they are copyrighted by the issuing institutions. Every record links to its public source (`data/handbooks.csv`) and the identifiers allow re-attaching the texts after re-retrieval.

The repository contains no text from the module handbooks: no files, no learning-outcome sentences, only links, hashes, identifiers and codes. Details and third-party sources: [LICENSE-DATA.md](LICENSE-DATA.md).

## Method in brief

The sampling frame is the national database of accredited programmes. For each programme the current module handbook was located on official websites, retrieved with provenance and checked; local language models segmented the handbooks into modules and learning outcomes, and every outcome was matched verbatim against the source. An open-weight language model running on local hardware coded each outcome sentence against a written codebook with five phases and three levels; the main phase is derived by rule, not by the model. The coding prompt was developed on 98 human-coded sentences, frozen, and tested once on 202 held-out sentences, with a second model as robustness check. Details: [`METHOD.md`](METHOD.md).

## Interpretation and limits

Module handbooks describe the intended curriculum, not teaching practice. Compulsory status is unknown for a third of modules, so figures for compulsory modules are lower bounds. Levels are the least reliable code and should be read as indicative. The target profiles are normative. The atlas and the results report aggregates; they are not suited to rank individual programmes or institutions.

## Citation

Please cite the paper and the dataset as given in [`CITATION.cff`](CITATION.cff).

## The atlas

The atlas is a static page that recomputes figures in the browser from `docs/data/atlas.json`. Choose a measure (process phase or verification activity), a unit (programmes, modules, learning outcomes) and filters (degree, institution type, federal state, compulsory status, subject area, digital modules). Each key figure is shown with its definition and the number of cases it rests on; federal states with fewer than five handbooks are marked. Figures can be collected under *My figures* and exported as CSV or Markdown, and every view has a permalink. The atlas describes the data; it does not rate programmes.

## FAIR

| Principle | Implementation |
|---|---|
| Findable | Citation metadata in `CITATION.cff`, `codemeta.json` and `.zenodo.json`; archived release with DOI on Zenodo (on publication) |
| Accessible | Public repository, plain CSV and JSON, no login |
| Interoperable | Frictionless Data Package (`datapackage.json`) with field types, keys and descriptions; data dictionary in `data/README.md` |
| Reusable | Licences per component (MIT, CC BY 4.0, dl-de/by-2-0), method in `METHOD.md`, every number reproducible with `make` |

## Licence

Code: [MIT](LICENSE). Data, codebook, results and documentation: [CC BY 4.0](LICENSE-DATA.md). Federal state boundaries in `docs/assets/germany_states.geojson`: © GeoBasis-DE / BKG, licensed under the Data licence Germany – attribution – version 2.0 (dl-de/by-2-0). The atlas bundles D3 (ISC licence, see `docs/assets/vendor/d3-LICENSE.txt`).
