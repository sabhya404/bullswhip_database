# Phase 6 — Final Submission Checklist

Verifies: reference list, formatting/page limit, anonymity, reproducibility/ethics checklist, and abstract↔results↔conclusion consistency.
**Tagging:** VERIFIED / INFERRED / UNVERIFIED. Venue calibration: USENIX ATC / ACM SoCC / VLDB (plus the mid-tier options discussed in §7).

---

## 1. Reference list — VERIFIED (high-confidence; one bulk re-check recommended)

- `check_paper.py`: **all 23 cited keys exist in `references.bib` and are used; no missing/undefined citation** (VERIFIED, Phase 3).
- **10 references verified individually against arXiv/OpenAlex — all real:** the four recent arXiv entries (`mehan2026retry`, `lavi2026difftry`, `alvaro2025formal`, `xu2023bouncer`), the two uncited-but-recommended works (Whitt & You RQNA; MSF-Model), and the anchors `bronson2021metastable`, `huang2022` (OSDI), `vattani2015optimal`, `lindner2011bullwhip`. (Phase 4 + here.)
- The remaining ~27 entries are **canonical, well-known works** (Lee 1997, Chen 2000, Forrester, Dean "Tail at Scale", Leland, SRE book, CoDel, SEDA, Breakwater/Protego, Memcache, Heiss, Mönkeberg, …). No fabrication found; the author's bib hygiene is good.
- **To-do:** `xu2023bouncer` carries the author's own note "venue not listed on arXiv; cite the published version once confirmed" — resolve before submission. The bulk verifier rate-limited here, so re-run a full `verify_bibtex` once more before submission for completeness.

**Verdict: PASS** (no invented or mismatched references detected).

---

## 2. Formatting & page limit — CONCERNS (page count UNVERIFIED without a compile)

- **Format:** IEEEtran, 10pt, `conference`. This matches none of the example venues' house styles — ACM `sigconf` (ICPE/SoCC), PVLDB (VLDB), or IEEE conference (MASCOTS/SRDS/DSN) — so a **reformat is required** once a venue is chosen.
- **Abstract is ~454 words** (VERIFIED) and a single dense paragraph — roughly **2× the typical 150–250-word limit**. Must be cut and, ideally, broken up.
- **Float-heavy:** **14 tables (10 full-width `table*`) + 3 full-width figures = 17 floats** (VERIFIED). Combined with ~490 lines of dense body text and ~37 references, this is **very likely 12–15 pages** in IEEEtran 10pt — over a typical 8–12-page conference limit.
  - **Page count is UNVERIFIED:** no LaTeX toolchain is available in this environment, so I could not run `pdflatex`. This must be checked by compiling (`paper_revised_overleaf.zip` is provided). Treat "over limit" as a strong expectation, not a measured fact.
- **Fixes:** cut the abstract to ≤250 words; consolidate tables (e.g. merge the per-round/per-workload tables, move secondary tables to an appendix or supplementary); or target a venue with a higher page budget or a journal; or **split the paper** (M1 measurement vs M2 metastability) so each half fits.

**Verdict: LIKELY OVER LIMIT; abstract definitely over. Must verify by compiling against the chosen venue style.**

---

## 3. Anonymity — FAIL for double-blind venues

- **Title page is NOT anonymised** (VERIFIED, `paper_revised.tex:28–32`): `Sabhya Agarwal`, `agarwalsabhya44@gmail.com`, `Department of Artificial Intelligence and Data Science`.
- Additional de-anonymising links: the **Artifact section points to "the project repository"**; the README/repo carry the author name and a GitHub identity; and an **earlier preprint (ResearchGate DOI)** by the same author is referenced — all self-identifying.
- **Impact:** USENIX ATC, SoCC, VLDB, and most mid-tier options (ICPE, MASCOTS, SRDS, DSN) are **double-blind** → submitting as-is is an **automatic desk reject**. Single-blind venues, many workshops, and some journals are fine with the name.
- **Fixes (if double-blind):** anonymise the author block; replace the repo link with an anonymised artifact (e.g., anonymous.4open.science or an anonymised Zenodo); neutralise self-citations of the earlier preprint ("prior work [X]" not "our prior work"); scrub author identity from the artifact README.

**Verdict: FAIL for double-blind; PASS for single-blind/workshop/journal.**

---

## 4. Reproducibility / ethics checklist

**Reproducibility — STRONG, with gaps for artifact evaluation:**
- ✅ Committed raw data, deterministic pipeline, pinned deps, `run_tests.py`, `paper_numbers.py`, `check_paper.py` (all VERIFIED in Phases 2–3; every number regenerates).
- ❌ **No `LICENSE` file** (VERIFIED absent) and **no public archive / DOI** (Zenodo) yet — both flagged by the `[AUTHOR]` marker at `:505`. Artifact-evaluation tracks (ICPE badges, *SOSP/OSDI/ATC AE) require a public, licensed, archived artifact.
- ⚠️ **Live-stack results are not reproducible without Docker + external IMDb bulk data** (the committed raw data → tables path is reproducible; re-collecting is not). The paper should state the live-stack requirements explicitly in the artifact appendix.

**Ethics — PASS:**
- ✅ **AI-use disclosure present** (Acknowledgments) — increasingly required; the paper complies. Note: a few venues have specific AI-disclosure wording or restrictions on AI-drafted text — check the chosen venue's policy (the draft discloses AI help with "manuscript drafting," which some PCs scrutinise).
- ✅ No human subjects; no PII (IMDb is public, TPC-C synthetic). No dual-use or harm concerns.

**Unresolved `[AUTHOR]` to-dos in the draft (VERIFIED — 3 markers):**
1. `:6` — meta note ("items marked [AUTHOR] need a decision").
2. `:83` — **verify Lee et al.'s theorem numbering before citing theorem numbers.**
3. `:505` — **add a public archive (Zenodo DOI) and a license.**
These **must be resolved before submission.**

**Verdict: reproducibility strong but needs LICENSE + archive; ethics PASS; 3 author to-dos open.**

---

## 5. Abstract ↔ results ↔ conclusion consistency — PASS

- All three are **macro-backed and mutually consistent** (VERIFIED in Phase 3: `numbers.tex` regenerates identically; abstract reductions = body = conclusion).
- The only non-macro literals (Conclusion's "36.5%–55.7% (22.2%–54.4%)") are **currently correct** but hardcoded (finding P3-1) — a maintenance risk, not an inconsistency.
- The narrative is internally coherent: coalescing reduces variance (M1); unbudgeted retries collapse, budgets/shedding recover (M2); BullwhipGuard helps read-only but fails on TPC-C — stated consistently in abstract, body, and conclusion.

**Verdict: PASS.**

---

## 6. Phase 6 scorecard

| Checklist item | Verdict |
| :--- | :--- |
| Reference list exists / no fabrication | **PASS** (10 verified real; bulk re-check advised) |
| Formatting / page limit | **CONCERN** — abstract 2× over; ~17 floats → likely over page limit (compile to confirm) |
| Anonymity | **FAIL** for double-blind; PASS for single-blind/workshop/journal |
| Reproducibility | **STRONG**; needs LICENSE + public archive for artifact eval |
| Ethics / AI disclosure | **PASS** |
| Abstract↔results↔conclusion | **PASS** |

---

## 7. Where to submit (folded in)

The paper's profile — honest, reproducible **measurement + simulation**, combinational novelty, caching/pooling/retries/metastability — fits mid-tier/specialist venues far better than ATC/SoCC/VLDB. *(Venue scopes are stable facts; I am not quoting deadlines/acceptance rates, which change yearly and I cannot verify here — ask me to look up current CFPs for any of these.)*

**Best fits (realistic accept targets):**
- **ACM/SPEC ICPE** (Performance Engineering) — *top pick*: performance measurement/variance/overload with a strong **reproducibility/artifact-badge** culture, so the committed-data pipeline is a headline strength. (Double-blind → anonymise.)
- **MASCOTS** (Modeling, Analysis & Simulation of Computer/Telecom Systems) — the two simulators + real-stack measurement are its core.
- **SRDS** (Reliable Distributed Systems) — natural home for the M2 metastability half (the verified **MSF-Model** is SRDS 2024).
- **IEEE/IFIP DSN** and **ISSRE** — cascading failures / retry storms / metastability; both have experience/industry tracks friendlier to measurement.

**Database-leaning (if keeping the DB framing):** **EDBT** (below VLDB/SIGMOD); or a workshop — **DBTest** (SIGMOD) or **ADMS** (VLDB).

**Faster / lower novelty pressure:** workshops — **HotCloudPerf**, **CHEOPS** (EuroSys), or a HotOS/HotCloud-style venue for the bullwhip-framing "hot take" (several are single-blind → no anonymity gate).

**Journals (no page/novelty cliff, slower):** **ACM ToMPECS**, **Elsevier Performance Evaluation**, **IEEE TDSC** (dependability), **Software: Practice & Experience** / **JSS** (engineering-measurement).

**Structural options:**
- **Split**: M1 cache + C4 phase-assignment → a focused measurement paper (ICPE/MASCOTS); M2 metastability + overload control → a dependability paper (SRDS/DSN). Each is more cohesive alone.
- The reproducibility becomes a **headline asset** at ICPE/artifact-evaluated venues rather than a consolation.
