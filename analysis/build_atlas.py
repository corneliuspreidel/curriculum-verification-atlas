"""Build the data file for the interactive atlas in docs/.

Usage:  python analysis/build_atlas.py   (run validation.py first)
Writes: docs/data/atlas.json

The atlas computes every indicator in the browser from a compact module-level
table, so readers can combine filters freely. Records are aggregated to modules;
no learning-outcome text is included.
"""
import json

import pandas as pd

from common import DATA, LEXICON, PHASES, RESULTS, ROOT, load_programmes, load_units

OUT = ROOT / "docs" / "data" / "atlas.json"

SUBJECT_LABELS = {
    "structural_engineering": "Structural engineering",
    "mechanics_structural_analysis": "Mechanics and structural analysis",
    "geotechnics": "Geotechnics",
    "materials_building_physics": "Materials and building physics",
    "water_environment": "Water and environment",
    "transport_infrastructure": "Transport and infrastructure",
    "construction_management_law": "Construction management and law",
    "mathematics_sciences": "Mathematics and sciences",
    "computing_informatics": "Computing and informatics",
    "architecture_building_design": "Architecture and building design",
    "projects_internship_thesis": "Projects, internship, thesis",
    "key_skills": "Key skills",
    "other": "Other",
}
STATE_ALIASES = {"Freie Hansestadt Bremen": "Bremen"}
COMPULSORY = {"compulsory": 0, "elective": 1, "unclear": 2}


def bits(flags) -> int:
    return sum(1 << i for i, f in enumerate(flags) if f)


def main():
    u = load_units()
    programmes = load_programmes()
    programmes["federal_state"] = programmes.federal_state.replace(STATE_ALIASES)
    coded = set(u.handbook_id)
    programmes["analysed"] = programmes.handbook_id.isin(coded)

    # Handbooks: attributes of the first programme that uses them.
    hb = (programmes[programmes.analysed].sort_values("programme_id")
          .groupby("handbook_id")
          .agg(degree=("degree_level", "first"), itype=("institution_type", "first"), state=("federal_state", "first"),
               rating=("verification_rating", "first"), year=("handbook_year", "first"), programmes=("programme_id", "size"))
          .reset_index())
    states = sorted(programmes.federal_state.dropna().unique())
    subjects = list(SUBJECT_LABELS)
    hb_index = {h: i for i, h in enumerate(hb.handbook_id)}

    # Modules: one row per module with coded outcomes.
    lex_cols = list(LEXICON)
    g = u.groupby("module_id")
    mod = pd.DataFrame({
        "h": g.handbook_id.first().map(hb_index),
        "c": g.compulsory.first().map(COMPULSORY).fillna(2).astype(int),
        "s": g.subject_area.first().map({k: i for i, k in enumerate(subjects)}).fillna(subjects.index("other")).astype(int),
        "d": g.digital.first().astype(int),
        "n": g.size(),
    })
    mod["main"] = [bits(r) for r in zip(*(g[f"main_{p}"].any() for p in PHASES))]
    mod["anyp"] = [bits(r) for r in zip(*(g[f"any_{p}"].any() for p in PHASES))]
    mod["l2"] = [bits(r) for r in zip(*(g[f"lvl2_{p}"].any() for p in PHASES))]
    mod["lex"] = [bits(r) for r in zip(*(g[c].any() for c in lex_cols))]
    counts = u.groupby(["module_id", "main_phase"]).size().unstack(fill_value=0).reindex(columns=range(6), fill_value=0)
    mod = mod.join(counts.rename(columns=lambda c: f"k{int(c)}"))
    mod = mod.dropna(subset=["h"]).astype(int)

    validation = json.loads((RESULTS / "validation.json").read_text(encoding="utf-8"))
    institutions = pd.read_csv(DATA / "institutions.csv")
    institutions["federal_state"] = institutions.federal_state.replace(STATE_ALIASES)

    atlas = {
        "meta": {
            "reference_date": "2026-10-01",
            "programmes_in_scope": int(len(programmes)),
            "institutions_in_scope": int(programmes.institution.nunique()),
            "programmes_analysed": int(programmes.analysed.sum()),
            "institutions_analysed": int(programmes[programmes.analysed].institution.nunique()),
            "handbooks": int(len(hb)),
            "modules": int(len(mod)),
            "sentences": int(len(u)),
        },
        "phases": [PHASES[p] for p in PHASES],
        "lexicon": [LEXICON[c] for c in lex_cols],
        "subjects": [SUBJECT_LABELS[k] for k in subjects],
        "states": states,
        "handbooks": {
            "degree": hb.degree.tolist(),
            "itype": hb.itype.tolist(),
            "state": [states.index(s) if s in states else -1 for s in hb.state],
            "rating": hb.rating.tolist(),
            "year": [None if pd.isna(y) else int(y) for y in hb.year],
            "programmes": hb.programmes.astype(int).tolist(),
        },
        "modules": {c: mod[c].tolist() for c in ["h", "c", "s", "d", "n", "main", "anyp", "l2", "lex"] + [f"k{i}" for i in range(6)]},
        "frame": [
            {"state": s, "in_scope": int((programmes.federal_state == s).sum()), "analysed": int(((programmes.federal_state == s) & programmes.analysed).sum())}
            for s in states
        ],
        "institutions": [
            {"name": r.institution, "location": r.location, "lat": None if pd.isna(r.lat) else r.lat, "lon": None if pd.isna(r.lon) else r.lon,
             "in_scope": int(r.programmes_in_scope), "analysed": int(r.programmes_analysed)}
            for r in institutions.itertuples()
        ],
        "validation": {
            "test": {m: {k: r[k] for k in ("n", "agreement", "kappa", "kappa_weighted", "kappa_edge")} | {"cross_check": r["per_phase"]["3"] if "3" in r["per_phase"] else r["per_phase"][3]}
                     for m, r in validation["test"].items()},
            "model_vs_model": validation["model_vs_model"]["all test sentences"],
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(atlas, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.0f} kB): {len(hb)} handbooks, {len(mod)} modules")


if __name__ == "__main__":
    main()
