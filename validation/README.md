# Validation data

| File | Content |
|---|---|
| `gold_standard_codes.csv` | 300 sentences coded by a trained human coder blind to model output: `unit_id`, `split` (`dev` / `test`), `stratum` and `weight` (N_h / n_h), `main_phase`, `other_phases`, `level`, `unclear`, `ai_reference` |
| `model_outputs/test_qwen4.jsonl` | Qwen 4, frozen prompt, test set (one run) |
| `model_outputs/test_gemma4.jsonl` | Gemma 4, frozen prompt, test set (one run) |
| `model_outputs/dev_qwen4.jsonl` | Qwen 4, base prompt, development set |
| `model_outputs/dev_qwen4_reasoning.jsonl` | Qwen 4 with reasoning mode, development set |
| `model_outputs/dev_gemma4.jsonl` | Gemma 4, base prompt, development set |
| `models.md` | model files, checksums and runtime settings |

Model outputs contain one JSON record per module call with the codes of all sentences of the module (`einheit_id` = `unit_id`, `taetigkeiten` = activities, `haupt` = main phase, `weitere` = other phases, `niveau` = level, `unklar` = unclear, `ki` = AI reference) and the response time. The verbatim evidence quoted by the model has been removed. Sentences of the gold standard are a subset of the sentences in these modules.

Agreement statistics are computed by `analysis/validation.py` and reported in `results/VALIDATION.md`.
