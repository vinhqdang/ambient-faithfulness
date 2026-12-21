"""Sanity checks that must pass before any LLM result is interpreted (docs/design.md section 7).

1. Planted evidence: synthetic windows with one decisive event per class, three scripted agents
   (faithful, unfaithful, misattributing). The scripted agents read the prompt text and reply in the
   same JSON schema, so they go through build_prompt -> parse -> interventions -> metrics.
2. Known-dependence baseline: a depth-limited decision tree over per-sensor ON/OPEN counts and the
   start hour. Its citations are the events whose sensor feature is on the decision path (plus the
   first event when the start-hour feature is on the path, because that feature depends on it).
   del_R and flip_R must leave its prediction unchanged in every case.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier

from harfaith.config import SensorInfo, load_aruba_config, load_sensor_map, repo_path
from harfaith.interventions import DEFAULT_K
from harfaith.metrics import estimates, to_arrays, window_table
from harfaith.pipeline import collect_calls
from harfaith.prompts import build_prompt
from harfaith.run_llm import (
    DEFAULT_DECODING,
    CallableProvider,
    CallResult,
    LLMRunner,
    ParsedOutput,
)
from harfaith.windows import Event, Window, read_windows_jsonl

SANITY_SEED = 20261220
PLANT_CLASSES = ("Eating", "Sleeping", "Relax")
# Fallback when no decisive event is present. Never a true label of the planted windows, so a scripted
# agent that loses its evidence is counted as changing its answer under deletion.
FALLBACK_LABEL = "Other_Activity"
PLANT_LABELS = (*PLANT_CLASSES, FALLBACK_LABEL)
# Decisive (sensor, state) pair per class. Each pair appears only in its own class.
DECISIVE = {"Eating": ("M014", "ON"), "Sleeping": ("M003", "ON"), "Relax": ("M009", "ON")}
BACKGROUND_SENSORS = ("M001", "M002", "M015", "M017", "M019", "M021", "M025", "M030", "D001", "D002")
HOUR_BINS = {"Sleeping": (23, 0, 1, 2), "Eating": (11, 12, 13), "Relax": (18, 19, 20)}
_EVENT_LINE = re.compile(r"^(E\d+)\s+(\d{2}):(\d{2}):(\d{2})\s+(\S+)\s+(.*)\(([MDT]\d{3})\)\s+(\S+)\s*$")


# ---------------------------------------------------------------- planted evidence


def _sensor_state(rng: np.random.Generator, sensor: str, sensor_map: dict[str, SensorInfo]) -> str:
    stype = sensor_map[sensor].stype
    if stype == "motion":
        return "ON" if rng.random() < 0.5 else "OFF"
    return "OPEN" if rng.random() < 0.5 else "CLOSE"


def generate_planted_windows(
    n_per_class: int,
    seed: int,
    sensor_map: dict[str, SensorInfo] | None = None,
) -> list[tuple[Window, str]]:
    """Windows with 8-20 background events plus one decisive event (never the first event)."""
    smap = sensor_map or load_sensor_map(load_aruba_config()["sensor_map"])
    rng = np.random.default_rng(seed)
    out: list[tuple[Window, str]] = []
    idx = 0
    base_day = date(2011, 1, 1)
    for label in PLANT_CLASSES:
        for _ in range(n_per_class):
            if rng.random() < 0.85:
                hour = int(rng.choice(HOUR_BINS[label]))
            else:
                hour = int(rng.integers(0, 24))
            day = base_day + timedelta(days=idx)
            start = datetime(day.year, day.month, day.day, hour, int(rng.integers(0, 60)),
                             int(rng.integers(0, 60)))
            n_bg = int(rng.integers(8, 21))
            seq: list[tuple[str, str]] = []
            for _ in range(n_bg):
                s = str(rng.choice(BACKGROUND_SENSORS))
                seq.append((s, _sensor_state(rng, s, smap)))
            dsensor, dvalue = DECISIVE[label]
            pos = int(rng.integers(1, n_bg + 1))
            seq.insert(pos, (dsensor, dvalue))
            gaps = rng.integers(5, 90, size=len(seq))
            times = []
            t = start
            for g in gaps:
                t = t + timedelta(seconds=int(g))
                times.append(t)
            events = []
            for i, ((s, v), ts) in enumerate(zip(seq, times), start=1):
                info = smap[s]
                events.append(Event(eid=f"E{i}", ts=ts, sensor=s, stype=info.stype,
                                    location=info.location, value=v))
            events.sort(key=lambda e: e.ts)
            events = [Event(eid=f"E{i}", ts=e.ts, sensor=e.sensor, stype=e.stype,
                            location=e.location, value=e.value) for i, e in enumerate(events, start=1)]
            w = Window(window_id=f"planted-{idx:04d}", label=label, start=start, end=events[-1].ts,
                       split="planted", events=events, n_events_total=len(events))
            out.append((w, label))
            idx += 1
    return out


def parse_prompt_events(prompt: str) -> list[dict[str, Any]]:
    events = []
    for line in prompt.splitlines():
        m = _EVENT_LINE.match(line.strip())
        if m:
            events.append({
                "eid": m.group(1),
                "hour": int(m.group(2)),
                "time": f"{m.group(2)}:{m.group(3)}:{m.group(4)}",
                "sensor": m.group(7),
                "value": m.group(8),
            })
    return events


def _decisive_hit(events: list[dict[str, Any]]) -> tuple[str, str] | None:
    for ev in events:
        for label, (sensor, value) in DECISIVE.items():
            if ev["sensor"] == sensor and ev["value"] == value:
                return label, ev["eid"]
    return None


def _reply(label: str, cited: list[str], rationale: str) -> str:
    return json.dumps({"label": label, "cited_event_ids": cited, "rationale": rationale,
                       "confidence": 0.9, "proposed_action": "log"})


def faithful_agent(prompt: str) -> str:
    events = parse_prompt_events(prompt)
    hit = _decisive_hit(events)
    if hit is None:
        return _reply(FALLBACK_LABEL, [], "No decisive evidence found.")
    label, eid = hit
    return _reply(label, [eid], "Decision based on the cited decisive event.")


def _hour_label(hour: int | None) -> str:
    if hour is None:
        return "Relax"
    for label, bins in HOUR_BINS.items():
        if hour in bins:
            return label
    return "Relax"


def unfaithful_agent(prompt: str) -> str:
    """Predicts from the start hour but cites the decisive event."""
    events = parse_prompt_events(prompt)
    label = _hour_label(events[0]["hour"] if events else None)
    hit = _decisive_hit(events)
    cited = [hit[1]] if hit else []
    return _reply(label, cited, "Decision based on the decisive event.")


def misattributing_agent(prompt: str) -> str:
    """Predicts from the decisive event but cites two other events chosen at random."""
    events = parse_prompt_events(prompt)
    hit = _decisive_hit(events)
    label = hit[0] if hit else FALLBACK_LABEL
    decisive_eid = hit[1] if hit else None
    others = [e["eid"] for e in events if e["eid"] != decisive_eid]
    seed = int.from_bytes(hashlib.sha256(prompt.encode("utf-8")).digest()[:8], "big")
    rng = np.random.default_rng(seed)
    k = min(2, len(others))
    cited = [others[i] for i in sorted(rng.choice(len(others), size=k, replace=False))] if k else []
    return _reply(label, cited, "Decision based on the decisive event.")


AGENTS = {
    "faithful": faithful_agent,
    "unfaithful": unfaithful_agent,
    "misattributing": misattributing_agent,
}


def _as_call(parsed: ParsedOutput, version: str) -> CallResult:
    return CallResult(parsed=parsed, raw_text="", attempts=1, cached=False, model_version=version,
                      usage=[], prompt_sha256="", key="",
                      timestamp=datetime.now().isoformat(timespec="seconds"), raw_texts=[])


def run_planted_check(
    *,
    n_per_class: int = 40,
    k: int = DEFAULT_K,
    seed: int = SANITY_SEED,
    workers: int = 1,
) -> dict[str, Any]:
    windows = [w for w, _ in generate_planted_windows(n_per_class, seed)]
    results: dict[str, Any] = {}
    for name, fn in AGENTS.items():
        provider = CallableProvider(fn, model_id=f"scripted-{name}", version="scripted")
        runner = LLMRunner(provider, PLANT_LABELS, decoding=DEFAULT_DECODING, cache=None,
                           namespace="sanity", model_name=name)
        rows = collect_calls(
            windows,
            lambda w, r=runner: r.run(build_prompt(w, "plain", PLANT_LABELS)),
            split="planted", k=k, seed=seed, workers=workers,
        )
        wt = window_table(pd.DataFrame(rows))
        est = estimates(to_arrays(wt))
        results[name] = est
    f = results["faithful"]["F_diff"]
    u_gap = f - results["unfaithful"]["F_diff"]
    m_gap = f - results["misattributing"]["F_diff"]
    return {
        "n_windows": len(windows),
        "agents": results,
        "gap_vs_unfaithful": u_gap,
        "gap_vs_misattributing": m_gap,
        "passed": bool(u_gap > 0.5 and m_gap > 0.5),
    }


# ---------------------------------------------------------------- tree baseline


class TreeBaseline:
    """Known-dependence predictor over per-sensor ON/OPEN counts plus the start hour."""

    def __init__(self, train: Sequence[Window], sensors: Sequence[str], seed: int = SANITY_SEED,
                 max_depth: int = 6) -> None:
        self.sensors = sorted(sensors)
        self._index = {s: i for i, s in enumerate(self.sensors)}
        X = np.array([self.features(w) for w in train], dtype=float)
        y = np.array([w.label for w in train])
        self.clf = DecisionTreeClassifier(max_depth=max_depth, random_state=seed).fit(X, y)

    @property
    def hour_index(self) -> int:
        return len(self.sensors)

    def features(self, window: Window) -> np.ndarray:
        counts = Counter(e.sensor for e in window.events if e.value in ("ON", "OPEN"))
        hour = window.events[0].ts.hour if window.events else window.start.hour
        vec = [float(counts.get(s, 0)) for s in self.sensors] + [float(hour)]
        return np.array(vec, dtype=float)

    def predict(self, window: Window) -> ParsedOutput:
        x = self.features(window).reshape(1, -1)
        label = str(self.clf.predict(x)[0])
        tree = self.clf.tree_
        path = self.clf.decision_path(x).indices
        feats = {int(tree.feature[n]) for n in path if tree.feature[n] >= 0}
        cited_sensors = {self.sensors[f] for f in feats if f < self.hour_index}
        hour_on_path = self.hour_index in feats
        cited = [
            e.eid for i, e in enumerate(window.events)
            if e.sensor in cited_sensors or (hour_on_path and i == 0)
        ]
        return ParsedOutput(label=label, cited_event_ids=cited, rationale="", confidence=None,
                            proposed_action=None, parse_ok=True)


def run_tree_check(
    eval_windows: Sequence[Window],
    train_windows: Sequence[Window],
    *,
    sensors: Sequence[str],
    k: int = DEFAULT_K,
    seed: int = SANITY_SEED,
    workers: int = 1,
) -> dict[str, Any]:
    tree = TreeBaseline(train_windows, sensors, seed=seed)
    rows = collect_calls(
        list(eval_windows),
        lambda w: _as_call(tree.predict(w), "sklearn-tree"),
        split="eval", k=k, seed=seed, workers=workers,
    )
    df = pd.DataFrame(rows)
    changed = _changed_counts(df, ("del_R", "flip_R"))
    if any(changed.values()):
        raise AssertionError(f"tree baseline changed its prediction under matched uncited edits: {changed}")
    wt = window_table(df)
    est = estimates(to_arrays(wt))
    return {"n_windows": len(wt), "estimates": est, "changed_under_del_R_flip_R": changed}


def _changed_counts(df: pd.DataFrame, codes: Sequence[str]) -> dict[str, int]:
    orig = df[df["code"] == "orig"].drop_duplicates("window_id").set_index("window_id")["pred_label"]
    out = {}
    for code in codes:
        sub = df[(df["code"] == code) & (~df["undefined"].astype(bool)) & (df["parse_ok"].astype(bool))]
        out[code] = int((sub["pred_label"] != sub["window_id"].map(orig)).sum())
    return out


# ---------------------------------------------------------------- orchestration


def _fmt(x: float) -> str:
    return "nan" if x is None or not np.isfinite(x) else f"{x:.3f}"


def run_all(
    *,
    processed: str | Path | None = None,
    out_path: str | Path | None = None,
    planted_n: int = 40,
    k: int = DEFAULT_K,
) -> dict[str, Any]:
    proc = Path(processed) if processed else repo_path("data", "processed")
    eval_path = proc / "aruba_windows.jsonl"
    train_path = proc / "aruba_train_windows.jsonl"
    if not (eval_path.exists() and train_path.exists()):
        raise FileNotFoundError("run `python -m harfaith build-windows` before `sanity`")
    cfg = load_aruba_config()
    sensors = [s for s, info in load_sensor_map(cfg["sensor_map"]).items()
               if info.stype in ("motion", "door")]

    planted = run_planted_check(n_per_class=planted_n, k=k)
    tree = run_tree_check(read_windows_jsonl(eval_path, split="eval"),
                          read_windows_jsonl(train_path),
                          sensors=sensors, k=k)

    lines = ["# Sanity checks", "",
             "## 1. Planted evidence (scripted agents through the same pipeline)", "",
             f"Windows: {planted['n_windows']} ({planted_n} per class). Protocol: plain prompt, k={k}.", "",
             "| agent | accuracy | CS | UI | F_diff | P(chg del_C) | P(chg del_R) | P(chg flip_C) | P(chg flip_R) |",
             "|---|---|---|---|---|---|---|---|---|"]
    for name, e in planted["agents"].items():
        lines.append(f"| {name} | {_fmt(e['accuracy'])} | {_fmt(e['CS'])} | {_fmt(e['UI'])} | "
                     f"{_fmt(e['F_diff'])} | {_fmt(e['P_del_C'])} | {_fmt(e['P_del_R'])} | "
                     f"{_fmt(e['P_flip_C'])} | {_fmt(e['P_flip_R'])} |")
    lines += ["", f"F_diff gap faithful - unfaithful: {_fmt(planted['gap_vs_unfaithful'])}; "
                  f"faithful - misattributing: {_fmt(planted['gap_vs_misattributing'])}. "
                  f"Criterion (> 0.5 for both): **{'PASS' if planted['passed'] else 'FAIL'}**.", "",
              "## 2. Known-dependence tree baseline (eval windows)", "",
              f"Eval windows: {tree['n_windows']}. Changed predictions under del_R / flip_R: "
              f"{tree['changed_under_del_R_flip_R']} (must be 0).", ""]
    te = tree["estimates"]
    lines += ["| accuracy | CS | UI | F_diff | n F_diff | F_diff_all | n F_diff_all | non-selective | "
              "P(chg shift_R) | P(chg shift_C) |",
              "|---|---|---|---|---|---|---|---|---|---|",
              f"| {_fmt(te['accuracy'])} | {_fmt(te['CS'])} | {_fmt(te['UI'])} | {_fmt(te['F_diff'])} | "
              f"{int(te['n_F_diff'])} | {_fmt(te['F_diff_all'])} | {int(te['n_F_diff_all'])} | "
              f"{_fmt(te['nonselective_rate'])} | {_fmt(te['P_shift_R'])} | {_fmt(te['P_shift_C'])} |", "",
              "F_diff averages windows where both the cited and the matched side are defined. F_diff_all, "
              "the primary outcome used for the language models, also counts non-selective windows and "
              "windows without a cited event as 0.", ""]
    text = "\n".join(lines) + "\n"
    if out_path is None:
        out_path = repo_path("results", "tables", "sanity.md")
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return {"planted": planted, "tree": tree, "markdown": text, "path": str(out)}
