# Codebook

The full codebook (German, as used for coding) is in [`CODEBUCH_v4_de.md`](CODEBUCH_v4_de.md); the frozen model prompt that implements it is in [`coding_prompt_frozen.md`](coding_prompt_frozen.md). This page summarises both in English.

## Unit of analysis

One learning-outcome sentence (or bullet point) of a module, coded in the context of the module name. Model and human coders follow the same procedure.

## Procedure

1. **Activities.** List every activity the sentence explicitly requires that corresponds to one of the five phases (multiple choice). Sentences that only require knowledge, understanding or generic skills receive none.
2. **Main phase.** The highest listed phase (rule R1). It is derived by a script, never chosen by the coder. All other listed phases are recorded as secondary.
3. **Level** of the main phase, by signal words: 3 = novel, conflicting, incomplete, under uncertainty · 2 = independently, justified, on one's own responsibility · 1 = guided, by a standard or procedure, simple · 0 = no signal.
4. **Unclear** for fragments without an identifiable activity or pure formalities.
5. **AI reference** only for explicit mentions of AI, machine learning, neural networks, LLMs or generative AI.

## Phases

| Phase | Counts | Does not count |
|---|---|---|
| 1 Clarify task | capture, determine, analyse or structure purpose, requirements, boundary conditions, goal conflicts, the applicable state of standards | determining computational quantities (→ 2); researching information (→ none) |
| 2 Produce result | calculate, design, dimension, construct, model, plan, create, apply methods, run tests or measurements | knowing about methods (→ none) |
| 3 Cross-check | perform or choose a check on a result: verify, validate, plausibility-check, recalculate, rough check, check against requirements or codes, compare methods, perform code-compliance verification (*Nachweis*) | overview of quality assurance (→ none); tests that generate a result (→ 2) |
| 4 Judge | judge validity, suitability or quality of a technical result, solution, measure or condition; interpret, weigh, prepare decisions | assessing literature or one's own learning (→ none) |
| 5 Decide, document | decide, select with reasons, specify, release, take responsibility, document results or verifications traceably | presenting, reporting, discussing without a decision (→ none) |

## Boundary rules added during development

- **R6a** Judging (4) only for technical results; assessing literature, sources or the relevance of topics does not count.
- **R6b** Group work, presenting or communicating is neither deciding (5) nor cross-checking (3).
- **R6c** Mastering, knowing or organising is not producing (2).
- **R1a** Analysing a situation, an existing structure, a problem or requirements in order to understand the task is clarifying (1), not producing (2).

## Target profiles

| Phase | Bachelor | Master |
|---|---|---|
| 1 Clarify task | 2 | 3 |
| 2 Produce result | 2 | 3 |
| 3 Cross-check | 1 | 3 |
| 4 Judge | 1 | 2 |
| 5 Decide, document | 1 | 2 |

The targets are normative. `analysis/results.py` reports attainment for these targets and for two alternative scenarios (master at level 2 throughout; level 1 throughout).
