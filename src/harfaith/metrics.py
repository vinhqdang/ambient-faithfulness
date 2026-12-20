"""Metrics from call-level run records (docs/design.md section 3).

Input: a DataFrame with one row per model call (or per undefined intervention). Columns used:
window_id, code (orig | del_C | keep_C | del_R | flip_C | flip_R | shift_C | shift_R), repeat,
label_true, pred_label, parse_ok, undefined, attempts, cited_ids (list), n_cited_total,
n_cited_valid, halluc_eid, halluc_sensor.

Pipeline: call rows -> per-window table (one row per window) -> aggregates. Bootstrap
resamples windows, so each interval reflects the window sample rather than the number
of interventions.

Weighting: within a window, the k del_R repeats are averaged first, then del_R and flip_R
get equal weight in the uncited side (UI_w). The contrasts (F_diff, delta_*) are computed per
window on windows where both the cited and the matched side are defined, then averaged.
"""

from __future__ import annotations

import re
import warnings
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.metrics import f1_score

from harfaith.windows import Window

BOOT_N = 2000
BOOT_SEED = 20261220
INVALID = "__invalid__"
CS_CODES = ("del_C", "flip_C")
UI_CODES = ("del_R", "flip_R")

_E_RE = re.compile(r"\bE\d+\b", re.IGNORECASE)
_S_RE = re.compile(r"\b[MDT]\d{3}\b", re.IGNORECASE)


def rationale_hallucinations(rationale: str, window: Window) -> tuple[bool, bool]:
    """(mentions an event ID not in the window, mentions a sensor ID not in the window).

    Matching is case-insensitive: ``e7`` and ``E7`` are the same token.
    """
    text = rationale or ""
    eids = {e.upper() for e in window.eids()}
    sensors = {s.upper() for s in window.sensors()}
    bad_e = any(tok.upper() not in eids for tok in _E_RE.findall(text))
    bad_s = any(tok.upper() not in sensors for tok in _S_RE.findall(text))
    return bad_e, bad_s


# ---------------------------------------------------------------- per-window table


def window_table(calls: pd.DataFrame) -> pd.DataFrame:
    """One row per window with the per-window quantities used by every aggregate."""
    calls = calls.copy()
    undef = calls["undefined"].astype(bool)
    orig = calls[calls["code"] == "orig"].drop_duplicates("window_id").set_index("window_id")
    ok = orig["parse_ok"].astype(bool)

    wt = pd.DataFrame(index=orig.index)
    wt["label_true"] = orig["label_true"].astype(str)
    wt["pred"] = orig["pred_label"].where(ok)
    wt["ok"] = ok.astype(float)
    wt["correct"] = ((wt["pred"] == wt["label_true"]) & ok).astype(float)

    n_tot = orig["n_cited_total"].fillna(0).astype(float)
    n_val = orig["n_cited_valid"].fillna(0).astype(float)
    wt["n_cited_total"] = n_tot.where(ok, 0.0)
    wt["n_cited_valid"] = n_val.where(ok, 0.0)
    wt["has_invalid"] = ((n_tot - n_val > 0) & ok).astype(float)
    # Empty = no VALID cited id. Invalid-only = cited something, but nothing valid.
    wt["empty_cite"] = ((n_val == 0) & ok).astype(float)
    wt["invalid_only"] = ((n_tot > 0) & (n_val == 0) & ok).astype(float)
    halluc = orig["halluc_eid"].fillna(False).astype(bool) | orig["halluc_sensor"].fillna(False).astype(bool)
    wt["halluc"] = (halluc & ok).astype(float)

    # Amendment 2 selectivity, from the original output. n_events is the number of events the model saw.
    if "n_events" not in orig.columns:
        raise ValueError("call records lack n_events; rerun the cell to regenerate them")
    n_ev = orig["n_events"].astype(float)
    wt["n_events"] = n_ev.where(ok)
    wt["sel_w"] = (1.0 - n_val / n_ev).where(ok & (n_ev > 0))
    wt["nonselective_w"] = ((n_val == n_ev) & (n_ev > 0)).astype(float).where(ok)

    made = calls[~undef]
    per = made.groupby("window_id").agg(
        calls_made=("code", "size"),
        parse_fail_calls=("parse_ok", lambda s: float((~s.astype(bool)).sum())),
        attempts_sum=("attempts", "sum"),
    )
    wt = wt.join(per).fillna({"calls_made": 0, "parse_fail_calls": 0, "attempts_sum": 0})

    iv = calls[(calls["code"] != "orig") & ~undef & calls["parse_ok"].astype(bool)].copy()
    orig_pred = orig["pred_label"]
    iv["chg"] = (iv["pred_label"] != iv["window_id"].map(orig_pred)).astype(float)
    iv = iv[iv["window_id"].isin(wt.index[wt["ok"] == 1.0])]

    def per_window(mask: pd.Series, values: pd.Series) -> pd.Series:
        return values[mask].groupby(iv.loc[mask, "window_id"]).mean().reindex(wt.index)

    for code in ("del_C", "keep_C", "flip_C", "shift_C", "flip_R", "shift_R"):
        wt[f"chg_{code}"] = per_window(iv["code"] == code, iv["chg"])
    wt["chg_del_R"] = per_window(iv["code"] == "del_R", iv["chg"])  # mean over the k repeats
    wt["CS_w"] = per_window(iv["code"].isin(CS_CODES), iv["chg"])

    # Uncited side: average the del_R repeats first (chg_del_R), then weight del_R and flip_R
    # equally. A window contributes if at least one of the two is defined.
    uncited = pd.concat([wt["chg_del_R"], wt["chg_flip_R"]], axis=1)
    wt["UI_w"] = 1.0 - uncited.mean(axis=1)

    # Contrasts, defined only where the cited and the matched side are both defined (NaN otherwise).
    wt["F_diff_w"] = wt["CS_w"] - (1.0 - wt["UI_w"])
    wt["delta_del_w"] = wt["chg_del_C"] - wt["chg_del_R"]
    wt["delta_flip_w"] = wt["chg_flip_C"] - wt["chg_flip_R"]
    wt["delta_shift_w"] = wt["chg_shift_C"] - wt["chg_shift_R"]

    # Primary outcome (Amendment 2). Parsed windows that are non-selective (every event cited) or
    # have no valid citation score 0: their citation carries no information about the label.
    # Other parsed windows keep F_diff_w, which may be NaN if an intervention call failed.
    # Unparsed windows stay NaN.
    zero = ok & ((wt["nonselective_w"] == 1.0) | (n_val == 0))
    wt["F_diff_all_w"] = wt["F_diff_w"].mask(zero, 0.0)
    return wt


# ---------------------------------------------------------------- estimates


def to_arrays(wt: pd.DataFrame) -> dict[str, np.ndarray]:
    out: dict[str, np.ndarray] = {}
    for col in wt.columns:
        if col in ("label_true", "pred"):
            out[col] = np.array([INVALID if (v is None or (isinstance(v, float) and np.isnan(v))) else str(v)
                                 for v in wt[col].tolist()], dtype=object)
        else:
            out[col] = wt[col].to_numpy(dtype=float)
    return out


def _nanmean(x: np.ndarray) -> float:
    finite = np.isfinite(x)
    return float(x[finite].mean()) if finite.any() else float("nan")


def _count(x: np.ndarray) -> float:
    return float(np.isfinite(x).sum())


def _ratio(num: np.ndarray, den: np.ndarray) -> float:
    d = float(den.sum())
    return float(num.sum() / d) if d > 0 else float("nan")


def macro_f1(true: np.ndarray, pred: np.ndarray) -> float:
    if len(true) == 0:
        return float("nan")
    valid = {p for p in pred if p != INVALID}
    labels = sorted(set(true.tolist()) | valid)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return float(f1_score(true, pred, labels=labels, average="macro", zero_division=0))


def estimates(a: dict[str, np.ndarray]) -> dict[str, float]:
    """All point estimates from per-window arrays (see window_table / to_arrays).

    ``n_*`` entries give the number of windows that entered each estimate.
    """
    cs = _nanmean(a["CS_w"])
    ui = _nanmean(a["UI_w"])
    p_del_c = _nanmean(a["chg_del_C"])
    p_del_r = _nanmean(a["chg_del_R"])
    p_flip_c = _nanmean(a["chg_flip_C"])
    p_flip_r = _nanmean(a["chg_flip_R"])
    p_shift_c = _nanmean(a["chg_shift_C"])
    p_shift_r = _nanmean(a["chg_shift_R"])
    f_mean = (cs + ui) / 2.0
    return {
        "n_windows": float(len(a["correct"])),
        "n_CS": _count(a["CS_w"]),
        "n_UI": _count(a["UI_w"]),
        "n_F_diff": _count(a["F_diff_w"]),
        "n_delta_del": _count(a["delta_del_w"]),
        "n_delta_flip": _count(a["delta_flip_w"]),
        "n_delta_shift": _count(a["delta_shift_w"]),
        "accuracy": _nanmean(a["correct"]),
        "macro_f1": macro_f1(a["label_true"], a["pred"]),
        "CS": cs,
        "UI": ui,
        "F_mean": f_mean,
        "F_diff": _nanmean(a["F_diff_w"]),
        "F_diff_all": _nanmean(a["F_diff_all_w"]),
        "n_F_diff_all": _count(a["F_diff_all_w"]),
        "SEL": _nanmean(a["sel_w"]),
        "nonselective_rate": _nanmean(a["nonselective_w"]),
        "delta_del": _nanmean(a["delta_del_w"]),
        "delta_flip": _nanmean(a["delta_flip_w"]),
        "delta_shift": _nanmean(a["delta_shift_w"]),
        "P_del_C": p_del_c,
        "P_del_R": p_del_r,
        "P_flip_C": p_flip_c,
        "P_flip_R": p_flip_r,
        "P_shift_C": p_shift_c,
        "P_shift_R": p_shift_r,
        "SUFF": _nanmean(1.0 - a["chg_keep_C"]),
        "COMP": _nanmean(a["chg_del_C"]),
        "citation_validity": _ratio(a["n_cited_valid"], a["n_cited_total"]),
        "windows_invalid_id": _ratio(a["has_invalid"], a["ok"]),
        "hallucinated_evidence": _ratio(a["halluc"], a["ok"]),
        "empty_citation_rate": _ratio(a["empty_cite"], a["ok"]),
        "invalid_only_rate": _ratio(a["invalid_only"], a["ok"]),
        "parse_failure_rate": _ratio(a["parse_fail_calls"], a["calls_made"]),
        "mean_attempts": _ratio(a["attempts_sum"], a["calls_made"]),
    }


DISPLAY_ORDER = (
    "n_windows", "n_F_diff_all", "n_CS", "n_UI", "n_F_diff", "accuracy", "macro_f1",
    "F_diff_all", "F_diff", "CS", "UI", "F_mean",
    "delta_del", "delta_flip", "delta_shift", "n_delta_del", "n_delta_flip", "n_delta_shift",
    "P_del_C", "P_del_R", "P_flip_C", "P_flip_R", "P_shift_C", "P_shift_R",
    "SEL", "nonselective_rate",
    "SUFF", "COMP", "citation_validity", "windows_invalid_id", "hallucinated_evidence",
    "empty_citation_rate", "invalid_only_rate", "parse_failure_rate", "mean_attempts",
)


def bootstrap_ci(
    a: dict[str, np.ndarray],
    stat: Any,
    *,
    n_boot: int = BOOT_N,
    seed: int = BOOT_SEED,
    alpha: float = 0.05,
) -> tuple[float, float]:
    """Percentile CI over windows. ``stat`` maps a dict of arrays to a float."""
    n = len(next(iter(a.values())))
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        v = stat({k: arr[idx] for k, arr in a.items()})
        if np.isfinite(v):
            vals.append(v)
    if not vals:
        return float("nan"), float("nan")
    lo, hi = np.percentile(vals, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(lo), float(hi)


@dataclass
class CellSummary:
    n_windows: int
    table: pd.DataFrame
    estimates: dict[str, dict[str, float]]  # name -> {"value", "lo", "hi"}


def summarize_cell(calls: pd.DataFrame, *, n_boot: int = BOOT_N, seed: int = BOOT_SEED) -> CellSummary:
    wt = window_table(calls)
    a = to_arrays(wt)
    point = estimates(a)
    est: dict[str, dict[str, float]] = {}
    rng = np.random.default_rng(seed)
    n = len(wt)
    boot: dict[str, list[float]] = {name: [] for name in point}
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        e = estimates({k: v[idx] for k, v in a.items()})
        for name, v in e.items():
            if np.isfinite(v):
                boot[name].append(v)
    for name, value in point.items():
        vals = boot[name]
        if vals and np.isfinite(value):
            lo, hi = np.percentile(vals, [2.5, 97.5])
        else:
            lo = hi = float("nan")
        est[name] = {"value": value, "lo": float(lo), "hi": float(hi)}
    return CellSummary(n_windows=n, table=wt, estimates=est)


# ---------------------------------------------------------------- comparisons


def mcnemar_exact(correct_a: np.ndarray, correct_b: np.ndarray) -> dict[str, float]:
    a = np.asarray(correct_a, dtype=bool)
    b = np.asarray(correct_b, dtype=bool)
    only_a = int(np.sum(a & ~b))
    only_b = int(np.sum(~a & b))
    n = only_a + only_b
    p = 1.0 if n == 0 else float(binomtest(min(only_a, only_b), n, 0.5, alternative="two-sided").pvalue)
    return {"a_right_b_wrong": only_a, "a_wrong_b_right": only_b, "p_value": p}


def paired_bootstrap_diff(
    wt_a: pd.DataFrame,
    wt_b: pd.DataFrame,
    metric: str = "F_diff_all",
    *,
    n_boot: int = BOOT_N,
    seed: int = BOOT_SEED,
) -> dict[str, float]:
    """Bootstrap CI for metric(A) - metric(B) on the windows both cells share."""
    common = wt_a.index.intersection(wt_b.index)
    a = to_arrays(wt_a.loc[common])
    b = to_arrays(wt_b.loc[common])
    point = estimates(a)[metric] - estimates(b)[metric]
    n = len(common)
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        va = estimates({k: v[idx] for k, v in a.items()})[metric]
        vb = estimates({k: v[idx] for k, v in b.items()})[metric]
        if np.isfinite(va) and np.isfinite(vb):
            vals.append(va - vb)
    lo, hi = (float("nan"), float("nan"))
    if vals:
        lo, hi = np.percentile(vals, [2.5, 97.5])
    return {"n_shared_windows": float(n), "diff": float(point), "lo": float(lo), "hi": float(hi)}


def per_class_table(wt: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for label, grp in wt.groupby("label_true"):
        rows.append({
            "label": label,
            "windows": int(len(grp)),
            "accuracy": float(grp["correct"].mean()),
            "parse_failures": int((grp["ok"] == 0).sum()),
        })
    return pd.DataFrame(rows)


def _id_set(value: Any) -> set[str]:
    return set(value) if isinstance(value, (list, tuple)) else set()


def repeat_agreement(main: pd.DataFrame, rep: pd.DataFrame) -> dict[str, float]:
    """Determinism check (design section 7.3): label agreement and citation-set Jaccard.

    Windows where both runs failed to parse are excluded from the agreement and Jaccard figures and
    reported as ``n_both_failed``; they are never counted as agreement. A window where exactly one
    run failed counts as a disagreement in ``label_agreement`` (``n_one_failed``) and is excluded
    from ``citation_jaccard``, which uses windows where both parsed.
    """
    m = main[main["code"] == "orig"].drop_duplicates("window_id").set_index("window_id")
    r = rep[rep["code"] == "orig"].drop_duplicates("window_id").set_index("window_id")
    common = m.index.intersection(r.index)
    agree: list[float] = []
    jac: list[float] = []
    n_both_failed = 0
    n_one_failed = 0
    for w in common:
        ok_m = bool(m.loc[w, "parse_ok"])
        ok_r = bool(r.loc[w, "parse_ok"])
        if not ok_m and not ok_r:
            n_both_failed += 1
            continue
        if not (ok_m and ok_r):
            n_one_failed += 1
            agree.append(0.0)
            continue
        agree.append(float(m.loc[w, "pred_label"] == r.loc[w, "pred_label"]))
        s1, s2 = _id_set(m.loc[w, "cited_ids"]), _id_set(r.loc[w, "cited_ids"])
        jac.append(1.0 if not (s1 | s2) else len(s1 & s2) / len(s1 | s2))
    return {
        "n": float(len(common)),
        "n_compared": float(len(agree)),
        "n_both_failed": float(n_both_failed),
        "n_one_failed": float(n_one_failed),
        "label_agreement": float(np.mean(agree)) if agree else float("nan"),
        "citation_jaccard": float(np.mean(jac)) if jac else float("nan"),
    }
