# Hostile Program Committee Audit (Round 2): 03_code_audit.md
**Auditor:** Reviewer 6 (R6 - Code and Artifact Auditor)  
**Target Venue:** VLDB 2027 / ACM SIGMOD / USENIX OSDI  
**Audit Scope:** Line-by-Line Code Inspection, Post-Fix Regression Analysis, Baseline Implementation Fidelity, and Numerical Integrity.  
**Audit Date:** 16 October 2026

---

## 1. Master Code Vulnerability & Bug Audit Table (Round 2 Post-Fix Status)

| File & Line | Function / Symbol | Bug / Defect / Vulnerability | Severity | Effect on Results & System | Round 2 Audit Status & Required Action |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `src/m2sim.py:183`<br>`testbed/tb_m2.py:256, 446` | `M2Simulator.step()`<br>`get_dynamic_bullwhip_beta()` | **Ad-Hoc Absolute Value Denominator Kludge:** `denom = G_w * f0 + abs(1.0 - G_w)`. | **MAJOR** | Slapping `abs()` on $(1-G)$ avoids division by zero, but has no theoretical grounding for bounded retries ($K \le a+1$). | Replace ad-hoc `abs(1-G)` with the true compound variance $\sigma_K^2 / G$ calculated from the truncated geometric distribution. |
| `src/ampmetric.py:414-419` | `StreamingDispersionTracker.update()` | **Silent Fallback to Unadjusted Ratio under Retries:** Evaluates fan-out adjustment only `elif self.auto_thinning and G_stream <= 1.0:`; when $G > 1.0$, drops into `else: Rt_stream = R_stream`. | **MAJOR** | During retry cascades where $G > 1.0$, the streaming tracker drops fan-out adjustment entirely and calculates unadjusted $D_d / D_u$, contradicting claims in Section III-C. | Implement explicit retry generation variance tracking for $G > 1.0$ in streaming mode. |
| `src/m2sim.py:251-258`<br>`src/m2sim.py:260-267` | `simulate_m2()` | **Flawed Breakwater & DAGOR Simulation Harness:** Server-side admission drop forces client to immediately retry with exponential jitter. | **MAJOR** | Artificially induces violent arrival oscillations ($\sigma_{L1}^2 = 25,948$ and $33,465$) for baselines, creating a strawman to demonstrate BullwhipGuard superiority. | Model Breakwater correctly: clients buffer uncredited requests locally rather than dispatching them to server queues. |
| `src/m2sim.py:312-326` | `simulate_m2()` | **Flawed CoDel Dequeue Drop Logic:** Packet dropped at dequeue time is immediately rescheduled as a client retry. | **MAJOR** | Neutralizes CoDel’s congestion desynchronization mechanism by generating immediate retry bursts. | Retries on CoDel drops must apply congestion backoff or terminal client failure. |
| `docs/paper/paper_unified_m1_m2.tex:294` | Section IV-B Text | **1,000x Under-Reporting of Client Thread Scheduling Lag:** Text claims lag was "191.8 ms", but raw log `realstack_results.md:54` records $191,827.6\,\text{ms}$ ($191.8\,\text{seconds}$). | **FATAL** | Disguises a 3.2-minute benchmark harness freeze as a 1.9-tick delay, misleading reviewers on physical testbed validity. | Correct paper text to state 191.8 seconds (or $191,828\,\text{ms}$) and transparently report thread pool saturation. |
| `testbed/run_m2_matrix.py:26` | `POLICIES` list | **Persistent Absence of BullwhipGuard in Hardware Harness:** Harness still contains only `["fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget"]`. | **FATAL** | `BullwhipGuard` remains completely unexecuted on the PostgreSQL Docker testbed, despite being the flagship systems contribution. | Add `"bullwhip_guard"` to `POLICIES` and execute real hardware runs. |
| `testbed/tb_m2.py:168-170` | `_sample_wait_events()` | **Wait-Event Telemetry Still Unpersisted in Artifacts:** Daemon now prints a warning on failure, but successful samples are still never written to `summary.json`. | **MAJOR** | Numbers in paper Section V-D (31.4% ProcArrayLock, 24.8% BufferMappingLock) remain completely absent from all repo logs. | Serialize `wait_event_profile` dict into `summary.json` and persist raw telemetry arrays. |
| `src/ampmetric.py:47-58` | `pair_stats()`, `fanout_null_R()` | **ZeroDivisionError Guards Added:** Added `eps=1e-12` and `np.maximum`. | **VERIFIED FIXED** | Eliminates pipeline crashes when upstream variance is zero. | Verified by unit tests in `tests/test_phase1_fixes.py`. |
| `testbed/aggregate_m2.py:84-103` | `generate_report_and_plots()` | **Offered Variance ($L_1$) Parsed and Serialized:** Added `var_l1` extraction and markdown table generation. | **VERIFIED FIXED** | Replaces copy-pasted values with true empirical averages ($13.20$). | Verified by `test_aggregate_m2_var_l1_serialized`. |
| `requirements.txt` | Root Workspace | **Dependency Pinning Added:** Created pinned `requirements.txt` (`numpy==2.5.3`, `scipy==1.18.1`, etc.). | **VERIFIED FIXED** | Ensures deterministic environments across Python installations. | Verified present and pinned. |
| `reproduce.py` | Root Workspace | **Master Reproduction CLI Implemented:** Added `--verify`, `--sim-all`, `--tables`, `--figures`, `--baselines`. | **VERIFIED FIXED** | Provides clean single-entrypoint reproduction. | Verified working across all test suites. |

---

## 2. Forensic Code Deep-Dive: New & Persistent Vulnerabilities

### A. The Denominator Kludge in `src/m2sim.py:183`
```python
# src/m2sim.py:180-184
f0 = v0 / max(1e-6, m0)
f1 = v1 / max(1e-6, m1)
G_w = m1 / max(1e-6, m0)
denom = G_w * f0 + abs(1.0 - G_w)
rt_obs = f1 / max(1e-6, denom) if denom > 1e-6 else 1.0
```
- **Analysis:** In Round 1, R5 showed that for $G > 1$, $G \cdot f_0 + (1 - G)$ becomes negative or zero.
- The author "fixed" this by wrapping $(1.0 - G_w)$ in `abs()`.
- While this guarantees positivity, it is an ad-hoc hack. In branching process theory, the variance of compound arrivals is $\operatorname{Var}(Y) = E[N]\operatorname{Var}(K) + (E[K])^2\operatorname{Var}(N)$. The denominator term is $\sigma_K^2 / G$. For bounded retries ($K \le a+1$), $\sigma_K^2$ is governed by the truncated geometric distribution. Using `abs(1.0 - G_w)` assumes $\sigma_K^2 / G = G - 1$, which is only exact for an infinite geometric series.

### B. Streaming Estimator Drops Fan-Out Under Retries (`src/ampmetric.py:414-419`)
```python
# src/ampmetric.py:410-420
# Fan-out adjusted streaming ratio (Rt_stream)
if self.cF2 is not None:
    denom_adj = 1.0 + (self.cF2 / max(F_u, self.eps))
    Rt_stream = R_stream / max(denom_adj, self.eps)
elif self.auto_thinning and G_stream <= 1.0:
    cF2_est = (1.0 - G_stream) / max(G_stream, self.eps)
    denom_adj = 1.0 + (cF2_est / max(F_u, self.eps))
    Rt_stream = R_stream / max(denom_adj, self.eps)
else:
    Rt_stream = R_stream
```
- **Analysis:** Look closely at the condition: `elif self.auto_thinning and G_stream <= 1.0:`.
- When $G_{\text{stream}} > 1.0$ (which happens whenever client retries amplify offered traffic in Mechanism M2), the code drops into the `else:` branch:
  `Rt_stream = R_stream`
- In other words, during the exact retry storms that Mechanism M2 was designed to analyze, the streaming tracker completely disables the fan-out adjustment and evaluates unadjusted $D_d / D_u$!
- This directly contradicts the paper's claims in Section III-C (lines 173–177) that $\tilde{R}_{\text{stream}}$ provides continuous fan-out-invariant tracking for both forward and reverse tiers.

### C. Artificial Baseline Amplification in `src/m2sim.py:251-267`
```python
# src/m2sim.py:249-258
for req in offered_this_tick:
    if retry.policy == "breakwater":
        # Credit-based admission
        if bw_credits_remaining > 0:
            bw_credits_remaining -= 1
            server_queue.append(...)
            L2[t] += 1
        else:
            dropped_requests[t] += 1
            if req.attempt < retry.max_retries and retry.policy != "fail_fast":
                _schedule_next_retry(req, retry, t, scheduled_retries, rng)
```
- **Analysis:** In Breakwater (Cho et al., USENIX ATC 2020), admission control is **client-side credit issuance**. Clients maintain a credit balance. When credits reach zero, clients **do not dispatch requests to the server**; they wait until credits are replenished via server response headers.
- In `m2sim.py`, Breakwater is simulated as a server queue filter that drops incoming requests and forces clients to retry with exponential backoff.
- This creates artificial burstiness: when credits are exhausted, hundreds of requests are dropped and scheduled to retry 2–4 ticks later, colliding with fresh arrivals and generating synthetic arrival variance ($\sigma_{L1}^2 = 25,948.9$).
- BullwhipGuard is then compared against this flawed implementation to claim superiority.

---

## 3. Test Suite Assessment
- Unified Runner: `python run_tests.py`
- Test Breakdown:
  - Mathematical Validation: 141 checks (100% PASS)
  - M1 Simulator Self-Check: 40 checks (100% PASS)
  - M2 Retry Simulator Self-Check: 14 checks (100% PASS)
  - Phase 1 Bug Fix Regressions: 6 checks (100% PASS)
  - Total Checks: **201 PASS, 0 FAIL**.
- **Audit Verdict:** The unit test coverage for simulation invariants and closed-form formulas is exemplary. However, unit tests verifying simulator self-consistency do not validate real PostgreSQL hardware behavior or justify flawed baseline comparisons.
