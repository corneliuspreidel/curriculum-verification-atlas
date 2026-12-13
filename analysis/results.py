"""Compute all results reported in the paper from the published data.

Usage:  python analysis/results.py
Writes: results/results.json and results/RESULTS.md
"""
import json

import pandas as pd

from common import (EDGE_PHASES, LEXICON, PHASES, RESULTS, TARGETS, cluster_bootstrap,
                    highest_level, load_modules, load_units, share_of_handbooks)


def pct(x: float) -> float:
    return round(100 * x, 1)


def coverage(u: pd.DataFrame) -> dict:
    """RQ1: share of handbooks addressing each phase."""
    out = {}
    for p, name in PHASES.items():
        out[name] = {
            "any_module_main": pct(share_of_handbooks(u, f"main_{p}")),
            "any_module_incl_secondary": pct(share_of_handbooks(u, f"any_{p}")),
            "compulsory_module": pct(share_of_handbooks(u, f"main_{p}", u.is_compulsory)),
            "level_2_or_higher": pct(share_of_handbooks(u, f"lvl2_{p}")),
        }
    return out


def depth(u: pd.DataFrame) -> dict:
    per_module = u.groupby(["handbook_id", "module_id"]).agg(edge=("edge", "any"), cross=("main_3", "any"))
    edge_share = per_module.edge.groupby("handbook_id").mean()
    cross_share = per_module.cross.groupby("handbook_id").mean()
    phases_present = u.groupby("handbook_id")[[f"main_{p}" for p in PHASES]].any()
    ci_any = cluster_bootstrap(u, lambda x: share_of_handbooks(x, "main_3"))
    ci_comp = cluster_bootstrap(u, lambda x: share_of_handbooks(x, "main_3", x.is_compulsory))
    return {
        "all_five_phases": pct(phases_present.all(axis=1).mean()),
        "at_least_four_phases": pct((phases_present.sum(axis=1) >= 4).mean()),
        "edge_modules_median": pct(edge_share.median()),
        "edge_modules_iqr": [pct(edge_share.quantile(.25)), pct(edge_share.quantile(.75))],
        "cross_check_modules_median": pct(cross_share.median()),
        "cross_check_modules_iqr": [pct(cross_share.quantile(.25)), pct(cross_share.quantile(.75))],
        "cross_check_sentence_share": pct(u.main_3.mean()),
        "cross_check_any_ci95": [pct(ci_any[0]), pct(ci_any[1])],
        "cross_check_compulsory_ci95": [pct(ci_comp[0]), pct(ci_comp[1])],
    }


def lexicon(u: pd.DataFrame) -> dict:
    return {label: {"any_module": pct(share_of_handbooks(u, col)),
                    "compulsory": pct(share_of_handbooks(u, col, u.is_compulsory))}
            for col, label in LEXICON.items()}


def gap(u: pd.DataFrame) -> dict:
    """RQ2: attainment of target profiles, with sensitivity to the targets themselves."""
    scenarios = {
        "main": TARGETS,
        "master_level_2_throughout": {**TARGETS, "Master": {p: 2 for p in PHASES}},
        "level_1_throughout": {d: {p: 1 for p in PHASES} for d in TARGETS},
    }
    out = {"distribution_compulsory": {}, "scenarios": {}}
    for degree in TARGETS:
        out["distribution_compulsory"][degree] = {
            PHASES[p]: {str(k): pct(v) for k, v in highest_level(u, degree, p).value_counts(normalize=True).sort_index().items()}
            for p in PHASES}
    for name, targets in scenarios.items():
        out["scenarios"][name] = {}
        for degree, target in targets.items():
            reached = pd.DataFrame({p: highest_level(u, degree, p) >= target[p] for p in PHASES})
            out["scenarios"][name][degree] = {
                "n_handbooks": int(len(reached)),
                "per_phase": {PHASES[p]: pct(reached[p].mean()) for p in PHASES},
                "full_profile": pct(reached.all(axis=1).mean()),
            }
    for degree in TARGETS:
        x = u[u.degree_level == degree]
        out.setdefault("degree_comparison", {})[degree] = {PHASES[p]: pct(share_of_handbooks(x, f"main_{p}")) for p in PHASES}
    return out


def where(u: pd.DataFrame) -> dict:
    modules = u.groupby("module_id").agg(
        subject=("subject_area", "first"), digital=("digital", "max"), assessment=("assessment_forms", "first"),
        **{f"p{p}": (f"main_{p}", "any") for p in PHASES}, edge=("edge", "any"))
    subject = modules.groupby("subject").agg(n=("edge", "size"), cross_check=("p3", "mean"), judge=("p4", "mean"), edge=("edge", "mean"))
    subject = subject[subject.n >= 150].sort_values("cross_check", ascending=False)
    digital = modules.groupby("digital").agg(n=("edge", "size"), **{PHASES[p]: (f"p{p}", "mean") for p in PHASES}, edge=("edge", "mean"))
    assessment = modules.groupby(modules.assessment.astype(str)).agg(n=("edge", "size"), cross_check=("p3", "mean"), edge=("edge", "mean"))
    assessment = assessment[assessment.n >= 150].sort_values("edge", ascending=False)
    ai = u[u.ai_reference]
    return {
        "subject_areas": {k: {"n": int(r.n), "cross_check": pct(r.cross_check), "judge": pct(r.judge), "edge": pct(r.edge)} for k, r in subject.iterrows()},
        "digital_vs_other": {("digital" if k else "other"): {c: (int(v) if c == "n" else pct(v)) for c, v in r.items()} for k, r in digital.iterrows()},
        "assessment_forms": {k: {"n": int(r.n), "cross_check": pct(r.cross_check), "edge": pct(r.edge)} for k, r in assessment.iterrows()},
        "ai_sentences": int(len(ai)),
        "ai_handbooks": int(ai.handbook_id.nunique()),
        "ai_sentences_phase_3_to_5": int(ai.edge.sum()),
    }


def sensitivity(u: pd.DataFrame) -> dict:
    subsets = {
        "all": u,
        "green_rated_only": u[u.verification_rating == "green"],
        "handbooks_2022_or_later": u[~(u.handbook_year <= 2021)],
    }
    return {name: {"n_handbooks": int(x.handbook_id.nunique()), **{PHASES[p]: pct(share_of_handbooks(x, f"main_{p}")) for p in PHASES}}
            for name, x in subsets.items()}


def corpus(u: pd.DataFrame) -> dict:
    m = load_modules()
    return {
        "handbooks": int(u.handbook_id.nunique()),
        "modules_with_coded_outcomes": int(u.module_id.nunique()),
        "outcome_sentences_coded": int(len(u)),
        "modules_total": int(len(m)),
        "compulsory_status": {k: pct(v) for k, v in m.compulsory.value_counts(normalize=True).items()},
        "main_phase_distribution": {str(int(k)): pct(v) for k, v in u.main_phase.value_counts(normalize=True).sort_index().items()},
    }


def to_markdown(r: dict) -> str:
    lines = ["# Results", "", "Generated by `analysis/results.py` from the published data. Shares are percentages of module handbooks unless stated otherwise.", ""]
    c = r["corpus"]
    lines += [f"Corpus: {c['handbooks']} handbooks, {c['modules_with_coded_outcomes']:,} modules with coded outcomes, {c['outcome_sentences_coded']:,} outcome sentences.", "",
              "## Coverage per phase (RQ1)", "", "| Phase | any module | incl. secondary activity | compulsory module | level ≥ 2 |", "|---|---|---|---|---|"]
    for k, v in r["coverage"].items():
        lines.append(f"| {k} | {v['any_module_main']} | {v['any_module_incl_secondary']} | {v['compulsory_module']} | {v['level_2_or_higher']} |")
    d = r["depth"]
    lines += ["", f"All five phases: {d['all_five_phases']} % · at least four: {d['at_least_four_phases']} %  ",
              f"Modules with an outcome in phases 3–5 per programme: median {d['edge_modules_median']} % (IQR {d['edge_modules_iqr'][0]}–{d['edge_modules_iqr'][1]})  ",
              f"Modules with cross-checking per programme: median {d['cross_check_modules_median']} % (IQR {d['cross_check_modules_iqr'][0]}–{d['cross_check_modules_iqr'][1]})  ",
              f"Cross-checking anywhere, 95 % CI: {d['cross_check_any_ci95'][0]}–{d['cross_check_any_ci95'][1]} · in compulsory modules: {d['cross_check_compulsory_ci95'][0]}–{d['cross_check_compulsory_ci95'][1]}", "",
              "## Building blocks in explicit wording", "", "| Building block | any module | compulsory |", "|---|---|---|"]
    for k, v in r["lexicon"].items():
        lines.append(f"| {k} | {v['any_module']} | {v['compulsory']} |")
    lines += ["", "## Gap to target profiles (RQ2)", ""]
    for scen, degs in r["gap"]["scenarios"].items():
        lines.append(f"**Scenario `{scen}`**  ")
        for deg, v in degs.items():
            per = ", ".join(f"{k} {x}" for k, x in v["per_phase"].items())
            lines.append(f"{deg} (n = {v['n_handbooks']}): full profile {v['full_profile']} % · per phase: {per}  ")
        lines.append("")
    lines += ["## Sensitivity", "", "| Subset | handbooks | " + " | ".join(PHASES.values()) + " |", "|---" * (len(PHASES) + 2) + "|"]
    for k, v in r["sensitivity"].items():
        lines.append(f"| {k} | {v['n_handbooks']} | " + " | ".join(str(v[p]) for p in PHASES.values()) + " |")
    return "\n".join(lines) + "\n"


def main():
    u = load_units()
    r = {"corpus": corpus(u), "coverage": coverage(u), "depth": depth(u), "lexicon": lexicon(u),
         "gap": gap(u), "where": where(u), "sensitivity": sensitivity(u)}
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "results.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    (RESULTS / "RESULTS.md").write_text(to_markdown(r), encoding="utf-8")
    print(to_markdown(r))


if __name__ == "__main__":
    main()
