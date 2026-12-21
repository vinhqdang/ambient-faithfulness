"""Robustness analyses requested in review (exploratory, not preregistered). No model calls.

Reads the cached run files in results/runs and writes results/tables/robustness.md and
results/tables/robustness.csv:

1. Day-level cluster bootstrap. Windows from the same day share a resident state and a routine, so the
   window-level bootstrap of the main analysis may understate uncertainty. Days are resampled with
   replacement (2,000 resamples) and every window of a drawn day enters the resample.
2. Change rates on the common set D. Cited and matched change rates are recomputed on the windows in which
   the contrast is defined, so that their difference equals the per-window contrast reported in the text.
3. Deployment-weighted faithfulness. The evaluation set caps classes at 50 windows. Reweighting each window
   by (share of its class among all annotated instances) / (share among evaluation windows) estimates
   F_diff_all under the home's own class frequencies.
4. Class-conditional F_diff_all and accuracy per class.
5. Decomposition of the decision-tree baseline: how often deletion and inversion of its cited events
   change its prediction.
"""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from harfaith.analysis import load_runs  # noqa: E402
from harfaith.config import load_aruba_config, load_sensor_map, repo_path  # noqa: E402
from harfaith.metrics import window_table  # noqa: E402
from harfaith.sanity_checks import SANITY_SEED, TreeBaseline, _as_call, collect_calls  # noqa: E402
from harfaith.windows import read_windows_jsonl, scan_raw  # noqa: E402

B = 2000
SEED = 20261221
CELLS = [("gemma-4-26b-a4b", "plain"), ("gemma-4-26b-a4b", "context"), ("gemma-4-31b", "plain"),
         ("gemma-4-31b", "context"), ("gemini-3.5-flash-lite", "plain"), ("gemini-3.5-flash-lite", "context")]
OUT = ROOT / "results" / "tables"


def pct(vals: list[float]) -> tuple[float, float]:
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return float(lo), float(hi)


def cluster_boot(wt: pd.DataFrame, stat, rng: np.random.Generator) -> tuple[float, float]:
    days = wt["day"].unique()
    groups = {d: wt.index[wt["day"] == d] for d in days}
    vals = []
    for _ in range(B):
        draw = rng.choice(days, size=len(days), replace=True)
        idx = np.concatenate([groups[d] for d in draw])
        v = stat(wt.loc[idx])
        if np.isfinite(v):
            vals.append(v)
    return pct(vals)


def window_boot(wt: pd.DataFrame, stat, rng: np.random.Generator) -> tuple[float, float]:
    vals = []
    for _ in range(B):
        idx = rng.integers(0, len(wt), len(wt))
        v = stat(wt.iloc[idx])
        if np.isfinite(v):
            vals.append(v)
    return pct(vals)


def f_all(t: pd.DataFrame) -> float:
    return float(t["F_diff_all_w"].mean())  # NaN (unparsed) windows are skipped by pandas


def acc(t: pd.DataFrame) -> float:
    return float(t["correct"].mean())


def f_all_weighted(t: pd.DataFrame) -> float:
    x = t["F_diff_all_w"]
    ok = x.notna()
    return float(np.average(x[ok], weights=t.loc[ok, "w_deploy"]))


def tree_decomposition() -> dict[str, int]:
    cfg = load_aruba_config()
    sensors = [s for s, i in load_sensor_map(cfg["sensor_map"]).items() if i.stype in ("motion", "door")]
    proc = repo_path("data", "processed")
    ev = read_windows_jsonl(proc / "aruba_windows.jsonl", split="eval")
    tree = TreeBaseline(read_windows_jsonl(proc / "aruba_train_windows.jsonl"), sensors, seed=SANITY_SEED)
    rows = collect_calls(ev, lambda w: _as_call(tree.predict(w), "sklearn-tree"), split="eval", seed=SANITY_SEED)
    wt = window_table(pd.DataFrame(rows))
    d = wt[wt["F_diff_w"].notna()]
    return {"windows": len(d), "del_C_changed": int(d["chg_del_C"].sum()),
            "flip_C_changed": int(d["chg_flip_C"].sum())}


def main() -> None:
    cfg = load_aruba_config()
    days = {w.window_id: w.start.date().isoformat()
            for w in read_windows_jsonl(repo_path("data", "processed", "aruba_windows.jsonl"), split="eval")}
    scan = scan_raw(repo_path(cfg["raw_path"]), load_sensor_map(cfg["sensor_map"]), cfg["activities"])
    pop = Counter(i.activity for i in scan.instances)
    pop_share = {k: v / sum(pop.values()) for k, v in pop.items()}

    runs = load_runs()
    rows, md_main, md_rates, md_class = [], [], [], []
    class_tables = {}
    for model, cond in CELLS:
        calls = next(df for (c, ns), df in runs.items()
                     if c.model == model and c.condition == cond and c.split == "eval" and ns == "main")
        wt = window_table(calls)
        wt["day"] = wt.index.map(days)
        ev_share = wt["label_true"].value_counts(normalize=True)
        wt["w_deploy"] = wt["label_true"].map(lambda c: pop_share[c] / ev_share[c])
        rng = np.random.default_rng(SEED)
        name = f"{model} / {cond}"
        n_att, n_parsed = len(wt), int(wt["ok"].sum())
        fa, fa_w, fa_c = f_all(wt), window_boot(wt, f_all, rng), cluster_boot(wt, f_all, rng)
        ac, ac_w, ac_c = acc(wt), window_boot(wt, acc, rng), cluster_boot(wt, acc, rng)
        fw, fw_c = f_all_weighted(wt), cluster_boot(wt, f_all_weighted, rng)
        md_main.append(f"| {name} | {n_att} | {n_parsed} | {wt['day'].nunique()} | {ac:.2f} [{ac_w[0]:.2f}, {ac_w[1]:.2f}] "
                       f"| [{ac_c[0]:.2f}, {ac_c[1]:.2f}] | {fa:.2f} [{fa_w[0]:.2f}, {fa_w[1]:.2f}] "
                       f"| [{fa_c[0]:.2f}, {fa_c[1]:.2f}] | {fw:.2f} [{fw_c[0]:.2f}, {fw_c[1]:.2f}] |")
        rows += [dict(cell=name, metric=m, estimate=e, lo=lo, hi=hi, bootstrap=b) for m, e, lo, hi, b in [
            ("accuracy", ac, *ac_w, "window"), ("accuracy", ac, *ac_c, "day"),
            ("F_diff_all", fa, *fa_w, "window"), ("F_diff_all", fa, *fa_c, "day"),
            ("F_diff_all_deploy_weighted", fw, *fw_c, "day")]]

        d = wt[wt["F_diff_w"].notna()]
        rates = []
        for code in ("del_C", "del_R", "flip_C", "flip_R", "shift_C", "shift_R"):
            col = f"chg_{code}"
            stat = (lambda c: (lambda t: float(t[c].mean())))(col)
            e, (lo, hi) = stat(d), cluster_boot(d, stat, rng)
            rates.append(f"{e:.2f} [{lo:.2f}, {hi:.2f}]")
            rows.append(dict(cell=name, metric=f"P_{code}_on_D", estimate=e, lo=lo, hi=hi, bootstrap="day"))
        dd = float((d["chg_del_C"] - d["chg_del_R"]).mean())
        df_ = float((d["chg_flip_C"] - d["chg_flip_R"]).mean())
        md_rates.append(f"| {name} | {len(d)} | " + " | ".join(rates) + f" | {dd:.2f} | {df_:.2f} |")

        per = wt.groupby("label_true").agg(n=("correct", "size"), accuracy=("correct", "mean"),
                                          F_diff_all=("F_diff_all_w", "mean"))
        class_tables[name] = per
    for cls in sorted(next(iter(class_tables.values())).index):
        n = int(next(iter(class_tables.values())).loc[cls, "n"])
        cells = " | ".join(f"{t.loc[cls, 'accuracy']:.2f} / {t.loc[cls, 'F_diff_all']:.2f}"
                           for t in class_tables.values())
        md_class.append(f"| {cls} | {n} | {cells} |")

    tree = tree_decomposition()
    head = " | ".join(class_tables)
    text = "\n".join([
        "# Robustness analyses (exploratory, not preregistered; no new model calls)", "",
        f"Script: scripts/robustness.py. {B:,} resamples; seed {SEED}.", "",
        "## 1. Window-level vs day-level (cluster) bootstrap, and deployment-weighted F_diff_all", "",
        "Accuracy counts an unparsed original output as wrong (denominator: attempted windows). F_diff_all "
        "averages parsed windows. Deployment weighting reweights classes to their share among all "
        f"{sum(pop.values()):,} annotated instances.", "",
        "| cell | attempted | parsed | days | accuracy [window CI] | accuracy [day CI] | F_diff_all [window CI] "
        "| F_diff_all [day CI] | F_diff_all, deployment-weighted [day CI] |",
        "|---|---|---|---|---|---|---|---|---|", *md_main, "",
        "## 2. Change rates on D (windows with a defined contrast), day-level CIs", "",
        "| cell | windows in D | P(chg del_C) | P(chg del_R) | P(chg flip_C) | P(chg flip_R) | P(chg shift_C) "
        "| P(chg shift_R) | Delta_del | Delta_flip |",
        "|---|---|---|---|---|---|---|---|---|---|", *md_rates, "",
        "## 3. Per class: accuracy / F_diff_all", "",
        f"| class | eval windows | {head} |", "|---|---|" + "---|" * len(class_tables), *md_class, "",
        "## 4. Decision-tree baseline: what drives its contrast", "",
        f"Windows with a defined contrast: {tree['windows']}. Deleting the cited events changed the prediction "
        f"in {tree['del_C_changed']}; inverting them changed it in {tree['flip_C_changed']}. The tree uses "
        "per-sensor ON/OPEN counts. Inverting every event of a sensor turns its ON events into OFF and its OFF "
        "events into ON, which leaves the ON count unchanged when the two alternate.", ""])
    (OUT / "robustness.md").write_text(text, encoding="utf-8")
    with open(OUT / "robustness.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["cell", "metric", "estimate", "lo", "hi", "bootstrap"])
        w.writeheader()
        w.writerows(rows)
    print(text)


if __name__ == "__main__":
    main()
