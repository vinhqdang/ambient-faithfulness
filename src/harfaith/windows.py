"""Parse the CASAS Aruba event log and build one window per annotated activity instance.

Rules follow configs/aruba.yaml and docs/design.md section 4:

* A line is ``<date> <time> <sensor> <state> [<activity> begin|end]``. Whitespace may vary,
  fractional seconds may be missing, and a few lines are malformed. Malformed lines are
  dropped and counted.
* Only motion (``M``) and door (``D``) sensors are kept. Temperature sensors and the
  ENTERHOME / LEAVEHOME pseudo-sensors are dropped.
* An instance runs from the ``begin`` line of an activity to the next ``end`` line of the
  same activity. A second ``begin`` before an ``end`` discards the earlier open begin.
* The window holds the events from begin to end inclusive, sorted by time. The first
  ``max_events`` are kept. Instances with fewer than ``min_events`` events are dropped.
* Days are split chronologically: the first ``train_fraction`` of distinct calendar days
  (of kept windows) are training days.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from harfaith.config import SensorInfo, load_aruba_config, load_sensor_map, repo_path

WINDOW_SENSOR_TYPES = ("motion", "door")
VALID_STATES: dict[str, frozenset[str]] = {
    "motion": frozenset({"ON", "OFF"}),
    "door": frozenset({"OPEN", "CLOSE"}),
}
FLIP_STATE = {"ON": "OFF", "OFF": "ON", "OPEN": "CLOSE", "CLOSE": "OPEN"}

_TS_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})\s+(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?$")


@dataclass(frozen=True)
class Event:
    eid: str
    ts: datetime
    sensor: str
    stype: str
    location: str
    value: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "eid": self.eid,
            "ts": self.ts.isoformat(),
            "sensor": self.sensor,
            "stype": self.stype,
            "location": self.location,
            "value": self.value,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Event":
        return cls(
            eid=d["eid"],
            ts=datetime.fromisoformat(d["ts"]),
            sensor=d["sensor"],
            stype=d["stype"],
            location=d["location"],
            value=d["value"],
        )


@dataclass
class Window:
    window_id: str
    label: str
    start: datetime
    end: datetime
    split: str
    events: list[Event]
    n_events_total: int | None = None  # events before the max_events cap

    @property
    def day(self) -> date:
        return self.start.date()

    def eids(self) -> list[str]:
        return [e.eid for e in self.events]

    def sensors(self) -> set[str]:
        return {e.sensor for e in self.events}

    def to_dict(self) -> dict[str, Any]:
        return {
            "window_id": self.window_id,
            "label": self.label,
            "split": self.split,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "n_events_total": self.n_events_total,
            "events": [e.to_dict() for e in self.events],
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Window":
        return cls(
            window_id=d["window_id"],
            label=d["label"],
            start=datetime.fromisoformat(d["start"]),
            end=datetime.fromisoformat(d["end"]),
            split=d.get("split", ""),
            events=[Event.from_dict(e) for e in d["events"]],
            n_events_total=d.get("n_events_total"),
        )


# ---------------------------------------------------------------- parsing


def parse_timestamp(text: str) -> datetime | None:
    """Parse ``YYYY-MM-DD HH:MM:SS[.fraction]`` with any fraction length."""
    m = _TS_RE.match(text)
    if not m:
        return None
    y, mo, d, h, mi, s, frac = m.groups()
    micro = int((frac or "0")[:6].ljust(6, "0"))
    try:
        return datetime(int(y), int(mo), int(d), int(h), int(mi), int(s), micro)
    except ValueError:
        return None


@dataclass(frozen=True)
class ParsedLine:
    ts: datetime
    sensor: str
    value: str
    kind: str | None  # "begin", "end" or None
    activity: str | None


def parse_line(line: str) -> ParsedLine | None:
    parts = line.split()
    if len(parts) < 3:
        return None
    ts = parse_timestamp(f"{parts[0]} {parts[1]}")
    if ts is None:
        return None
    sensor = parts[2]
    value = parts[3] if len(parts) > 3 else ""
    rest = parts[4:]
    kind = activity = None
    if len(rest) >= 2 and rest[-1] in ("begin", "end"):
        kind, activity = rest[-1], rest[-2]
    return ParsedLine(ts=ts, sensor=sensor, value=value, kind=kind, activity=activity)


@dataclass(frozen=True)
class Instance:
    begin_line: int
    activity: str
    begin_ts: datetime
    end_ts: datetime
    start_pos: int  # index into ScanResult.events of the first event
    end_pos: int  # exclusive index into ScanResult.events


@dataclass
class ScanResult:
    events: list[tuple[datetime, str, str]]  # (ts, sensor, value), kept sensor lines only
    instances: list[Instance]
    stats: Counter = field(default_factory=Counter)


def scan_raw(
    path: str | Path,
    sensor_map: dict[str, SensorInfo],
    activities: Iterable[str],
) -> ScanResult:
    """Single pass over the raw log: keep valid motion/door events and pair activity markers."""
    activity_set = set(activities)
    events: list[tuple[datetime, str, str]] = []
    instances: list[Instance] = []
    open_begin: dict[str, tuple[int, datetime, int]] = {}
    stats: Counter = Counter()

    with Path(path).open(encoding="utf-8", errors="replace") as fh:
        for line_no, line in enumerate(fh):
            stats["lines"] += 1
            if not line.strip():
                stats["blank"] += 1
                continue
            pl = parse_line(line)
            if pl is None:
                stats["malformed_line"] += 1
                continue
            before = len(events)
            info = sensor_map.get(pl.sensor)
            if info is None:
                stats["dropped_unmapped_sensor"] += 1
            elif info.stype not in WINDOW_SENSOR_TYPES:
                stats["dropped_sensor_type"] += 1
            elif pl.value not in VALID_STATES[info.stype]:
                stats["dropped_bad_state"] += 1
            else:
                events.append((pl.ts, pl.sensor, pl.value))
                stats["kept_events"] += 1

            if pl.kind == "begin":
                if pl.activity not in activity_set:
                    stats["unknown_activity"] += 1
                else:
                    if pl.activity in open_begin:
                        stats["overlapping_begin"] += 1
                    open_begin[pl.activity] = (before, pl.ts, line_no)
            elif pl.kind == "end":
                if pl.activity not in activity_set:
                    stats["unknown_activity"] += 1
                elif pl.activity in open_begin:
                    start_pos, begin_ts, begin_line = open_begin.pop(pl.activity)
                    instances.append(
                        Instance(
                            begin_line=begin_line,
                            activity=pl.activity,
                            begin_ts=begin_ts,
                            end_ts=pl.ts,
                            start_pos=start_pos,
                            end_pos=len(events),
                        )
                    )
                else:
                    stats["end_without_begin"] += 1

    stats["unclosed_begin"] = len(open_begin)
    instances.sort(key=lambda inst: inst.begin_line)
    stats["instances_paired"] = len(instances)
    return ScanResult(events=events, instances=instances, stats=stats)


def build_instance_windows(
    scan: ScanResult,
    sensor_map: dict[str, SensorInfo],
    *,
    max_events: int,
    min_events: int,
) -> tuple[list[Window], Counter]:
    """Turn paired instances into windows. The window_id uses the index among all paired instances."""
    stats: Counter = Counter()
    windows: list[Window] = []
    for index, inst in enumerate(scan.instances):
        raw = sorted(scan.events[inst.start_pos : inst.end_pos], key=lambda t: t[0])
        if len(raw) < min_events:
            stats["dropped_too_few_events"] += 1
            continue
        kept = raw[:max_events]
        events = []
        for i, (ts, sensor, value) in enumerate(kept, start=1):
            info = sensor_map[sensor]
            events.append(
                Event(
                    eid=f"E{i}",
                    ts=ts,
                    sensor=sensor,
                    stype=info.stype,
                    location=info.location,
                    value=value,
                )
            )
        windows.append(
            Window(
                window_id=f"aruba-{index:06d}",
                label=inst.activity,
                start=inst.begin_ts,
                end=inst.end_ts,
                split="",
                events=events,
                n_events_total=len(raw),
            )
        )
        stats["kept_windows"] += 1
    stats["instances_total"] = len(scan.instances)
    return windows, stats


# ---------------------------------------------------------------- splitting and sampling


def split_days(windows: list[Window], train_fraction: float) -> tuple[list[date], set[date]]:
    """Return all distinct days and the set of training days (the first floor(f * n) days)."""
    days = sorted({w.day for w in windows})
    n_train = int(np.floor(train_fraction * len(days)))
    if n_train < 1:
        raise ValueError("train_fraction leaves no training days")
    return days, set(days[:n_train])


def sample_per_class(
    windows: Iterable[Window],
    activities: Iterable[str],
    n_per_class: int,
    rng: np.random.Generator,
) -> list[Window]:
    """Sample up to n windows per class without replacement, in a fixed class order."""
    by_label: dict[str, list[Window]] = defaultdict(list)
    for w in sorted(windows, key=lambda w: w.window_id):
        by_label[w.label].append(w)
    chosen: list[Window] = []
    for act in activities:
        pool = by_label.get(act, [])
        if len(pool) <= n_per_class:
            chosen.extend(pool)
        else:
            idx = np.sort(rng.choice(len(pool), size=n_per_class, replace=False))
            chosen.extend(pool[i] for i in idx)
    return chosen


@dataclass
class Dataset:
    all_windows: list[Window]
    train: list[Window]
    dev: list[Window]
    eval: list[Window]
    days: list[date]
    train_days: set[date]
    routine: dict[str, Any]
    stats: Counter


def routine_summary(train: list[Window], n_train_days: int, activities: Iterable[str]) -> dict[str, Any]:
    """Per-activity routine statistics computed from training-day windows only."""
    per: dict[str, Any] = {}
    for act in activities:
        ws = [w for w in train if w.label == act]
        n = len(ws)
        if n == 0:
            per[act] = {"instances": 0, "instances_per_day": 0.0, "median_start": None,
                        "start_iqr": None, "median_duration_min": None}
            continue
        starts = np.array([w.start.hour * 60 + w.start.minute + w.start.second / 60 for w in ws])
        durations = np.array([(w.end - w.start).total_seconds() / 60 for w in ws])
        # Start times are circular (night activities straddle midnight). Pick the 30-minute
        # origin on the day circle that gives the smallest interquartile range, then report
        # the quantiles back on the clock.
        origin = min(
            range(0, 24 * 60, 30),
            key=lambda o: _iqr((starts - o) % (24 * 60)),
        )
        shifted = (starts - origin) % (24 * 60)
        p25, p50, p75 = np.percentile(shifted, [25, 50, 75])
        per[act] = {
            "instances": n,
            "instances_per_day": round(n / max(n_train_days, 1), 3),
            "median_start": _hhmm(p50 + origin),
            "start_iqr": [_hhmm(p25 + origin), _hhmm(p75 + origin)],
            "median_duration_min": round(float(np.median(durations)), 1),
        }
    return per


def _iqr(values: np.ndarray) -> float:
    p25, p75 = np.percentile(values, [25, 75])
    return float(p75 - p25)


def _hhmm(minutes: float) -> str:
    m = int(round(minutes)) % (24 * 60)
    return f"{m // 60:02d}:{m % 60:02d}"


def build_dataset(cfg: dict[str, Any] | None = None) -> Dataset:
    """Full Aruba pipeline from the raw file to dev / eval / train sets."""
    cfg = cfg or load_aruba_config()
    raw_path = repo_path(cfg["raw_path"])
    sensor_map = load_sensor_map(cfg["sensor_map"])
    activities = list(cfg["activities"])
    wcfg, scfg = cfg["windows"], cfg["split"]

    scan = scan_raw(raw_path, sensor_map, activities)
    windows, stats = build_instance_windows(
        scan, sensor_map, max_events=int(wcfg["max_events"]), min_events=int(wcfg["min_events"])
    )
    stats = Counter(scan.stats) + stats

    days, train_days = split_days(windows, float(scfg["train_fraction"]))
    train, rest = [], []
    for w in windows:
        if w.day in train_days:
            train.append(replace(w, split="train"))
        else:
            rest.append(w)
    rng = np.random.default_rng(int(cfg["seed"]))
    dev = [replace(w, split="dev") for w in sample_per_class(
        train, activities, int(scfg["dev_per_class"]), rng)]
    eval_ = [replace(w, split="eval") for w in sample_per_class(
        rest, activities, int(scfg["eval_per_class"]), rng)]
    routine = {
        "source": "training days only",
        "n_train_days": len(train_days),
        "train_day_range": [min(train_days).isoformat(), max(train_days).isoformat()],
        "activities": routine_summary(train, len(train_days), activities),
    }
    all_split = [replace(w, split=("train" if w.day in train_days else "eval")) for w in windows]
    return Dataset(
        all_windows=all_split,
        train=train,
        dev=dev,
        eval=eval_,
        days=days,
        train_days=train_days,
        routine=routine,
        stats=stats,
    )


# ---------------------------------------------------------------- serialisation


def _time_column(ts: datetime, anchor: datetime | None) -> str:
    """HH:MM:SS, or ``+Nd HH:MM:SS`` when the event falls N days after the anchor's date."""
    if anchor is None or ts.date() == anchor.date():
        return f"{ts:%H:%M:%S}"
    days = (ts.date() - anchor.date()).days
    return f"{days:+d}d {ts:%H:%M:%S}"


def render_event_lines(events: Iterable[Event], anchor: datetime | None = None) -> list[str]:
    return [
        f"{e.eid}  {_time_column(e.ts, anchor)}  {e.stype}  {e.location} ({e.sensor})  {e.value}"
        for e in events
    ]


def render_events(events: Iterable[Event], anchor: datetime | None = None) -> str:
    """Event list as shown to a model. Empty windows render as an explicit line.

    ``anchor`` is the original window start. Events on a later date are printed as ``+1d HH:MM:SS``
    so that shifted events are not silently out of order.
    """
    lines = render_event_lines(events, anchor)
    return "\n".join(lines) if lines else "(no events)"


def write_windows_jsonl(path: str | Path, windows: Iterable[Window]) -> int:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with p.open("w", encoding="utf-8") as fh:
        for w in windows:
            fh.write(json.dumps(w.to_dict(), ensure_ascii=False) + "\n")
            n += 1
    return n


def read_windows_jsonl(path: str | Path, split: str | None = None) -> list[Window]:
    out: list[Window] = []
    with Path(path).open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            w = Window.from_dict(json.loads(line))
            if split is None or w.split == split:
                out.append(w)
    return sorted(out, key=lambda w: w.window_id)


def write_outputs(ds: Dataset, processed_dir: str | Path | None = None) -> dict[str, Path]:
    d = Path(processed_dir) if processed_dir else repo_path("data", "processed")
    d.mkdir(parents=True, exist_ok=True)
    sampled = sorted(ds.dev + ds.eval, key=lambda w: w.window_id)
    paths = {
        "windows": d / "aruba_windows.jsonl",
        "train": d / "aruba_train_windows.jsonl",
        "routine": d / "aruba_routine.json",
    }
    write_windows_jsonl(paths["windows"], sampled)
    write_windows_jsonl(paths["train"], sorted(ds.train, key=lambda w: w.window_id))
    paths["routine"].write_text(json.dumps(ds.routine, indent=2) + "\n", encoding="utf-8")
    return paths
