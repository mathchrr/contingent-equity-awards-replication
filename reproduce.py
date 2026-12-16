#!/usr/bin/env python3
"""Reproduce the results of "Contingent Equity Awards in Stock-for-Stock Mergers: Payoff Geometry and Valuation
Feedback" from the code and inputs in this folder.

Run from this folder:   python reproduce.py [--skip-algebra] [--skip-build] [--out DIR]

Nothing in this folder is modified: the table generators run in a temporary copy, and Python runs with -B.
Steps
  1. Regenerate the computed tables and numbers in a temporary copy
     (m03_rc3/note/make_m03_tables.py, make_m03_rc2_sensitivity.py, make_m03_rc3_numbers.py). Every generated
     file must be byte-identical to the one shipped; the two sensitivity reports must be identical apart from
     their generation time stamp.
  2. Re-derive the reduced tables (m03_rc3/note/generated_reduced/) from the full tables by the documented column
     filter, and compare.
  3. The paper's copies of the generated folders (m03_pe5_r2/PROJECT_M_PUBLICATION_SOURCE/generated*) are
     byte-identical to the regenerated ones, and every number in Tables 2-4 of the paper (generated_pub/) equals
     the regenerated value (thousands separators and minus-sign formatting aside).
  4. The four unit-test suites (three in m03_rc3/tests/; the regression tests in m03_pe5_r2/tests/ for Corollary 1's
     equality case and the lambda label of the restricted-share sensitivity) and the two independent arithmetic
     checks.
  5. The independent algebra review (sym_check.py, partA_sw.py, brute.py): output identical to the recorded output.
     Needs sympy; brute.py takes a few minutes. Skip with --skip-algebra.
  6. Build the paper with pdflatex and bibtex into DIR/paper.pdf (default DIR: ./output). Skip with --skip-build.
Exit status 0 if and only if every step that ran passed.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
NOTE = os.path.join("m03_rc3", "note")
PAPER = os.path.join("m03_pe5_r2", "PROJECT_M_PUBLICATION_SOURCE")
GEN_DIRS = ("generated", "generated_reduced", "generated_rc2", "generated_rc3")
GENERATORS = ("make_m03_tables.py", "make_m03_rc2_sensitivity.py", "make_m03_rc3_numbers.py")
REPORTS = (os.path.join("m03_rc3", "reports", "M03_RC3_SENSITIVITY_REPORT.md"),
           os.path.join("m03_rc3", "reports", "M03_RC2_ELIGIBILITY_SENSITIVITY.md"))
results = []


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def run(args, cwd, timeout=None):
    try:
        r = subprocess.run([sys.executable, "-B"] + args, cwd=cwd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return -9, f"TIMEOUT after {timeout} s"
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def step(title, ok, detail=""):
    results.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {title}" + (f"\n        {detail}" if detail else ""), flush=True)


def tree(top):
    return {os.path.relpath(os.path.join(dp, f), top): sha(os.path.join(dp, f))
            for dp, _, fn in os.walk(top) for f in fn}


def cells(row):
    row = re.sub(r"\\\\\s*$", "", row.strip())
    res, depth, math, cur, i = [], 0, False, "", 0
    while i < len(row):
        ch = row[i]
        if ch == "\\":
            cur += row[i:i + 2]
            i += 2
            continue
        depth += {"{": 1, "}": -1}.get(ch, 0)
        if ch == "$":
            math = not math
        if ch == "&" and depth == 0 and not math:
            res.append(cur.strip())
            cur = ""
        else:
            cur += ch
        i += 1
    res.append(cur.strip())
    return res


def rows(p):
    with open(p, encoding="utf-8") as f:
        return [cells(ln) for ln in f if ln.strip() and not ln.startswith("%") and "&" in ln
                and not ln.startswith("\\multicolumn")]


def numv(c):
    c = c.replace("\\rlap{\\textsuperscript{\\dag}}", "").replace("\\textsuperscript{\\dag}", "")
    return c.replace("$", "").replace(",", "").replace("\\%", "").strip()


def without_stamp(p):
    with open(p, encoding="utf-8") as f:
        return re.sub(r"_Generated \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\._", "_Generated <time>._", f.read())


def main():
    skip_algebra, skip_build = "--skip-algebra" in sys.argv, "--skip-build" in sys.argv
    out_dir = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(ROOT, "output")
    print(f"Python {sys.version.split()[0]}; folder {ROOT}")

    # 1. regenerate in a temporary copy
    tmp = tempfile.mkdtemp(prefix="pm_reproduce_")
    try:
        work = os.path.join(tmp, "pkg")
        shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns("output", "__pycache__"))
        before = {d: tree(os.path.join(work, NOTE, d)) for d in GEN_DIRS}
        logs, ok = [], True
        for g in GENERATORS:
            rc, t = run([os.path.join(NOTE, g)], cwd=work)
            logs.append(f"{g}: exit {rc}")
            ok &= rc == 0
        after = {d: tree(os.path.join(work, NOTE, d)) for d in GEN_DIRS}
        same = before == after
        rep_same = all(without_stamp(os.path.join(work, r)) == without_stamp(os.path.join(ROOT, r)) for r in REPORTS)
        n = sum(len(v) for v in after.values())
        step(f"1. Generated tables and numbers regenerated byte-identical ({n} files); sensitivity reports identical",
             ok and same and rep_same, "; ".join(logs))
        regen = os.path.join(work, NOTE)

        # 2. reduced tables
        full = rows(os.path.join(regen, "generated", "tab_thresholds_rows.tex"))
        red = rows(os.path.join(ROOT, NOTE, "generated_reduced", "tab_thresholds_rows_reduced.tex"))
        ok2 = [[r[i] for i in (0, 1, 2, 3, 5, 6, 8)] for r in full] == red and len(red) == 12
        conv = [r for r in rows(os.path.join(regen, "generated", "tab_step_conventions_rows.tex"))
                if r[0] == "Given $P$"]
        given = rows(os.path.join(ROOT, NOTE, "generated_reduced", "tab_step_given_rows.tex"))
        ok2 &= [r[:5] + r[6:] for r in conv] == given and len(given) == 4
        step("2. Reduced tables equal the full tables with the documented columns dropped", ok2)

        # 3. the paper's inputs
        ok3 = all(tree(os.path.join(ROOT, PAPER, d)) == after[d] for d in GEN_DIRS)
        g = os.path.join(ROOT, PAPER, "generated_pub")
        a = rows(os.path.join(regen, "generated_rc2", "tab_thresholds_rows_rc2.tex"))
        b = rows(os.path.join(g, "tab_thresholds_rows_pub.tex"))
        t2 = [[numv(c) for c in r] for r in a] == [[numv(c) for c in r] for r in b] and len(a) == 12
        a = rows(os.path.join(regen, "generated_reduced", "tab_step_given_rows.tex"))
        b = rows(os.path.join(g, "tab_step_rows_pub.tex"))
        t3 = [[r[1]] + [numv(c) for c in r[2:]] for r in a] == [[r[0]] + [numv(c) for c in r[1:]] for r in b]
        a = rows(os.path.join(regen, "generated", "tab_bands_rows.tex"))
        b = rows(os.path.join(g, "tab_bands_rows_pub.tex"))
        t4 = [[numv(c) for c in r] for r in a] == [[numv(c) for c in r] for r in b] and len(a) > 0
        step("3. The paper's generated inputs equal the regenerated ones; Tables 2, 3 and 4 equal the regenerated "
             "values", ok3 and t2 and t3 and t4, f"copies {ok3}; Table 2 {t2}; Table 3 {t3}; Table 4 {t4}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 4. tests and independent checks (read only)
    for d, f in (("m03_rc3", "test_m03.py"), ("m03_rc3", "test_m03_rc2_eligibility.py"), ("m03_rc3", "test_m03_rc3.py"),
                 ("m03_pe5_r2", "test_pe5r2_referee_corrections.py")):
        t0 = time.time()
        rc, t = run(["-m", "unittest", os.path.join(d, "tests", f)], cwd=ROOT)
        ran = re.findall(r"Ran \d+ tests? in [\d.]+s", t)
        step(f"4. Unit tests {f} ({time.time() - t0:.0f} s)", rc == 0, (ran[-1] if ran else t.strip()[-300:]))
    for f in ("m03_independent_check.py", "m03_rc2_independent_sensitivity_check.py"):
        rc, t = run([os.path.join("m03_rc3", "verification", f)], cwd=ROOT)
        step(f"4. Independent check {f}", rc == 0, t.strip().splitlines()[-1] if t.strip() else "")

    # 5. algebra review
    if skip_algebra:
        print("[SKIP] 5. Algebra review (--skip-algebra)")
    else:
        ar = os.path.join("m03_rc3", "verification", "algebra_review")
        with open(os.path.join(ROOT, ar, "OUTPUT_2026-12-04.txt"), encoding="utf-8") as f:
            recorded = dict(re.findall(r"=== (\S+) ===\n(.*?)(?=\n=== |\Z)", f.read(), re.S))
        for s in ("sym_check.py", "partA_sw.py", "brute.py"):
            t0 = time.time()
            rc, t = run([os.path.join(ar, s)], cwd=ROOT, timeout=3600)
            step(f"5. Algebra review {s} ({time.time() - t0:.0f} s): output identical to the recorded output",
                 rc == 0 and t.strip() == recorded.get(s, "").strip())

    # 6. build
    if skip_build:
        print("[SKIP] 6. Paper build (--skip-build)")
    else:
        os.makedirs(out_dir, exist_ok=True)
        pdf = os.path.join(out_dir, "paper.pdf")
        rc, t = run([os.path.join(PAPER, "build_publication.py"), "--release-form", "--no-record", "--out", pdf],
                    cwd=ROOT)
        summary = [ln for ln in t.splitlines() if ln.startswith("pages=") or ln.startswith("RESULT")]
        step(f"6. Paper built: {pdf}", rc == 0 and os.path.exists(pdf), "; ".join(summary) or t.strip()[-400:])

    ok = all(results)
    print(f"\nOVERALL: {'PASS' if ok else 'FAIL'} ({sum(results)} of {len(results)} steps passed)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
