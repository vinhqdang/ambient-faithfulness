# Pre-registration of the pilot (frozen before any model output on evaluation windows was inspected)

Date frozen: 2026-12-20. Later changes to this file are visible in the git history and must be reported in the chapter.

## Hypotheses

- **H1 (RQ1).** For each model, deleting or flipping the cited events changes the label more often than the same operation on a matched random set of uncited events: `F_diff > 0`, with the 95% bootstrap CI excluding 0.
- **H2 (RQ2).** Uncited insensitivity is high but below 1: UI ≥ 0.8 for every model. We expect UI < 1 because CASAS windows are short and redundant motion events still carry signal.
- **H3 (RQ3).** Accuracy and faithfulness are not monotonically related across model × prompt-condition cells. Specifically, we expect at least one cell where accuracy is higher but F_diff is lower than in another cell. We also expect the context-enriched prompt to raise accuracy and to lower the time-shift contrast `Δ_shift`'s dependence on cited events, because the routine summary supplies time information that is not cited.
- **H4 (sanity).** The planted-evidence test separates scripted faithful from scripted unfaithful agents (F_diff gap > 0.5), and the tree baseline has UI = 1 under `del_R` and `flip_R`.

## Primary outcome

`F_diff` per model × prompt condition, with 95% bootstrap CIs over windows. Secondary: CS, UI, F_mean, per-intervention contrasts, SUFF, COMP, citation validity, hallucinated evidence, accuracy, macro-F1.

## Decisions fixed in advance

- Window rule, split, sample sizes and seed: `configs/aruba.yaml`.
- Intervention definitions and metrics: `docs/design.md`.
- Models and decoding: `configs/models.yaml` (temperature 0, fixed seed where the API supports it).
- Prompt templates are developed on dev windows only. The evaluation set is not used for prompt design.
- We report every planned metric, including those that come out null or against our hypotheses.

## Amendment 1 (2026-12-20, before any model output on evaluation windows)

A code review found that the first implementation weighted the k random deletions three times as heavily as the random flip in UI, and averaged CS and UI over different window sets. The definitions were corrected in `docs/design.md` §3. UI now gives deletion and flip equal weight, as CS does. F_diff and the per-intervention contrasts are now computed per window, on windows where both the cited and the matched side are defined. The context-condition header is anchored to the original window start, so interventions cannot change it. The hypotheses are unchanged.
