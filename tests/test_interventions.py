from datetime import timedelta

import pytest

from harfaith.interventions import CODES, build_interventions, derive_rng
from tests.helpers import make_window

# Six events: E1..E6 at 0,4,8,12,16,20 s. Cited = E2, E5 (E99 is not in the window).
ROWS = [
    ("M001", "ON", 0),
    ("M002", "OFF", 4),
    ("M003", "ON", 8),
    ("D001", "OPEN", 12),
    ("M001", "OFF", 16),
    ("M002", "ON", 20),
]
CITED = ["E2", "E5", "E99"]


@pytest.fixture
def window():
    return make_window("w-test", "Relax", ROWS)


def by_key(ivs):
    return {(iv.code, iv.repeat): iv for iv in ivs}


def test_codes_and_repeats(window):
    ivs = build_interventions(window, CITED, k=3, seed=1)
    keys = [(iv.code, iv.repeat) for iv in ivs]
    assert keys == [("del_C", 0), ("keep_C", 0), ("del_R", 1), ("del_R", 2), ("del_R", 3),
                    ("flip_C", 0), ("flip_R", 0), ("shift_C", 0), ("shift_R", 0)]
    assert {iv.code for iv in ivs} == set(CODES)


def test_del_c_removes_exactly_cited_and_renumbers(window):
    iv = by_key(build_interventions(window, CITED, seed=1))[("del_C", 0)]
    assert not iv.undefined
    assert len(iv.window.events) == 4
    assert [e.eid for e in iv.window.events] == ["E1", "E2", "E3", "E4"]
    assert sorted(iv.id_map.values()) == ["E1", "E3", "E4", "E6"]
    assert iv.targets == ("E2", "E5")


def test_keep_c_keeps_exactly_cited(window):
    iv = by_key(build_interventions(window, CITED, seed=1))[("keep_C", 0)]
    assert sorted(iv.id_map.values()) == ["E2", "E5"]
    assert [e.eid for e in iv.window.events] == ["E1", "E2"]
    assert [e.value for e in iv.window.events] == ["OFF", "OFF"]


def test_del_r_matches_cited_size_and_avoids_cited(window):
    for iv in build_interventions(window, CITED, k=3, seed=1):
        if iv.code != "del_R":
            continue
        assert len(iv.targets) == 2
        assert not set(iv.targets) & {"E2", "E5"}
        assert len(iv.window.events) == 4
        assert {"E2", "E5"} <= set(iv.id_map.values())


def test_matched_short_flag_when_uncited_pool_is_small(window):
    cited = ["E1", "E2", "E3", "E4", "E5"]  # |C|=5, |U|=1
    ivs = by_key(build_interventions(window, cited, k=2, seed=3))
    iv = ivs[("del_R", 1)]
    assert iv.matched_short and not iv.undefined
    assert iv.targets == ("E6",)
    assert len(iv.window.events) == 5


def test_undefined_when_no_cited_event_in_window(window):
    ivs = build_interventions(window, ["E99"], k=3, seed=1)
    assert len(ivs) == 9
    assert all(iv.undefined and iv.window is None for iv in ivs)
    assert all(iv.id_map == {} for iv in ivs)


def test_undefined_when_cited_list_empty(window):
    assert all(iv.undefined for iv in build_interventions(window, [], seed=1))


def test_flip_c_inverts_cited_values_only(window):
    iv = by_key(build_interventions(window, CITED, seed=1))[("flip_C", 0)]
    new_of = {orig: new for new, orig in iv.id_map.items()}
    value_of = {orig: e.value for orig, e in zip(
        [iv.id_map[e.eid] for e in iv.window.events], iv.window.events)}
    assert value_of["E2"] == "ON" and window.events[1].value == "OFF"    # motion OFF -> ON
    assert value_of["E5"] == "ON" and window.events[4].value == "OFF"    # motion OFF -> ON
    assert value_of["E1"] == window.events[0].value                       # uncited unchanged
    assert [e.ts for e in iv.window.events] == [e.ts for e in window.events]
    assert new_of["E2"] == "E2"


def test_flip_r_flips_exactly_cited_size_uncited_events(window):
    iv = by_key(build_interventions(window, CITED, seed=1))[("flip_R", 0)]
    original_value = {e.eid: e.value for e in window.events}
    flipped = {iv.id_map[n.eid] for n in iv.window.events if n.value != original_value[iv.id_map[n.eid]]}
    assert len(flipped) == 2
    assert flipped == set(iv.targets)
    assert not flipped & {"E2", "E5"}


def test_every_intervention_keeps_the_original_window_start(window):
    for iv in build_interventions(window, CITED, k=3, seed=1):
        if not iv.undefined:
            assert iv.window.start == window.start


def test_shift_c_moves_cited_later_and_resorts(window):
    iv = by_key(build_interventions(window, CITED, seed=1))[("shift_C", 0)]
    ts = [e.ts for e in iv.window.events]
    assert ts == sorted(ts)
    assert [e.eid for e in iv.window.events] == [f"E{i}" for i in range(1, 7)]
    # E2 (4 s) and E5 (16 s) both move +6 h, so they become the last two events in that order
    assert iv.id_map["E5"] == "E2" and iv.id_map["E6"] == "E5"
    assert iv.window.events[-2].ts == window.events[1].ts + timedelta(hours=6)


def test_shift_r_only_touches_uncited(window):
    iv = by_key(build_interventions(window, CITED, seed=1))[("shift_R", 0)]
    moved = {iv.id_map[e.eid] for e in iv.window.events
             if e.ts != window.events[int(iv.id_map[e.eid][1:]) - 1].ts}
    assert len(moved) == 2 and not moved & {"E2", "E5"}


def test_rng_reproducible_and_keyed():
    a = derive_rng(1, "w", "del_R", 1).integers(0, 10**9, 5)
    b = derive_rng(1, "w", "del_R", 1).integers(0, 10**9, 5)
    c = derive_rng(1, "w", "del_R", 2).integers(0, 10**9, 5)
    assert list(a) == list(b)
    assert list(a) != list(c)


def test_interventions_reproducible_across_calls(window):
    a = build_interventions(window, CITED, k=3, seed=42)
    b = build_interventions(window, CITED, k=3, seed=42)
    assert [iv.id_map for iv in a] == [iv.id_map for iv in b]
    assert [iv.targets for iv in a] == [iv.targets for iv in b]
