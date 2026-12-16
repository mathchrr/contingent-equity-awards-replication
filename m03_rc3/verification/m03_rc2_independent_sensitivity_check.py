#!/usr/bin/env python3
"""M-03-RC2 independent cross-check of the ten-tranche sensitivity (succession condition on tranches 11 and 12).

Imports nothing from the project. The inputs are typed again from the same sources as
m03_rc2/verification/m03_independent_check.py (Tesla DEF 14A of 2026, SpaceX 10-Q for Q3 2026 and prospectus,
award agreement). The route differs from m03_rc2/models/m03_eligibility.py:
  - the capped count is evaluated directly at every n, and the consistent counts are found by enumeration;
  - band edges are found by bisection on V over exact fractions, not by the closed form;
  - the interval w_k is found by bisection on the payoff difference, not by the closed form.
Expected values are the figures printed in the RC2 note (Section 7 and Table 2). Exit status 0 iff every check passes.
"""
from fractions import Fraction as Q
import sys

NT = 3952648559
TRUST, R2018, AWARD, TR = 413152109, 286428773, 423743904, 35311992
OFF = Q(33409, 100)
MIL = [Q(x) * 10**12 for x in ("2", "2.5", "3", "3.5", "4", "4.5", "5", "5.5", "6", "6.5", "7.5", "8.5")]
SA, SB, TESLA_SPCX = 8246541218, 5334522491, 18990195
MA, MB, MBR, OPT = 849494440, 5219053075, 1302072285, 350000000
NF = NT - AWARD
EXT = SA + SB - TESLA_SPCX
PK = [x / NT for x in MIL]
dT = Q(TRUST + R2018, NF)
dS = {"claims": Q(MA + MB - MBR, EXT - MBR), "restricted_shares": Q(MA + MB, EXT), "options_too": Q(MA + MB + OPT, EXT + OPT)}
fails = []


def check(label, got, exp):
    ok = got == exp
    print(f"{'ok  ' if ok else 'FAIL'} {label}: {got} (expected {exp})")
    if not ok:
        fails.append(label)


def cnt(value, c=Q(0), a=0, top=12):
    v = max(value, c) * NT
    return min(top, max(a, sum(1 for x in MIL if v >= x)))


def wealth_slope_part(P, d, top, offset=True):
    """His wealth as a function of P (given), up to a constant: d_T-type terms on N_F, his stake d_S in what SpaceX's
    fixed holders keep, and the award tranches counted at P. Built from the claims directly."""
    n = cnt(P, top=top)
    o = OFF if offset else 0
    award = n * TR * (P - o)
    return dT * NF * P - d * (NF * P + award) + award


def price(r, V, n, offset=True):
    cash = n * TR * OFF if offset else 0
    return r * (V + cash) / (EXT + r * (NF + n * TR))


def counts(r, V, top, offset=True, c=Q(0), a=0):
    return [n for n in range(top + 1) if cnt(price(r, V, n, offset), c, a, top) == n]


def ratio(lam):
    return lam * EXT / ((1 - lam) * NF)


def first_V(pred, lo, hi):
    """Smallest V in [lo, hi] (to $1e-3) at which pred turns true; pred is monotone in V."""
    lo, hi = Q(lo), Q(hi)
    while hi - lo > Q(1, 1000):
        mid = (lo + hi) / 2
        if pred(mid):
            hi = mid
        else:
            lo = mid
    return hi


def interval(k, d, top, offset=True):
    """w_k by bisection: the largest distance below P_k at which W(P_k) - W(P) > 0, with W built from the claims."""
    pk = PK[k - 1]
    if k > top:
        return Q(0)
    gap = lambda x: wealth_slope_part(pk, d, top, offset) - wealth_slope_part(pk - x, d, top, offset)  # noqa: E731
    lo, hi = Q(0), pk - (PK[k - 2] if k > 1 else 0)
    while hi - lo > Q(1, 10**6):
        mid = (lo + hi) / 2
        if gap(mid) > 0:
            lo = mid
        else:
            hi = mid
    return lo


# ---- A. slope and interval under the cap ------------------------------------------------------------
d = dS["claims"]
check("slope above P_10, sensitivity (cents)", f"{float((wealth_slope_part(PK[10], d, 10) - wealth_slope_part(PK[9], d, 10)) / (PK[10] - PK[9]) / NF) * 100:.2f}", "-12.94")
check("slope between P_11 and P_12, baseline (cents)",
      f"{float((wealth_slope_part(PK[11] - 1, d, 12) - wealth_slope_part(PK[10], d, 12)) / (PK[11] - 1 - PK[10]) / NF) * 100:.2f}", "-12.33")
check("no step at P_11 under the sensitivity (wealth continuous)",
      wealth_slope_part(PK[10], d, 10) - wealth_slope_part(PK[10] - Q(1, 10**9), d, 10) < Q(1, 10**6) * NF, True)
check("step at P_11 under the baseline is (1-d_S)s(P_11-o)",
      wealth_slope_part(PK[10], d, 12) - wealth_slope_part(PK[10], d, 10), (1 - d) * TR * (PK[10] - OFF))
check("w_10 ($, bisection)", f"{float(interval(10, d, 10)):.2f}", "59.15")
check("w_11 baseline ($, bisection)", f"{float(interval(11, d, 12)):.2f}", "73.91")
check("w_12 baseline ($, bisection)", f"{float(interval(12, d, 12)):.2f}", "90.13")
check("w_11, w_12 under the sensitivity", (interval(11, d, 10), interval(12, d, 10)), (Q(0), Q(0)))
sh = [interval(k, d, 10) / PK[k - 1] for k in range(1, 11)]
check("w_k/P_k over k<=10 (%)", (f"{float(min(sh)) * 100:.2f}", f"{float(max(sh)) * 100:.2f}"), ("1.09", "3.60"))
sh0 = [interval(k, d, 10, offset=False) / PK[k - 1] for k in range(1, 11)]
check("w_k/P_k over k<=10 without the offset (%)", (f"{float(min(sh0)) * 100:.1f}", f"{float(max(sh0)) * 100:.1f}"), ("3.2", "4.5"))
gr = max(interval(k, dd, 10, off) / (PK[k - 1] - (PK[k - 2] if k > 1 else 0))
         for dd in dS.values() for off in (True, False) for k in range(1, 11))
check("largest w_k/(P_k-P_{k-1}) over k<=10, three d_S bases, offset sensitivity", f"{float(gr):.2f}", "0.59")

# ---- B. fixed ratio under the cap ---------------------------------------------------------------------
r = ratio(Q(4, 10))
lo10 = first_V(lambda V: cnt(price(r, V, 9), top=10) >= 10, 10**12, 3 * 10**13)
hi10 = first_V(lambda V: cnt(price(r, V, 10), top=10) >= 10, 10**12, 3 * 10**13)
check("band 10 width ($bn, bisection) = s(P_10-o)", f"{float(hi10 - lo10) / 1e9:.2f}", f"{float(TR * (PK[9] - OFF)) / 1e9:.2f}")
lo11 = first_V(lambda V: cnt(price(r, V, 10)) >= 11, 10**12, 3 * 10**13)
hi11 = first_V(lambda V: cnt(price(r, V, 11)) >= 11, 10**12, 3 * 10**13)
mid11 = (lo11 + hi11) / 2
check("baseline: no count consistent inside band 11", counts(r, mid11, 12), [])
check("sensitivity: count 10 consistent at the same V", counts(r, mid11, 10), [10])
lo12 = first_V(lambda V: cnt(price(r, V, 11)) >= 12, 10**12, 3 * 10**13)
hi12 = first_V(lambda V: cnt(price(r, V, 12)) >= 12, 10**12, 3 * 10**13)
check("sensitivity: count 10 consistent inside baseline band 12", counts(r, (lo12 + hi12) / 2, 10), [10])
grid = [Q(x) * 10**11 for x in range(5, 400, 3)]
multi = sum(1 for lam in (Q(1, 10), Q(4, 10), Q(8, 10)) for V in grid if len(counts(ratio(lam), V, 10)) > 1)
check("sensitivity: never more than one consistent count (grid)", multi, 0)
above = all(counts(r, V, 10, c=c, a=a) == [10] for V in (hi10, hi10 + 10**9, 2 * hi10) for c in (Q(0), PK[10], PK[11]) for a in (0, 11, 12))
check("sensitivity: exactly count 10 at or above band 10, any last close or earlier achievement", above, True)
check("sensitivity: last close at P_11 does not count tranche 11", cnt(Q(0), c=PK[10], top=10), 10)
print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
