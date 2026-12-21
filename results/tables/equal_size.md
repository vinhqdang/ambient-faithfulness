# Equal-size analysis of matched-short windows (exploratory, not preregistered)

Script: scripts/equal_size.py. In each matched-short window (0 < |U| < |C_valid|), 2 random |U|-subsets of the cited events were deleted (del_Cm) and inverted (flip_Cm), so both sides edit the same number of events. Change rates are means over the matched-short windows. F_eq replaces F_diff in those windows; the equal-size F_diff_all keeps every other window as in the main analysis. 2,000 bootstrap resamples (windows, then days).

| cell | matched-short windows | P(chg del_C, all cited) | P(chg del_Cm, equal size) | P(chg del_R) | P(chg flip_C) | P(chg flip_Cm) | P(chg flip_R) | F_diff (orig.) | F_eq | F_diff_all (main) | F_diff_all, equal size [window CI] | [day CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma-4-26b-a4b / plain | 109 | 0.66 | 0.22 | 0.14 | 0.13 | 0.17 | 0.11 | 0.27 | 0.07 | 0.21 | 0.16 [0.13, 0.19] | [0.13, 0.19] |
| gemma-4-26b-a4b / context | 64 | 0.58 | 0.29 | 0.12 | 0.27 | 0.19 | 0.14 | 0.29 | 0.11 | 0.14 | 0.11 [0.08, 0.14] | [0.08, 0.14] |
| gemma-4-31b / plain | 53 | 0.47 | 0.03 | 0.00 | 0.02 | 0.00 | 0.00 | 0.25 | 0.01 | 0.16 | 0.13 [0.10, 0.16] | [0.10, 0.16] |
| gemma-4-31b / context | 48 | 0.75 | 0.18 | 0.06 | 0.44 | 0.17 | 0.06 | 0.53 | 0.11 | 0.16 | 0.11 [0.08, 0.14] | [0.08, 0.14] |
| gemini-3.5-flash-lite / plain | 91 | 0.79 | 0.21 | 0.18 | 0.23 | 0.18 | 0.14 | 0.35 | 0.04 | 0.15 | 0.08 [0.05, 0.11] | [0.05, 0.11] |
| gemini-3.5-flash-lite / context | 53 | 0.58 | 0.19 | 0.13 | 0.08 | 0.10 | 0.08 | 0.23 | 0.04 | 0.06 | 0.04 [0.02, 0.06] | [0.02, 0.06] |
