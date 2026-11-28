# Audit Summary — Bullwhip-Style Variance Amplification in Cache–Pooler–Database Pipelines

**Audited artifact:** `docs/paper/paper_revised.tex` + full code/data repository (branch `v2`)
**Audit date:** 2026-11-28 · **Auditor role:** senior DB researcher / code auditor / strict reviewer
**Phase reports:** [PHASE1](PHASE1_project_map.md) · [PHASE2](PHASE2_code_audit.md) · [PHASE3](PHASE3_paper_consistency.md) · [PHASE4](PHASE4_novelty.md) · [PHASE5](PHASE5_reviews.md) · [PHASE6](PHASE6_checklist.md)
**Venue calibration:** USENIX ATC / ACM SoCC / VLDB (example top venues), with mid-tier options in §4.

---

## Verdict in one paragraph

This is an **unusually honest, reproducible, and well-engineered** piece of work. The code runs, **all 218 automated checks pass**, every number in the paper **regenerates bit-identically** from committed data, the references are **real**, and the paper **actively withdraws** its own earlier overclaims and reports **negative results** about its own method. There is **no fabrication, no hidden data leakage, and no rigged baseline** — the integrity is a genuine strength. The problem is **not correctness; it is novelty, significance, scale, and submission-readiness.** The contributions are a *combination* of established ideas (coalescing, TTL jitter, retry budgets, admission control, the Fano/index-of-dispersion metric, metastability); the single most interesting new result is simulation-only; the central overload interaction is never actually measured; and the draft is **not anonymised**, **over its likely page budget**, and **missing a license/archive**. As-is, it is **not ready for a top-venue submission**, but it is close to ready for a **measurement/dependability venue or workshop** after a focused revision.

---

## Top 10 issues, ranked by severity

| # | Severity | Issue | Where | Fix |
| :-- | :--- | :--- | :--- | :--- |
| 1 | **Critical (gating)** | **Not anonymised** — author name + email on title page, repo link in Artifact section, self-citation of an earlier preprint. Auto desk-reject at any double-blind venue (ATC/SoCC/VLDB/ICPE/MASCOTS/SRDS/DSN). | `paper_revised.tex:28–32`, `:505` | Anonymise author block; anonymous artifact link; neutralise self-citations. (N/A for single-blind/workshops.) |
| 2 | **High** | **Novelty/significance below the full-paper bar.** Contributions are a combination of established ideas; the metric `R̃` is a thinning-normalised **index of dispersion** whose closest modern line (**Whitt & You RQNA**) is **uncited**. | Phase 4, Phase 5 | Foreground the genuinely-new pieces (C4 phase-assignment; C2 FPR/power rigor); cite+position vs IDC/RQNA and MSF-Model; or retarget venue. |
| 3 | **High** | **The central overload result is not measured.** The utilisation × coalescing interaction is un-estimable because every high-util no-coalescing run overloads; the headline is an *outcome report*, not a controlled contrast. | Phase 2 (F3), Phase 5 | Make the load generator non-blocking (async/multiproc) so high-util no-coalescing runs are valid; sweep pool/λ. |
| 4 | **High** | **Scale / external validity.** Round 1: 2–3 seeds, two machines, two clocks, post-hoc validity rule. Round 2: 5 seeds, one laptop. No multi-node; shallow contention. | README, Phase 2/5 | More seeds; ≥2 hosts; report hardware/version sensitivity. |
| 5 | **Med–High** | **"IMDb/TPC-C" access popularity is synthetic Zipf, not empirical** (`empirical_imdb_weights=False`); query content is real but prose implies empirical access. Credibility gap for a DB audience. | `tb_benchmarks.py:143–149` (P2-4) | Flip the flag and re-run, or re-label precisely as "real schema/queries, synthetic Zipf access." |
| 6 | **Med–High (gating per venue)** | **Length.** Abstract ~454 words (≈2× limit, one paragraph); **14 tables + 3 full-width figures** → very likely **over the page limit** (not compilable here to confirm). | Phase 6 | Cut abstract to ≤250 words; consolidate/appendix tables; or split the paper; verify by compiling. |
| 7 | **Medium** | **Flagship novel result (C4 phase-assignment) is simulation-only, unconfirmed on hardware** (the real stack found `slot`/`slot-x17` indistinguishable). | Phase 4/5 | Confirm the sign-flip on the real stack at refetch latency ≥2 ticks and a utilisation where backlog bites. |
| 8 | **Medium (gating for artifact eval)** | **No LICENSE, no public archive/DOI; 3 unresolved `[AUTHOR]` to-dos** (Lee theorem numbering; archive+license). | `:6`, `:83`, `:505`; repo | Add `LICENSE`; archive to Zenodo; resolve the `[AUTHOR]` markers. |
| 9 | **Medium** | **Related-work gaps** — Whitt & You RQNA (C2) and MSF-Model SRDS'24 (C5) uncited; both verified real. | Phase 4 | Add and position against both. |
| 10 | **Low–Medium** | **Coverage/robustness nits:** no offline test for the IMDb/TPC-C driver (`tb_benchmarks.py`); open-loop M1 / simplified M2 simulators; Conclusion has 4 hardcoded literal numbers (correct but not macros); pinned deps need Python ≥3.11 (no floor declared). | P2-7, P3-1, P2-1 | Add offline tests; keep stating model limits; macro-ise the Conclusion literals; declare the Python floor. |

*(Issues 2–4 are the acceptance-determining ones at a top venue; issues 1, 6, 8 are submission gates; the rest are quality.)*

### What is genuinely strong (do not "fix")
Reproducibility (committed raw data, deterministic pipeline, pinned env), numeric provenance (every number traced + regenerates), honesty (withdrawn-claims table, reported negative results, stated metric blind spots), real references, and genuinely real SQL (true IMDb 5-table joins, TPC-C `FOR UPDATE` row locks). These are differentiators — lead with them.

---

## What MUST be fixed before any submission

**Gating (submission is rejected without these):**
1. **Anonymise** everything if the venue is double-blind (issue 1).
2. **Resolve the 3 `[AUTHOR]` to-dos**, add a **LICENSE**, and a **public archive/DOI** (issues 8).
3. **Cut the abstract to ≤250 words** and **compile to confirm the page count**, then trim/consolidate tables to fit the chosen venue (issue 6).
4. **Fix the IMDb/TPC-C popularity labeling** (issue 5) — this is a correctness-of-claim issue, cheap to fix.

**Acceptance-determining (needed for a *top* venue; strongly recommended everywhere):**
5. **Actually measure the utilisation × coalescing interaction** (issue 3).
6. **Confirm the C4 phase-assignment result on hardware** (issue 7).
7. **Cite and position against IDC/RQNA and MSF-Model** (issues 2, 9).

---

## Submit / Do-Not-Submit recommendation

**To a top venue (USENIX ATC / ACM SoCC / VLDB), in current form: DO NOT SUBMIT.**
Reasoning: it would be **desk-rejected on anonymity** (issue 1) and, past that, **weak-rejected on novelty/significance and scale** (simulated panel: Weak Reject overall — reject-leaning at VLDB, borderline at ATC; Phase 5). The central systems result isn't measured (issue 3) and the paper is likely over length (issue 6). The integrity and reproducibility are excellent but do not, by themselves, clear a top-venue novelty bar.

**Recommended path (in order):**
1. **Do the gating fixes** (anonymise, license+archive, abstract/length, popularity labeling) — days of work.
2. **Do the two highest-leverage experiments** (measure the util×coalescing interaction; confirm C4 on hardware) and add the two related-work citations — this is the difference between "honest measurement study" and "a result."
3. **Then submit to a measurement/dependability venue where this is a realistic ACCEPT, not a top full-paper track.**

**Bottom line:** **Do not submit to a top venue yet.** After the gating fixes alone, it is **submittable to a workshop or a measurement/dependability conference**; after the two experiments as well, it becomes a **competitive mid-tier conference paper**.

---

## Where to submit (if not a top venue)

Scopes are stable; **deadlines/acceptance rates are not quoted** (they change yearly and were not verified here — ask me to look up current CFPs for any of these).

- **Best fits (realistic accept):** **ACM/SPEC ICPE** (top pick — performance measurement + artifact-badge culture rewards the reproducibility), **MASCOTS** (modeling+simulation+measurement), **SRDS** (metastability/M2 half; the cited-adjacent MSF-Model was SRDS'24).
- **Dependability angle:** **IEEE/IFIP DSN**, **ISSRE** (cascading failures, retry storms; experience/industry tracks).
- **Database-leaning:** **EDBT**, or workshops **DBTest** (SIGMOD) / **ADMS** (VLDB).
- **Fast / low novelty pressure:** workshops — **HotCloudPerf**, **CHEOPS** (EuroSys), HotOS/HotCloud-style (several single-blind → no anonymity gate).
- **Journals (no page/novelty cliff):** **ACM ToMPECS**, **Elsevier Performance Evaluation**, **IEEE TDSC**, **Software: Practice & Experience** / **JSS**.
- **Structural option:** **split** into a measurement paper (M1 + C4 → ICPE/MASCOTS) and a dependability paper (M2 → SRDS/DSN); each is more cohesive than the loosely-coupled joint framing.

---

## Audit integrity notes

- Nothing invented: every reference I introduced (Whitt & You RQNA, MSF-Model) and every paper citation I verified was checked against arXiv/OpenAlex (Phase 4). No DOI, number, or result was fabricated.
- Not independently verifiable in this environment (stated plainly): the **live-stack measurements** (no Docker/PostgreSQL/IMDb data — verified via committed raw data + deterministic aggregators instead), the **exact page count** (no LaTeX toolchain), an **exhaustive DBLP/Scholar proceedings sweep** (used arXiv/OpenAlex + web search), and **figure pixel-content** (verified byte-identical to committed result figures instead).
- No existing repository file was modified during this audit; all audit output is under `/audit`, plus one audit-authored test at `audit/phase2_checks/verify_core.py`.
