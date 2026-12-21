"""Equal-size robustness check for matched-short windows (exploratory, not preregistered).

In a matched-short window the model cited more events than remain uncited (|C_valid| > |U| > 0), so the
matched baseline edits |U| events while the cited intervention edits |C_valid| events. This favours a
positive contrast. Here the cited side is brought down to the same size: R_C repeats draw a uniform
|U|-subset of C_valid and delete it (del_Cm) or invert it (flip_Cm). The matched side is the existing
del_R / flip_R calls, which already edit |U| events.

Per window:  F_eq = 1/2 [ mean chg(del_Cm) - mean chg(del_R) ] + 1/2 [ mean chg(flip_Cm) - chg(flip_R) ].

The script makes 2 * R_C new model calls per matched-short window (cached in results/cache/, so a rerun
costs nothing) and writes results/equal_size/<cell>.jsonl and results/tables/equal_size.md.

  python3 scripts/equal_size.py --dry-run      # count calls only
  python3 scripts/equal_size.py --workers 8    # needs OPENROUTER_API_KEY
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from harfaith.analysis import load_runs  # noqa: E402
from harfaith.config import load_aruba_config, repo_path  # noqa: E402
from harfaith.interventions import _apply, derive_rng  # noqa: E402
from harfaith.metrics import window_table  # noqa: E402
from harfaith.pipeline import _pmap, make_llm_predict  # noqa: E402
from harfaith.windows import read_windows_jsonl  # noqa: E402

R_C = 2
B = 2000
BOOT_SEED = 20261222
CELLS = [("gemma-4-26b-a4b", "plain"), ("gemma-4-26b-a4b", "context"), ("gemma-4-31b", "plain"),
         ("gemma-4-31b", "context"), ("gemini-3.5-flash-lite", "plain"), ("gemini-3.5-flash-lite", "context")]
OUT_RUNS = ROOT / "results" / "equal_size"
OUT_TABLE = ROOT / "results" / "tables" / "equal_size.md"


def jobs_for_cell(calls: pd.DataFrame, windows: dict, seed: int) -> list[tuple[str, str, int, object]]:
    orig = calls[calls["code"] == "orig"].drop_duplicates("window_id").set_index("window_id")
    jobs = []
    for wid, row in orig.iterrows():
        if not bool(row["parse_ok"]):
            continue
        w = windows[wid]
        ids = [e.eid for e in w.events]
        cited = set(row["cited_ids"] or [])
        c_ids = [i for i in ids if i in cited]
        u_ids = [i for i in ids if i not in cited]
        if not (0 < len(u_ids) < len(c_ids)):
            continue
        m = len(u_ids)
        for code, op in (("del_Cm", "delete"), ("flip_Cm", "flip")):
            for r in range(1, R_C + 1):
                rng = derive_rng(seed, wid, code, r)
                idx = rng.choice(len(c_ids), size=m, replace=False)
                iv = _apply(w, {c_ids[i] for i in idx}, op, code, r)
                jobs.append((wid, code, r, iv))
    return jobs


def boot(values: np.ndarray, groups: np.ndarray | None, rng: np.random.Generator) -> tuple[float, float]:
    vals = []
    if groups is None:
        for _ in range(B):
            vals.append(values[rng.integers(0, len(values), len(values))].mean())
    else:
        uniq = np.unique(groups)
        idx_by = {g: np.flatnonzero(groups == g) for g in uniq}
        for _ in range(B):
            draw = rng.choice(uniq, size=len(uniq), replace=True)
            vals.append(values[np.concatenate([idx_by[g] for g in draw])].mean())
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return float(lo), float(hi)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    seed = int(load_aruba_config()["seed"])
    wins = {w.window_id: w for w in read_windows_jsonl(repo_path("data", "processed", "aruba_windows.jsonl"),
                                                       split="eval")}
    runs = load_runs()
    total = 0
    md = []
    for model, cond in CELLS:
        calls = next(df for (c, ns), df in runs.items()
                     if c.model == model and c.condition == cond and c.split == "eval" and ns == "main")
        jobs = jobs_for_cell(calls, wins, seed)
        total += len(jobs)
        print(f"{model} / {cond}: {len(jobs) // (2 * R_C)} matched-short windows, {len(jobs)} calls")
        if args.dry_run:
            continue

        predict, meta = make_llm_predict(model, cond)
        results = _pmap(lambda j: predict(j[3].window), jobs, args.workers)
        orig_pred = calls[calls["code"] == "orig"].drop_duplicates("window_id").set_index("window_id")["pred_label"]
        rows = []
        for (wid, code, r, iv), res in zip(jobs, results):
            rows.append({"window_id": wid, "code": code, "repeat": r, "targets": list(iv.targets),
                         "pred_label": res.parsed.label, "parse_ok": res.parsed.parse_ok,
                         "orig_pred": orig_pred[wid], "cached": res.cached, "model_version": res.model_version,
                         "model": model, "condition": cond, "prompt_version": meta["prompt_version"]})
        OUT_RUNS.mkdir(parents=True, exist_ok=True)
        with open(OUT_RUNS / f"{model}__{cond}.jsonl", "w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")

        new = pd.DataFrame(rows)
        new = new[new["parse_ok"]]
        new["chg"] = (new["pred_label"] != new["orig_pred"]).astype(float)
        per = new.pivot_table(index="window_id", columns="code", values="chg", aggfunc="mean")
        wt = window_table(calls)
        ms = wt.loc[per.index]
        f_eq = 0.5 * (per["del_Cm"] - ms["chg_del_R"]) + 0.5 * (per["flip_Cm"] - ms["chg_flip_R"])
        # Equal-size F_diff_all: matched-short windows take F_eq, all others keep F_diff_all_w.
        f_all = wt["F_diff_all_w"].copy()
        f_all.loc[f_eq.index] = f_eq
        f_all = f_all.dropna()
        days = np.array([wins[w].start.date().isoformat() for w in f_all.index])
        rng = np.random.default_rng(BOOT_SEED)
        lo_w, hi_w = boot(f_all.to_numpy(), None, rng)
        lo_d, hi_d = boot(f_all.to_numpy(), days, rng)
        md.append(f"| {model} / {cond} | {len(per)} | {ms['chg_del_C'].mean():.2f} | {per['del_Cm'].mean():.2f} | "
                  f"{ms['chg_del_R'].mean():.2f} | {ms['chg_flip_C'].mean():.2f} | {per['flip_Cm'].mean():.2f} | "
                  f"{ms['chg_flip_R'].mean():.2f} | {ms['F_diff_w'].mean():.2f} | {f_eq.mean():.2f} | "
                  f"{wt['F_diff_all_w'].mean():.2f} | {f_all.mean():.2f} [{lo_w:.2f}, {hi_w:.2f}] | [{lo_d:.2f}, {hi_d:.2f}] |")
    print(f"total new calls: {total}")
    if args.dry_run:
        return
    text = "\n".join([
        "# Equal-size analysis of matched-short windows (exploratory, not preregistered)", "",
        f"Script: scripts/equal_size.py. In each matched-short window (0 < |U| < |C_valid|), {R_C} random "
        "|U|-subsets of the cited events were deleted (del_Cm) and inverted (flip_Cm), so both sides edit the "
        "same number of events. Change rates are means over the matched-short windows. F_eq replaces F_diff in "
        "those windows; the equal-size F_diff_all keeps every other window as in the main analysis. "
        f"{B:,} bootstrap resamples (windows, then days).", "",
        "| cell | matched-short windows | P(chg del_C, all cited) | P(chg del_Cm, equal size) | P(chg del_R) "
        "| P(chg flip_C) | P(chg flip_Cm) | P(chg flip_R) | F_diff (orig.) | F_eq | F_diff_all (main) "
        "| F_diff_all, equal size [window CI] | [day CI] |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|", *md, ""])
    OUT_TABLE.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
