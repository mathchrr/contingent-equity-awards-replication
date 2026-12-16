#!/usr/bin/env python3
"""M-03-RC2 tests: eligibility of tranches 11 and 12 (CEO Succession Framework) and the HJL identity remark.

Groups:
  B  baseline (k_e = 12, Assumption 1(vii)): the eligibility module returns exactly what m03_core returns;
  K  the k = 11 and k = 12 cases, baseline and sensitivity, one by one;
  E  the ten-tranche sensitivity (k_e = 10), and the capped results for every k_e in 0..12, by brute force;
  G  the generated RC2 numbers and rows against an independent recomputation and against M-03-RC1;
  L  the identity of the remark after Proposition 1 (Harford, Jenter and Li, eq. (2b), with award shares counted);
  V  input validation.
Run from Project_M: .venv/Scripts/python.exe -B -m unittest m03_rc3/tests/test_m03_rc2_eligibility.py -v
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
import m03_eligibility as e  # noqa: E402
from models import exchange_consideration as ec  # noqa: E402

P = m.THRESHOLDS
CLOSES = [F(0), P[0] - 1, P[0], P[0] + 1, (P[2] + P[3]) / 2, P[9] - 1, P[9], P[9] + 1, P[10] - 1, P[10], P[10] + 1,
          P[11], P[11] + 1]
ACHIEVED = (0, 1, 3, 9, 10, 11, 12)


def grid(seed, lams=(F(5, 100), F(2, 10), F(4, 10), F(6, 10), F(95, 100)), closes=CLOSES, achieved=ACHIEVED, n_random=6):
    """Band edges +-, midpoints and random V for every threshold, all settlements and restricted-share treatments."""
    rng = random.Random(seed)
    for lam in lams:
        r = ec.ratio_from_lambda(lam)
        for off in ("cash", "shares", "none"):
            for restricted in ("shares", "claims"):
                Vs = []
                for k in range(1, 13):
                    o = m.O if off != "none" else 0
                    lo = P[k - 1] * m.B_n(r, k - 1, restricted) - (k - 1) * m.S * o
                    hi = P[k - 1] * m.B_n(r, k, restricted) - k * m.S * o
                    Vs += [lo - 1, lo, (lo + hi) / 2, hi - F(1, 10**6), hi]
                Vs += [F(rng.randint(10**11, 6 * 10**13)) for _ in range(n_random)]
                for c in closes:
                    for a in achieved:
                        yield r, off, restricted, c, a, Vs


class B_BaselineIdenticalToRC1(unittest.TestCase):
    def test_B1_counts_bands_and_consistent_counts_equal_m03_core(self):
        n = 0
        for r, off, restricted, c, a, Vs in grid(seed=1, closes=CLOSES[::3], achieved=(0, 3, 11)):
            self.assertEqual(e.no_count_set(r, off, restricted, c, a), m.no_count_set(r, off, restricted, c, a))
            for V in Vs:
                self.assertEqual(e.consistent_counts(r, V, off, restricted, c, a),
                                 m.consistent_counts(r, V, off, restricted, c, a))
                for k in range(13):
                    x = m.P_of_n(r, V, k, off, restricted)
                    self.assertEqual(e.count_at(x, c, a), m.count_at(x, c, a))
                n += 1
        self.assertGreater(n, 10_000)

    def test_B2_step_interval_live_equal_m03_core(self):
        for conv in ("claims", "restricted_shares", "options_too"):
            dS = m.d_S(conv)
            for k in range(1, 13):
                for c in CLOSES:
                    for a in ACHIEVED:
                        for off in (True, False):
                            self.assertEqual(e.is_live(k, c, a), m.is_live(k, c, a))
                            self.assertEqual(e.step(k, dS, off, c, a), m.step(k, dS, off, c, a))
                            self.assertEqual(e.crossing_interval(k, dS, off, c, a), m.crossing_interval(k, dS, off, c, a))


class K_Tranches11And12(unittest.TestCase):
    def test_K1_baseline_k11_k12_live_step_interval_band(self):
        dS = m.d_S()
        r = ec.ratio_from_lambda(F(4, 10))
        for k, w in ((11, "73.91"), (12, "90.13")):
            self.assertTrue(e.eligible(k))
            self.assertTrue(e.is_live(k))
            self.assertEqual(e.step(k, dS), (1 - dS) * m.S * (P[k - 1] - m.O))
            self.assertEqual(f"{float(e.crossing_interval(k, dS)):.2f}", w)
            lo, hi = e.band(k, r)
            self.assertEqual(hi - lo, m.S * (P[k - 1] - m.O))
            self.assertEqual(e.count_at(P[k - 1]), k)
            self.assertEqual(e.count_at(P[k - 1] - F(1, 100)), k - 1)

    def test_K2_sensitivity_k11_k12_inoperative(self):
        dS = m.d_S()
        r = ec.ratio_from_lambda(F(4, 10))
        for k in (11, 12):
            self.assertFalse(e.eligible(k, e.K_SENS))
            for c in CLOSES:
                for a in ACHIEVED:
                    self.assertFalse(e.is_live(k, c, a, e.K_SENS))
                    self.assertFalse(e.is_counted_whatever_P(k, c, a, e.K_SENS))
                    for off in (True, False):
                        self.assertEqual(e.step(k, dS, off, c, a, e.K_SENS), 0)
                        self.assertEqual(e.crossing_interval(k, dS, off, c, a, e.K_SENS), 0)
                    self.assertIsNone(e.band(k, r, last_close=c, achieved=a, k_e=e.K_SENS))
            # no discontinuity at P_k: the count is 10 on both sides
            self.assertEqual(e.count_at(P[k - 1] - F(1, 100), k_e=e.K_SENS), 10)
            self.assertEqual(e.count_at(P[k - 1], k_e=e.K_SENS), 10)

    def test_K3_last_close_or_earlier_achievement_above_P11(self):
        # baseline: a last close at P_11 or P_12, or a = 11 or 12, counts those thresholds whatever the value
        for c, a, want in ((P[10], 0, 11), (P[11], 0, 12), (F(0), 11, 11), (F(0), 12, 12)):
            for x in (F(0), P[0], P[9], P[11] + 1):
                self.assertGreaterEqual(e.count_at(x, c, a), want)
                self.assertEqual(e.count_at(x, c, a, e.K_SENS), 10)
        self.assertTrue(e.is_counted_whatever_P(11, P[10], 0))
        self.assertFalse(e.is_counted_whatever_P(11, P[10], 0, e.K_SENS))

    def test_K4_slope_above_P10_is_m10_under_the_sensitivity(self):
        for conv in ("claims", "restricted_shares", "options_too"):
            dS = m.d_S(conv)
            for x in (P[9], (P[9] + P[10]) / 2, P[10], P[11], 10 * P[11]):
                self.assertEqual(e.slope_at_value(x, dS, k_e=e.K_SENS), m.slope(10, dS))
                self.assertLess(e.slope_at_value(x, dS, k_e=e.K_SENS), 0)
            self.assertEqual(e.slope_at_value(P[11], dS), m.slope(12, dS))
        self.assertEqual(f"{float(m.slope(10, m.d_S())) * 100:.2f}", "-12.94")

    def test_K5_values_in_baseline_bands_11_12_have_count_10_under_the_sensitivity(self):
        for lam in (F(2, 10), F(4, 10), F(6, 10)):
            r = ec.ratio_from_lambda(lam)
            for k in (11, 12):
                lo, hi = m.band(k, r)
                for V in (lo, (lo + hi) / 2, hi - 1):
                    self.assertEqual(m.consistent_counts(r, V), [])
                    self.assertEqual(e.consistent_counts(r, V, k_e=e.K_SENS), [10])


class E_Sensitivity(unittest.TestCase):
    def test_E1_ten_tranche_brute_force_props_3_and_4(self):
        checked = empty = 0
        for r, off, restricted, c, a, Vs in grid(seed=20261205):
            bands = e.no_count_set(r, off, restricted, c, a, e.K_SENS)
            self.assertTrue(all(k <= 10 for k, _, _ in bands))
            self.assertEqual(bands, [b for b in m.no_count_set(r, off, restricted, c, a) if b[0] <= 10])
            for (_, lo1, hi1), (_, lo2, hi2) in zip(bands, bands[1:]):
                self.assertLess(hi1, lo2)
            for V in Vs:
                f = [e.count_map(r, V, n, off, restricted, c, a, e.K_SENS) for n in range(11)]
                self.assertTrue(all(0 <= x <= 10 for x in f))
                self.assertTrue(all(f[i + 1] <= f[i] for i in range(10)))           # Prop. 3: non-increasing
                cc = e.consistent_counts(r, V, off, restricted, c, a, e.K_SENS)
                self.assertLessEqual(len(cc), 1)                                     # at most one
                in_band = any(lo <= V < hi for _, lo, hi in bands)
                self.assertEqual(not cc, in_band, (float(V), off, restricted, float(c), a))  # Prop. 4
                checked += 1
                empty += not cc
        self.assertGreater(checked, 50_000)
        self.assertGreater(empty, 1_000)

    def test_E2_capped_results_for_every_k_e(self):
        checked = 0
        for k_e in range(0, 13):
            for r, off, restricted, c, a, Vs in grid(seed=k_e, lams=(F(2, 10), F(6, 10)), closes=CLOSES[::4], achieved=(0, 3, 11)):
                bands = e.no_count_set(r, off, restricted, c, a, k_e)
                for V in Vs:
                    cc = e.consistent_counts(r, V, off, restricted, c, a, k_e)
                    self.assertLessEqual(len(cc), 1)
                    self.assertTrue(all(n <= k_e for n in cc))
                    self.assertEqual(not cc, any(lo <= V < hi for _, lo, hi in bands))
                    checked += 1
        self.assertGreater(checked, 20_000)

    def test_E3_at_or_above_the_top_of_band_10_the_count_is_10(self):
        for lam in (F(5, 100), F(4, 10), F(95, 100)):
            r = ec.ratio_from_lambda(lam)
            for off in ("cash", "none"):
                for restricted in ("shares", "claims"):
                    o = m.O if off != "none" else 0
                    hi10 = P[9] * m.B_n(r, 10, restricted) - 10 * m.S * o
                    for V in (hi10, hi10 + 1, 2 * hi10, 10 * hi10):
                        for c in CLOSES:
                            for a in ACHIEVED:
                                self.assertEqual(e.consistent_counts(r, V, off, restricted, c, a, e.K_SENS), [10])

    def test_E4_live_eligible_thresholds_form_a_block_ending_at_k_e(self):
        for k_e in (10, 12):
            for c in CLOSES:
                for a in ACHIEVED:
                    live = [k for k in range(1, 13) if e.is_live(k, c, a, k_e)]
                    if live:
                        self.assertEqual(live, list(range(live[0], k_e + 1)))

    def test_E5_corollary_1_first_case_over_k_le_10(self):
        for conv in ("claims", "restricted_shares", "options_too"):
            d = m.d_S(conv)
            for k in range(1, 11):
                for off in (True, False):
                    w = e.crossing_interval(k, d, off, k_e=e.K_SENS)
                    floor = P[k - 2] if k > 1 else F(0)
                    self.assertGreater(P[k - 1] - w, floor)
                    self.assertLess(m.slope(k - 1, d), 0)


class G_Generated(unittest.TestCase):
    def macros(self, rel):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
            return dict(re.findall(r"\\newcommand\{\\num(\w+)\}\{([^}]*)\}", fh.read()))

    def test_G1_sensitivity_macros(self):
        g = self.macros("m03_rc3/note/generated_rc2/numbers_rc2.tex")
        dS = m.d_S()
        w = [m.crossing_interval(k, dS) for k in range(1, 11)]
        sh = [w[k - 1] / P[k - 1] for k in range(1, 11)]
        sh0 = [m.crossing_interval(k, dS, offset=False) / P[k - 1] for k in range(1, 11)]
        self.assertEqual(g["Pten"], f"{float(P[9]):,.2f}")
        self.assertEqual(g["mten"], "-12.94")
        self.assertEqual(g["wten"], "59.15")
        self.assertEqual((g["wshareminten"], g["wsharemaxten"]), (f"{float(min(sh)) * 100:.2f}", f"{float(max(sh)) * 100:.2f}"))
        self.assertEqual((g["wsharemaxten"]), "3.60")
        self.assertEqual((g["wsharenooffminten"], g["wsharenooffmaxten"]), ("3.2", "4.5"))
        self.assertEqual((f"{float(min(sh0)) * 100:.1f}", f"{float(max(sh0)) * 100:.1f}"), ("3.2", "4.5"))
        self.assertEqual(g["wgapmaxten"], "0.59")

    def test_G2_rc2_threshold_rows_equal_rc1_except_the_marks(self):
        with open(os.path.join(ROOT, "m03_rc1", "note", "generated_reduced", "tab_thresholds_rows_reduced.tex"), encoding="utf-8") as fh:
            old = [l for l in fh.read().splitlines() if l and not l.startswith("%")]
        with open(os.path.join(ROOT, "m03_rc3", "note", "generated_rc2", "tab_thresholds_rows_rc2.tex"), encoding="utf-8") as fh:
            new = [l for l in fh.read().splitlines() if l and not l.startswith("%")]
        self.assertEqual(len(old), 12)
        for k, (a, b) in enumerate(zip(old, new), start=1):
            if k in (11, 12):
                self.assertEqual(b, a.replace(f"{k} & ", f"{k}\\textsuperscript{{\\dag}} & ", 1))
            else:
                self.assertEqual(a, b)

    def test_G3_rc2_copies_of_rc1_generated_files_are_identical(self):
        for sub in ("generated", "generated_reduced"):
            d1 = os.path.join(ROOT, "m03_rc1", "note", sub)
            d2 = os.path.join(ROOT, "m03_rc3", "note", sub)
            self.assertEqual(sorted(os.listdir(d1)), sorted(os.listdir(d2)))
            for f in os.listdir(d1):
                with open(os.path.join(d1, f), "rb") as a, open(os.path.join(d2, f), "rb") as b:
                    self.assertEqual(a.read(), b.read(), f)


class L_LiteratureIdentity(unittest.TestCase):
    def test_L1_slope_is_hjl_cross_holding_derivative_with_award_shares(self):
        import sympy as sp
        dS, dT, n, s, N = sp.symbols("d_S d_T n s N_f", positive=True)
        m_n = -(dS - dT) + (1 - dS) * n * s / N
        alpha_T = (dT * N + n * s) / (N + n * s)
        self.assertEqual(sp.simplify(m_n - (1 + n * s / N) * (alpha_T - dS)), 0)
        n_star = (dS - dT) * N / ((1 - dS) * s)
        self.assertEqual(sp.simplify(alpha_T.subs(n, n_star) - dS), 0)

    def test_L2_exact_values_on_the_share_counts(self):
        for conv in ("claims", "restricted_shares", "options_too"):
            dS = m.d_S(conv)
            for n in range(13):
                aT = (m.D_T * m.N_F + n * m.S) / (m.N_F + n * m.S)
                self.assertEqual(m.slope(n, dS), (1 + F(n * m.S, m.N_F)) * (aT - dS))
                self.assertLess(aT, dS)   # m_n < 0 iff alpha_T(n) < d_S
            ns = m.n_star(dS)
            self.assertEqual((m.D_T * m.N_F + ns * m.S) / (m.N_F + ns * m.S), dS)

    def test_L3_step_is_the_same_incidence_on_a_discrete_change_in_holdings(self):
        # W at P_k with n and n+1 tranches: the change is s(P_k - o)(1 - d_S) = J_k
        dS = m.d_S()
        for k in range(1, 13):
            self.assertEqual(m.step(k, dS), (1 - dS) * m.S * (P[k - 1] - m.O))


class V_Validation(unittest.TestCase):
    def test_V1_bad_k_e_and_counts(self):
        for bad in (-1, 13, 10.0, True, "10", None):
            with self.assertRaises(ValueError):
                e.count_at(F(1), k_e=bad)
        with self.assertRaises(ValueError):
            e.slope(11, m.d_S(), k_e=10)
        with self.assertRaises(ValueError):
            e.count_map(F(1), F(10**12), 11, k_e=10)
        for bad in (0, 13):
            with self.assertRaises(ValueError):
                e.eligible(bad)
        self.assertEqual(e.consistent_counts(F(1), F(10**12), k_e=0), [0])


if __name__ == "__main__":
    unittest.main()
