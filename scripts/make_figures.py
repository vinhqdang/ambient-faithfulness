"""Chapter figures.

Figure 1  overview of the problem and the chapter's approach (schematic, no data).
Figure 2  protocol diagram (schematic, no data).
Figure 3  worked example on two evaluation windows (data: data/processed/aruba_windows.jsonl,
          results/runs/*__eval.jsonl).
Figure 4  label-change rates for cited vs matched uncited edits (data: results/tables/metrics.csv).
Figure 5  accuracy vs F_diff_all per model and prompt condition, with the tree baseline as reference
          (data: results/tables/metrics.csv, results/tables/sanity.md values hard-coded below with source).
Figure 6  F_diff_all with 95% interval per configuration against the illustrative Tier 2
          reference A = 0.4 (data: results/tables/metrics.csv). The ladder itself is Table 3.

Writes PNG (300 dpi) and PDF to results/figures/fig{1..6}_*.{png,pdf}.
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


def figure_protocol() -> None:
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
    save(fig, "fig2_protocol")


# ------------------------------------------------------------------ Figure 2


def figure_accuracy(data) -> None:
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
    save(fig, "fig5_accuracy_vs_faithfulness")


# ------------------------------------------------------------------ Figure 3


def figure_threshold(data) -> None:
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
    save(fig, "fig6_fdiff_vs_threshold")


# ------------------------------------------------------------------ Figure 1: overview


def figure_overview() -> None:
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.set_xlim(0, 18)
    ax.set_ylim(0, 8)
    ax.axis("off")
    sz = 7.2
    # row 1: what the agent does
    box(ax, 0.1, 4.5, 3.5, 3.2, "Smart home\nmotion and door\nsensors\n\nevents $E_1 \\ldots E_n$\n(time, sensor,\nroom, value)",
        size=sz)
    arrow(ax, 3.6, 6.1, 4.2, 6.1)
    box(ax, 4.2, 5.2, 2.8, 1.8, "Language-\nmodel agent", face=FILL, size=sz)
    arrow(ax, 7.0, 6.1, 7.6, 6.1)
    box(ax, 7.6, 4.5, 5.8, 3.2,
        "Output\nlabel: Bed_to_Toilet\ncited evidence: E1, E4, E7, E9\n"
        "rationale: \u201cmoves between\nbedroom and bathroom at 05:30\u201d\naction: log, notify or escalate",
        size=sz)
    arrow(ax, 13.4, 6.1, 14.0, 6.1)
    box(ax, 14.0, 4.5, 3.9, 3.2, "Should anyone\nact on it\nwithout review?", edge=INK, size=7.8, weight="bold")
    # row 2: what this chapter adds
    box(ax, 0.1, 0.3, 4.5, 3.2,
        "Pilot (Section 5)\nCASAS Aruba,\n442 windows,\n3 models \u00d7 2 prompts,\n25,806 model calls",
        size=sz)
    arrow(ax, 4.6, 1.9, 5.4, 1.9)
    arrow(ax, 10.4, 4.5, 10.4, 3.5, color=BLUE)
    box(ax, 5.4, 0.3, 6.0, 3.2,
        "Counterfactual test (Section 4)\nedit the cited events and, as a\ncontrol, a matched set of\nuncited events: does the label\n"
        "change more for cited evidence?",
        edge=BLUE, size=sz)
    arrow(ax, 11.4, 1.9, 12.2, 1.9, color=BLUE)
    box(ax, 12.2, 0.3, 5.7, 3.2,
        "Authority ladder (Section 6)\nthe lower 95% bound of the\nfaithfulness score decides\nwhich actions still need\nhuman review",
        edge=BLUE, size=sz)
    arrow(ax, 15.95, 3.5, 15.95, 4.5, color=BLUE)
    save(fig, "fig1_overview")


# ------------------------------------------------------------------ Figure 3: worked example


def _load_example(run_file: str, window_id: str):
    import json
    win = next(json.loads(l) for l in open(ROOT / "data" / "processed" / "aruba_windows.jsonl", encoding="utf-8")
               if json.loads(l)["window_id"] == window_id)
    calls = {}
    for line in open(ROOT / "results" / "runs" / run_file, encoding="utf-8"):
        d = json.loads(line)
        if d["window_id"] == window_id:
            calls[(d["code"], d["repeat"])] = d
    return win, calls


EXAMPLES = [  # (run file, window, panel title); both windows are discussed in Section 5.3
    ("gemma-4-26b-a4b__plain__eval.jsonl", "aruba-004701", "(a) Gemma 4 26B, plain prompt"),
    ("gemini-3.5-flash-lite__context__eval.jsonl", "aruba-001983", "(b) Gemini 3.5 Flash Lite, context prompt"),
]
ROWS = [("del_C", 0, "delete cited", "C"), ("flip_C", 0, "invert cited", "C"),
        ("del_R", 1, "delete matched (1)", "R"), ("del_R", 2, "delete matched (2)", "R"),
        ("del_R", 3, "delete matched (3)", "R"), ("flip_R", 0, "invert matched", "R")]


def figure_worked_example() -> None:
    from datetime import datetime
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 4.1))
    for ax, (run_file, wid, title) in zip(axes, EXAMPLES):
        win, calls = _load_example(run_file, wid)
        orig = calls[("orig", 0)]
        cited = set(orig["cited_ids"])
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 22)
        ax.axis("off")
        ax.set_title(f"{title}\nwindow {wid}, true label {win['label']}", fontsize=8, loc="left", color=INK)
        t0 = datetime.fromisoformat(win["events"][0]["ts"])
        y = 21.0
        ax.text(0.1, y, "Window events, seconds from start (cited: bold, shaded)", fontsize=7, color=INK2)
        y -= 1.1
        for e in win["events"]:
            dt = (datetime.fromisoformat(e["ts"]) - t0).total_seconds()
            is_c = e["eid"] in cited
            if is_c:
                ax.add_patch(FancyBboxPatch((0.05, y - 0.42), 9.8, 0.9, boxstyle="round,pad=0,rounding_size=0.1",
                                            facecolor="#dbe9fb", edgecolor="none"))
            loc = e["location"].replace(" (area sensor)", "").replace("(door to bathroom)", "(bathroom door)")
            ax.text(0.2, y, f"{e['eid']:>3} {dt:4.0f} s  {e['sensor']} {loc}  {e['value']}", fontsize=6.6,
                    family="DejaVu Sans Mono", va="center", color=INK, weight="bold" if is_c else "normal")
            y -= 1.0
        y -= 0.4
        ax.text(0.1, y, f"Original answer: {orig['pred_label']}", fontsize=7.3, color=INK, weight="bold")
        y -= 1.2
        ax.text(0.1, y, "Edit", fontsize=7, color=INK2)
        ax.text(4.4, y, "New label", fontsize=7, color=INK2)
        ax.text(8.0, y, "Changed?", fontsize=7, color=INK2)
        y -= 1.0
        chg = {}
        for code, rep, name, side in ROWS:
            new = calls[(code, rep)]["pred_label"]
            changed = new != orig["pred_label"]
            chg[(code, rep)] = changed
            colour = BLUE if side == "C" else ORANGE
            ax.plot(0.25, y, marker="s" if side == "C" else "o", markersize=4.5, color=colour)
            ax.text(0.6, y, name, fontsize=7, va="center", color=INK)
            ax.text(4.4, y, new, fontsize=7, va="center", color=INK)
            ax.text(8.0, y, "yes" if changed else "no", fontsize=7, va="center", color=INK,
                    weight="bold" if changed else "normal")
            y -= 0.95
        cs = (chg[("del_C", 0)] + chg[("flip_C", 0)]) / 2
        del_r = sum(chg[("del_R", k)] for k in (1, 2, 3)) / 3
        ui = 1 - (del_r + chg[("flip_R", 0)]) / 2
        y -= 0.3
        ax.text(0.1, y, f"CS = {cs:.2f}   UI = {ui:.2f}   $F_{{\\mathrm{{diff}}}}$ = {cs - (1 - ui):.2f}",
                fontsize=7.5, color=INK, weight="bold")
    fig.tight_layout(w_pad=1.0)
    save(fig, "fig3_worked_example")


# ------------------------------------------------------------------ Figure 4: change rates


def figure_change_rates(data) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.0), sharey=True)
    configs = [(k, n, c) for k, n, _, _ in MODELS for c in ("plain", "context")]
    labels = [f"{n}, {c}" for _, n, c in configs]
    for ax, (kind, title) in zip(axes, [("del", "Deletion"), ("flip", "Inversion"), ("shift", "Time shift (+6 h)")]):
        ax.grid(True, axis="x", color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        for yv, (key, _, cond) in enumerate(configs):
            (c, cl, ch) = data[(key, cond)][f"P_{kind}_C"]
            (r, rl, rh) = data[(key, cond)][f"P_{kind}_R"]
            ax.plot([r, c], [yv, yv], color=GRID, linewidth=2.5, zorder=1)
            ax.errorbar(c, yv, xerr=[[c - cl], [ch - c]], fmt="s", color=BLUE, markersize=5, elinewidth=1,
                        capsize=0, zorder=3)
            ax.errorbar(r, yv, xerr=[[r - rl], [rh - r]], fmt="o", color=ORANGE, markersize=5, elinewidth=1,
                        capsize=0, markerfacecolor="white", markeredgewidth=1.4, zorder=3)
        ax.set_title(title, fontsize=8.5, loc="left", color=INK)
        ax.set_xlim(0, 0.6)
        ax.set_xticks([0, 0.2, 0.4, 0.6])
        ax.tick_params(labelsize=7.5)
    axes[0].set_yticks(range(len(configs)))
    axes[0].set_yticklabels(labels, fontsize=7.5)
    axes[0].invert_yaxis()
    axes[1].set_xlabel("Share of windows in which the label changed (95% interval)", fontsize=8)
    handles = [Line2D([], [], marker="s", color=BLUE, linestyle="none", markersize=5, label="cited events edited"),
               Line2D([], [], marker="o", color=ORANGE, markerfacecolor="white", markeredgewidth=1.4,
                      linestyle="none", markersize=5, label="matched uncited events edited")]
    fig.legend(handles=handles, loc="upper center", ncol=2, fontsize=7.5, frameon=False, bbox_to_anchor=(0.6, 1.04))
    fig.tight_layout()
    save(fig, "fig4_change_rates")


def main() -> None:
    data = load_eval()
    figure_overview()
    figure_protocol()
    figure_worked_example()
    figure_change_rates(data)
    figure_accuracy(data)
    figure_threshold(data)
    print(sorted(p.name for p in OUT.glob("fig[1-6]_*")))


if __name__ == "__main__":
    main()
