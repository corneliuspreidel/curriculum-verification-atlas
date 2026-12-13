# Data dictionary

All files: UTF-8, comma-separated, header row. Lists inside a cell are separated by `;`. Booleans are `True`/`False`. Missing values are empty.

Keys: `programmes.handbook_id` = `handbooks.handbook_id` = `modules.handbook_id`; `modules.module_id` = `outcome_codes.module_id`. Several programmes can share one handbook.

## programmes.csv – programmes in scope (501)

| Column | Description |
|---|---|
| `programme_id` | identifier in the national accreditation database |
| `institution`, `programme`, `degree` | as registered |
| `degree_level` | `Bachelor`, `Master`, `Diploma`, `other` |
| `scope` | `core` (civil engineering) or `related` (environmental, water, transport, construction engineering and management) |
| `institution_type` | `university` or `university of applied sciences` (rule based on the institution name) |
| `federal_state` | federal state of the main campus; empty for distance-learning and international programmes |
| `verification_rating` | `green`, `yellow` or `red`, see METHOD.md § 2 |
| `handbook_year` | year of the handbook version as stated in the document |
| `handbook_id` | handbook used for the programme (empty if none) |
| `extraction_status` | `extracted`, `no_reliable_document`, `html_only_not_extracted`, `not_yet_extracted` |
| `handbook_url` | public source of the handbook |

A programme counts as analysed if its handbook contributes coded learning outcomes (253 programmes, 231 handbooks).

## institutions.csv – institutions in scope (113)

`institution`, `location` (main campus city), `lat`, `lon` (city coordinates, for mapping only), `federal_state`, `programmes_in_scope`, `programmes_analysed`.

## handbooks.csv – retrieved documents (1,341)

`handbook_id` (16-character hash plus file extension), `sha256` of the retrieved file, `source_url`, `retrieved` (timestamp), `pages`, `extracted` (used for module extraction).

## modules.csv – extracted modules (13,839)

| Column | Description |
|---|---|
| `module_id` | `<first 8 characters of programme_id>-<running number in the handbook>` |
| `handbook_id`, `programme_id` | handbook and main programme |
| `module_name` (empty if longer than 120 characters), `name_withheld`, `ects`, `semester` | as stated in the handbook |
| `compulsory` | `compulsory`, `elective` or `unclear` |
| `has_outcomes` | module states learning outcomes |
| `secondary_entry` | entry without learning outcomes and with unclear status (e.g. partial examinations); excluded from all analyses |
| `subject_area` | one of `structural_engineering`, `mechanics_structural_analysis`, `geotechnics`, `materials_building_physics`, `water_environment`, `transport_infrastructure`, `construction_management_law`, `mathematics_sciences`, `computing_informatics`, `architecture_building_design`, `projects_internship_thesis`, `key_skills`, `other` (local language model) |
| `teaching_forms`, `assessment_forms` | normalised lists, e.g. `lecture;exercise`, `written_exam;oral_exam` (local language model) |
| `digital_reference` | `none`, `software_use`, `bim_modelling`, `programming_data_analysis`, `other_digital` (local language model) |
| `ai_reference` | `none`, `subject`, `tool`, `object_of_checking` (local language model) |
| `kw_ai`, `kw_bim`, `kw_digital`, `kw_plausibility` | deterministic keyword flags on name, outcomes and content; `kw_digital` defines "digital modules" in the analysis |

## outcome_codes.csv – coded learning-outcome sentences (59,448)

| Column | Description |
|---|---|
| `unit_id` | `<module_id>-<sentence number>` |
| `module_id` | module |
| `status` | `ok` or `missing` (13 sentences without a valid model response) |
| `activities` | phases required by the sentence (`;`-list of 1–5, empty = knowledge or generic skills only) |
| `main_phase` | highest listed phase (0 = none), derived by rule |
| `other_phases` | remaining listed phases |
| `level` | 0 = no signal, 1–3 = level of the main phase |
| `unclear` | fragment without identifiable activity |
| `ai_reference` | explicit reference to AI |
| `lex_*` | dictionary flags for building blocks of verification (patterns in `analysis/lexicon_patterns.json`): plausibility, independent check, software output, others' results, method limits, declared vs. evidence |

Phases: 1 clarify task · 2 produce result · 3 cross-check · 4 judge · 5 decide, document. Model: Qwen 4 35B-A3B with the frozen prompt in `codebook/`.

## target_profiles.csv

Target level per phase and degree level (bachelor 2/2/1/1/1, master 3/3/3/2/2).
