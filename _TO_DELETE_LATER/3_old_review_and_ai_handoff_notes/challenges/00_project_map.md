# 00 — Project map (Round 3, fresh eyes)

Reviewer: Claude Opus 5.5, 16 Oct 2026. Sources: files read directly. review/, review_v2/, fix/ NOT opened.

## 1. Repository status
- Not a git repository (`git rev-parse HEAD` → fatal). No commit history, no diffs, no authorship trail. Every "commit" mentioned in CONTEXT_HANDOFF.md §13.19–13.25 is unverifiable.
- All directories are read-only (r-x); files are rw.
- Paper under review: `docs/paper/paper_unified_anonymized.tex` (517 lines, IEEEtran 10pt conference class, modified 16 Oct 02:34). Named twin `paper_unified_m1_m2.tex` (same text + author block, minus one subsection). Older M1-only `paper.tex` (12 Oct). Bibliography `docs/paper/references.bib`. Figures `docs/paper/figures/*.png` (4 PNGs, raster). No compiled PDF of the unified paper in the repo; `pdflatex` not installed on this machine, so page count is unknown.
- Submission zips `paper_*_submission.zip` dated 15 Oct 21:10 — older than the .tex files (16 Oct 02:34), i.e. stale.

## 2. Code modules
| File | Lines/size | Role |
|---|---|---|
| src/ampmetric.py | 18 KB | metrics G, A, D, R, F, R̃; block bootstrap; closed forms; SQLite path; `StreamingDispersionTracker` |
| src/ampsim.py | 7 KB | reference simulators (AR(1), Lee/Chen orders, refill, fan-out, G/G/1, nested retries) |
| src/m1sim.py | 9.8 KB | tick-based M1 simulator clients→cache→pooler→DB |
| src/m2sim.py | 412 lines | tick-based M2 retry simulator; policies fail_fast, immediate, fixed, exponential_jitter, retry_budget, load_shedding, bullwhip_guard, and re-implementations named "breakwater", "dagor", "codel" |
| testbed/tb.py | 16.5 KB | M1 real-stack app + Poisson load generator (Redis, PgBouncer, PostgreSQL), Python threads |
| testbed/tb_m2.py | 23 KB | M2 real-stack retry harness (statement_timeout, sleep/compute workloads, wait-event sampler, write_oltp mode) |
| testbed/run_matrix.py, run_m2_matrix.py | | matrix orchestration |
| testbed/aggregate.py, aggregate_m2.py | | build realstack tables/figures from `summary.json` |
| testbed/docker-compose.yml, init.sql, userlist.txt | | container stack (redis:7-alpine, postgres:16, edoburu/pgbouncer) |
| experiments/run_m1_matrix.py, run_m2_matrix.py, run_overload_baselines.py, run_sensitivity_sweeps.py | | simulation experiment drivers |
| tests/test_validation_suite.py (141), test_m1_selfcheck.py (40), test_m2_selfcheck.py (14), test_phase1_fixes.py (11) | | 206 checks total |
| run_tests.py, reproduce.py | | runners / CLI |

## 3. How to build / run / test (verified in scratch copy)
- `pip install -r requirements.txt` (numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2, psycopg2-binary 2.9.13, redis 8.1.0): installs on macOS/Python 3.14.2.
- `python run_tests.py` → 141 + 40 + 14 + 11 = **206 checks, all PASS, exit 0** (E4).
- Real-stack runs need Docker services on ports 6380/5433/6433.

## 4. Raw data and result folders
| Folder | Content | Notes |
|---|---|---|
| testbed/runs/{A,B,C,D}/*/ | 40 M1 cells: `counts.npz`, `meta.json`, `summary.json`; `progress.log` | events files deleted after binning; per-tick counts survive |
| testbed/runs_m2/{A,B}/*/ | 15 M2 cells (A: 5×seed101; B: 5×seeds101,102) | **meta says 10 s runs, 5 s warm-up → 50 analysed ticks; every summary has `var_L3 = 0.0`, `success_rate = 0.0`, `total_timeouts = 0`, `wait_event_profile = {}`; L3 counts all zero** (see 03_evidence_integrity) ; files re-written 16 Oct 01:36 |
| results/ | first aggregation (3-seed sims, realstack tables, figures) | dated 15 Oct 22:47–22:51 |
| results_v2/ | 5-seed sim re-runs, baselines, sensitivity, re-aggregated realstack tables, `README_testbed_status.md` | dated 15–16 Oct |
| archive/ | legacy copies of early code and results | not used |

## 5. Run provenance (from meta.json t_start and progress.log)
- M1 Stage B (12 cells) and Stage D (10 cells): 10 Oct 2026 19:04–20:24 UTC, plus Stage A coalesce/refresh-ahead s1 (20:29–20:31). CONTEXT_HANDOFF §7 says these ran in a 1-CPU, ~4 GB Ubuntu sandbox **without Docker** (native apt services).
- M1 Stage A (10 cells) and Stage C (6 cells): 11 Oct 2026 12:44–13:26 UTC; CONTEXT_HANDOFF §12/13.3 says local Windows 11 + Docker Desktop (Ryzen 9 6900HS, 16 GB).
- → **Two different machines/OS/deployment modes inside one results table**; the paper says "dedicated hardware".
- M2 real-stack: directories dated 12 Oct; meta/summary/counts files rewritten 16 Oct 01:36.

## 6. Hardware stated
- Paper: "dedicated hardware", "containerized", "96 concurrent client workers"; Limitations: "1,000-row relation".
- README / config/system_env.json: Windows 11, AMD Ryzen 9 6900HS (8C/16T), 15.24 GB RAM, Docker Desktop, Python 3.14.7.
- CONTEXT_HANDOFF §7: sandbox Ubuntu 24.04, 1 CPU core, ~4 GB RAM, no Docker (where B and D were run).
- testbed init: `items` table with 400 rows (M1, handoff §4.7) / 200 keys (M2 meta `n_keys: 200`) — not 1,000.

## 7. Paper structure (anonymized tex)
Abstract; I Introduction (RQ1–RQ4, 8 contributions); II Mapping (Table I); III Metrics (R̃, streaming estimator, bootstrap); IV Theorems 1–3 (proofs of 1 and 3 marked "DRAFT - needs human verification"); V M1 (Fig. 1 sim, Table II real stack, Fig. 2); VI M2 (Fig. 3 sim, Table III real stack, Fig. 4, wait events, AQM, lead time, BullwhipGuard, write path); VII Related Work (Table IV baselines); VIII Limitations; IX Conclusion. No acknowledgements, no AI-use statement, no artifact-availability statement, no threats-to-validity section separate from Limitations.

## 8. Earlier-round artifacts present (not read yet)
review/ (7 files), review_v2/ (8 files), fix/ (4 files) — reserved for Phase 7.
