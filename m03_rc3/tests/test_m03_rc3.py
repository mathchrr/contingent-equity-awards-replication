#!/usr/bin/env python3
"""M-03-RC3 tests for the referee corrections of 6 December 2026 (points R1, R2 and R4).

Groups:
  D  Definition 1 of the RC3 note, implemented here from its text, against the model (m03_eligibility, unchanged
     from M-03-RC2): an eligible threshold is live, or counted whatever P is; a threshold that is not eligible is
     never counted; the live set is a block {k_0,...,k_e}, empty exactly when c >= P_{k_e} or a >= k_e; with k_e = 12
     the definition is RC2's; the referee's counterexample (c = 0, a = 0, k = 11, k_e = 10);
  Z  the empty live set in the ten-tranche sensitivity: the count is 10 at every value, 10 is the only consistent
     count, and there is no step, interval or band (the two sentences added to the sensitivity proof);
  S  the slope: m_12 printed to two decimals is -11.71 (generated_rc3/numbers_rc3.tex), it rounds to M-03's -11.7 at
     one decimal, and -11.70 is not a rounding of it; the abstract's reading of the slope as an award term less the
     stake gap, negative for every count that can be earned.
These tests add no economics and change no number. They read the model and generated files only.
Run from Project_M: .venv/Scripts/python.exe -B -m unittest m03_rc3/tests/test_m03_rc3.py -v
"""
from fractions import Fraction as F
import os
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
EPS = F(1, 100)
CLOSES = sorted({F(0), *(p + d for p in P for d in (-EPS, F(0), EPS)), (P[2] + P[3]) / 2})
ACHIEVED = range(0, 13)
VALUES = sorted({F(0), *(p + d for p in P for d in (-EPS, F(0), EPS)), 2 * P[-1]})  # count is monotone in the value
NOTE_CASES = (e.K_SENS, e.K_BASE)  # the two values of k_e that correspond to a reading of the agreement


def definition_1(k, c, a, k_e):
    """Definition 1 of the RC3 note, from its text: (eligible, live)."""
    eligible = k <= k_e
    live = eligible and P[k - 1] > c and k > a
    return eligible, live


def counts(c, a, k_e):
    return [e.count_at(x, c, a, k_e) for x in VALUES]


class D_Definition1(unittest.TestCase):
    def test_D1_partition_matches_the_count(self):
        """Live <=> the count crosses k as the value varies; eligible and not live <=> counted at every value;
        not eligible <=> counted at no value."""
        for k_e in range(1, 13):
            for c in CLOSES:
                for a in ACHIEVED:
                    cs = counts(c, a, k_e)
                    lo, hi = min(cs), max(cs)
                    for k in range(1, 13):
                        eligible, live = definition_1(k, c, a, k_e)
                        crossed, always, never = lo < k <= hi, lo >= k, hi < k
                        self.assertEqual(live, crossed, (k, c, a, k_e))
                        self.assertEqual(eligible and not live, always, (k, c, a, k_e))
                        self.assertEqual(not eligible, never, (k, c, a, k_e))

    def test_D2_definition_matches_the_model_functions(self):
        for k_e in range(0, 13):
            for c in CLOSES:
                for a in ACHIEVED:
                    for k in range(1, 13):
                        eligible, live = definition_1(k, c, a, k_e)
                        self.assertEqual(e.eligible(k, k_e), eligible)
                        self.assertEqual(e.is_live(k, c, a, k_e), live)
                        self.assertEqual(e.is_counted_whatever_P(k, c, a, k_e), eligible and not live)

    def test_D3_live_set_is_a_block_empty_exactly_when_stated(self):
        for k_e in range(1, 13):
            for c in CLOSES:
                for a in ACHIEVED:
                    live = [k for k in range(1, 13) if definition_1(k, c, a, k_e)[1]]
                    empty = c >= P[k_e - 1] or a >= k_e
                    self.assertEqual(not live, empty, (c, a, k_e))
                    if live:
                        self.assertEqual(live, list(range(live[0], k_e + 1)), (c, a, k_e))

    def test_D4_baseline_reduces_to_the_RC2_definition(self):
        """With k_e = 12 every threshold is eligible, and live is RC2's 'P_k > c and k > a' (m03_core.is_live)."""
        for c in CLOSES:
            for a in ACHIEVED:
                for k in range(1, 13):
                    self.assertTrue(e.eligible(k, e.K_BASE))
                    self.assertEqual(definition_1(k, c, a, e.K_BASE)[1], m.is_live(k, c, a))
                    self.assertEqual(definition_1(k, c, a, e.K_BASE)[1], P[k - 1] > c and k > a)

    def test_D5_referee_counterexample(self):
        """c = 0, a = 0, k = 11, k_e = 10: RC2's wording ('P_k > c and k > a') calls threshold 11 live; RC3's does not,
        and the model agrees: the count never reaches 11, and there is no step or crossing interval."""
        c, a, k, k_e = F(0), 0, 11, e.K_SENS
        self.assertTrue(P[k - 1] > c and k > a)                     # RC2's definition, read literally
        self.assertFalse(definition_1(k, c, a, k_e)[1])             # RC3's definition
        self.assertFalse(e.is_live(k, c, a, k_e))
        self.assertLess(max(counts(c, a, k_e)), k)
        self.assertEqual(e.crossing_interval(k, m.d_S(), True, c, a, k_e), 0)
        self.assertEqual(e.step(k, m.d_S(), True, c, a, k_e), 0)

    def test_D6_ineligible_threshold_no_jump(self):
        """Proof of Proposition 2 and the sensitivity paragraph: at P_11 and P_12 the capped count is 10 on both
        sides, whatever c and a."""
        for c in CLOSES:
            for a in ACHIEVED:
                for k in (11, 12):
                    below = e.count_at(P[k - 1] - EPS, c, a, e.K_SENS)
                    at = e.count_at(P[k - 1], c, a, e.K_SENS)
                    self.assertEqual((below, at), (10, 10), (k, c, a))


class Z_EmptyLiveSet(unittest.TestCase):
    CASES = [(P[9], 0), (P[9] + EPS, 0), (P[11] + 1, 0), (F(0), 10), (F(0), 11), (F(0), 12), (P[3], 10), (P[10], 11)]

    def test_Z1_no_live_threshold_in_these_cases(self):
        for c, a in self.CASES:
            self.assertEqual([k for k in range(1, 13) if e.is_live(k, c, a, e.K_SENS)], [], (c, a))

    def test_Z2_count_is_ten_at_every_value(self):
        for c, a in self.CASES:
            self.assertEqual(set(counts(c, a, e.K_SENS)), {10}, (c, a))

    def test_Z3_ten_is_the_only_consistent_count_and_no_band(self):
        dS = m.d_S()
        for c, a in self.CASES:
            for lam in (F(5, 100), F(4, 10), F(95, 100)):
                r = ec.ratio_from_lambda(lam)
                for off in ("cash", "shares", "none"):
                    self.assertEqual(e.no_count_set(r, off, "shares", c, a, e.K_SENS), [], (c, a, lam, off))
                    for V in (F(0), P[0] * m.B_n(r, 0), P[9] * m.B_n(r, 9), P[11] * m.B_n(r, 12) * 3):
                        self.assertEqual(e.consistent_counts(r, V, off, "shares", c, a, e.K_SENS), [10], (c, a, lam, off, V))
            for k in range(1, 13):
                self.assertEqual(e.crossing_interval(k, dS, True, c, a, e.K_SENS), 0)
                self.assertEqual(e.step(k, dS, True, c, a, e.K_SENS), 0)

    def test_Z4_converse_some_live_threshold_otherwise(self):
        """When the block is not empty (c < P_10 and a < 10), threshold 10 is live and has a band."""
        r = ec.ratio_from_lambda(F(4, 10))
        for c in CLOSES:
            for a in ACHIEVED:
                if c < P[9] and a < 10:
                    self.assertTrue(e.is_live(10, c, a, e.K_SENS))
                    self.assertIsNotNone(e.band(10, r, "cash", "shares", c, a, e.K_SENS))


class S_Slope(unittest.TestCase):
    def macros(self, rel):
        with open(os.path.join(ROOT, "m03_rc3", "note", rel), encoding="utf-8") as fh:
            txt = fh.read()
        return dict(re.findall(r"\\(?:re)?newcommand\{\\num(\w+)\}\{([^}]*)\}", txt))

    def test_S1_m12_two_decimals(self):
        m12 = m.slope(12, m.d_S()) * 100
        rc3 = self.macros(os.path.join("generated_rc3", "numbers_rc3.tex"))
        self.assertEqual(list(rc3), ["mtwelve"])
        self.assertEqual(rc3["mtwelve"], f"{float(m12):.2f}")
        self.assertEqual(rc3["mtwelve"], "-11.71")

    def test_S2_same_value_as_M03_at_one_decimal(self):
        m12 = m.slope(12, m.d_S()) * 100
        base = self.macros(os.path.join("generated", "numbers.tex"))
        self.assertEqual(base["mtwelve"], f"{float(m12):.1f}")
        self.assertEqual(base["mtwelve"], "-11.7")

    def test_S3_referee_value_is_not_a_rounding(self):
        """-11.70 would need |m_12 + 11.70| <= 0.005; the value is -11.7146."""
        m12 = m.slope(12, m.d_S()) * 100
        self.assertGreater(abs(m12 - F(-1170, 100)), F(5, 1000))
        self.assertLessEqual(abs(m12 - F(-1171, 100)), F(5, 1000))

    def test_S4_other_slopes_have_two_decimals(self):
        base = self.macros(os.path.join("generated", "numbers.tex"))
        others = {k: v for k, v in base.items() if re.fullmatch(r"m(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven)", k)}
        self.assertIn("mzero", others)
        self.assertIn("meleven", others)
        for k, v in others.items():
            self.assertRegex(v, r"^-?\d+\.\d\d$", k)

    def test_S5_abstract_reading_award_term_less_stake_gap(self):
        """m_n = (1 - d_S) n s / N_f - (d_S - d_T): an award term (>= 0) less the gap between his SpaceX and Tesla stakes
        (> 0), negative for every count that can be earned (n <= k_e), for each count of his SpaceX shares."""
        for conv in ("claims", "restricted_shares", "options_too"):
            dS = m.d_S(conv)
            self.assertGreater(dS - m.D_T, 0)
            for k_e in NOTE_CASES:
                for n in range(k_e + 1):
                    award = (1 - dS) * n * m.S / m.N_F
                    self.assertGreaterEqual(award, 0)
                    self.assertEqual(e.slope(n, dS, k_e), award - (dS - m.D_T))
                    self.assertLess(e.slope(n, dS, k_e), 0)


if __name__ == "__main__":
    unittest.main()
