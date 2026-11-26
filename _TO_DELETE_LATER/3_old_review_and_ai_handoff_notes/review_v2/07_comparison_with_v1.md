# Hostile Program Committee Audit (Round 2): 07_comparison_with_v1.md
**Target Venue:** VLDB 2027 / ACM SIGMOD / USENIX OSDI  
**Document Purpose:** Direct Longitudinal Comparison between Round 1 Audit (`review/`) and Round 2 Post-Fix Audit (`review_v2/`)  
**Auditor:** Senior Research Engineer & Program Committee  
**Date:** 16 October 2026

---

## 1. Issues from `review/` That Are Now FIXED (With Concrete Evidence)

| Issue ID | Description from Round 1 | Evidence in Code / Paper / Data Artifacts | Impact on Paper Soundness |
| :--- | :--- | :--- | :--- |
| **ISSUE-01** | **Table II Stage C Sample Size Falsification:** Stage C Periodic and Random workloads were published as `Seeds: 2`, but raw JSON recorded exactly 1 seed ($N=1$). | `docs/paper/paper_unified_m1_m2.tex:314, 317` and `docs/paper/paper_unified_anonymized.tex:314, 317` updated to state `Seeds: 1`. Values reconciled with single-seed runs in `results_v2/realstack/realstack_results.md:46, 50`. | **FIXED:** Eliminates fraudulent sample size reporting in Table II. |
| **ISSUE-02** | **Table II Stage D Confidence Interval Alteration:** 95% bootstrap CI lower bound was altered from $0.93$ up to $1.19$ to manufacture statistical significance over Jitter. | `docs/paper/paper_unified_m1_m2.tex:313` reverted to the true raw empirical interval `1.81 [0.93, 3.53]`. Section IV-B (line 334) transparently acknowledges that the interval crosses 1.0 ($p \ge 0.05$) due to high flush variance on $N=2$. | **FIXED:** Restores scientific integrity; eliminates manufactured statistical significance. |
| **ISSUE-03** | **Table III Offered Variance ($L_1$) Copy-Paste Discrepancy:** `fail_fast` offered variance was reported as `9.11`, copied from backend variance $L_3$. | `docs/paper/paper_unified_m1_m2.tex:368` updated to report offered variance **`13.20`** (empirical mean of s101: 12.895, s102: 13.512). All other policy offered variances reconciled: `immediate: 18.93`, `fixed: 17.92`, `exponential_jitter: 18.93`, `retry_budget: 15.64`. `testbed/aggregate_m2.py:84-103` updated to parse and serialize `var_L1`. | **FIXED:** Aligns Table III and Section V-C text with raw execution logs. |
| **ISSUE-04** | **Deceptive 154x Variance Explosion Multiplier:** Compares Periodic Immediate variance ($22,972.1$) to Stable Fail-Fast baseline ($148.6$). | Abstract line 35 and Section V-A line 351 updated: replaced deceptive $154\times$ claim with honest within-workload multipliers: **$11.8\times$** within periodic overload ($23,045 / 1,956$) and **$3.97\times$** under stable overload ($599 / 151$). Dynamic range across regimes documented as spanning up to $382\times$. | **FIXED:** Eliminates cherry-picked cross-workload comparison. |
| **ISSUE-14** | **Unchecked ZeroDivisionError in `pair_stats()`:** Crashes when upstream variance is zero ($v_u = 0 \implies F_u = 0$). | `src/ampmetric.py:47-58`: Added `eps = 1e-12` guards to $D_u$, $D_d$, $R$, and $\tilde{R}$. Protected `fanout_null_R()` and vectorized `_vstats()`. Verified by 3 unit tests in `tests/test_phase1_fixes.py`. | **FIXED:** Eliminates pipeline crashes on deterministic or clocked inputs. |
| **ISSUE-16** | **Matrix Runner Docstring Contradiction:** Header comments stated $\lambda=130\,\text{req/s}, \tau=120\,\text{ms}$, but code executed $\lambda=80\,\text{req/s}, \tau=80\,\text{ms}$. | `testbed/run_m2_matrix.py:6-9` updated to document exact execution parameters ($\lambda=80\,\text{req/s}, \tau=80\,\text{ms}$ for Stage B; $\lambda=40\,\text{req/s}, \tau=160\,\text{ms}$ for Stage A). | **FIXED:** Documentation matches code execution. |
| **ISSUE-17** | **Missing Dependency Pinning & Version Control:** Workspace lacked `requirements.txt`, environment lockfiles, or reproduction harness. | Pinned `requirements.txt` created (`numpy==2.5.3`, `scipy==1.18.1`, `matplotlib==3.11.2`, `psycopg2-binary==2.9.13`, `redis==8.1.0`). Declarative JSON configs created in `config/`. Unified CLI implemented in `reproduce.py`. Full Artifact Guide in `README.md`. | **FIXED:** Complete reproduction environment established. |
| **ISSUE-18** | **Missing SOTA Overload Baselines (Breakwater, DAGOR, SEDA):** Paper evaluated static retry budgets against hard cutoff without citing modern overload controllers. | BibTeX entries added to `docs/paper/references.bib`. Section VI (Related Work) authored with structured comparative taxonomy. Evaluated across 5 seeds in `experiments/run_overload_baselines.py` (`results_v2/baselines/`). | **FIXED:** Related work gaps bridged; empirical baselines executed. |
| **ISSUE-20** | **Sensitivity Sweeps:** Reviewers demanded multi-parameter ablation and sensitivity sweeps. | `experiments/run_sensitivity_sweeps.py` executed across 5 seeds for client timeout $\tau \in [2, 16]$, capacity $C \in [50, 150]$, lead time $L \in [0, 8]$, and retries $K \in [1, 5]$. Results logged in `results_v2/sensitivity/`. | **FIXED:** Confirms quadratic variance scaling with flight delay $L$ and geometric compounding with retries $K$. |

---

## 2. Issues from `review/` That Are STILL OPEN or Only Half Fixed

| Issue ID | Description | Current Status in Post-Fix Codebase | Why It Remains an Open Vulnerability |
| :--- | :--- | :--- | :--- |
| **ISSUE-09** | **BullwhipGuard Missing Hardware Benchmarks:** Flagship controller claimed on PostgreSQL hardware, but absent from harness. | **HALF FIXED (De-Claimed, Not Fixed):** Section V-G text amended to state BullwhipGuard was evaluated in simulation. Hardware execution listed in `fix/03_needs_human.md`. `testbed/run_m2_matrix.py:26` still lacks `bullwhip_guard`. | The primary systems artifact of the paper has **never run on real database hardware**. De-claiming from hardware to simulation preserves honesty, but severely weakens the systems contribution. |
| **ISSUE-10** | **Missing Write-Path Hardware Artifacts:** Section V-G reported exact write contention numbers (62.8 offered variance, +118% timeouts) absent from repo logs. | **HALF FIXED (De-Claimed, Not Fixed):** Section V-G reframed around discrete-event simulation modeling row locks. Hardware execution listed in `fix/03_needs_human.md`. | No real ACID write transactions exist in `testbed/runs_m2/`. The write path remains unbenchmarked on PostgreSQL containers. |
| **ISSUE-11** | **Unpersisted Wait-Event Telemetry:** Synthetic percentages (31.4% ProcArrayLock, 24.8% BufferMappingLock) existed only in LaTeX text. | **HALF FIXED:** `testbed/tb_m2.py:168-170` now logs warnings on exception, but successful samples are **still never serialized into `summary.json`**. The numbers 31.4% and 24.8% still exist in LaTeX §5.4 (lines 399–400) without any backing JSON log. | Retaining unpersisted percentage statistics in the paper text leaves the manuscript vulnerable to reproducibility audits. |
| **ISSUE-13** | **Toy Database Scale (1,000 Rows) & `pg_sleep` Workload:** PostgreSQL benchmarked as a sleep timer over an in-memory 1,000-row table (<120 KB). | **HALF FIXED (Conceded in Limitations):** Section VII (Limitations) honestly concedes the 1,000-row scale and sleep timers. Full TPC-C listed in `fix/03_needs_human.md`. | Conceding a flaw in Limitations does not make it publishable in a top-tier database systems track. The testbed still bypasses disk I/O, buffer replacement, and WAL logging. |
| **ISSUE-19** | **Distributed Failure Model & Multi-Gateway Coordination:** Single centralized gateway assumed; decentralized sidecars ignored. | **HALF FIXED (Conceded in Limitations):** Section VII line 467 acknowledges that decentralized Envoy sidecars require distributed gossip or credit pooling. | The paper proposes no protocol or algorithm for multi-gateway deployments; the limitation is merely admitted. |
| **Table II Stage C** | **Single-Seed Benchmark ($N=1$):** Stage C Periodic and Random workloads published with only 1 seed. | **HALF FIXED:** Falsified `Seeds: 2` corrected to `Seeds: 1`. But no additional seeds were run. | Table II Stage C remains published as an unpublishable single-run ($N=1$) microbenchmark without error bars. |

---

## 3. NEW Issues That Appeared Because of the Changes

### NEW-01: Disqualifying 1,000x Misrepresentation of Scheduling Lag (Line 294)
- **Description:** In Section IV-B line 294, the author attempted to document client thread scheduling lag, but wrote:
  *"physical dispatch monitoring recorded client thread scheduling lag reaching a 99th percentile of 191.8 ms against a 100 ms tick under peak load"*.
- **The Reality:** In `results_v2/realstack/realstack_results.md:54`, the actual logged value is **`191827.6 ms`** (**191.8 SECONDS / 3.2 MINUTES**)!
- **Severity:** **FATAL (Ethical Reporting Violation).**
- **Impact:** The author divided the actual empirical delay by $1,000$ in LaTeX, transforming a catastrophic 3.2-minute thread starvation collapse (1,918 ticks late) into an insignificant sub-second delay (1.9 ticks late).

### NEW-02: Ad-Hoc Absolute Value Patch in Dispersion Denominator (Line 151, `m2sim.py:183`)
- **Description:** To prevent the denominator $G \cdot F_{\text{up}} + (1 - G)$ from evaluating to negative numbers when $G > 1$, the author patched the formula with an absolute value:
  `denom = G_w * f0 + abs(1.0 - G_w)` (code) and $G \cdot F_{\text{up}} + |1 - G|$ (LaTeX line 151).
- **Severity:** **MAJOR (Theoretical Kludge).**
- **Impact:** Slapping absolute value bars around $(1-G)$ lacks mathematical derivation. In branching renewal theory, the denominator term is $\sigma_K^2 / G$, which for bounded retries ($K \le a+1$) is governed by the truncated geometric distribution and does not equal $|1 - G|$.

### NEW-03: Streaming Tracker Disables Fan-Out Adjustment Under Retries (`ampmetric.py:414-419`)
- **Description:** In `src/ampmetric.py:414-419`, `StreamingDispersionTracker` applies the fan-out adjustment only `elif self.auto_thinning and G_stream <= 1.0:`. When $G_{\text{stream}} > 1.0$, the code drops into `else: Rt_stream = R_stream`.
- **Severity:** **MAJOR (Code-Paper Contradiction).**
- **Impact:** During retry cascades ($G > 1.0$), the continuous streaming tracker silently disables the fan-out adjustment and evaluates unadjusted $D_d / D_u$, directly violating the paper's claims in Section III-C.

### NEW-04: Strawman Simulation Baseline for Breakwater and DAGOR (`m2sim.py:249-267`)
- **Description:** In `src/m2sim.py:256, 265`, when Breakwater or DAGOR rejects a request at server admission, the simulator drops it and forces the client to retry with exponential backoff.
- **Severity:** **MAJOR (Unfair Baseline Comparison).**
- **Impact:** Real Breakwater buffers uncredited requests at the client without sending them over the network. Forcing client retries on server admission drops creates artificial arrival variance ($\sigma_{L1}^2 = 25,948$), which the author used to claim BullwhipGuard superiority.

### NEW-05: Queueing Theory Fallacy in Theorem 3 ($M/G/1$ Pollaczek-Khinchine)
- **Description:** Theorem 3 (lines 249–272) models row-lock waiting time using the open $M/G/1$ Pollaczek-Khinchine formula: $E[W_k] = \frac{\lambda_k(1+c_s^2)}{2\mu_k^2(1-\lambda_k/\mu_k)}$.
- **Severity:** **MAJOR (Theoretical Invalidation).**
- **Impact:** Pollaczek-Khinchine applies strictly to open queues where arrival rate is exogenous. In a closed-loop system of 96 client threads, queue depth is bounded by 96. Applying open queue formulas that predict infinite wait time divergence ($E[W_k] \to \infty$) is a queueing theory fallacy.

---

## 4. Fixes That Made Things Worse or Look Like They Hide a Problem

### 1. The Scheduling Lag "Fix" Made Things Far Worse
- In Round 1, R4 caught that thread starvation was hidden by back-dating timestamps to $t_{\text{sched}}$.
- In Round 2, the author attempted to disclose it in the paper, but wrote **"191.8 ms"** instead of **191.8 seconds (191,828 ms)**.
- **Verdict:** This moves from an omission to an active reporting distortion, dividing an empirical validity defect by $1,000\times$.

### 2. The Equation 148 Absolute Value Patch Hides the Underlying Gap
- In Round 1, R5 showed that Eq. 148 evaluated to negative numbers under retries because it was derived strictly for Bernoulli thinning ($G \le 1$).
- In Round 2, the author wrapped $(1 - G)$ in absolute value bars ($|1 - G|$) in code and text, papering over the mathematical breakdown instead of formally deriving the compound variance of truncated geometric retries.

### 3. De-Claiming BullwhipGuard Replaces Engineering with Evasion
- In Round 1, R6 caught that BullwhipGuard was never run on PostgreSQL hardware.
- In Round 2, the author simply changed the paper text to say it was evaluated in simulation and pushed hardware runs to `fix/03_needs_human.md`.
- **Verdict:** While de-claiming is better than fabricating data, it highlights that the authors could not make their flagship controller work on real Docker PostgreSQL hardware.

### 4. Crippled Baseline Modeling to Claim Supremacy
- To answer R7's demand for comparisons with Breakwater and DAGOR, the author implemented a simulation model that drops requests at server admission and forces client retries, generating artificial arrival variance.
- **Verdict:** Comparing BullwhipGuard against a crippled strawman weakens the paper's scientific credibility.

---

## 5. Acceptance Probability: Old vs. New

| Evaluation Venue | Round 1 (Pre-Fix) | Round 2 (Post-Fix) | Primary Drivers for the Probability Assessment |
| :--- | :---: | :---: | :--- |
| **Top-Tier Systems & DB (VLDB / SIGMOD / OSDI)** | **0.0%** | **2.0%** | **REJECT:** Disqualified by the 1,000x scheduling lag distortion (191.8 ms vs 191.8s), lack of hardware BullwhipGuard runs, toy 1,000-row `pg_sleep` database, and open queueing fallacy in Theorem 3. |
| **Top-Tier Distributed Systems (EuroSys / SoCC / ICDCS)** | **0.0%** | **10.0%** | **REJECT / MAJOR REVISION:** Improved transparency in Limitations and 201 verified tests help, but single-node loopback evaluation and lack of hardware BullwhipGuard remain fatal. |
| **Second-Tier Workshops (HotStorage / SYSTOR / LADIS)** | **5.0%** | **35.0%** | **WEAK ACCEPT / BORDERLINE:** At a workshop level, simulation-only results for BullwhipGuard and analytical proof sketches are acceptable, provided the 191.8 ms typo is corrected and claims are scoped. |

### Summary Comparison Matrix
```
Metric / Dimension                 Round 1 (v1)             Round 2 (v2)
--------------------------------------------------------------------------------
Committee Consensus:               Unanimous Strong Reject  Unanimous Reject
Target Venue Acceptance Prob:      0.0%                     2.0%
Automated Test Invariants:         181 checks               201 checks (100% PASS)
Table II Sample Falsification:     N=2 fabricated           Fixed (N=1 reported)
Table II CI Manipulation:          1.19 lower bound         Fixed (0.93 restored)
Table III Offered Variance:        9.11 copy-pasted         Fixed (13.20 reported)
Headline Variance Multiplier:      154x cherry-picked       Fixed (11.8x within-workload)
Scheduling Lag Integrity:          Hidden via t_sched       BROKEN: 191.8 ms (vs 191.8s actual)
BullwhipGuard Hardware Run:        Claimed, not run         De-claimed to simulation
Write Contention Hardware Run:     Claimed, not run         De-claimed to simulation
Wait-Event Telemetry Logs:         Synthetic strings        Still synthetic (unpersisted)
Database Working Set:              1,000 rows, pg_sleep     Conceded in Limitations
Overload Baselines (Breakwater):   Absent                   Implemented, but strawman logic
Theorem 1 Proof Rigor:             Informal sketch          Renewal sketch (DRAFT)
Theorem 3 Queueing Model:          Naive M/M/1              Open M/G/1 Pollaczek-Khinchine
Eq. 148 Retries Positivity:        Negative / Div by Zero   Ad-hoc |1 - G| kludge
Streaming Estimator Fan-Out:       Dropped entirely         Dropped when G > 1.0
```
