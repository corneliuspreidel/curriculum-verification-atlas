"""Draw the result figures of the paper from results/results.json.

Usage:  python analysis/figures.py
Writes: results/figures/coverage.{pdf,png} and results/figures/target_profiles.{pdf,png}
"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from common import PHASES, RESULTS, TARGETS  # noqa: E402

OUT = RESULTS / "figures"
L1, L2, L3, NONE = "#a9bfea", "#2b59c3", "#151e3d", "#e6eaf2"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"], "font.size": 8,
                     "axes.edgecolor": "#8a8a8a", "axes.linewidth": .6, "xtick.color": "#444", "ytick.color": "#444", "pdf.fonttype": 42})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}", bbox_inches="tight", pad_inches=.02, dpi=300)
    plt.close(fig)


def coverage(r):
    cov = r["coverage"]
    labels = [f"{p} {n}" for p, n in PHASES.items()]
    series = [("any_module_main", L1, "≥1 outcome, any module"), ("compulsory_module", L2, "≥1 in a compulsory module"), ("level_2_or_higher", L3, "≥1 at level ≥2")]
    fig, ax = plt.subplots(figsize=(3.25, 2.15))
    y, h = np.arange(len(labels))[::-1], .26
    for k, (key, color, label) in enumerate(series):
        vals = [cov[n][key] for n in PHASES.values()]
        ax.barh(y + h - k * h, vals, height=h * .88, color=color, label=label)
        for yi, v in zip(y, vals):
            ax.text(v + 1, yi + h - k * h, f"{v:.0f}", va="center", fontsize=6.3)
    ax.set_yticks(y, labels)
    ax.set_xlim(0, 108)
    ax.set_xlabel("Share of programmes (%)")
    ax.xaxis.grid(True, color="#ececec", lw=.5)
    ax.set_axisbelow(True)
    ax.axhspan(1.5, 2.5, color="#f3f3f3", zorder=-1)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(.42, -.2), ncol=2, frameon=False, fontsize=6.5, handlelength=1.2, columnspacing=.8)
    save(fig, "coverage")


def target_profiles(r):
    dist = r["gap"]["distribution_compulsory"]
    reach = r["gap"]["scenarios"]["main"]
    fig, axs = plt.subplots(1, 2, figsize=(6.9, 1.9), sharey=True)
    colors, names = [NONE, L1, L2, L3], ["none", "level 1", "level 2", "level 3"]
    for ax, degree in zip(axs, TARGETS):
        for i, (p, name) in enumerate(PHASES.items()):
            shares = [dist[degree][name].get(str(k), 0) for k in range(4)]
            bottom = 0
            for k, s in enumerate(shares):
                ax.bar(i, s, bottom=bottom, width=.62, color=colors[k], edgecolor="white", linewidth=1.2, label=names[k] if i == 0 else None)
                bottom += s
            ax.text(i, 102, f"target L{TARGETS[degree][p]}\n{reach[degree]['per_phase'][name]:.0f}% reach", ha="center", va="bottom", fontsize=6.3)
        ax.set_xticks(range(5), [f"{p}\n{n.split(',')[0]}" for p, n in PHASES.items()], fontsize=7)
        ax.set_ylim(0, 125)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_title(f"{degree} (n = {reach[degree]['n_handbooks']})", fontsize=8, loc="left", pad=2)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axs[0].set_ylabel("Programmes (%)")
    axs[1].legend(loc="center left", bbox_to_anchor=(1.01, .45), frameon=False, fontsize=6.8,
                  title="Highest level in\ncompulsory modules", title_fontsize=6.8, reverse=True)
    save(fig, "target_profiles")


if __name__ == "__main__":
    results = json.loads((RESULTS / "results.json").read_text(encoding="utf-8"))
    coverage(results)
    target_profiles(results)
    print("figures written to", OUT.relative_to(RESULTS.parent))
