"""Orchestration: original calls, then intervention calls, one JSON row per call."""

from __future__ import annotations

import hashlib
import json
import logging
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

import numpy as np

from harfaith.config import load_aruba_config, load_floorplan, load_models, repo_path
from harfaith.interventions import DEFAULT_K, build_interventions
from harfaith.metrics import rationale_hallucinations
from harfaith.prompts import PROMPT_VERSION, build_prompt, template_hash
from harfaith.run_llm import CallResult, LLMRunner, ResponseCache, make_provider, default_cache_path
from harfaith.windows import Window, read_windows_jsonl

log = logging.getLogger(__name__)

SEED = 20261220  # default; run_cell reads the value from configs/aruba.yaml
MAIN_NAMESPACE = "main"
REPEAT_NAMESPACE = "repeat1"

Predict = Callable[[Window], CallResult]


def processed_dir(override: str | Path | None = None) -> Path:
    return Path(override) if override else repo_path("data", "processed")


def runs_dir(override: str | Path | None = None) -> Path:
    return Path(override) if override else repo_path("results", "runs")


def load_context(proc: str | Path | None = None) -> tuple[dict[str, Any], str]:
    routine_path = processed_dir(proc) / "aruba_routine.json"
    if not routine_path.exists():
        raise FileNotFoundError(f"{routine_path} missing; run `python -m harfaith build-windows` first")
    routine = json.loads(routine_path.read_text(encoding="utf-8"))
    floorplan = load_floorplan(load_aruba_config()["sensor_map"])
    return routine, floorplan


def stratified_subset(windows: Sequence[Window], n: int, seed: int | str) -> list[Window]:
    """A seeded, class-balanced subset of ``n`` windows.

    Classes are visited round-robin in a seeded random order; within each class the windows are in a
    seeded random order. Taking the first N by window_id would select whatever classes come first.
    The result is sorted by window_id. If ``n`` is at least the number of windows, all are returned.
    """
    by_label: dict[str, list[Window]] = defaultdict(list)
    for w in sorted(windows, key=lambda w: w.window_id):
        by_label[w.label].append(w)
    classes = sorted(by_label)
    digest = hashlib.sha256(f"{seed}|subset".encode("utf-8")).digest()
    rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
    class_order = [classes[i] for i in rng.permutation(len(classes))]
    queues = {c: [by_label[c][i] for i in rng.permutation(len(by_label[c]))] for c in class_order}

    chosen: list[Window] = []
    depth = 0
    while len(chosen) < n and any(depth < len(queues[c]) for c in class_order):
        for c in class_order:
            if len(chosen) >= n:
                break
            if depth < len(queues[c]):
                chosen.append(queues[c][depth])
        depth += 1
    return sorted(chosen, key=lambda w: w.window_id)


def load_windows(
    split: str,
    limit: int | None = None,
    proc: str | Path | None = None,
    seed: int | None = None,
) -> list[Window]:
    """Windows of one split. ``limit`` selects a seeded, class-balanced subset (see stratified_subset)."""
    path = processed_dir(proc) / "aruba_windows.jsonl"
    if not path.exists():
        raise FileNotFoundError(f"{path} missing; run `python -m harfaith build-windows` first")
    windows = read_windows_jsonl(path, split=split)
    if limit is not None:
        if seed is None:
            seed = int(load_aruba_config()["seed"])
        windows = stratified_subset(windows, int(limit), seed)
    return windows


def _row(
    window: Window,
    *,
    split: str,
    code: str,
    repeat: int,
    label_true: str,
    call: CallResult | None,
    undefined: bool,
    matched_short: bool,
    id_map: dict[str, str],
) -> dict[str, Any]:
    eids = set(window.eids())
    if call is None:
        parsed_ok, pred, cited, rationale = False, None, [], ""
        conf, action, cached, attempts, version, error = None, None, False, 0, None, None
        ts, finish = None, None
    else:
        p = call.parsed
        parsed_ok = p.parse_ok
        pred = p.label if p.parse_ok else None
        cited = list(p.cited_event_ids)
        rationale = p.rationale
        conf, action = p.confidence, p.proposed_action
        cached, attempts, version = call.cached, call.attempts, call.model_version
        error, ts, finish = p.error, call.timestamp, call.finish_reason
    valid = [c for c in cited if c in eids]
    bad_e, bad_s = rationale_hallucinations(rationale, window) if parsed_ok else (False, False)
    return {
        "window_id": window.window_id,
        "split": split,
        "label_true": label_true,
        "code": code,
        "repeat": repeat,
        "undefined": undefined,
        "matched_short": matched_short,
        "pred_label": pred,
        "parse_ok": parsed_ok,
        "attempts": attempts,
        "cited_ids": cited,
        "n_cited_total": len(set(cited)),
        "n_cited_valid": len(set(valid)),
        "halluc_eid": bad_e,
        "halluc_sensor": bad_s,
        "rationale": rationale,
        "confidence": conf,
        "proposed_action": action,
        "cached": cached,
        "model_version": version,
        "timestamp": ts,
        "n_events": len(window.events),
        "id_map": id_map,
        "error": error,
        "finish_reason": finish,
    }


def _pmap(fn: Callable[[Any], Any], items: Sequence[Any], workers: int) -> list[Any]:
    if workers <= 1 or len(items) <= 1:
        return [fn(x) for x in items]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn, items))


def collect_calls(
    windows: Sequence[Window],
    predict: Predict,
    *,
    split: str,
    k: int = DEFAULT_K,
    seed: int | str = SEED,
    workers: int = 1,
    interventions: bool = True,
) -> list[dict[str, Any]]:
    """Original calls on every window, then matched intervention calls on each parsed output."""
    originals = _pmap(predict, list(windows), workers)
    rows: list[dict[str, Any]] = []
    jobs: list[tuple[Window, Any]] = []
    for w, call in zip(windows, originals):
        rows.append(_row(w, split=split, code="orig", repeat=0, label_true=w.label, call=call,
                         undefined=False, matched_short=False, id_map={}))
        if not interventions or not call.parsed.parse_ok:
            continue
        for iv in build_interventions(w, call.parsed.cited_event_ids, k=k, seed=seed):
            if iv.undefined:
                rows.append(_row(w, split=split, code=iv.code, repeat=iv.repeat, label_true=w.label,
                                 call=None, undefined=True, matched_short=iv.matched_short, id_map={}))
            else:
                jobs.append((w, iv))

    results = _pmap(lambda job: predict(job[1].window), jobs, workers)
    for (w, iv), call in zip(jobs, results):
        rows.append(_row(iv.window, split=split, code=iv.code, repeat=iv.repeat, label_true=w.label,
                         call=call, undefined=False, matched_short=iv.matched_short, id_map=iv.id_map))
    log.info("collected %d rows for %d windows", len(rows), len(windows))
    return rows


def write_rows(path: Path, rows: Iterable[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    n = 0
    with tmp.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += 1
    os.replace(tmp, path)
    return n


def make_llm_predict(
    model_name: str,
    condition: str,
    *,
    provider: Any = None,
    cache_path: str | Path | None = None,
    namespace: str = MAIN_NAMESPACE,
    proc: str | Path | None = None,
) -> tuple[Predict, dict[str, Any]]:
    """Prediction function for an LLM model. Returns it with the metadata written to each row."""
    decoding, models = load_models()
    if provider is None:
        if model_name not in models:
            raise KeyError(f"unknown model {model_name!r}; see configs/models.yaml")
        provider = make_provider(models[model_name])
    prov = provider
    activities = list(load_aruba_config()["activities"])
    routine, floorplan = load_context(proc)
    cache = ResponseCache(cache_path if cache_path is not None else default_cache_path(model_name))
    runner = LLMRunner(prov, activities, decoding=decoding, cache=cache, namespace=namespace,
                       model_name=model_name)

    def predict(w: Window) -> CallResult:
        prompt = build_prompt(w, condition, activities, routine=routine, floorplan_description=floorplan)
        return runner.run(prompt)

    meta = {
        "model": model_name,
        "model_id": prov.model_id,
        "condition": condition,
        "namespace": namespace,
        "prompt_version": PROMPT_VERSION,
        "template_sha256": template_hash(condition),
        "decoding": decoding,
    }
    return predict, meta


def run_cell(
    model_name: str,
    condition: str,
    split: str,
    *,
    limit: int | None = None,
    workers: int = 1,
    k: int = DEFAULT_K,
    provider: Any = None,
    cache_path: str | Path | None = None,
    out_dir: str | Path | None = None,
    proc: str | Path | None = None,
    namespace: str = MAIN_NAMESPACE,
    interventions: bool = True,
) -> Path:
    """Run one model x condition x split cell and write results/runs/<cell>.jsonl."""
    if condition not in ("plain", "context"):
        raise ValueError("condition must be plain or context")
    windows = load_windows(split, limit, proc)
    predict, meta = make_llm_predict(model_name, condition, provider=provider,
                                     cache_path=cache_path, namespace=namespace, proc=proc)
    seed = int(load_aruba_config()["seed"])
    rows = collect_calls(windows, predict, split=split, k=k, seed=seed, workers=workers,
                         interventions=interventions)
    for r in rows:
        r.update({"model": meta["model"], "model_id": meta["model_id"], "condition": condition,
                  "namespace": namespace, "prompt_version": meta["prompt_version"],
                  "template_sha256": meta["template_sha256"]})
    suffix = "" if namespace == MAIN_NAMESPACE else f"__{namespace}"
    path = runs_dir(out_dir) / f"{model_name}__{condition}__{split}{suffix}.jsonl"
    n = write_rows(path, rows)
    log.info("wrote %d rows to %s", n, path)
    return path
