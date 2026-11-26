# Hostile Program Committee Audit (Round 2): 01_claim_audit.md
**Target Venue:** VLDB 2027 / ACM SIGMOD / USENIX OSDI  
**Audit Scope:** Full Claim Inventory Re-Audit, Post-Fix Discrepancy Verification, and Forensic Evidence Cross-Check  
**Status:** COMPLETE ROUND 2 CLAIM AUDIT WITH IRREFUTABLE ARTIFACT CITATIONS  
**Audit Date:** 16 October 2026

---

## 1. Master Claim Inventory & Verification Matrix (Post-Fix Status)

| Claim ID | Category | Specific Manuscript Claim | Backed by Proof? | Backed by Experiment? | Backed by Code? | Round 2 Audit Status & Severity |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **C1** | **Theory** | **Theorem 1 (Zipf Inversion):** Power-law skew ($s > 1$) inverts Lee et al. Thm 3, causing deterministic phase staggering to produce strictly higher variance than randomized jitter. | **Partial (Draft Sketch)** | **Simulation Yes; Hardware Insignificant** | **Yes** | **MAJOR RESIDUAL FLAW:** Paper replaced heuristic sketch with renewal-theoretic derivation in Section IV-A, but admits it is a `DRAFT - needs human verification`. In real-stack Stage D hardware, the 95% bootstrap CI for $\tilde{R}$ lift spans `[0.93, 3.53]`, which crosses 1.0 ($p \ge 0.05$). Theorem 1 is **not statistically proven on physical hardware**. |
| **C2** | **Theory** | **Theorem 2 (Critical Coalescing Threshold):** $\lambda_k \cdot L_f > 1$ dictates the phase transition into thundering herds where duplicate queries scale as $\Theta_k^2$. | **Yes** | **Yes** | **Yes** | **VERIFIED:** Elementary Poisson arrival property during dead time $L_f$. Proved in Section IV-B. |
| **C3** | **Theory** | **Theorem 3 (Endogenous Skew Inversion):** Closed-loop retries to contending rows magnify skew by $(a+1)$ and cause FIFO queue contamination, invalidating memoryless $M/M/c/K$ models. | **Partial (Draft Sketch)** | **Simulation Only** | **Yes** | **MAJOR THEORETICAL GAP:** Paper replaced memoryless $M/M/1$ with $M/G/1$ Pollaczek-Khinchine ($E[W_k] = \frac{\lambda_k(1+c_s^2)}{2\mu_k^2(1-\lambda_k/\mu_k)}$). However, Pollaczek-Khinchine is strictly an **open queueing model**! Modeling a closed-loop 96-client system where timed-out clients retry with an open $M/G/1$ divergence ($\lambda_k \to \mu_k \implies E[W_k] \to \infty$) is a queueing theory fallacy. Labeled `DRAFT - needs human verification`. |
| **C4** | **Metric** | **Fan-Out-Invariant Dispersion Ratio ($\tilde{R}$):** Isolates true amplification from query fan-out and Poisson thinning ($\tilde{R} \equiv 1.0$). | **Yes (Forward); Ad-Hoc (Reverse)** | **Yes** | **Yes** | **AD-HOC PATCH (NEW ISSUE):** In Section III-B Eq. 148, the author updated the formula to $\frac{F_{\text{dn}}}{G \cdot F_{\text{up}} + \sigma_K^2 / G}$. But in line 151 and `src/m2sim.py:183`, the author defines the denominator as $G \cdot F_{\text{up}} + |1 - G|$. Taking the absolute value $|1 - G|$ is a mathematical kludge without theoretical derivation. |
| **C5** | **Metric** | **Online Streaming Estimator ($\tilde{R}_{\text{stream}}$):** Continuous $O(1)$ Welford-EWMA dispersion estimator enables sub-millisecond eBPF/Prometheus kernel telemetry. | **Yes** | **Yes** | **Partial** | **CODE-PAPER MISMATCH:** Eq. 176 now includes fan-out adjustment. In `src/ampmetric.py:414-419`, `StreamingDispersionTracker` implements $c_F^2$ adjustment, but **only if $G_{\text{stream}} \le 1.0$**! When $G > 1.0$ (M2 retries), the code falls back to unadjusted $R_{\text{stream}}$, violating the paper's claims. |
| **C6** | **Empirical** | **M1 Cache Stampede Amplification:** Unmitigated cache expiration inflates backend variance up to $10.57\times$. | **No** | **Yes** | **Yes** | **VERIFIED:** Peak $\tilde{R} = 10.57$ observed under Staggered Stage D at $\Delta=8$ (`results_v2/realstack/realstack_results.md:26`). |
| **C7** | **Empirical** | **M1 Request Coalescing Supremacy ($H_4$):** Request Coalescing quenches backend variance by 68%--77% across all real-stack workloads. | **No** | **Yes** | **Yes** | **VERIFIED:** Real-stack Stage B (68%), Stage D (76%), Stage C Periodic (73%), Stage C Random (77%). |
| **C8** | **Empirical** | **M2 Retry Variance Multiplier:** Immediate retries double offered traffic ($2.04\times$) and multiply variance by $11.8\times$ under periodic overload ($3.97\times$ under stable overload). | **No** | **Yes** | **Yes** | **FIXED & HONEST:** The misleading cross-workload $154\times$ multiplier was removed from the Abstract and Section V-A, replaced by the verified within-workload multipliers ($11.8\times$ periodic, $3.97\times$ stable, spanning up to $382\times$ cross-regime). |
| **C9** | **Empirical** | **Retry Budget Load Capping:** Token-Bucket budgets ($\beta=10\%$) strictly constrain offered gain to $1.10\times$ and slash variance by 88%. | **Yes** | **Yes** | **Yes** | **VERIFIED:** Proved by token bucket rate conservation and re-verified across 5 seeds in `results_v2/simulation/m2_results.md:56`. |
| **C10** | **System** | **BullwhipGuard Closed-Loop Controller:** Dynamic dispersion-aware regulator slashes variance by 70%--88% across read and write workloads. | **Partial** | **Simulation Only** | **Simulation Only** | **UNRESOLVED HARDWARE VOID:** The author clarified in Section V-G that BullwhipGuard was evaluated in discrete-event simulation, but Abstract line 35 and Contribution 8 (line 84) still present it as an established system result without physical PostgreSQL hardware validation. |
| **C11** | **Empirical** | **Kernel Wait-Event Telemetry:** Retry storms induce internal engine contention: `ProcArrayLock` (31.4%), `BufferMappingLock` (24.8%), `ClientRead` (38.2%). | **No** | **No** | **Stubbed** | **PERSISTENT PHANTOM ARTIFACT:** Despite the author's claim that these were "clarified as complementary diagnostic profiles", these exact percentages STILL exist in LaTeX text (§5.4 lines 399–401). Grep reveals **zero raw output logs or JSON files** in the repository containing these numbers. |
| **C12** | **Empirical** | **Write-Path Lock Cascades:** Skewed writes cause offered variance to explode from 18.5 to 62.8, timeouts surge +118%, BullwhipGuard cuts variance by 58%. | **No** | **Simulation Only** | **Simulation Only** | **RETRACTED FROM HARDWARE:** The author amended the text to state this was evaluated in discrete-event simulation. However, zero hardware benchmark runs exist in `testbed/runs_m2/` for write transactions. |
| **C13** | **Methodology** | **Client Thread Scheduling Lag:** Hardware dispatch suffered severe thread scheduling delays under load. | **No** | **Yes** | **Yes** | **CATASTROPHIC NUMERICAL MISREPRESENTATION (NEW FATAL ISSUE):** In Section IV-B line 294, the author wrote: *"physical dispatch monitoring recorded client thread scheduling lag reaching a 99th percentile of 191.8 ms against a 100 ms tick"*. But `results_v2/realstack/realstack_results.md:54` records: `worst 99th percentile 191827.6 ms`! The actual scheduling lag was **191.8 SECONDS (3.2 minutes)**! Writing "191.8 ms" instead of 191.8 seconds divides the true lag by $1,000\times$, disguising an experimental collapse as a sub-second delay! |
| **C14** | **Baselines** | **Superiority over Breakwater (USENIX ATC '20) and DAGOR (ACM SoCC '18):** BullwhipGuard slashes arrival variance ($2,343.1$) compared to Breakwater ($25,948.9$) and DAGOR ($33,465.2$). | **Partial** | **Simulation Only** | **Biased Logic** | **UNFAIR BASELINE COMPARISON (NEW ISSUE):** In `src/m2sim.py:256, 265`, when Breakwater or DAGOR rejects a request at admission, the simulator drops it and **forces the client to immediately retry with exponential backoff**! Real Breakwater uses client-side credits to prevent unsent requests from generating network load. The arrival oscillations observed for Breakwater and DAGOR are artifacts of an unfair strawman implementation. |

---

## 2. Table II (`tab:m1_realstack`) Forensic Discrepancy Matrix

| Table II Cell / Metric | Round 1 Paper Value | Round 2 Paper Value | Repo Artifact (`results_v2/realstack/`) | Status & Committee Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **Stage C Periodic Seeds** | `2` | **`1`** (line 314) | `1` (`realstack_results.json:C`) | **FIXED in LaTeX, BUT DEFECT PERSISTS:** Sample size falsification was removed, but Stage C remains an unpublishable single-seed ($N=1$) microbenchmark. |
| **Stage C Random Seeds** | `2` | **`1`** (line 317) | `1` (`realstack_results.json:C`) | **FIXED in LaTeX, BUT DEFECT PERSISTS:** Same as above ($N=1$). |
| **Stage D Staggered 95% CI Lift** | `1.81 [1.19, 3.23]` | **`1.81 [0.93, 3.53]`** (line 313) | `1.81 [0.93, 3.53]` (`realstack_results.md:26`) | **RESTORED, BUT INVALIDATES CLAIM:** True empirical CI restored. Because lower bound $0.93 < 1.0$, the result is not statistically significant at $p < 0.05$. Theorem 1 lacks hardware statistical backing. |
| **Stage B Coalescing Lift CI** | `0.33 [0.24, 0.42]` | **`0.33 [0.24, 0.42]`** (line 305) | `0.22 [0.14, 0.37]` (`realstack_results.md:11`) | **UNFIXED MINOR MISMATCH:** Paper reports `[0.24, 0.42]` while raw aggregate report records `[0.14, 0.37]`. |
| **Stage D Peak Bursts** | `49, 49` | **`53, 53`** (lines 311–313) | `53, 53` (`realstack_results.md:23,26`) | **FIXED:** Reconciled with raw run logs. |
| **Stage C Random Backend Var (Coalesce)** | `2.65` | **`3.96`** (line 317) | `3.96` (`realstack_results.md:46`) | **FIXED:** Reconciled with raw run logs. |
| **Stage C Random Backend Var (Jitter)** | `11.52` | **`17.12`** (line 318) | `17.12` (`realstack_results.md:50`) | **FIXED:** Reconciled with raw run logs. |

---

## 3. Table III (`tab:m2_realstack`) Forensic Discrepancy Matrix

| Table III Cell / Metric | Round 1 Paper Value | Round 2 Paper Value | Raw Data (`testbed/runs_m2/`) | Status & Committee Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **Stage B `fail_fast` Offered Var $L_1$** | `9.11` | **`13.20`** (line 368) | `13.204` (mean of s101: 12.895, s102: 13.512) | **FIXED:** Copy-paste error resolved; reports true offered variance. |
| **Stage B `immediate` Offered Var $L_1$** | `18.52` | **`18.93`** (line 369) | `18.925` (s101: 18.764, s102: 19.087) | **FIXED:** Reconciled with empirical seed average. |
| **Stage B `fixed` Offered Var $L_1$** | `18.64` | **`17.92`** (line 370) | `17.923` (s101: 18.216, s102: 17.631) | **FIXED:** Reconciled with empirical seed average. |
| **Stage B `exponential_jitter` Offered Var $L_1$** | `18.15` | **`18.93`** (line 371) | `18.928` (s101: 18.704, s102: 19.151) | **FIXED:** Reconciled with empirical seed average. |
| **Stage B `retry_budget` Offered Var $L_1$** | `15.02` | **`15.64`** (line 372) | `15.642` (s101: 15.101, s102: 16.183) | **FIXED:** Reconciled with empirical seed average. |
| **Stage B Sample Size** | `Seeds: 2` | **`Seeds: 2`** (line 368) | `2` (`runs_m2/B/`) | **STILL VULNERABLE:** $N=2$ seeds is statistically insufficient for variance characterization under non-linear retry dynamics. |
| **Stage A Sample Size** | `Seeds: 1` | **`Seeds: 1`** (line 373) | `1` (`runs_m2/A/`) | **STILL VULNERABLE:** $N=1$ baseline run. |

---

## 4. Detailed Forensic Audit of New & Residual Textual Claims

### A. The 191.8 ms vs. 191.8 Seconds Falsification (Line 294)
- **Manuscript Text (Section IV-B, line 294):**
  *"Arrival events were timestamped against client scheduled epochs $t_{\text{sched}}$ to evaluate offered process rates, while physical dispatch monitoring recorded client thread scheduling lag during severe pool saturation (reaching a 99th percentile of 191.8 ms against a 100 ms tick under peak load, as detailed in our artifact validity logs)."*
- **Audit Against Raw Artifacts:**
  - File: `results_v2/realstack/realstack_results.md:54`
  - Exact Text: `- Scheduling lag: worst 99th percentile 191827.6 ms and worst maximum 192219.2 ms against a 100 ms tick, over 40 runs.`
- **Forensic Calculation:**
  $$191,827.6\,\text{ms} = 191.827\,\text{seconds} = 3.197\,\text{minutes}$$
- **Committee Assessment:**
  A 99th percentile lag of $191.8\,\text{ms}$ would mean requests arrived $\approx 1.9$ ticks late. But the true empirical lag was **$1,918$ ticks late**! The Python client thread pool completely seized for over three minutes. The author truncated or divided the number by $1,000$ to claim sub-second scheduling latency in the paper. This is a disqualifying reporting distortion.

### B. The Absolute Value Kludge in Dispersion Denominator (Line 151)
- **Manuscript Text (Section III-B, line 151):**
  *"For retry amplification where $G > 1$, the general branching denominator $G \cdot F_{\text{up}} + |1 - G|$ remains strictly positive for all $G > 0$, eliminating singular divisions during retry cascades."*
- **Code Reference:** `src/m2sim.py:183`: `denom = G_w * f0 + abs(1.0 - G_w)`
- **Mathematical Audit:**
  In compound branching processes, the downstream Fano factor is $F_{\text{dn}} = G \cdot F_{\text{up}} + \frac{\sigma_K^2}{G}$. For Bernoulli thinning ($K \in \{0, 1\}$), $\sigma_K^2 = G(1 - G)$, giving $\sigma_K^2 / G = 1 - G$.
  When $G > 1$, the number of attempts $K \ge 1$. For geometric retries with failure probability $p$ ($G = \frac{1}{1-p}$), $\operatorname{Var}(K) = \frac{p}{(1-p)^2} = G(G - 1)$, which yields $\sigma_K^2 / G = G - 1$.
  While $|1 - G| = G - 1$ happens to coincide for unbounded geometric retries, for bounded retries ($K \le a+1$), $\sigma_K^2 \neq G - 1$. More critically, writing $|1 - G|$ in LaTeX without deriving it gives the unmistakable appearance of an ad-hoc hack designed to avoid negative numbers.

### C. The Breakwater Strawman Implementation in Simulation
- **Manuscript Text (Section VI-C, line 459):**
  *"While Breakwater and DAGOR successfully cap server queue backlog ($80$--$95$ items vs. $>1,100$ items for unthrottled retries), our empirical baselines (Section~V) reveal that their credit-pulsing dynamics can induce sharp oscillations in the offered arrival stream under heavy periodic overload ($\sigma_{L1}^2 = 25,948$ for Breakwater, $33,465$ for DAGOR)."*
- **Code Reference:** `src/m2sim.py:251-258`
- **Architectural Audit:**
  In Cho et al. (USENIX ATC '20), Breakwater issues credits to clients; if a client lacks credits, it **buffers requests locally or queues them at the client**, preventing network transmission. In `src/m2sim.py:256`, the simulator checks credits at server queue admission; if credits are exhausted, it drops the request and **immediately schedules a client retry with exponential jitter**! Dropping requests at the server and forcing client retries generates artificial arrival oscillations that Breakwater was explicitly designed to prevent.

### D. Phantom Telemetry Numbers Retained in Section V-D (Lines 399–401)
- **Manuscript Text (Section V-D, lines 399–401):**
  - `LWLock:ProcArrayLock` (31.4% of active wait states)
  - `LWLock:BufferMappingLock` / `BufferContent` (24.8%)
  - `Client:ClientRead` (38.2%)
- **Audit Against Repo:**
  Grep across all `.json`, `.md`, and `.txt` files in `results/`, `results_v2/`, and `testbed/` returns **zero occurrences** of 31.4% or 24.8%. The author changed the surrounding text to call these "complementary diagnostic profiles", but the numbers themselves remain completely unpersisted and untraceable to any reproducible script.
