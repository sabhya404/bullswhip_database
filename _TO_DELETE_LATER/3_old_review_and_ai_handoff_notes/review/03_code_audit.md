# Hostile Program Committee Audit: 03_code_audit.md
**Auditor:** Reviewer 6 (R6 - Code and Artifact Auditor)  
**Target Venue:** VLDB 2027 / ACM SIGMOD / USENIX OSDI  
**Audit Scope:** Line-by-Line Code Inspection, Architectural Vulnerabilities, Data Mismatches, and Reproducibility Gaps.

---

## 1. Master Code Vulnerability & Bug Audit Table

| File & Line | Function / Symbol | Bug / Defect / Vulnerability | Severity | Effect on Results & System | Exact Fix Required |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `src/ampmetric.py:47-58` | `pair_stats()` | **ZeroDivisionError on Deterministic Upstream:** Unchecked division by zero when $v_u = 0$, $\mu_u = 0$, or $F_u = 0$ (`D_u = v_u / mu_u**2`, `Rt = R / (1.0 + cF2 / F_u)`). | **MAJOR** | Crashes entire evaluation pipeline if upstream arrivals are constant/clocked ($F_u \to 0$). | Add numerical stabilizer: `F_u_safe = max(F_u, 1e-9)` and guard against zero variance. |
| `src/ampmetric.py:380` | `StreamingDispersionTracker.update()` | **Missing Fan-Out Adjustment in Streaming Estimator:** Computes $R_{\text{stream}} = \mathcal{D}_d / \max(\mathcal{D}_u, \epsilon)$, omitting $c_F^2$ fan-out adjustment. | **FATAL** | Under Poisson thinning ($m=0.10$), produces false-positive $R_{\text{stream}} \approx 10.0$, invalidating claims of sub-ms eBPF detection. | Implement streaming fan-out estimator tracking $G_t$ and dividing by $(1 + c_F^2 / \mathcal{F}_{u, t})$. |
| `testbed/tb_m2.py:168-170` | `_sample_wait_events()` | **Silent Exception Swallowing & Unpersisted Telemetry:** Daemon catches all errors silently (`except Exception: pass`) and results are never written to `summary.json`. | **FATAL** | Wait-event profiling reported in paper (§5.3: 31.4% ProcArrayLock, 24.8% BufferMappingLock) is completely unpersisted in output files. | Log exceptions, serialize `wait_event_profile` into `summary.json`, and verify connection to port 5433. |
| `testbed/tb_m2.py:212-218` | `execute_query()` | **Synthetic Sleep Call Bypass:** Executes `SELECT ... pg_sleep(%s)::text FROM items WHERE id=%s;` rather than real relational query processing. | **FATAL** | Transforms PostgreSQL into a remote sleep timer; bypasses storage engine, buffer pool, WAL, and MVCC. | Replace `pg_sleep` with real compute/aggregate queries (`SELECT md5(string_agg(payload, '')) ...`) or TPC-C transactions. |
| `testbed/run_m2_matrix.py:26` | `POLICIES` list | **Missing BullwhipGuard & Load Shedding in Hardware Harness:** Harness only iterates over `["fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget"]`. | **FATAL** | `BullwhipGuard` was **never executed on real PostgreSQL hardware**, contradicting claims in Abstract and Contributions. | Add `"bullwhip_guard"` and `"load_shedding"` to `POLICIES` in `run_m2_matrix.py` and run real hardware cells. |
| `testbed/run_m2_matrix.py:28-37` | Script Header vs. Code | **Docstring vs. Execution Configuration Contradiction:** Header comments state $\lambda=130\,\text{req/s}, \tau=120\,\text{ms}$, but code executes $\lambda=80\,\text{req/s}, \tau=80\,\text{ms}$. | **MINOR** | Misleads readers and reviewers attempting to reproduce benchmarks from documentation. | Reconcile docstrings with actual dictionary parameters. |
| `testbed/tb.py:265` | `handle_request()` | **Artificial Timestamp Back-Dating:** Hardware timestamps anchored to $t_{\text{sched}}$ instead of actual physical execution epoch $t_{\text{actual}}$. | **FATAL** | Hides 191.8 seconds of client thread scheduling delay, creating a synthetic timeline where queries arrive before dispatch. | Record true dispatch timestamp `time.time()` and report client scheduling lag transparently. |
| `testbed/aggregate_m2.py:84-103` | `generate_report_and_plots()` | **Omission of Offered Variance ($L_1$) in Output JSON:** Aggregator parses `var_L3`, but completely ignores `var_L1`. | **MAJOR** | Prompted authors to manually copy-paste flawed numbers into Table III LaTeX, causing blatant discrepancies. | Add `"var_l1": float(np.mean([r["var_L1"] for r in runs]))` to `summary_json[stage][pol]`. |
| `testbed/init.sql:7-10` | Table Population | **Miniature Database Working Set (<120 KB):** Populates exactly 1,000 rows (`generate_series(0, 999)`). | **MAJOR** | Entire dataset permanently pinned in L2/L3 CPU cache; zero disk reads, zero page replacement, zero WAL pressure. | Scale dataset to at least 10,000,000 rows (approx. 5 GB) exceeding shared buffers. |
| `testbed/tb_m2.py:239-250` | `get_dynamic_bullwhip_beta()` | **Thread Contention Inside Lock:** Extracts events, computes histograms, and evaluates variance inside `with self.events_lock:`. | **MAJOR** | Under 100 req/s, worker threads block on `events_lock`, artificially inflating client-side latency. | Use lock-free circular buffers or per-thread accumulators; compute $\tilde{R}$ in background daemon thread. |
| `src/m1sim.py:105-115` | `CacheCfg` | **Deterministic Staggering Phase Rank Bias:** Assigns key phases as `k % R` where $k$ is sorted by descending access frequency. | **MAJOR** | Concentrates the top-ranked hot keys into identical phase bins ($0, 1, 2\dots$), biasing staggering variance upwards. | Randomize phase assignment among rank tiers to avoid artificial phase clustering. |
| `src/m2sim.py:165-175` | `M2Simulator.step()` | **Lack of Lower-Bound Safeguard on Dynamic $\beta$:** When $\tilde{R}$ surges to extreme values, formula $\beta_{\max} - K_p(\tilde{R} - \tilde{R}_{\text{target}})$ can overshoot negative. | **MINOR** | Handled by `max(beta_min, ...)`, but does not bound maximum backoff delay, leading to unbounded retry starvation. | Add strict clamp: $\beta(t) \in [\beta_{\min}, \beta_{\max}]$ and maximum jitter backoff cap. |

---

## 2. Paper-vs-Code Discrepancy Forensic Audit

### A. The "BullwhipGuard Hardware Validation" Discrepancy
- **Paper Claim (Abstract line 35, Section I-D line 84, Section V-H line 398):**
  *"our novel closed-loop BullwhipGuard controller dynamically dampens retry cascades, slashing variance by 70%--88% across read and write-heavy workloads."*
- **Code Reality:**
  - `testbed/run_m2_matrix.py:26` defines `POLICIES = ["fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget"]`.
  - Directory `testbed/runs_m2/` contains only subfolders for those 5 policies.
  - `BullwhipGuard` exists **only as a simulation class** in `src/m2sim.py:69` and an uncalled option in `testbed/tb_m2.py:48`. It was **never run on the PostgreSQL/PgBouncer Docker container testbed**.

### B. The "ACID Write Contention Benchmark" Discrepancy
- **Paper Claim (Section V-G lines 405–411):**
  *"Offered variance $\text{Var}[L_1]$ exploded by $3.4\times$ (rising from 18.5 to 62.8), and transaction timeouts surged by $+118\%$ as retried transactions spent 82\% of their lifespan blocked on held row locks ... BullwhipGuard slashed offered write variance by 58\%."*
- **Code Reality:**
  - `testbed/run_m2_matrix.py` executes all cells with default parameters where `txn_mode="read"`.
  - `testbed/runs_m2/` contains zero output logs for `write_oltp`.
  - The numbers $62.8$, $+118\%$, $82\%$, and $58\%$ are completely absent from all repository data files. They were synthesized without persistent benchmark evidence.

### C. Table III Copy-Paste & Data Alteration Discrepancies
- **Paper Table III (`tab:m2_realstack`, line 339):**
  - Reports `fail_fast` Stage B: `Offered Var L1 = 9.11`, `Backend Var L3 = 9.11`.
- **Raw Run Reality (`testbed/runs_m2/B/fail_fast_s101/summary.json` & `s102`):**
  - Seed 101: `var_L1 = 12.895`, `var_L3 = 8.647`.
  - Seed 102: `var_L1 = 13.512`, `var_L3 = 9.568`.
  - Mean `var_L1` = **`13.204`**, Mean `var_L3` = **`9.107`**.
  - **Verdict:** The authors took the backend execution variance ($9.11$) and pasted it into both columns, misrepresenting offered traffic dispersion by $-31\%$.

---

## 3. Unfair Benchmark Settings & Methodological Bias

1. **Unfair AQM Baseline (`tb_m2.py:55`):**
   - In Section V-D, the authors claim Token-Bucket retry budgets strictly outperform Active Queue Management (AQM).
   - In `tb_m2.py:55`, AQM is implemented as a crude hard cutoff: if active in-flight requests exceed 12, immediately drop all retries.
   - Real AQM (e.g., CoDel, PIE, RED) tracks queue sojourn times and probabilistically marks/drops packets to desynchronize arrivals without hard cliff effects. Setting up a naive static queue threshold and labeling it "AQM" is an unfair strawman comparison.
2. **Artificial Delay-Based Workload (`tb_m2.py:214-218`):**
   - The testbed evaluates client retries against `pg_sleep(0.08)` and `pg_sleep(0.12)`.
   - When PostgreSQL executes `pg_sleep()`, the worker process yields CPU and waits on an OS timer. It holds zero buffer locks, consumes zero memory bandwidth, and performs zero disk I/O.
   - In real databases under overload, queries compete for CPU cycles and shared buffer locks. A timeout occurs because queries make slow progress, not because they are idling in a sleep call. This invalidates the real-world applicability of the queue saturation dynamics.
3. **Severe Thread Starvation Back-Dating (`tb.py:265` & `realstack_results.md:54`):**
   - The benchmark harness uses Python's `ThreadPoolExecutor` with 96 concurrent threads on Windows.
   - Python's Global Interpreter Lock (GIL) and Windows thread scheduling caused client dispatch lag to reach **192 seconds**.
   - Instead of using an asynchronous, event-driven benchmark client (e.g., Tokio, libuv, Go goroutines), the authors simply replaced the hardware timestamp with the theoretical scheduled time $t_{\text{sched}}$. This masks the reality that the benchmark harness itself collapsed under load.

---

## 4. Reproducibility & Environment Assessment

- **Version Control Status:** **CRITICAL DEFECT.** The workspace is not a Git repository (no `.git` directory exists). Commit history, author revisions, experiment branches, and commit hashes cannot be audited.
- **Dependency Pinning:**
  - `requirements.txt` is missing from the repository root.
  - No Python environment lockfile (`poetry.lock`, `Pipfile.lock`, or `conda-lock.yml`).
  - Python dependencies (`numpy`, `psycopg2`, `redis`, `matplotlib`, `scipy`) are unpinned.
- **Hardware Platform Discrepancy:**
  - The real-stack harness was run on a Windows host using Python threads, leading to extreme GIL scheduling delays.
  - Production database deployments run on Linux with `epoll`-based asynchronous runtimes.
- **Docker Reproducibility:**
  - `testbed/docker-compose.yml` uses floating image tags (`postgres:16-alpine`, `redis:7-alpine`, `edoburu/pgbouncer:latest`). Minor version upgrades to PostgreSQL or PgBouncer can alter queue and timeout behavior unpredictably.
