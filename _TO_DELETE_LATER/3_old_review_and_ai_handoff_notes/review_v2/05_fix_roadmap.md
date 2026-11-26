# Hostile Program Committee Audit (Round 2): 05_fix_roadmap.md
**Target Venue:** VLDB / ACM SIGMOD / USENIX OSDI  
**Scope:** Actionable, Prioritized Engineering & Theoretical Remediation Plan for Round 2  
**Status:** COMPLETE FIX ROADMAP (ROUND 2)  
**Date:** 16 October 2026

---

## Priority 1: Fatal Flaws (Immediate Remediation Required)

### 1.1 Correct the 1,000x Scheduling Lag Reporting Distortion in Section IV-B
- **What to Change:**
  - In Section IV-B line 294 of both `paper_unified_m1_m2.tex` and `paper_unified_anonymized.tex`, replace:
    `reaching a 99th percentile of 191.8 ms against a 100 ms tick`
    with the true empirical value from `realstack_results.md:54`:
    `reaching a 99th percentile of 191.8 seconds (191,827.6 ms) against a 100 ms tick`
  - Honestly explain that under 96 concurrent Python worker threads on Windows, GIL contention and thread pool scheduling caused severe dispatch starvation under peak overload, requiring arrival timestamps to be anchored to scheduled epochs $t_{\text{sched}}$ to evaluate offered arrival rates.
- **Files / Sections:**
  - `docs/paper/paper_unified_m1_m2.tex` (Section IV-B, line 294)
  - `docs/paper/paper_unified_anonymized.tex` (Section IV-B, line 294)
- **Estimated Effort:** 1 hour.

---

### 1.2 Physically Benchmark `BullwhipGuard` on PostgreSQL Hardware
- **What to Change:**
  1. Add `"bullwhip_guard"` to `POLICIES` in `testbed/run_m2_matrix.py:26`.
  2. Implement dynamic closed-loop $\beta(t)$ regulation in `testbed/tb_m2.py`, calculating continuous $\tilde{R}$ over sliding arrival windows and modulating client retry token replenishment.
  3. Execute `python reproduce.py --testbed-m2` on active Docker containers (PostgreSQL 16 + PgBouncer 1.22).
  4. Persist raw execution logs in `testbed/runs_m2/B/bullwhip_guard_s101/` and `s102/`.
  5. Update Table III (`tab:m2_realstack`) with real hardware metrics (offered variance, backend variance, timeout count, success rate).
- **Files / Sections:**
  - `testbed/run_m2_matrix.py`
  - `testbed/tb_m2.py`
  - `testbed/aggregate_m2.py`
  - `docs/paper/paper_unified_m1_m2.tex` (Table III & Section V-B)
- **Estimated Effort:** 2 days (harness implementation + Docker benchmark execution).

---

### 1.3 Replace `pg_sleep()` with Real Relational Query Workloads
- **What to Change:**
  1. In `testbed/tb_m2.py:216`, replace synthetic `pg_sleep(%s)::text` with CPU- and I/O-intensive relational statements:
     ```sql
     SELECT id, md5(string_agg(payload, id::text)) 
     FROM items 
     WHERE id BETWEEN %s AND %s 
     GROUP BY id;
     ```
  2. Scale `testbed/init.sql` to populate at least 1,000,000 rows (approx. 500 MB to 1 GB), forcing buffer pool cache replacement and dirty block writeback.
  3. Re-run real-stack Stage B overload benchmarks to measure true relational engine variance under connection starvation.
- **Files / Sections:**
  - `testbed/init.sql`
  - `testbed/tb_m2.py`
  - `testbed/runs_m2/`
- **Estimated Effort:** 3 days.

---

### 1.4 Fix Streaming Tracker Fan-Out Adjustment Under Retries ($G > 1.0$)
- **What to Change:**
  - In `src/ampmetric.py:414-419`, remove the restrictive check `elif self.auto_thinning and G_stream <= 1.0:`.
  - For $G_{\text{stream}} > 1.0$ (retries), compute the generation variance $\sigma_{K, t}^2 = G_{\text{stream}}(G_{\text{stream}} - 1)$ (or bounded equivalent) and apply the fan-out adjustment continuously:
    $$c_{F, t}^2 = \frac{\sigma_{K, t}^2}{G_{\text{stream}}^2} = \frac{G_{\text{stream}} - 1}{G_{\text{stream}}}$$
    $$\tilde{R}_{\text{stream}}(t) = \frac{R_{\text{stream}}}{1 + c_{F, t}^2 / \max(\mathcal{F}_{u, t}, \epsilon)}$$
  - Add regression test in `tests/test_phase1_fixes.py` verifying that $\tilde{R}_{\text{stream}}$ applies fan-out adjustment across both $G \le 1.0$ and $G > 1.0$.
- **Files / Sections:**
  - `src/ampmetric.py:410-420`
  - `tests/test_phase1_fixes.py`
- **Estimated Effort:** 4 hours.

---

### 1.5 Formally Derive Denominator Formulation in Eq. 148 and `m2sim.py`
- **What to Change:**
  - In `src/m2sim.py:183` and `testbed/tb_m2.py:256, 446`, replace the ad-hoc formula:
    `denom = G_w * f0 + abs(1.0 - G_w)`
    with the mathematically derived compound generation variance:
    $$\sigma_K^2 = \sum_{k=1}^{a+1} (k - G)^2 p_k$$
    where $p_k$ is the empirical attempt distribution.
  - In Section III-B of both LaTeX papers, replace line 151's assertion that the denominator is $G \cdot F_{\text{up}} + |1 - G|$ with the exact closed-form expression for truncated geometric retries.
- **Files / Sections:**
  - `src/m2sim.py:180-185`
  - `testbed/tb_m2.py:250-260`
  - `docs/paper/paper_unified_m1_m2.tex` (Section III-B, lines 148–152)
- **Estimated Effort:** 1 day.

---

## Priority 2: Major Theoretical & Baseline Remediation

### 2.1 Correct Breakwater & DAGOR Simulation Models
- **What to Change:**
  - In `src/m2sim.py:249-267`, modify the client request generator for Breakwater:
    - Maintain client-side credit balance. If credits $= 0$, clients **buffer requests locally**; they do not dispatch requests to the server queue and do not drop-and-retry.
  - Re-run `experiments/run_overload_baselines.py` to obtain unbiased arrival variance metrics for Breakwater and DAGOR.
  - Update Section VI-C text to reflect fair baseline comparisons.
- **Files / Sections:**
  - `src/m2sim.py`
  - `experiments/run_overload_baselines.py`
  - `docs/paper/paper_unified_m1_m2.tex` (Section VI-C)
- **Estimated Effort:** 2 days.

---

### 2.2 Replace Open $M/G/1$ Pollaczek-Khinchine with Closed Queueing Model in Theorem 3
- **What to Change:**
  - Replace the open $M/G/1$ single-server assumption in Theorem 3 (lines 249–272) with a **closed queueing network model** (Mean Value Analysis with finite population $N_{\text{workers}} = 96$ and pooler capacity $K = 6$).
  - Derive endogenous skew magnification under finite population queueing bounds, eliminating infinite delay divergence ($E[W_k] \to \infty$).
- **Files / Sections:**
  - `docs/paper/paper_unified_m1_m2.tex` (Section IV-C)
  - `docs/paper/paper_unified_anonymized.tex` (Section IV-C)
- **Estimated Effort:** 3 days.

---

### 2.3 Execute Multi-Seed Hardware Benchmarks for Stage C ($N \ge 5$)
- **What to Change:**
  - Run `testbed/run_matrix.py` with `--stage-c-seeds 5` on physical Docker containers.
  - Compute empirical mean, standard deviation, and 95% bootstrap confidence intervals for Stage C Periodic and Random workloads.
  - Update Table II in LaTeX so that no cell in the paper relies on an $N=1$ single-run measurement.
- **Files / Sections:**
  - `testbed/run_matrix.py`
  - `results_v2/realstack/realstack_results.md`
  - `docs/paper/paper_unified_m1_m2.tex` (Table II)
- **Estimated Effort:** 1 day.
