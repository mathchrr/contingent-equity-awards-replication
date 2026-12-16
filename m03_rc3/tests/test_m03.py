#!/usr/bin/env python3
"""Tests for the M-03 narrow note (m03/models/m03_core.py).

Groups:
  R  reproduction of the R9-RPC2 figures the narrow note keeps (no figure may change);
  X  agreement between m03_core and the R9-RPC2 model it imports;
  P  the propositions, by brute force over a grid that includes non-live thresholds;
  S  symbolic checks with sympy (slope, step, band, mediant, mapping to Sundaresan and Wang);
  C  the valuation-convention sensitivity;
  V  input validation.
Run: .venv/Scripts/python.exe -B -m unittest m03_rc3/tests/test_m03.py -v   (from Project_M)
"""
from fractions import Fraction as F
import os
import random
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "m03_rc3", "models"))
sys.path.insert(0, ROOT)

import m03_core as m  # noqa: E402
from models import exchange_consideration as ec  # noqa: E402

LAMS = (F(2, 10), F(4, 10), F(6, 10))


def r2(x):
    return round(float(x), 2)


class R_Reproduction(unittest.TestCase):
    def test_R1_slopes_n0_to_n12(self):
        dS = m.d_S()
        self.assertEqual(round(float(m.slope(0, dS)) * 100, 2), -19.05)
        self.assertEqual(round(float(m.slope(11, dS)) * 100, 2), -12.33)
        self.assertEqual(round(float(m.slope(12, dS)) * 100, 1), -11.7)
        self.assertEqual(round(float(m.slope(0, m.d_S("restricted_shares"))) * 100, 1), -24.9)

    def test_R2_threshold_table_matches_r9_rpc2_generated_rows(self):
        path = os.path.join(ROOT, "manuscript", "shared", "threshold_rows.tex")
        with open(path, encoding="utf-8") as fh:
            rows = [ln for ln in fh.read().splitlines() if re.match(r"^\d+ &", ln)]
        self.assertEqual(len(rows), 12)
        dS = m.d_S()
        for ln in rows:
            c = [x.strip() for x in ln.rstrip("\\").split("&")]
            k = int(c[0])
            self.assertEqual(f"{float(m.THRESHOLDS[k - 1]):.2f}", c[2])
            self.assertEqual(f"{float(m.slope(k - 1, dS)) * 100:.2f}", c[3])
            self.assertEqual(f"{float(m.step(k, dS)) / 1e9:.2f}", c[4])
            self.assertEqual(f"{float(m.crossing_interval(k, dS)):.2f}", c[5])
            self.assertEqual(f"{float(m.step(k, dS, offset=False)) / 1e9:.2f}", c[6])
            self.assertEqual(f"{float(m.crossing_interval(k, dS, offset=False)):.2f}", c[7])

    def test_R3_step_and_interval_under_three_d_S_conventions(self):
        got = [(r2(m.step(1, m.d_S(c)) / 10**9), r2(m.crossing_interval(1, m.d_S(c))))
               for c in ("claims", "restricted_shares", "options_too")]
        self.assertEqual(got, [(3.71, 5.52), (3.35, 3.81), (3.27, 3.52)])
        self.assertEqual((r2(m.step(1, m.d_S(), offset=False) / 10**9),
                          r2(m.crossing_interval(1, m.d_S(), offset=False))), (10.92, 16.24))

    def test_R4_interval_as_share_of_threshold(self):
        dS = m.d_S()
        w = [m.crossing_interval(k, dS) / m.THRESHOLDS[k - 1] for k in range(1, 13)]
        self.assertEqual((round(float(min(w)) * 100, 2), round(float(max(w)) * 100, 2)), (1.09, 4.19))
        w0 = [m.crossing_interval(k, dS, offset=False) / m.THRESHOLDS[k - 1] for k in range(1, 13)]
        self.assertEqual((round(float(min(w0)) * 100, 1), round(float(max(w0)) * 100, 1)), (3.2, 5.0))

    def test_R5_band_width_and_lambda_40_ranges(self):
        r = ec.ratio_from_lambda(F(4, 10))
        lo, hi = m.band(1, r)
        self.assertEqual(r2((hi - lo) / 10**9), 6.07)
        lo0, hi0 = m.band(1, r, offset="none")
        self.assertEqual(r2((hi0 - lo0) / 10**9), 17.87)
        self.assertEqual((round(float(lo) / 1e12, 4), round(float(hi) / 1e12, 4)), (4.4640, 4.4700))
        lo2, _ = m.band(2, r)
        self.assertEqual((round(float(hi) / 1e12, 4), round(float(lo2) / 1e12, 4)), (4.4700, 5.5905))
        _, hi0_1 = m.band(1, r, offset="none")
        lo0_2, _ = m.band(2, r, offset="none")
        self.assertEqual((r2(hi0_1 / 10**12), r2(lo0_2 / 10**12)), (4.48, 5.60))

    def test_R6_incidence_ranges(self):
        for restricted, exp_exec, exp_out in (("shares", (3.66, 4.26), (-2.92, -0.97)),
                                             ("claims", (3.96, 4.43), (-3.04, -1.05))):
            d = [ec.incidence_at_threshold(lam, restricted=restricted)["delta"] for lam in LAMS]
            ex = [r2(x["executive"] / 10**9) for x in d]
            ot = [r2(x["outside former Tesla"] / 10**9) for x in d]
            self.assertEqual((min(ex), max(ex)), exp_exec)
            self.assertEqual((min(ot), max(ot)), exp_out)

    def test_R7_turning_point(self):
        self.assertEqual(round(float(m.n_star(m.d_S())), 2), 31.15)
        dS, dT = m.d_S(), m.D_T
        first_positive = next(n for n in range(200) if -(dS - dT) + (1 - dS) * n * F(m.S, m.N_F) > 0)
        self.assertEqual(first_positive, 32)

    def test_R8_constants(self):
        self.assertEqual((m.S, m.O, m.N_T, m.N_F), (35_311_992, F("334.09"), 3_952_648_559, 3_528_904_655))
        self.assertEqual(f"{float(m.THRESHOLDS[0]):.2f}", "505.99")
        self.assertEqual(f"{float(m.THRESHOLDS[11]):.2f}", "2150.46")
        self.assertEqual(f"{float(F(2 * 10**12, m.N_F)):.2f}", "566.75")
        self.assertEqual(round(float(m.D_T) * 100, 2), 19.82)
        self.assertEqual(round(float(m.d_S()) * 100, 2), 38.88)
        self.assertEqual(round(float(m.d_S("restricted_shares")) * 100, 2), 44.75)


class X_Agreement(unittest.TestCase):
    def test_X1_P_of_n_matches_r9_model_for_all_settlements(self):
        for lam in LAMS:
            r = ec.ratio_from_lambda(lam)
            for V in (F(3 * 10**12), F("4.4675e12"), F(9 * 10**12)):
                for restricted in ("shares", "claims"):
                    for n in range(13):
                        for off in ("cash", "shares", "none"):
                            self.assertEqual(m.P_of_n(r, V, n, off, restricted),
                                             ec.fixed_ratio_state(r, V, n, off, restricted)["P"])
                        self.assertEqual(m.P_of_n(r, V, n, "cash", restricted), m.P_of_n(r, V, n, "shares", restricted))

    def test_X2_band_matches_r9_model(self):
        for lam in LAMS:
            r = ec.ratio_from_lambda(lam)
            for k in range(1, 13):
                for off in ("cash", "none"):
                    for restricted in ("shares", "claims"):
                        lo, hi, w = ec.no_consistent_band(r, k, off, restricted)
                        self.assertEqual(m.band(k, r, off, restricted), (lo, hi))

    def test_X3_consistent_counts_match_r9_model(self):
        r = ec.ratio_from_lambda(F(4, 10))
        for V in [F(x) * 10**11 for x in range(20, 200, 7)]:
            for c in (F(0), F(600), F(2200)):
                for a in (0, 2):
                    self.assertEqual(m.consistent_counts(r, V, last_close=c, achieved=a),
                                     ec.consistent_counts(r, V, last_close=c, achieved=a))


def _grid(seed=20261204, n_random=60):
    rng = random.Random(seed)
    P = m.THRESHOLDS
    closes = [F(0), P[0] - 1, P[0], P[0] + 1, (P[2] + P[3]) / 2, P[11], P[11] + 1]
    for lam in (F(5, 100), F(2, 10), F(4, 10), F(6, 10), F(95, 100)):
        r = ec.ratio_from_lambda(lam)
        for off in ("cash", "shares", "none"):
            for restricted in ("shares", "claims"):
                for c in closes:
                    for a in (0, 1, 3, 12):
                        Vs = []
                        for k in range(1, 13):
                            o = m.O if off != "none" else 0
                            lo = P[k - 1] * m.B_n(r, k - 1, restricted) - (k - 1) * m.S * o
                            hi = P[k - 1] * m.B_n(r, k, restricted) - k * m.S * o
                            Vs += [lo - 1, lo, (lo + hi) / 2, hi - F(1, 10**6), hi]
                        Vs += [F(rng.randint(10**11, 6 * 10**13)) for _ in range(n_random // 10)]
                        yield r, off, restricted, c, a, Vs


class P_Propositions(unittest.TestCase):
    def test_P1_slope_negative_for_every_count_and_convention(self):
        for conv in ("claims", "restricted_shares", "options_too"):
            dS = m.d_S(conv)
            ms = [m.slope(n, dS) for n in range(13)]
            self.assertTrue(all(x < 0 for x in ms))
            self.assertTrue(all(ms[i + 1] > ms[i] for i in range(12)))
            self.assertGreater(m.n_star(dS), 12)

    def test_P2_step_and_interval_vanish_off_live_thresholds(self):
        dS = m.d_S()
        for k in range(1, 13):
            pk = m.THRESHOLDS[k - 1]
            self.assertEqual(m.step(k, dS, last_close=pk), 0)
            self.assertEqual(m.crossing_interval(k, dS, last_close=pk + 1), 0)
            self.assertEqual(m.step(k, dS, achieved=k), 0)
            self.assertGreater(m.step(k, dS, last_close=pk - F(1, 100), achieved=k - 1), 0)

    def test_P2_payoff_gap_changes_sign_at_the_interval(self):
        for conv in ("claims", "restricted_shares", "options_too"):
            dS = m.d_S(conv)
            for k in range(1, 13):
                for off in (True, False):
                    w = m.crossing_interval(k, dS, off)
                    pk = m.THRESHOLDS[k - 1]
                    self.assertEqual(m.payoff_gap(pk - w, k, dS, off), 0)
                    self.assertGreater(m.payoff_gap(pk - w / 2, k, dS, off), 0)
                    floor = m.THRESHOLDS[k - 2] if k > 1 else F(0)
                    self.assertGreater(pk - w, floor)  # the interval lies inside the region where k-1 tranches count
                    self.assertLess(m.payoff_gap((pk - w + floor) / 2, k, dS, off), 0)

    def test_P3_mediant_and_monotone_count_map_and_at_most_one_count(self):
        checked = 0
        for r, off, restricted, c, a, Vs in _grid():
            o = m.O if off != "none" else F(0)
            for V in Vs:
                Ps = [m.P_of_n(r, V, n, off, restricted) for n in range(13)]
                for n in range(12):
                    lo, hi = min(Ps[n], o), max(Ps[n], o)
                    self.assertTrue(lo <= Ps[n + 1] <= hi)
                f = [m.count_at(p, c, a) for p in Ps]
                self.assertTrue(all(f[i + 1] <= f[i] for i in range(12)))
                self.assertLessEqual(sum(1 for n in range(13) if f[n] == n), 1)
                checked += 1
        self.assertGreater(checked, 50_000)

    def test_P4_no_count_iff_V_in_a_live_band(self):
        checked = empty = 0
        for r, off, restricted, c, a, Vs in _grid(seed=7):
            bands = m.no_count_set(r, off, restricted, c, a)
            for (_, lo1, hi1), (_, lo2, hi2) in zip(bands, bands[1:]):
                self.assertLess(hi1, lo2)  # disjoint and ordered
            for V in Vs:
                none = not m.consistent_counts(r, V, off, restricted, c, a)
                in_band = any(lo <= V < hi for _, lo, hi in bands)
                self.assertEqual(none, in_band, (float(V), off, restricted, float(c), a))
                checked += 1
                empty += none
        self.assertGreater(checked, 50_000)
        self.assertGreater(empty, 1_000)

    def test_P4_band_width_is_independent_of_ratio_and_base(self):
        for k in range(1, 13):
            widths = {m.band(k, ec.ratio_from_lambda(lam), off, restricted)[1] - m.band(k, ec.ratio_from_lambda(lam), off, restricted)[0]
                      for lam in (F(1, 10), F(5, 10), F(9, 10)) for off in ("cash",) for restricted in ("shares", "claims")}
            self.assertEqual(widths, {m.S * (m.THRESHOLDS[k - 1] - m.O)})

    def test_P4_non_live_thresholds_have_no_band(self):
        r = ec.ratio_from_lambda(F(4, 10))
        self.assertIsNone(m.band(1, r, last_close=m.THRESHOLDS[0]))
        self.assertIsNone(m.band(1, r, achieved=1))
        self.assertEqual([k for k, _, _ in m.no_count_set(r, last_close=m.THRESHOLDS[0] + 1)], list(range(2, 13)))
        self.assertEqual([k for k, _, _ in m.no_count_set(r, achieved=3)], list(range(4, 13)))
        self.assertEqual(m.no_count_set(r, last_close=m.THRESHOLDS[11]), [])


class S_Symbolic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sympy as sp
        cls.sp = sp

    def test_S1_slope_and_step_from_the_change_in_control_column(self):
        sp = self.sp
        P, o, s, n, uT, dS, Nu, N18, Vu, W1, CS, VS, C18_0, C25_0, dB, Pk = sp.symbols(
            "P o s n u_T d_S N_u N_18 V_u W_1 C_S V_S C18_0 C25_0 dB P_k", real=True)
        R = W1 - Nu * P - CS - VS
        W = (uT * (Nu * P - Vu) + dS * (R - N18 * P - n * s * (P - o)) + (N18 * P - C18_0)
             + (n * s * (P - o) - C25_0) + dB)
        NF = Nu + N18
        dT = (uT * Nu + N18) / NF
        m_n = -(dS - dT) + (1 - dS) * n * s / NF
        self.assertEqual(sp.simplify(sp.diff(W, P) / NF - m_n), 0)
        J = sp.simplify(W.subs({n: n + 1, P: Pk}) - W.subs({P: Pk}))
        self.assertEqual(sp.simplify(J - (1 - dS) * s * (Pk - o)), 0)

    def test_S2_band_width_and_mediant(self):
        sp = self.sp
        V, r, Sx, N, s, o, Pk, k = sp.symbols("V r S N s o P_k k", positive=True)
        A = lambda j: V + j * s * o  # noqa: E731
        B = lambda j: Sx / r + N + j * s  # noqa: E731
        Pn = lambda j: A(j) / B(j)  # noqa: E731
        lo = sp.solve(sp.Eq(Pn(k - 1), Pk), V)[0]
        hi = sp.solve(sp.Eq(Pn(k), Pk), V)[0]
        self.assertEqual(sp.simplify(hi - lo - s * (Pk - o)), 0)
        self.assertEqual(sp.simplify((Pn(k + 1) - o) - B(k) / (B(k) + s) * (Pn(k) - o)), 0)

    def test_S3_mapping_to_sundaresan_wang_section_IA(self):
        sp = self.sp
        A, s, o, Pk, Bk = sp.symbols("A_km1 s o P_k B_km1", positive=True)
        # SW (1)-(2): S_u = (A-B-C)/n, S_c = (A-B)/(n+m); map n->B_{k-1}, m->s, C->s*o, A-B-C->A_{k-1}
        Cbar, n, m_ = s * o, Bk, s
        Su = A / n
        Sc = (A + Cbar) / (n + m_)
        self.assertEqual(sp.simplify(Su - A / Bk), 0)
        self.assertEqual(sp.simplify(Sc - (A + s * o) / (Bk + s)), 0)
        K = Pk * n  # trigger on n*S, as in SW
        # gap between the two conversion boundaries in asset terms: SW width |C - mK/n|
        u_edge = sp.solve(sp.Eq(n * Su, K), A)[0]
        c_edge = sp.solve(sp.Eq(n * Sc, K), A)[0]
        self.assertEqual(sp.simplify(c_edge - u_edge - (m_ * K / n - Cbar)), 0)
        self.assertEqual(sp.simplify((m_ * K / n - Cbar) - s * (Pk - o)), 0)

    def test_S4_reversed_trigger_swaps_the_taxonomy_numerically(self):
        # SW's own example (May 2013 manuscript, Section I.A): n=1, B=90, C=10, K=5.
        self.assertEqual(m.sw_section_IA(106 - 90, 10, 1, 3, 5, "lower"), ["u", "c"])   # m=3: two equilibria
        self.assertEqual(m.sw_section_IA(104 - 90, 10, 1, 1, 5, "lower"), [])           # m=1: none
        # with the trigger reversed the same parameters swap: m=3 (mK/n > C) gives none somewhere,
        # m=1 (mK/n < C) gives two somewhere
        grid = [F(x, 4) for x in range(0, 200)]
        self.assertTrue(any(m.sw_section_IA(a, 10, 1, 3, 5, "upper") == [] for a in grid))
        self.assertFalse(any(len(m.sw_section_IA(a, 10, 1, 3, 5, "upper")) == 2 for a in grid))
        self.assertTrue(any(len(m.sw_section_IA(a, 10, 1, 1, 5, "upper")) == 2 for a in grid))
        self.assertFalse(any(m.sw_section_IA(a, 10, 1, 1, 5, "upper") == [] for a in grid))

    def test_S5_mapped_award_states_equal_sw_upper_trigger_states(self):
        for lam in LAMS:
            r = ec.ratio_from_lambda(lam)
            for k in (1, 2, 7, 12):
                lo, hi = m.band(k, r)
                for V in (lo - 10**6, lo, (lo + hi) / 2, hi - 1, hi, hi + 10**9):
                    a = m.sw_map(k, r, V)
                    sw = m.sw_section_IA(a["A_minus_B"], a["Cbar"], a["n"], a["m"], a["K"], "upper")
                    own = []
                    if m.P_of_n(r, V, k - 1) < m.THRESHOLDS[k - 1]:
                        own.append("u")
                    if m.P_of_n(r, V, k) >= m.THRESHOLDS[k - 1]:
                        own.append("c")
                    self.assertEqual(sw, own)
                    self.assertEqual(sw == [], lo <= V < hi)


class C_Conventions(unittest.TestCase):
    def test_C1_pre_count_price_always_gives_exactly_one_count(self):
        r = ec.ratio_from_lambda(F(4, 10))
        for p in [F(x) for x in range(50, 1200, 13)]:
            for c in (F(0), F(510), F(2200)):
                for a in (0, 1, 12):
                    for conv in ("pre_count_price", "window_before_certification"):
                        out = m.count_under_convention(conv, r, F(4 * 10**12), parent_price=p, last_close=c, achieved=a)
                        self.assertEqual(len(out), 1)
                        self.assertEqual(out[0], m.count_at(r * p, c, a))

    def test_C2_administrator_is_outside_the_model(self):
        with self.assertRaises(m.OutsideModel):
            m.count_under_convention("administrator", F(1), F(1))

    def test_C3_rows_at_lower_band_edge(self):
        for lam in LAMS:
            row = m.convention_rows(lam)
            self.assertEqual(row["realised_counts_at_V_lo"], [])
            self.assertEqual(row["pre_count_counts_at_V_lo"], [1])
            self.assertEqual(row["P_k_minus_1_at_V_lo"], m.THRESHOLDS[0])
            B1 = m.B_n(row["r"], 1)
            self.assertEqual(row["shortfall_after_count"], m.S * (m.THRESHOLDS[0] - m.O) / B1)
            self.assertEqual(r2(row["width"] / 10**9), 6.07)
        self.assertEqual([round(float(m.convention_rows(l)["width_share_of_V"]) * 100, 3) for l in LAMS],
                         [0.068, 0.136, 0.204])

    def test_C4_realised_convention_is_unique_or_empty(self):
        r = ec.ratio_from_lambda(F(2, 10))
        for V in [F(x) * 10**11 for x in range(5, 600, 3)]:
            self.assertLessEqual(len(m.count_under_convention("realised", r, V)), 1)


class V_Validation(unittest.TestCase):
    def test_V1_bad_indices(self):
        for bad in (0, 13, -1, 1.0, True, "1"):
            with self.assertRaises(ValueError):
                m.band(bad, F(1))
        for bad in (-1, 13, 2.0, False):
            with self.assertRaises(ValueError):
                m.slope(bad, m.d_S())
        with self.assertRaises(ValueError):
            m.d_S("other")
        with self.assertRaises(ValueError):
            m.P_of_n(F(1), F(1), 0, "other")
        with self.assertRaises(ValueError):
            m.count_under_convention("pre_count_price", F(1), F(1))
        with self.assertRaises(ValueError):
            m.count_under_convention("signing", F(1), F(1))


if __name__ == "__main__":
    unittest.main()
