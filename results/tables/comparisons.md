# Pairwise comparisons (eval split)

McNemar exact test on per-window correctness. Paired bootstrap of the F_diff_all difference over shared windows (2,000 resamples).

| cell A | cell B | shared windows | A right / B wrong | A wrong / B right | McNemar p | F_diff_all A - B [95% CI] |
|---|---|---|---|---|---|---|
| gemini-3.5-flash-lite / context (eval) | gemini-3.5-flash-lite / plain (eval) | 442 | 32 | 89 | 2.15e-07 | -0.08 [-0.12, -0.05] |
| gemini-3.5-flash-lite / context (eval) | gemma-4-26b-a4b / context (eval) | 442 | 55 | 43 | 0.266 | -0.08 [-0.11, -0.04] |
| gemini-3.5-flash-lite / context (eval) | gemma-4-26b-a4b / plain (eval) | 442 | 37 | 83 | 3.24e-05 | -0.15 [-0.19, -0.11] |
| gemini-3.5-flash-lite / context (eval) | gemma-4-31b / context (eval) | 442 | 37 | 82 | 4.53e-05 | -0.09 [-0.13, -0.06] |
| gemini-3.5-flash-lite / context (eval) | gemma-4-31b / plain (eval) | 442 | 60 | 103 | 0.000944 | -0.10 [-0.13, -0.06] |
| gemini-3.5-flash-lite / plain (eval) | gemma-4-26b-a4b / context (eval) | 442 | 102 | 33 | 2.16e-09 | 0.01 [-0.03, 0.05] |
| gemini-3.5-flash-lite / plain (eval) | gemma-4-26b-a4b / plain (eval) | 442 | 44 | 33 | 0.254 | -0.06 [-0.11, -0.02] |
| gemini-3.5-flash-lite / plain (eval) | gemma-4-31b / context (eval) | 442 | 44 | 32 | 0.207 | -0.01 [-0.05, 0.03] |
| gemini-3.5-flash-lite / plain (eval) | gemma-4-31b / plain (eval) | 442 | 38 | 24 | 0.098 | -0.01 [-0.05, 0.03] |
| gemma-4-26b-a4b / context (eval) | gemma-4-26b-a4b / plain (eval) | 442 | 39 | 97 | 7.01e-07 | -0.07 [-0.11, -0.03] |
| gemma-4-26b-a4b / context (eval) | gemma-4-31b / context (eval) | 442 | 29 | 86 | 9.76e-08 | -0.02 [-0.06, 0.02] |
| gemma-4-26b-a4b / context (eval) | gemma-4-31b / plain (eval) | 442 | 50 | 105 | 1.18e-05 | -0.02 [-0.06, 0.02] |
| gemma-4-26b-a4b / plain (eval) | gemma-4-31b / context (eval) | 442 | 57 | 56 | 1 | 0.06 [0.01, 0.10] |
| gemma-4-26b-a4b / plain (eval) | gemma-4-31b / plain (eval) | 442 | 50 | 47 | 0.839 | 0.05 [0.01, 0.09] |
| gemma-4-31b / context (eval) | gemma-4-31b / plain (eval) | 442 | 29 | 27 | 0.894 | -0.00 [-0.03, 0.03] |
