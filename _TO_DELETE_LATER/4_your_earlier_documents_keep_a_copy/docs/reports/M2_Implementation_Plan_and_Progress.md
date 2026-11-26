# Mechanism M2: Implementation Plan & Progress Tracker
## Retry Cascades, Rationing Games, and Metastable Overload in Multi-Tier Databases

**Author:** Sabhya Agarwal  
**Department:** Department of Artificial Intelligence and Data Science  
**Status:** In Progress (Phase 1 Active)  
**Last Updated:** 12 October 2026  

---

## 1. Executive Overview: What is Mechanism M2?

In Mechanism M1, we studied **Order Batching** (Cache Stampedes $\rightarrow$ Downstream Spike).  
In Mechanism M2, we study **The Rationing Game & Retry Storms** (Client Timeouts $\rightarrow$ Upstream Feedback Loop).

```text
               ┌────────────────────────────────────────────────────────┐
               │              The M2 Vicious Feedback Loop              │
               └───────────────────────────┬────────────────────────────┘
                                           │
                                           ▼
 1. Normal Load ──► 2. Database Slows Down ──► 3. Client Hits Timeout (e.g., 200ms)
       ▲                                                    │
       │                                                    ▼
 5. Total Metastable Collapse ◄── 4. Client Sends RETRY (Multiplies Traffic 2x - 5x!)
```

### The Real-World Story:
Imagine 100 people waiting in line at a railway ticket counter. 
- The ticket clerk takes 2 seconds longer per ticket.
- People in line get impatient and start shouting, pressing the call bell, and opening 3 app windows to book simultaneously.
- Now, instead of serving 100 requests, the clerk has to deal with **400 simultaneous requests**!
- The clerk freezes completely.

In distributed systems, this is called a **Retry Storm** or **Metastable Failure** (Brooker 2015, Huang et al. OSDI '22). Under overload, client retries turn a minor 5% latency blip into a **catastrophic 300% traffic surge**.

---

## 2. Theoretical Mapping (Lee et al. 1997 Theorem 2)

| Supply-Chain Concept (Lee et al. 1997) | Database Systems Counterpart (Mechanism M2) |
|---|---|
| **Shortage Gaming / Rationing Game** | Connection pool exhaustion & thread pool starvation. |
| **Inflated Orders** | Automated client retries (sending 2nd and 3rd query copies). |
| **Proportional Allocation** | Database query shed / timeout rejection under queue saturation. |
| **Order Multiplication across Stages** | Multi-tier retry amplification: if $k$ layers retry $a$ times, load scales as $a^k$ ($3^3 = 27\times$). |
| **Supply-Chain Remedy** | Capacity reservation & contract cancellation penalties $\leftrightarrow$ **Retry Budgets & Circuit Breakers**. |

---

## 3. Step-by-Step Implementation Roadmap

```text
[Phase 1] Mathematical Modeling & Formal Mapping (Lee Thm 2 + Brooker Multiplier)
    │
[Phase 2] M2 Python Simulator (`src/m2sim.py`) & Validation Tests (`test_m2_selfcheck.py`)
    │
[Phase 3] Simulation Matrix Execution (Sweeping Retries, Backoffs, and Overload Ratios)
    │
[Phase 4] Real-Stack Testbed Extension (`testbed/tb_m2.py` on Docker Postgres/PgBouncer)
    │
[Phase 5] Real-Stack Matrix & Results Aggregation (`results/realstack/m2_results.md`)
    │
[Phase 6] Synthesis into the Master Research Paper & Viva Defense Guide
```

---

## 4. Granular Checklist & Progress Log

### Phase 1: Mathematical Modeling & Metrics Formulation
- [x] **Task 1.1:** Formalize load-dependent service time $L(\rho)$ and timeout probability $p_{\text{timeout}}(\tau)$.
- [x] **Task 1.2:** Derive the geometric retry multiplier: $M_{\text{retry}} = \frac{1 - p^{a+1}}{1 - p}$, where $a$ is retry limit and $p$ is failure rate.
- [x] **Task 1.3:** Map out the 5 mitigation policies to evaluate:
  - Policy 1: **No Retry (Fail-Fast)** (Baseline: zero variance amplification, but lower availability).
  - Policy 2: **Immediate Retry** (The worst-case disaster: retries with 0ms delay).
  - Policy 3: **Fixed Backoff** (Wait constant $t_b$ ms $\rightarrow$ causes periodic queue resonance).
  - Policy 4: **Exponential Backoff with Full Jitter** (Amazon AWS / Brooker standard: $t \sim U(0, t_0 \cdot 2^k)$).
  - Policy 5: **Retry Budget / Token Bucket** (Hard cap: retries cannot exceed 10% of total traffic).

### Phase 2: Discrete-Event Simulator (`src/m2sim.py`)
- [x] **Task 2.1:** Create `src/m2sim.py` implementing client queueing, timeout clocks, backoff generators, and retry states.
- [x] **Task 2.2:** Build `tests/test_m2_selfcheck.py` with analytical invariant tests (flow conservation, zero-timeout baseline, retry budget caps).
- [x] **Task 2.3:** Verify all tests passing in `run_tests.py` (187 total checks passing: 141 validation + 40 M1 + 6 M2).

### Phase 3: Simulation Experiment Matrix
- [x] **Task 3.1:** Created `experiments/run_m2_matrix.py` evaluating 135 simulation cells across 5 policies $\times$ 3 workloads $\times$ 3 load regimes $\times$ 3 seeds.
- [x] **Task 3.2:** Completed execution of 135 cells in 389.9s ($T=12,288$ ticks/cell), writing `results/simulation/m2_results.md` and `results/simulation/m2_results.json`.
- [x] **Task 3.3:** Measured offered amplification $G$ (Immediate retries multiplied traffic to $2.03\times$), variance explosion (up to 22,972), and $\tilde{R}$ (peaking at 5.14).
- [x] **Task 3.4:** Generated 4-panel comparative publication curves [`results/figures/m2_curves.png`](file:///c:/Users/ronchi/OneDrive/Desktop/bullswhip_database-main/results/figures/m2_curves.png), proving Retry Budgets hold gain strictly to $1.10\times$ and slash variance by 88%.

### Phase 4: Real-Stack Docker Benchmark Extension
- [x] **Task 4.1:** Built `testbed/tb_m2.py` incorporating real PostgreSQL server-side `statement_timeout = 80ms` cancellation and bimodal latency workload against PgBouncer and PostgreSQL.
- [x] **Task 4.2:** Validated end-to-end on Docker stack (`tb_postgres`, `tb_pgbouncer`), confirming that slow queries trigger `QueryCanceled` and client state machines execute retries.
- [x] **Task 4.3:** Completed real-stack M2 matrix (15 cells across Stage B Overload Stress and Stage A Normal Baseline in 289.5s), writing `results/realstack/m2_realstack_results.md`, `results/realstack/m2_realstack_results.json`, and `results/figures/m2_realstack_curves.png`. Immediate retry amplified load to $1.25\times$ and spiked variance to $13.48$, while Retry Budget strictly held load to $1.10\times$ and reduced variance to $10.34$.

### Phase 5: Reports & Master Synthesis
- [x] **Task 5.1:** Generated comprehensive technical report [`docs/reports/M2_Retry_Cascades_Report.md`](file:///c:/Users/ronchi/OneDrive/Desktop/bullswhip_database-main/docs/reports/M2_Retry_Cascades_Report.md).
- [x] **Task 5.2:** Created new unified master research paper [`docs/paper/paper_unified_m1_m2.tex`](file:///c:/Users/ronchi/OneDrive/Desktop/bullswhip_database-main/docs/paper/paper_unified_m1_m2.tex) (preserving the original `paper.tex` sent to mentor) featuring the complete Two-Sided Bullwhip theory, Theorem 1 (Zipf Inversion), Theorem 2 (Critical Coalescing Threshold), Geometric Retry Multiplier, and standalone Overleaf bundle [`docs/paper/paper_unified_submission.zip`](file:///c:/Users/ronchi/OneDrive/Desktop/bullswhip_database-main/docs/paper/paper_unified_submission.zip).
- [ ] **Task 5.3:** Update `CONTEXT_HANDOFF.md` permanent record.

---

## 5. What Details Are Needed From You (The User)?
* **Zero coding needed from you:** I will write, test, and run each phase step-by-step.
* **Your role:** At each step, I will explain what we are doing in plain English. You review, ask any questions, and give the green light to proceed to the next step.
