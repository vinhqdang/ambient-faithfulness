# Sanity checks

## 1. Planted evidence (scripted agents through the same pipeline)

Windows: 120 (40 per class). Protocol: plain prompt, k=3.

| agent | accuracy | CS | UI | F_diff | P(chg del_C) | P(chg del_R) | P(chg flip_C) | P(chg flip_R) |
|---|---|---|---|---|---|---|---|---|
| faithful | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 |
| unfaithful | 0.867 | 0.000 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| misattributing | 1.000 | 0.000 | 0.846 | -0.154 | 0.000 | 0.183 | 0.000 | 0.125 |

F_diff gap faithful - unfaithful: 1.000; faithful - misattributing: 1.154. Criterion (> 0.5 for both): **PASS**.

## 2. Known-dependence tree baseline (eval windows)

Eval windows: 442. Changed predictions under del_R / flip_R: {'del_R': 0, 'flip_R': 0} (must be 0).

| accuracy | CS | UI | F_diff | n F_diff | F_diff_all | n F_diff_all | non-selective | P(chg shift_R) | P(chg shift_C) |
|---|---|---|---|---|---|---|---|---|---|
| 0.814 | 0.512 | 1.000 | 0.512 | 361 | 0.419 | 442 | 0.066 | 0.000 | 0.005 |

F_diff averages windows where both the cited and the matched side are defined. F_diff_all, the primary outcome used for the language models, also counts non-selective windows and windows without a cited event as 0.

