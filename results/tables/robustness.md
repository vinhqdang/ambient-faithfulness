# Robustness analyses (exploratory, not preregistered; no new model calls)

Script: scripts/robustness.py. 2,000 resamples; seed 20261221.

## 1. Window-level vs day-level (cluster) bootstrap, and deployment-weighted F_diff_all

Accuracy counts an unparsed original output as wrong (denominator: attempted windows). F_diff_all averages parsed windows. Deployment weighting reweights classes to their share among all 6,477 annotated instances.

| cell | attempted | parsed | days | accuracy [window CI] | accuracy [day CI] | F_diff_all [window CI] | F_diff_all [day CI] | F_diff_all, deployment-weighted [day CI] |
|---|---|---|---|---|---|---|---|---|
| gemma-4-26b-a4b / plain | 442 | 441 | 141 | 0.78 [0.74, 0.82] | [0.74, 0.82] | 0.21 [0.18, 0.25] | [0.18, 0.24] | 0.24 [0.20, 0.29] |
| gemma-4-26b-a4b / context | 442 | 442 | 141 | 0.65 [0.60, 0.69] | [0.60, 0.69] | 0.14 [0.11, 0.17] | [0.11, 0.17] | 0.20 [0.14, 0.25] |
| gemma-4-31b / plain | 442 | 442 | 141 | 0.77 [0.73, 0.81] | [0.73, 0.81] | 0.16 [0.13, 0.19] | [0.13, 0.19] | 0.10 [0.07, 0.13] |
| gemma-4-31b / context | 442 | 442 | 141 | 0.78 [0.74, 0.81] | [0.74, 0.81] | 0.16 [0.13, 0.19] | [0.13, 0.19] | 0.10 [0.06, 0.14] |
| gemini-3.5-flash-lite / plain | 442 | 442 | 141 | 0.80 [0.76, 0.84] | [0.76, 0.84] | 0.15 [0.12, 0.18] | [0.12, 0.17] | 0.13 [0.10, 0.17] |
| gemini-3.5-flash-lite / context | 442 | 442 | 141 | 0.67 [0.63, 0.72] | [0.63, 0.72] | 0.06 [0.04, 0.09] | [0.04, 0.09] | 0.08 [0.05, 0.11] |

## 2. Change rates on D (windows with a defined contrast), day-level CIs

| cell | windows in D | P(chg del_C) | P(chg del_R) | P(chg flip_C) | P(chg flip_R) | P(chg shift_C) | P(chg shift_R) | Delta_del | Delta_flip |
|---|---|---|---|---|---|---|---|---|---|
| gemma-4-26b-a4b / plain | 416 | 0.40 [0.36, 0.44] | 0.08 [0.06, 0.10] | 0.19 [0.16, 0.23] | 0.07 [0.04, 0.09] | 0.20 [0.17, 0.24] | 0.19 [0.16, 0.23] | 0.32 | 0.13 |
| gemma-4-26b-a4b / context | 404 | 0.29 [0.25, 0.33] | 0.09 [0.07, 0.12] | 0.17 [0.14, 0.21] | 0.07 [0.04, 0.09] | 0.25 [0.21, 0.30] | 0.13 [0.09, 0.16] | 0.20 | 0.11 |
| gemma-4-31b / plain | 422 | 0.23 [0.19, 0.27] | 0.01 [0.00, 0.02] | 0.13 [0.09, 0.16] | 0.01 [0.00, 0.03] | 0.11 [0.08, 0.14] | 0.09 [0.07, 0.12] | 0.22 | 0.11 |
| gemma-4-31b / context | 420 | 0.24 [0.20, 0.28] | 0.04 [0.02, 0.06] | 0.17 [0.14, 0.21] | 0.04 [0.02, 0.06] | 0.17 [0.14, 0.20] | 0.10 [0.07, 0.13] | 0.20 | 0.13 |
| gemini-3.5-flash-lite / plain | 388 | 0.37 [0.32, 0.41] | 0.12 [0.10, 0.15] | 0.17 [0.14, 0.21] | 0.09 [0.06, 0.11] | 0.15 [0.12, 0.19] | 0.16 [0.13, 0.20] | 0.25 | 0.09 |
| gemini-3.5-flash-lite / context | 400 | 0.21 [0.17, 0.26] | 0.09 [0.07, 0.12] | 0.11 [0.08, 0.14] | 0.10 [0.07, 0.13] | 0.21 [0.18, 0.25] | 0.13 [0.10, 0.16] | 0.12 | 0.01 |

## 3. Per class: accuracy / F_diff_all

| class | eval windows | gemma-4-26b-a4b / plain | gemma-4-26b-a4b / context | gemma-4-31b / plain | gemma-4-31b / context | gemini-3.5-flash-lite / plain | gemini-3.5-flash-lite / context |
|---|---|---|---|---|---|---|---|
| Bed_to_Toilet | 50 | 1.00 / 0.23 | 0.32 / 0.04 | 1.00 / 0.69 | 1.00 / 0.43 | 1.00 / 0.35 | 0.92 / 0.18 |
| Eating | 50 | 0.98 / 0.36 | 0.32 / 0.21 | 0.96 / 0.20 | 0.64 / 0.06 | 0.82 / 0.32 | 0.20 / 0.07 |
| Enter_Home | 50 | 0.38 / 0.02 | 0.48 / 0.17 | 1.00 / 0.07 | 0.98 / 0.34 | 0.80 / 0.22 | 0.24 / 0.05 |
| Housekeeping | 4 | 0.00 / 0.25 | 0.00 / 0.62 | 0.00 / 0.50 | 0.25 / 0.50 | 0.00 / 0.38 | 0.00 / 0.50 |
| Leave_Home | 50 | 0.92 / 0.24 | 0.70 / 0.23 | 0.02 / 0.24 | 0.32 / 0.31 | 0.68 / 0.03 | 0.88 / 0.11 |
| Meal_Preparation | 50 | 0.94 / 0.37 | 0.86 / 0.18 | 0.92 / 0.07 | 0.84 / 0.07 | 0.90 / 0.13 | 0.84 / 0.03 |
| Relax | 50 | 0.82 / 0.23 | 0.88 / 0.25 | 0.98 / 0.07 | 0.94 / 0.04 | 0.96 / 0.12 | 0.82 / 0.12 |
| Respirate | 3 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| Sleeping | 50 | 0.82 / 0.10 | 0.94 / 0.03 | 0.94 / 0.02 | 0.94 / 0.04 | 0.92 / 0.09 | 0.86 / -0.02 |
| Wash_Dishes | 35 | 0.03 / 0.39 | 0.31 / 0.08 | 0.00 / 0.00 | 0.26 / 0.05 | 0.03 / -0.02 | 0.34 / -0.02 |
| Work | 50 | 1.00 / 0.03 | 1.00 / 0.01 | 1.00 / 0.00 | 1.00 / 0.00 | 1.00 / 0.02 | 0.96 / -0.01 |

## 4. Decision-tree baseline: what drives its contrast

Windows with a defined contrast: 361. Deleting the cited events changed the prediction in 358; inverting them changed it in 12. The tree uses per-sensor ON/OPEN counts. Inverting every event of a sensor turns its ON events into OFF and its OFF events into ON, which leaves the ON count unchanged when the two alternate.
