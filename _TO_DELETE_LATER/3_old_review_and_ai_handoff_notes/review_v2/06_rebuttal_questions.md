# Hostile Program Committee Audit (Round 2): 06_rebuttal_questions.md
**Target Venue:** VLDB 2027 / ACM SIGMOD / USENIX OSDI  
**Contents:** Author Rebuttal Questions from Program Committee (Round 2)  
**Mandate:** Highly specific, forensic questions demanding exact mathematical proofs, artifact citations, or retractions.  
**Date:** 16 October 2026

---

### Question 1 (R4, R6 — Empirical Methodology & Integrity)
In Section IV-B, line 294 of both the canonical manuscript (`paper_unified_m1_m2.tex`) and the anonymized submission (`paper_unified_anonymized.tex`), you state:
> *"physical dispatch monitoring recorded client thread scheduling lag during severe pool saturation (reaching a 99th percentile of 191.8 ms against a 100 ms tick under peak load, as detailed in our artifact validity logs)."*

However, in your repository artifact `results_v2/realstack/realstack_results.md:54`, the validity log explicitly records:
> `- Scheduling lag: worst 99th percentile 191827.6 ms and worst maximum 192219.2 ms against a 100 ms tick, over 40 runs.`

$191,827.6\,\text{ms}$ is **191.827 SECONDS (3.2 minutes)**!
1. Why did the manuscript report `191.8 ms` instead of `191.8 s` or `191,828 ms`?
2. If client threads were delayed by over 3.2 minutes (1,918 ticks) behind schedule, how can you claim that timestamps anchored to theoretical epochs $t_{\text{sched}}$ reflect the physical state of the database engine under load?

---

### Question 2 (R2, R6 — Hardware Testbed & Database Benchmarking)
In the Abstract (line 35) and Key Contributions (line 84), you present `BullwhipGuard` as a primary contribution, claiming it slashes variance by 70%--88% across read and write-heavy workloads.
1. Why does `testbed/run_m2_matrix.py:26` omit `bullwhip_guard` from its execution matrix, and why does `testbed/runs_m2/` contain zero run folders for `bullwhip_guard` on PostgreSQL hardware?
2. Why did your hardware testbed execute `SELECT ... pg_sleep(0.08) ... FROM items WHERE id=%s` over a 1,000-row table (<120 KB) pinned in L2/L3 cache, rather than standard TPC-C or YCSB benchmarks that induce disk I/O, buffer pool eviction, and WAL commit locks?

---

### Question 3 (R5 — Theoretical Rigor & Absolute Value Patch)
In Section III-B, line 151, and in your implementation (`src/m2sim.py:183` and `testbed/tb_m2.py:256`), you compute the dispersion denominator under retries ($G > 1$) as:
$$\text{Denominator} = G \cdot F_{\text{up}} + |1 - G|$$
1. What is the formal probability-theoretic derivation that proves the generation variance $\sigma_K^2 / G$ for bounded client retries ($K \le a+1$) is equal to $|1 - G|$?
2. For a truncated geometric retry distribution with limit $a=3$ and failure probability $p=0.5$ ($G = 1.875$), what is the exact numerical value of $\sigma_K^2 / G$, and how does it compare to $|1 - 1.875| = 0.875$?

---

### Question 4 (R5, R2 — Queueing Theory in Theorem 3)
In Section IV-C, Equation 254, you model transaction row-lock waiting time using the open $M/G/1$ Pollaczek-Khinchine formula:
$$E[W_k] = \frac{\lambda_k (1 + c_s^2)}{2 \mu_k^2 (1 - \lambda_k / \mu_k)}$$
1. How do you justify applying an **open queueing model** (which assumes exogenous, unbounded arrivals that diverge to infinity as $\lambda_k \to \mu_k$) to a **closed-loop system** of 96 client threads where total in-flight requests are strictly bounded by 96?
2. In PostgreSQL, transactions waiting on row locks sleep on the lock holder's transaction ID (`XID`) in the lock manager hash table. How does your single-server Pollaczek-Khinchine model capture transaction lock holding duration ($S_{\text{hold}}$) when the lock holder itself is blocked behind PgBouncer pooler queues?

---

### Question 5 (R7, R3 — Baseline Simulation Fidelity)
In Section VI-C (line 459), you argue that Breakwater (USENIX ATC '20) and DAGOR (ACM SoCC '18) suffer from violent arrival oscillations ($\sigma_{L1}^2 = 25,948$ and $33,465$), which BullwhipGuard dampens.
1. In `src/m2sim.py:256`, when Breakwater exhausts credits, your simulator drops the request at server admission and forces the client to retry with exponential backoff. In real Breakwater, clients maintain credit state and **buffer requests locally**; they do not dispatch uncredited requests to the server. Why did your simulation harness force client retries on Breakwater credit exhaustion?
2. If Breakwater clients buffer requests locally rather than dropping and retrying, does the arrival variance explosion you reported in `results_v2/baselines/` persist?

---

### Question 6 (R6 — Streaming Tracker Fan-Out Logic)
In `src/ampmetric.py:414-419`, `StreamingDispersionTracker.update()` calculates the fan-out adjustment:
```python
elif self.auto_thinning and G_stream <= 1.0:
    cF2_est = (1.0 - G_stream) / max(G_stream, self.eps)
    denom_adj = 1.0 + (cF2_est / max(F_u, self.eps))
    Rt_stream = R_stream / max(denom_adj, self.eps)
else:
    Rt_stream = R_stream
```
When client retries cause offered traffic gain $G_{\text{stream}} > 1.0$, the code drops into the `else:` branch, evaluating unadjusted $R_{\text{stream}} = D_d / D_u$. Why does your continuous streaming tracker disable the fan-out adjustment during retry storms?

---

### Question 7 (R4 — Sample Size in Table II)
In Table II (`tab:m1_realstack`), lines 314 and 317, Stage C Periodic and Random workloads are published with `Seeds: 1`. Why should the program committee accept single-seed ($N=1$) microbenchmark measurements in a top-tier research track submission?
