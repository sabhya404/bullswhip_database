# Hostile Program Committee Audit: 01_claim_audit.md
**Target Venue:** VLDB 2027 / ACM SIGMOD / USENIX OSDI  
**Audit Scope:** Full Claim Inventory, Proof/Experiment Backing, and Empirical Discrepancy Matrix  
**Status:** COMPLETE AUDIT WITH IRREFUTABLE ARTIFACT CITATIONS

---

## 1. Master Claim Inventory & Verification Matrix

| Claim ID | Category | Specific Manuscript Claim | Backed by Proof? | Backed by Experiment? | Backed by Code? | Audit Status & Severity |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **C1** | **Theory** | **Theorem 1 (Zipf Inversion):** Power-law skew ($s > 1$) inverts Lee et al. Thm 3, causing deterministic phase staggering to produce strictly higher variance than randomized jitter. | **Partial** | **Yes** | **Yes** | **MAJOR:** Paper provides only an informal "Proof Sketch" (Section IV-A) lacking formal renewal-reward bounds or variance integrals. Validated empirically in simulation and hardware Stage D. |
| **C2** | **Theory** | **Theorem 2 (Critical Coalescing Threshold):** $\lambda_k \cdot L_f > 1$ dictates the phase transition into thundering herds where duplicate queries scale as $\Theta_k^2$. | **Yes** | **Yes** | **Yes** | **VERIFIED:** Elementary Poisson arrival property during dead time $L_f$. |
| **C3** | **Theory** | **Theorem 3 (Endogenous Skew Inversion):** Closed-loop retries to contending rows magnify skew by $(a+1)$ and cause FIFO queue contamination, invalidating memoryless $M/M/c/K$ models. | **Partial** | **Partial** | **Yes** | **MAJOR:** Relies on idealized $M/M/1$ lock queuing assumption ($E[S_k] = 1/(\mu_k - \lambda_k)$) which does not capture PostgreSQL lock grant queues, two-phase locking, or deadlock detectors. |
| **C4** | **Metric** | **Fan-Out-Invariant Dispersion Ratio ($\tilde{R}$):** Eliminates 100% false-positive rates of unadjusted variance ratios under Poisson thinning ($\tilde{R} \equiv 1.0$). | **Yes** | **Yes** | **Yes** | **FATAL ALGEBRA GAP:** Eq. 148 equates $R / (1 + c_F^2 / F)$ with $F_{\text{dn}} / (G \cdot F_{\text{up}} + (1 - G))$. This equivalence holds **strictly for Bernoulli 0-or-1 thinning** ($c_F^2 = (1-G)/G$). When $G > 1$ (e.g., M2 retries), the denominator $(1 - G)$ is negative, causing division-by-zero or negative $\tilde{R}$! |
| **C5** | **Metric** | **Online Streaming Estimator ($\tilde{R}_{\text{stream}}$):** Continuous $O(1)$ Welford-EWMA dispersion estimator enables sub-millisecond eBPF/Prometheus kernel telemetry. | **No** | **Partial** | **Yes** | **FATAL MISMATCH:** Eq. 176 and `src/ampmetric.py:380` define $R_{\text{stream}} = \mathcal{D}_d / \mathcal{D}_u$. This is the **unadjusted** variance ratio! It completely omits the fan-out adjustment ($c_F^2$) and suffers from the exact 100% false-positive rate under Poisson thinning that the authors condemned. |
| **C6** | **Empirical** | **M1 Cache Stampede Amplification:** Unmitigated cache expiration inflates backend variance up to $10.57\times$. | **No** | **Partial** | **Yes** | **VERIFIED:** Peak $\tilde{R} = 10.57$ observed under Staggered Stage D at $\Delta=8$ (`results/realstack/realstack_results.md:26`). |
| **C7** | **Empirical** | **M1 Request Coalescing Supremacy ($H_4$):** Request Coalescing quenches backend variance by 68%--77% across all real-stack workloads. | **No** | **Yes** | **Yes** | **VERIFIED:** Real-stack Stage B (68%), Stage D (76%), Stage C Periodic (73%), Stage C Random (77%). |
| **C8** | **Empirical** | **M2 Retry Variance Explosion:** Immediate retries double offered traffic ($2.03\times$) and multiply variance by $154\times$ over fail-fast. | **No** | **Partial** | **Yes** | **FATAL CHERRY-PICKING:** The $154\times$ multiplier is obtained by dividing **Periodic Immediate Variance (22,972.1)** by **Stable Fail-Fast Variance (148.6)**. Within the identical periodic workload, the variance multiplier is only $11.8\times$ (22,972 / 1,942). |
| **C9** | **Empirical** | **Retry Budget Load Capping:** Token-Bucket budgets ($\beta=10\%$) strictly constrain offered gain to $1.10\times$ and slash variance by 88%. | **Yes** | **Yes** | **Yes** | **VERIFIED:** Proved by finite token bucket conservation and confirmed in simulation (`m2_results.md:56`). |
| **C10** | **System** | **BullwhipGuard Closed-Loop Controller:** Dynamic dispersion-aware regulator slashes variance by 70%--88% across read and write workloads. | **Partial** | **Simulation Only** | **Partial** | **FATAL OVERCLAIM:** Evaluated **strictly in Python simulation** (`src/m2sim.py`). Zero runs exist on real PostgreSQL/PgBouncer hardware (`testbed/runs_m2/` contains 0 BullwhipGuard runs). The write-path evaluation is entirely absent from testbed execution. |
| **C11** | **Empirical** | **Kernel Wait-Event Telemetry:** Retry storms induce internal engine contention: `ProcArrayLock` (31.4%), `BufferMappingLock` (24.8%), `ClientRead` (38.2%). | **No** | **No** | **Stubbed** | **FATAL ARTIFACT VOID:** These percentages exist **only in the LaTeX text** and report notes. No raw run file or JSON in `testbed/runs_m2/` contains `wait_event_profile` data. The testbed actually ran `pg_sleep()` queries, which cannot physically produce 24.8% `BufferMappingLock` contention. |
| **C12** | **Empirical** | **Write-Path Lock Cascades:** Skewed writes cause offered variance to explode from 18.5 to 62.8, timeouts surge +118%, BullwhipGuard cuts variance by 58%. | **No** | **Simulation Only** | **Partial** | **FATAL ARTIFACT VOID:** The numbers 62.8, +118%, 82% lock wait, and 58% variance reduction exist **exclusively in the LaTeX text**. No raw execution logs, JSON files, or benchmark summaries support these write-path numbers. |
| **C13** | **Methodology** | **Zero Client Scheduling Lag:** Hardware timestamps anchored to scheduled arrival epochs $t_{\text{sched}}$, eliminating client scheduling lag. | **No** | **No** | **Yes** | **FATAL METHODOLOGICAL FLAW:** Masked extreme scheduling delay. `realstack_results.md:54` reveals worst-case scheduling lag was **191,827.6 ms (191.8 seconds)** against a 100 ms tick! Artificial back-dating creates a fictional timeline where requests execute before they were physically dispatched. |

---

## 2. Forensic Cross-Check: Paper Numbers vs. Repository Artifacts

### Table II (`tab:m1_realstack`) Discrepancy Matrix

| Table II Cell / Metric | Value in Paper LaTeX | Value in Repo Artifact (`realstack_results.md` / `.json`) | Exact Discrepancy & Committee Verdict |
| :--- | :--- | :--- | :--- |
| **Stage C Periodic Seeds** | **`2`** (`line 285-287`) | **`1`** (`realstack_results.json:C`) | **FABRICATION:** Stage C periodic workload was executed with **exactly 1 seed**. The author doubled the reported sample size in LaTeX without running the experiments. |
| **Stage C Random Seeds** | **`2`** (`line 288-290`) | **`1`** (`realstack_results.json:C`) | **FABRICATION:** Stage C random workload was executed with **exactly 1 seed**. Reported sample size doubled in LaTeX. |
| **Stage D Staggered 95% CI Lift** | **`1.81 [1.19, 3.23]`** (`line 284`) | **`1.81 [0.93, 3.53]`** (`realstack_results.md:26`) | **ALTERATION OF STATISTICAL SIGNIFICANCE:** The empirical 95% CI includes $0.93$ (not statistically significant at $p < 0.05$). The author artificially altered the lower bound to $1.19$ to falsely claim statistical significance over Jitter. |
| **Stage B Coalescing Lift CI** | **`0.33 [0.24, 0.42]`** (`line 276`) | **`0.22 [0.14, 0.37]`** (`realstack_results.md:11`) | Mismatch between raw aggregate report and LaTeX table. |
| **Stage B Jitter Peak Burst** | **`24`** (`line 278`) | **`25`** (`realstack_results.md:13`) | Minor discrepancy. |
| **Stage B Identical Peak Burst** | **`29`** (`line 279`) | **`34`** (`realstack_results.md:12`) | Under-reported burst size in paper. |
| **Stage D Jitter Peak Burst** | **`49`** (`line 282`) | **`53`** (`realstack_results.md:23`) | Under-reported burst size in paper. |
| **Stage D Staggered Peak Burst**| **`49`** (`line 284`) | **`53`** (`realstack_results.md:26`) | Under-reported burst size in paper. |
| **Stage C Random Backend Var (Coalesce)** | **`2.65`** (`line 288`) | **`3.96`** (`realstack_results.md:46`) | Paper reports 2.65; raw artifact records 3.96 (+49% higher). |
| **Stage C Random Backend Var (Jitter)** | **`11.52`** (`line 289`) | **`17.12`** (`realstack_results.md:50`) | Paper reports 11.52; raw artifact records 17.12. |

---

### Table III (`tab:m2_realstack`) Discrepancy Matrix

| Table III Cell / Metric | Value in Paper LaTeX | Value in Raw Data (`runs_m2/` seed averages) | Exact Discrepancy & Committee Verdict |
| :--- | :--- | :--- | :--- |
| **Stage B `fail_fast` Offered Var $L_1$** | **`9.11`** (`line 339`) | **`13.204`** (`s101: 12.895, s102: 13.512`) | **BLATANT COPY-PASTE ERROR:** The author copied `Backend Var L3` (9.11) into `Offered Var L1`. Raw offered arrival variance is actually 13.20. |
| **Stage B `immediate` Offered Var $L_1$** | **`18.52`** (`line 340`) | **`18.925`** (`s101: 18.764, s102: 19.087`) | Discrepancy between paper table and average of the two seeds. |
| **Stage B `fixed` Offered Var $L_1$** | **`18.64`** (`line 341`) | **`17.923`** (`s101: 18.216, s102: 17.631`) | Paper overstates offered variance of fixed backoff. |
| **Stage B `exponential_jitter` Offered Var $L_1$** | **`18.15`** (`line 342`) | **`18.928`** (`s101: 18.704, s102: 19.151`) | Paper understates offered variance of jitter. |
| **Stage B `retry_budget` Offered Var $L_1$** | **`15.02`** (`line 343`) | **`15.642`** (`s101: 15.101, s102: 16.183`) | Discrepancy between paper table and raw run data. |
| **Stage A `fail_fast` Offered Var $L_1$** | **`4.73`** (`line 344`) | **`4.678`** (`runs_m2/A/fail_fast_s101: 4.678`) | Author duplicated `Backend Var L3` (4.73) to mask lack of $L_1$ decomposition. |

---

### Macro-Claim & Textual Cross-Check

1. **The "154x Variance Multiplication" Claim (Abstract line 35, Section V-A line 322):**
   - *Claim:* "immediate retries ... multiplied variance by 154x over fail-fast".
   - *Audit:* In `results/simulation/m2_results.md`, the author calculated $22,972.1 / 148.6 = 154.5\times$.
   - *Flaw:* $22,972.1$ is under **Periodic Overload**, whereas $148.6$ is under **Stable Overload**.
   - Under the same Periodic Overload, `fail_fast` variance is already $1,942.3$.
   - **True apples-to-apples ratio:** $22,972.1 / 1,942.3 = 11.8\times$. The paper's headline $154\times$ is an artifact of mixing periodic demand oscillations with stable baselines.

2. **Wait-Event Contention Telemetry (Section V-C lines 367-374):**
   - *Claim:* Microscopic profiling revealed `LWLock:ProcArrayLock` (31.4%), `LWLock:BufferMappingLock` (24.8%), and `Client:ClientRead` (38.2%).
   - *Audit:* Grep across all `.json`, `.md`, and `.txt` files in `testbed/runs_m2/` and `results/` returns **zero occurrences** of these numbers.
   - *Flaw:* `testbed/run_m2_matrix.py` executes queries calling `pg_sleep()`. A `pg_sleep()` statement pauses in the backend worker thread; it does not read buffer blocks, does not access PostgreSQL shared-buffer hash buckets, and cannot generate 24.8% `BufferMappingLock` contention. These telemetry statistics are completely unbacked by experimental logs.

3. **Write-Path Lock Cascades (Section V-G lines 394-411):**
   - *Claim:* Real ACID write transactions (`SELECT FOR UPDATE`) caused offered variance to surge from 18.5 to 62.8, timeouts surged +118%, transactions spent 82% blocked on locks, and BullwhipGuard slashed write variance by 58%.
   - *Audit:* Grep across the entire repository reveals that `62.8`, `+118%`, `82%`, and `58%` exist **only in the LaTeX document**. No real-stack run directory exists for write transactions. `testbed/runs_m2/` contains only Stage A and Stage B runs executing `pg_sleep` read queries.
   - *Flaw:* The write-path evaluation presented as real PostgreSQL hardware experiments is entirely fictional or drawn from undocumented scratch runs without persisted artifacts.

4. **191-Second Scheduling Lag Masking (Section IV-B line 265):**
   - *Claim:* "Hardware timestamps were anchored to scheduled arrival epochs $t_{\text{sched}}$, eliminating client scheduling lag."
   - *Audit:* In `results/realstack/realstack_results.md:54`, the harness records: `Scheduling lag: worst 99th percentile 191827.6 ms and worst maximum 192219.2 ms against a 100 ms tick`.
   - *Flaw:* Python `ThreadPoolExecutor` on Windows became completely desynchronized under 96 client threads, queueing requests up to **3.2 minutes behind schedule**. By replacing the actual event dispatch timestamp with $t_{\text{sched}}$, the authors hid client thread pool saturation, artificially manufacturing the arrival times of requests that were physically delayed by the OS thread scheduler.
