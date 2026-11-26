# 03 — Code Audit (STEP 2)

**Scope.** All files under `src/`, `testbed/`, `experiments/` and `tests/`, plus the configs and raw run metadata. Everything was read-only. Each line number refers to the file as it stood on 17 Oct 2026.

**Severity.**
- **FATAL**: invalidates a headline claim.
- **MAJOR**: invalidates or seriously weakens a reported result.
- **MINOR**: hygiene or clarity.

**Status.** "SUSPECTED – verify" marks issues that could not be confirmed from the repository; each one says how to check it.

## 1. Bug / issue table

| ID | File:Line | Function | Bug / Issue | Severity | Effect on results | Fix |
|---|---|---|---|---|---|---|
| C-1 | `src/m1sim.py:127` | `_simulate_ondemand` | The "staggered" regime sets `exp = 1 + (k % R)` over keys sorted by popularity rank. Rank i and rank i+1 sit in adjacent ticks, so the hottest keys' L_f = 2-tick stampede windows overlap. This is one specific assignment, not "deterministic staggering". | **FATAL** | It produces the abstract's "10–29% higher variance than jitter", contribution 4 and Conjecture 1. With an exactly balanced alternative (`17k mod 40`) the result reverses to 0.89–0.95× jitter at every s, and the peak backlog is lower too (Appendix A). | Parameterise the phase assignment (rank-RR, ×17, golden ratio, random-once, balanced-by-load). Report all of them, or restrict the claim to rank-ordered RR. |
| C-2 | `testbed/tb.py:273` | `TB.run` (warm-up) | `exp = t_now + (1.0 + (k % int(R)))` with `R = ttl_s = 4.0` gives only **4 phases** (1–4 s, 100 keys each) for 400 keys. All of them expire inside the **16 s discarded warm-up**. | **FATAL** (for the real-stack staggering claim and the README) | The Stage D "staggered" row (1.40×) does not measure staggering. | Use the persistent-phase `slot` policy (`tb.py:178–183`) as "staggered", or delete the row. |
| C-3 | `testbed/tb.py:184`, `tb.py:300–305` | `compute_ttl`, `flusher_loop` | After the first refill "staggered" gets plain R, identical to "identical". Stage D's `FLUSHDB` every 40 s also re-synchronises every key. | **FATAL** (with C-2) | In the analysed window "staggered" ≡ identical TTL with flushes. Stage D has **no identical control**, so the confound cannot be separated. | Add identical to Stage D, and implement real staggering (C-2). |
| C-4 | `testbed/tb.py:60` | `POLICIES` | `"coalesce": Policy("identical", …, coalesce=True)` is compared against `jitter` (no coalescing). | **MAJOR** | The 68–76% "coalescing vs jitter" figure (abstract, l.183) mixes two factors. | Add a `jitter+coalesce` cell and report the 2 × 2 design. |
| C-5 | `experiments/paper_numbers.py:112` | (module) | `SimCoalRed` = `identical+coalesce` vs `jitter`. Paper l.129 says "Coalescing lowers backend variance by 87% relative to jitter". | **MAJOR** | The same confound in simulation, undisclosed. | Compare against a coalesce-only change (jitter vs jitter+coalesce), or disclose. |
| C-6 | `testbed/tb.py:142`, `:177`, `:236`, `:319–322` | `TB.__init__`, `compute_ttl`, `handle_request`, `run` | A single `np.random.Generator` is shared by the dispatcher (arrivals, offsets, keys) and the worker threads (jitter TTL, xfetch draws). It is not thread-safe, and the draws interleave with thread timing. | **MAJOR** | Same-seed runs get different arrival streams: A/identical_s1 n_requests 22,278 vs A/jitter_s1 22,474; A/identical_s2 = A/coalesce_s2 = 22,139 vs A/jitter_s2 22,672 (`testbed/runs/A/*/summary.json`). The "paired by seed" ratios are unpaired, and the runs are not reproducible from the seed. | Pre-generate the full arrival schedule (times and keys) from a dedicated stream before dispatch, and give per-thread generators (`SeedSequence.spawn`) to the policies. |
| C-7 | `testbed/tb.py:190`, `:245`, `:250` | `query_db`, `handle_request.fetch` | L2 = client `time.time()` before the query. L3 = `statement_timestamp()`, i.e. statement **start** on the **server** clock. | **MAJOR** | Paper l.95 defines L2 as pooler arrival and L3 as DB completion; neither is measured. The two clock domains (client vs Docker/WSL2 VM) are mixed without a measured offset. | Record client-side completion. Instrument PgBouncer wait (`SHOW POOLS`), and measure the clock offset per run. |
| C-8 | `testbed/tb.py:251–253` vs `:223–224` | `fetch`, `handle_request` | Expiry is written as `stmt_ts + ttl` on the **server clock** but compared with the client's `time.time()`. | MAJOR if the clocks skew. **SUSPECTED – verify.** | Clock skew between host and VM shifts every TTL by the offset, and drift during a run changes the effective TTL. To check, log `SELECT extract(epoch from clock_timestamp())` against `time.time()` at the start and end of each run. | Use one clock (client) for expiry. |
| C-9 | `testbed/tb.py:313–330` | `TB.run` | The open-loop schedule is executed by one dispatcher thread plus a `ThreadPoolExecutor` under the GIL. On a 1-CPU sandbox the load generator, Redis, PgBouncer and PostgreSQL share one core. | **MAJOR** | Dispatch lag reached p99 191.8 s in the excluded runs (`realstack_results.md` l.67). Even in valid runs the delivered L0 dispersion is not reported, so the generator's own clustering is part of R̃. | Use a multi-process or compiled open-loop generator (wrk2, Lancet), report the delivered L0 Fano factor per run, and pin the load generator to separate cores. |
| C-10 | `testbed/run_matrix.py:37–46`, `:176–180` | `set_pool_size` | `SET default_pool_size` errors are swallowed (`print("Warning: …")`). The applied pool is never stored. The compose default is `DEFAULT_POOL_SIZE: 8` (`docker-compose.yml:33`). | **MAJOR** (**SUSPECTED – verify** that it matters) | If the call failed on Docker, Stage C ran with pool 8 and ρ_C ≈ 0.44, not 0.15. All ρ use the configured pool (`paper_numbers.py:53, 67`). To check, search the 17 Oct Stage C console logs (`results_v3/realstack_stageC.log`) for "Could not set PgBouncer pool size", and re-run one cell with `SHOW CONFIG;` logged. | Raise on failure, read back `SHOW CONFIG`, and store `pool_applied` in `meta.json`. |
| C-11 | `testbed/aggregate.py:38–47` | `cell_is_valid` | The validity filter (p99 lag < 1 tick, ≤ 1% lost) was added after the data were seen (`HANDOFF_PROGRESS.md`). It removes 4/53 runs, all Stage A, three of them instability outcomes (p99 296 ms, 7.4 s, 191.8 s). | **MAJOR** | Survivorship bias exactly where the paper claims the effect: the high-ρ stage. Refresh-ahead A is left with 1 seed, from the other machine. | Report excluded runs as outcomes, with their backend rate, completed requests and lag. Fix the rule before re-running. |
| C-12 | `testbed/aggregate.py:164–174`; `experiments/paper_numbers.py:221–225` | `stage_table`; module | The "R̃ lift [bound]" divides one run's CI endpoints by another's (`lo = p_lo / j_hi`), using `summaries[0]` / `js[0]`, i.e. the first seed only. | **MAJOR** | The coverage of these brackets is unknown, and the first seed can be a cross-machine pair. In Stage A the valid seed-1 coalesce and refresh-ahead runs come from the sandbox while jitter_s1 comes from the laptop (t_start 1,791,664,158 vs 1,791,722,844, ≈ 16 h apart). | Compute the lift per seed with paired bootstrap, and give a between-seed interval. |
| C-13 | `experiments/paper_numbers.py:56–60` | `var_ratio` | Pairs by `seed` key across policies. Because of C-6 the seeds do not pair the arrival streams; in Stage A seed 1 they do not even pair machines. | **MAJOR** | The variance ratios of Table III (including RSCoalA 0.81 and refresh-ahead A 0.95) are unpaired. | Fix C-6, then re-run on one machine. |
| C-14 | `experiments/paper_numbers.py:40` | (module) | The FPR macros are read from `results/simulation/validation_results.json`, a folder `results/README.md` disowns and every `run_tests.py` rewrites. | MINOR | Abstract numbers are not reproducible from `results_v3/` as stated (l.279). | Write V9 output into `results_v3/` and read it from there. |
| C-15 | `src/ampmetric.py:169`; `tests/test_validation_suite.py:271, 290` | `classify`; `v8_coverage`, `v9_false_positive` | The default `eps = 0.0`. The tests use it, while the paper's rule uses 1.05/0.95 (the real-stack aggregate does pass `eps = 0.05`, `aggregate.py:159`). | MINOR | The reported FPR is for a different rule (more liberal, so the paper's FPR is ≤ that). | Test the stated rule. |
| C-16 | `tests/test_validation_suite.py:276–296` | `v9_false_positive` | Oracle cF2 (0.7/0.3, 0.5), i.i.d. Poisson(20) upstream only, 100 reps, and no power test for R̃. | **MAJOR** | "Validated" R̃ rests on a test under its own assumptions with known parameters. FPR 5/100 has a CI of ≈ [1.6%, 11.3%]. | Estimated cF2, autocorrelated nulls (AR(1)-Cox, MMPP), ≥ 1,000 reps, and a power curve. |
| C-17 | `src/ampmetric.py:118–135` | `bootstrap_ci` | cF2 is passed in and held fixed across resamples. In real data cF2 = (1−m)/m is estimated from the same run (`m1sim.py:210`). | MINOR / MAJOR | The intervals ignore the uncertainty of the miss ratio, which matters for small m. | Re-estimate m (hence cF2) inside each bootstrap resample. |
| C-18 | `src/ampsim.py:68–84`; `src/m1sim.py:102` | `refill_counts`; `_simulate_refresh` | Scheduled-refresh mode **generates** Lee's correlated/random/balanced processes directly. | **MAJOR** (for the claim at l.83) | "Our simulator reproduces (1)–(3)" (l.83) and Fig. 1a are circular. | Validate on-demand mode against an independent TTL-cache model. |
| C-19 | `src/m1sim.py:162`, `:166` | `_simulate_ondemand` | Refetch completes after a constant L_f regardless of pooler backlog, and the pooler is applied *after* the cache trace is fixed. | **MAJOR** | M1 has no feedback from DB/pooler to the cache, so a "pipeline" amplification across tiers cannot occur in the model. Peak backlog does not lengthen stampede windows. | Make the fetch completion time depend on the pooler queue (closed loop). |
| C-20 | `src/m1sim.py:117–125` | `draw_ttl` / init | `jitter` consumes the RNG at initialisation and on each refill. `staggered`/`identical` do not, so the request streams diverge across regimes with the same seed. | MINOR | The skew-sweep "per-seed ratios" (`run_m1_skew_sweep.py:79`) are not common-random-number pairs. Their t-intervals overstate the noise more than they bias the result. | Draw requests from a dedicated stream and TTL jitter from a separate one. |
| C-21 | `experiments/run_m1_skew_sweep.py:35, 50–60` | `run` | Varies only s ∈ {0.8 … 2.0} and N ∈ {400, 1000}. It never varies the phase assignment, L_f, J, R, λ or the pooler capacity. | **MAJOR** | The sign of the headline depends on an untested design choice (C-1). | Factorial sweep (see 05). |
| C-22 | `src/m2sim.py:109`, `:324–348` | `ServerCfg`, `simulate_m2` | The queue is unbounded by default. Timed-out attempts stay in the queue and are served (wasted). There is no server-side deadline drop and no cancellation. | **MAJOR** (FATAL for the M2 contribution as evidence) | Collapse and non-recovery of retry policies (Tables V and VI) follow by construction, and fail-fast also reaches 0.3% success under overload. | Add deadline-aware dropping and a bounded queue as baselines, and show which conclusions survive. |
| C-23 | `src/m2sim.py:256–265` | `simulate_m2` (retry_budget) | `allowed_quota = int(total_fresh_seen * ratio)` is a cumulative quota that never expires. | **MAJOR** | A strawman budget. Its slow recovery (1,426 ticks) is due to credit banked during the healthy phase (paper l.214 admits this). | Add windowed / decaying token-bucket budgets (Finagle RetryBudget, Envoy, gRPC throttling). |
| C-24 | `src/m2sim.py:207–232`, `:266–275` | `simulate_m2` (bullwhip_guard) | The dynamic β multiplies the **cumulative** fresh count. Lowering β from 0.25 to ≥ 0.02 instantly cuts the allowed quota below `retries_used`, revoking all banked credit. R̃ uses `np.var` (ddof = 0) over 30 ticks at Δ = 1 with the `abs(1−G)` null. | **MAJOR** | The "faster than the static budget" result (915 vs 1,426) plausibly comes from credit revocation, not from dispersion sensing. **SUSPECTED – verify**: log `dynamic_beta` and `allowed_quota − retries_used` per tick, and compare with a "β drops to 0.02 whenever the queue exceeds X" controller. | Benchmark against a windowed budget, and ablate the R̃ signal (replace it with queue length). |
| C-25 | `src/m2sim.py:222`; paper l.102 | `simulate_m2`; metric | The `abs(1−G)` null is wrong for deterministic K (all 4 attempts used, σ_K² = 0). The compound null also assumes all K children land in one window, but retries are lagged by τ+1 ticks. | **MAJOR** | Under stable overload immediate retries give F_dn ≈ 1 (Var[L1] = 601 ≈ 4 × 150) against a denominator of 4 + 3 = 7, so R̃ = 1/7 = **0.14**, the paper's "known failure" (l.104). It comes from the wrong null plus the mean-blindness of the metric. | Lag-aware null with Δ ≥ the retry lag, σ_K² from per-request attempt counts, and state that the metric is blind to the mean. |
| C-26 | `src/m2sim.py:276–283` | `simulate_m2` (load_shedding) | A retry is offered only if the queue is < 120. A retry exists only after a timeout, which needs a sojourn > τ = 4 ticks at C = 100, i.e. a queue of ≈ 400 > 120. Every retry is therefore dropped. | **MAJOR** | `load_shedding` ≡ `fail_fast` in every reported table (`tab_baselines.tex` l.2 vs l.7; `tab_metastability.tex` l.2 vs l.3). The paper lists it as a separate policy that recovers (l.214). | Set the limit below τ·C, or drop the policy. Disclose the equivalence. |
| C-27 | `src/m2sim.py:410` | `simulate_m2` | The success rate is computed over all T, including warm-up ticks. | MINOR | Inconsistent with the other overload metrics, which discard the first 10% (`run_overload_baselines.py:84–89`). It inflates the success of collapsing policies slightly. | Compute it over the analysed span only. |
| C-28 | `experiments/run_overload_baselines.py:91–92`, `:17` | (module) | R̃ is a point estimate with ddof = 0 and no interval. "±" is the population SD across 5 seeds. | MINOR | "R̃ = 0.14 (classified as smoothing)" (l.104) has no classification behind it. | Use bootstrap intervals and the sample SD, and report n. |
| C-29 | `experiments/run_sensitivity_sweeps.py:49`, `:141` | (module) | The seeds `[42, 101, 202, 303, 404]` differ from every other experiment. The capacity sweep uses C ∈ {50, 75, 100, 150} at λ = 150 (never C > λ). | MINOR / MAJOR | Immediate-retry variance is the same 24,478.0 at all capacities (`sensitivity_results.md` l.19–22). The sweep cannot show anything. | Use the common seeds and sweep C/λ across 1. |
| C-30 | `testbed/aggregate.py:182–213` | `plot_curves` | The legend is drawn only on `axes[0]` (l.209), and colours are assigned per axis by sorted policy name (l.195). The titles are hard-coded "Stage B: Stress", "Stage A: Base" (l.185–187). | **MAJOR** (presentation) | In Fig. 2 Stage D, 3 of 5 curves carry the wrong label (orange = jitter shown as "identical", green = slot as "jitter", red = slot+coalesce as "refresh-ahead"), and staggered (purple) is unlabelled. The titles contradict the ρ values. | Use a per-axis legend, a fixed policy→colour map, and titles from the config. |
| C-31 | `testbed/docker-compose.yml:3`, `:11`, `:16`, `:35` | — | `redis:7-alpine` and `postgres:16-alpine` are unpinned. Trust auth. | MINOR | Versions of the 11 Oct runs are unknown. | Pin by digest and record versions per run. |
| C-32 | `testbed/runs/{B,D}/*`, `A/coalesce_stable_s1`, `A/refresh-ahead_stable_s1` | — | Produced on 10 Oct by an older `tb.py`: float npz, `meta.json` without seed, stage or workers/pool (reviewer probe `npz_probe2.py`). | **MAJOR** (reproducibility) | Half of Table III cannot be regenerated by the shipped code. | Re-run on one machine with the current code, and store a code hash per run. |
| C-33 | `testbed/runs/A/jitter_stable_s4/` | — | An empty directory. | MINOR | Hygiene. A seed-4 jitter run appears to have been lost. | Remove it or document it. |
| C-34 | `testbed/tb_m2.py:61`, `:81`, `:158` | `Policy`, `Load` | Heavy statement 120 ms > `statement_timeout` 80 ms gives load-independent failure. (Withdrawn in the paper, l.251.) | MINOR | The code still ships as an "artifact" that cannot produce valid M2 runs. | Remove it or fix it before release. |
| C-35 | `config/testbed_m1.json`, `simulation_m1.json`, `simulation_m2.json`, `system_env.json`; `requirements.txt` | — | Stale: the stage names invert ρ, Stage C seeds `[1]`, M1 seeds `[101–103]` vs 5 used, M2 `T_full` 1200 vs 12,288, "PgBouncer 1.22 (latest)". `requirements.txt` carries the old title. | MINOR | A reader re-running from the configs gets different experiments. | Regenerate the configs from the actual run metadata. |

## 2. Paper vs code mismatches

| Paper says | Code does | Evidence |
|---|---|---|
| "Deterministic staggering" (abstract, Conj. 1, l.276) | Only rank-ordered round-robin `k mod R` | `m1sim.py:127` (C-1) |
| Testbed "staggers only the warm-up expiry phases" (l.185) | 4 phases, all inside the discarded 16 s warm-up, re-synchronised by the 40 s flushes | `tb.py:273`, `:184`, `:300–305` (C-2, C-3) |
| "Coalescing … relative to jittered TTLs" (abstract, l.129, l.183) | Identical+coalesce vs jitter | `tb.py:60`; `paper_numbers.py:112` (C-4, C-5) |
| L2 = "backend requests arriving at the pooler", L3 = "statements completed by the database" (l.95) | L2 = client dispatch time, L3 = `statement_timestamp()` (start, server clock) | `tb.py:190, 245, 250` (C-7) |
| Ratios "per-seed … relative to jitter" (Table III caption), "paired by seed" (`realstack_results.md` l.11) | Shared RNG, so streams differ; Stage A seed 1 is paired across machines | C-6, C-12, C-13 |
| Decision rule with a 1.05/0.95 margin and bootstrap interval (l.102); FPR of "the decision rule" (l.104) | FPR measured with `eps = 0`; R̃ = 0.14 "classified" from a point estimate | C-15, C-28 |
| `paper_numbers.py` rebuilds every number from `results_v3/` (l.279) | The FPR comes from `results/` | C-14 |
| "Our simulator reproduces (1)–(3)" (l.83) | The generator implements (1)–(3) directly | C-18 |
| `load_shedding` is a distinct policy that recovers (l.192, l.214) | Identical to `fail_fast` under every reported setting | C-26 |
| Fig. 2 legend: coalesce / identical / jitter / refresh-ahead | Correct only for panel B (and A). Panel D shows coalesce / jitter / slot / slot+coalesce / staggered | C-30 |
| Stage B "Stress", Stage A "Base" (figure titles, configs) | ρ_B = 0.14, ρ_A = 0.78 | C-30, C-35 |

## 3. Unfair or uninformative benchmark settings

1. **Staggering is tested with one phase assignment** (C-1), against jitter tested with a single J = 4. There is no sweep of L_f or tick length.
2. **The coalescing comparison** grants coalescing an extra factor (identical TTL) and zero coordination cost: in-process `threading.Event` with no distributed lease (`tb.py:95, 256–257`).
3. **The high-ρ stage** differs in seven factors (A8 in 01). Utilisation is never varied alone.
4. **The real-stack pooler** is at ρ ≈ 0.15 in 3/4 stages, so pooler effects cannot appear.
5. **The DB workload** is `pg_sleep` on 400 or 1,000 rows (`tb.py:190`, `init.sql`).
6. **The retry baselines** (C-22–C-26) are rigged in four ways:
   - an unbounded FIFO with served timed-out work;
   - a cumulative strawman budget;
   - `load_shedding` that equals `fail_fast`;
   - "CoDel/DAGOR/Breakwater" that are ~10-line approximations (`m2sim.py:234–251, 358–375`) and drop at the door, so they win by construction in an unbounded-FIFO world.
7. **The overload table** uses a regime the paper itself calls "not a useful regime for comparing retry policies" (l.194 vs l.234).
8. **The sensitivity sweep** never crosses C = λ (C-29).
9. **The M2 workload selection** reports only the stable workload in Table IV, although the random workload at λ = 60 collapses (`m2_results.md` l.18–24).

## 4. Missing reproducibility information

- One machine for all stages. The paper itself flags this (`[AUTHOR]`, l.158).
- Service versions for the 10–11 Oct runs. Only `testbed_versions_2026-10-17.json` exists.
- A code version or hash per run. B/D/A-s1 come from an older `tb.py` (C-32).
- The applied PgBouncer pool size per run (C-10).
- PostgreSQL configuration (`shared_buffers`, `max_connections`, `work_mem`) and PgBouncer configuration beyond the pool size.
- Hardware of the sandbox (CPU model, RAM). The paper says "1-CPU Ubuntu sandbox" only.
- Client–server clock offset (C-7, C-8).
- Delivered arrival process (L0 Fano per run), so readers can judge the load-generator quality.
- A deterministic arrival schedule per seed (C-6).
- The exact commands for the real-stack matrix with expected runtime. `HANDOFF_PROGRESS.md` lists them, but it is an AI revision log and not a README.
- LICENSE, archive DOI and a container image for the load generator.
- A compiled PDF (page count / overfull boxes unknown; no pdflatex here).

---

## Appendix A — Reviewer probes (scratchpad only; reproducible)

All probes import the project's `src/m1sim.py` read-only and run with `python -I <probe> <repo_root>`. None of them writes into the repository.

### A.1 `stagger_probe4.py`: exactly balanced ×17 stagger at the paper's settings

```python
"""Paper's exact settings (T = 51,200, seeds 101-105, N = 1000, R = 40, Lf = 2, 300 req/tick, pooler 40, warm-up 400).
Stagger 'x17': phase(k) = (17*k) mod 40; gcd(17, 40) = 1 so every phase holds exactly 25 keys, the same balance as
m1sim's k mod 40. Same RNG consumption as m1sim 'staggered', so request streams are identical to the paper's runs."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(sys.argv[1]) / "src"))
import m1sim as m

N, R, Lf, LAM, T, WARM, CAP = 1000, 40, 2, 300.0, 51_200, 400, 40

def phases(kind):
    k = np.arange(N)
    if kind == "rr":     return k % R                       # = m1sim.py:127
    if kind == "x17":    return (17 * k) % R
    if kind == "golden": return np.floor(((k * 0.6180339887) % 1.0) * R).astype(np.int64)

def run(kind, s, seed):
    rng = np.random.default_rng(seed)
    cache = m.CacheCfg(n_keys=N, zipf_s=s, ttl=R, fetch_latency=Lf, regime="staggered")
    _, cdf = m._popularity(cache)
    exp = (1 + phases(kind)).astype(np.int64)
    ready = np.full(N, -1, dtype=np.int64)
    total = T + WARM
    n_t = rng.poisson(np.full(total, LAM))
    L2 = np.zeros(total, dtype=np.int64)
    for t in range(total):
        done = np.flatnonzero(ready == t)
        if done.size:
            exp[done] = t + R; ready[done] = -1
        n = int(n_t[t])
        if n == 0: continue
        keys = np.searchsorted(cdf, rng.random(n))
        uk, c = np.unique(keys, return_counts=True)
        expired = t >= exp[uk]; inflight = ready[uk] >= 0; need = expired & ~inflight
        L2[t] = int(c[need].sum() + c[expired & inflight].sum())
        if need.any(): ready[uk[need]] = t + Lf
    _, _, peak = m.pooler(L2, CAP)
    return float(L2[WARM:].astype(float).var(ddof=1)), int(peak)

def paper(regime, s, seed):
    res = m.simulate(m.Workload("stable"), m.CacheCfg(n_keys=N, zipf_s=s, regime=regime), m.PoolerCfg(CAP), T, seed=seed)
    return float(res["L2"].astype(float).var(ddof=1)), int(res["backlog_max"])
# main: for s in (0.8, 1.0, 1.2, 1.5, 2.0): compare paper('staggered'), run('rr') [must equal it], run('x17') vs paper('jitter')
```

**Output** (exit 0):

```
rr     keys per phase: min 25 max 25
x17    keys per phase: min 25 max 25
golden keys per phase: min 24 max 26
N=1000, T=51200, seeds=(101, 102, 103, 104, 105); per-seed ratios vs the paper's jitter run, mean [min, max]
s=0.8 staggered(paper) var     80.4 (jitter     73.2)  var/jitter 1.099 [1.063, 1.129]  peak-backlog/jitter 0.15  reimpl==paper: True
s=0.8 x17              var     69.2 (jitter     73.2)  var/jitter 0.946 [0.917, 0.970]  peak-backlog/jitter 0.09
s=1.0 staggered(paper) var    187.7 (jitter    152.5)  var/jitter 1.231 [1.207, 1.271]  peak-backlog/jitter 0.31  reimpl==paper: True
s=1.0 x17              var    135.8 (jitter    152.5)  var/jitter 0.891 [0.871, 0.924]  peak-backlog/jitter 0.20
s=1.2 staggered(paper) var    426.2 (jitter    330.8)  var/jitter 1.289 [1.264, 1.299]  peak-backlog/jitter 0.58  reimpl==paper: True
s=1.2 x17              var    295.4 (jitter    330.8)  var/jitter 0.893 [0.869, 0.919]  peak-backlog/jitter 0.37
s=1.5 staggered(paper) var    995.9 (jitter    780.6)  var/jitter 1.276 [1.260, 1.292]  peak-backlog/jitter 0.95  reimpl==paper: True
s=1.5 x17              var    715.9 (jitter    780.6)  var/jitter 0.917 [0.894, 0.951]  peak-backlog/jitter 0.69
s=2.0 staggered(paper) var   2016.3 (jitter   1652.0)  var/jitter 1.221 [1.211, 1.226]  peak-backlog/jitter 1.02  reimpl==paper: True
s=2.0 x17              var   1568.3 (jitter   1652.0)  var/jitter 0.949 [0.939, 0.956]  peak-backlog/jitter 0.83
```

**Reading.**
- `reimpl==paper: True` means the re-implementation of rank-RR reproduces the paper's `staggered` variance exactly, so the only change in the ×17 row is the rank→phase mapping.
- The paper's numbers are reproduced: 187.7 / 152.5 / 1.23, and the 10%–29% range.
- ×17 has lower variance **and** a lower peak backlog than jitter at every skew, in all 25 seed-cells.

### A.2 `stagger_probe3.py`: golden-ratio stagger at the paper's settings

The settings and RNG use are the same as in A.1, with `phase = floor(frac(0.6180339887·k)·40)` (24–26 keys per phase). One difference: this probe's peak backlog was computed over the analysed span only, not the whole run, so its backlog column is not strictly comparable. The variance ratios are unaffected.

```
s=0.8 staggered var     80.4 (jitter     73.2)  var/jitter 1.099 [1.063, 1.129]  peak-backlog/jitter 0.15
s=0.8 golden    var     69.6 (jitter     73.2)  var/jitter 0.950 [0.936, 0.968]  peak-backlog/jitter 0.09
s=1.0 staggered var    187.7 (jitter    152.5)  var/jitter 1.231 [1.207, 1.271]  peak-backlog/jitter 0.31
s=1.0 golden    var    134.0 (jitter    152.5)  var/jitter 0.879 [0.855, 0.898]  peak-backlog/jitter 0.20
s=1.5 staggered var    995.9 (jitter    780.6)  var/jitter 1.276 [1.260, 1.292]  peak-backlog/jitter 0.95
s=1.5 golden    var    704.7 (jitter    780.6)  var/jitter 0.903 [0.889, 0.918]  peak-backlog/jitter 0.69
s=2.0 staggered var   2016.3 (jitter   1652.0)  var/jitter 1.221 [1.211, 1.226]  peak-backlog/jitter 1.02
s=2.0 golden    var   1567.8 (jitter   1652.0)  var/jitter 0.949 [0.938, 0.955]  peak-backlog/jitter 0.83
```

### A.3 `stagger_probe.py`: which ingredient matters? (T = 12,800, seeds 101–103; short runs, indicative only)

```
--- N=1000, s=1.0
jitter (paper)                           var/tick    151.7  var/jitter 1.00  peak backlog    134
staggered (paper: RR init, fixed TTL)    var/tick    181.3  var/jitter 1.20  peak backlog    152
random init, fixed TTL                   var/tick    140.0  var/jitter 0.92  peak backlog    100
balanced init, fixed TTL                 var/tick    182.8  var/jitter 1.21  peak backlog    156
staggered init + jitter                  var/tick    150.8  var/jitter 0.99  peak backlog    123
slot (phase kept every refill)           var/tick    179.2  var/jitter 1.18  peak backlog    155
identical (paper)                        var/tick    582.0  var/jitter 3.84  peak backlog    260
--- N=1000, s=1.5
jitter 1.00 | staggered 1.26 | random-init 0.93 | balanced 1.26 | staggered+jitter 0.99 | slot 1.29 | identical 2.93
```

**Reading.** Initialising phases randomly *once* and then keeping a fixed TTL already beats per-refill jitter (0.92–0.93). The greedy "balance by popularity mass" assignment fills phases in rank order and has the same defect as RR (1.21–1.26). The penalty follows the rank→phase adjacency, not determinism.

### A.4 Same-seed real-stack runs are not paired

`testbed/runs/A/<cell>/summary.json` → `n_requests`, and `meta.json` → `t_start`:

```
identical_stable_s1  n_requests=22278  t_start=1791722692.68
jitter_stable_s1     n_requests=22474  t_start=1791722844.12
coalesce_stable_s1   n_requests=22425  t_start=1791664158.67   (≈16 h earlier: sandbox run)
identical_stable_s2  n_requests=22139  t_start=1791722995.58
jitter_stable_s2     n_requests=22672  t_start=1791723146.98
coalesce_stable_s2   n_requests=22139  t_start=1791723298.47
```

These can be reproduced with:

```bash
python -I -c "import json,pathlib;[print(d.name,json.loads((d/'summary.json').read_text())['n_requests'],json.loads((d/'meta.json').read_text()).get('t_start')) for d in sorted(pathlib.Path('testbed/runs/A').iterdir()) if (d/'summary.json').exists()]"
```

**Reading.** Identical and coalesce, whose policies make no RNG draws in worker threads, share an arrival stream for seed 2. Jitter draws a TTL from the shared generator in each fetch (`tb.py:177`), so its arrivals differ.

### A.5 Test and build run

- `python run_tests.py`: 214 checks, exit 0, ≈ 97.6 s (validation PASS 141 / FAIL 0 / INFO 25).
- `python -I experiments/check_paper.py`: "macros used from numbers.tex: 72; cite keys: 23 / OK".
- The LaTeX was not built (no pdflatex).
