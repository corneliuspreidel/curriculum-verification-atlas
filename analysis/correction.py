"""Share of cross-checking outcomes corrected for misclassification.

The share of learning-outcome sentences whose main phase is 3 (cross-check)
is observed on the model codes of the full corpus. It is corrected with the
held-out test set of the gold standard:

    corrected share = sum_k  P(model = k) * P(human = 3 | model = k)

P(model = k) is taken from the corpus, P(human = 3 | model = k) from the
test sentences the model coded as k. Because the gold standard was drawn
stratified by the phase of an earlier pilot run, the conditional shares are
weighted with the stratum weights (N_h / n_h). The unweighted variant is
reported for comparison only; it over-represents the oversampled strata.
As a model-free check, the stratum-weighted share of phase 3 in the human
codes is given as well. Confidence intervals: bootstrap over test sentences
(2,000 resamples, seed 42). Sentences the human coder marked as unclear are
excluded.

Output: results/correction.json (referenced in METHOD.md).
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PHASE = 3
B = 2000


def load_test(model="qwen4"):
    gold = pd.read_csv(ROOT / "validation/gold_standard_codes.csv")
    pred = {}
    with open(ROOT / f"validation/model_outputs/test_{model}.jsonl", encoding="utf-8") as f:
        for line in f:
            for s in json.loads(line)["saetze"]:
                pred[s["einheit_id"]] = s["haupt"]
    t = gold[(gold.split == "test") & ~gold.unclear].copy()
    t["model"] = t.unit_id.map(pred)
    return t.dropna(subset=["model"])


def corrected(t, share, weighted):
    est = 0.0
    for k, sk in share.items():
        sub = t[t.model == k]
        if sub.empty:
            continue
        w = sub.weight if weighted else pd.Series(1.0, index=sub.index)
        est += sk * (w * (sub.main_phase == PHASE)).sum() / w.sum()
    return est


def human_share(t):
    return (t.weight * (t.main_phase == PHASE)).sum() / t.weight.sum()


def main():
    t = load_test()
    codes = pd.read_csv(ROOT / "data/outcome_codes.csv", low_memory=False)
    codes = codes[codes.status == "ok"]
    share = codes.main_phase.value_counts(normalize=True)
    observed = float(share.get(PHASE, 0.0))

    rng = np.random.default_rng(42)
    boot = {"weighted": [], "unweighted": [], "human": []}
    for _ in range(B):
        s = t.iloc[rng.integers(0, len(t), len(t))]
        boot["weighted"].append(corrected(s, share, True))
        boot["unweighted"].append(corrected(s, share, False))
        boot["human"].append(human_share(s))

    def ci(v):
        return [round(100 * float(np.percentile(v, 2.5)), 1), round(100 * float(np.percentile(v, 97.5)), 1)]

    out = {
        "phase": PHASE,
        "test_sentences": int(len(t)),
        "observed_share_pct": round(100 * observed, 2),
        "corrected_weighted_pct": round(100 * corrected(t, share, True), 2),
        "corrected_weighted_ci95": ci(boot["weighted"]),
        "corrected_unweighted_pct": round(100 * corrected(t, share, False), 2),
        "corrected_unweighted_ci95": ci(boot["unweighted"]),
        "human_weighted_pct": round(100 * human_share(t), 2),
        "human_weighted_ci95": ci(boot["human"]),
    }
    (ROOT / "results/correction.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k, v in out.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    main()
