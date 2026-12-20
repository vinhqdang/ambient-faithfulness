"""Shared helpers for tests: small synthetic windows and sensor maps."""

from datetime import datetime, timedelta

from harfaith.config import SensorInfo
from harfaith.windows import Event, Window

SENSORS = {
    "M001": SensorInfo("M001", "motion", "bedroom"),
    "M002": SensorInfo("M002", "motion", "kitchen"),
    "M003": SensorInfo("M003", "motion", "hallway"),
    "D001": SensorInfo("D001", "door", "front door"),
}
ACTIVITIES = ["Eating", "Relax", "Sleeping"]


def make_window(wid, label, rows, split="eval", base=datetime(2011, 1, 3, 9, 0, 0)):
    """rows: list of (sensor, value, seconds_after_base)."""
    events = []
    for i, (sensor, value, sec) in enumerate(rows, start=1):
        info = SENSORS[sensor]
        ts = base + timedelta(seconds=sec)
        events.append(Event(eid=f"E{i}", ts=ts, sensor=sensor, stype=info.stype,
                            location=info.location, value=value))
    return Window(window_id=wid, label=label, start=events[0].ts, end=events[-1].ts,
                  split=split, events=events, n_events_total=len(events))
