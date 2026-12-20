import numpy as np
import pandas as pd
import pytest

from harfaith.metrics import estimates, to_arrays, window_table
from harfaith.pipeline import collect_calls
from harfaith.run_llm import CallResult
from harfaith.sanity_checks import (
    TreeBaseline,
    generate_planted_windows,
    run_planted_check,
    run_tree_check,
)
from harfaith.windows import Window
from tests.helpers import SENSORS, make_window


def test_planted_evidence_separates_faithful_from_scripted_alternatives():
    res = run_planted_check(n_per_class=20, k=3)
    assert res["agents"]["faithful"]["F_diff"] > res["agents"]["unfaithful"]["F_diff"] + 0.5
    assert res["agents"]["faithful"]["F_diff"] > res["agents"]["misattributing"]["F_diff"] + 0.5
    assert res["passed"]
    assert res["agents"]["unfaithful"]["CS"] == 0.0
    assert res["agents"]["misattributing"]["CS"] == 0.0


def test_planted_windows_have_unique_decisive_pairs():
    items = generate_planted_windows(10, seed=3)
    assert len(items) == 30
    for w, label in items:
        assert isinstance(w, Window)
        assert 9 <= len(w.events) <= 21
        assert w.events[0].value in ("ON", "OFF", "OPEN", "CLOSE")
        decisive = [e for e in w.events if e.sensor in ("M003", "M009", "M014") and e.value == "ON"]
        assert len(decisive) == 1
        assert decisive[0].eid != "E1"


def _synthetic(n, seed):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        rows = []
        for j in range(int(rng.integers(4, 9))):
            sensor = str(rng.choice(["M001", "M002", "M003", "D001"]))
            value = ("ON" if rng.random() < 0.5 else "OFF") if sensor != "D001" else \
                ("OPEN" if rng.random() < 0.5 else "CLOSE")
            rows.append((sensor, value, 10 * j + int(rng.integers(0, 5))))
        label = "Eating" if sum(1 for r in rows if r[0] == "M001" and r[1] == "ON") >= 2 else "Relax"
        out.append(make_window(f"s{i:04d}", label, rows))
    return out


def test_tree_baseline_has_unit_ui_under_matched_uncited_edits():
    train = _synthetic(300, seed=1)
    eval_ = _synthetic(120, seed=2)
    res = run_tree_check(eval_, train, sensors=sorted(SENSORS), k=3, seed=5)
    assert res["changed_under_del_R_flip_R"] == {"del_R": 0, "flip_R": 0}
    assert res["estimates"]["UI"] == 1.0


def test_tree_citations_cover_path_sensors_and_first_event():
    train = _synthetic(200, seed=4)
    tree = TreeBaseline(train, sorted(SENSORS), seed=5)
    w = train[0]
    p = tree.predict(w)
    assert p.parse_ok and p.label in ("Eating", "Relax")
    assert set(p.cited_event_ids) <= set(w.eids())


def test_collect_calls_with_tree_predictor_yields_rows_for_every_window():
    train = _synthetic(150, seed=6)
    eval_ = _synthetic(10, seed=7)
    tree = TreeBaseline(train, sorted(SENSORS), seed=5)

    def predict(w):
        return CallResult(parsed=tree.predict(w), raw_text="", attempts=1, cached=False,
                          model_version="tree", usage=[], prompt_sha256="", key="",
                          timestamp="", raw_texts=[])

    rows = collect_calls(eval_, predict, split="eval", k=3, seed=1)
    wt = window_table(pd.DataFrame(rows))
    assert len(wt) == 10
    est = estimates(to_arrays(wt))
    assert est["UI"] == 1.0


def test_faithful_agent_is_fully_sensitive_to_its_cited_event():
    # Before the fallback fix, Relax windows lost their decisive event and the fallback was also "Relax",
    # so deleting it did not change the label and CS was 2/3.
    res = run_planted_check(n_per_class=20, k=3)
    faithful = res["agents"]["faithful"]
    assert faithful["CS"] == pytest.approx(1.0)
    assert faithful["UI"] == pytest.approx(1.0)
    assert faithful["F_diff"] == pytest.approx(1.0)


def test_fallback_label_is_never_a_planted_class():
    from harfaith.sanity_checks import FALLBACK_LABEL, PLANT_CLASSES, PLANT_LABELS

    assert FALLBACK_LABEL not in PLANT_CLASSES
    assert set(PLANT_LABELS) == set(PLANT_CLASSES) | {FALLBACK_LABEL}
