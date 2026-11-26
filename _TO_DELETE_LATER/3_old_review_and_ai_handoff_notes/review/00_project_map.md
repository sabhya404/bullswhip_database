# Hostile Program Committee Discovery: 00_project_map.md
**Target Venue:** VLDB 2027 (Research Track) / ACM SIGMOD / USENIX OSDI  
**Review Committee:** 7 Senior Reviewers (15+ yrs experience each) + 1 Area Chair  
**Mandate:** Zero tolerance for hype, superficial analogies, unverified claims, or benchmark artifacts.

---

## 1. Project Overview & Primary Paper
- **Current Canonical Manuscript:** `docs/paper/paper_unified_m1_m2.tex` (48,638 bytes, 430 lines)
  - **Title:** *A Unified Theory of Two-Sided Variance Amplification in Multi-Tier Databases: Forward Batching (M1) and Reverse Rationing Loops (M2)*
  - **Author:** Sabhya Agarwal (Email: `agarwalsabhya44@gmail.com`)
  - **Format:** IEEEtran conference format (10pt, 2-column, 9 pages)
- **Alternative / Precursor Papers:**
  - `docs/paper/paper_unified_anonymized.tex` (50,058 bytes) - Anonymized submission version with expanded inline explanations.
  - `docs/paper/paper.tex` (34,789 bytes) - Initial M1-only preprint version.
- **Bibliography:** `docs/paper/references.bib` (8,905 bytes, 36 bibliographic entries)
- **Figures:** `docs/paper/figures/` (contains `m1_curves.png`, `realstack_curves.png`, `m2_curves.png`, `m2_realstack_curves.png`)
- **Executive Summaries / Documentation:**
  - `README.md` (9,811 bytes) - High-level motivation and project introduction.
  - `CONTEXT_HANDOFF.md` (105,494 bytes) - Comprehensive research log and historical roadmap.
  - `docs/paper/EXECUTIVE_SUMMARY.md` (8,698 bytes) - 4-page executive briefing.

---

## 2. Source Code Architecture (`src/`)
| Module | Size | Purpose & Core Mechanisms |
| :--- | :--- | :--- |
| `src/ampmetric.py` | 16,306 B | Core mathematical apparatus: Fan-Out-Invariant Dispersion Ratio ($\tilde{R}$), Welford-EWMA continuous online streaming estimator ($\tilde{R}_{\text{stream}}$), Circular Block Bootstrap, Fano factor, Poisson thinning baselines. |
| `src/m1sim.py` | 9,756 B | Forward batching discrete-event simulator: 9 caching policies (Identical TTL, Staggered, Jitter, Slot-aligned, Early refresh, Request coalescing/Singleflight), Zipf/Uniform arrival processes, multi-layer event recording ($L_0 \to L_3$). |
| `src/m2sim.py` | 14,993 B | Reverse rationing retry simulator: 5 retry policies (`fail_fast`, `immediate`, `fixed`, `exponential_jitter`, `retry_budget`), queue backlog dynamics, load shedding, network lead-time scaling, ACID write-lock simulation, adaptive `BullwhipGuard` controller. |
| `src/ampsim.py` | 7,195 B | Early prototype multi-tier queue simulator (precursor engine). |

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
  - `testbed/tb_m2.py` (23,067 B): M2 real-stack testbed runner evaluating client retries, server-side cancellation via `statement_timeout = 80ms`, psycopg2 connection management, wait-event telemetry sampling via `pg_stat_activity`.
  - `testbed/run_matrix.py` (5,246 B): Automated orchestration matrix for M1 (Stages A, B, C, D).
  - `testbed/run_m2_matrix.py` (3,068 B): Automated orchestration matrix for M2 (Stages A, B).
  - `testbed/aggregate.py` & `aggregate_m2.py`: Parsing and Markdown/JSON generation from raw JSON logs.

---

## 4. Test Suites & Verification Status
Executed command: `python run_tests.py` (Executed cleanly in 38.4s)
- **Mathematical Validation Suite (`tests/test_validation_suite.py`):**
  - **141 gated tests:** V1 (Identities), V2 (Lee Thm 1), V3 (Chen bounds), V4 (Lee Thm 3), V5 (Refill), V6 (Fanout), V7 (Queue), V7e (Ordering closure), V8 (Coverage), V9 (False positive rates), V10 (Lift), V11 (Retries).
  - **Result:** 141 PASS, 0 FAIL, 25 INFO.
- **M1 Simulator Self-Check Suite (`tests/test_m1_selfcheck.py`):**
  - **40 gated tests:** S1 (Refresh closed forms), S2 (On-demand monotonicity), S3 (Coalescing invariance), S4 (Jitter quenching), S5 (Queue amplification bounds).
  - **Result:** 40 PASS, 0 FAIL.
- **M2 Retry Simulator Self-Check Suite (`tests/test_m2_selfcheck.py`):**
  - **11 gated tests:** Conservation laws, geometric multiplier closed forms, retry budgets, exponential jitter vs fixed backoff, load shedding, lead-time scaling, BullwhipGuard controller, transactional row locks, streaming dispersion.
  - **Result:** 11 PASS, 0 FAIL.
- **Total Passing Automated Checks:** 192 / 192 PASS (100%).

---

## 5. Experimental Data & Results Inventory (`results/`)
- **Real-Stack Data:**
  - `results/realstack/realstack_results.json` (209 KB) & `realstack_results.md` (5.4 KB) — 40 cells across 4 stages.
  - `results/realstack/m2_realstack_results.json` (3.0 KB) & `m2_realstack_results.md` (2.6 KB) — 15 cells (Stage A: 40 req/s, Stage B: 80 req/s).
  - Raw per-run run files stored in `testbed/runs/` and `testbed/runs_m2/`.
- **Simulation Data:**
  - `results/simulation/m1_results.md` (12.7 KB) — 108 matrix cells + 288 sweeps.
  - `results/simulation/m2_results.json` (82.8 KB) & `m2_results.md` (7.9 KB) — 135 simulation matrix runs.
  - `results/simulation/validation_results.json` (42.9 KB) & `validation_results.md` (20.0 KB).
  - `results/simulation/m1_demo.sqlite` (4.9 MB) — SQLite database containing time-series tick logs.

---

## 6. Audit Anomalies & Unfound Artifacts
1. **Missing Git Repository / Revision History:** The directory does not contain a `.git` metadata directory (it is an unversioned archive snapshot). Git CLI was not found in the environment PATH. Commit-by-commit forensic tracking of author revisions is unavailable.
2. **Miniature Database Footprint:** The PostgreSQL testbed table consists of only 1,000 integer/md5 rows (approx. 100 KB total). The entire dataset resides inside PostgreSQL shared buffers and OS page cache. Zero disk I/O, zero buffer page replacement churn, zero checkpointing spikes, zero WAL disk bottleneck.
3. **Loopback Single-Host Network:** All Docker containers (Redis, PostgreSQL, PgBouncer, and client workers) reside on the identical physical machine over local loopback bridge. True physical WAN jitter, cross-rack packet loss, TCP SYN backoffs, and asymmetric route latencies are absent from real-stack experiments.
4. **Synthetic Client Workload:** Arrival processes are driven by synthetic Python threads using idealized statistical processes (Poisson, Zipf, AR(1)), rather than industry-standard database benchmarks (e.g., TPC-C, TPC-H, YCSB, or Sysbench).
