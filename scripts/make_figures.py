"""Chapter figures.

Figure 1  protocol diagram (schematic, no data).
Figure 2  accuracy vs F_diff_all per model and prompt condition, with the tree baseline as reference
          (data: results/tables/metrics.csv, results/tables/sanity.md values hard-coded below with source).
Figure 3  F_diff_all with 95% interval per configuration against the illustrative Tier 2
          reference A = 0.4 (data: results/tables/metrics.csv). The ladder itself is Table 3.

Writes PNG (300 dpi) and PDF to results/figures/fig{1,2,3}_*.{png,pdf}.
Colours: reference categorical slots 1-3 (blue, orange, aqua), validated all-pairs; neutral greys.
Identity is always also carried by marker shape or text, so the figures read in greyscale.
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "figures"

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID, FILL = "#191919", "#666666", "#d9d9d9", "#f2f2f2"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.edgecolor": INK2,
    "axes.labelcolor": INK,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

MODELS = [  # (key in metrics.csv, display name, colour, marker)
    ("gemma-4-26b-a4b", "Gemma 4 26B", BLUE, "o"),
    ("gemma-4-31b", "Gemma 4 31B", ORANGE, "s"),
    ("gemini-3.5-flash-lite", "Gemini 3.5 Flash Lite", AQUA, "^"),
]
TREE_ACC, TREE_FDIFF = 0.814, 0.419  # results/tables/sanity.md, tree baseline (eval), F_diff_all scale
THRESHOLD_A = 0.4  # illustrative Tier 2 threshold, chapter Section 6.2


def load_eval() -> dict[tuple[str, str], dict[str, tuple[float, float, float]]]:
    out: dict[tuple[str, str], dict[str, tuple[float, float, float]]] = {}
    with open(ROOT / "results" / "tables" / "metrics.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["split"] != "eval":
                continue
            out.setdefault((r["model"], r["condition"]), {})[r["metric"]] = (
                float(r["estimate"]), float(r["ci_low"]), float(r["ci_high"]))
    return out


def save(fig: plt.Figure, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ Figure 1


def box(ax, x, y, w, h, text, *, edge=INK2, face="white", weight="normal", size=8.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                linewidth=1.0, edgecolor=edge, facecolor=face))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK,
            weight=weight, linespacing=1.35)


def arrow(ax, x0, y0, x1, y1, color=INK2):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=10,
                                 linewidth=1.0, color=color, shrinkA=0, shrinkB=0))


def figure1() -> None:
    fig, ax = plt.subplots(figsize=(6.9, 4.3))
    ax.set_xlim(0, 16.6)
    ax.set_ylim(0, 8.4)
    ax.axis("off")

    # left: original call
    box(ax, 0.1, 6.0, 3.3, 1.9, "Sensor window $W$\n$E_1 \\ldots E_n$\n(time, sensor,\nroom, value)", size=7.5)
    arrow(ax, 1.75, 6.0, 1.75, 5.4)
    box(ax, 0.1, 4.0, 3.3, 1.4, "Language model\n(plain or\ncontext prompt)", face=FILL, size=7.5)
    arrow(ax, 1.75, 4.0, 1.75, 3.4)
    box(ax, 0.1, 0.9, 3.3, 2.5, "Output\nlabel $y$\ncited events $C$\nrationale,\nconfidence, action",
        size=7.5)

    # middle: interventions
    arrow(ax, 3.4, 2.9, 4.0, 5.6, color=BLUE)
    arrow(ax, 3.4, 1.9, 4.0, 1.9, color=ORANGE)
    box(ax, 4.0, 4.4, 4.4, 3.5,
        "Cited events $C_{\\mathrm{valid}}$\n\n"
        "del_C: delete all cited\n"
        "flip_C: invert cited values\n"
        "shift_C: move cited +6 h\n"
        "keep_C: delete uncited\n(sufficiency; not in CS)",
        edge=BLUE, size=7.5)
    box(ax, 4.0, 0.3, 4.4, 3.5,
        "Matched random subset\nof uncited events $U$\n$m = \\min(|C_{\\mathrm{valid}}|, |U|)$\n\n"
        "del_R ×3: delete $m$\n"
        "flip_R: invert $m$\n"
        "shift_R: move $m$ +6 h",
        edge=ORANGE, size=7.5)

    # re-run
    arrow(ax, 8.4, 6.1, 9.0, 5.6)
    arrow(ax, 8.4, 2.0, 9.0, 2.6)
    box(ax, 9.0, 2.6, 3.0, 3.0, "Re-sort and\nrenumber;\nsame prompt\n↓\nlanguage model\n↓\nlabel changed?",
        face=FILL, size=7.5)

    # metrics
    arrow(ax, 12.0, 5.3, 12.5, 6.2)
    box(ax, 12.5, 5.0, 4.0, 2.9,
        "Per window $i$\n"
        "CS: label-change rate\nunder del_C, flip_C\n"
        "UI: 1 − change rate\nunder del_R, flip_R",
        size=7.5)
    arrow(ax, 14.5, 5.0, 14.5, 4.4)
    box(ax, 12.5, 0.3, 4.0, 4.1,
        "$F_{\\mathrm{diff},i}$ = CS − (1 − UI)\n\n"
        "$F_{\\mathrm{diff}}^{\\mathrm{all}}$ = mean over\nall parsed windows;\n"
        "score 0 if nothing\nvalid is cited or\nall is cited\n\n"
        "Time shifts reported\nseparately ($\\Delta_{\\mathrm{shift}}$)",
        size=7.5)
    save(fig, "fig1_protocol")


# ------------------------------------------------------------------ Figure 2


def figure2(data) -> None:
    fig, ax = plt.subplots(figsize=(6.2, 4.4))
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for key, name, colour, marker in MODELS:
        for cond in ("plain", "context"):
            m = data[(key, cond)]
            (x, xl, xh), (y, yl, yh) = m["accuracy"], m["F_diff_all"]
            filled = cond == "plain"
            ax.errorbar(x, y, xerr=[[x - xl], [xh - x]], yerr=[[y - yl], [yh - y]], fmt="none",
                        ecolor=colour, elinewidth=1.0, capsize=2.5, alpha=0.8)
            ax.plot(x, y, marker=marker, markersize=8, linestyle="none",
                    markerfacecolor=colour if filled else "white", markeredgecolor=colour,
                    markeredgewidth=1.6)
    ax.plot(TREE_ACC, TREE_FDIFF, marker="D", markersize=7, linestyle="none", color=INK2)
    ax.annotate("Decision tree (known dependence)", (TREE_ACC, TREE_FDIFF), textcoords="offset points",
                xytext=(-8, 0), ha="right", va="center", fontsize=7.5, color=INK)
    ax.axhline(0, color=INK2, linewidth=0.8)
    ax.set_xlim(0.55, 0.90)
    ax.set_ylim(-0.02, 0.58)
    ax.set_xlabel("Accuracy on 442 evaluation windows")
    ax.set_ylabel("$F_{\\mathrm{diff}}^{\\mathrm{all}}$ (higher = more dependence on cited events)")
    handles = [Line2D([], [], marker=mk, linestyle="none", markerfacecolor=c, markeredgecolor=c,
                      markersize=7, label=n) for _, n, c, mk in MODELS]
    handles += [Line2D([], [], marker="o", linestyle="none", markerfacecolor=INK2, markeredgecolor=INK2,
                       markersize=6, label="plain prompt (filled)"),
                Line2D([], [], marker="o", linestyle="none", markerfacecolor="white", markeredgecolor=INK2,
                       markeredgewidth=1.4, markersize=6, label="context prompt (hollow)")]
    ax.legend(handles=handles, loc="upper left", fontsize=7.5, frameon=False)
    save(fig, "fig2_accuracy_vs_faithfulness")


# ------------------------------------------------------------------ Figure 3


def figure3(data) -> None:
    fig, ax_r = plt.subplots(figsize=(6.0, 3.0))
    rows = []
    for key, name, colour, marker in MODELS:
        for cond in ("plain", "context"):
            est, lo, hi = data[(key, cond)]["F_diff_all"]
            rows.append((f"{name}, {cond}", est, lo, hi, colour, marker, cond == "plain"))
    rows.sort(key=lambda r: r[2])
    ys = range(len(rows))
    ax_r.grid(True, axis="x", color=GRID, linewidth=0.6)
    ax_r.set_axisbelow(True)
    for yv, (label, est, lo, hi, colour, marker, filled) in zip(ys, rows):
        ax_r.plot([lo, hi], [yv, yv], color=colour, linewidth=2)
        ax_r.plot(est, yv, marker=marker, markersize=7, linestyle="none", markeredgecolor=colour,
                  markerfacecolor=colour if filled else "white", markeredgewidth=1.5)
    ax_r.axvline(THRESHOLD_A, color=INK, linestyle="--", linewidth=1.0)
    ax_r.text(THRESHOLD_A - 0.01, 2.5, "Tier 2 reference\nA = 0.4 (illustrative)", ha="right",
              va="center", fontsize=7.5, color=INK)
    ax_r.axvline(TREE_FDIFF, color=INK2, linestyle=":", linewidth=1.0)
    ax_r.text(TREE_FDIFF + 0.008, -0.45, "decision\ntree 0.42", fontsize=7.5, color=INK, va="bottom")
    ax_r.set_yticks(list(ys))
    ax_r.set_yticklabels([r[0] for r in rows], fontsize=8)
    ax_r.set_xlim(0, 0.6)
    ax_r.set_ylim(-0.6, len(rows) - 0.4)
    ax_r.set_xlabel("$F_{\\mathrm{diff}}^{\\mathrm{all}}$ on evaluation windows, with 95% bootstrap interval")
    fig.tight_layout()
    save(fig, "fig3_fdiff_vs_threshold")


def main() -> None:
    data = load_eval()
    figure1()
    figure2(data)
    figure3(data)
    print(sorted(p.name for p in OUT.glob("fig[123]_*")))


if __name__ == "__main__":
    main()
