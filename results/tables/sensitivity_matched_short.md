# Sensitivity: matched-short windows (eval, exploratory, not preregistered)

F_diff per window recomputed from results/runs. 'Short' = fewer uncited than cited events, so the
matched baseline edits all uncited events. 95% percentile bootstrap over windows (2,000 resamples).

| cell | windows | F_diff_all | windows with baseline | share short | F_diff, non-short | F_diff, short | windows with an invalid cited ID |
|---|---|---|---|---|---|---|---|
| gemini-3.5-flash-lite / context | 442 | 0.06 [0.04, 0.09] | 400 | 0.13 | 0.04 [0.02, 0.07] | 0.23 [0.16, 0.30] | 0 |
| gemini-3.5-flash-lite / plain | 442 | 0.15 [0.12, 0.18] | 388 | 0.23 | 0.11 [0.07, 0.15] | 0.35 [0.26, 0.44] | 0 |
| gemma-4-26b-a4b / context | 442 | 0.14 [0.11, 0.17] | 404 | 0.16 | 0.12 [0.09, 0.16] | 0.29 [0.19, 0.39] | 3 |
| gemma-4-26b-a4b / plain | 441 | 0.21 [0.18, 0.25] | 416 | 0.26 | 0.21 [0.17, 0.25] | 0.27 [0.19, 0.35] | 1 |
| gemma-4-31b / context | 442 | 0.16 [0.12, 0.19] | 420 | 0.11 | 0.12 [0.09, 0.15] | 0.53 [0.41, 0.66] | 0 |
| gemma-4-31b / plain | 442 | 0.16 [0.13, 0.18] | 422 | 0.13 | 0.15 [0.12, 0.19] | 0.25 [0.18, 0.31] | 0 |
