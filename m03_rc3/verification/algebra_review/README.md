# Independent algebra review of the M-03 note: check scripts

**What this is.** These three scripts were written on 4 December 2026 by a fresh AI agent (a Claude model, Anthropic). The agent was given only `m03/note/m03_note.tex` and none of the project code or conclusions. It was asked to re-derive every statement and proof in §§3–6 and Appendix A.

**What it is not.** It is not human review and not peer review. The agent did not open `note/generated/numbers.tex`, so it did not check the numerical macros (n\*, the 0.59 ratio and the rest). Those are checked by `m03/tests/test_m03.py` and `m03/verification/m03_independent_check.py`.

**Files.** The scripts are copied unchanged from the agent's scratch folder:

| Script | sha256 |
|---|---|
| `sym_check.py` | `cc2e827af6a6e59143f4a98190b11ae7bb0044244baf8870f16aee3b37202e75` |
| `partA_sw.py` | `2e32004c143a1cde70568e538173d6f60020c17a7524fe8d9a5b2f4aee08b209` |
| `brute.py` | `229f7008f297db041b6f545011b7171c7fc143953eeceda17dec77f69e79a354` |

**What each script checks.**
- `sym_check.py` (sympy) covers the claims identity, the slope, the step, the corollary root, the parent-price form, the mediant, withholding, the band edges, width and gap, the Proposition 5(b) shortfall, and the Sundaresan–Wang (SW) map.
- `partA_sw.py` (exact rationals, seed 7) covers the Part A step and corollary, and the SW intervals and endpoints under both triggers.
- `brute.py` (exact rationals, seed 12345) covers Part B over 394,164 cases. These include live and non-live thresholds and values at band edges ±10⁻⁶. It also covers two counterexample searches:
  - o ≥ P_1, which can give two fixed points;
  - P(n) < o at a consistent count n ≥ 1, where withholding is infeasible.

**How to run.** Run from `Project_M`: `.venv/Scripts/python.exe -I -B m03/verification/algebra_review/<script>.py`. `brute.py` takes about 1.5 minutes. The output of the re-run at 2026-12-04T14:50Z is in `OUTPUT_2026-12-04.txt`.

**Findings and disposition.** The review found no errors and six imprecisions. All six were fixed in the note. Details are in `m03/reports/M03_PROOF_DOSSIER.md` §5.
