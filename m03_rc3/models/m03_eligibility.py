#!/usr/bin/env python3
"""Project M, M-03-RC2: eligibility of the 11th and 12th tranches (CEO Succession Framework).

Created 5 December 2026 for M-03-RC2. It adds no economics. It imports m03_core.py read-only; that file is
byte-identical to M-03-RC1's and M-03's, and nothing in it changes.

Contract facts (award agreement, registered copy sha256 0f39d805...):
  Section I     the 11th and 12th Tranches "shall only be earned if Participant has also developed a framework
                for CEO succession approved by the Administrator in good faith" (the CEO Succession Framework).
  Section IV    applies "Notwithstanding Sections I, II and III above" in a Change in Control. In terms it
                disregards the Operational Milestones and replaces the measure of Market Capitalization. It does
                not mention the CEO Succession Framework.
Whether the framework condition survives a Change in Control is NOT resolved here. It is a contract question
for counsel; no reading is adopted.

Two cases, selected by k_e, the highest tranche that can be earned:
  k_e = 12  BASELINE (Assumption 1(vii) of the RC2 note): the condition is met or does not apply. Every
            function returns exactly what m03_core returns (the tests check this on the full grid).
  k_e = 10  SENSITIVITY: the condition survives and is not met. Tranches 11 and 12 can never be earned, so
            the count is min(nu, 10). Thresholds 11 and 12 are inoperative: never counted and never live, with no
            step, no crossing interval and no band. Above P_10 the slope stays m_10.
Other integer values 0..12 are accepted so that the tests can check the capped results generally. Only 10
and 12 correspond to a reading of the agreement.
Every quantity is an exact Fraction. Nothing here is a forecast. All values are pre-tax.
"""
from fractions import Fraction as F
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import m03_core as m  # noqa: E402  (unchanged from M-03-RC1, read-only)

K_BASE = m.K_MAX      # 12: baseline, Assumption 1(vii)
K_SENS = 10           # sensitivity: framework condition survives and is not met
SUCCESSION_TRANCHES = (11, 12)


def _ke(k_e):
    if not isinstance(k_e, int) or isinstance(k_e, bool) or not 0 <= k_e <= m.K_MAX:
        raise ValueError(f"highest eligible tranche k_e must be an integer from 0 to {m.K_MAX}, got {k_e!r}")
    return k_e


def _n_e(n, k_e):
    if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= k_e:
        raise ValueError(f"tranche count must be an integer from 0 to k_e={k_e}, got {n!r}")
    return n


def eligible(k, k_e=K_BASE):
    """Tranche k can be earned at all (k <= k_e)."""
    return m._k(k) <= _ke(k_e)


def count_at(value, last_close=F(0), achieved=0, k_e=K_BASE):
    """Capped count: min(nu(value; c, a), k_e). Equal to m03_core.count_at when k_e = 12."""
    return min(m.count_at(value, last_close, achieved), _ke(k_e))


def is_live(k, last_close=F(0), achieved=0, k_e=K_BASE):
    """Threshold k is live and eligible: k <= k_e, P_k > c and k > a. An ineligible threshold is never live."""
    return eligible(k, k_e) and m.is_live(k, last_close, achieved)


def is_counted_whatever_P(k, last_close=F(0), achieved=0, k_e=K_BASE):
    """Threshold k counts at every value received: eligible and not live (c >= P_k or k <= a)."""
    return eligible(k, k_e) and not m.is_live(k, last_close, achieved)


def slope(n, dS, k_e=K_BASE, dT=m.D_T):
    """m_n for an admissible count n <= k_e (m03_core.slope; the formula does not change)."""
    return m.slope(_n_e(n, _ke(k_e)), dS, dT)


def slope_at_value(P, dS, last_close=F(0), achieved=0, k_e=K_BASE, dT=m.D_T):
    """The slope in effect at value P: m_n with n the capped count at P."""
    return m.slope(count_at(P, last_close, achieved, k_e), dS, dT)


def step(k, dS, offset=True, last_close=F(0), achieved=0, k_e=K_BASE):
    """J_k at a live eligible threshold, else 0."""
    if not eligible(k, k_e):
        return F(0)
    return m.step(k, dS, offset, last_close, achieved)


def crossing_interval(k, dS, offset=True, last_close=F(0), achieved=0, k_e=K_BASE, dT=m.D_T):
    """w_k at a live eligible threshold, else 0."""
    if not eligible(k, k_e):
        return F(0)
    return m.crossing_interval(k, dS, offset, last_close, achieved, dT)


def count_map(r, V, n, offset="cash", restricted="shares", last_close=F(0), achieved=0, k_e=K_BASE):
    """f_e(n) = min(f(n), k_e) for n in 0..k_e. Non-increasing in n."""
    _n_e(n, _ke(k_e))
    return count_at(m.P_of_n(r, V, n, offset, restricted), last_close, achieved, k_e)


def consistent_counts(r, V, offset="cash", restricted="shares", last_close=F(0), achieved=0, k_e=K_BASE):
    return [n for n in range(_ke(k_e) + 1)
            if count_map(r, V, n, offset, restricted, last_close, achieved, k_e) == n]


def band(k, r, offset="cash", restricted="shares", last_close=F(0), achieved=0, k_e=K_BASE):
    """B_k for a live eligible threshold, else None. The edges are m03_core.band's."""
    if not eligible(k, k_e):
        return None
    return m.band(k, r, offset, restricted, last_close, achieved)


def no_count_set(r, offset="cash", restricted="shares", last_close=F(0), achieved=0, k_e=K_BASE):
    """The bands of the live eligible thresholds, as (k, V_lo, V_hi)."""
    out = []
    for k in range(1, _ke(k_e) + 1):
        b = band(k, r, offset, restricted, last_close, achieved, k_e)
        if b is not None:
            out.append((k, b[0], b[1]))
    return out


def interval_ranges(k_e=K_BASE, convention="claims"):
    """Ranges quoted in the note over the eligible thresholds 1..k_e (each threshold live; c = 0, a = 0):
    w_k, w_k/P_k with and without the offset, and the largest ratio w_k/(P_k - P_{k-1}) over the three
    d_S conventions and the offset sensitivity (P_0 = 0)."""
    ks = range(1, _ke(k_e) + 1)
    dS = m.d_S(convention)
    w = [crossing_interval(k, dS, k_e=k_e) for k in ks]
    ratios = []
    for conv in ("claims", "restricted_shares", "options_too"):
        for off in (True, False):
            d = m.d_S(conv)
            ratios.append(max(crossing_interval(k, d, off, k_e=k_e) / (m.THRESHOLDS[k - 1] - (m.THRESHOLDS[k - 2] if k > 1 else 0))
                              for k in ks))
    return {
        "w_min": min(w), "w_max": max(w), "w_last": w[-1],
        "share_min": min(wk / m.THRESHOLDS[k - 1] for k, wk in zip(ks, w)),
        "share_max": max(wk / m.THRESHOLDS[k - 1] for k, wk in zip(ks, w)),
        "share_nooff_min": min(crossing_interval(k, dS, False, k_e=k_e) / m.THRESHOLDS[k - 1] for k in ks),
        "share_nooff_max": max(crossing_interval(k, dS, False, k_e=k_e) / m.THRESHOLDS[k - 1] for k in ks),
        "gap_ratio_max": max(ratios),
        "m_top": m.slope(_ke(k_e), dS),
        "P_top": m.THRESHOLDS[_ke(k_e) - 1],
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for ke in (K_BASE, K_SENS):
        x = interval_ranges(ke)
        print(f"k_e={ke}: w {float(x['w_min']):.2f}-{float(x['w_max']):.2f}; w/P {float(x['share_min']):.2%}-{float(x['share_max']):.2%}; "
              f"no offset {float(x['share_nooff_min']):.1%}-{float(x['share_nooff_max']):.1%}; max gap ratio {float(x['gap_ratio_max']):.3f}; "
              f"slope above P_{ke} {float(x['m_top']) * 100:.2f} cents")
