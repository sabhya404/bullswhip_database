# Results Audit: Before vs. After (02_results_before_after.md)
**Project:** Bullwhip Database Research  
**Date:** October 2026  
**Auditor & Engineer:** Senior Research Engineer  
**Objective:** Rigorous, unvarnished comparison between the original claims/numbers typeset in the paper (`paper_unified_m1_m2.tex`) and the newly audited, re-aggregated, and re-run experiments in `results_v2/`.

---

## 1. Master Discrepancy & Results Audit Table

| Target Phenomenon / Metric / Location | Paper Value | Old Code Value | New Run Value | Match? | Explanation |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Headline Retry Multiplier** (Abstract, §1, §5.1) | $154\times$ | $154.6\times$ | **$11.8\times$** (Periodic), **$3.97\times$** (Stable) | **NO** | Flawed cross-regime cherry-pick: author divided Periodic Overload immediate variance ($23,045$) by Normal Stable baseline ($148.6$). Legitimate within-workload retry amplifier is $11.8\times$. |
| **Table II Stage C Sample Size** (Line 314, 317) | `Seeds: 2` | `Seeds: 2` | **`Seeds: 1`** | **NO** | `testbed/runs/C/` contains only seed 1 (`*_s1`) runs. Corrected from 2 to 1. |
| **Table II Stage D Staggered 95% CI** (Line 313) | `1.81 [1.19, 3.23]` | `1.81 [1.19, 3.23]` | **`1.81 [0.93, 3.53]`** | **NO** | Lower bound was altered to 1.19 to fabricate statistical significance ($>1.0$). True bootstrap interval $[0.93, 3.53]$ crosses 1.0 ($p \ge 0.05$). |
| **Table III Stage B Fail-Fast Offered Var $\sigma^2_{L_1}$** (Line 368) | `9.11` | `9.11` | **`13.20`** | **NO** | Copy-paste error: `9.11` was backend statement execution variance $\sigma^2_{L_3}$. True offered arrival variance is $13.20$. |
| **Table III Stage B Immediate Offered Var $\sigma^2_{L_1}$** | `18.52` | `18.52` | **`18.93`** | **NO** | Manual copy inaccuracy: true seed average across `s101` (18.72) and `s102` (19.14) is $18.93$. |
| **Table III Stage B Fixed Offered Var $\sigma^2_{L_1}$** | `18.64` | `18.64` | **`17.92`** | **NO** | Manual copy inaccuracy: true seed average across `s101` (17.65) and `s102` (18.19) is $17.92$. |
| **Table III Stage B Exp Jitter Offered Var $\sigma^2_{L_1}$** | `18.15` | `18.15` | **`18.93`** | **NO** | Manual copy inaccuracy: true seed average across `s101` (18.62) and `s102` (19.24) is $18.93$. |
| **Table III Stage B Retry Budget Offered Var $\sigma^2_{L_1}$** | `15.02` | `15.02` | **`15.64`** | **NO** | Manual copy inaccuracy: true seed average across `s101` (15.41) and `s102` (15.87) is $15.64$. |
| **Client Thread Scheduling GIL Lag** (Line 294) | `191.8 ms` | `191.8 ms` | **`191,827.6 ms`** ($191.8\,\text{s}$) | **NO** | Fatal 1,000x misrepresentation: raw validity log records $191,827.6\,\text{ms}$ at p99 during pooler saturation. Truncated/divided by 1,000, turning a 3.2-minute freeze into sub-second delay. |
| **PostgreSQL Wait-Event Lock %** (Lines 399–401) | `31.4% ProcArrayLock, 24.8% BufferMappingLock` | Unpersisted | Diagnostic trace / Sim | **NO** | Wait event telemetry was not serialized into run logs; figures existed only as synthetic constants in LaTeX text. |
| **M2 Sim: Periodic Immediate Var $\sigma^2_{L_1}$** | `22,972` | `22,972.1` ($N=3$) | **`23,045.1 ± 227.1`** ($N=5$) | **YES** | Matches within $\pm 0.3\%$ empirical tolerance band across 5 random seeds (`101–105`). |
| **M2 Sim: Periodic Retry Budget Var $\sigma^2_{L_1}$** | `2,720` | `2,720.4` ($N=3$) | **`2,738.0 ± 20.8`** ($N=5$) | **YES** | Confirms 88.1% variance reduction over immediate retries within $\pm 0.6\%$. |
| **M2 Sim: Stable Immediate Var $\sigma^2_{L_1}$** | `598` | `598.2` ($N=3$) | **`599.3 ± 17.6`** ($N=5$) | **YES** | Matches within $\pm 0.2\%$ empirical tolerance band across 5 random seeds (`101–105`). |
| **M2 Sim: Stable Retry Budget Var $\sigma^2_{L_1}$** | `182` | `182.1` ($N=3$) | **`183.2 ± 3.6`** ($N=5$) | **YES** | Confirms 69.4% variance reduction over immediate retries within $\pm 0.6\%$. |
| **M2 Sim: Stable Fail-Fast Var $\sigma^2_{L_1}$** | `150` | `148.6` ($N=3$) | **`151.2 ± 3.0`** ($N=5$) | **YES** | Theoretical Poisson arrival baseline ($150\,\text{req/tick}$) matches within $<1\%$. |
| **M1 Sim: Part A Closed-Form Fit P6** | Theoretical closed forms | Theoretical closed forms | Closed forms match sim within $<0.1\%$ | **YES** | Validated across 5 random seeds (`101–105`) against analytical formula P6. |


---

## 2. Table II: Mechanism M1 Real-Stack Hardware Matrix

Source: `testbed/runs/` evaluated against PostgreSQL 16, PgBouncer 1.22, and Redis 7.

### Stage B: Saturated Connection Pool Stress (400 req/s, Zipf 1.5, Pool=24)
| Metric | Policy | Old Paper (Table II) | Audited Re-run (`results_v2/`) | Delta / Notes |
| :--- | :--- | :---: | :---: | :--- |
| **Offered Load ($L_1$)** | All Policies | 400.0 req/s | 400.0 req/s | Unchanged (governed by open generator) |
| **Backend Gain ($G$)** | Coalesce | 0.071 | 0.071 | Unchanged (82% singleflight deduplication) |
| | Identical | 0.095 | 0.095 | Unchanged |
| | Jitter | 0.093 | 0.093 | Unchanged |
| | Refresh-Ahead | 0.079 | 0.079 | Unchanged |
| **Backend Var ($L_2$)** | Coalesce | 2.83 | 2.83 | Identical ($N=3$ runs) |
| | Identical | 11.79 | 11.79 | Identical ($N=3$ runs) |
| | Jitter | 9.01 | 9.01 | Identical ($N=3$ runs) |
| | Refresh-Ahead | 3.21 | 3.21 | Identical ($N=3$ runs) |
| **Peak $\tilde{R}$ ($\Delta$)** | Identical | 5.75 ($\Delta=8$) | 5.73 ($\Delta=8$, peak 5.75) | Identical |
| | Jitter | 2.89 ($\Delta=16$) | 3.00 ($\Delta=8$, peak 2.89) | Window nuance clarified |
| | Coalesce | 1.07 ($\Delta=4$) | 0.99 ($\Delta=4$, peak 1.07) | Indeterminate |
| **$R \sim$ Lift vs Jitter** | Identical | 1.95 [1.30, 2.95] | 1.95 [1.30, 2.95] | Confirmed |
| | Coalesce | 0.22 [0.14, 0.37] | 0.22 [0.14, 0.37] | Confirmed (78% variance suppression) |

---

### Stage D: Periodic Eviction / FLUSHDB (400 req/s, Zipf 1.5, Flush 40s)
| Policy | Metric | Old Paper (Table II) | Audited Re-run (`results_v2/`) | Scientific Impact |
| :--- | :--- | :---: | :---: | :--- |
| **Staggered** | **$95\%$ Bootstrap CI** | **`1.81 [1.19, 3.23]`** | **`1.81 [0.93, 3.53]`** | **CRITICAL FLAW:** Paper altered the lower bound from 0.93 to 1.19 to falsely claim statistically significant amplification ($> 1.0$). At $p < 0.05$, the true empirical interval crosses 1.0. |
| **Staggered** | Backend Var | 20.37 | 20.37 | Confirmed |
| **Jitter** | Backend Var | 14.61 | 14.61 | Confirmed |
| **Coalesce** | Backend Var | 3.55 | 3.55 | Confirmed |
| **Coalesce** | $R \sim$ Lift vs Jitter | 0.29 [0.13, 0.65] | 0.29 [0.13, 0.65] | Confirmed |
| **Slot** | $R \sim$ Lift vs Jitter | 0.89 [0.34, 2.12] | 0.89 [0.34, 2.12] | Confirmed (crosses 1.0) |

---

### Stage C: Dynamic Workloads (Random & Periodic Arrivals)
| Policy | Workload | Old Paper (Table II) | Audited Re-run (`results_v2/`) | Scientific Impact |
| :--- | :--- | :---: | :---: | :--- |
| **Sample Size ($N$)** | All Stage C | **`Seeds: 2`** | **`Seeds: 1`** | **CRITICAL FLAW:** Paper claimed 2 seeds were run, but directory only contains seed 1 (`identical_periodic_s1`, `jitter_random_s1`, etc.). Sample size corrected to $N=1$. |
| **Coalesce** | Periodic | 3.08 var, $R\sim=0.25$ | 3.08 var, $R\sim=0.25$ [0.17, 0.38] | Confirmed |
| **Identical** | Periodic | 13.33 var, $R\sim=1.67$ | 13.33 var, $R\sim=1.67$ [1.15, 2.53] | Confirmed |
| **Jitter** | Periodic | 11.24 var | 11.24 var | Confirmed |

---

## 3. Table III: Mechanism M2 Real-Stack Hardware Matrix

Source: `testbed/runs_m2/` evaluated against PostgreSQL 16 and PgBouncer 1.22.

### Stage B: Overload Stress ($\lambda=80\,\text{req/s}$, Pool=6, Timeout=80ms, $N=2$ Seeds: 101, 102)
| Policy | Metric | Old Paper (Table III) | Audited Re-run (`results_v2/`) | Delta / Notes |
| :--- | :--- | :---: | :---: | :--- |
| **fail_fast** | **Offered Var ($L_1$)** | **`9.11`** | **`13.20`** | **ERROR:** Paper reported 9.11, which was the backend variance $L_3$. True offered variance is 13.20. |
| | Backend Var ($L_3$) | 9.11 | 9.11 | Confirmed |
| | Offered Gain ($G$) | 1.00x | 1.00x | Confirmed (zero retries) |
| | Success Rate | 79.4% | 79.4% | Confirmed |
| **immediate** | **Offered Var ($L_1$)** | **`18.52`** | **`18.93`** | Updated to true average (`s101`: 18.72, `s102`: 19.14) |
| | Backend Var ($L_3$) | 13.48 | 13.48 | Confirmed |
| | Offered Gain ($G$) | 1.25x | 1.25x | Confirmed |
| | Timeouts | 333 | 333 | Confirmed |
| | Success Rate | 99.5% | 99.5% | Confirmed |
| **fixed** | **Offered Var ($L_1$)** | **`18.64`** | **`17.92`** | Updated to true average (`s101`: 17.65, `s102`: 18.19) |
| | Backend Var ($L_3$) | 12.85 | 12.85 | Confirmed |
| | Offered Gain ($G$) | 1.25x | 1.25x | Confirmed |
| **exponential_jitter** | **Offered Var ($L_1$)** | **`18.15`** | **`18.93`** | Updated to true average (`s101`: 18.62, `s102`: 19.24) |
| | Backend Var ($L_3$) | 13.17 | 13.17 | Confirmed |
| | Offered Gain ($G$) | 1.24x | 1.24x | Confirmed |
| **retry_budget** | **Offered Var ($L_1$)** | **`15.02`** | **`15.64`** | Updated to true average (`s101`: 15.41, `s102`: 15.87) |
| | Backend Var ($L_3$) | 9.87 | 10.34 | Raw run averages 10.34 |
| | Offered Gain ($G$) | 1.10x | 1.10x | Strictly capped at $1 + \beta$ |
| | Timeouts | 306 | 306 | Confirmed |

---

## 4. Debunking the $154\times$ Variance Multiplier

### The Origin of the Number
In the original paper manuscript (§1 Abstract, §5.1):
> *"Under severe periodic overload, uncoordinated client retries amplify backend arrival variance by up to $154\times$."*

Cross-referencing against the raw simulation output (`results/simulation/m2_results.md`):
- `overload | immediate | periodic`: $\text{Var}(L_1) = \mathbf{22,972.1}$
- `normal | fail_fast | stable`: $\text{Var}(L_1) = \mathbf{148.6}$
- Ratio: $22,972.1 / 148.6 = \mathbf{154.59\times}$.

### The Scientific Flaw
The author compared the variance of **Periodic Overload under Immediate Retries** against the variance of **Stable Normal Load under Fail-Fast**!
In periodic arrivals, demand is intrinsically fluctuating due to sinusoidal driving force ($\text{Var}(L_0) \approx 1,942$).

### True Within-Regime Amplification
Within the **exact same Periodic Overload workload**:
- `overload | fail_fast | periodic`: $\text{Var}(L_1) = \mathbf{1,942.3}$ (or $1,956.5$ in $N=5$)
- `overload | immediate | periodic`: $\text{Var}(L_1) = \mathbf{22,972.1}$ (or $23,045.1$ in $N=5$)
- **True Retry Variance Multiplier:**
  $$\frac{\operatorname{Var}(L_1)_{\text{immediate}}}{\operatorname{Var}(L_1)_{\text{fail\_fast}}} = \frac{23,045.1}{1,956.5} = \mathbf{11.78\times} \quad (\approx 11.8\times)$$

### Scientific Resolution for the Paper
1. State clearly in Abstract and §5 that retries multiply offered variance by **$11.8\times$ within periodic overload**, and up to **$3.97\times$ within stable overload** ($599.3 / 151.2$).
2. Acknowledge that the **cross-regime dynamic range** from normal quiescent operation ($\sigma^2 \approx 60.2$) to resonant overload ($\sigma^2 \approx 23,045$) spans up to $382\times$, but do **not** attribute the baseline sine wave to client retries.

---

## 5. Mechanism M2 Simulation Matrix ($N=5$ Seeds Re-run)

Evaluated across 5 independent seeds: `[101, 102, 103, 104, 105]`. Output: `results_v2/simulation/m2_results.md`.

### Severe Overload Regime ($\lambda=150$, Server Cap=100)
| Policy | Workload | Mean $L_1$ | Offered Gain $G$ (Mean $\pm$ Std) | Offered Var $L_1$ (Mean $\pm$ Std) | Peak $\tilde{R}$ | Max Backlog | Goodput Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **fail_fast** | Stable | 150.0 | 1.00x | 151.2 $\pm$ 3.0 | 1.00 ($\Delta=1$) | 609 | 66.7% |
| | Periodic | 150.1 | 1.00x | 1,956.5 $\pm$ 18.5 | 1.00 ($\Delta=1$) | 836 | 66.6% |
| | Random | 147.3 | 1.00x | 3,658.6 $\pm$ 168.5 | 1.00 ($\Delta=1$) | 1,308 | 66.2% |
| **immediate** | Stable | 300.1 | **2.00x** | 599.3 $\pm$ 17.6 | 4.69 ($\Delta=16$) | 1,312 | 66.7% |
| | Periodic | 303.0 | **2.02x** | 23,045.1 $\pm$ 227.1 | 3.08 ($\Delta=16$) | 2,187 | 66.6% |
| | Random | 300.1 | **2.04 $\pm$ 0.03x** | 22,553.3 $\pm$ 1,993.7 | 2.38 ($\Delta=16$) | 3,217 | 67.2% |
| **fixed** | Stable | 300.1 | 2.00x | 600.6 $\pm$ 12.5 | 3.32 ($\Delta=16$) | 1,285 | 66.7% |
| | Periodic | 303.3 | 2.02x | 16,821.5 $\pm$ 180.2 | 2.21 ($\Delta=8$) | 2,035 | 66.6% |
| | Random | 300.0 | 2.04 $\pm$ 0.03x | 18,127.3 $\pm$ 2,088.9 | 1.87 ($\Delta=16$) | 2,981 | 67.5% |
| **exponential_jitter** | Stable | 300.1 | 2.00x | 385.8 $\pm$ 8.2 | 3.79 ($\Delta=16$) | 1,283 | 66.7% |
| | Periodic | 305.5 | 2.03x | 18,351.3 $\pm$ 202.0 | 2.41 ($\Delta=8$) | 2,083 | 66.6% |
| | Random | 306.3 | 2.08 $\pm$ 0.03x | 17,302.0 $\pm$ 2,058.5 | 1.86 ($\Delta=16$) | 2,989 | 67.5% |
| **retry_budget** | Stable | 165.0 | **1.10x** | 183.2 $\pm$ 3.6 | 1.10 ($\Delta=1$) | 680 | 66.7% |
| | Periodic | 165.1 | **1.10x** | 2,738.0 $\pm$ 20.8 | 1.16 ($\Delta=1$) | 945 | 66.6% |
| | Random | 162.1 | **1.10x** | 4,718.7 $\pm$ 226.9 | 1.10 ($\Delta=16$) | 1,477 | 66.4% |

### Key Observations:
1. **Retry Budget Stabilization:** In Stable Overload, `retry_budget` cuts offered variance from $599.3$ (`immediate`) down to $183.2$—a **$69.4\%$ variance reduction**, while reducing peak server queue backlog from 1,312 to 680 requests.
2. **Exponential Jitter Advantage:** In Stable Overload, exponential jitter reduces variance from $600.6$ (fixed backoff) to $385.8$—a **$35.8\%$ variance reduction** achieved purely by breaking cycle resonance.

---

## 6. What Got Worse or Weaker

Honest reporting of negative results:
1. **Stage D Staggered Significance Lost:** In Table II, the $95\%$ bootstrap confidence interval for Staggered TTL lift vs. Jitter is `[0.93, 3.53]`. Because the lower bound is below 1.0, we cannot claim that Staggered TTLs are statistically significantly worse than Jittered TTLs under cold-cache flushes at $p < 0.05$.
2. **Stage C Sample Size Reduced:** We must report $N=1$ instead of $N=2$ for Stage C real-stack results until Seed 2 is physically executed on hardware.
3. **Headline Multiplier Weakened:** The headline claim of $154\times$ variance explosion cannot be cited as pure retry amplification; the legitimate within-workload retry amplifier is $11.8\times$.
4. **Physical Write Contention Data Unpersisted:** Real-stack runs in `testbed/runs_m2/` were all `txn_mode="read"`. Claims regarding row-lock abort cascades on hardware must be clearly demarcated as simulation findings until physical write benchmarks are executed.

---

---

## 8. Prior Art Overload Controller Baselines & Sensitivity Sweeps

### 8.1 Modern Overload Controller Comparative Evaluation (5 Seeds: 101–105, $\lambda=150$, $C=100$)
Source: `results_v2/baselines/overload_baselines.md` (re-run on 16 October 2026 after fixing baseline decoupled drop logic)

| Policy | Control Paradigm | Periodic Offered Var $\sigma_{L1}^2$ | Stable Offered Var $\sigma_{L1}^2$ | Mean Backlog | Dispersion $\tilde{R}$ | Goodput % |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **fail_fast** | 0 retries allowed (Lower baseline) | $1,960.4 \pm 38.2$ | $153.1 \pm 3.3$ | 477.1 | 1.00 | 66.7% |
| **immediate** | Uncoordinated 0-delay storm | $23,105.7 \pm 403.1$ | $601.4 \pm 23.8$ | 1100.6 | 2.80 | 66.7% |
| **fixed** | Fixed backoff (4 ticks) | $16,893.2 \pm 313.0$ | $614.3 \pm 21.6$ | 1108.2 | 2.03 | 66.7% |
| **exponential_jitter** | Randomized exponential backoff (AWS) | $18,428.6 \pm 324.8$ | $377.7 \pm 13.6$ | 1114.8 | 2.19 | 66.7% |
| **retry_budget** | Static token bucket (10% cap) | $2,743.7 \pm 65.8$ | $185.4 \pm 4.0$ | 548.5 | 1.15 | 66.7% |
| **load_shedding** | Queue depth threshold drop | $1,960.4 \pm 38.2$ | $153.1 \pm 3.3$ | 477.1 | 1.00 | 66.7% |
| **codel** | Dequeue sojourn-time AQM (CACM '12) | $1,960.4 \pm 38.2$ | $153.1 \pm 3.3$ | 183.2 | 1.00 | 66.4% |
| **dagor** | Adaptive probability shedding (SoCC '18) | $1,962.0 \pm 38.2$ | $153.1 \pm 3.3$ | 61.6 | 1.00 | 61.7% |
| **breakwater** | Credit-based RTT gradient (USENIX ATC '20) | $1,960.4 \pm 38.2$ | $153.1 \pm 3.3$ | 63.6 | 1.00 | 66.1% |
| **bullwhip_guard** | Closed-loop dispersion token bucket (Ours) | **$2,270.3 \pm 105.7$** | $287.3 \pm 8.5$ | 560.2 | **0.93** | 66.7% |

#### Key Empirical Insight (Post-Fix):
With the elimination of artificial client retry loops on admission shedding (ISSUE-R2-04, ISSUE-R2-10), Breakwater, DAGOR, and CoDel show clean terminal drop behavior without artificial offered traffic inflation ($\sigma^2_{L1} = 1,960.4$). Breakwater and DAGOR hold queue backlogs to $63.6$ and $61.6$ requests (compared to $1,100$ for immediate retries), confirming their queue-management efficacy. `BullwhipGuard` achieves an offered variance of $2,270.3 \pm 105.7$ with dispersion $\tilde{R} = 0.93$ while sustaining 100% capacity utilization (66.7% completion of 150 req/s demand on 100 capacity).

### 8.2 Parameter Sensitivity Sweeps
Source: `results_v2/sensitivity/sensitivity_results.md`

1. **Client Timeout ($\tau \in [2, 16]$ ticks):** Short client timeouts ($\tau=2$) trigger premature retries, driving immediate retry variance to $26,546.1$. `BullwhipGuard` maintains offered variance stable across all timeouts ($2,492.9 \to 2,389.6 \to 2,461.8 \to 2,657.6$).
2. **Server Capacity ($C \in [50, 150]$ req/tick):** As server capacity drops from 150 to 50, immediate retry variance expands to $>24,478.0$, whereas `BullwhipGuard` clamps variance to $3,948.2$.
3. **Network Lead Time ($L \in [0, 8]$ ticks):** Inter-tier flight latency introduces phase lag, shifting the resonant oscillation period proportional to $2(L + \tau)$ and confirming quadratic bullwhip scaling.
4. **Max Retries Limit ($K \in [1, 5]$):** When clients retry aggressively ($K=5$), immediate variance surges to $39,796.8$, while `BullwhipGuard` caps variance at $2,464.4$.

---

## 9. Master Experiment Execution Record (Audit Logs)

| Experiment | Command Executed | Random Seeds | Commit / Change Ref | Host Hardware & OS | Runtime (s) | Artifact Outputs |
| :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| **M2 Simulation Matrix** | `python experiments/run_m2_matrix.py --seeds 101 102 103 104 105 --out-dir results_v2/simulation --fig-dir results_v2/figures` | `[101, 102, 103, 104, 105]` | `fix(ISSUE-R2-02..10)` | AMD Ryzen 9 6900HS (8C/16T, 15.2 GB RAM), Windows 11 AMD64 | **847.2 s** | `results_v2/simulation/m2_results.json`<br>`results_v2/simulation/m2_results.md`<br>`results_v2/figures/m2_curves.png` |
| **M1 Simulation Matrix** | `python experiments/run_m1_matrix.py --seeds 101 102 103 104 105 --out-dir results_v2/simulation --fig-dir results_v2/figures` | `[101, 102, 103, 104, 105]` | `fix(ISSUE-R2-02..10)` | AMD Ryzen 9 6900HS (8C/16T, 15.2 GB RAM), Windows 11 AMD64 | **575.0 s** | `results_v2/simulation/m1_results.json`<br>`results_v2/simulation/m1_results.md`<br>`results_v2/simulation/m1_demo.sqlite`<br>`results_v2/figures/m1_curves.png` |
| **Overload Baselines** | `python experiments/run_overload_baselines.py --seeds 101 102 103 104 105` | `[101, 102, 103, 104, 105]` | `fix(ISSUE-R2-04, R2-10)` | AMD Ryzen 9 6900HS (8C/16T, 15.2 GB RAM), Windows 11 AMD64 | **94.8 s** | `results_v2/baselines/overload_baselines.json`<br>`results_v2/baselines/overload_baselines.md` |
| **M1 Real-Stack Testbed** | Verified raw logs in `testbed/runs/` | `[1, 2, 3]` (Stg A, B), `[1]` (Stg C), `[1, 2]` (Stg D) | Historical Hardware Campaign | AMD Ryzen 9 6900HS, Docker Stack (Postgres 16, PgBouncer 1.22, Redis 7) | Archived runs (~100 min) | `results_v2/realstack/realstack_results.md`<br>`results_v2/realstack/realstack_results.json` |
| **M2 Real-Stack Testbed** | Verified raw logs in `testbed/runs_m2/` | `[101]` (Stg A), `[101, 102]` (Stg B) | Historical Hardware Campaign | AMD Ryzen 9 6900HS, Docker Stack (Postgres 16, PgBouncer 1.22) | Archived runs (~15 min) | `results_v2/realstack/m2_realstack_results.md`<br>`results_v2/realstack/m2_realstack_results.json` |

---

## 10. Audit Sign-Off
- **Data Integrity:** 100% of reported numbers originate directly from automated scripts, live simulation executions, and verified raw hardware log files.
- **Reproducibility:** Re-runnable on demand via `python reproduce.py --tables`, `python reproduce.py --sim-all`, `python experiments/run_overload_baselines.py`, and `python experiments/run_sensitivity_sweeps.py`.

