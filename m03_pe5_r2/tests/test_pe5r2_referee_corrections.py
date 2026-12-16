#!/usr/bin/env python3
"""M-03-PE5-R2 regression tests for GPT-6's final independent report of 10 December 2026.

Groups:
  C  Corollary 1's crossing set and its equality endpoint (the report's "Required minor correction 1"). On
     [l_k, P_k) the difference W(P_k) - W(P) = J_k - N_F |m_{k-1}| (P_k - P) is positive if and only if
     P > P_k - w_k. So the set is (P_k - w_k, P_k) if w_k < P_k - l_k; (l_k, P_k) if w_k = P_k - l_k, where the
     difference is zero at P = l_k; and the whole of [l_k, P_k) if w_k > P_k - l_k. Tested on exact fractions
     (each case, at and around the endpoints), with the model's own payoff_gap (zero exactly at P = P_k - w_k, so
     that endpoint is never in the set), and on the paper's text of the corollary and its proof.
  L  The lambda label in the restricted-share sensitivity, which the paper does not print (the report's "Required
     clarification 2"). ratio_from_lambda calibrates r with S_EXT, the external SpaceX shares with Mr. Musk's
     restricted shares priced as shares. The "claims" rows (incidence_at_threshold(..., restricted="claims"),
     row "Restricted shares held as fixed claims, lambda = 20-60%" of m03_rc3/note/generated/
     tab_step_conventions_rows.tex) keep that r and remove the restricted shares from the share base. There lambda
     is a baseline calibration label: the fixed ratio is the one that gives lambda under the shares convention, and
     the fraction of the parent's shares the Tesla holders receive is 21.664%, 42.445% and 62.396% at the labels
     20%, 40% and 60%. Holding that fraction at lambda instead would need r = lambda S_x'/((1 - lambda) N_F) with
     S_x' the share base without the restricted shares; the shipped rows do not do that, and these tests pin the
     convention so that a change to it fails here. Under the shares convention, the one Table 4 of the paper uses,
     the fraction equals the label exactly.
  A  The owner's seven revisions after reading the accepted release form (15 December 2026): Table E.1 and the tag
     map in the order of the manuscript's anchors (E31 after E21, its identifier kept); the version line on page 1,
     equal to CITATION.cff's version, with no release date in CITATION.cff; Appendix C's scope naming TON618's net
     tranche value, which the paper quotes; the owner's AI disclosure, word for word; the credit to Avci and Seyhun
     (2026b, Section 5, p. 21) in Section 6 and in Table D.1; and (a7, the owner's correction of 16 December 2026,
     batches 13-14) the footnote to the author's name on page 1, which no longer repeats the AI-assistance
     disclosure and says "This note has not been peer reviewed".
These tests add no economics and change no model, table or printed number. They read the model, the generated
tables, the evidence map, CITATION.cff and the paper source only.
Run from the package folder (or from Project_M):
    python -B -m unittest m03_pe5_r2/tests/test_pe5r2_referee_corrections.py -v
"""
from fractions import Fraction as F
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "m03_rc3", "models"))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import m03_core as m  # noqa: E402
from models import exchange_consideration as ec  # noqa: E402

PAPER = os.path.join(ROOT, "m03_pe5_r2", "PROJECT_M_PUBLICATION_SOURCE", "project_m_publication.tex")
CONV_ROWS = os.path.join(ROOT, "m03_rc3", "note", "generated", "tab_step_conventions_rows.tex")
BANDS_PUB = os.path.join(ROOT, "m03_pe5_r2", "PROJECT_M_PUBLICATION_SOURCE", "generated_pub", "tab_bands_rows_pub.tex")
EVIDENCE_ROWS = os.path.join(ROOT, "m03_pe5_r2", "PROJECT_M_PUBLICATION_SOURCE", "generated_pub", "evidence_rows.tex")
PRIOR_FULL = os.path.join(ROOT, "m03_pe5_r2", "PROJECT_M_PUBLICATION_SOURCE", "generated_pub", "tab_prior_full_rows.tex")
DECLARATIONS = os.path.join(ROOT, "m03_pe5_r2", "PROJECT_M_PUBLICATION_SOURCE", "declarations.tex")
TAG_MAP = os.path.join(ROOT, "m03_pe5_r2", "reports", "EVIDENCE_TAG_MAP.tsv")
CITATION = (os.path.join(ROOT, "CITATION.cff"),                                         # the replication package
            os.path.join(ROOT, "m03_pe5_r2", "public_replication", "project_m_replication", "CITATION.cff"))
LAMS = (F(2, 10), F(4, 10), F(6, 10))


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def crossing_set(J, c, Pk, ell):
    """Corollary 1 as corrected: the P in [ell, Pk) with J - c (Pk - P) > 0, for c > 0, as (lo, lo_closed, hi)."""
    w = J / c
    if w < Pk - ell:
        return (Pk - w, False, Pk)
    if w == Pk - ell:
        return (ell, False, Pk)
    return (ell, True, Pk)


def in_set(P, s):
    lo, closed, hi = s
    return (lo <= P if closed else lo < P) and P < hi


class C_Corollary1Endpoint(unittest.TestCase):
    CASES = {"w < P_k - l_k": F(12), "w = P_k - l_k": F(18), "w > P_k - l_k": F(21)}   # P_k = 10, l_k = 4, c = 3

    def test_c1_each_case_matches_the_sign_of_the_difference(self):
        Pk, ell, c = F(10), F(4), F(3)
        grid = [ell + F(i, 40) * (Pk - ell) for i in range(40)]          # [ell, Pk), the endpoints included
        for name, J in self.CASES.items():
            s = crossing_set(J, c, Pk, ell)
            for P in grid + [Pk - J / c, Pk - J / c + F(1, 10**9)]:
                if ell <= P < Pk:
                    self.assertEqual(J - c * (Pk - P) > 0, in_set(P, s), f"{name}, P = {P}")

    def test_c2_equality_case_excludes_the_left_endpoint(self):
        Pk, ell, c, J = F(10), F(4), F(3), F(18)
        self.assertEqual(J / c, Pk - ell)
        self.assertEqual(J - c * (Pk - ell), 0)                          # zero, not positive, at P = l_k
        self.assertEqual(crossing_set(J, c, Pk, ell), (ell, False, Pk))
        self.assertFalse(in_set(ell, crossing_set(J, c, Pk, ell)))
        self.assertTrue(in_set(ell + F(1, 10**12), crossing_set(J, c, Pk, ell)))

    def test_c3_model_gap_is_exactly_zero_at_P_k_minus_w_k(self):
        for conv in ("claims", "restricted_shares", "options_too"):
            dS = m.d_S(conv)
            for k in range(1, 13):
                w, Pk = m.crossing_interval(k, dS), m.THRESHOLDS[k - 1]
                self.assertEqual(m.payoff_gap(Pk - w, k, dS), 0, (conv, k))
                self.assertGreater(m.payoff_gap(Pk - w + F(1, 10**9), k, dS), 0, (conv, k))
                self.assertLess(m.payoff_gap(Pk - w - F(1, 10**9), k, dS), 0, (conv, k))

    def test_c4_share_counts_are_in_the_first_case(self):
        for conv in ("claims", "restricted_shares", "options_too"):
            dS = m.d_S(conv)
            for off in (True, False):
                for k in range(1, 13):
                    gap = m.THRESHOLDS[k - 1] - (m.THRESHOLDS[k - 2] if k > 1 else 0)
                    self.assertLess(m.crossing_interval(k, dS, off), gap, (conv, off, k))

    def test_c5_paper_states_the_three_cases(self):
        tex = read(PAPER)
        cor = re.search(r"\\begin\{corollary\}\[Crossing interval\].*?\\end\{corollary\}", tex, re.S).group(0)
        prf = re.search(r"\\begin\{proof\}\[Proof of Corollary~\\ref\{cor:interval\}\].*?\\end\{proof\}", tex,
                        re.S).group(0)
        flat = lambda s: re.sub(r"\s+", " ", s)
        cor, prf = flat(cor), flat(prf)
        for s in ("If $w_k<P_k-\\ell_k$, these $P$ form the interval $(P_k-w_k,P_k)$;",
                  "if $w_k=P_k-\\ell_k$, they form $(\\ell_k,P_k)$, the difference being zero at $P=\\ell_k$;",
                  "if $w_k>P_k-\\ell_k$, they are all of $[\\ell_k,P_k)$."):
            self.assertIn(s, cor)
        self.assertNotIn("otherwise they are all of", cor)
        # the proof: the zero at P = P_k - w_k, then w_k <= P_k - l_k (equality included) and otherwise
        self.assertIn("at $P=P_k-w_k$ the difference is $0$. If $w_k\\le P_k-\\ell_k$, the set of such $P$ in "
                      "$[\\ell_k,P_k)$ is $(P_k-w_k,P_k)$, which is $(\\ell_k,P_k)$ at equality; otherwise it is the "
                      "whole region.", prf)
        self.assertNotIn("If $w_k<P_k-\\ell_k$, the set of such $P$ in $[\\ell_k,P_k)$ is $(P_k-w_k,P_k)$; "
                         "otherwise it is the whole region.", prf)                  # the reviewed wording


class L_LambdaLabelInClaimsRows(unittest.TestCase):
    S_CLAIMS = ec._spacex_base("claims")[0]

    def test_l1_calibration_uses_S_EXT_with_restricted_shares(self):
        self.assertEqual(ec.S_EXT, 13_562_073_514)
        self.assertEqual(ec.S_EXT - self.S_CLAIMS, ec.M_B_RESTR)
        for lam in LAMS:
            r = ec.ratio_from_lambda(lam)
            self.assertEqual(r, lam * ec.S_EXT / ((1 - lam) * ec.N_NONAWARD))
            self.assertEqual(r * ec.N_NONAWARD / (ec.S_EXT + r * ec.N_NONAWARD), lam)    # shares: exact

    def test_l2_claims_rows_keep_the_shares_calibrated_ratio(self):
        for lam in LAMS:
            self.assertEqual(ec.incidence_at_threshold(lam, restricted="claims")["r"], ec.ratio_from_lambda(lam))

    def test_l3_effective_fraction_under_claims(self):
        expect = {F(2, 10): "21.664", F(4, 10): "42.445", F(6, 10): "62.396"}
        for lam in LAMS:
            r = ec.ratio_from_lambda(lam)
            eff = r * ec.N_NONAWARD / (self.S_CLAIMS + r * ec.N_NONAWARD)
            self.assertEqual(eff, lam * ec.S_EXT / (self.S_CLAIMS + lam * ec.M_B_RESTR))        # closed form
            self.assertGreater(eff, lam)
            self.assertEqual(f"{float(100 * eff):.3f}", expect[lam])
            r_keep = lam * self.S_CLAIMS / ((1 - lam) * ec.N_NONAWARD)          # the other experiment, not shipped
            self.assertEqual(r_keep * ec.N_NONAWARD / (self.S_CLAIMS + r_keep * ec.N_NONAWARD), lam)
            self.assertNotEqual(r_keep, r)

    def test_l4_shipped_rows_and_printed_table_unchanged(self):
        rows = read(CONV_ROWS)
        self.assertIn("Fixed ratio & Restricted shares held as fixed claims, $\\lambda=20$--$60\\%$ & & & & "
                      "3.96--4.43 & \\\\", rows)
        ex = [ec.incidence_at_threshold(lam, restricted="claims")["delta"]["executive"] / 10**9 for lam in LAMS]
        self.assertEqual((f"{float(min(ex)):.2f}", f"{float(max(ex)):.2f}"), ("3.96", "4.43"))
        pub = [ln.split("&") for ln in read(BANDS_PUB).splitlines() if ln[:2] in ("20", "40", "60")]
        self.assertEqual([c[1].strip() for c in pub], ["0.9608", "2.5621", "5.7647"])
        self.assertEqual([f"{float(ec.ratio_from_lambda(lam)):.4f}" for lam in LAMS], ["0.9608", "2.5621", "5.7647"])


# The owner's disclosure (D7c = B, OD5R2-104, 15 December 2026), in the owner's three paragraphs; the run-in heading
# "Use of AI assistance." is the \paragraph title. It replaced batch 11's shorter text (AI2).
OWNER_AI_PARAS = (
    "The author defined the research question and scope, directed the research through written instructions, "
    "evaluated its outputs, and made the scientific, methodological and editorial decisions. The author takes "
    "responsibility for the final manuscript.",
    "Claude (Anthropic) was used under the author's direction for source examination, manuscript drafting, code "
    "development, calculations and testing. Claude and ChatGPT (OpenAI) also provided AI-assisted critical reviews. "
    "No other AI system was used. These reviews do not constitute human peer review, and no lawyer or tax adviser "
    "has reviewed the contractual interpretations.",
    "On 8 December 2026, the author checked the items listed in the project's source-verification register (the "
    "quotations; the figures and statements attributed to sources; the share counts and award terms used as inputs; "
    "the dates and read status of the prior work; and the post-cutoff note at the end of this appendix, with its two "
    "filing records) and identified no discrepancies requiring correction. This was the author's own check, not peer "
    "or legal review; the attestation is kept with the research record.")


def flat(s):
    return re.sub(r"\s+", " ", s.replace("~", " ")).strip()


class A_AuthorRevisions(unittest.TestCase):
    """The owner's seven revisions after reading the accepted release form (15 December 2026). They pin text and
    table order; no number, equation or model changes."""

    def test_a1_table_e1_rows_follow_the_anchors_of_the_manuscript(self):
        anchors = re.findall(r"\\ev\{(E\d\d)\}", read(PAPER))
        rows = re.findall(r"(?m)^(E\d\d) & ", read(EVIDENCE_ROWS))
        self.assertEqual(rows, anchors)
        self.assertEqual(len(rows), 31)
        self.assertEqual(rows[rows.index("E21"):rows.index("E21") + 3], ["E21", "E31", "E22"])   # E31 keeps its id
        self.assertEqual(sorted(rows), [f"E{i:02d}" for i in range(1, 32)])

    def test_a2_tag_map_rows_in_the_same_order(self):
        ids = [ln.split("\t", 1)[0] for ln in read(TAG_MAP).splitlines() if ln and not ln.startswith("#")]
        self.assertEqual([i for i in ids if i != "legend"], re.findall(r"\\ev\{(E\d\d)\}", read(PAPER)))

    def test_a3_page_one_version_line_and_no_release_date(self):
        date = re.search(r"\\date\{(.*?)\\pmCandidateBox\}", read(PAPER), re.S).group(1)
        cff = next((p for p in CITATION if os.path.exists(p)), None)
        if cff is None:
            self.skipTest("CITATION.cff not found")
        c = read(cff)
        cff_ver = re.search(r'(?m)^version: "([^"]+)"', c).group(1)
        self.assertEqual(flat(date), "\\pmCandidateLine Information cutoff for facts about the companies and the "
                         "award: 18 November 2026.\\\\ Version " + cff_ver + " \\textperiodcentered\\ Manuscript "
                         "revised 16 December 2026")    # batch 15 (RD1, OD5R2-169); 15 December until then
        self.assertEqual(cff_ver, "1.0.0")
        self.assertNotIn("date-released", c)

    def test_a4_scope_names_the_quoted_net_tranche_value(self):
        tex = flat(read(PAPER))
        self.assertIn("the dollar figures that TON618 and BSIC give for him other than TON618's net tranche value, "
                      "which is quoted with its source, or the content", tex)
        self.assertIn("The other dollar figures of TON618 and BSIC and the content of the press reports", tex)
        self.assertIn("``\\$6.1B net of the offset''", tex)     # the exception the scope statement now names

    def test_a5_ai_disclosure_is_the_owners_text(self):
        tex = read(PAPER)
        para = tex.split("\\paragraph{Use of AI assistance.}", 1)[1].split("\\par}", 1)[0]
        hv = re.search(r"\\newcommand\{\\pmHumanVerification\}\{(.*?)\}\n%", read(DECLARATIONS), re.S).group(1)
        paras = [flat(x) for x in re.split(r"\n[ \t]*\n", para.replace("\\pmHumanVerification", hv).strip())]
        self.assertEqual(tuple(paras), OWNER_AI_PARAS)     # the owner's words and the owner's three paragraphs

    def test_a7_page1_footnote_without_the_ai_sentence(self):
        # batches 13-14 (OD5R2-162, 168): the footnote to the author's name keeps the affiliation and contact and the
        # sentence on review, now beginning "This note", and no longer says the note was prepared with substantial AI
        # assistance (Appendix C says it)
        tex = read(PAPER)
        thanks = flat(re.search(r"\\author\{\\pmAuthor\\thanks\{(.*?)\}\}", tex, re.S).group(1))
        self.assertEqual(thanks, "\\pmAffiliationContact\\ This note has not been peer reviewed, and no lawyer or tax "
                                 "adviser has reviewed it.")
        self.assertNotIn("substantial AI assistance", flat(tex))

    def test_a6_avci_seyhun_2026b_credited_in_section_6_and_table_d1(self):
        tex = flat(read(PAPER))
        self.assertIn("Two related design principles proposed by \\citet[Section 5, p. 21]{avciseyhun2026b} concern "
                      "the milestones themselves:", tex)
        self.assertIn("the three terms here concern instead how the shares received are valued.", tex)
        row = [ln for ln in read(PRIOR_FULL).splitlines() if ln.startswith("\\citet{avciseyhun2026b}")]
        self.assertEqual(len(row), 1)
        self.assertIn("(p.~17); two design principles:", row[0])
        self.assertIn("in a change in control (Section~5, p.~21) & Closest statement of the valuation point;", row[0])


if __name__ == "__main__":
    unittest.main()
