# 06 — The 10 Hardest Rebuttal Questions (STEP 6)

For each question:
- what the reviewer will ask;
- the best honest answer available **from the current repository**;
- where that answer is weak;
- what would make it strong.

References point to `01` (A#), `02` (R#), `03` (C-#) and `05` (P#).

---

### Q1. "Your Conjecture 1 fails for `phase = 17k mod 40`, which has exactly 25 keys per phase, i.e. the same scheduled-refresh optimum. Why is it not simply false?" (R5-F1, R4-F1)

- **Best available answer.** None that preserves the claim. The author can only concede that the effect is specific to the rank-ordered round-robin assignment (`m1sim.py:127`) and restate the observation as "rank-adjacent phase assignment is worse than jitter".
- **Weakness.** **Fatal.** The probe reproduces the paper's own numbers exactly (`reimpl==paper: True`, 03 A.1) and changes one line. Every one of the 25 seed-cells is below 1 (0.917–0.970 at the worst skew). Arguing that ×17 is "not what practitioners do" fails twice. Practitioners do not assign phases by popularity rank either. And the conjecture's own premise is satisfied.
- **What would make it strong.** Withdraw the conjecture. Replace it with an analysis of *which* assignments minimise on-demand variance (P2.9), validated by the factorial sweep (P1.2).

### Q2. "In the testbed, 'staggered' sets `k % int(4.0)` = 4 phases, all expiring inside your discarded 16 s warm-up, then uses plain TTL, and Stage D flushes every 40 s. In what sense was staggering measured?" (R6-F1; C-2, C-3)

- **Best available answer.** Paper l.185 already says "staggers only the warm-up expiry phases" and that the real stack "neither confirms nor refutes" the conjecture.
- **Weakness.** **Severe.** The disclosure omits three facts: there are only 4 phases, they fall inside the discarded window, and the flushes resynchronise them. The row stays in Table III with a 1.40× ratio. The README cites it as staggering evidence. Stage D has no identical-TTL control, so the reader cannot even see that "staggered" ≈ identical.
- **What would make it strong.** Delete the row and the README sentence. Add a persistent stagger (`slot` with the full-TTL phase range) and an identical control in Stage D (P1.3).

### Q3. "Your tables say 'paired by seed', but same-seed runs have different request counts (A/identical_s1 22,278 vs A/jitter_s1 22,474), and Stage A seed 1 divides a sandbox run by a laptop run. Which ratios are actually paired?" (R4-F2; C-6, C-12, C-13)

- **Best available answer.** Identical and coalesce share streams when no worker thread draws from the RNG (A/identical_s2 = A/coalesce_s2 = 22,139). For those pairs the ratio is paired.
- **Weakness.** **Severe.** The main comparisons are all against **jitter**, which draws from the shared generator inside worker threads (`tb.py:177`), so none of them are paired. The cross-machine Stage A seed-1 pairs (coalesce, refresh-ahead) cannot be defended. The variance ratios and lift bounds in Table III have no valid pairing.
- **What would make it strong.** Pre-generate the arrival schedules, give policy draws their own per-thread RNG, and re-run on one machine (P1.4, P1.6). Then report paired ratios with between-seed CIs.

### Q4. "Stage A differs from B/C/D in λ, Zipf s, pool, DB time, machine, table size and cache gain. Why attribute the weaker coalescing benefit to utilisation ρ?" (R2-F2, R4-F2; A8)

- **Best available answer.** The paper does hedge at l.183, where it says coalescing "helps most where the cache removes most traffic (G < 0.1)". G and ρ are both reported.
- **Weakness.** **Severe.** The abstract and conclusion still make the ρ attribution. The paper gives two incompatible explanations (ρ and G) and tests neither. Three of the four excluded runs are Stage A instability outcomes, removed by a filter introduced after seeing the data. Refresh-ahead A has one seed, from the other machine.
- **What would make it strong.** A ρ sweep at fixed workload and machine, plus a separate G sweep (vary s or N at fixed ρ), each with ≥ 5 seeds (P2.2), and the excluded runs reported as outcomes (P1.7).

### Q5. "The database executes `pg_sleep` on 400 rows, and the pool sits at ρ ≈ 0.15. What does this paper tell a database researcher that a fixed-delay queue would not?" (R2-F1)

- **Best available answer.** The scope is the request path's arrival dynamics, not DB internals, and the limitations section says so (l.266).
- **Weakness.** **Fatal at a DB venue.** The title promises "Cache–Pooler–Database Pipelines". Nothing in the results depends on PostgreSQL or PgBouncer. The pooler is unloaded in 3 of 4 stages, and the L2/L3 timestamps do not measure pooler arrival or DB completion (C-7).
- **What would make it strong.** A real workload larger than memory, with DB-side metrics and PgBouncer wait times (P2.1, P2.4), or a retitled paper aimed at a performance venue.

### Q6. "Your M2 server serves timed-out work forever from an unbounded FIFO with no deadline drop. Isn't persistent collapse simply what you built? What does it add beyond Bronson et al. and Huang et al.?" (R1-F1; C-22)

- **Best available answer.** The paper says explicitly that wasted work "is the ingredient that makes metastability possible" (l.192), and it frames M2 as a simulation study. Fail-fast, budgets and admission recover, which the paper reports correctly.
- **Weakness.** **Severe.** There is no ablation showing which conclusions survive a deadline-aware server or a bounded queue. There is no real-stack evidence: the 15 recorded runs completed zero statements (l.251). And `load_shedding` ≡ `fail_fast` (C-26) inflates the list of policies that recover.
- **What would make it strong.** Add deadline-drop and bounded-queue baselines (P2.5). Reproduce trigger-then-removal on hardware with load-dependent latency (P2.3), or drop M2.

### Q7. "BullwhipGuard beats a cumulative, never-expiring budget. Does it beat a windowed token-bucket budget, gRPC throttling or Envoy? And is the speed-up from dispersion sensing or from revoking banked credit when β drops?" (R1-M3, R7-M2; C-23, C-24)

- **Best available answer.** The paper already declines to claim it as a better overload controller (l.234) and limits the claim to faster recovery than the static budget (915 vs 1,426 ticks).
- **Weakness.** **Severe.** The only competitor is a strawman whose slowness the paper itself attributes to banked credit (l.214). The mechanism is untested. Lowering β on a *cumulative* quota (`m2sim.py:268`) instantly revokes credit, which makes the guard behave like fail-fast, and that by itself could explain the result (SUSPECTED – verify). It is still slower than fail-fast (523) and far slower than admission control (49–60).
- **What would make it strong.** Windowed-budget and gRPC/Envoy baselines. Ablate the guard by replacing the R̃ signal with queue length or a constant low β, and log `dynamic_beta` and the remaining quota (P2.5).

### Q8. "R̃ for immediate retries is 0.14 = 1/7, i.e. F_dn ≈ 1 over a null of 4 + |1 − 4|. With every request using all four attempts, σ_K² = 0. Isn't the 'known failure' your own mis-specified null, and isn't a retry storm under stable overload a pure mean effect that a dispersion ratio ignores by design?" (R5-M3; C-25)

- **Best available answer.** The paper reports the failure openly (l.104, l.270) and recommends reporting absolute variance, backlog and goodput alongside R̃.
- **Weakness.** **Major.** The paper presents a specification error and a design blind spot as an empirical limitation. It also omits the opposite failure: R̃ = 24.63 flags the *budget* as the most amplifying policy at λ = C (`m2_results.md` l.40), while immediate retries get 8.32. The value 0.14 is also called "classified as smoothing" without the bootstrap interval the rule requires (C-28). And R̃ is admitted to be "not a new statistic" (l.102), so little remains to defend.
- **What would make it strong.** A lag-aware null with an empirical σ_K², a power study (P2.8), and an explicit statement that R̃ is blind to the mean and must be paired with G (P1.11).

### Q9. "Your R̃ validation passes the true cF2 as an oracle, uses an i.i.d. Poisson upstream, 100 reps and `eps = 0` instead of your stated 1.05 margin, and has no power test. On what basis is R̃ 'validated'?" (R4-M1; C-15, C-16)

- **Best available answer.** The FPR of R̃ is 0.05 / 0.03 against 1.00 for raw R. That correctly shows raw R is unusable under thinning, which was the point of the normalisation. `eps = 0` is more liberal than the stated rule, so the paper's FPR is at most the reported value.
- **Weakness.** **Major.** The contrast with raw R is trivially true by construction. The 95% CI of 5/100 spans about 1.6–11.3%, so calibration is not established. With oracle parameters and no autocorrelated null, the test shows nothing about real data. There is no evidence that R̃ detects anything (no power), and the abstract's numbers come from the `results/` folder that the project disowns (C-14).
- **What would make it strong.** ≥ 1,000 reps under realistic nulls with estimated cF2 re-estimated inside the bootstrap, a power curve, comparison with simple baselines, and provenance under `results_v3/` (P2.8, P1.13).

### Q10. "Remove the refuted conjecture, the self-declared non-new statistic and the known metastability result. What novel, robust finding remains? And where is the experiment where cache expiry and retries interact, which your 'jointly' claim requires?" (R7-F1, R1-M4)

- **Best available answer.** Three things remain:
  - the mapping table (Table I), with its documented limits;
  - the observation that coalescing's benefit varies across stages (68–76% vs 19%);
  - an open, traceable artifact.
- **Weakness.** **Fatal.** The mapping is an analogy, rated "Partial" by the paper itself for M2. The coalescing variation is confounded (Q4) and its direction is the textbook expectation. M1 and M2 are never combined: in M1 the refetch latency is constant regardless of pooler load (`m1sim.py:162`), so a cross-tier interaction cannot even arise in the model. "Jointly" (l.52) describes two separate studies in one PDF.
- **What would make it strong.** Commit to one identity (05, "Suggested order of work"). Either:
  - a theorem about optimal phase assignment under on-demand refill, validated in simulation and on hardware (P2.9, P2.10); or
  - a coupled cache–retry instability demonstrated on a real stack with a real workload (P2.1, P2.3, P2.7).

---

## Where the rebuttal is weakest overall

| Question | Can it be answered with text alone? | Needs new experiments? | Risk if it is ignored |
|---|---|---|---|
| Q1 Conjecture refuted | No | Yes (P1.2) or withdraw | Certain reject |
| Q2 Broken testbed stagger | Partly (by deleting the row) | Yes (P1.3) | Integrity concern |
| Q3 Unpaired seeds | No | Yes (P1.4, P1.6) | Certain reject |
| Q4 ρ confounding | No | Yes (P2.2) | Reject |
| Q5 No DB workload | No | Yes (P2.1) | Certain reject at a DB venue |
| Q6 Collapse by construction | Partly | Yes (P2.5, P2.3) | Reject |
| Q7 Strawman budget | Partly (by dropping the claim) | Yes (P2.5) | Reject |
| Q8 R̃ retry null | Partly (by restating the limits) | Yes (P1.11) | Major |
| Q9 R̃ validation | No | Yes (P2.8) | Major |
| Q10 No surviving novelty | No | Yes (P2.7 or P2.9) | Certain reject |

**Bottom line for the author.** No question in the top four can be answered with text alone. Each needs new evidence or a withdrawn claim. A rebuttal phase cannot rescue this submission, and the work needs a full revision cycle (05).
