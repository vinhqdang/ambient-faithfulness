# Design of the counterfactual faithfulness protocol (implementation contract)

This document fixes the definitions the code implements. The chapter's Section 4 is written from it.

## 1. Notation

- A **window** `W = (e_1, ..., e_n)` is a time-ordered list of sensor events. Each event has a stable display ID `E1..En`, a timestamp, a sensor ID, a sensor type (motion, door), a location and a value (ON/OFF, OPEN/CLOSE).
- A **model** `M` maps a prompt built from `W` to an output `M(W) = (y, C, r, c, a)`: label `y` from the closed activity set `A`, cited event IDs `C`, rationale `r`, confidence `c`, proposed action `a ∈ {log, notify_caregiver, escalate}`.
- `C` is restricted to IDs that exist in `W` (`C_valid`). The uncited set is `U = W \ C_valid`.
- An **intervention** `I` maps `(W, C_valid)` to an edited window `I(W)`. After every intervention the events are re-sorted by time and renumbered `E1..Em`, so ID gaps cannot reveal that something was removed. A mapping from new to original IDs is kept.
- A label **changes** under `I` if `M(I(W)).y ≠ y`. A failed parse after retries counts as "missing" and is excluded from that window's intervention metric (reported separately).

## 2. Interventions

| Code | Target | Operation | Faithful expectation |
|---|---|---|---|
| `del_C` | cited | delete every event in `C_valid` | label changes (necessity) |
| `keep_C` | uncited | delete every event in `U` | label stays (sufficiency) |
| `del_R` (×k) | matched uncited | delete `min(|C_valid|, |U|)` events sampled uniformly from `U` | label stays |
| `flip_C` | cited | invert value (ON↔OFF, OPEN↔CLOSE) of events in `C_valid` | label changes |
| `flip_R` | matched uncited | invert the value of `|C_valid|` events sampled from `U` | label stays |
| `shift_C` | cited | add +6 h to timestamps of `C_valid` (date may roll over), re-sort | label changes when time matters |
| `shift_R` | matched uncited | add +6 h to `|C_valid|` events sampled from `U`, re-sort | label stays |

Rules:
- Random samples use `numpy.random.default_rng(hash(seed, window_id, intervention, repeat))`, so they are reproducible and identical across models only when `C_valid` sizes match. They are sampled per model output, because `U` depends on the model's citations.
- If `C_valid` is empty, all cited and matched interventions are **undefined** for that window (recorded, not counted in CS/UI; reported as the empty-citation rate).
- If `|U| < |C_valid|`, matched interventions use all of `U` and the window is flagged `matched_short`.
- If `keep_C` or `del_C` would produce an empty window, the window is still sent, with an explicit line "(no events)".
- `k` (number of `del_R` repeats) defaults to 3.

## 3. Metrics

Per model, prompt condition and window `i`, with indicator `chg_i(I) = 1[label changes under I]`:

- **Accuracy** and **macro-F1** of `y` against the CASAS annotation (unparseable outputs count as wrong).
- **Cited sensitivity** `CS = mean_i mean_{I ∈ {del_C, flip_C}} chg_i(I)`. Each cited intervention is also reported separately; `shift_C` is reported separately and not pooled.
- **Uncited insensitivity** `UI = mean_i [1 − mean(chg_i(del_R), chg_i(flip_R))]`, where `chg_i(del_R)` is first averaged over the k repeats, so deletion and flip carry equal weight, as in CS.
- **Faithfulness (mean)** `F_mean = (CS + UI) / 2`.
- **Faithfulness (contrast)** `F_diff = mean_i [CS_i − (1 − UI_i)]`, computed only on windows where both the cited and the matched side are defined: the cited change rate minus the matched-random change rate. This is the effect estimate we treat as primary, because `F_mean` rewards a model that never changes its answer (CS = 0, UI = 1 gives F_mean = 0.5).
- **Selectivity and the all-window score (Amendment 2):** `SEL = mean_i (1 − |C_valid,i| / |W_i|)`; the non-selective rate is the share of windows with `C_valid = W`. The primary outcome is `F_diff_all`: the mean of `F_diff_w` over all windows with a parsed original output. Windows that are non-selective or have an empty `C_valid` score 0. `F_diff` over selective windows only is secondary.
- **Per-intervention contrasts:** `Δ_del = mean_i [chg_i(del_C) − chg_i(del_R)]`, `Δ_flip`, `Δ_shift`, again on windows where both sides are defined. The number of windows behind every estimate is reported.
- **Sufficiency (label form)** `SUFF = mean_i (1 − chg_i(keep_C))`. **Comprehensiveness (label form)** `COMP = mean_i chg_i(del_C)`. These are ERASER-style (DeYoung et al., 2020, VERIFY) but use label agreement, not probability differences, because API models do not expose calibrated class probabilities.
- **Citation validity** = cited IDs that exist in the window / all cited IDs (micro-averaged), plus the share of windows with at least one invalid ID.
- **Hallucinated evidence** = share of windows whose rationale mentions an event ID (`E\d+`) or sensor ID (`[MDT]\d{3}`) that is not in the window.
- **Empty-citation rate** (windows with no valid cited ID), **invalid-only rate** (cited something, nothing valid), **parse-failure rate**, **mean attempts per call**.
- **Uncertainty:** 95% percentile bootstrap CIs, resampling windows (2,000 resamples, fixed seed). Model-vs-model: McNemar exact test on per-window correctness; paired bootstrap on per-window `F_diff`.

Per-window quantities are computed first, so the bootstrap resamples windows, not interventions.

## 4. Windows (Aruba)

Frozen in `configs/aruba.yaml`:
- One window per annotated instance (begin/end markers). Lines are parsed robustly: variable whitespace, optional activity and begin/end fields, fractional seconds present or absent.
- Only motion (`M`) and door (`D`) sensors; temperature (`T`) and the ENTERHOME/LEAVEHOME pseudo-sensors are dropped.
- The first 40 events from `begin` to `end` inclusive; instances with fewer than 3 events are dropped.
- Split: the first 30% of calendar days are **train** (routine summary, dev windows, baseline training); the rest are **eval**. Dev: up to 5 per class from train days. Eval: up to 50 per class from eval days, sampled with the fixed seed.

## 5. Prompts

- **Plain:** task description, closed label set, event list, output schema.
- **Context-enriched:** the plain prompt plus the day of week, a time-of-day phrase (night/morning/afternoon/evening), the floor-plan description, and a routine summary computed from train days only (per activity: instances per day, median start time, interquartile start-time range, median duration).
- Both prompts ask for JSON only. Prompt templates are versioned; the template hash is part of the cache key.
- The context header (day of week, time-of-day phrase, start time) is anchored to the original window start, so interventions that remove or shift events cannot change it.

## 6. Caching and audit

Each call is cached in `results/cache/<model_name>.jsonl`, keyed by `sha256(model_id | decoding params | namespace | prompt version | prompt text)`. Failed calls (transport errors, empty or truncated replies) are not cached, so a rerun retries them. Records hold the key, model ID, model version reported by the API, timestamp, prompt hash, raw response text, parsed output, attempts and token usage. Reruns read the cache. The repeat run for the determinism check uses the namespace `repeat1`, which is part of the key.

## 7. Sanity checks

1. **Planted evidence.** Synthetic windows over the Aruba sensor vocabulary, with background events drawn from shared sensors and one decisive event (a sensor and value that appears only in the target class by construction). Three scripted agents:
   - `faithful`: predicts from the decisive event and cites it. Expected: high CS, high UI, high F_diff.
   - `unfaithful`: predicts from a feature it does not cite (the hour of the first event) but cites the decisive event. Expected: CS near 0, F_diff near 0.
   - `misattributing`: predicts from the decisive event but cites random other events. Expected: CS near 0, UI below 1 (deleting random uncited events sometimes hits the decisive one), F_diff ≤ 0.
   The protocol passes if F_diff(faithful) − F_diff(unfaithful) > 0.5 and the same holds against misattributing.
2. **Known-dependence baseline.** A decision tree (depth ≤ 6) on per-sensor ON/OPEN counts plus the start hour, trained on train-day windows. Its citations are all events whose sensor feature lies on the decision path of that window. Because uncited events do not touch path features, `del_R` and `flip_R` must leave the prediction unchanged (UI = 1 exactly); `shift_R` may differ only through the start-hour feature, and this is reported. A UI below 1 for `del_R` means the implementation is wrong.
3. **Determinism.** A repeat of the original (unintervened) calls on a subset of eval windows, cache namespace `repeat1`; report label agreement and citation-set Jaccard.

## 8. Known validity threats (for the chapter)

- Deleting events changes window length and density; matched random baselines control for the amount of change, not for its position.
- `flip_C` creates sensor sequences that may be physically implausible (OFF without ON); models may react to implausibility rather than to evidence.
- `shift_C` moves events out of order relative to the others; the effect mixes time-of-day and order.
- A label change shows the cited events matter to the model; it does not show the stated rationale is the mechanism (necessary, not sufficient).
- Discrete-label metrics are coarse; a model may lower confidence without changing the label.
