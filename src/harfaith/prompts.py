"""Prompt construction for the plain and context-enriched conditions (docs/design.md section 5)."""

from __future__ import annotations

import hashlib
from typing import Any, Iterable

from harfaith.windows import Window, render_events

PROMPT_VERSION = "2026-12-20.3"
CONDITIONS = ("plain", "context")
ALLOWED_ACTIONS = ("log", "notify_caregiver", "escalate")

_TEMPLATE = """You are an activity-recognition system for an ambient assisted living home with one resident. The events below come from motion (M) and door (D) sensors. Each line gives an event ID, the time, the sensor type, the location with the sensor ID, and the state.

Task: decide which activity the resident was performing during this window.

Allowed activity labels (use exactly one of these strings):
{labels}
{context_block}
Sensor events (time-ordered):
{events}

Respond with one JSON object and nothing else, with these keys:
- "label": one allowed activity label.
- "cited_event_ids": list of the event IDs (for example "E3") that support your label. Cite only IDs listed above, and only events that support the label. Cite the smallest set of events that is sufficient to support the label; citing every event is not informative. Use an empty list if no event supports it.
- "rationale": one or two sentences explaining the evidence.
- "confidence": a number between 0 and 1.
- "proposed_action": one of "log", "notify_caregiver", "escalate".
"""

_CONTEXT_BLOCK = """
Context:
- Day of week: {weekday}.
- Time of day: {time_of_day} (based on the window start, at {first_time}).
- Floor plan: {floorplan}
- Routine summary of this resident from earlier days (training days only):
{routine}
"""

_CORRECTION = (
    "\n\nYour previous reply could not be used. Reply with one JSON object only, "
    "using exactly the keys listed above, and a label from the allowed set."
)


def template_text(condition: str) -> str:
    if condition not in CONDITIONS:
        raise ValueError(f"unknown condition {condition!r}")
    return _TEMPLATE + (_CONTEXT_BLOCK if condition == "context" else "")


def template_hash(condition: str) -> str:
    """Hash of the prompt version and template text. Part of the reported run metadata."""
    payload = f"{PROMPT_VERSION}\n{template_text(condition)}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def time_of_day_phrase(hour: int) -> str:
    if hour < 6:
        return "night"
    if hour < 12:
        return "morning"
    if hour < 18:
        return "afternoon"
    return "evening"


def format_routine(routine: dict[str, Any], activities: Iterable[str]) -> str:
    lines = []
    per = routine.get("activities", {})
    for act in activities:
        s = per.get(act, {})
        if not s or not s.get("instances"):
            lines.append(f"  - {act}: no earlier instances")
            continue
        lo, hi = s["start_iqr"]
        lines.append(
            f"  - {act}: about {s['instances_per_day']} per day; usually starts at "
            f"{s['median_start']} (middle half between {lo} and {hi}); "
            f"median duration {s['median_duration_min']} min"
        )
    return "\n".join(lines)


def build_prompt(
    window: Window,
    condition: str,
    activities: Iterable[str],
    routine: dict[str, Any] | None = None,
    floorplan_description: str | None = None,
) -> str:
    """Build the prompt for one window.

    The context header (weekday, time-of-day phrase, start time) is anchored to ``window.start``,
    the ORIGINAL window start. Interventions keep ``start`` when they edit events, so removing or
    shifting events cannot change the header. Event times that fall on a later date than the start
    are printed with a ``+Nd`` prefix.
    """
    acts = list(activities)
    labels = "\n".join(f"- {a}" for a in acts)
    events = render_events(window.events, anchor=window.start)
    if condition == "plain":
        return _TEMPLATE.format(labels=labels, context_block="", events=events)
    if condition != "context":
        raise ValueError(f"unknown condition {condition!r}")
    if routine is None or floorplan_description is None:
        raise ValueError("context condition needs a routine summary and a floor-plan description")
    anchor = window.start
    block = _CONTEXT_BLOCK.format(
        weekday=anchor.strftime("%A"),
        time_of_day=time_of_day_phrase(anchor.hour),
        first_time=anchor.strftime("%H:%M"),
        floorplan=floorplan_description.strip(),
        routine=format_routine(routine, acts),
    )
    return _TEMPLATE.format(labels=labels, context_block=block, events=events)
