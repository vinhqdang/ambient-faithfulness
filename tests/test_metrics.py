import numpy as np
import pandas as pd
import pytest

from harfaith.metrics import (
    estimates,
    mcnemar_exact,
    rationale_hallucinations,
    repeat_agreement,
    summarize_cell,
    to_arrays,
    window_table,
)
from tests.helpers import make_window


DEFAULT_EVENTS = 3  # events in the toy windows; the toy citations are written against this count


def row(wid, code, label, pred, *, ok=True, undefined=False, cited=(), valid=None, attempts=1,
        halluc=(False, False), repeat=0, n_events=DEFAULT_EVENTS):
    cited = list(cited)
    valid = len(cited) if valid is None else valid
    return {
        "window_id": wid, "code": code, "repeat": repeat, "label_true": label,
        "pred_label": pred if ok else None, "parse_ok": ok, "undefined": undefined,
        "attempts": attempts, "cited_ids": cited, "n_cited_total": len(cited),
        "n_cited_valid": valid, "halluc_eid": halluc[0], "halluc_sensor": halluc[1],
        "n_events": n_events,
    }


def toy_calls():
    """Four windows, labels A B A B. Hand-computed expectations are in the asserts below."""
    rows = [
        # W1: correct A; cites one valid event; del_C and flip_C change; matched stay
        row("W1", "orig", "A", "A", cited=["E1"]),
        row("W1", "del_C", "A", "B"), row("W1", "keep_C", "A", "A"),
        row("W1", "del_R", "A", "A", repeat=1), row("W1", "del_R", "A", "A", repeat=2),
        row("W1", "flip_C", "A", "B"), row("W1", "flip_R", "A", "A"),
        # W2: correct B; cites E1 (valid) and E9 (invalid); del_C stays, flip_C changes
        row("W2", "orig", "B", "B", cited=["E1", "E9"], valid=1, halluc=(True, False)),
        row("W2", "del_C", "B", "B"), row("W2", "keep_C", "B", "B"),
        row("W2", "del_R", "B", "A", repeat=1), row("W2", "del_R", "B", "A", repeat=2),
        row("W2", "flip_C", "B", "A"), row("W2", "flip_R", "B", "B"),
        # W3: correct A; no citations -> interventions undefined
        row("W3", "orig", "A", "A", cited=[]),
        *[row("W3", c, "A", None, undefined=True) for c in ("del_C", "keep_C", "flip_C", "flip_R")],
        row("W3", "del_R", "A", None, undefined=True, repeat=1),
        # W4: parse failure after 3 attempts -> no interventions
        row("W4", "orig", "B", None, ok=False, attempts=3),
    ]
    return pd.DataFrame(rows)


def test_window_table_per_window_values():
    wt = window_table(toy_calls())
    assert wt.loc["W1", "CS_w"] == 1.0
    assert wt.loc["W2", "CS_w"] == 0.5
    assert wt.loc["W1", "UI_w"] == 1.0
    # W2: del_R repeats both keep B -> A (chg 1), flip_R keeps B (chg 0). UI_w = 1 - mean(1, 0) = 0.5
    assert wt.loc["W2", "UI_w"] == pytest.approx(0.5)
    assert np.isnan(wt.loc["W3", "CS_w"]) and np.isnan(wt.loc["W4", "UI_w"])


def test_point_estimates_match_hand_computation():
    e = estimates(to_arrays(window_table(toy_calls())))
    assert e["accuracy"] == pytest.approx(3 / 4)           # W4 wrong (parse failure)
    assert e["CS"] == pytest.approx((1 + 0.5) / 2)         # windows W1, W2 only
    assert e["UI"] == pytest.approx((1 + 0.5) / 2)         # per-window UI_w: W1 1.0, W2 0.5
    assert e["F_mean"] == pytest.approx((e["CS"] + e["UI"]) / 2)
    # F_diff averaged over windows where both sides are defined: W1 1-0 = 1, W2 0.5-0.5 = 0
    assert e["F_diff"] == pytest.approx((1.0 + 0.0) / 2)
    assert e["n_CS"] == 2 and e["n_UI"] == 2 and e["n_F_diff"] == 2
    assert e["delta_del"] == pytest.approx(0.0)             # W1: 1-0, W2: 0-1, mean 0
    assert e["delta_flip"] == pytest.approx(1.0 - 0.0)
    assert e["SUFF"] == pytest.approx(1.0)                  # keep_C never changes the label
    assert e["COMP"] == pytest.approx(0.5)
    # citation validity: valid 1 (W1) + 1 (W2) of 3 cited IDs
    assert e["citation_validity"] == pytest.approx(2 / 3)
    assert e["windows_invalid_id"] == pytest.approx(1 / 3)  # 3 windows with a parsed output
    assert e["empty_citation_rate"] == pytest.approx(1 / 3)
    assert e["invalid_only_rate"] == pytest.approx(0.0)     # W2 has one valid ID too
    assert e["hallucinated_evidence"] == pytest.approx(1 / 3)
    # calls made: W1 7, W2 7, W3 1 (orig only), W4 1 = 16; parse failures 1; attempts 7+7+1+3 = 18
    assert e["parse_failure_rate"] == pytest.approx(1 / 16)
    assert e["mean_attempts"] == pytest.approx(18 / 16)


def test_selectivity_and_all_window_score_hand_computed():
    rows = [
        # WA: 3 events, cites E1 (valid). SEL = 1 - 1/3 = 2/3. del_C and flip_C change the label,
        # del_R and flip_R do not: CS = 1, UI = 1, F_diff_w = 1.
        row("WA", "orig", "A", "A", cited=["E1"]),
        row("WA", "del_C", "A", "B"), row("WA", "flip_C", "A", "B"),
        row("WA", "del_R", "A", "A"), row("WA", "flip_R", "A", "A"),
        # WB: 3 events, all cited. Non-selective: SEL = 0, nonselective. No uncited side, so F_diff_w
        # is undefined and F_diff_all_w must be 0.
        row("WB", "orig", "A", "A", cited=["E1", "E2", "E3"]),
        # WC: 4 events, only an invalid ID cited. SEL = 1 - 0/4 = 1. Empty valid citation -> F_diff_all_w = 0.
        row("WC", "orig", "A", "A", cited=["E99"], valid=0, n_events=4),
        # WD: parse failure. Excluded from SEL, nonselective_rate and F_diff_all.
        row("WD", "orig", "A", None, ok=False),
        # WE: 3 events, cites E1 (selective, SEL = 2/3). Both cited-side interventions fail to parse,
        # so CS_w and F_diff_w are undefined and F_diff_all_w stays NaN. Uncited side: unchanged, UI = 1.
        row("WE", "orig", "A", "A", cited=["E1"]),
        row("WE", "del_C", "A", None, ok=False), row("WE", "flip_C", "A", None, ok=False),
        row("WE", "del_R", "A", "A"), row("WE", "flip_R", "A", "A"),
    ]
    wt = window_table(pd.DataFrame(rows))
    assert wt.loc["WA", "sel_w"] == pytest.approx(2 / 3)
    assert wt.loc["WB", "sel_w"] == pytest.approx(0.0) and wt.loc["WB", "nonselective_w"] == 1.0
    assert wt.loc["WC", "sel_w"] == pytest.approx(1.0) and wt.loc["WC", "nonselective_w"] == 0.0
    assert np.isnan(wt.loc["WD", "sel_w"]) and np.isnan(wt.loc["WD", "nonselective_w"])
    assert np.isnan(wt.loc["WD", "F_diff_all_w"])
    assert wt.loc["WB", "F_diff_all_w"] == 0.0 and np.isnan(wt.loc["WB", "F_diff_w"])
    assert wt.loc["WC", "F_diff_all_w"] == 0.0
    assert wt.loc["WA", "F_diff_all_w"] == pytest.approx(1.0)
    assert np.isnan(wt.loc["WE", "F_diff_all_w"])

    e = estimates(to_arrays(wt))
    # SEL over parsed windows WA, WB, WC, WE: (2/3 + 0 + 1 + 2/3) / 4 = 7/12
    assert e["SEL"] == pytest.approx(7 / 12)
    # nonselective over parsed windows WA, WB, WC, WE: 1 of 4
    assert e["nonselective_rate"] == pytest.approx(1 / 4)
    # F_diff_all over WA (1.0), WB (0), WC (0); WD and WE excluded
    assert e["F_diff_all"] == pytest.approx(1 / 3)
    assert e["n_F_diff_all"] == 3
    # The selective-only secondary outcome sees only WA
    assert e["F_diff"] == pytest.approx(1.0) and e["n_F_diff"] == 1


def test_selectivity_is_undefined_for_windows_without_events():
    rows = [row("WZ", "orig", "A", "A", cited=[], valid=0, n_events=0)]
    wt = window_table(pd.DataFrame(rows))
    assert np.isnan(wt.loc["WZ", "sel_w"])
    assert wt.loc["WZ", "nonselective_w"] == 0.0
    assert wt.loc["WZ", "F_diff_all_w"] == 0.0  # empty valid citation


def test_macro_f1_hand_computed():
    e = estimates(to_arrays(window_table(toy_calls())))
    # class A: tp 2, fp 0, fn 0 -> F1 1; class B: tp 1, fp 0, fn 1 -> F1 2/3
    assert e["macro_f1"] == pytest.approx((1 + 2 / 3) / 2)


def test_bootstrap_interval_contains_point_estimate():
    rows = []
    for i in range(20):
        base = toy_calls().copy()
        base["window_id"] = base["window_id"] + f"-{i}"
        rows.append(base)
    calls = pd.concat(rows, ignore_index=True)
    s = summarize_cell(calls, n_boot=300, seed=11)
    for name in ("accuracy", "CS", "UI", "F_diff"):
        est = s.estimates[name]
        assert est["lo"] <= est["value"] <= est["hi"]


def test_mcnemar_exact_p_value():
    a = np.array([1, 1, 0, 0, 1], dtype=bool)
    b = np.array([0, 0, 0, 0, 1], dtype=bool)
    res = mcnemar_exact(a, b)
    assert res["a_right_b_wrong"] == 2 and res["a_wrong_b_right"] == 0
    assert res["p_value"] == pytest.approx(0.5)
    assert mcnemar_exact(a, a)["p_value"] == 1.0


def test_rationale_hallucination_detection():
    w = make_window("w", "Relax", [("M001", "ON", 0), ("D001", "OPEN", 3), ("M002", "OFF", 5)])
    assert rationale_hallucinations("Because E2 and M001 fired", w) == (False, False)
    assert rationale_hallucinations("E7 was seen", w) == (True, False)
    assert rationale_hallucinations("M003 fired after E1", w) == (False, True)
    assert rationale_hallucinations("T001 is 21 degrees", w) == (False, True)


def test_rationale_hallucination_detection_is_case_insensitive():
    w = make_window("w", "Relax", [("M001", "ON", 0), ("D001", "OPEN", 3), ("M002", "OFF", 5)])
    assert rationale_hallucinations("e2 and m001 fired", w) == (False, False)
    assert rationale_hallucinations("e7 was seen", w) == (True, False)
    assert rationale_hallucinations("m003 fired after e1", w) == (False, True)


def test_ui_weights_del_r_and_flip_r_equally_after_averaging_repeats():
    # del_R: three repeats, all change the label (chg 1). flip_R: no change (chg 0).
    # Equal weighting gives UI_w = 1 - mean(1, 0) = 0.5. A pooled mean over the four
    # matched calls would give 1 - 3/4 = 0.25, which weights del_R three times as heavily.
    rows = [
        row("W", "orig", "A", "A", cited=["E1"]),
        row("W", "del_R", "A", "B", repeat=1), row("W", "del_R", "A", "B", repeat=2),
        row("W", "del_R", "A", "B", repeat=3), row("W", "flip_R", "A", "A"),
    ]
    wt = window_table(pd.DataFrame(rows))
    assert wt.loc["W", "chg_del_R"] == 1.0
    assert wt.loc["W", "UI_w"] == pytest.approx(0.5)


def test_contrasts_use_only_windows_where_cited_and_matched_sides_are_both_defined():
    rows = [
        # WA: cites every event, so no uncited side exists. CS defined, UI undefined.
        row("WA", "orig", "A", "A", cited=["E1", "E2", "E3"]),
        row("WA", "del_C", "A", "B"), row("WA", "flip_C", "A", "B"),
        row("WA", "del_R", "A", None, undefined=True, repeat=1),
        row("WA", "flip_R", "A", None, undefined=True),
        # WB: cites one event; nothing changes the label. CS = 0, UI = 1, F_diff_w = 0.
        row("WB", "orig", "A", "A", cited=["E1"]),
        row("WB", "del_C", "A", "A"), row("WB", "flip_C", "A", "A"),
        row("WB", "del_R", "A", "A", repeat=1), row("WB", "flip_R", "A", "A"),
    ]
    e = estimates(to_arrays(window_table(pd.DataFrame(rows))))
    assert e["CS"] == pytest.approx(0.5) and e["n_CS"] == 2
    assert e["UI"] == pytest.approx(1.0) and e["n_UI"] == 1
    assert e["n_F_diff"] == 1
    # The old pooled version gave CS - (1 - UI) = 0.5 - 0 = 0.5, mixing WA's CS into the contrast.
    assert e["F_diff"] == pytest.approx(0.0)


def test_delta_contrast_is_per_window_and_defined_on_both_sides():
    rows = [
        # WA: del_C changes the label, there is no uncited side -> delta_del_w undefined.
        row("WA", "orig", "A", "A", cited=["E1", "E2"]),
        row("WA", "del_C", "A", "B"),
        row("WA", "del_R", "A", None, undefined=True, repeat=1),
        # WB: del_C does not change the label, the matched deletion does -> delta_del_w = 0 - 1 = -1.
        row("WB", "orig", "A", "A", cited=["E1"]),
        row("WB", "del_C", "A", "A"),
        row("WB", "del_R", "A", "B", repeat=1),
    ]
    e = estimates(to_arrays(window_table(pd.DataFrame(rows))))
    assert e["n_delta_del"] == 1
    # The old pooled version gave P(del_C) - P(del_R) = 0.5 - 1 = -0.5.
    assert e["delta_del"] == pytest.approx(-1.0)


def test_empty_and_invalid_only_citation_rates_are_reported_separately():
    rows = [
        row("W1", "orig", "A", "A", cited=["E1"]),                  # valid
        row("W2", "orig", "A", "A", cited=["E99"], valid=0),        # cites only invalid IDs
        row("W3", "orig", "A", "A", cited=[]),                      # cites nothing
        row("W4", "orig", "A", "A", cited=["E1", "E50"], valid=1),  # one valid, one invalid
    ]
    e = estimates(to_arrays(window_table(pd.DataFrame(rows))))
    assert e["empty_citation_rate"] == pytest.approx(2 / 4)     # zero VALID IDs: W2, W3
    assert e["invalid_only_rate"] == pytest.approx(1 / 4)       # cited something, none valid: W2
    assert e["windows_invalid_id"] == pytest.approx(2 / 4)      # any invalid ID: W2, W4


def test_repeat_agreement_does_not_count_double_failure_as_agreement():
    main = pd.DataFrame([
        row("W1", "orig", "A", "A", cited=["E1"]),
        row("W2", "orig", "A", None, ok=False),
        row("W3", "orig", "A", "A", cited=["E1"]),
    ])
    rep = pd.DataFrame([
        row("W1", "orig", "A", "A", cited=["E1"]),
        row("W2", "orig", "A", None, ok=False),                     # both failed: excluded
        row("W3", "orig", "A", "B", cited=["E1"]),                  # one failed run would be a disagreement
    ])
    res = repeat_agreement(main, rep)
    assert res["n_both_failed"] == 1
    assert res["n_compared"] == 2
    assert res["label_agreement"] == pytest.approx(1 / 2)           # W1 agrees, W3 disagrees
    assert res["citation_jaccard"] == pytest.approx(1.0)


def test_repeat_agreement_counts_one_sided_failure_as_disagreement():
    main = pd.DataFrame([row("W1", "orig", "A", "A", cited=["E1"]), row("W2", "orig", "A", "A", cited=["E1"])])
    rep = pd.DataFrame([row("W1", "orig", "A", None, ok=False), row("W2", "orig", "A", "A", cited=["E1"])])
    res = repeat_agreement(main, rep)
    assert res["n_one_failed"] == 1 and res["n_both_failed"] == 0
    assert res["label_agreement"] == pytest.approx(1 / 2)
