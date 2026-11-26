# 02 — Prescreen and claim audit (Round 3)

Reviewer: Claude Opus 5.5, 16 Oct 2026. Paper: `docs/paper/paper_unified_anonymized.tex` (line numbers refer to this file).
Status legend:
- SUPPORTED: a raw file or code value matches.
- PARTIAL: a source exists but differs, or the claim goes beyond it.
- UNSUPPORTED: no script or result file produces the number.
- CONTRADICTED: the repo's own data say otherwise.
- STALE: the number matches an older result file, not the current one.

## A. Five-minute prescreen (what a VLDB PC member sees first)
1. **Template/format** (see 01): the paper is in IEEEtran, anonymous, and "DRAFT" is printed in two proof headings. Many PC members stop here.
2. **Tone**: the abstract and body read as advocacy, not measurement. Examples:
   - "prove" or "proving" is used for simulation outcomes (`:34`, `:400`, `:446`).
   - "strictly constrain", "violently", "decisively", "explosive", "Mitigation Supremacy" (`:86`).
   - "strictly dominate" (`:410`), "strictly outperforms" (`:428`).
   - "We honestly acknowledge" (`:501`).
   VLDB reviewers penalise this style, and it invites a hunt for overclaims. The hunt succeeds (section B).
3. **Venue fit**: the core subject is cache stampedes and client retry storms in front of PostgreSQL. This sits on the systems/SRE side of VLDB. The DB-internal content is thin: no DB workload beyond sleep queries on a 400-row table, and the wait-event section is "qualitative" with no data (`:404–412`). Expect "better suited to SoCC/NSDI/EuroSys" comments.
4. **Scale**: 8 numbered contributions, 3 theorems, 4 tables and 4 figures in ~7.3k words. Every topic is shallow, and the contribution list over-promises (e.g., C3 "eBPF" while the repo has no eBPF code; C8 "70%–88% across read and write-heavy").
5. **Novelty first impression**: the "bullwhip effect in computer systems" framing, retry budgets, jitter, coalescing and XFetch are all known. The novelty rests on Theorems 1–3, R̃ and BullwhipGuard, and all three have problems (sections B and C below; novelty search in 10).

**Prescreen verdict:** would not pass a careful 15-minute read at VLDB in the current form.

## B. Claim register
| ID | Claim (location) | Evidence found | Status |
|---|---|---|---|
| CL-01 | "40 real-stack cells" M1 (`:34`, `:329`) | 40 dirs in testbed/runs. **Table II shows only B, C, D (30 cells); Stage A (10 cells, low load) is omitted**, and A contains the invalid lag cell. | PARTIAL |
| CL-02 | "unmitigated cache expiration inflates backend variance up to 10.57×" (`:34`) | 10.57 is the **peak R̃ of the *staggered* policy in Stage D** in the old aggregation (`results/realstack/realstack_results.md:26`, "peak 10.57"). It is a dispersion ratio, not a variance inflation, and it belongs to a mitigation, not to "unmitigated expiration". The current Table II shows 9.73 for the same cell. Max identical/jitter variance ratio in Table II is 1.32. | MISREPRESENTED + STALE |
| CL-03 | Staggering gives "40% higher variance than randomized jitter" (abstract `:34`, C4 `:79`) | Real stack, Stage D: 20.37 vs 14.61 (Table II, 2 seeds). The paper itself says the lift CI [0.93, 3.53] crosses 1 (`:335`). Simulation gives 23% (`:291`; `results_v2/simulation/m1_results.md:21–22`: 187.7 vs 152.5). **The headline number is the one non-significant point estimate.** | PARTIAL / overclaimed |
| CL-04 | Theorem 1 holds for "heavy skew s > 1" and is "verified" by simulation (`:186`, `:291`) | The M1 simulator runs **only s = 1.0 and s = 0** (`experiments/run_m1_matrix.py:43`, `POPULARITY = {"zipf": 1.0, "uniform": 0.0}`). s = 1.0 is outside the theorem's s > 1. At s = 0, staggered ≈ jitter (41.0 vs 41.4). **The theorem's regime is never simulated.** On the real stack, s = 1.5 (Stage B, D), but staggered was run only in D (2 seeds, CI crosses 1). | CONTRADICTED as "verified" |
| CL-05 | Staggering is worse than jitter (implied overall) | Same file: **staggered peak pooler backlog is 3–11× lower than jitter** in every Part B cell (161 vs 520; 35 vs 802; 272 vs 855; 93 vs 1075). The paper reports only variance. | Selective reporting |
| CL-06 | Identical TTL peak R̃ 29.95, backlog 652 (`:290`) | Current `results_v2/simulation/m1_results.md:20`: 30.32 and 678. 29.95 appears only in older results/ and docs/reports. | STALE |
| CL-07 | Coalescing −68/76/73/77% backend variance; CI upper bounds < 0.51 (`:334`, abstract) | Table II ratios 0.32/0.24/0.27/0.23 are consistent with 68–77%. Raw-file re-derivation is in Phase 4. Stage C has n = 1 seed, so its "CI" is within-run bootstrap only. | PARTIAL (pending Phase 4) |
| CL-08 | H4 "pre-registered" with 0.80 threshold (`:34`, `:334`) | The H4 margin was first proposed in docs/reports/WP2 (8 Oct, before real-stack data). It was **amended in WP3 (9 Oct) after seeing simulation results that failed the original rule** (WP3 line 16: "A metric finding that changes the H4 rule"). There is no public, time-stamped registration (OSF/AsPredicted). | Overclaimed — say "fixed before real-stack runs, amended after simulation" |
| CL-09 | "dedicated hardware", 96 workers (`:297`) | B and D ran in a 1-CPU sandbox without Docker; A and C on a Windows laptop with Docker (00 §5). Stage A used 48 workers (`config/testbed_m1.json`). | CONTRADICTED |
| CL-10 | p99 lag 191.8 s "under peak load … 96 workers" (`:297`, `:507`) | The cell is A/refresh-ahead_stable_s3: **Stage A, 48 workers, low load (λ = 150)**, mean lag 131,951.6 ms. A run whose dispatch lags 132 s on average is invalid, not "tail lag". | CONTRADICTED |
| CL-11 | M2 sim: immediate var 23,045 ± 227; fail_fast 1,956 ± 18; retry_budget 2,738 ± 21 and 183 ± 4 (`:351–353`) | results_v2 (5 seeds): 23,026.2 ± 138.5; 1,946.3 ± 10.6; 2,719.8 ± 13.9; 180.6 ± 2.0. results (3 seeds): 23,124.3; 1,965.2; 2,746.2; 185.2. **Neither matches.** Table IV gives yet another set (23,106 ± 403; 1,960 ± 38; 2,744 ± 66). | UNTRACEABLE (3 inconsistent versions) |
| CL-12 | Sim uses 3 seeds (`:345`) vs Table IV 5 seeds | results_v2 has 5 seeds; text says 3. | Inconsistent |
| CL-13 | Backlog "2,187–3,217" (`:351`) | 2,187 = immediate periodic (results_v2 m2:47). 3,217 is not found as a value in results_v2 m2 md/json. | PARTIAL |
| CL-14 | "11.8×", "3.97×", "up to 382×" (`:34`, `:351`) | 11.8 ≈ 23,026/1,946. **382× compares overloaded immediate retries to a normal-load baseline**: different arrival rates, so it is not a retry effect. | Misleading (382×) |
| CL-15 | "Token-Bucket" retry budget (`:34`, `:353`, `:369`, `:415`) | `src/m2sim.py:221–229`: `allowed_quota = int(total_fresh_seen * beta)` vs `retries_used`. This is a **cumulative lifetime quota**, with no refill rate and no bucket depth. Unused quota from quiet periods can be spent in one burst. | CONTRADICTED (terminology and semantics) |
| CL-16 | **Table III, M2 real stack** (all numbers) (`:358–380`) | All 15 `testbed/runs_m2/*/*/summary.json` files: `var_L3 = 0.0`, `success_rate = 0.0`, `total_timeouts = 0`; meta 10 s runs, workload "sleep". Numbers exist only in prose/markdown (`docs/reports/M2_Retry_Cascades_Report.md:59`), and **even that disagrees with the paper**: fail_fast offered var 9.11 vs paper 13.20; immediate 18.52 vs 18.93; retry_budget 15.02 vs 15.64. | UNSUPPORTED — FATAL |
| CL-17 | M2 real stack "bimodal 20 ms vs 120 ms heavy scans", real QueryCanceled (`:359`) | meta.json `workload_type: "sleep"`, `txn_mode: "read"`. No timeout recorded in any raw summary. | CONTRADICTED by raw meta |
| CL-18 | Decomposition: 20 ms ± 2.1 ms, Var 4.41 ms² (`:400`) | No latency file in runs_m2 contains this. | UNSUPPORTED |
| CL-19 | Wait events ProcArrayLock etc. (`:404–412`) | `wait_event_profile = {}` in every raw summary; the paper admits "qualitative". Conclusions ("transform external traffic surges into internal engine latch contention") are stated as findings. | UNSUPPORTED |
| CL-20 | AQM: 34.2% drop, 87.7% vs 65.8% (`:415`) | Appears only in prose `M2_Retry_Cascades_Report.md:87–88`. 87.7% is the (unsupported) real-stack retry_budget value. 65.8% is not produced by any script. In simulation **every policy has 66.7% success** (Table IV). | UNSUPPORTED; mixes sources |
| CL-21 | Lead time: L 0→6 ticks inflates peak R̃ +44%, "confirming quadratic scaling" (`:419`) | Only in prose (`M2_Retry_Cascades_Report.md:93`). The repo's own sweep (`results_v2/sensitivity/sensitivity_results.md:29–35`) shows **immediate-retry variance falling with lead time**: 23,234 (L=0) → 6,630 (L=8). L=6 is not in the sweep. A single +44% point cannot confirm a quadratic law. Also, `lead_time_ticks` only delays retries (`m2sim.py:386`); it is not network latency between tiers. | CONTRADICTED (variance) / UNSUPPORTED (R̃) |
| CL-22 | BullwhipGuard: −63% backlog variance, +14% goodput vs load shedding (λ=90, cap 35) (`:428`) | No experiment driver. The config exists only in a unit test (`tests/test_m2_selfcheck.py:163–200`, T = 500, 1 seed). Re-run in scratch (E9): **−44.1% backlog variance, +0.0% goodput** (success 0.389 for every policy = 35/90). load_shedding and fail_fast have *lower* backlog variance (282) than BullwhipGuard (584). | CONTRADICTED |
| CL-23 | BullwhipGuard "tracks continuous R̃_stream(t)" (`:479`) and "injects adaptive desynchronization jitter" (`:428`) | `m2sim.py:173–196` uses `np.var` over a 30-tick sliding window, **not** the Welford-EWMA estimator. Its retry delay is the same full jitter used by retry_budget and exp_jitter (`m2sim.py:377–380`). | CONTRADICTED |
| CL-24 | Write path: Var L1 18.5→62.8 (3.4×), timeouts +118%, 82% lock-blocked, Guard −58% (`:446–452`) | No driver. Only a unit test (`tests/test_m2_selfcheck.py:203+`, T = 400, seed 777). Re-run (E9): Var L1 88.6 → 436.5 (4.9×), timeouts 17,420 → 68,522 (+293%), Guard −63% vs immediate. "82% blocked" is not computed anywhere. | CONTRADICTED / UNSUPPORTED |
| CL-25 | Write path "real 40P01 / 40001 exceptions" (`:441`) | This is simulation. `m2sim` locks only within a tick (`locked_keys_this_tick`); no deadlock or serialization logic exists. | CONTRADICTED |
| CL-26 | Write path "maintained transactional goodput" (`:452`) | Success is identical (0.443) for all policies in the test config: capacity-bound. | Vacuous |
| CL-27 | Table IV: BullwhipGuard bolded as best offered var 2,270, "superior rate stability" (`:487`) | fail_fast, load_shedding, codel and breakwater all have **lower** offered var (1,960). Breakwater and DAGOR backlog is 9× lower (63.6 vs 560.2). All success rates are about 66.7% because λ = 150 > C = 100 permanently. **The stable-overload regime, where BullwhipGuard is worse than retry_budget (287.3 vs 185.4; R̃ 1.78 vs 0.92), is omitted** (`results_v2/baselines/overload_baselines.md`). | CONTRADICTED / selective |
| CL-28 | Breakwater, DAGOR, CoDel compared (`:466–470`, Table IV) | `m2sim.py:199–216`: ~8-line AIMD/probability re-implementations on queue length, with no credits piggybacking, priorities or RTT. The code comment cites "Breakwater (USENIX ATC '20)", the wrong venue. The sensitivity script gives Breakwater var ≈ 25,745 vs Table IV 1,960, **two inconsistent implementations**. | Strawman |
| CL-29 | R̃ avoids "100% false-positive rates" (`:76`) | The claim is about naive R; test coverage is in tests/test_validation_suite.py. To be checked in Phase 4/6. | PENDING |
| CL-30 | R̃_stream "sub-millisecond eBPF", "detects surges within 10–20 ms", "32 bytes" (`:76`, `:177`) | No eBPF program in the repo; the only "eBPF" mention is a docstring in `src/ampmetric.py:331–336`. Ticks are 100 ms on the testbed, so 10–20 ms detection is impossible at that resolution. Not evaluated anywhere. | UNSUPPORTED |
| CL-31 | "192 analytical invariants" (C7 `:84`) vs "187 invariant tests" (`:288`) | run_tests.py: 206 checks (E4). | Inconsistent |
| CL-32 | "243 sim cells, 55 containerized hardware cells" (C7) | 108 + 135 = 243 ✓. 55 = 40 + 15, but the 15 M2 cells are empty (CL-16), and 22 of the 40 M1 cells ran without containers. | CONTRADICTED |
| CL-33 | "prove on real hardware that Request Coalescing quenches…" (C8) | An empirical result is not a proof, and the hardware is a laptop plus a sandbox. | Overclaim |
| CL-34 | BullwhipGuard "70%–88% across read and write-heavy" (C8 `:86`) | The body says 90.2% (Table IV vs immediate), 63% backlog and 58% write. None of these gives the range 70–88%. | Inconsistent |
| CL-35 | Theorem 2 "phase transition"; "variance scales quadratically as Θ²" (`:226–231`) | For Poisson duplicates D ~ Poi(Θ), Var[D] = Θ (linear). The second moment is Θ + Θ², but that is not variance. There is no phase transition at Θ = 1: the expected duplicates are continuous in Θ. | Mathematically wrong |
| CL-36 | Theorem 3: "M/M/c/K … predict infinite queue divergence" (`:256`) | M/M/c/K has finite capacity K and never diverges. The theorem's conclusion ("underestimate variance by up to an order of magnitude") is not derived in the proof. | Mathematically wrong / unproven |
| CL-37 | Theorem 1 proof | Assumes a "global cache boundary event" that is not in the theorem statement. Asserts Re[S_jk] > 0 without derivation. Ignores that on-demand phases drift randomly (Var[C_k] = 1/λ_k² ≠ 0), which decorrelates staggered phases over time. "Integrating over [−π, π]" mixes discrete- and continuous-time notions. The authors still mark it DRAFT. | Not a proof |
| CL-38 | Lee et al. Theorem numbering (Table I: "Lee Thms. 4–5"; Thm 3 = batching) | SUSPECTED. Check against Lee, Padmanabhan & Whang 1997 *Mgmt Sci* 43(4). | SUSPECTED – verify |
| CL-39 | Eq. (3) staggered variance `m²k(R−k)` with k = N mod R | Matches results_v2 Part A (P6 closed form, sim matches to 3 decimals). | SUPPORTED (as a known result) |
| CL-40 | Limitations: "1,000-row relation" (`:503`) | M1 400 rows (handoff §4.7), M2 n_keys 200 (meta). | CONTRADICTED |
| CL-41 | Limitations: "simulation experiments evaluate 5 random seeds" (`:506`) | M1 sim and the M2 text say 3 seeds. | Inconsistent |
| CL-42 | Coalescing memory "< 60 descriptors (< 15 KB)" (`:339`) | Λ·L_f = 400 × 0.15 = 60, so the arithmetic is fine. Not measured. | Analytical only |
| CL-43 | Retry multiplier a^r "3³ = 27×" cites Brooker (`:121`) | With a retries, total attempts are (a+1)^r = 64, not a^r. Inconsistent with Eq. (2), which uses a+1. | Minor error |

**Totals:**
- 43 claims audited.
- SUPPORTED: 1 (CL-39).
- PARTIAL or STALE: 7.
- UNSUPPORTED or CONTRADICTED: 26.
- Overclaim, inconsistent, selective or other: 8.
- Pending Phase 4: 1 (CL-29); CL-07 also gets re-derived from raw counts there.

## C. What a reviewer would conclude
- The **only experimentally solid result** is the M1 coalescing variance reduction (CL-07, pending raw re-derivation). That result is expected: single-flight is known to remove duplicates.
- Every M2 real-stack number (CL-16 – CL-20) is unsupported by raw data.
- The headline novelties are not supported as claimed:
  - Theorem 1: its regime is never tested, and the proof is a draft (CL-04, CL-37).
  - Theorem 2: the maths is wrong (CL-35).
  - Theorem 3: the maths is wrong (CL-36).
  - BullwhipGuard: contradicted by the repo's own data (CL-22, CL-23, CL-27).
- Multiple numbers are stale or untraceable across 3 result generations (CL-06, CL-11).
