#!/usr/bin/env python3
"""Clean build of the paper: the M-03-PE5-R2 internal proof, or with --release-form the same paper without the
internal-proof marks (candidate_marks.tex is then not copied; nothing else differs).

Copies the source, bibliography, bibliography style and the five generated folders of this directory into a
fresh temporary directory, runs pdflatex, bibtex, pdflatex, pdflatex (and further pdflatex passes, up to three,
while LaTeX asks for a rerun), checks the logs, copies the PDF to m03_pe5_r2/PROJECT_M_PE5R2_INTERNAL_PROOF.pdf (or to
--out) and writes m03_pe5_r2/records/BUILD_LOG_PE5R2.txt plus the full TeX and BibTeX logs in
m03_pe5_r2/records/compile_logs/. The PDF is reproducible: SOURCE_DATE_EPOCH and FORCE_SOURCE_DATE fix its dates and
document id, so two builds from the same files give the same bytes.

Fails on: a non-zero exit status, an undefined reference or citation, a missing file, a multiply defined label,
an overfull box, a BibTeX warning or error, or a pending rerun request.
Run from Project_M: .venv/Scripts/python.exe -I -B m03_pe5_r2/PROJECT_M_PUBLICATION_SOURCE/build_publication.py
        [--out PDF] [--no-record] [--release-form]
Set MIKTEX_BIN to the MiKTeX binary folder if pdflatex is not on PATH.
"""
import datetime
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PE5R2 = os.path.abspath(os.path.join(HERE, ".."))
REC = os.path.join(PE5R2, "records")
BIN = os.environ.get("MIKTEX_BIN", os.path.join(os.path.expanduser("~"), "AppData", "Local", "Programs", "MiKTeX",
                                                "miktex", "bin", "x64"))
STEM = "project_m_publication"
FILES = (STEM + ".tex", STEM + ".bib", "project_m_econ.bst", "declarations.tex")
MARKS = "candidate_marks.tex"
DIRS = ("generated", "generated_reduced", "generated_rc2", "generated_rc3", "generated_pub")
EPOCH = "1797379200"  # 2026-12-16T00:00:00Z, the date of this revision (batch 15; page 1 states it)


def tool(name):
    p = os.path.join(BIN, name + ".exe")
    return p if os.path.exists(p) else name


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _home_pattern():
    """Regex for the home directory in any spelling TeX may log it (either slash, 8.3 short name, and TeX's
    79-column line wrapping inside the path). Nothing user-specific is written into this file."""
    pats = []
    for h in {os.path.expanduser("~"), os.environ.get("USERPROFILE", "")}:
        if h:
            for v in {h, h.replace("\\", "/")}:
                pats.append("\n?".join(re.escape(c) for c in v))
    short = os.environ.get("TEMP", "")
    m = re.match(r"^([A-Za-z]:\\Users\\[^\\]+)", short)
    if m:
        for v in {m.group(1), m.group(1).replace("\\", "/")}:
            pats.append("\n?".join(re.escape(c) for c in v))
    return re.compile("|".join(sorted(pats, key=len, reverse=True)), re.I) if pats else None


HOME_RE = _home_pattern()


def scrub(text):
    """Replace the home directory in logs by <HOME> before they are written to the project."""
    return HOME_RE.sub("<HOME>", text) if HOME_RE else text


def run(cmd, cwd):
    env = dict(os.environ, SOURCE_DATE_EPOCH=EPOCH, FORCE_SOURCE_DATE="1")
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    return r.returncode, r.stdout + r.stderr


def main():
    out_pdf = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(
        PE5R2, "PROJECT_M_PE5R2_INTERNAL_PROOF.pdf")
    release_form = "--release-form" in sys.argv
    record = "--no-record" not in sys.argv
    assert datetime.datetime.fromtimestamp(int(EPOCH), datetime.timezone.utc).date() == datetime.date(2026, 12, 16)
    tmp = tempfile.mkdtemp(prefix="m03_pe5_r2_build_")
    log = [f"M-03-PE5-R2 clean build ({"release form, without the internal-proof marks" if release_form else "internal proof"}), {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
           "fresh temporary directory (in the system temp folder); SOURCE_DATE_EPOCH=" + EPOCH]
    for f in FILES + (() if release_form else (MARKS,)):
        shutil.copy2(os.path.join(HERE, f), tmp)
        log.append(f"source {f} sha256 {sha(os.path.join(HERE, f))}")
    for d in DIRS:
        os.makedirs(os.path.join(tmp, d))
        for f in sorted(os.listdir(os.path.join(HERE, d))):
            shutil.copy2(os.path.join(HERE, d, f), os.path.join(tmp, d, f))
            log.append(f"{d}/{f} sha256 {sha(os.path.join(HERE, d, f))}")
    ok = True
    latex = [tool("pdflatex"), "-interaction=nonstopmode", "-halt-on-error", STEM + ".tex"]
    steps = [latex, [tool("bibtex"), STEM], latex, latex]
    for cmd in steps:
        rc, out = run(cmd, tmp)
        log.append(f"{os.path.basename(cmd[0])} rc={rc}")
        if rc != 0:
            ok = False
            log.append(out[-3000:])
            break
    texlog = open(os.path.join(tmp, STEM + ".log"), encoding="latin-1").read()
    extra = 0
    while ok and extra < 3 and re.search(r"Rerun to get|Label\(s\) may have changed|rerun LaTeX", texlog, re.I):
        rc, out = run(latex, tmp)
        extra += 1
        log.append(f"pdflatex (rerun {extra}) rc={rc}")
        texlog = open(os.path.join(tmp, STEM + ".log"), encoding="latin-1").read()
    blgp = os.path.join(tmp, STEM + ".blg")
    blg = open(blgp, encoding="latin-1").read() if os.path.exists(blgp) else ""
    undefined = re.findall(r"(?:Citation|Reference) `[^']+' (?:on page \d+ )?undefined", texlog)
    missing = re.findall(r"No file [^\s]+", texlog)
    multiply = re.findall(r"Label `[^']+' multiply defined", texlog)
    overfull = re.findall(r"Overfull \\[hv]box \(([\d.]+)pt too [a-z]+\)[^\n]*", texlog)
    underfull = len(re.findall(r"Underfull \\[hv]box", texlog))
    rerun = bool(re.search(r"Rerun to get|Label\(s\) may have changed", texlog))
    pages = re.search(r"Output written on .*?\((\d+) pages", texlog)
    bibwarn = re.findall(r"Warning--.*|error message", blg)
    log.append(f"pages={pages.group(1) if pages else '?'} undefined={len(undefined)} missing={len(missing)} "
               f"multiply_defined={len(multiply)} overfull_box={len(overfull)} rerun_pending={rerun} "
               f"bibtex_warnings={len(bibwarn)} underfull_box(info)={underfull}")
    for u in undefined + missing + multiply + bibwarn + [o for o in overfull]:
        log.append("   " + u)
    if undefined or missing or multiply or overfull or bibwarn or rerun:
        ok = False
    pdf = os.path.join(tmp, STEM + ".pdf")
    if os.path.exists(pdf):
        shutil.copy2(pdf, out_pdf)
        log.append(f"{os.path.basename(out_pdf)} sha256 {sha(out_pdf)}")
    else:
        ok = False
    log.append("RESULT: " + ("PASS" if ok else "FAIL"))
    if record:
        os.makedirs(os.path.join(REC, "compile_logs"), exist_ok=True)
        for ext in (".log", ".blg"):
            p = os.path.join(tmp, STEM + ext)
            if os.path.exists(p):
                txt = open(p, encoding="latin-1").read()
                txt = scrub(txt.replace(tmp, "<BUILD>").replace(tmp.replace("\\", "/"), "<BUILD>"))
                with open(os.path.join(REC, "compile_logs", STEM + ext), "w", encoding="utf-8", newline="\n") as f:
                    f.write(txt)
        with open(os.path.join(REC, "BUILD_LOG_PE5R2.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(scrub("\n".join(log)) + "\n")
    print(scrub("\n".join(log)))
    shutil.rmtree(tmp, ignore_errors=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
