"""
check_paper.py - Static checks of docs/paper/paper_revised.tex (no LaTeX installation needed).

Checks: every number macro used is defined in numbers.tex; every \\cite key exists in references.bib;
every \\input file and \\includegraphics figure exists; braces are balanced; no leftover phrases that the
Round-3 review flagged (DRAFT, "dedicated hardware", token bucket, eBPF claims, ...).

    python experiments/check_paper.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

PAPER_DIR = Path(__file__).resolve().parent.parent / "docs" / "paper"
TEX = PAPER_DIR / "paper_revised.tex"

BUILTIN = {
    "documentclass", "usepackage", "graphicspath", "newtheorem", "input", "begin", "end", "title", "author",
    "IEEEauthorblockN", "IEEEauthorblockA", "maketitle", "section", "subsection", "label", "ref", "cite", "emph",
    "textbf", "texttt", "textsc", "item", "caption", "centering", "includegraphics", "columnwidth", "textwidth",
    "toprule", "midrule", "bottomrule", "multicolumn", "setlength", "tabcolsep", "resizebox", "bibliographystyle",
    "bibliography", "noindent", "operatorname", "frac", "sum", "tilde", "bar", "le", "ge", "approx", "to", "times",
    "lambda", "Lambda", "Theta", "sigma", "mu", "rho", "alpha", "tau", "pm", "bmod", "vs", "infty", "ldots",
    "text", "mathcal", "quad", "left", "right", "hfill", "and", "url", "footnote", "ddot", "o", "textit",
    "linewidth", "cdot", "dots", "i", "S", "Delta",
}
BANNED = [r"DRAFT", r"dedicated hardware", r"(?<!not a )[Tt]oken[- ][Bb]ucket", r"eBPF", r"(?<!not publicly )pre-registered", r"Supremacy",
          r"violently", r"40P01", r"382", r"10\.57", r"first closed-form", r"1,000-row relation", r"we prove", r"We prove"]


def main() -> int:
    tex = TEX.read_text(encoding="utf-8")
    body = "\n".join(re.split(r"(?<!\\)%", l)[0] for l in tex.splitlines())  # drop comments, keep \%
    problems = []

    numbers = (PAPER_DIR / "numbers.tex").read_text(encoding="utf-8") if (PAPER_DIR / "numbers.tex").exists() else ""
    defined = set(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}", numbers))
    used = set(re.findall(r"\\([A-Za-z]+)", body))
    unknown = sorted(u for u in used - BUILTIN - defined if u[0].isupper() and u not in {"IEEEkeywords"})
    for u in unknown:
        problems.append(f"undefined macro \\{u}")

    bib = (PAPER_DIR / "references.bib").read_text(encoding="utf-8")
    keys = set(re.findall(r"@\w+\{([^,]+),", bib))
    for group in re.findall(r"\\cite\{([^}]*)\}", body):
        for k in group.split(","):
            if k.strip() not in keys:
                problems.append(f"missing bib key {k.strip()}")

    for f in re.findall(r"\\input\{([^}]*)\}", body):
        p = PAPER_DIR / (f if f.endswith(".tex") else f + ".tex")
        if not p.exists():
            problems.append(f"missing \\input file {p.name}")
    gp = re.search(r"\\graphicspath\{\{([^}]*)\}\}", body)
    gdir = PAPER_DIR / (gp.group(1) if gp else "")
    for f in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]*)\}", body):
        if not (gdir / f).exists():
            problems.append(f"missing figure {gdir.name}/{f}")

    depth = 0
    for i, ch in enumerate(body):
        if ch == "{" and (i == 0 or body[i - 1] != "\\"):
            depth += 1
        elif ch == "}" and (i == 0 or body[i - 1] != "\\"):
            depth -= 1
            if depth < 0:
                problems.append("unbalanced closing brace")
                depth = 0
    if depth != 0:
        problems.append(f"unbalanced braces (depth {depth} at end)")
    if body.count("\\begin{") != body.count("\\end{"):
        problems.append("begin/end count mismatch")

    for pat in BANNED:
        for m in re.finditer(pat, body):
            line = body[:m.start()].count("\n") + 1
            problems.append(f"flagged phrase '{m.group(0)}' at line {line}")

    # provenance (review P1.13 / C-14): every macro's source must be a result file under results_v3/ that exists;
    # a secondary "+ config/..." source (configured values for runs without metadata) must exist too
    root = PAPER_DIR.parent.parent
    for name, src in re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{.*\} % (.+)$", numbers, flags=re.M):
        parts = [p.strip().split(" (")[0] for p in src.split(" + ")]
        if not parts[0].startswith("results_v3/"):
            problems.append(f"macro \\{name}: source {parts[0]} is not under results_v3/")
        for p in parts:
            if not (root / p).exists():
                problems.append(f"macro \\{name}: source file {p} does not exist")

    used_numbers = len([u for u in used if u in defined])
    print(f"macros used from numbers.tex: {used_numbers}; cite keys: {len(set(k.strip() for g in re.findall(r'\\cite\{([^}]*)\}', body) for k in g.split(',')))}")
    for p in problems:
        print("PROBLEM:", p)
    print("OK" if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
