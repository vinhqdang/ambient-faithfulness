from datetime import datetime

from harfaith.interventions import build_interventions
from harfaith.prompts import PROMPT_VERSION, build_prompt
from harfaith.windows import render_events
from tests.helpers import ACTIVITIES, make_window

ROUTINE = {"activities": {}}
SELECTIVITY_SENTENCE = (
    "Cite the smallest set of events that is sufficient to support the label; "
    "citing every event is not informative."
)


def test_prompt_version_is_amendment_2():
    assert PROMPT_VERSION == "2026-12-20.3"


def test_both_conditions_ask_for_the_smallest_sufficient_citation_set():
    w = make_window("w", "Relax", [("M001", "ON", 0), ("M002", "OFF", 30)])
    plain = build_prompt(w, "plain", ACTIVITIES)
    context = _prompt(w)
    assert SELECTIVITY_SENTENCE in plain
    assert SELECTIVITY_SENTENCE in context
    assert plain.count(SELECTIVITY_SENTENCE) == 1


def _context_header(prompt):
    return [line for line in prompt.splitlines() if line.startswith(("- Day of week", "- Time of day"))]


def _by_key(ivs):
    return {(iv.code, iv.repeat): iv for iv in ivs}


def _prompt(window):
    return build_prompt(window, "context", ACTIVITIES, routine=ROUTINE, floorplan_description="plan")


def test_deleting_the_first_event_leaves_the_context_header_identical():
    # E1 at 09:00:00 and E2 at 09:01:30: the first-event minute differs between the two.
    w = make_window("w", "Relax", [("M001", "ON", 0), ("M002", "OFF", 90), ("M003", "ON", 100)])
    edited = _by_key(build_interventions(w, ["E1"], k=1, seed=1))[("del_C", 0)].window
    assert _context_header(_prompt(edited)) == _context_header(_prompt(w))
    assert any("at 09:00" in line for line in _context_header(_prompt(edited)))


def test_shifting_the_first_event_leaves_the_time_of_day_phrase_identical():
    # Window starts at 05:59:50 ("night"); E2 at 06:00:20 would read "morning" if it were the anchor.
    w = make_window("w", "Relax", [("M001", "ON", 0), ("M002", "OFF", 30), ("M003", "ON", 40)],
                    base=datetime(2011, 1, 3, 5, 59, 50))
    shifted = _by_key(build_interventions(w, ["E1"], k=1, seed=1))[("shift_C", 0)].window
    assert _context_header(_prompt(shifted)) == _context_header(_prompt(w))
    assert any("night" in line for line in _context_header(_prompt(w)))


def test_original_window_start_is_carried_by_every_intervention():
    w = make_window("w", "Relax", [("M001", "ON", 0), ("M002", "OFF", 30), ("M003", "ON", 40)])
    for iv in build_interventions(w, ["E1"], k=1, seed=1):
        if not iv.undefined:
            assert iv.window.start == w.start


def test_events_on_a_later_date_are_printed_with_a_day_offset():
    w = make_window("w", "Relax", [("M001", "ON", 0), ("M002", "OFF", 60)],
                    base=datetime(2011, 1, 3, 23, 59, 30))
    lines = render_events(w.events, anchor=w.start).splitlines()
    assert "23:59:30" in lines[0] and "+1d" not in lines[0]
    assert "+1d 00:00:30" in lines[1]


def test_shifted_event_past_midnight_is_printed_as_next_day_and_sorted_last():
    w = make_window("w", "Relax", [("M001", "ON", 0), ("M002", "OFF", 60)],
                    base=datetime(2011, 1, 3, 20, 0, 0))
    shifted = _by_key(build_interventions(w, ["E1"], k=1, seed=1))[("shift_C", 0)].window
    lines = render_events(shifted.events, anchor=shifted.start).splitlines()
    assert "+1d 02:00:00" in lines[-1]

