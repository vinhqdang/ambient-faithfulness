# ambient-faithfulness

Do LLM explanations of smart-home activity predictions cite the evidence they actually use? This repository implements a counterfactual faithfulness protocol: for each explanation, delete, flip or time-shift the cited sensor events and matched uncited events, then check whether the predicted label changes. The pilot runs on the CASAS Aruba smart-home log.

## Data

- **Source:** CASAS Smart Home dataset (aruba, cairo, milan, tulum), D. Cook, Zenodo, doi [10.5281/zenodo.17180309](https://doi.org/10.5281/zenodo.17180309), licence CC-BY-4.0.
- **Floor plans:** CASAS Zenodo record, doi [10.5281/zenodo.15708568](https://doi.org/10.5281/zenodo.15708568). The room map in `configs/aruba_sensors.yaml` was read from the Aruba plan; uncertain entries are flagged and still need checking against a higher-resolution copy.
- The raw logs are not committed (`data/raw/` is gitignored).

Download the labelled archive and extract `aruba.txt` and `milan.txt` into `data/raw/casas/`. The script checks the archive MD5 (`86954063e1d2099d288f59227b19a749`) before extracting:

```bash
python scripts/download_casas.py
```

## Install

```bash
pip install -e .
```

Requires Python 3.13. For the LLM runs, set `GEMINI_API_KEY` in the environment (Gemini provider). Other providers are configured in `configs/models.yaml`.

## Commands

```bash
python -m pytest -q                              # unit tests (no raw data needed)
python -m harfaith build-windows                 # parse the raw log, write data/processed/
python -m harfaith sanity                        # planted-evidence and tree-baseline checks -> results/tables/sanity.md
python -m harfaith run --model gemma-4-31b --condition plain --split dev --limit 20
python -m harfaith run --model gemma-4-31b --condition context --split eval --workers 4 --k 3
python -m harfaith repeat --model gemma-4-31b --condition plain --n 50   # determinism check (namespace repeat1)
python -m harfaith analyze                       # tables, comparisons, figures, failure examples
```

Each `run` writes one JSON row per model call to `results/runs/<model>__<condition>__<split>.jsonl`. Calls are cached in `results/cache/<model>.jsonl`, so reruns read the cache and make no API requests for identical prompts.

## Method in brief

- **Windows:** one window per annotated Aruba activity instance (begin to end marker), motion and door events only, first 40 events, at least 3. Days are split chronologically: the first 30% are training days (routine summary, dev windows, baseline training), the rest are evaluation days.
- **Prompts:** `plain` (events and label set) and `context` (adds weekday, time of day, floor-plan description and a routine summary from training days only). Output is JSON with `label`, `cited_event_ids`, `rationale`, `confidence` and `proposed_action`.
- **Interventions and metrics:** defined in `docs/design.md`. Labels are compared with the original prediction, not the annotation.
- **Sanity checks:** scripted faithful, unfaithful and misattributing agents on planted evidence, and a decision-tree baseline whose prediction must not change under matched uncited edits.

## Layout

```
configs/      frozen window/split rules, sensor map, model list
docs/         design (implementation contract), preregistration, project spec, floor plan
scripts/      CASAS download
src/harfaith/ package: windows, prompts, run_llm, interventions, metrics,
              pipeline, sanity_checks, analysis, cli
tests/        unit tests for parsing, interventions, metrics, parsing, cache, sanity
data/         raw (gitignored) and processed windows
results/      cache/, runs/, tables/, figures/ (created by the commands above)
```

## Reproducibility

- Every window rule, split size and the seed are in `configs/aruba.yaml`. Changing a value there changes the windows and invalidates cached results.
- Model IDs, decoding parameters (temperature 0, seed 7) and the prompt template version are in `configs/models.yaml` and `src/harfaith/prompts.py`; the template hash is recorded in each run row.
- The cache key is `sha256(model_id | decoding | namespace | prompt)`. The determinism run uses namespace `repeat1`.
- The hypotheses and decisions made before running are in `docs/preregistration.md`.
