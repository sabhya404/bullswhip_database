# Hostile Program Committee Discovery (Round 2): 00_project_map.md
**Target Venue:** VLDB 2027 (Research Track) / ACM SIGMOD / USENIX OSDI  
**Review Committee:** 7 Senior Reviewers (15+ yrs experience each) + 1 Area Chair  
**Mandate:** Zero tolerance for hype, superficial analogies, unverified claims, or benchmark artifacts.  
**Audit Date:** 16 October 2026 (Post-Fix Revision Audit)

---

## 1. Project Overview & Updated Manuscripts
- **Canonical Manuscript:** `docs/paper/paper_unified_m1_m2.tex` (54,996 bytes, 478 lines)
  - **Title:** *A Unified Theory of Two-Sided Variance Amplification in Multi-Tier Databases: Forward Batching (M1) and Reverse Rationing Loops (M2)*
  - **Author:** Sabhya Agarwal (Email: `agarwalsabhya44@gmail.com`)
  - **Format:** IEEEtran conference format (10pt, 2-column, 9 pages)
- **Anonymized Submission Version:** `docs/paper/paper_unified_anonymized.tex` (56,128 bytes, 480 lines)
  - Includes expanded Section IV-B subsection: `Coalescing Overhead & Production Memory Bounds` (lines 336–338).
- **Precursor Manuscript:** `docs/paper/paper.tex` (34,789 bytes) - Initial M1-only preprint version.
- **Bibliography:** `docs/paper/references.bib` (9,747 bytes, 39 bibliographic entries, updated with Breakwater '20, DAGOR '18, SEDA '01).
- **Figures:** `docs/paper/figures/` (contains `m1_curves.png`, `realstack_curves.png`, `m2_curves.png`, `m2_realstack_curves.png`).
- **Project Documentation & Historical Logs:**
  - `README.md` (18,612 bytes) - Full Artifact Reproducibility Guide with CLI options.
  - `CONTEXT_HANDOFF.md` (118,358 bytes) - Comprehensive engineering and revision record.
  - `docs/paper/EXECUTIVE_SUMMARY.md` (8,698 bytes) - 4-page executive briefing.

---

## 2. Source Code Architecture (`src/`)
| Module | Size | Purpose & Core Mechanisms | Post-Fix Revisions (Round 1 -> Round 2) |
| :--- | :--- | :--- | :--- |
| `src/ampmetric.py` | 18,014 B | Core mathematical apparatus: Fan-Out-Invariant Dispersion Ratio ($\tilde{R}$), Welford-EWMA continuous online streaming estimator ($\tilde{R}_{\text{stream}}$), Circular Block Bootstrap, Fano factor, Poisson thinning baselines. | Added numerical zero guards (`eps=1e-12`); upgraded `StreamingDispersionTracker` to track running gain $\mathcal{G}_t$ and $c_{F,t}^2$ fan-out adjustment. |
| `src/m1sim.py` | 9,756 B | Forward batching discrete-event simulator: 9 caching policies (Identical TTL, Staggered, Jitter, Slot-aligned, Early refresh, Request coalescing/Singleflight), Zipf/Uniform arrival processes, multi-layer event recording ($L_0 \to L_3$). | Unaltered; validated against 40 self-check invariants. |
| `src/m2sim.py` | 18,861 B | Reverse rationing retry simulator: 10 retry & overload policies (`fail_fast`, `immediate`, `fixed`, `exponential_jitter`, `retry_budget`, `load_shedding`, `bullwhip_guard`, `breakwater`, `dagor`, `codel`), queue backlog dynamics, network lead-time scaling, ACID write-lock simulation. | Added Breakwater credit admission, DAGOR probability shedding, CoDel sojourn head drops, and patched denominator with `abs(1.0 - G)`. |
| `src/ampsim.py` | 7,195 B | Early prototype multi-tier queue simulator (precursor engine). | Unaltered prototype code. |

---

## 3. Physical Hardware Testbed (`testbed/`)
- **Container Infrastructure:** `testbed/docker-compose.yml`
  - PostgreSQL 16 Alpine (Port `5433:5432`)
  - Redis 7 Alpine (Port `6380:6380`)
  - PgBouncer 1.22 (`edoburu/pgbouncer:latest`, Port `6433:6433`, transaction pooling mode, `default_pool_size=8`, `max_client_conn=300`)
- **Schema & Database Size:** `testbed/init.sql`
  - Single table `items (id integer PRIMARY KEY, payload text NOT NULL)`
  - Population: Exactly 1,000 rows (`generate_series(0, 999)` with `md5` strings). Total footprint < 120 KB RAM.
- **Harness & Benchmark Drivers:**
  - `testbed/tb.py` (16,544 B): M1 real-stack testbed runner with 96 concurrent threaded workers, synchronized start epochs ($t_{\text{sched}}$), cache flushes, periodic/AR(1) workloads.
  - `testbed/tb_m2.py` (23,067 B): M2 real-stack testbed runner evaluating client retries, server-side cancellation via `statement_timeout = 80ms`, psycopg2 connection management, wait-event telemetry sampling via `pg_stat_activity`. Updated with warning logs on port 5433 connection failures.
  - `testbed/run_matrix.py` (5,450 B): Automated orchestration matrix for M1 (Stages A, B, C, D) with `--stage-c-seeds` CLI option.
  - `testbed/run_m2_matrix.py` (3,068 B): Orchestration matrix for M2 (Stages A, B). Updated docstrings matching 80 req/s, 80ms timeout.
  - `testbed/aggregate.py` & `aggregate_m2.py`: Parsing and Markdown/JSON generation. `aggregate_m2.py` updated to parse and report `var_L1`.

---

## 4. Experimentation & Reproduction Scripts (`experiments/`, `reproduce.py`)
- **Master Reproduction CLI:** `reproduce.py` (13,569 B)
  - Provides unified commands: `--verify`, `--sim-m1`, `--sim-m2`, `--sim-all`, `--tables`, `--figures`, `--testbed-m1`, `--testbed-m2`, `--baselines`, `--sensitivity`, `--guide`.
- **Experiment Suites:**
  - `experiments/run_m1_matrix.py`: M1 108-cell simulation grid.
  - `experiments/run_m2_matrix.py`: M2 225-cell simulation grid across 5 seeds.
  - `experiments/run_overload_baselines.py` (New in Round 2): 10-policy baseline comparison evaluating BullwhipGuard against Breakwater, DAGOR, CoDel, Retry Budget, and Fail Fast across 5 seeds (`results_v2/baselines/`).
  - `experiments/run_sensitivity_sweeps.py` (New in Round 2): 4-parameter sensitivity sweep ($\tau, C, L, K$) across 5 seeds (`results_v2/sensitivity/`).

---

## 5. Declarative Configurations (`config/`)
- `config/system_env.json`: Pinned CPU architecture (AMD Ryzen 9 6900HS 8C/16T, 16GB RAM) and OS metadata.
- `config/simulation_m1.json`: Pinned seeds `[101, 102, 103, 104, 105]`, $T=51,200$ ticks.
- `config/simulation_m2.json`: Pinned seeds `[101, 102, 103, 104, 105]`, $T=4,096$ ticks.
- `config/testbed_m1.json`: Pinned testbed stage configurations.
- `config/testbed_m2.json`: Pinned testbed stage configurations.

---

## 6. Test Suites & Verification Status
**Command:** `python run_tests.py` (Executed cleanly in 36.2s)
- **Mathematical Validation Suite (`tests/test_validation_suite.py`):**
  - **141 gated checks:** V1 (Identities), V2 (Lee Thm 1), V3 (Chen bounds), V4 (Lee Thm 3), V5 (Refill), V6 (Fanout), V7 (Queue), V7e (Ordering closure), V8 (Coverage), V9 (False positive rates), V10 (Lift), V11 (Retries).
  - **Result:** 141 PASS, 0 FAIL, 25 INFO.
- **M1 Simulator Self-Check Suite (`tests/test_m1_selfcheck.py`):**
  - **40 gated checks:** S1 (Refresh closed forms), S2 (On-demand monotonicity), S3 (Coalescing invariance), S4 (Jitter quenching), S5 (Queue amplification bounds).
  - **Result:** 40 PASS, 0 FAIL.
- **M2 Retry Simulator Self-Check Suite (`tests/test_m2_selfcheck.py`):**
  - **14 gated checks:** Zero timeout flow conservation, fail-fast zero retries, closed-form multiplier, immediate retry amplification, retry budget enforcement, exponential jitter vs fixed backoff, load shedding backlog caps, lead-time delay scaling, BullwhipGuard adaptive damping, transactional write locking, streaming dispersion estimator, Breakwater credit admission, DAGOR probability shedding, CoDel sojourn head drops.
  - **Result:** 14 PASS, 0 FAIL.
- **Phase 1 Bug Fix Regression Suite (`tests/test_phase1_fixes.py`):**
  - **6 gated checks:** Zero-division safety guards, streaming fan-out adjustment, positive denominator under $G > 1$, `var_l1` serialization.
  - **Result:** 6 PASS, 0 FAIL.
- **Total Test Invariants:** **201 automated checks (100% PASS, 0 FAIL)**.
