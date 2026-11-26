# Camera-Ready LaTeX Submission Package

This folder contains the complete, standalone camera-ready LaTeX source code, BibTeX bibliography, figures, and publication assets for the research paper:

> **Variance Amplification in Layered Database Workloads: Measuring the Bullwhip Effect and Evaluating Supply-Chain Mitigations**

---

## 1. Directory Structure

```text
docs/paper/
├── EXECUTIVE_SUMMARY.md # 2-minute mentor briefing & executive results summary
├── paper.tex            # Primary IEEE conference dual-column LaTeX source
├── references.bib       # Complete BibTeX bibliography (22 peer-reviewed citations)
├── README.md            # Compilation and submission guide (this file)
└── figures/
    ├── m1_curves.png        # Simulation aggregation curves (108 matrix runs)
    └── realstack_curves.png # Real-stack empirical curves across Stages B, D, A
```

---

## 2. Compilation Instructions

### Method A: Overleaf (Zero-Install, Recommended)
1. Select the `docs/paper` directory and compress it into a ZIP file (`paper.zip`).
2. Go to [Overleaf](https://www.overleaf.com/) and click **New Project** $\rightarrow$ **Upload Project**.
3. Upload `paper.zip`. Overleaf automatically selects `paper.tex` and compiles it with full dual-column formatting, mathematics, figures, and citations in one click.

### Method B: Local CLI (TeX Live / MiKTeX / MacTeX)
Open a terminal in `docs/paper/`:

```bash
# Option 1: Using latexmk (Automated multi-pass build)
latexmk -pdf paper.tex

# Option 2: Standard pdflatex + bibtex sequence
pdflatex paper.tex
bibtex paper
pdflatex paper.tex
pdflatex paper.tex
```

The resulting `paper.pdf` is fully camera-ready.

---

## 3. Recommended Publication Venues

The paper combines theoretical queueing/supply-chain bounds with real-stack containerized benchmarks (Redis 7 + PgBouncer 1.26 + PostgreSQL 16), making it well-suited for top systems, databases, and applied computing venues:

| Venue Category | Recommended Conferences & Journals | Why It Fits |
|---|---|---|
| **Top Systems & Performance** | **ACM EuroSys, USENIX ATC, ACM SIGMETRICS** | Rigorous measurement of multi-tier variance, queueing limits, and real-stack mitigation. |
| **Top Database Systems** | **IEEE ICDE, ACM SIGMOD (Reproducibility / Applied), VLDB** | Focus on connection pooling, cache stampedes, and PostgreSQL engine behavior under Zipf skew. |
| **Broad IEEE Computing** | **IEEE Access, IEEE Transactions on Cloud Computing (TCC)** | Complete empirical discovery refuting Lee Theorem 3, ideal for high-impact IEEE journal submission. |
| **Specialized Reliability** | **IEEE DSN, ACM SoCC (Symposium on Cloud Computing)** | Focus on metastable degradation and mitigation under production-like cache flushes. |

---

## 4. Submission Checklist

- [x] Abstract and Keywords included.
- [x] Mathematical proofs and derivations formatted in AMS-LaTeX (`\tilde{R}`, Renewal-Reward model, Lee/Chen bounds).
- [x] All 40 real-stack experimental cells synthesized in Table II.
- [x] High-resolution figures embedded in `figures/`.
- [x] Refutation of Lee et al. (1997) Theorem 3 ("The Staggering Breakdown") clearly presented in Section VIII.
- [x] Primary author Sabhya Agarwal configured in `\author{...}` block of `paper.tex` (co-author/mentor placeholder ready for later addition).
