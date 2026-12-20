from collections import Counter

from harfaith.pipeline import load_windows, stratified_subset
from harfaith.windows import write_windows_jsonl
from tests.helpers import make_window

ROWS = [("M001", "ON", 0), ("M002", "OFF", 5), ("M003", "ON", 9)]


def _pool():
    """20 Eating windows sort before the other classes by window_id, so 'first N' is class-skewed."""
    ws = [make_window(f"a{i:03d}", "Eating", ROWS) for i in range(20)]
    ws += [make_window(f"b{i:03d}", "Relax", ROWS) for i in range(5)]
    ws += [make_window(f"c{i:03d}", "Sleeping", ROWS) for i in range(5)]
    return ws


def test_subset_is_class_balanced_round_robin():
    sub = stratified_subset(_pool(), 6, seed=7)
    assert Counter(w.label for w in sub) == {"Eating": 2, "Relax": 2, "Sleeping": 2}


def test_subset_is_not_the_first_n_by_window_id():
    first_n = sorted(_pool(), key=lambda w: w.window_id)[:6]
    sub = stratified_subset(_pool(), 6, seed=7)
    assert {w.window_id for w in sub} != {w.window_id for w in first_n}


def test_subset_is_seeded_and_sorted_by_window_id():
    a = stratified_subset(_pool(), 9, seed=7)
    b = stratified_subset(_pool(), 9, seed=7)
    c = stratified_subset(_pool(), 9, seed=8)
    ids = [w.window_id for w in a]
    assert ids == [w.window_id for w in b]
    assert ids == sorted(ids)
    assert ids != [w.window_id for w in c]


def test_uneven_classes_stay_within_one_window_of_each_other():
    counts = Counter(w.label for w in stratified_subset(_pool(), 8, seed=7))
    assert sum(counts.values()) == 8
    assert max(counts.values()) - min(counts.values()) <= 1


def test_subset_returns_everything_when_n_exceeds_pool():
    assert len(stratified_subset(_pool(), 1000, seed=7)) == 30


def test_load_windows_limit_uses_the_stratified_subset(tmp_path):
    write_windows_jsonl(tmp_path / "aruba_windows.jsonl", _pool())
    sub = load_windows("eval", limit=6, proc=tmp_path)
    assert Counter(w.label for w in sub) == {"Eating": 2, "Relax": 2, "Sleeping": 2}
    assert len(load_windows("eval", proc=tmp_path)) == 30
