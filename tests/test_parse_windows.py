import json
from collections import Counter
from datetime import date, datetime, timedelta

import numpy as np

from harfaith.config import SensorInfo, repo_path
from harfaith.windows import (
    build_dataset,
    build_instance_windows,
    parse_line,
    parse_timestamp,
    read_windows_jsonl,
    render_events,
    sample_per_class,
    scan_raw,
    split_days,
    write_outputs,
    write_windows_jsonl,
)
from tests.helpers import SENSORS, ACTIVITIES, make_window

SENSOR_MAP = {k: v for k, v in SENSORS.items()}
SENSOR_MAP["T001"] = SensorInfo("T001", "temperature", "bedroom")


def _write(tmp_path, lines):
    p = tmp_path / "raw.txt"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def test_parse_timestamp_handles_fraction_lengths():
    assert parse_timestamp("2010-11-04 00:03:50.209589") == datetime(2010, 11, 4, 0, 3, 50, 209589)
    assert parse_timestamp("2010-11-04 05:43:45.7324") == datetime(2010, 11, 4, 5, 43, 45, 732400)
    assert parse_timestamp("2010-11-04 05:43:45") == datetime(2010, 11, 4, 5, 43, 45)
    assert parse_timestamp("not a date") is None


def test_parse_line_odd_whitespace_and_tabs():
    pl = parse_line("2010-11-04 05:43:45.7324 M003 ON   Sleeping begin")
    assert (pl.sensor, pl.value, pl.kind, pl.activity) == ("M003", "ON", "begin", "Sleeping")
    pl = parse_line("2011-01-15 00:00:24.975\tT002\t22")
    assert (pl.sensor, pl.value, pl.kind) == ("T002", "22", None)
    pl = parse_line("2010-11-04 05:40:43.642664\tM003\tOFF\tSleeping\tend")
    assert (pl.kind, pl.activity) == ("end", "Sleeping")
    assert parse_line("garbage") is None


def test_scan_pairs_begin_end_and_drops_temperature_and_pseudo_sensors(tmp_path):
    lines = [
        "2010-11-04 08:00:00.000001 M001 ON Relax begin",
        "2010-11-04 08:00:05 T001 21.5",
        "2010-11-04 08:00:06 ENTERHOME ON",
        "2010-11-04 08:00:07 D001 OPEN",
        "2010-11-04 08:00:09.5 M001 OFF Relax end",
        "2010-11-04 08:10:00 M002 ON Eating end",          # end without begin
        "2010-11-04 08:20:00 M002 ON Eating begin",         # never closed
        "2010-11-04 08:30:00 M003 ON Unknown_activity begin",
    ]
    scan = scan_raw(_write(tmp_path, lines), SENSOR_MAP, ACTIVITIES)
    assert len(scan.instances) == 1
    inst = scan.instances[0]
    assert inst.activity == "Relax"
    assert scan.stats["dropped_sensor_type"] == 1       # T001
    assert scan.stats["dropped_unmapped_sensor"] == 1   # ENTERHOME
    assert scan.stats["end_without_begin"] == 1
    assert scan.stats["unclosed_begin"] == 1
    assert scan.stats["unknown_activity"] == 1
    # events inside the instance: begin M001 ON, D001 OPEN, end M001 OFF
    assert [e[1] for e in scan.events[inst.start_pos:inst.end_pos]] == ["M001", "D001", "M001"]


def test_overlapping_begin_discards_earlier_open_begin(tmp_path):
    lines = [
        "2010-11-04 08:00:00 M001 ON Relax begin",
        "2010-11-04 08:00:10 M002 ON Relax begin",
        "2010-11-04 08:00:20 M002 OFF Relax end",
    ]
    scan = scan_raw(_write(tmp_path, lines), SENSOR_MAP, ACTIVITIES)
    assert scan.stats["overlapping_begin"] == 1
    assert len(scan.instances) == 1
    assert scan.instances[0].begin_ts == datetime(2010, 11, 4, 8, 0, 10)


def test_bad_state_dropped_but_annotation_kept(tmp_path):
    lines = [
        "2010-11-04 08:00:00 M001 OFF5c Relax begin",
        "2010-11-04 08:00:01 M001 OFF Relax end",
    ]
    scan = scan_raw(_write(tmp_path, lines), SENSOR_MAP, ACTIVITIES)
    assert scan.stats["dropped_bad_state"] == 1
    assert len(scan.instances) == 1


def _instance_lines(day, act, n_events, hour=9):
    lines = []
    for i in range(n_events):
        sec = i * 2
        ts = f"{day.isoformat()} {hour:02d}:{(sec // 60) % 60:02d}:{sec % 60:02d}.5"
        tag = f" {act} begin" if i == 0 else (f" {act} end" if i == n_events - 1 else "")
        state = "ON" if i % 2 == 0 else "OFF"
        lines.append(f"{ts} M00{1 + i % 3} {state}{tag}")
    return lines


def test_window_rules_min_max_and_eids(tmp_path):
    lines = (
        _instance_lines(date(2010, 11, 4), "Relax", 2)      # too few events -> dropped
        + _instance_lines(date(2010, 11, 5), "Eating", 3)
        + _instance_lines(date(2010, 11, 6), "Relax", 45)    # capped at 40
    )
    scan = scan_raw(_write(tmp_path, lines), SENSOR_MAP, ACTIVITIES)
    windows, stats = build_instance_windows(scan, SENSOR_MAP, max_events=40, min_events=3)
    assert stats["dropped_too_few_events"] == 1
    assert [w.label for w in windows] == ["Eating", "Relax"]
    relax = windows[1]
    assert len(relax.events) == 40 and relax.n_events_total == 45
    assert [e.eid for e in relax.events] == [f"E{i}" for i in range(1, 41)]
    assert all(e.stype in ("motion", "door") for e in relax.events)


def test_split_is_chronological_by_day():
    days = [date(2010, 11, 1) + timedelta(days=i) for i in range(10)]
    wins = [make_window(f"w{i}", "Relax", [("M001", "ON", 0), ("M002", "ON", 5), ("M003", "OFF", 9)])
            for i in range(10)]
    for w, d in zip(wins, days):
        w.start = datetime(d.year, d.month, d.day, 9, 0, 0)
    all_days, train_days = split_days(wins, 0.3)
    assert len(all_days) == 10
    assert train_days == set(all_days[:3])
    assert max(train_days) < min(set(all_days) - train_days)


def test_sampling_is_deterministic_and_capped():
    wins = [make_window(f"w{i:03d}", ACTIVITIES[i % 3], [("M001", "ON", 0), ("M002", "ON", 1), ("M003", "ON", 2)])
            for i in range(60)]
    a = sample_per_class(wins, ACTIVITIES, 5, np.random.default_rng(7))
    b = sample_per_class(wins, ACTIVITIES, 5, np.random.default_rng(7))
    c = sample_per_class(wins, ACTIVITIES, 5, np.random.default_rng(8))
    assert [w.window_id for w in a] == [w.window_id for w in b]
    assert [w.window_id for w in a] != [w.window_id for w in c]
    counts = Counter(w.label for w in a)
    assert all(counts[x] == 5 for x in ACTIVITIES)


def test_render_format_and_empty_window():
    w = make_window("w1", "Relax", [("M002", "ON", 0), ("D001", "OPEN", 3)])
    text = render_events(w.events)
    lines = text.splitlines()
    assert lines[0] == "E1  09:00:00  motion  kitchen (M002)  ON"
    assert lines[1] == "E2  09:00:03  door  front door (D001)  OPEN"
    assert render_events([]) == "(no events)"


def test_jsonl_round_trip(tmp_path):
    w = make_window("w1", "Relax", [("M001", "ON", 0), ("M002", "OFF", 4), ("M003", "ON", 6)], split="dev")
    path = tmp_path / "w.jsonl"
    write_windows_jsonl(path, [w])
    back = read_windows_jsonl(path)[0]
    assert back.window_id == "w1" and back.split == "dev"
    assert [e.value for e in back.events] == ["ON", "OFF", "ON"]


def test_build_dataset_end_to_end_on_synthetic_raw(tmp_path):
    lines = []
    for d in range(10):
        day = date(2010, 11, 1 + d)
        for act in ("Relax", "Eating"):
            lines += _instance_lines(day, act, 4, hour=9 if act == "Relax" else 12)
    raw = _write(tmp_path, sorted(lines, key=lambda s: s[:26]))
    cfg = {
        "raw_path": str(raw),
        "sensor_map": str(repo_path("configs", "aruba_sensors.yaml")),
        "activities": ACTIVITIES,
        "windows": {"max_events": 40, "min_events": 3},
        "split": {"train_fraction": 0.3, "dev_per_class": 1, "eval_per_class": 2},
        "seed": 5,
    }
    ds = build_dataset(cfg)
    assert len(ds.train) > 0 and len(ds.eval) > 0
    assert all(w.day in ds.train_days for w in ds.train)
    assert all(w.day not in ds.train_days for w in ds.eval)
    assert len(ds.dev) == 2 * 1  # Relax and Eating, one each from train days
    assert all(w.split == "dev" for w in ds.dev)
    out = write_outputs(ds, tmp_path / "proc")
    routine = json.loads(out["routine"].read_text())
    assert routine["n_train_days"] == len(ds.train_days)
    assert routine["activities"]["Relax"]["instances"] > 0
