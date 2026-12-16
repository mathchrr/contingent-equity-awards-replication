# λ in the restricted-share sensitivity

This note says what the label λ means in one sensitivity that the paper does not print. Nothing here changes the
model, a generated table or a number in the paper.

## In the paper

Section 5 and Table 4 index the exchange ratio r by

λ = rN_T^f / (S_x + rN_T^f) = N_T^f / B_0,

the fraction of the parent's shares, and so of V, that the holders of Tesla's N_T^f = 3,528,904,655 non-award
shares receive when no tranche is counted. S_x = 13,562,073,514 is the external SpaceX share count with Mr. Musk's
1,302,072,285 restricted SpaceX shares priced as shares. The code computes r from λ the same way
(`models/exchange_consideration.py`, `ratio_from_lambda`: r = λS_x/((1 − λ)N_T^f)), so every printed λ is exact:
r = 0.9608, 2.5621 and 5.7647 at λ = 20%, 40% and 60%.

## In the restricted-share sensitivity

The convention table `m03_rc3/note/generated/tab_step_conventions_rows.tex` has two fixed-ratio rows:

| Row | Share base | r | What λ is |
|---|---|---|---|
| "Restricted shares priced as shares, λ = 20–60%" | S_x | `ratio_from_lambda(λ)` | The fraction the Tesla holders receive, exactly |
| "Restricted shares held as fixed claims, λ = 20–60%" | S_x' = S_x − 1,302,072,285 = 12,260,001,229 | the same `ratio_from_lambda(λ)` | A **baseline calibration label**: the ratio that gives λ under the shares convention |

The second row compares the two treatments of the restricted shares **at the same exchange ratio**. With those
shares outside the share base, the Tesla holders' fraction is rN_T^f/(S_x' + rN_T^f) = λS_x/(S_x' + λ·1,302,072,285):

| Label λ | r | Fraction the Tesla holders receive, claims treatment |
|---|---|---|
| 20% | 0.9608 | 21.664% |
| 40% | 2.5621 | 42.445% |
| 60% | 5.7647 | 62.396% |

The other experiment, holding that fraction at λ under the claims treatment, would use r = λS_x'/((1 − λ)N_T^f)
(0.8685, 2.3161 and 5.2112). The shipped row does not do that, and its range for the executive (3.96 to 4.43
billion dollars) is computed at the fixed ratio. Both choices are coherent; they answer different questions.

## Tests

`m03_pe5_r2/tests/test_pe5r2_referee_corrections.py`, group L, pins this convention. It checks that the
claims rows use `ratio_from_lambda`; that the claims fractions are 21.664%, 42.445% and 62.396%; that the
shipped row and the paper's Table 4 are unchanged; and that the fraction is exact under the shares convention.
`reproduce.py` runs it with the other tests.

This point was raised in an independent AI review of the paper (10 December 2026) as a clarification. It is not
an error in a printed value.
