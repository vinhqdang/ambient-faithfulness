"""Analysis of run files: tables, comparisons, figures and failure examples."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from harfaith.config import repo_path  # noqa: E402
from harfaith.metrics import (  # noqa: E402
    DISPLAY_ORDER,
    mcnemar_exact,
    paired_bootstrap_diff,
    per_class_table,
    repeat_agreement,
    summarize_cell,
    window_table,
)
from harfaith.windows import read_windows_jsonl, render_events  # noqa: E402

# Okabe-Ito colour-blind-safe palette
COND_COLOURS = {"plain": "#0072B2", "context": "#E69F00"}
CONTRAST_COLOURS = {"delta_del": "#0072B2", "delta_flip": "#009E73", "delta_shift": "#CC79A7"}
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*"]


@dataclass(frozen=True)
class Cell:
    model: str
    condition: str
    split: str

    @property
    def label(self) -> str:
        return f"{self.model} / {self.condition} ({self.split})"


def parse_run_name(stem: str) -> tuple[str, str, str, str]:
    parts = stem.split("__")
    if len(parts) < 3:
        raise ValueError(f"unexpected run file name {stem}")
    suffix = parts[3] if len(parts) > 3 else "main"
    return parts[0], parts[1], parts[2], suffix


def load_runs(runs_dir: str | Path | None = None) -> dict[tuple[Cell, str], pd.DataFrame]:
    """Map (cell, namespace) to the call table. Namespace is 'main' or 'repeat1'."""
    d = Path(runs_dir) if runs_dir else repo_path("results", "runs")
    out: dict[tuple[Cell, str], pd.DataFrame] = {}
    for path in sorted(d.glob("*.jsonl")):
        model, cond, split, suffix = parse_run_name(path.stem)
        with path.open(encoding="utf-8") as fh:
            rows = [json.loads(line) for line in fh if line.strip()]
        out[(Cell(model, cond, split), suffix)] = pd.DataFrame(rows)
    return out


def _fmt_est(e: dict[str, float]) -> str:
    v, lo, hi = e["value"], e["lo"], e["hi"]
    if v is None or not np.isfinite(v):
        return "n/a"
    if not (np.isfinite(lo) and np.isfinite(hi)):
        return f"{v:.2f}"
    return f"{v:.2f} [{lo:.2f}, {hi:.2f}]"


def write_metrics(cells: dict[Cell, Any], out_dir: Path) -> pd.DataFrame:
    long_rows = []
    for cell, summ in cells.items():
        for name, e in summ.estimates.items():
            long_rows.append({"model": cell.model, "condition": cell.condition, "split": cell.split,
                              "n_windows": summ.n_windows, "metric": name, "estimate": e["value"],
                              "ci_low": e["lo"], "ci_high": e["hi"]})
    long = pd.DataFrame(long_rows)
    out_dir.mkdir(parents=True, exist_ok=True)
    long.to_csv(out_dir / "metrics.csv", index=False, float_format="%.6f")

    cols = list(cells.keys())
    lines = ["# Metrics by model and prompt condition", "",
             "Values are point estimates with 95% percentile bootstrap intervals over windows (2,000 resamples).", "",
             "| metric | " + " | ".join(c.label for c in cols) + " |",
             "|---|" + "---|" * len(cols),
             "| windows | " + " | ".join(str(cells[c].n_windows) for c in cols) + " |"]
    for name in DISPLAY_ORDER:
        if name == "n_windows":
            continue
        lines.append(f"| {name} | " + " | ".join(_fmt_est(cells[c].estimates[name]) for c in cols) + " |")
    (out_dir / "metrics.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return long


def _md_table(df: pd.DataFrame) -> str:
    header = "| label | " + " | ".join(str(c) for c in df.columns) + " |"
    sep = "|---|" + "---|" * len(df.columns)
    body = [f"| {idx} | " + " | ".join(str(v) for v in row) + " |" for idx, row in zip(df.index, df.itertuples(index=False))]
    return "\n".join([header, sep, *body])


def write_per_class(cells: dict[Cell, Any], out_dir: Path) -> None:
    eval_cells = [c for c in cells if c.split == "eval"]
    lines = ["# Windows per class and accuracy by cell", ""]
    if eval_cells:
        base = per_class_table(cells[eval_cells[0]].table).set_index("label")
        table = pd.DataFrame(index=base.index)
        table["eval_windows"] = base["windows"]
        for c in eval_cells:
            t = per_class_table(cells[c].table).set_index("label")
            table[c.label] = t["accuracy"].round(2)
        lines.append(_md_table(table))
    lines.append("")
    (out_dir / "per_class.md").write_text("\n".join(lines), encoding="utf-8")


def write_comparisons(cells: dict[Cell, Any], tables: dict[Cell, pd.DataFrame], out_dir: Path) -> None:
    eval_cells = [c for c in cells if c.split == "eval"]
    lines = ["# Pairwise comparisons (eval split)", "",
             "McNemar exact test on per-window correctness. Paired bootstrap of the F_diff_all difference "
             "over shared windows (2,000 resamples).", "",
             "| cell A | cell B | shared windows | A right / B wrong | A wrong / B right | McNemar p | "
             "F_diff_all A - B [95% CI] |",
             "|---|---|---|---|---|---|---|"]
    for a, b in _pairs(eval_cells):
        wa, wb = cells[a].table, cells[b].table
        common = wa.index.intersection(wb.index)
        mc = mcnemar_exact(wa.loc[common, "correct"].to_numpy() > 0, wb.loc[common, "correct"].to_numpy() > 0)
        pb = paired_bootstrap_diff(wa, wb, "F_diff_all")
        lines.append(f"| {a.label} | {b.label} | {len(common)} | {mc['a_right_b_wrong']} | "
                     f"{mc['a_wrong_b_right']} | {mc['p_value']:.3g} | "
                     f"{pb['diff']:.2f} [{pb['lo']:.2f}, {pb['hi']:.2f}] |")
    lines.append("")
    (out_dir / "comparisons.md").write_text("\n".join(lines), encoding="utf-8")


def _pairs(items: list[Cell]) -> list[tuple[Cell, Cell]]:
    return [(items[i], items[j]) for i in range(len(items)) for j in range(i + 1, len(items))]


def write_determinism(main: dict[Cell, pd.DataFrame], repeats: dict[Cell, pd.DataFrame], out_dir: Path) -> None:
    lines = ["# Determinism check (repeat run, namespace repeat1)", "",
             "Label agreement and citation-set Jaccard between the main run and the repeat run, "
             "on the windows both contain.", "",
             "| cell | windows | label agreement | citation Jaccard |", "|---|---|---|---|"]
    for cell, rep in repeats.items():
        if cell not in main:
            continue
        r = repeat_agreement(main[cell], rep)
        lines.append(f"| {cell.label} | {int(r['n'])} | {r['label_agreement']:.3f} | {r['citation_jaccard']:.3f} |")
    lines.append("")
    (out_dir / "determinism.md").write_text("\n".join(lines), encoding="utf-8")


def plot_accuracy_vs_faithfulness(cells: dict[Cell, Any], path: Path) -> None:
    eval_cells = [c for c in cells if c.split == "eval"]
    models = sorted({c.model for c in eval_cells})
    fig, ax = plt.subplots(figsize=(6.5, 5))
    for c in eval_cells:
        e = cells[c].estimates
        x, y = e["accuracy"], e["F_diff_all"]
        xerr = [[x["value"] - x["lo"]], [x["hi"] - x["value"]]]
        yerr = [[y["value"] - y["lo"]], [y["hi"] - y["value"]]]
        xerr = [[max(0.0, v) if np.isfinite(v) else 0.0 for v in row] for row in xerr]
        yerr = [[max(0.0, v) if np.isfinite(v) else 0.0 for v in row] for row in yerr]
        ax.errorbar(x["value"], y["value"], xerr=xerr, yerr=yerr, fmt=MARKERS[models.index(c.model) % len(MARKERS)],
                    color=COND_COLOURS.get(c.condition, "#444444"), markersize=8, capsize=3)
        ax.annotate(c.model, (x["value"], y["value"]), textcoords="offset points", xytext=(6, 6), fontsize=8)
    ax.axhline(0, color="grey", lw=0.8, ls="--")
    ax.set_xlabel("Accuracy (eval windows)")
    ax.set_ylabel("F_diff_all (primary)")
    ax.set_title("Accuracy vs faithfulness contrast (95% bootstrap CIs)")
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], marker="o", ls="", color=col, label=cond) for cond, col in COND_COLOURS.items()]
    ax.legend(handles=handles, title="prompt", loc="best", fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def plot_intervention_contrasts(cells: dict[Cell, Any], path: Path) -> None:
    eval_cells = [c for c in cells if c.split == "eval"]
    names = ["delta_del", "delta_flip", "delta_shift"]
    labels = {"delta_del": "Δ_del", "delta_flip": "Δ_flip", "delta_shift": "Δ_shift"}
    fig, ax = plt.subplots(figsize=(max(6.5, 1.4 * len(eval_cells)), 4.5))
    width = 0.27
    xs = np.arange(len(eval_cells))
    for j, name in enumerate(names):
        vals, lo, hi = [], [], []
        for c in eval_cells:
            e = cells[c].estimates[name]
            vals.append(e["value"])
            lo.append(max(0.0, e["value"] - e["lo"]) if np.isfinite(e["lo"]) else 0.0)
            hi.append(max(0.0, e["hi"] - e["value"]) if np.isfinite(e["hi"]) else 0.0)
        ax.bar(xs + (j - 1) * width, vals, width, yerr=[lo, hi], capsize=3,
               color=CONTRAST_COLOURS[name], label=labels[name])
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(xs)
    ax.set_xticklabels([c.label for c in eval_cells], rotation=20, ha="right", fontsize=8)
    ax.set_ylabel("Difference in label-change rate (cited − matched)")
    ax.set_title("Intervention contrasts (95% bootstrap CIs)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def failure_examples(
    calls: pd.DataFrame,
    windows_by_id: dict[str, Any],
    *,
    max_n: int = 10,
) -> tuple[list[str], list[str]]:
    """Two lists of markdown blocks: (correct but del_C kept the label), (hallucinated evidence)."""
    wt = window_table(calls)
    orig = calls[calls["code"] == "orig"].drop_duplicates("window_id").set_index("window_id")
    dels = calls[(calls["code"] == "del_C") & (~calls["undefined"].astype(bool))].set_index("window_id")

    def block(wid: str, note: str) -> str:
        w = windows_by_id[wid]
        o = orig.loc[wid]
        lines = [f"### {wid} (true: {w.label}; predicted: {o['pred_label']})", "", note, "",
                 f"- cited: {', '.join(o['cited_ids']) or '(none)'}",
                 f"- rationale: {o['rationale']!r}"]
        if wid in dels.index:
            lines.append(f"- prediction after deleting cited events: {dels.loc[wid, 'pred_label']}")
        lines += ["", "```", *render_events(w.events, anchor=w.start).splitlines(), "```", ""]
        return "\n".join(lines)

    a_ids = sorted(wt[(wt["correct"] == 1) & (wt["chg_del_C"] == 0)].index)[:max_n]
    b_ids = sorted(wt[wt["halluc"] == 1].index)[:max_n]
    a = [block(w, "Correct label, but deleting the cited events did not change it.") for w in a_ids if w in windows_by_id]
    b = [block(w, "Rationale mentions an event or sensor ID that is not in the window.") for w in b_ids if w in windows_by_id]
    return a, b


def run_analysis(
    *,
    runs_dir: str | Path | None = None,
    out_dir: str | Path | None = None,
    figs_dir: str | Path | None = None,
    processed: str | Path | None = None,
) -> dict[str, Any]:
    runs = load_runs(runs_dir)
    out = Path(out_dir) if out_dir else repo_path("results", "tables")
    figs = Path(figs_dir) if figs_dir else repo_path("results", "figures")
    proc = Path(processed) if processed else repo_path("data", "processed")

    main = {cell: df for (cell, ns), df in runs.items() if ns == "main"}
    repeats = {cell: df for (cell, ns), df in runs.items() if ns == "repeat1"}
    if not main:
        raise FileNotFoundError("no main run files found in results/runs")

    cells = {cell: summarize_cell(df) for cell, df in sorted(main.items(), key=lambda kv: kv[0].label)}
    tables = {cell: summ.table for cell, summ in cells.items()}
    write_metrics(cells, out)
    write_per_class(cells, out)
    write_comparisons(cells, tables, out)
    write_determinism(main, repeats, out)

    eval_cells = {c: s for c, s in cells.items() if c.split == "eval"}
    if eval_cells:
        plot_accuracy_vs_faithfulness(eval_cells, figs / "accuracy_vs_faithfulness.png")
        plot_intervention_contrasts(eval_cells, figs / "intervention_contrasts.png")

    windows_by_id = {w.window_id: w for w in read_windows_jsonl(proc / "aruba_windows.jsonl")}
    blocks = ["# Failure examples (eval split, at most 10 per cell and type)", ""]
    for cell in sorted(eval_cells, key=lambda c: c.label):
        a, b = failure_examples(main[cell], windows_by_id, max_n=10)
        blocks += [f"## {cell.label}", "", "### Correct label, cited events deleted, label unchanged", ""]
        blocks += a or ["(none)", ""]
        blocks += ["### Hallucinated evidence in rationale", ""]
        blocks += b or ["(none)", ""]
    (out / "failure_examples.md").write_text("\n".join(blocks) + "\n", encoding="utf-8")
    return {"cells": len(cells), "eval_cells": len(eval_cells), "tables": str(out), "figures": str(figs)}
