# Replication files: Contingent Equity Awards in Stock-for-Stock Mergers: Payoff Geometry and Valuation Feedback

Mathieu Charre. These files reproduce every number in the paper, run its tests and independent checks, and build
the paper from its LaTeX source. Facts about the companies and the award are as of the paper's information cutoff,
18 November 2026.

- Repository: https://github.com/mathchrr/contingent-equity-awards-replication
- Archived release (Zenodo), version 1.0.0: https://doi.org/10.5281/zenodo.24979092

## Requirements

- Python 3.10 or later (tested with 3.13). Only the standard library is needed, except for the algebra review,
  which needs `sympy` (`requirements.txt`; tested with sympy 1.14.0).
- To build the paper: a TeX distribution with `pdflatex` and `bibtex` and the packages loaded in the preamble
  (tested with MiKTeX). On Windows, set `MIKTEX_BIN` if MiKTeX is not in its default location.

## Running

```
python reproduce.py                 # everything (about 5 minutes)
python reproduce.py --skip-algebra  # without the slow algebra review
python reproduce.py --skip-build    # without TeX
```

`reproduce.py` changes nothing in this folder. It regenerates the tables in a temporary copy and compares them
with the files shipped here. It runs the tests and checks, then builds the paper into `output/paper.pdf`. It ends
with `OVERALL: PASS` if every step passed.

## What is where

The folder names are those of the research record in which the paper was prepared. They are kept so that the code
runs unchanged.

| Path | Contents |
|---|---|
| `models/exchange_consideration.py` | The inputs (share counts, milestones, offset) and the consideration structures with the endogenous price test, from the earlier note on which this paper builds |
| `m03_rc3/models/` | The paper's model: payoff geometry, live thresholds, fixed-ratio feedback (`m03_core.py`), and tranche eligibility (`m03_eligibility.py`) |
| `m03_rc3/note/make_*.py` | Generators of the tables and numbers. Their outputs are in `m03_rc3/note/generated*/` |
| `m03_rc3/tests/` | Unit tests |
| `m03_rc3/verification/` | Two independent arithmetic checks (no project imports) and the independent algebra review (`algebra_review/`, with its recorded output and README) |
| `m03_rc3/reports/` | The sensitivity report cited in Section 6 of the paper (valuation conventions, live and non-live thresholds) and the ten-tranche sensitivity report it refers to |
| `m03_rc1/note/generated*/`, `manuscript/shared/threshold_rows.tex` | Outputs of earlier versions of the note. The tests compare the current outputs with them |
| `m03_pe5_r2/PROJECT_M_PUBLICATION_SOURCE/` | LaTeX source of the paper: text, bibliography, bibliography style, declarations, the generated inputs, and `build_publication.py` |
| `m03_pe5_r2/reports/EVIDENCE_TAG_MAP.tsv` | The map of evidence classifications described in Appendix E, with the full text each tag follows |
| `m03_pe5_r2/tests/` | Regression tests for two points of the final independent review: the equality case of Corollary 1, and the meaning of λ in the restricted-share sensitivity |
| `m03_pe5_r2/reports/PE5R2_SENSITIVITY_LAMBDA_NOTE.md` | What λ means in the restricted-share sensitivity rows, which the paper does not print |
| `LICENSE`, `LICENSE-DOCS.md` | Licences (see below) |
| `CITATION.cff` | How to cite this package |
| `MANIFEST-SHA256.txt` | sha256 of every file |

The appendix tables in `generated_pub/` (Tables 1, D.1, D.2 and E.1, and the formatted Tables 2–4) were produced
from the research record by a script that is not included, because it reads earlier internal versions of the note.
`reproduce.py` checks every number in Tables 2–4 against the regenerated values.

**λ in the sensitivity rows.** In the paper (Section 5 and Table 4), λ = rN_T^f/(S_x + rN_T^f), with Mr. Musk's
restricted SpaceX shares priced as shares in S_x, and every printed value is computed that way. The generated
convention table `m03_rc3/note/generated/tab_step_conventions_rows.tex`, which the paper does not print, also has a
row with those shares held as fixed claims at "λ = 20–60%". That row keeps the exchange ratio r calibrated under the
shares convention, so there λ is a baseline calibration label, not the fraction of the parent's shares the Tesla
holders receive (21.664%, 42.445% and 62.396% at the labels 20%, 40% and 60%). See
`m03_pe5_r2/reports/PE5R2_SENSITIVITY_LAMBDA_NOTE.md`; `m03_pe5_r2/tests/` pins this convention.

## Not included

- **Third-party sources.** The papers, reports, press articles and SEC filings cited in the paper are not included.
  The reference list and Table D.2 of the paper say which version was used and where each can be obtained.
- **Research records.** Version history, review reports and internal records are kept with the research record.

## Licences

The original code is under the MIT License (`LICENSE`). The original documentation and generated data are under
CC BY 4.0. The text of the paper is not openly licensed: all rights reserved. `LICENSE-DOCS.md` lists which files
are which. Third-party material is excluded from all of these: `project_m_econ.bst` is a modified, renamed copy of
`econ.bst` 3.3.1 by Shiro Takeda under the LaTeX Project Public License 1.3c, and quoted excerpts of cited works
remain under their owners' terms.

## Citation and contact

See `CITATION.cff`. Archived version DOI: 10.5281/zenodo.24979092. Contact: the correspondence address given in the paper.

## Use of AI assistance

See Appendix C of the paper.
