"""Shared definitions and data loading for all analysis scripts.

The unit of analysis for programmes is the module handbook: several accredited
programmes (e.g. full-time and dual variants) can share one handbook, so every
programme-level indicator is computed per handbook.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
VALIDATION = ROOT / "validation"
RESULTS = ROOT / "results"

PHASES = {1: "Clarify task", 2: "Produce result", 3: "Cross-check", 4: "Judge", 5: "Decide, document"}
EDGE_PHASES = (3, 4, 5)

# Target profiles: required level per phase for bachelor and master graduates.
TARGETS = {
    "Bachelor": {1: 2, 2: 2, 3: 1, 4: 1, 5: 1},
    "Master": {1: 3, 2: 3, 3: 3, 4: 2, 5: 2},
}

LEXICON = {
    "lex_plausibility": "Plausibility or rough check",
    "lex_method_limits": "Limits of methods",
    "lex_software_output": "Check software output",
    "lex_independent_check": "Independent or alternative check",
    "lex_others_results": "Review others' results",
    "lex_declared_vs_evidence": "Separate declaration and evidence",
}


def _parse_phases(value: str) -> set[int]:
    """Parse a ';'-separated list of phases such as '2;4' (also tolerates '2.0')."""
    out = set()
    for part in value.split(";"):
        try:
            out.add(int(float(part)))
        except ValueError:
            pass
    return out


def _bool(series: pd.Series) -> pd.Series:
    return series.astype(str).str.lower().isin(["true", "1", "yes"])


def load_programmes() -> pd.DataFrame:
    return pd.read_csv(DATA / "programmes.csv", low_memory=False)


def load_modules() -> pd.DataFrame:
    m = pd.read_csv(DATA / "modules.csv", low_memory=False)
    m = m[~_bool(m.secondary_entry)].copy()
    m["digital"] = _bool(m.kw_digital)
    return m


def load_units() -> pd.DataFrame:
    """Coded learning-outcome sentences joined with module and handbook attributes."""
    codes = pd.read_csv(DATA / "outcome_codes.csv", low_memory=False)
    modules = load_modules()
    codes = codes[codes.module_id.isin(modules.module_id) & (codes.status == "ok")].copy()
    codes = codes.merge(
        modules[["module_id", "handbook_id", "compulsory", "subject_area", "assessment_forms", "digital"]],
        on="module_id", how="left",
    )
    handbooks = (
        load_programmes()
        .dropna(subset=["handbook_id"])
        .drop_duplicates("handbook_id")[["handbook_id", "degree_level", "institution_type", "verification_rating", "handbook_year"]]
    )
    u = codes.merge(handbooks, on="handbook_id", how="left")
    u["level"] = u.level.fillna(0)
    u["activities_set"] = u.activities.fillna("").astype(str).apply(_parse_phases)
    for p in PHASES:
        u[f"main_{p}"] = u.main_phase == p
        u[f"any_{p}"] = u[f"main_{p}"] | u.activities_set.apply(lambda s, p=p: p in s)
        u[f"lvl2_{p}"] = u[f"main_{p}"] & (u.level >= 2)
    u["edge"] = u.main_phase.isin(EDGE_PHASES)
    u["is_compulsory"] = u.compulsory == "compulsory"
    for col in LEXICON:
        u[col] = _bool(u[col])
    u["ai_reference"] = _bool(u.ai_reference)
    return u


def share_of_handbooks(u: pd.DataFrame, flag: str, subset: pd.Series | None = None) -> float:
    """Share of handbooks with at least one sentence where `flag` is true (optionally within `subset`)."""
    handbooks = u.handbook_id.unique()
    x = u if subset is None else u[subset]
    return float(x.groupby("handbook_id")[flag].any().reindex(handbooks, fill_value=False).mean())


def cluster_bootstrap(u: pd.DataFrame, statistic, n: int = 300, seed: int = 1) -> tuple[float, float]:
    """95 % interval of `statistic(u)` from resampling handbooks with replacement."""
    rng = np.random.default_rng(seed)
    groups = {h: g for h, g in u.groupby("handbook_id")}
    ids = np.array(list(groups))
    values = []
    for _ in range(n):
        sample = rng.choice(ids, len(ids))
        resampled = pd.concat([groups[h].assign(handbook_id=f"{h}#{i}") for i, h in enumerate(sample)])
        values.append(statistic(resampled))
    lo, hi = np.percentile(values, [2.5, 97.5])
    return float(lo), float(hi)


def highest_level(u: pd.DataFrame, degree: str, phase: int, compulsory_only: bool = True, implicit_level_one: bool = True) -> pd.Series:
    """Highest level per handbook for a phase (main phase), 0 if the phase is absent.

    With `implicit_level_one`, a phase that is present without a level signal counts as level 1.
    """
    x = u[u.degree_level == degree]
    handbooks = x.handbook_id.unique()
    if compulsory_only:
        x = x[x.is_compulsory]
    levels = x[x[f"main_{phase}"]].groupby("handbook_id")["level"].max().reindex(handbooks)
    if implicit_level_one:
        return levels.apply(lambda v: 0 if pd.isna(v) else max(1, int(v)))
    return levels.fillna(0).astype(int)
