#!/usr/bin/env python3
"""M-03 independent arithmetic cross-check.

Imports nothing from the project. Every input is typed again from the sources named below, and every
result is recomputed in exact fractions by a route different from m03/models/m03_core.py:
  - the consistent count is found by evaluating the price test at every n (no mediant argument);
  - the band is located by bisection on V over exact fractions, not by the closed form;
  - the executive's incidence is computed from his holdings directly, not through wealth_by_class.
Expected values are the figures printed in R9-RPC2 (outputs/project_m_note_R9_RPC2.pdf), Section 6 and
Table 5, and the M-03 additions. Exit status 0 iff every check passes.

Sources of the inputs (R9-RPC2 verification log S29, S31; typed here independently):
  Tesla DEF 14A of 2026 (shares outstanding 3,952,648,559; trust 413,152,109; 2018 restricted
  286,428,773; 2025 award 423,743,904 in 12 tranches of 35,311,992; offset $334.09; milestones
  $2.0tn to $8.5tn); SpaceX 10-Q for Q3 2026 (Class A 8,246,541,218; Class B 5,334,522,491); SpaceX
  prospectus (Mr. Musk: Class A 849,494,440; Class B 5,219,053,075 of which 1,302,072,285 restricted;
  options 350,000,000); Tesla's holding of SpaceX Class A 18,990,195.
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
EXT = SA + SB - TESLA_SPCX                  # SpaceX shares outside Tesla, restricted included
PK = [x / NT for x in MIL]
dT = Q(TRUST + R2018, NF)
dS = {"claims": Q(MA + MB - MBR, EXT - MBR),
      "restricted_shares": Q(MA + MB, EXT),
      "options_too": Q(MA + MB + OPT, EXT + OPT)}

fails = []


def check(label, got, exp):
    ok = got == exp
    print(f"{'ok  ' if ok else 'FAIL'} {label}: {got} (expected {exp})")
    if not ok:
        fails.append(label)


def cnt(value, c=Q(0), a=0):
    v = max(value, c) * NT
    return max(a, sum(1 for x in MIL if v >= x))


def price(r, V, n, offset=True, restricted=True):
    ext = EXT if restricted else EXT - MBR
    cash = n * TR * OFF if offset else 0
    return r * (V + cash) / (ext + r * (NF + n * TR))


def counts(r, V, offset=True, restricted=True, c=Q(0), a=0):
    return [n for n in range(13) if cnt(price(r, V, n, offset, restricted), c, a) == n]


def ratio(lam):
    return lam * EXT / ((1 - lam) * NF)


# ---- A. slope, step, interval ------------------------------------------------------------------
check("P_1", f"{float(PK[0]):.2f}", "505.99")
check("P_12", f"{float(PK[11]):.2f}", "2150.46")
check("P_1 excluding award shares", f"{float(MIL[0] / NF):.2f}", "566.75")
check("d_T", f"{float(dT) * 100:.2f}", "19.82")
check("d_S claims / restricted as shares", (f"{float(dS['claims']) * 100:.2f}", f"{float(dS['restricted_shares']) * 100:.2f}"),
      ("38.88", "44.75"))
slope = lambda n, d: -(d - dT) + (1 - d) * n * Q(TR, NF)  # noqa: E731
check("slope n=0..11 ends", (f"{float(slope(0, dS['claims'])) * 100:.2f}", f"{float(slope(11, dS['claims'])) * 100:.2f}"),
      ("-19.05", "-12.33"))
check("slope n=12 (cents)", f"{float(slope(12, dS['claims'])) * 100:.1f}", "-11.7")
check("first slope, restricted as shares (cents)", f"{float(slope(0, dS['restricted_shares'])) * 100:.1f}", "-24.9")
check("first n with positive slope", next(n for n in range(100) if slope(n, dS["claims"]) > 0), 32)
for conv, exp in (("claims", ("3.71", "5.52")), ("restricted_shares", ("3.35", "3.81")), ("options_too", ("3.27", "3.52"))):
    d = dS[conv]
    J = (1 - d) * TR * (PK[0] - OFF)
    w = J / (NF * -slope(0, d))
    check(f"J_1, w_1 [{conv}]", (f"{float(J) / 1e9:.2f}", f"{float(w):.2f}"), exp)
J0 = (1 - dS["claims"]) * TR * PK[0]
check("J_1, w_1 without offset", (f"{float(J0) / 1e9:.2f}", f"{float(J0 / (NF * -slope(0, dS['claims']))):.2f}"), ("10.92", "16.24"))
ws = [(1 - dS["claims"]) * TR * (PK[k] - OFF) / (NF * -slope(k, dS["claims"])) / PK[k] for k in range(12)]
# note: slope index k here is the count below threshold k+1, i.e. m_{k}
check("interval share of threshold, min-max (%)", (f"{float(min(ws)) * 100:.2f}", f"{float(max(ws)) * 100:.2f}"), ("1.09", "4.19"))
check("w_12 ($)", f"{float((1 - dS['claims']) * TR * (PK[11] - OFF) / (NF * -slope(11, dS['claims']))):.2f}", "90.13")


# ---- B. fixed-ratio feedback, by brute force ----------------------------------------------------
def first_V(pred, lo, hi):
    """Smallest V in [lo, hi] (to 1 dollar) at which pred turns True, pred monotone False->True."""
    lo, hi = Q(lo), Q(hi)
    assert not pred(lo) and pred(hi)
    while hi - lo > 1:
        mid = (lo + hi) / 2
        if pred(mid):
            hi = mid
        else:
            lo = mid
    return hi


r40 = ratio(Q(4, 10))
lo = first_V(lambda V: cnt(price(r40, V, 0)) >= 1, 10**12, 10**13)        # n=0 stops being consistent
hi = first_V(lambda V: cnt(price(r40, V, 1)) >= 1, 10**12, 10**13)        # n=1 starts being consistent
check("lambda=40%: band edges ($tn, 4 dp)", (f"{float(lo) / 1e12:.4f}", f"{float(hi) / 1e12:.4f}"), ("4.4640", "4.4700"))
check("lambda=40%: band width ($bn)", f"{float(hi - lo) / 1e9:.2f}", "6.07")
check("no count inside the band", counts(r40, (lo + hi) / 2), [])
lo2 = first_V(lambda V: cnt(price(r40, V, 1)) >= 2, 10**12, 10**13)
check("lambda=40%: one-tranche region ($tn)", (f"{float(hi) / 1e12:.4f}", f"{float(lo2) / 1e12:.4f}"), ("4.4700", "5.5905"))
lo0 = first_V(lambda V: cnt(price(r40, V, 0, offset=False)) >= 1, 10**12, 10**13)
hi0 = first_V(lambda V: cnt(price(r40, V, 1, offset=False)) >= 1, 10**12, 10**13)
check("band width without offset ($bn)", f"{float(hi0 - lo0) / 1e9:.2f}", "17.87")
for lam in (Q(2, 10), Q(6, 10), Q(9, 10)):
    r = ratio(lam)
    a = first_V(lambda V: cnt(price(r, V, 0)) >= 1, 10**11, 10**14)
    b = first_V(lambda V: cnt(price(r, V, 1)) >= 1, 10**11, 10**14)
    check(f"band width independent of ratio, lambda={float(lam):.0%}", f"{float(b - a) / 1e9:.2f}", "6.07")
# at most one count, over a coarse grid, with last close and earlier achievement varied
multi = sum(1 for lam in (Q(1, 10), Q(4, 10), Q(8, 10)) for V in range(10**12, 6 * 10**13, 7 * 10**10)
            for c in (Q(0), Q(600), Q(1500)) for a in (0, 2)
            if len(counts(ratio(lam), Q(V), c=c, a=a)) > 1)
check("grid points with more than one consistent count", multi, 0)
check("last close at P_1: count 1 is consistent at the band midpoint", counts(r40, (lo + hi) / 2, c=PK[0]), [1])
check("first tranche achieved earlier: count 1 is consistent at the band midpoint", counts(r40, (lo + hi) / 2, a=1), [1])


# ---- C. incidence at the threshold (executive and Tesla outside holders), from holdings ----------
def wealth(r, V, n, restricted=True):
    p_t = price(r, V, n, True, restricted)              # value per Tesla share
    p_s = p_t / r                                       # parent (SpaceX) price
    exec_ = (TRUST + R2018 + n * TR) * p_t + (MA + MB - (0 if restricted else MBR)) * p_s - n * TR * OFF
    out_t = (NF - TRUST - R2018) * p_t
    return exec_, out_t


for restricted, exp_e, exp_o in ((True, ("3.66", "4.26"), ("-2.92", "-0.97")), (False, ("3.96", "4.43"), ("-3.04", "-1.05"))):
    de, do = [], []
    for lam in (Q(2, 10), Q(4, 10), Q(6, 10)):
        r = ratio(lam)
        ext = EXT if restricted else EXT - MBR
        V = PK[0] * (ext / r + NF + TR) - TR * OFF      # lowest V at which one tranche is consistent
        assert counts(r, V, True, restricted) == [1]
        e1, o1 = wealth(r, V, 1, restricted)
        e0, o0 = wealth(r, V, 0, restricted)
        de.append(e1 - e0)
        do.append(o1 - o0)
    check(f"incidence, executive ($bn) [{'restricted as shares' if restricted else 'restricted as claims'}]",
          (f"{float(min(de)) / 1e9:.2f}", f"{float(max(de)) / 1e9:.2f}"), exp_e)
    check(f"incidence, Tesla outside holders ($bn) [{'restricted as shares' if restricted else 'restricted as claims'}]",
          (f"{float(min(do)) / 1e9:.2f}", f"{float(max(do)) / 1e9:.2f}"), exp_o)

# ---- D. conventions ---------------------------------------------------------------------------------
B1 = EXT / r40 + NF + TR
check("shortfall of realised P(1) below P_1 at the lower band edge ($, 4 dp)",
      f"{float(PK[0] - price(r40, lo, 1)):.4f}", f"{float(TR * (PK[0] - OFF) / B1):.4f}")
check("band as share of V at lambda=40% (%)", f"{float((hi - lo) / lo) * 100:.3f}", "0.136")

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
