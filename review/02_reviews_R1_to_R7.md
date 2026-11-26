# 02 — Reviews R1–R7 (STEP 1)

**Paper.** "Bullwhip-Style Variance Amplification in Cache–Pooler–Database Pipelines: A Measurement and Simulation Study of Cache Expiry and Client Retries". The venue is assumed to be VLDB 2027 (see 00).

**Cross-references.**
- `A#` / `M#` refer to `01_claim_audit.md`.
- `C-#` refers to the code-audit table in `03_code_audit.md`.
- "Probe" refers to the reviewer re-runs in `03_code_audit.md`, Appendix A. They were run in a scratchpad and never modified the repository.

**Shared fact that several reviewers rely on.** Conjecture 1 was re-run at the paper's exact settings: N = 1000, R = 40, L_f = 2, 300 req/tick, T = 51,200 ticks, seeds 101–105. The re-implementation is bit-identical to the paper's `staggered` runs. Two other *deterministic* staggers both have **lower** backend variance than jitter, in every seed:
- **Golden-ratio stagger**: var/jitter 0.950 / 0.879 / 0.903 / 0.949 at s = 0.8 / 1.0 / 1.5 / 2.0. Max over all seeds is 0.968.
- **×17 stagger** (`phase = 17k mod 40`, exactly 25 keys per phase, the same balance as the paper's `k mod 40`): 0.946 / 0.891 / 0.893 / 0.917 / 0.949 at s = 0.8 / 1.0 / 1.2 / 1.5 / 2.0. Max over all 25 seed-cells is 0.970. Its peak pooler backlog is also below jitter's at every s (0.09–0.83).

The paper's "staggering is worse" result comes from one phase assignment that places the hottest keys in consecutive ticks (`src/m1sim.py:127`).

---

## R1 — Distributed Systems

**Summary.** The paper maps two bullwhip causes onto cache expiry and client retries, measures TTL policies on a single-host Redis/PgBouncer/PostgreSQL stack, and studies retries only in a tick-based simulator. The distributed-systems content (retries, metastability, coalescing) is either simulated in a toy model or measured in a single process.

**Recommendation:** Reject. **Confidence:** 4/5.

**Strength (one sentence).** The paper is candid about several of its limitations (l.263–273).

### FATAL

**R1-F1. The retry half has no system evidence. The model builds the collapse in, and the result restates known work.**
- (a) *What is wrong.* All M2 evidence comes from `src/m2sim.py`, which uses:
  - an unbounded FIFO (`m2sim.py:109`, `queue_limit=None`);
  - timed-out attempts that stay queued and are served later (`m2sim.py:324–348`);
  - no server-side deadline propagation and no cancellation.
  In this model persistent collapse after a trigger is the expected outcome, and Bronson et al. (HotOS'21) and Huang et al. (OSDI'22) have already demonstrated it. The real-stack retry experiment is withdrawn because every run completed zero statements (l.251).
- (b) *Why reject.* A metastability claim at a systems venue needs either a new mechanism, a new detection or mitigation result on a real system, or a model with predictive power that is validated against measurements. The paper offers none of the three.
- (c) *Fix.* Run a real retry experiment with load-dependent latency, an end-to-end client deadline, and server-side cancellation on/off (e.g., `pg_cancel_backend` or a per-request deadline checked before execution). Show the collapse and recovery on hardware. In the simulator, add a deadline-aware server that drops expired work and a bounded queue, and show whether collapse survives them.

### MAJOR

**R1-M1. Coalescing is in-process only, and the paper extrapolates it to a fleet.**
- (a) Single-flight uses `threading.Event` inside one Python process (`testbed/tb.py:95`, `tb.py:256–257`). Production coalescing across N application servers needs leases (Nishtala et al., NSDI'13) or distributed locks. Those have their own failure modes: lease expiry, thundering herd on lease loss, and lock-holder crashes.
- (b) The 68–76% reduction is a best case for one client process with zero coordination cost, and it says nothing about a deployed pipeline.
- (c) Run ≥ 4 load-generator processes with per-process single-flight versus Redis-lease coalescing. Report the backend variance and the lease-miss rate.

**R1-M2. "Coalescing" is confounded with the TTL regime.**
- (a) The `coalesce` policy is `Policy("identical", …, coalesce=True)` (`tb.py:60`), compared against `jitter` without coalescing.
- (b) Two factors change at once, so the 68–76% cannot be attributed to coalescing.
- (c) Add jitter+coalesce. A slot+coalesce cell exists only in Stage D (`tab_m1_realstack.tex` l.10). Report all four combinations of {identical, jitter} × {coalesce, none} in every stage.

**R1-M3. Metastability recovery is compared against a strawman budget.**
- (a) `retry_budget` is "a cumulative quota, not a token bucket" (l.192; `m2sim.py:257`). It never forgets credit banked during the healthy phase, and the paper itself gives this as the reason for its slow recovery (l.214). BullwhipGuard's advantage (915 vs 1,426 ticks; `tab_metastability.tex` l.7–8) is measured against that strawman.
- (b) Deployed systems (Finagle `RetryBudget`, Envoy retry budgets, gRPC retry throttling, the SRE book's adaptive throttling) use windowed or decaying budgets. Comparing against none of them invalidates the "benefit" claim (l.234).
- (c) Implement a windowed/decaying token-bucket budget and gRPC-style throttling (token ratio, threshold) and compare recovery times.

**R1-M4. There is no interaction between M1 and M2.**
- (a) The paper's framing is a *pipeline*, yet M1 and M2 never appear in one experiment. Cache misses do not cause retries, and retries do not cause cache misses. In M1 the pooler cannot slow the cache down: refetch latency is a constant `L_f` (`src/m1sim.py:162`), and the pooler is applied after the fact (`m1sim.py:166`).
- (b) The "jointly" novelty (l.52) has no joint result behind it.
- (c) Build a closed-loop simulator or testbed in which refetch latency depends on pooler/DB queueing and client timeouts trigger retries of cache misses. Show the coupled behaviour, e.g., stampede → DB slowdown → retries → longer stampede.

**R1-M5. Timestamps from different clock domains are mixed.**
- (a) L2 is client `time.time()` (`tb.py:245`). L3 is PostgreSQL `statement_timestamp()` (`tb.py:190`, `tb.py:250`). On the laptop the server runs inside the Docker Desktop/WSL2 VM.
- (b) Per-tick counts across two clocks are only comparable if the clock offset is far below the 100 ms tick, and that is not shown.
- (c) Use client-side completion timestamps for L3, or measure and report the offset (`SELECT clock_timestamp()` against the client clock, before and after each run).

### MINOR
- R1-m1. In the testbed, Redis, PgBouncer, PostgreSQL and the load generator run co-located on one host, and in the sandbox on 1 CPU (l.158). There is no cross-node behaviour.
- R1-m2. The tick model has no service-time variance, no network delay and unit service time in M2 (l.269).
- R1-m3. "Breakwater-inspired" and "DAGOR-inspired" are 10-line approximations (`m2sim.py:234–251`). Their names invite comparison with systems they do not implement.

### Hard questions
1. What does your simulator predict that Bronson et al. / Huang et al. do not?
2. Does metastability persist if the server drops requests whose client deadline has passed (one `if` before service)?
3. How does coalescing behave with 8 application servers and no shared lease service?
4. Why is there no single experiment containing both a cache and retries?

### Missing experiments
- A real-stack retry experiment with load-dependent latency.
- A deadline-aware server.
- A multi-process or multi-host client fleet.
- Distributed coalescing (leases).
- Token-bucket retry budgets.
- A coupled M1+M2 pipeline.

### What would move me to accept
A real-stack retry/metastability experiment plus a coupled cache–retry experiment. That would show something the existing metastability literature does not.

---

## R2 — Database Systems

**Summary.** The paper calls itself a database-pipeline study, but the database executes `pg_sleep` on a 400- or 1,000-row table, and the pooler is lightly loaded in 3 of 4 stages. Nothing in the evidence depends on database behaviour.

**Recommendation:** Strong Reject. **Confidence:** 5/5.

**Strength (one sentence).** The testbed uses a real Redis → PgBouncer → PostgreSQL path, not only a simulator.

### FATAL

**R2-F1. There is no database workload.**
- (a) Every backend statement is `SELECT extract(epoch from statement_timestamp()), payload, pg_sleep(%s)::text FROM items WHERE id=%s` (`testbed/tb.py:190`). The table holds 400 rows (sandbox) or 1,000 rows (`testbed/init.sql`). The paper admits that "the database work is synthetic" (l.158, l.266).
- (b) A VLDB paper whose title names the database must show effects that depend on it: buffer-pool misses during stampedes, lock or latch contention, plan cost, connection setup, or WAL. A sleep turns PostgreSQL into a fixed-delay server, so the "database" findings are really findings about a delay line.
- (c) Use a real workload: YCSB-B/C, or TPC-C/TPC-H-lite read queries over a dataset larger than `shared_buffers`. Add cold-cache stampedes, and report DB-side metrics (`pg_stat_statements`, buffer hits/reads, lock waits).

**R2-F2. The pooler is not exercised, and the one stage where it is has every other variable confounded.**
- (a) Little's-law utilisation is 0.14 / 0.15 / 0.15 in B / C / D (`realstack_results.md` l.9, 22, 49), so PgBouncer queues only during bursts. The only loaded stage, A (ρ = 0.78), also differs in λ, Zipf s, pool, sleep, machine, table size and cache gain G (A8). The headline "coalescing helps by only 19% at high utilisation" (abstract) therefore rests on one fully confounded stage. The paper itself gives the cache gain G as the explanation (l.183), which contradicts its own ρ framing.
- (b) A cause-and-effect statement about utilisation needs utilisation to be the variable that changes.
- (c) Sweep pool size (or DB sleep) at fixed λ, s, machine and table, so that ρ ∈ {0.2, 0.4, 0.6, 0.8, 0.95}. Report the coalescing benefit against ρ with ≥ 5 seeds per point.

### MAJOR

**R2-M1. The applied pool size is unverified.**
- (a) `set_pool_size` issues `SET default_pool_size` on the admin console and prints "Warning: Could not set PgBouncer pool size" on any exception (`testbed/run_matrix.py:37–46`). The applied value is never written into the run metadata. The Docker compose default is `DEFAULT_POOL_SIZE: 8` (`testbed/docker-compose.yml`).
- (b) **SUSPECTED – verify.** If the call failed for the Docker stage C, its ρ would be ≈ 0.44, not 0.15. Every ρ in the paper is computed from the *configured* pool (`experiments/paper_numbers.py:67`).
- (c) Log `SHOW POOLS;` / `SHOW CONFIG;` per run, fail hard on a `SET` error, and store `pool_applied` in `meta.json`. To check this now, look at the console logs of the 17 Oct Stage C runs for the warning string.

**R2-M2. The layer definitions do not match what is measured.**
- (a) The paper defines L2 = "backend requests arriving at the pooler" and L3 = "statements completed by the database" (l.95). The code records L2 as client time before `query_db` (`tb.py:245`) and L3 as `statement_timestamp()`, which is the statement **start**, not completion (`tb.py:190, 250`).
- (b) Neither pooler queueing nor DB completion is observed, so the "pooler" layer cannot be analysed on the real stack.
- (c) Instrument PgBouncer (`SHOW STATS`, `log_pooler_errors`, or the `wait_us` from `SHOW POOLS`) and record client-side completion. Rename the layers to what is measured.

**R2-M3. The "refresh-ahead" policy is not compared fairly.**
- (a) `refresh-ahead` = jitter + early refresh 0.6 s before expiry (`tb.py:62`). In Stage A, 2 of its 3 runs were excluded for p99 lag of 7.4 s and 191.8 s (`realstack_results.md` l.66–67), leaving 1 seed.
- (b) The instability of refresh-ahead under the loaded configuration *is* the result, and the validity filter removed it.
- (c) Report the excluded runs' outcomes (backend rate, lag, completed requests) as a separate "unstable" row.

**R2-M4. The paper ignores DB load-control literature in its experiments.**
- (a) Related work cites Heiss & Wagner and Mönkeberg & Weikum (l.261), but no DB-side concurrency control (pool sizing, `max_connections`, statement timeout, PgBouncer `query_wait_timeout`) is evaluated.
- (b) For a DB venue, the natural mitigation is pooler/DB admission (PgBouncer `max_db_connections`, `query_wait_timeout`). It is missing.
- (c) Evaluate PgBouncer `query_wait_timeout` and `reserve_pool` as admission control on the real stack.

### MINOR
- R2-m1. Postgres and Redis images are unpinned (`postgres:16-alpine`, `redis:7-alpine` in `docker-compose.yml`). The 10–11 Oct versions are not recorded.
- R2-m2. Trust authentication in the compose file is acceptable for a testbed but should be stated.
- R2-m3. No PostgreSQL configuration is reported (`shared_buffers`, `max_connections`, `work_mem`).

### Hard questions
1. What in your results would change if PostgreSQL were replaced by `sleep(0.1)` in the client?
2. What pool size did PgBouncer actually use in Stage C?
3. Why should a DB audience believe a utilisation effect measured in one stage that differs in seven factors?
4. Why are the PgBouncer wait-time statistics not reported?

### Missing experiments
- A real query workload larger than memory.
- A ρ sweep at fixed workload.
- DB-side metrics.
- PgBouncer queue wait.
- DB-side admission (`query_wait_timeout`).
- Write workloads (the write results of earlier drafts were withdrawn, l.251).

### What would move me to accept
A real workload whose effects depend on the database, plus a controlled ρ sweep with ≥ 5 seeds per point.

---

## R3 — Networking

**Summary.** Arrival-process shaping, retries, backoff and AQM-style admission are classic networking problems. The paper treats them on localhost with tick-quantised simulators and no network in the path.

**Recommendation:** Reject. **Confidence:** 3/5.

**Strength (one sentence).** Fail-fast, backoff and three admission schemes are compared under the same simulator.

### FATAL
None on my axis alone. The fatal issues are R1-F1, R4-F1 and R5-F1.

### MAJOR

**R3-M1. There is no network in the testbed.**
- (a) All services and the client are co-located (1-CPU sandbox for B and D; one laptop with Docker NAT for A and C; l.158). There is no RTT, loss, jitter or partition. Docker Desktop's NAT and VM boundary add uncontrolled latency on only *some* stages.
- (b) Retry and stampede dynamics depend on RTT relative to TTL and timeout. With RTT ≈ 0 the TTL and timeout parameters lose their scale, and the two machines have different, unmeasured RTTs.
- (c) Use `tc netem` delay/jitter/loss between client, Redis and PgBouncer, and sweep RTT ∈ {0.5, 5, 50} ms.

**R3-M2. The CoDel/DAGOR/Breakwater conclusions come from caricatures.**
- (a) The CoDel-inspired controller drops head items with sojourn > 1 tick only when the queue length exceeds capacity (`m2sim.py:358–375`). It has no control law and no interval/target pair. Breakwater is an AIMD on queue length with no credit piggybacking or client-side demand signalling (`m2sim.py:234–242`). DAGOR is a single global admission probability (`m2sim.py:244–251`).
- (b) Their superiority (Table V, Table VI) follows mechanically from "drop at the door in an unbounded-FIFO world" and says nothing about the published schemes.
- (c) Either remove the system names, or implement the published control laws (CoDel's interval/target with the √ drop schedule; Breakwater's credit protocol) and validate them against the original papers' figures.

**R3-M3. Tick quantisation drives the M1 headline.**
- (a) Refetch latency L_f = 2 ticks, and the staggered phases are 1 tick apart (`m1sim.py:127`). In the reviewer probe, moving popularity-adjacent keys apart (golden ratio / ×17) turns the 1.23× penalty into a 0.88–0.89× benefit, so the result depends on how keys fall into discrete 1-tick slots.
- (b) A finding that depends on the tick granularity and on the rank-to-slot mapping is not a property of on-demand caching.
- (c) Use continuous-time event simulation, or sweep the tick length and L_f/tick, and show that the result holds when L_f is not an integer number of slots.

**R3-M4. There is no open-loop load generator check beyond lag.**
- (a) The load generator is a Python `ThreadPoolExecutor` driven by a single dispatcher thread that sleeps until each target time (`tb.py:313–330`). Lag is measured as start − scheduled (`tb.py:198–199`) and is filtered post hoc (`aggregate.py:38–48`).
- (b) Under GIL contention the "Poisson" arrival process is distorted *before* the cache, so the measured dispersion partly reflects the load generator.
- (c) Use an established open-loop generator (wrk2, Lancet, or mutilate) or a multi-process generator, and report the inter-arrival dispersion of L0 as delivered.

### MINOR
- R3-m1. The 100 ms tick is coarse relative to 4 s TTLs and 0.1 s DB time.
- R3-m2. There is no retry-after or explicit-overload signalling (cf. HTTP 503 Retry-After, gRPC pushback).

### Hard questions
1. What is the RTT between client and services on each machine?
2. Do your results hold with 10 ms injected RTT?
3. Does the M1 headline survive continuous time?
4. Why call these controllers CoDel/Breakwater at all?

### Missing experiments
- RTT and loss sweeps.
- Continuous-time M1.
- Faithful AQM baselines.
- Pushback / retry-after signalling.

### What would move me to accept
The phenomena shown on a networked deployment with controlled RTT, and faithful baselines.

---

## R4 — Methodology & Statistics

**Summary.** Nearly every quantitative claim has a methodological defect:
- the headline conjecture rests on one untested design choice;
- the real-stack comparisons are confounded, unpaired and filtered post hoc;
- the metric's validation is weak;
- reporting is selective.

**Recommendation:** Strong Reject. **Confidence:** 5/5.

**Strength (one sentence).** Every number in the text is generated from result files by script, and I found no transcription errors.

### FATAL

**R4-F1. The M1 simulation headline is an artifact of one design choice.**
- (a) The staggered regime assigns `phase = k mod R` by popularity rank (`src/m1sim.py:127`), so the 40 hottest keys sit in consecutive ticks. With L_f = 2 their stampede windows overlap. The skew sweep varies s and N but never the phase assignment, L_f, jitter width J or TTL R (`experiments/run_m1_skew_sweep.py`). In the reviewer probe at the paper's exact settings, two other deterministic, balanced staggers give 0.88–0.95× jitter's variance in all 45 seed-cells run (A11).
- (b) The paper turns one parameter point into a general claim ("deterministic TTL staggering gives 10–29% higher backend variance", abstract) and a conjecture. A one-line change reverses the sign.
- (c) Remove the claim, or reformulate it as being about rank-ordered round-robin. Add a factorial sweep over phase assignment × L_f × J × R × load.

**R4-F2. The real-stack comparisons are confounded, unpaired and filtered post hoc.**
- (a) Five problems:
  - **Confounding:** coalesce = identical+coalesce compared with jitter (`tb.py:60`).
  - **Confounding:** the ρ effect is one stage differing in seven factors (A8).
  - **Not paired:** one RNG is shared by the dispatcher and worker threads (`tb.py:142, 177, 236, 319–322`). Identical-seed runs have different request counts (A/identical_s1 22,278 vs A/jitter_s1 22,474; A/identical_s2 = A/coalesce_s2 = 22,139 vs A/jitter_s2 22,672), yet the tables say "paired by seed" (`realstack_results.md` l.11).
  - **Cross-machine pairs:** the Stage A seed-1 coalesce and refresh-ahead ratios divide a sandbox run by a laptop run.
  - **Post-hoc filter:** the validity filter was introduced after seeing the data (`HANDOFF_PROGRESS.md`). It removes 4 of 53 runs, all in Stage A and three of them the instability outcomes (p99 lag 296 ms, 7.4 s, 191.8 s; `realstack_results.md` l.64–67).
- (b) There are 2–3 seeds, no between-seed CI for most cells (admitted, l.267), confounded factors, unpaired ratios and survivorship-biased exclusion. No inferential claim survives that combination.
- (c) Re-run everything on one machine with a pre-registered analysis and validity rule, at least 5 seeds, and common random numbers. Generate the arrival schedule up front from a dedicated stream, and give per-thread RNGs to the policies. Report excluded runs as outcomes.

### MAJOR

**R4-M1. The R̃ validation is weak and partly mislabelled.**
- (a) V9 (`tests/test_validation_suite.py:276–296`):
  - passes the **true** cF2 as an oracle (l.281–282);
  - uses only an i.i.d. Poisson(20) upstream (l.287);
  - runs 100 reps (FPR 0.05 has a 95% CI of ≈ 1.6–11.3%);
  - applies `classify` with eps = 0 (l.290), not the 1.05/0.95 rule (paper l.102).
  There is no power analysis for R̃ (V8 checks power for A only, l.259–273). The bootstrap holds cF2 fixed (`ampmetric.py:118–135`), so its intervals ignore the uncertainty of the estimated miss ratio in real data.
- (b) A "validated" metric that has been checked only for false positives, under its own assumed null with oracle parameters, is not validated.
- (c) Add the following:
  - nulls with autocorrelated and overdispersed upstreams (AR(1)-Cox, MMPP) and estimated cF2, run at ≥ 1,000 reps;
  - a power curve against injected batching of known size;
  - a bootstrap that re-estimates cF2 within each resample;
  - the FPR under the stated 1.05/0.95 rule.

**R4-M2. Reporting is selective.**
- (a) Three omissions:
  - Table IV reports only the stable workload. Under the random workload at λ = 60, immediate retries succeed 79.2% with max backlog 921,036, and fixed/exp_jitter 90.5% (`m2_results.md` l.18–24). The text says "At λ = 60 every policy succeeds (100%)" (l.194).
  - R̃ = 24.63 for `retry_budget` at λ = C (`m2_results.md` l.40) is not reported.
  - The excluded Stage A runs are not shown as outcomes.
- (b) Each omission favours the paper's narrative.
- (c) Report all workloads and all computed diagnostics, in an appendix if needed.

**R4-M3. The decision rule was changed after results.**
- (a) H4 "was fixed before the real-stack runs but amended once after the first simulation results; it was not publicly pre-registered" (l.183). The validity filter was also added after the data.
- (b) Calling it "pre-stated" (l.183) overstates its confirmatory value.
- (c) Call it exploratory, or pre-register it (OSF) and re-run.

**R4-M4. Several intervals are uninterpretable.**
- (a) Three cases:
  - The "R̃ lift [bound]" is the ratio of two runs' interval endpoints, first seed only (`aggregate.py` lift computation; Table III caption). Its coverage is unknown.
  - The skew sweep uses t-intervals over 5 seeds of per-seed ratios (`run_m1_skew_sweep.py`), with no common random numbers across regimes: jitter consumes the RNG at initialisation and on every refill (`m1sim.py:117–125`).
  - Table VI's "±" is the population SD (`run_overload_baselines.py:17`).
- (b) Readers cannot tell what any of these brackets mean in coverage terms.
- (c) Use between-seed bootstrap or t-intervals on paired (CRN) designs and report n. Drop the endpoint-ratio "bound".

**R4-M5. The sensitivity analysis is uninformative by construction.**
- (a) The capacity sweep never has C > λ: C ∈ {50, 75, 100, 150} with λ = 150 (`sensitivity_results.md` l.19–22). Immediate-retry variance is the same 24,478.0 at every capacity, because every request always uses 4 attempts. It uses seeds [42, 101, 202, 303, 404], unlike the other experiments' 101–105.
- (b) A sweep that cannot change the outcome is not a sensitivity analysis.
- (c) Sweep C/λ ∈ [0.6, 1.4] across the critical point with the standard seeds.

### MINOR
- R4-m1. The overload success rate includes warm-up ticks (`m2sim.py:410`) while the other metrics drop the first 10% (`run_overload_baselines.py:84–89`).
- R4-m2. The paper never discloses that `load_shedding` ≡ `fail_fast` in every reported table (M-16).
- R4-m3. Real-stack seeds: B 3, D 2, C 3, A 1–3 (l.267). This is insufficient for any comparison of ratios near 1, e.g. identical vs jitter in A: 1.04 (1.00–1.07).

### Hard questions
1. What happens to Table II if the phase assignment is `17k mod 40` instead of `k mod 40`?
2. How many runs would Stage A have excluded under a filter fixed before data collection?
3. Which ratios in Table III are genuinely paired (same arrival stream)?
4. What is R̃'s power to detect a 20% variance increase at your run lengths?

### Missing experiments
- A factorial M1 sweep including the phase assignment.
- A CRN-paired re-run of the real stack on one machine with ≥ 5 seeds.
- An R̃ power and FPR study under realistic nulls.
- Full reporting of the M2 workloads.

### What would move me to accept
I would need all three of the following:
- Conjecture 1 withdrawn or restated and re-tested factorially;
- the real stack re-run with a pre-registered rule and paired seeds;
- R̃ validated for power.

---

## R5 — Theory & Formal Correctness

**Summary.** The theoretical content consists of:
- textbook formulas (Lee's eq. 1–3, the geometric retry multiplier, the Poisson duplicate-miss remark);
- a renamed index of dispersion;
- one conjecture.

That conjecture is false in the paper's own simulator.

**Recommendation:** Strong Reject. **Confidence:** 4/5.

**Strength (one sentence).** The paper labels its conjecture as a conjecture and does not claim a proof.

### FATAL

**R5-F1. Conjecture 1 is refuted by a counterexample in the paper's own model.**
- (a) Conjecture 1 (l.116–119) asserts that *deterministic staggering of the initial expiry phases* that minimises refill variance under scheduled refresh "yields a backend (miss) variance per tick at least as large as random per-refill TTL jitter".
  - The assignment `phase = 17k mod 40` puts exactly 25 keys in each phase. It therefore attains Lee's balanced variance (eq. 3 with k = N mod R = 0) exactly as `k mod 40` does, and satisfies the hypothesis.
  - Under the paper's simulator and settings (T = 51,200, seeds 101–105), it gives var/jitter 0.946 [0.917, 0.970] at s = 0.8, 0.891 [0.871, 0.924] at s = 1.0, 0.893 [0.869, 0.919] at s = 1.2, 0.917 [0.894, 0.951] at s = 1.5 and 0.949 [0.939, 0.956] at s = 2.0. Every seed, at every skew of Table II, is below 1.
  - A golden-ratio stagger gives 0.879–0.950 for s ∈ {0.8, 1.0, 1.5, 2.0}.
- (b) A falsified conjecture cannot be a contribution (contribution 4), and the abstract and conclusion (l.276) state its negation of reality.
- (c) Withdraw Conjecture 1. If a statement is wanted, conjecture something about rank-ordered staggers. Better, *prove* a result about the covariance of hot-key stampede windows as a function of the phase gap g between keys of rank i and i+1, e.g. a cross-covariance term that vanishes when g ≥ L_f.

### MAJOR

**R5-M1. The heuristic does not identify the mechanism.**
- (a) The heuristic (l.121) reasons about phase diffusion of cold keys versus fixed periods of hot keys. The actual driver is adjacency of hot keys in phase space combined with L_f = 2. With fixed TTL every hot key drifts by the same L_f per cycle, so their relative offsets are preserved. A 1-tick spacing of ranks 1, 2, 3, … therefore keeps their 2-tick stampede windows overlapping forever.
- (b) The paper's stated reason is wrong, so its proposed proof direction ("sign of the cross-covariance under diffusing phases") is aimed at the wrong quantity.
- (c) Model hot-key cycles as C_k ≈ R + L_f with fixed relative offsets. Compute the per-tick variance as Σ_k Var(burst_k) + Σ_{j≠k} Cov(burst_j, burst_k), where the covariance is non-zero only when |offset_j − offset_k| < L_f, and minimise it over assignments.

**R5-M2. The scheduled-refresh "reproduction" is circular.**
- (a) "Our simulator reproduces (1)–(3) for scheduled refresh (validation suite, checks V4–V5)" (l.83). In refresh mode, `m1sim.py:102` calls `ampsim.refill_counts` (`src/ampsim.py:68–84`), which *constructs* the correlated, random and balanced processes. Fig. 1a then plots this.
- (b) It verifies the generator against the formula it implements, not the cache. It is no evidence that the model is correct.
- (c) Validate the on-demand simulator against an independent analytical TTL-cache model, e.g. the renewal-based miss probability of TTL caches (Jung, Berger & Balakrishnan, INFOCOM 2003 – verify citation).

**R5-M3. The R̃ null is mis-specified for retries, and the "known failure" is a category error.**
- (a) Under stable overload every request uses exactly a+1 = 4 attempts (G = 4.00, `tab_m2_matrix.tex`). With immediate retries the attempts land in different ticks, about τ+1 apart, so per tick L1 is a sum of four lagged copies of the Poisson fresh stream. Table VI agrees: Var[L1] = 601 ≈ 4 × 150, so F_dn ≈ 1. The paper's denominator is G·F_up + |1 − G| = 4 + 3 = 7, which gives **R̃ = 1/7 ≈ 0.14**, exactly the reported value (l.104). Two specification errors produce this:
  - with deterministic K, σ_K² = 0, so |1 − G| (`m2sim.py:222`; l.102) is wrong;
  - the compound null assumes that all K children of an upstream event fall in the same window, but retries are lagged, so at Δ = 1 they never do.
  With the correct null and a window longer than the retry lag, R̃ → 1. A deterministic ×4 multiplier *is* the compound null.
- (b) A retry storm under stable overload is a pure **mean** effect (G = 4), and a dispersion ratio is designed to ignore mean gain. The "known failure" (l.104, l.270) is therefore not a defect discovered in R̃. The metric is blind by construction to the dominant retry failure mode, and the paper should say so, not present it as an empirical finding.
- (c) State plainly that R̃ is mean-blind and must be paired with G. Use a lag-aware null (Δ ≥ max retry lag) with σ_K² estimated from per-request attempt counts, which the simulator records.

**R5-M4. Remark 1 is standard and its last sentence is unproven.**
- (a) Remark 1 restates the Poisson duplicate-miss expectation (the paper says so, l.257). "Coalescing state is bounded by … min(N, ΛL_f)" (l.113) is stated without derivation. ΛL_f is a mean, not a bound.
- (b) This is an imprecise claim in the only formal section.
- (c) Either state it as an expectation, or give a high-probability bound.

### MINOR
- R5-m1. Eq. (4)'s worst case (a+1)^r is cited to Brooker (l.91). Fine, but it is not used anywhere in the results.
- R5-m2. The `[AUTHOR]` note at l.83, "verify Lee et al.'s theorem numbering", remains unresolved.
- R5-m3. Line 102 applies "Bernoulli thinning σ_K²/G = 1 − G" to the *cache* layer while the cache is not independent thinning under on-demand refill (misses are self-exciting). The null is wrong by construction for the very tier being measured, which makes "R̃ > 1" a test of "is the cache not a Bernoulli filter", which is trivially true.

### Hard questions
1. Does Conjecture 1 hold for `phase = 17k mod 40`? If not, what exactly is being conjectured?
2. Which assignments of phases to ranks minimise on-demand backend variance?
3. What is the correct R̃ null when attempts per request are deterministic?
4. What independent model validates the on-demand simulator?

### Missing proofs / analysis
- A covariance analysis of the phase assignment.
- A correct retry null.
- Validation against renewal-theoretic TTL models.

### What would move me to accept
A correct theorem about optimal phase assignment under on-demand refill, validated in simulation and on hardware.

---

## R6 — Code & Artifact Audit

**Summary.** The artifact is unusually well wired: macros come from result files, there is a static paper checker, and 214 tests pass. But the code that produces the headline results contains design defects and one outright bug. The artifact is not reproducible on a single machine, and Figure 2 is mislabelled.

**Recommendation:** Reject. **Confidence:** 5/5.

**Strength (one sentence).** `paper_numbers.py` plus `check_paper.py` make every number traceable, and `run_tests.py` passes (214 checks, exit 0).

### FATAL

**R6-F1. The testbed "staggered" policy is broken.**
- (a) Three code facts:
  - `tb.py:273` sets `exp = t_now + (1.0 + (k % int(R)))` with `R = ttl_s = 4.0`. That gives **4 phases** (1, 2, 3, 4 s) for 400 keys, all expiring inside the **16 s warm-up that is discarded**.
  - After the first refill, `compute_ttl` returns plain R (`tb.py:184`).
  - Stage D runs `FLUSHDB` every 40 s (`tb.py:300–305`), which re-synchronises all keys.
  In the analysed window this is identical TTL. The README cites the resulting 1.40× as real-stack evidence ("On the real stack (Stage D, 2 seeds), staggered TTLs gave 1.40×…").
- (b) A policy that does not do what it is named after is reported in a results table (Table III row D/staggered) and in the README.
- (c) Implement staggering as a persistent per-key phase (the `slot` policy, `tb.py:178–183`, already does this; its result is 1.02 vs jitter, `tab_m1_realstack.tex` l.9). Delete the `staggered` row or relabel it as "identical with warm-up offsets". Add an identical-TTL control to Stage D.

### MAJOR
The full table is in 03. The key items:

- **R6-M1. Shared RNG across threads** (`tb.py:142, 177, 236, 319–322`).
  - `numpy.random.Generator` is not thread-safe.
  - Arrival schedules differ by policy for the same seed (n_requests evidence, A16).
  - The runs are non-reproducible even with a seed.
- **R6-M2. Mixed code versions.**
  - Stages B and D (10 Oct, sandbox) were produced by an older `tb.py`: float npz, no `seed`/`stage`/`workers`/`pool` in `meta.json`.
  - The current `tb.py` would not produce those files. The handoff log confirms changes after the runs.
- **R6-M3. Silent configuration failure** (`run_matrix.py:45–46`). The applied pool is never recorded.
- **R6-M4. Figure 2 is wrong.**
  - `aggregate.py:209` draws the legend only on the Stage B axis, and `aggregate.py:195` assigns colours per axis in sorted order.
  - In the Stage D panel, orange labelled "identical" is **jitter**, green "jitter" is **slot**, red "refresh-ahead" is **slot+coalesce**, and the purple curve (staggered) is unlabelled. I verified this against the values in `realstack_results.md` l.29–32.
  - The panel titles call B "Stress" and A "Base", the opposite of the stated ρ.
- **R6-M5. Undisclosed composite policies.** `coalesce` = identical+coalesce on the testbed (`tb.py:60`) and in the simulation macro (`paper_numbers.py:112`).
- **R6-M6. A duplicate policy.** `load_shedding` (`m2sim.py:276–283`) can only drop a retry when the queue exceeds 120. A retry exists only after a timeout, which with τ = 4 and C = 100 requires a queue of ≈ 400, so every retry is dropped and the policy is fail-fast. The tables confirm it is row-identical to `fail_fast` (`tab_baselines.tex` l.2 vs l.7; `tab_metastability.tex` l.2 vs l.3).
- **R6-M7. FPR provenance.** `paper_numbers.py:40` reads `results/…/validation_results.json`, which `run_tests.py` rewrites and `results/README.md` disowns.

### MINOR
- R6-m1. Configs are stale: stage names, seeds, PgBouncer version, M2 T (`config/*.json`). `requirements.txt` carries the old title.
- R6-m2. `testbed/runs/A/jitter_stable_s4/` is empty.
- R6-m3. The paper's l.2 references files absent from `docs/paper/`.
- R6-m4. There is no LICENSE, no archive DOI and no container for the load generator. Images are unpinned except PgBouncer.
- R6-m5. Figures are PNG raster. The paper was not compiled here (no pdflatex), so page limit and overfull boxes are unknown.

### Hard questions
1. Which version of `tb.py` produced each run?
2. Can the B and D runs be regenerated by the current code? Show the diff.
3. Why does `set_pool_size` not fail hard?
4. Was Figure 2 checked against Table III?

### Missing
- A one-machine, one-version re-run.
- Per-run `git`-style code hash and service versions.
- Applied configuration recorded.
- A deterministic arrival schedule.
- A corrected Figure 2 with per-panel legends.
- A LICENSE and archive.

### What would move me to accept
- the staggered bug fixed;
- the RNG fixed;
- the real stack re-run on one machine with recorded versions;
- Figure 2 fixed.

---

## R7 — Novelty & Related Work

**Summary.** None of the paper's ingredients is new:
- the bullwhip analogy has been used for cloud systems before;
- R̃ is self-declared "not a new statistic";
- coalescing benefits and the Poisson duplicate-miss argument are standard;
- metastability under retries is established.

The one candidate novelty, the staggering observation, does not survive the reviewer probe.

**Recommendation:** Reject. **Confidence:** 4/5.

**Strength (one sentence).** The supply-chain vocabulary gives a readable framing for practitioners.

### FATAL

**R7-F1. No contribution survives once the refuted one is removed.**
- (a) The status of each contribution:
  - Contribution 1 (the mapping) is an analogy, rated "Partial" by the paper itself for M2 (Table I).
  - Contribution 2 is "a normalisation, not a new statistic" (l.102).
  - Contribution 3 is a small, confounded measurement (R2-F2, R4-F2).
  - Contribution 4 is falsified (R5-F1).
  - Contribution 5 reproduces Bronson et al. and Huang et al. in a toy model (R1-F1).
  The paper itself says "our contribution on this side is the real-stack measurement and the staggering observation" (l.257).
- (b) A top venue needs at least one new, robust insight. There is none here.
- (c) Find a robust novel result. Candidates: optimal phase assignment under on-demand refill, with proof and measurement; or a coupled cache–retry instability on real hardware.

### MAJOR

**R7-M1. Analytical TTL-cache literature is missing.**
- (a) There is no citation of renewal or TTL cache models. Examples (verify exact references):
  - Jung, Berger & Balakrishnan, "Modeling TTL-based Internet caches", INFOCOM 2003;
  - Fofack, Nain, Neglia & Towsley on TTL cache networks;
  - Berger et al. on exact analysis of TTL cache networks;
  - the Che approximation literature.
- (b) Conjecture 1's subject, on-demand TTL refill dynamics, is exactly what this literature models. A reviewer will see the missing citations as unfamiliarity with the field.
- (c) Add them and position Conjecture 1 (or its replacement) against them.

**R7-M2. Production retry-control prior art is missing.**
- (a) There is no citation of:
  - Finagle `RetryBudget`;
  - Envoy retry budgets / circuit breakers;
  - gRPC retry throttling;
  - AWS SDK adaptive retry (client-side rate limiting / token bucket).
  Only the SRE book's adaptive throttling is mentioned (l.259).
- (b) BullwhipGuard is a dynamic retry budget, and these are the obvious baselines and prior art.
- (c) Cite them and compare against them experimentally (R1-M3).

**R7-M3. The positioning relative to the closest work is thin.**
- (a) Mehan & Saluja (arXiv 2608.25403, Aug 2026) and Lavi et al. (arXiv 2610.20567, Oct 2026) are both very recent, and both were verified on arXiv. They are dismissed in one sentence (l.259): "we differ in using second-order (dispersion) measures".
- (b) The dispersion measure is admitted not to be new, and it fails on retries (l.104). The claimed difference therefore does not hold up.
- (c) Compare experimentally on a shared scenario, or narrow the claim.

**R7-M4. Bullwhip in computing systems is under-surveyed.**
- (a) Only Lindner et al. (2011) is cited for bullwhip in IT systems.
- (b) Prior uses of bullwhip and control-theoretic variance-amplification framings in computing are likely to exist: autoscaling oscillation, multi-tier queueing amplification, Forrester-style dynamics in software systems. **SUSPECTED – verify** with a literature search (e.g., "bullwhip effect" with microservices, autoscaling or cloud).
- (c) Search and cite them, and state what is new beyond the vocabulary.

### MINOR
- R7-m1. The bib key `brooker2015timeouts` has year 2019 and type `@article` with "journal = Amazon Builders' Library". It should be `@misc`/`@online`, and the key/year should be consistent.
- R7-m2. The authors of `heiss1991adaptive` are marked VERIFY in `references.bib`.
- R7-m3. 23 references is thin for a VLDB research paper spanning OR, caching, retries and overload control.

### Hard questions
1. What single result in this paper could not have been predicted from Lee et al. + Bronson et al. + Nishtala et al.?
2. How does BullwhipGuard differ from Finagle's RetryBudget plus gRPC throttling?
3. Why are TTL cache models absent?

### Missing
- TTL-cache theory related work.
- Production retry-budget baselines.
- An experimental comparison with Mehan & Saluja.

### What would move me to accept
One novel, robust and verified result, plus a related-work section that shows awareness of TTL-cache theory and production retry control.
