# Method

## 1 Sampling frame

The frame is the export of the national database of accredited study programmes of the German Accreditation Council (25,979 records). A keyword filter, followed by a local language model for borderline cases, retained 807 construction-related entries. Of these, 501 accredited bachelor and master programmes at 113 institutions in civil engineering and closely related fields (environmental, water, transport, construction engineering and management) were valid on the reference date of 1 October 2026 (`scope`: `core` or `related`). Architecture and urban planning are excluded.

## 2 Retrieval and verification of handbooks

For each programme, candidate documents were collected by crawling the official website of the institution (respecting a minimum delay per host) and by web search, then downloaded with source URL, retrieval date and SHA-256 hash. A local language model checked each document against seven criteria; the result is a traffic-light rating per programme (`verification_rating`):

1. official domain of the institution
2. document type is a module handbook
3. programme name matches
4. degree matches
5. version or examination regulation identified
6. most recent version among the candidates
7. completeness (not assessed automatically)

Green requires criteria 1–6 and a single unambiguous candidate; yellow marks an unclear version or several candidates; red marks an uncertain type or programme. A random audit of 40 programmes confirmed the assignment in 40 cases. Several programmes (e.g. full-time and dual variants) can share one handbook.

## 3 Extraction

Local language models segmented each handbook into modules (name, credits, compulsory status, semester, learning outcomes, content, teaching and assessment forms). Learning outcomes were checked verbatim against the page text (similarity score 0–100); an audit of 20 modules found no errors. Learning outcomes were split into sentences and bullet points (`pipeline/08a_einheiten.py`). Modules without learning outcomes and secondary entries are excluded from the analysis.

## 4 Coding

See [`codebook/README.md`](codebook/README.md). Model: Qwen 4 35B-A3B (open weights, 3-bit quantisation, checksums in [`validation/models.md`](validation/models.md)), served by llama.cpp on a single 32 GB GPU; temperature 0, fixed seed, reasoning mode off, structured JSON output, one call per module with all of its sentences. Requests were processed in parallel; a serial control run reproduced 96 % of main phases.

Each module was additionally enriched by a local model with subject area, normalised teaching and assessment forms, digital reference and AI reference (`pipeline/09a_anreicherung.py`). Keyword flags (`kw_*`) and the dictionary flags for building blocks (`lex_*`, patterns in `analysis/lexicon_patterns.json`) are deterministic.

## 5 Validation

The gold standard consists of 300 sentences drawn from the full corpus and stratified by the phase assigned in an earlier pilot run, so that rare categories are well represented (`stratum`, with weights N_h / n_h). A trained coder coded all sentences blind to model output, ticking every required activity as the model does. The sentences were split into a development set (98) and a test set (202), stratified with a fixed seed. The prompt was revised at most three times on the development set and then frozen. On the development set, Qwen 4 was compared with Gemma 4 26B-A4B and with its own reasoning mode. The frozen prompt was run once on the test set with each of the two models. Results: [`results/VALIDATION.md`](results/VALIDATION.md).

## 6 Aggregation

The analysis unit for programmes is the handbook. Per handbook and phase: at least one outcome with that main phase (in any module, in a compulsory module, at level ≥ 2), and the share of modules with such an outcome. For the gap to the target profile, the highest level per phase across compulsory modules is compared with the target, counting a phase present without a level signal as level 1. 95 % intervals come from a cluster bootstrap over handbooks. Sensitivity analyses restrict the corpus to green-rated handbooks and to versions from 2022 onwards, and vary the target profiles.

### Correction for misclassification

The share of learning-outcome sentences coded as cross-checking (phase 3) is corrected with the held-out test set (`analysis/correction.py`, output `results/correction.json`). For each phase k the model assigns, the share of sentences the human coder placed in phase 3 is estimated from the test sentences the model coded as k, weighted with the stratum weights of the gold standard, and combined with the corpus distribution of model codes. Observed share 1.4 %, corrected share 1.6 % (95 % bootstrap CI 0.1–4.4 %). The stratum-weighted share of phase 3 in the human codes alone is 2.1 % (0.4–5.1 %). An unweighted correction yields 3.6 %; it over-represents the oversampled strata and is not used.
