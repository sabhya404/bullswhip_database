# Hostile Program Committee Audit: 05_fix_roadmap.md
**Target Venue:** VLDB / ACM SIGMOD / USENIX OSDI / EuroSys  
**Scope:** Actionable, Prioritized Engineering & Theoretical Remediation Plan  
**Status:** COMPLETE FIX ROADMAP

---

## Priority 1: Fatal Flaws (Immediate Remediation Required)

### 1.1 Correct Table II & Table III Empirical Discrepancies & Revert Alterations
- **What to Change:**
  1. In Table II (`paper_unified_m1_m2.tex:285-290`), change `Seeds: 2` to `Seeds: 1` for Stage C (Periodic and Random), or immediately execute Seed 102 on physical hardware to legitimately claim $N=2$.
  2. In Table II line 284 (Stage D Staggered lift), restore the true empirical 95% bootstrap confidence interval `[0.93, 3.53]` from `realstack_results.md:26`, and honestly report that staggered phase separation is not statistically distinguishable from jitter at 95% confidence on this run.
  3. In Table III (`paper_unified_m1_m2.tex:339`), replace `Offered Var L1 = 9.11` for `fail_fast` with the true raw data mean `13.20` (seed 101: 12.895, seed 102: 13.512). Reconcile all other policy numbers (`immediate: 18.93`, `fixed: 17.92`, `exponential_jitter: 18.93`, `retry_budget: 15.64`).
- **Files / Sections:**
  - `docs/paper/paper_unified_m1_m2.tex` (Table II & Table III)
  - `docs/paper/paper_unified_anonymized.tex` (Table II & Table III)
  - `testbed/aggregate_m2.py:84-103` (add `var_l1` serialization to output JSON/MD)
- **Estimated Effort:** 2 days (running seed 102 for Stage C + updating LaTeX and aggregator scripts).

---

### 1.2 Fix the Algebraic Derivation of Primary Metric $\tilde{R}$ for $G > 1$
- **What to Change:**
  - In Section III-B, Equation 148:
    $$\tilde{R}_i = \frac{R_i}{1 + c_F^2 / F_{i-1}} = \frac{F_{\text{dn}}}{G \cdot F_{\text{up}} + (1 - G)}$$
  - The second equality is invalid when $G > 1$ because $c_F^2$ is not $(1-G)/G$.
  - Derive the general fan-out formulation for arbitrary branching/retry processes.
  - For a compound Poisson or renewal process where each incoming request generates a random number of attempts $K$ with mean $E[K] = G$ and variance $\operatorname{Var}(K) = \sigma_K^2$:
    $$F_{\text{dn}} = G \cdot F_{\text{up}} + \frac{\sigma_K^2}{G}$$
    Therefore:
    $$\tilde{R}_{\text{generalized}} = \frac{F_{\text{dn}}}{G \cdot F_{\text{up}} + \sigma_K^2 / G}$$
  - For Bernoulli thinning ($K \in \{0, 1\}$), $\sigma_K^2 = G(1 - G)$, recovering $G \cdot F_{\text{up}} + (1 - G)$.
  - For client retries ($K \in \{1, 2, \dots, a+1\}$), calculate $\sigma_K^2$ from the geometric retry distribution. The denominator is then **strictly positive for all $G > 0$**, completely eliminating negative values and division by zero.
- **Files / Sections:**
  - `docs/paper/paper_unified_m1_m2.tex` (Section III-B, Equation 148)
  - `src/ampmetric.py:47-58` (`pair_stats()`)
  - `tests/test_validation_suite.py` (add regression test for $G > 1$)
- **Estimated Effort:** 3 days (mathematical re-derivation + code updates + test suite).

---

### 1.3 Fix the Online Streaming Estimator $\tilde{R}_{\text{stream}}$
- **What to Change:**
  - In Section III-C (Equation 176) and `src/ampmetric.py:380`, `R_stream` is currently implemented as unadjusted $D_d / D_u$.
  - Update `StreamingDispersionTracker` to continuously track the running gain $\mathcal{G}_t = \mu_{d, t} / \max(\mu_{u, t}, \epsilon)$ and running fan-out variance, computing:
    $$\tilde{R}_{\text{stream}}(t) = \frac{\mathcal{F}_{d, t}}{\mathcal{G}_t \cdot \mathcal{F}_{u, t} + \sigma_{K, t}^2 / \mathcal{G}_t}$$
  - This ensures $\tilde{R}_{\text{stream}} \equiv 1.0$ under Poisson thinning, making the streaming estimator mathematically consistent with the offline metric.
- **Files / Sections:**
  - `src/ampmetric.py:350-415` (`StreamingDispersionTracker`)
  - `docs/paper/paper_unified_m1_m2.tex` (Section III-C, Equation 176)
- **Estimated Effort:** 2 days.

---

### 1.4 Honestly Frame or Physically Execute BullwhipGuard & Write Contention
- **What to Change:**
  - **Option A (Physical Execution - Recommended for Top Tier):**
    1. Update `testbed/run_m2_matrix.py` to add `"bullwhip_guard"` and `"load_shedding"` to `POLICIES`.
    2. Add `STAGE_B_WRITE_CELLS` running real transactional write transactions (`txn_mode="write_oltp"`).
    3. Execute the full matrix on the physical Docker containers, collect raw `summary.json` files in `testbed/runs_m2/`, and verify that `_sample_wait_events()` persists real `pg_stat_activity` profiles.
  - **Option B (Honest De-claiming - Recommended for Fast Workshop Submission):**
    1. In the Abstract (lines 35–36) and Key Contributions (lines 83–85), clearly state that `BullwhipGuard` and transactional write contention were evaluated **in discrete-event simulation**, not on PostgreSQL hardware.
    2. Remove the synthetic telemetry percentages (31.4% ProcArrayLock, 24.8% BufferMappingLock) or clearly label them as illustrative diagnostic examples.
- **Files / Sections:**
  - `docs/paper/paper_unified_m1_m2.tex` (Abstract, §1.4, §5.3, §5.7, §5.8)
  - `testbed/run_m2_matrix.py`
  - `testbed/tb_m2.py`
- **Estimated Effort:** Option A: 1 week; Option B: 1 day.

---

### 1.5 Fix Client Dispatch Harness to Eliminate 191-Second Scheduling Lag
- **What to Change:**
  - Replace Python `ThreadPoolExecutor` with a high-performance, non-blocking asynchronous load generator in Rust (`tokio-postgres`) or Go (`pgx`).
  - Anchor timestamps strictly to actual physical socket write epochs (`clock_gettime(CLOCK_MONOTONIC)`), not scheduled theoretical times ($t_{\text{sched}}$).
  - Ensure client dispatch jitter is $< 0.5\,\text{ms}$, eliminating thread starvation and transparently reporting true client latency.
- **Files / Sections:**
  - `testbed/tb.py` & `testbed/tb_m2.py`
  - `docs/paper/paper_unified_m1_m2.tex` (Section IV-B, line 265)
- **Estimated Effort:** 1.5 weeks.

---

## Priority 2: Major Revisions (Required for Top-Tier Acceptance)

### 2.1 Replace Toy 1,000-Row Database & `pg_sleep` with Real Relational Workload
- **What to Change:**
  - Replace the 1,000-row table in `init.sql` with a standard **TPC-C** benchmark schema (Warehouse, District, Customer, Orders, New-Order, Item, Stock) or **YCSB** (10 million records, 10 GB dataset).
  - Ensure working set size exceeds PostgreSQL `shared_buffers` (e.g., 8 GB database vs. 1 GB buffer pool), forcing real page evictions, buffer allocation locks (`LWLock:BufferMappingLock`), and dirty page writeback to disk.
  - Execute genuine mixed transactions (e.g., 50% read lookups, 50% read-modify-write transactions updating stock levels).
- **Files / Sections:**
  - `testbed/init.sql`
  - `testbed/docker-compose.yml` (configure realistic memory limits: `shared_buffers = 256MB`)
  - `testbed/tb_m2.py` (replace `pg_sleep` with real multi-row transactions)
  - `docs/paper/paper_unified_m1_m2.tex` (Section V)
- **Estimated Effort:** 3 weeks.

---

### 2.2 Formalize Theorem 1 (Zipf Inversion Theorem) with Complete Mathematical Proof
- **What to Change:**
  - Replace the informal "Proof Sketch" in Section IV-A with a complete, rigorous proof.
  - Model key access as independent renewal reward processes under Poisson arrivals with rates $\lambda_k = \Lambda k^{-s} / H_{N, s}$.
  - Derive the covariance matrix $\operatorname{Cov}(W_j(t), W_k(t))$ of refill events across keys under phase staggering.
  - Prove that for $s > 1$, the spectral density of the aggregate refill process has sharp resonant peaks that strictly exceed the flat spectral density of randomized jitter:
    $$\int_{-\pi}^{\pi} S_{\text{staggered}}(\omega) d\omega > \int_{-\pi}^{\pi} S_{\text{jitter}}(\omega) d\omega$$
  - State all regularity assumptions explicitly in the theorem statement.
- **Files / Sections:**
  - `docs/paper/paper_unified_m1_m2.tex` (Section IV-A)
  - `docs/paper/appendix_proofs.tex` (create dedicated mathematical appendix)
- **Estimated Effort:** 2 weeks.

---

### 2.3 Refactor Theorem 3 Row-Lock Concurrency Beyond Naive M/M/1 Assumption
- **What to Change:**
  - Remove Equation 238 ($p_k \approx \exp(-(\mu_k - \lambda_k)\tau)$).
  - Model PostgreSQL row locking as a closed queueing network with mutual exclusion.
  - Formulate lock wait times using renewal theory for held lock intervals: when key $k$ is held for mean duration $T_{\text{hold}}$ with variance $\sigma_{\text{hold}}^2$, the waiting time for the $n$-th retried transaction follows the Pollaczek-Khinchine formula for $M/G/1$ queues.
  - Formally prove how client retries increase arrival rate $\lambda_k^{(\text{offered})}$, driving the lock queue into saturation and causing FIFO pooler queue spillover.
- **Files / Sections:**
  - `docs/paper/paper_unified_m1_m2.tex` (Section IV-C)
- **Estimated Effort:** 1.5 weeks.

---

### 2.4 Evaluate Real Distributed Systems Dynamics
- **What to Change:**
  - Deploy a multi-node database cluster: PostgreSQL 16 primary with two streaming read replicas managed via Patroni / Raft.
  - Inject physical network latency and packet loss between tiers using Linux `tc-netem` (e.g., $RTT = 20\,\text{ms}$, packet loss = 2%).
  - Evaluate how retry storms propagate across read replicas when the primary node stalls, measuring replication lag amplification and replica connection starvation.
  - Design and benchmark a decentralized coordination protocol for `BullwhipGuard` across multiple independent Envoy ingress proxy instances.
- **Files / Sections:**
  - `testbed/docker-compose-distributed.yml`
  - `docs/paper/paper_unified_m1_m2.tex` (Section V)
- **Estimated Effort:** 4 weeks.

---

### 2.5 Benchmark Against SOTA Overload Controllers
- **What to Change:**
  - Replace naive hard-threshold load shedding with state-of-the-art systems:
    1. **CoDel AQM:** Real sojourn-time tracking with 100ms interval and 5ms target.
    2. **Breakwater (USENIX ATC 2020):** Bidirectional credit-based microservice admission control.
    3. **Envoy Adaptive Concurrency:** Gradient-based concurrency controller adjusting inflight limits based on RTT ratios ($RTT_{\text{current}} / RTT_{\text{min}}$).
  - Demonstrate under what precise workload skew and arrival patterns `BullwhipGuard` outperforms Breakwater and Envoy Adaptive Concurrency.
- **Files / Sections:**
  - `src/m2sim.py`
  - `testbed/tb_m2.py`
  - `docs/paper/paper_unified_m1_m2.tex` (Section V-D)
- **Estimated Effort:** 3 weeks.

---

## Priority 3: Minor Revisions & Polish

### 3.1 Numerical Safeguards in Metric Code
- Add guards against zero variance and zero Fano factor in `src/ampmetric.py:47-58`:
  ```python
  v_u_safe = max(v_u, 1e-12)
  mu_u_safe = max(mu_u, 1e-12)
  F_u_safe = max(F_u, 1e-12)
  ```
- Effort: 1 hour.

### 3.2 Full Version Control & Environment Pinning
- Initialize a proper Git repository with clean commit history.
- Add `requirements.txt` with exact version pinning (`numpy==1.26.4`, `psycopg2-binary==2.9.9`, `redis==5.0.3`, `scipy==1.13.0`, `matplotlib==3.8.4`).
- Provide an end-to-end `run_all.sh` reproduction script.
- Effort: 1 day.

### 3.3 Reconcile Docstrings and Code in Matrix Runners
- Update `testbed/run_m2_matrix.py` docstrings to accurately state $\lambda=80\,\text{req/s}, \tau=80\,\text{ms}$, matching the executed configuration.
- Effort: 30 minutes.

### 3.4 Soften Metaphorical Terminology
- Tone down grandiose "Unified Theory" phrasing.
- Acknowledge that "Forward Batching" is physically a Cache Stampede and "Reverse Rationing" is physically a Retry Storm, clarifying that the value of the paper lies in the mathematical dispersion metric and cross-tier resonance modeling.
- Effort: 1 day.

---

## Summary Timeline to Re-Submission

| Target Milestone | Tasks Completed | Venue Target | Timeline |
| :--- | :--- | :--- | :---: |
| **Milestone 1 (Workshop Ready)** | Fix 1.1, 1.2, 1.3, 1.4 (Option B), 3.1, 3.2, 3.4. Clean up tables, tone down claims, correct math. | **ACM HotStorage / USENIX HotOS** | **3 Weeks** |
| **Milestone 2 (Conference Overhaul)** | Fix 1.4 (Option A), 1.5, 2.1, 2.2, 2.3, 2.5. TPC-C/YCSB on real NVMe storage, asynchronous Rust harness, complete proofs, SOTA baselines. | **VLDB 2028 / ACM SIGMOD / USENIX ATC** | **6 Months** |
