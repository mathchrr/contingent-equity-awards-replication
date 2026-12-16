#!/usr/bin/env python3
"""Project M (R9) - consideration structures and the endogenous price test of Tesla's 2025 award.

R9 model, versioned separately from models/award_mechanics.py (R6B-RC2), which is kept unchanged.

The earlier model treated P, the value per Tesla share received in a Change in Control, as a
number the parties set. That is right for cash and for stock consideration fixed in value, and it
is right after the fact for any structure. It is not right at signing when the parties fix an
exchange ratio: the value per Tesla share is then the ratio times the parent's share price at
closing, that price depends on how many award tranches are earned (earned shares are exchanged
too and dilute the parent), and the number of tranches depends on the value per share through the
contract's price test. This module treats the tranche count as endogenous.

Structures:
  fixed_cash        consideration P per Tesla share in cash; P exogenous
  fixed_value_stock parent shares worth P per Tesla share at closing; the ratio floats; P exogenous
  fixed_ratio       r parent shares per Tesla share; P = r * parent price; joint with the award
  collar            fixed value P0 if the ratio needed lies in [r_lo, r_hi], else the bound ratio

Everything here is pre-tax and holds total equity value V of the combined company's share base
fixed (restricted SpaceX shares included by default; see _spacex_base). Nothing is a forecast: V, the
ratio and the last close are free parameters.

The offset ("o", $334.09 per vested share) is either paid in cash by the holder ("cash"), settled
by withholding shares worth o each at the value per share ("shares"), or not applied ("none").
"cash" and "shares" give the same values; both are carried so that tests can check that.

R9-RPC (release-preparation candidate, 20 Nov 2026) corrections, required by the R9 final referee
patch (reviews/R9_final_referee_patch_instruction.md, item 1); no value for a valid input changes
(verification/r9_rpc_differential_check.py compares this module with the R9 version exactly):
  - tranche_incidence() no longer computes a thirteenth tranche. Where all twelve tranches are
    already reached it raises ValueError; where no count is consistent it raises ValueError
    instead of silently using a count of 0. It also takes the last close and earlier achievement.
  - Tranche counts are validated: n and `achieved` must be integers from 0 to 12, and a threshold
    index k an integer from 1 to 12, in fixed_ratio_state, count_reached, _offset_cash,
    no_consistent_band, incidence_at_threshold and step_and_interval. Before, k = 0 silently
    read the twelfth threshold through THRESHOLDS[-1], and n = 13 or n = -1 gave a state the
    award does not have.
"""
from fractions import Fraction as F
import itertools
import operator

# ---- inputs, from the sources (verification log S29, S31); typed here again, not imported --------
N_T = 3_952_648_559                      # Tesla shares outstanding, 30 Sept 2026 (proxy)
MUSK_TRUST = 413_152_109
MUSK_2018 = 286_428_773
AWARD = 423_743_904
TRANCHE = 35_311_992
N_OUT_T = N_T - MUSK_TRUST - MUSK_2018 - AWARD
N_NONAWARD = N_T - AWARD
MILESTONES = [int(F(m) * 10**12) for m in ("2.0", "2.5", "3.0", "3.5", "4.0", "4.5", "5.0", "5.5", "6.0", "6.5", "7.5", "8.5")]
OFFSET = F("334.09")
S_A, S_B = 8_246_541_218, 5_334_522_491            # SpaceX shares, 15 Oct 2026 (10-Q cover)
M_A, M_B, M_B_RESTR = 849_494_440, 5_219_053_075, 1_302_072_285   # Mr. Musk (prospectus)
TESLA_IN_SPCX = 18_990_195                          # Class A, held by Tesla
S_EXT = S_A + S_B - TESLA_IN_SPCX                    # external SpaceX shares, restricted included
M_SPCX = M_A + M_B                                   # Mr. Musk's SpaceX shares, restricted included
OUT_SPCX = S_EXT - M_SPCX
SPCX_OPTIONS, SPCX_STRIKE = 350_000_000, F("8.3998")
THRESHOLDS = [F(k, N_T) for k in MILESTONES]
N_TRANCHES = len(MILESTONES)                        # 12 tranches of TRANCHE shares


def _count(n, name="n", lo=0, hi=N_TRANCHES):
    """R9-RPC guard. Return n as an int if it is an integer from lo to hi; otherwise raise
    ValueError. bool, float and Fraction values are rejected even when integral in value."""
    if isinstance(n, bool):
        raise ValueError(f"{name} must be an integer from {lo} to {hi}, got {n!r}")
    try:
        n = operator.index(n)
    except TypeError:
        raise ValueError(f"{name} must be an integer from {lo} to {hi}, got {n!r}") from None
    if not lo <= n <= hi:
        raise ValueError(f"{name} must be an integer from {lo} to {hi}, got {n}")
    return n


def ratio_from_lambda(lam):
    """The baseline parameter lambda of the note fixes the ratio: lam = r*N_nonaward/(S_EXT + r*N_nonaward)."""
    lam = F(lam)
    return lam * S_EXT / ((1 - lam) * N_NONAWARD)


def count_reached(value_per_share, last_close=F(0), achieved=0):
    """Contract price test (Section IV): milestones met on max(last close, value per share)."""
    achieved = _count(achieved, "achieved")
    m = max(F(value_per_share), F(last_close)) * N_T
    return max(achieved, sum(1 for k in MILESTONES if m >= k))


# ---- the fixed-ratio share exchange ----------------------------------------------------------------
def _spacex_base(restricted="shares"):
    """SpaceX side of the parent's share base. restricted="shares": Mr. Musk's 1,302,072,285 unvested
    Class B shares are parent shares priced at the market price (the default, used by the note's
    ledger). restricted="claims": they are held outside the share base as claims of unchanged value,
    which is the treatment that reproduces the R9 referee's incidence figures. Returns
    (external SpaceX shares in the base, Mr. Musk's SpaceX shares in the base, outside SpaceX shares)."""
    if restricted == "shares":
        return S_EXT, M_SPCX, OUT_SPCX
    if restricted == "claims":
        return S_EXT - M_B_RESTR, M_SPCX - M_B_RESTR, OUT_SPCX
    raise ValueError(restricted)


def fixed_ratio_state(r, V, n, offset="cash", restricted="shares"):
    """Parent share price and value per Tesla share if n tranches are earned and exchanged at ratio r,
    with total equity value V of the share base (excluding any offset cash, which is added when paid,
    and excluding restricted SpaceX shares when restricted="claims"). Returns a dict with the parent
    price p, the value per Tesla share P = r*p, share counts and the offset paid. n must be an
    integer from 0 to 12 (R9-RPC)."""
    n = _count(n)
    r, V = F(r), F(V)
    s_ext = _spacex_base(restricted)[0]
    earned = n * TRANCHE
    if offset == "cash":
        shares = s_ext + r * (N_NONAWARD + earned)
        cash = earned * OFFSET
        p = (V + cash) / shares
        withheld = F(0)
    elif offset == "shares":
        # withhold w Tesla shares so that w * P = earned * o, with P = r * p and p = V / (s_ext + r*(N_NONAWARD + earned - w))
        # => V*r*w = earned*o*(s_ext + r*(N_NONAWARD + earned - w)) => w = earned*o*(s_ext + r*(N_NONAWARD+earned)) / (r*(V + earned*o))
        base = s_ext + r * (N_NONAWARD + earned)
        withheld = (earned * OFFSET * base / (r * (V + earned * OFFSET))) if earned else F(0)
        shares = s_ext + r * (N_NONAWARD + earned - withheld)
        p = V / shares
        cash = F(0)
    elif offset == "none":
        shares = s_ext + r * (N_NONAWARD + earned)
        p = V / shares
        cash, withheld = F(0), F(0)
    else:
        raise ValueError(offset)
    return {"p": p, "P": r * p, "shares": shares, "earned": earned, "withheld": withheld, "cash": cash, "r": r, "V": V, "n": n,
            "restricted": restricted}


def consistent_counts(r, V, offset="cash", last_close=F(0), achieved=0, restricted="shares"):
    """All n in 0..12 such that the price test at the resulting value per share returns n.

    Proposition (at most one consistent count). Assume (a) the value V of the share base is fixed
    and does not depend on n, (b) the offset is paid in cash, settled by withholding shares at the
    value per share, or not applied, (c) the offset o is below the first threshold P_1, (d) the price
    test uses max(last close, P(n)) with the last close and earlier achievements given, and (e) the
    number of Tesla shares in the test is fixed. Write P(n) = A_n/B_n with A_n = V + n*s*o (or V) and
    B_n = s_ext/r + N_NONAWARD + n*s. Then P(n+1) = (A_n + s*o)/(B_n + s), a mediant of P(n) and o
    (of P(n) and 0 without the offset), so P(n+1) lies between o and P(n). If P(n) >= o then
    P(n+1) <= P(n). If P(n) < o then P(n) and P(n+1) are both below o < P_1, and the count is the
    same at both. Since the count is non-decreasing in its argument, f(n) = count(P(n)) is
    non-increasing in n in every case. A non-increasing f has at most one fixed point: f(a) = a and
    f(b) = b with a < b would give b = f(b) <= f(a) = a. A fixed point can fail to exist (see
    no_consistent_band). Withholding gives the same P(n) as cash settlement. The same argument
    holds with the restricted SpaceX shares outside the share base."""
    out = []
    for n in range(13):
        st = fixed_ratio_state(r, V, n, offset, restricted)
        if count_reached(st["P"], last_close, achieved) == n:
            out.append(n)
    return out


def no_consistent_band(r, k=1, offset="cash", restricted="shares"):
    """Range of combined value V in which neither k-1 nor k tranches is consistent at ratio r
    (no earlier achievement, last close below the threshold). Returns (V_low, V_high, width).
    The width is TRANCHE*(P_k - o) with the offset and TRANCHE*P_k without it, whatever r.

    This is a property of a simplified model in which the market value V is fixed and the value per
    share is computed simultaneously with the count. It does not mean that a transaction could not
    be completed: the Administrator certifies the count, the last close is observed before the
    effective time, and market prices would respond to the expected count. The model says only
    that no count is consistent with the price test under these assumptions in that range.
    k must be an integer from 1 to 12 (R9-RPC)."""
    k = _count(k, "k", 1)
    r = F(r)
    pk = THRESHOLDS[k - 1]
    s_ext = _spacex_base(restricted)[0]
    # n=k-1 inconsistent once P(k-1) >= pk; n=k consistent once P(k) >= pk. With withholding, the
    # value comparisons are the same as with cash settlement.
    lo = pk * (s_ext / r + N_NONAWARD + (k - 1) * TRANCHE) - _offset_cash(k - 1, offset)
    hi = pk * (s_ext / r + N_NONAWARD + k * TRANCHE) - _offset_cash(k, offset)
    return lo, hi, hi - lo


def _offset_cash(n, offset):
    n = _count(n)
    return n * TRANCHE * OFFSET if offset in ("cash", "shares") else F(0)


def wealth_by_class(r, V, n, offset="cash", restricted="shares"):
    """Market value held by each class at closing (pre-tax), parent shares priced at p. With
    restricted="claims", Mr. Musk's restricted SpaceX shares are outside the share base and their
    (unchanged) value is left out of his wealth. The offset cash is subtracted from his wealth and is
    part of V + cash. Sum over classes equals V."""
    st = fixed_ratio_state(r, V, n, offset, restricted)
    p, r = st["p"], st["r"]
    _, m_spcx, out_spcx = _spacex_base(restricted)
    exec_tesla_shares = MUSK_TRUST + MUSK_2018 + st["earned"] - st["withheld"]
    w = {
        "executive": p * (m_spcx + r * exec_tesla_shares) - st["cash"],
        "outside former Tesla": p * r * N_OUT_T,
        "outside SpaceX": p * out_spcx,
    }
    w["_total"] = sum(w.values())
    w["_V"] = st["V"]
    w["_P"] = st["P"]
    return w


def tranche_incidence(r, V, offset="cash", restricted="shares", last_close=F(0), achieved=0):
    """At ratio r and value V, the change in each class's wealth if one more tranche counts than the
    consistent count would give (compared at the same r and V). Returns the changes and the count.

    R9-RPC correction. The award has twelve tranches, so there is no further tranche once the
    consistent count is 12 (reached at closing, through the last close, or achieved earlier): the
    function raises ValueError instead of computing a thirteenth tranche. Where no count is
    consistent (the simplified-model range of no_consistent_band) it raises ValueError instead of
    silently using a count of 0; incidence_at_threshold() is the comparison defined there."""
    ns = consistent_counts(r, V, offset, last_close, achieved, restricted)
    if not ns:
        raise ValueError("no tranche count is consistent with the price test at this ratio and value "
                         "(see no_consistent_band); use incidence_at_threshold() for the comparison there")
    n = ns[0]
    if n >= N_TRANCHES:
        raise ValueError(f"all {N_TRANCHES} tranches are already reached: there is no further tranche")
    w0 = wealth_by_class(r, V, n, offset, restricted)
    w1 = wealth_by_class(r, V, n + 1, offset, restricted)
    return {k: w1[k] - w0[k] for k in ("executive", "outside former Tesla", "outside SpaceX")}, n


def incidence_at_threshold(lam, k=1, offset="cash", restricted="shares"):
    """The R9 referee's comparison: at the ratio implied by lam, take the lowest V at which k tranches
    are consistent (value per share exactly at the k-th threshold), and compare the class wealths
    with k-1 tranches at the same r and V. This compares counterfactual award outcomes at a fixed
    combined value; it is not a forecast, and the k-1 state is not consistent at that V.
    k must be an integer from 1 to 12 (R9-RPC)."""
    k = _count(k, "k", 1)
    r = ratio_from_lambda(lam)
    pk = THRESHOLDS[k - 1]
    s_ext = _spacex_base(restricted)[0]
    V = pk * (s_ext / r + N_NONAWARD + k * TRANCHE) - _offset_cash(k, offset)
    wk = wealth_by_class(r, V, k, offset, restricted)
    wkm = wealth_by_class(r, V, k - 1, offset, restricted)
    d = {c: wk[c] - wkm[c] for c in ("executive", "outside former Tesla", "outside SpaceX")}
    return {"r": r, "V": V, "P_k": wk["_P"], "P_k_minus_1": wkm["_P"], "delta": d,
            "consistent_at_V": consistent_counts(r, V, offset, restricted=restricted)}


# ---- the other structures -------------------------------------------------------------------------
def fixed_cash(P, last_close=F(0), achieved=0):
    """Cash consideration P per Tesla share: the count is a function of P alone (unique)."""
    return {"n": count_reached(P, last_close, achieved), "unique": True}


def fixed_value_stock(P, V_parent_pre, parent_shares_pre, last_close=F(0), achieved=0):
    """Parent shares worth P per Tesla share at closing; the number of parent shares issued floats so
    that each Tesla share receives P. The count depends on P alone (unique); the parent's
    pre-existing holders bear the dilution. V_parent_pre and parent_shares_pre describe the parent
    before issuance and are free parameters."""
    n = count_reached(P, last_close, achieved)
    tesla_exchanged = N_NONAWARD + n * TRANCHE
    p = F(V_parent_pre) / parent_shares_pre                 # parent price unchanged if P is a fair value
    issued = tesla_exchanged * F(P) / p
    return {"n": n, "unique": True, "parent_shares_issued": issued}


def collar(P0, r_lo, r_hi, V, offset="cash", last_close=F(0), restricted="shares"):
    """Fixed value P0 per Tesla share while the ratio needed lies inside [r_lo, r_hi]; otherwise the
    nearest bound ratio is fixed and the fixed-ratio analysis applies. Returns the regime, the ratio
    used and the consistent counts.

    Convention: at a fixed count n, the value per Tesla share P(r) = r(V + cash)/(s_ext + r M) rises
    strictly in r toward (V + cash)/M, where M = N_NONAWARD + n*TRANCHE. The ratio needed for P0 is
    r* = P0*s_ext/(V + cash - P0*M) when that denominator is positive. A nonpositive denominator
    means that no finite ratio delivers P0: the target is unattainably high, it lies above every
    ratio in the collar, and the upper bound r_hi is fixed (R9 correction; the first R9 draft fixed
    r_lo in that case)."""
    P0, r_lo, r_hi = F(P0), F(r_lo), F(r_hi)
    if not (0 < r_lo <= r_hi):
        raise ValueError("collar bounds must satisfy 0 < r_lo <= r_hi")
    s_ext = _spacex_base(restricted)[0]
    n_fixed_value = count_reached(P0, last_close)
    cash = _offset_cash(n_fixed_value, offset)
    denom = F(V) + cash - P0 * (N_NONAWARD + n_fixed_value * TRANCHE)
    r_needed = P0 * s_ext / denom if denom > 0 else None
    if r_needed is not None and r_lo <= r_needed <= r_hi:
        return {"regime": "inside collar (fixed value)", "r": r_needed, "r_needed": r_needed,
                "counts": [n_fixed_value], "unique": True}
    if r_needed is None:
        r, why = r_hi, "target unattainable at any ratio: upper bound"
    elif r_needed < r_lo:
        r, why = r_lo, "ratio needed below the collar: lower bound"
    else:
        r, why = r_hi, "ratio needed above the collar: upper bound"
    cs = consistent_counts(r, V, offset, last_close, restricted=restricted)
    return {"regime": "outside collar (fixed ratio)", "r": r, "r_needed": r_needed, "why": why,
            "counts": cs, "unique": len(cs) == 1}


def equivalent_value_bases(lam, k=1, offset="cash"):
    """The two treatments of Mr. Musk's restricted SpaceX shares compared on one total economic value.
    At the threshold state (k tranches, value per Tesla share exactly P_k) both treatments give the
    same parent price p_k = P_k / r. Valuing the restricted claim at X = M_B_RESTR * p_k there, the
    share-base value under "shares" equals the share-base value under "claims" plus X, and both
    totals are held fixed when the count changes. The treatments then differ only in whether the
    restricted claim is diluted with the other shares (shares) or keeps the value X (claims).
    Returns the quantities needed to check that."""
    a = incidence_at_threshold(lam, k, offset, "shares")
    b = incidence_at_threshold(lam, k, offset, "claims")
    r = a["r"]
    p_k = THRESHOLDS[k - 1] / r
    X = M_B_RESTR * p_k
    sa = fixed_ratio_state(r, a["V"], k - 1, offset, "shares")
    sb = fixed_ratio_state(r, b["V"], k - 1, offset, "claims")
    return {"V_shares": a["V"], "V_claims": b["V"], "X": X, "p_k": p_k,
            "p_shares_k_minus_1": sa["p"], "p_claims_k_minus_1": sb["p"],
            "restricted_value_shares_k_minus_1": M_B_RESTR * sa["p"],
            "delta_exec_shares": a["delta"]["executive"], "delta_exec_claims": b["delta"]["executive"]}


def tesla_as_issuer_shares(lam, award_continues=True):
    """If Tesla were the issuer and its holders kept a fraction lam of the non-award equity, Tesla's
    shares outstanding after issuing new shares to SpaceX holders (award shares included only if the
    award continues). Compare with the 6,000,000,000 shares of common stock the charter authorizes;
    shares reserved for plans and convertible instruments are not counted here."""
    lam = F(lam)
    new = N_NONAWARD * (1 - lam) / lam
    return N_T + new if award_continues else N_NONAWARD + new


# ---- sensitivities named by the R9 referee ----------------------------------------------------------
def stakes_spacex(restricted_as_shares=False, options_as_shares=False):
    """Mr. Musk's share of SpaceX equity held outside Tesla under three treatments of his contingent
    SpaceX claims. Options are counted as exercised for shares (strike ignored), an upper bound."""
    num = M_SPCX - M_B_RESTR
    den = S_EXT - M_B_RESTR
    if restricted_as_shares:
        num, den = num + M_B_RESTR, den + M_B_RESTR
    if options_as_shares:
        num, den = num + SPCX_OPTIONS, den + SPCX_OPTIONS
    return F(num, den)


def step_and_interval(d_S, offset=True, k=1):
    """Step and interval at a live threshold with the cost borne by SpaceX-side holders (the note's
    claims framework, P held as the realized value), for a given SpaceX-side stake d_S.
    k must be an integer from 1 to 12 (R9-RPC)."""
    k = _count(k, "k", 1)
    d_T = F(MUSK_TRUST + MUSK_2018, N_NONAWARD)
    pk = THRESHOLDS[k - 1]
    o = OFFSET if offset else F(0)
    J = (1 - d_S) * TRANCHE * (pk - o)
    m = -(d_S - d_T) + (1 - d_S) * (k - 1) * F(TRANCHE, N_NONAWARD)
    return J, J / (N_NONAWARD * -m)


if __name__ == "__main__":
    for restricted in ("shares", "claims"):
        print(f"Mr. Musk's restricted SpaceX shares treated as {restricted}:")
        for lam in (F(2, 10), F(4, 10), F(6, 10)):
            x = incidence_at_threshold(lam, restricted=restricted)
            lo, hi, wdt = no_consistent_band(x["r"], restricted=restricted)
            print(f"  lam {float(lam):.0%}: r {float(x['r']):.4f}; exec +{float(x['delta']['executive'])/1e9:.2f} bn; "
                  f"outside Tesla {float(x['delta']['outside former Tesla'])/1e9:+.2f} bn; outside SpaceX "
                  f"{float(x['delta']['outside SpaceX'])/1e9:+.2f} bn; P(k-1) {float(x['P_k_minus_1']):.2f}; band width {float(wdt)/1e9:.2f} bn")
