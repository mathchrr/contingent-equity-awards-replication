#!/usr/bin/env python3
"""Project M, M-03 narrow note: live-threshold geometry, fixed-ratio feedback and valuation conventions.

Created 4 December 2026 for the M-03 drafting phase. This module adds no new economic model. It
restates in closed form, and checks, the quantities of R9-RPC2 Section 6 that the narrow note keeps:

  A. live-threshold incentives: the slope m_n between thresholds, the live criterion, the step J_k
     at a live threshold and the crossing interval w_k (all with P, the realised value per Tesla
     share, held as given);
  B. fixed-ratio valuation feedback: the count map, at most one consistent count, the exact set of
     combined values V with no consistent count (a band of width s*(P_k - o) at each live
     threshold), and the mapping to Sundaresan and Wang's static restriction (Section I.A);
  C. the valuation-convention sensitivity: the count under (i) realised post-closing value,
     (ii) a parent price fixed before the count, (iii) a valuation window ending before
     certification, and (iv) Administrator determination, which is outside the model.

It imports models/exchange_consideration.py (the R9-RPC2 model) read-only and does not change it.
Every quantity is an exact Fraction. Nothing here is a forecast: V, the ratio r, the last close c
and the earlier achievements a are free parameters. All values are pre-tax.
"""
from fractions import Fraction as F
import os
import sys

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from models import exchange_consideration as ec  # noqa: E402  (R9-RPC2 model, read-only)

# ---- inputs, all from the R9-RPC2 model (sources: R9-RPC2 verification log S29, S31) -------------
S = ec.TRANCHE                      # shares per tranche, 35,311,992
O = ec.OFFSET                       # offset per vested share, $334.09
N_T = ec.N_T                        # Tesla shares outstanding used in the market-cap test, 3,952,648,559
N_F = ec.N_NONAWARD                 # Tesla shares other than the 2025 award, 3,528,904,655
THRESHOLDS = list(ec.THRESHOLDS)    # P_k = milestone_k / N_T
K_MAX = ec.N_TRANCHES               # 12
D_T = F(ec.MUSK_TRUST + ec.MUSK_2018, N_F)   # his share of N_F, 19.82%


class OutsideModel(Exception):
    """Raised for a valuation convention the static model does not represent."""


def _k(k):
    if not isinstance(k, int) or isinstance(k, bool) or not 1 <= k <= K_MAX:
        raise ValueError(f"threshold index k must be an integer from 1 to {K_MAX}, got {k!r}")
    return k


def _n(n):
    if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= K_MAX:
        raise ValueError(f"tranche count must be an integer from 0 to {K_MAX}, got {n!r}")
    return n


def d_S(convention="claims"):
    """His share of SpaceX equity held outside Tesla. "claims": restricted shares and options held
    as claims of fixed value (the baseline, 38.88%); "restricted_shares": restricted Class B shares
    counted as shares (44.75%); "options_too": options also counted as shares (upper bound)."""
    if convention == "claims":
        return ec.stakes_spacex()
    if convention == "restricted_shares":
        return ec.stakes_spacex(restricted_as_shares=True)
    if convention == "options_too":
        return ec.stakes_spacex(restricted_as_shares=True, options_as_shares=True)
    raise ValueError(convention)


# ---- A. live-threshold incentives -------------------------------------------------------------------
def slope(n, dS, dT=D_T):
    """m_n = -(dS - dT) + (1 - dS) * n * s / N_F: change in his pre-tax wealth per dollar added on
    the N_F Tesla shares other than the award, with n tranches counted (R9-RPC2 eq. 4)."""
    n = _n(n)
    return -(F(dS) - F(dT)) + (1 - F(dS)) * n * F(S, N_F)


def n_star(dS, dT=D_T):
    """The count at which the slope would reach zero: (dS - dT) * N_F / ((1 - dS) * s)."""
    return (F(dS) - F(dT)) * N_F / ((1 - F(dS)) * S)


def is_live(k, last_close=F(0), achieved=0):
    """Threshold k is live iff P_k > c (the last close does not already meet it) and k > a (it was
    not achieved earlier). Only a live threshold can be crossed by the value received."""
    k = _k(k)
    achieved = _n(achieved)
    return THRESHOLDS[k - 1] > F(last_close) and k > achieved


def step(k, dS, offset=True, last_close=F(0), achieved=0):
    """J_k = (1 - dS) * s * (P_k - o) at a live threshold, else 0 (R9-RPC2 eq. 5)."""
    if not is_live(k, last_close, achieved):
        return F(0)
    o = O if offset else F(0)
    return (1 - F(dS)) * S * (THRESHOLDS[k - 1] - o)


def crossing_interval(k, dS, offset=True, last_close=F(0), achieved=0, dT=D_T):
    """w_k = J_k / (N_F * |m_{k-1}|) at a live threshold, else 0. Requires m_{k-1} < 0."""
    J = step(k, dS, offset, last_close, achieved)
    if J == 0:
        return F(0)
    m = slope(k - 1, dS, dT)
    if m >= 0:
        raise ValueError("the slope below the threshold is not negative; the interval is not defined")
    return J / (N_F * -m)


def payoff_gap(P, k, dS, offset=True, dT=D_T):
    """W(P_k) - W(P) for P below a live threshold k within the region where k-1 tranches count:
    J_k - N_F * |m_{k-1}| * (P_k - P). Positive iff P_k - P < w_k."""
    J = step(k, dS, offset)
    return J - N_F * (-slope(k - 1, dS, dT)) * (THRESHOLDS[k - 1] - F(P))


# ---- B. fixed-ratio valuation feedback --------------------------------------------------------------
def spacex_shares(restricted="shares"):
    return ec._spacex_base(restricted)[0]


def B_n(r, n, restricted="shares"):
    """B_n = S_ext / r + N_F + n*s: the share base in Tesla-share units with n tranches counted."""
    return spacex_shares(restricted) / F(r) + N_F + _n(n) * S


def A_n(V, n, offset="cash"):
    """A_n = V + n*s*o with the offset paid (cash or withholding), V without it."""
    return F(V) + (_n(n) * S * O if offset in ("cash", "shares") else 0)


def P_of_n(r, V, n, offset="cash", restricted="shares"):
    """Value per Tesla share with n tranches counted at ratio r and combined value V: A_n / B_n.
    Computed here independently of ec.fixed_ratio_state; the tests check that the two agree."""
    if offset not in ("cash", "shares", "none"):
        raise ValueError(offset)
    return A_n(V, n, offset) / B_n(r, n, restricted)


def count_at(value, last_close=F(0), achieved=0):
    """Price test: milestones met by N_T * max(c, value), and no fewer than those achieved earlier."""
    return ec.count_reached(value, last_close, achieved)


def count_map(r, V, n, offset="cash", restricted="shares", last_close=F(0), achieved=0):
    """f(n) = count at P(n). Non-increasing in n (Proposition 3)."""
    return count_at(P_of_n(r, V, n, offset, restricted), last_close, achieved)


def consistent_counts(r, V, offset="cash", restricted="shares", last_close=F(0), achieved=0):
    return [n for n in range(K_MAX + 1)
            if count_map(r, V, n, offset, restricted, last_close, achieved) == n]


def band(k, r, offset="cash", restricted="shares", last_close=F(0), achieved=0):
    """For a live threshold k, the interval [V_lo, V_hi) of combined values with no consistent count
    at that threshold: V_lo = P_k * B_{k-1} - (k-1)*s*o, V_hi = P_k * B_k - k*s*o (o = 0 without the
    offset). Width s*(P_k - o), whatever r and the SpaceX share base. None if k is not live."""
    k = _k(k)
    if not is_live(k, last_close, achieved):
        return None
    pk = THRESHOLDS[k - 1]
    o = O if offset in ("cash", "shares") else F(0)
    lo = pk * B_n(r, k - 1, restricted) - (k - 1) * S * o
    hi = pk * B_n(r, k, restricted) - k * S * o
    return lo, hi


def no_count_set(r, offset="cash", restricted="shares", last_close=F(0), achieved=0):
    """Proposition 4: the set of V with no consistent count is the disjoint union of the bands of
    the live thresholds. Returns the list of (k, V_lo, V_hi)."""
    out = []
    for k in range(1, K_MAX + 1):
        b = band(k, r, offset, restricted, last_close, achieved)
        if b is not None:
            out.append((k, b[0], b[1]))
    return out


def sw_section_IA(A_minus_B, Cbar, n, m, K, trigger="lower"):
    """Sundaresan and Wang (May 2013 manuscript, Section I.A, eqs. (1)-(2)) at maturity, with A_minus_B
    the asset value net of senior debt: S_u = (A - B - C)/n, S_c = (A - B)/(n + m). With their lower
    trigger the CC stays unconverted iff n*S_u > K and converts iff n*S_c <= K. With an upper trigger
    (the reversal used here) the claim converts iff n*S_c >= K and stays unconverted iff n*S_u < K.
    Returns the list of consistent states ("u", "c")."""
    Su = (F(A_minus_B) - F(Cbar)) / F(n)
    Sc = F(A_minus_B) / (F(n) + F(m))
    out = []
    if trigger == "lower":
        if n * Su > K:
            out.append("u")
        if n * Sc <= K:
            out.append("c")
    elif trigger == "upper":
        if n * Su < K:
            out.append("u")
        if n * Sc >= K:
            out.append("c")
    else:
        raise ValueError(trigger)
    return out


def sw_map(k, r, V, offset="cash", restricted="shares"):
    """Lemma 5 correspondence at threshold k: n <-> B_{k-1}, m <-> s, K/n <-> P_k (so K <-> P_k*B_{k-1}),
    Cbar <-> s*o, A - B - Cbar <-> A_{k-1}. Returns SW's arguments."""
    k = _k(k)
    o = O if offset in ("cash", "shares") else F(0)
    n = B_n(r, k - 1, restricted)
    Cbar = S * o
    return {"A_minus_B": A_n(V, k - 1, offset) + Cbar, "Cbar": Cbar, "n": n, "m": F(S),
            "K": THRESHOLDS[k - 1] * n}


# ---- C. valuation conventions -------------------------------------------------------------------------
CONVENTIONS = ("realised", "pre_count_price", "window_before_certification", "administrator")


def count_under_convention(convention, r, V, *, parent_price=None, offset="cash", restricted="shares",
                           last_close=F(0), achieved=0):
    """Tranche count(s) consistent with the price test under a valuation convention for "value received".

    realised                     value per Tesla share = P(n), realised at closing: the count and the
                                 value are determined together; returns the consistent counts (0 or 1).
    pre_count_price              value per Tesla share = r * parent_price, a parent price fixed before
                                 the count (pre-deal close or signing price): no feedback, one count.
    window_before_certification  as pre_count_price with parent_price the window average, valid only if
                                 the window prices are treated as given; if they anticipate the count the
                                 feedback returns in expectations, which this static model does not treat.
    administrator                value determined by the Administrator by a method the agreement does not
                                 state: outside the model (raises OutsideModel)."""
    if convention == "realised":
        return consistent_counts(r, V, offset, restricted, last_close, achieved)
    if convention in ("pre_count_price", "window_before_certification"):
        if parent_price is None:
            raise ValueError("a parent price fixed before the count is required")
        return [count_at(F(r) * F(parent_price), last_close, achieved)]
    if convention == "administrator":
        raise OutsideModel("Administrator determination: the method is not stated; outside the model")
    raise ValueError(convention)


def convention_rows(lam, k=1, offset="cash", restricted="shares"):
    """At the ratio implied by lam and at V = V_lo of threshold k (the lower edge of its band), the
    count and the realised value per share under conventions (i) and (ii). For (ii) the parent price
    used is the price before the k-th tranche is issued, p(k-1) = P(k-1)/r on the same V (P(0)/r at
    k = 1), one admissible pre-count price
    (an illustration, not a forecast of any price)."""
    r = ec.ratio_from_lambda(lam)
    lo, hi = band(k, r, offset, restricted)
    P_before = P_of_n(r, lo, k - 1, offset, restricted)
    P_after = P_of_n(r, lo, k, offset, restricted)
    return {
        "lam": F(lam), "r": r, "V_lo": lo, "V_hi": hi, "width": hi - lo, "width_share_of_V": (hi - lo) / lo,
        "P_k": THRESHOLDS[k - 1], "P_k_minus_1_at_V_lo": P_before, "P_k_at_V_lo": P_after,
        "realised_counts_at_V_lo": count_under_convention("realised", r, lo, offset=offset, restricted=restricted),
        "pre_count_counts_at_V_lo": count_under_convention("pre_count_price", r, lo, parent_price=P_before / r,
                                                           offset=offset, restricted=restricted),
        "shortfall_after_count": THRESHOLDS[k - 1] - P_after,
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for conv in ("claims", "restricted_shares", "options_too"):
        dS = d_S(conv)
        print(f"d_S {conv}: {float(dS):.4%}  n* {float(n_star(dS)):.2f}  J_1 {float(step(1, dS))/1e9:.2f} bn  "
              f"w_1 {float(crossing_interval(1, dS)):.2f}")
    for lam in (F(2, 10), F(4, 10), F(6, 10)):
        row = convention_rows(lam)
        print(f"lam {float(lam):.0%}: band [{float(row['V_lo'])/1e12:.4f}, {float(row['V_hi'])/1e12:.4f}) tn, "
              f"width {float(row['width'])/1e9:.2f} bn = {float(row['width_share_of_V']):.4%} of V; "
              f"realised {row['realised_counts_at_V_lo']}, pre-count {row['pre_count_counts_at_V_lo']}, "
              f"shortfall {float(row['shortfall_after_count']):.4f}")
