#!/usr/bin/env python3
"""M-03-RC3: the one presentation change to a printed number (referee point R2).

The M-03 generator (make_m03_tables.py, unchanged, its output identical to M-03's) prints the slope with twelve tranches
counted, m_12, to one decimal (\\nummtwelve = -11.7), while every other slope in the note has two decimals. This script
writes m03_rc3/note/generated_rc3/numbers_rc3.tex, which redefines \\nummtwelve with two decimals, computed from
m03_core. It stops if:
  - the recomputed value does not round to the M-03 macro at one decimal (the number itself must not change);
  - another slope macro in generated/numbers.tex does not have two decimals.
The referee suggested "-11.70". The value is -11.7146 cents, so two decimals give -11.71, not -11.70; the script prints
what the model gives.
Run from Project_M: .venv/Scripts/python.exe -I -B m03_rc3/note/make_m03_rc3_numbers.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "m03_rc3", "models"))
sys.path.insert(0, ROOT)
import m03_core as m  # noqa: E402

OUT = os.path.join(HERE, "generated_rc3", "numbers_rc3.tex")


def main():
    gen = open(os.path.join(HERE, "generated", "numbers.tex"), encoding="utf-8").read()
    mac = dict(re.findall(r"\\newcommand\{\\num(\w+)\}\{([^}]*)\}", gen))
    dS = m.d_S()
    m12 = float(m.slope(12, dS)) * 100
    two, one = f"{m12:.2f}", f"{m12:.1f}"
    if one != mac["mtwelve"]:
        sys.exit(f"m_12 at one decimal is {one}, but generated/numbers.tex has {mac['mtwelve']}")
    others = {k: v for k, v in mac.items() if k.startswith("m") and k != "mtwelve"}
    bad = {k: v for k, v in others.items() if not re.fullmatch(r"-?\d+\.\d\d", v)}
    if bad:
        sys.exit(f"slope macros without two decimals: {bad}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("% derived by m03_rc3/note/make_m03_rc3_numbers.py from m03_rc3/models/m03_core.py; do not edit\n"
                "% R2: the slope with twelve tranches counted, printed to two decimals like the other slopes "
                f"({', '.join(sorted(others))}).\n"
                f"% generated/numbers.tex (identical to M-03's) prints it to one decimal ({mac['mtwelve']}); the value is unchanged.\n"
                f"\\renewcommand{{\\nummtwelve}}{{{two}}}\n")
    print(f"m_12 = {m12:.6f} cents; written \\nummtwelve = {two} (was {mac['mtwelve']}) to {os.path.relpath(OUT, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
