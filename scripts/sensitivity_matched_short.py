"""Exploratory sensitivity analysis (not preregistered).

A window is "matched_short" when it has fewer uncited than cited events, so the matched random
interventions edit all of U, a smaller set than the cited one. This script recomputes the per-window
F_diff from the run files and reports it separately for short and non-short windows, with 95%
percentile bootstrap intervals over windows (2,000 resamples, seed 7). It also counts windows whose
original output cited at least one invalid identifier.

Writes results/tables/sensitivity_matched_short.md.
"""

from __future__ import annotations

import collections
import glob
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "tables" / "sensitivity_matched_short.md"


def _chg(records: list[dict], code: str, y: str) -> float | None:
    vals = [int(r["pred_label"] != y) for r in records
            if r["code"] == code and not r.get("undefined") and r.get("parse_ok")]
    return float(np.mean(vals)) if vals else None


def _ci(values: list[float], rng: np.random.Generator) -> str:
    if not values:
        return "n/a"
    a = np.asarray(values, dtype=float)
    boots = [a[rng.integers(0, len(a), len(a))].mean() for _ in range(2000)]
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return f"{a.mean():.2f} [{lo:.2f}, {hi:.2f}]"


def main() -> None:
    rows = []
    for path in sorted(glob.glob(str(ROOT / "results" / "runs" / "*__eval.jsonl"))):
        model, condition = Path(path).name.split("__")[:2]
        by_window: dict[str, list[dict]] = collections.defaultdict(list)
        for line in open(path, encoding="utf-8"):
            r = json.loads(line)
            by_window[r["window_id"]].append(r)
        all_w, nonshort, short, invalid = [], [], [], 0
        for records in by_window.values():
            orig = [r for r in records if r["code"] == "orig"]
            if not orig or not orig[0].get("parse_ok"):
                continue
            o = orig[0]
            if o["n_cited_valid"] < o["n_cited_total"]:
                invalid += 1
            y = o["pred_label"]
            parts = [_chg(records, c, y) for c in ("del_C", "flip_C", "del_R", "flip_R")]
            if any(p is None for p in parts):
                all_w.append(0.0)  # F_diff_all convention for windows without a defined baseline
                continue
            dc, fc, dr, fr = parts
            fd = (dc + fc) / 2 - (dr + fr) / 2
            all_w.append(fd)
            is_short = any(r.get("matched_short") for r in records if r["code"] == "del_R")
            (short if is_short else nonshort).append(fd)
        rng = np.random.default_rng(7)
        n_def = len(short) + len(nonshort)
        rows.append((f"{model} / {condition}", len(all_w), _ci(all_w, rng), n_def,
                     f"{len(short) / n_def:.2f}" if n_def else "n/a",
                     _ci(nonshort, rng), _ci(short, rng), invalid))
    lines = [
        "# Sensitivity: matched-short windows (eval, exploratory, not preregistered)",
        "",
        "F_diff per window recomputed from results/runs. 'Short' = fewer uncited than cited events, so the",
        "matched baseline edits all uncited events. 95% percentile bootstrap over windows (2,000 resamples).",
        "",
        "| cell | windows | F_diff_all | windows with baseline | share short | F_diff, non-short | F_diff, short | windows with an invalid cited ID |",
        "|---|---|---|---|---|---|---|---|",
    ]
    lines += ["| " + " | ".join(str(x) for x in row) + " |" for row in rows]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
