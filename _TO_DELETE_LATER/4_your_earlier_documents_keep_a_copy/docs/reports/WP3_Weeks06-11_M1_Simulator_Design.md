# M1 Layered Simulator: Design, Self-Check and First Results

Weeks 6–11, step 1 · mechanism M1 (order batching ↔ synchronised cache expiry) · prepared 8 October 2026

## 1. What this delivers

A working layered simulation of M1 (clients → cache → pooler → database), a 40-check self-test against the closed forms from the Weeks 4–7 document, and a first experiment matrix: 108 on-demand runs and 18 scheduled-refresh runs, analysed with the metric suite. Per-tick counts go into SQLite and the metric is computed with SQL, as synopsis §6.3 asks. The files are attached in the chat: m1sim.py (simulator), m1\_selfcheck.py, run\_m1\_matrix.py, m1\_results.md, m1\_selfcheck.md, m1\_curves.png and m1\_demo.sqlite.

Not done yet: M2 (retry layers), parameter sweeps, deploy or flush events, and the real testbed (Week 9). Section 8 lists them in order.

## 2. Bottom line

- **The simulator reproduces closed form P6 exactly in scheduled refresh.** Fano factor of refills at one tick, N = 1013 keys, cycle 40: identical expiry 987.69 (formula 987.68), random phases 0.974 (0.975), staggered 0.009 (0.009).
- **Request coalescing is the strongest mitigation by far.** With Zipf-skewed key popularity it cuts mean backend load 38% (gain 0.101 → 0.063) and backend variance to 8% of the jittered-TTL value; the backend stream then looks Poisson (R̃ = 1.02).
- **Balanced (staggered) expiry beats random jitter only under scheduled refresh.** With on-demand refetching it does not: against jitter its R̃ lift is 1.77 with Zipf popularity (worse) and 0.98 with uniform popularity (indistinguishable). Two reasons: a demand-driven refetch re-randomises phases every cycle, and unequal key loads break the equal-order-size assumption behind Lee Theorem 3.
- **A metric finding that changes the H4 rule.** When lookups are strongly overdispersed (random workload, uniform keys), coalescing halves backend variance (ratio 0.53) yet its R̃ lift is 1.14, because it also lowers the independent-thinning baseline that R̃ divides by. The H4 rule should require improvement on R̃ and on absolute backend variance.
- **Staggering still helps the queue.** With Zipf popularity it has higher variance than jitter but a peak pooler backlog of 160 against 507. Variance alone misses that, so peak backlog should be reported beside R̃.

## 3. The model

| Layer | Counted per tick | Behaviour |
| --- | --- | --- |
| 0 Clients | Logical requests | Stable (constant Poisson), random (AR(1)-modulated rate) or periodic (sinusoidal) workload |
| 1 Cache | Lookups | One key per request, drawn from a Zipf or uniform popularity law |
| 2 Pooler | Backend requests | Misses, duplicates and refills arriving at the pooler |
| 3 Database | Statements released | FIFO queue with a cap of 40 statements per tick |

Two cache modes:

- **Scheduled refresh.** Each key is refilled once per cycle R in the background. Regimes: identical (all keys together), random (a fresh uniform tick every cycle) and staggered (even phases). This is exactly the process of closed form P6.
- **On demand.** A key expires after its TTL; the first request that finds it expired starts a fetch lasting 2 ticks. Requests arriving meanwhile each issue their own backend request (a stampede) or, with coalescing, wait on the first. Regimes: identical TTL, jitter (R ± 4 drawn fresh at every refill) and staggered (even initial phases, assigned round-robin by popularity rank). XFetch adds probabilistic early refresh.

Defaults: 1,000 keys, TTL 40 ticks, 300 requests per tick, pooler capacity 40, 51,200 analysed ticks after a 400-tick warm-up, seeds 101–103. Layer pairs follow the metric document: cache (lookups → backend requests, with c²\_F = (1−m)/m for independent thinning), pooler (pass-through) and the whole chain.

## 4. Self-check: 40 of 40 pass

| Group | What is checked | Result |
| --- | --- | --- |
| S1 (13) | Scheduled refresh: mean and variance against P6 for three regimes and two key counts; ordering identical > random > staggered | All within 3% (variances within 0.3%) |
| S2 (6) | Pooler with capacity 20 behind a burst of 100 every 10 ticks releases 20,20,20,20,20,0,0,0,0,0; amplification 100/900; conservation; zero long-window variance | Exact |
| S3 (6) | On-demand mean backend load against the renewal-reward formula, 3 regimes × coalescing on and off | Within 0.1% (limit 2%) |
| S4 (7) | SQL equals numpy to 1e-9; telescoping; R̃ identity; flow conservation; determinism by seed | Exact |
| S5 (8) | Direction checks on two seeds: coalescing lowers mean load and variance; identical TTLs raise variance over jitter; XFetch lowers variance | All hold |

The renewal formula in S3 is derived here: per key, the expected cycle is R + L\_f + e^(−λ)/(1 − e^(−λ)) ticks, with one backend request per cycle when coalescing and λ/(1 − e^(−λ)) + (L\_f − 1)λ without.

## 5. Results

### 5.1 Scheduled refresh (closed form P6)

| Keys | Regime | Fano of refills, simulated | Fano, P6 | Fano of statements released | Peak backlog |
| --- | --- | --- | --- | --- | --- |
| 1000 | Identical | 975.02 | 975.00 | 15.0 | 960 |
| 1000 | Random | 0.974 | 0.975 | 0.97 | 7 |
| 1000 | Staggered | 0.000 | 0.000 | 0.00 | 0 |
| 1013 | Identical | 987.69 | 987.68 | 14.3 | 973 |
| 1013 | Random | 0.974 | 0.975 | 0.97 | 10 |
| 1013 | Staggered | 0.009 | 0.009 | 0.009 | 0 |

The pooler smooths the identical-expiry burst (975 → 15, amplification 0.015) and leaves the other two untouched. Staggering with a key count divisible by the cycle gives zero variance, which is Lee’s ‘perfect balance’ case.

### 5.2 On-demand cache, stable workload

Each cell shows Zipf / uniform popularity. R̃ is the cache-layer ratio at its peak window (window in ticks in brackets); backlog is the pooler’s peak queue.

| Policy | Backend gain G | Backend variance per tick | Peak R̃ (window) | Peak backlog |
| --- | --- | --- | --- | --- |
| Identical TTL | 0.101 / 0.108 | 462 / 42.5 | 29.95 (4) / 1.78 (8) | 652 / 973 |
| Jitter | 0.101 / 0.108 | 152 / 41.3 | 7.55 (4) / 1.57 (4) | 507 / 799 |
| Staggered | 0.101 / 0.108 | 187 / 41.0 | 16.82 (8) / 1.52 (4) | 160 / 35 |
| Identical + coalescing | 0.063 / 0.074 | 19.2 / 22.5 | 1.02 (1) / 1.06 (8) | 229 / 589 |
| Identical + XFetch | 0.077 / 0.103 | 25.8 / 37.0 | 1.22 (4) / 1.41 (4) | 211 / 696 |
| Staggered + coalescing | 0.063 / 0.074 | 18.4 / 21.8 | 0.98 (1) / 0.98 (1) | 2 / 4 |

Figure m1\_curves.png shows the full window curves. At long windows (128 ticks and above) every policy returns to R̃ near or below 1, which is the closure behaviour the metric document predicts. The random and periodic workloads give the same ordering of policies with Zipf popularity; the full tables are in m1\_results.md.

### 5.3 Lifts that matter for H4 (stable workload, window where the denominator peaks)

| Comparison | Popularity | R̃ lift (95% interval, seed 1) | Absolute backend variance ratio (3 seeds) |
| --- | --- | --- | --- |
| Staggered / jitter | Zipf | 1.77 \[1.71, 1.85\] | 1.76 to 1.89 |
| Staggered / jitter | Uniform | 0.98 \[0.94, 1.02\] | 0.94 to 1.00 |
| Identical + coalescing / jitter | Zipf | 0.13 \[0.12, 0.13\] | 0.08 |
| Identical + coalescing / jitter | Uniform | 0.67 \[0.64, 0.71\] | 0.44 to 0.47 |
| Identical + coalescing / XFetch | Zipf | 0.81 \[0.78, 0.83\] | 0.64 to 0.66 |
| Staggered + coalescing / XFetch | Zipf | 0.76 \[0.73, 0.78\] | 0.61 to 0.63 |
| Identical + coalescing / jitter, random workload | Uniform | 1.14 \[1.09, 1.19\] | 0.53 to 0.54 |

The last row is the disagreement between R̃ and absolute variance described in Section 2.

## 6. What this means for the hypotheses

- **H1 (simulation matches theory):** holds. The scheduled-refresh process matches P6 within 0.2%, and the Lee and Chen formulas were already checked in the Weeks 4–7 suite.
- **H2 (identical > jitter > staggered):** holds under scheduled refresh by a factor of about 1,000. Under on-demand refetching it holds only weakly with uniform popularity and fails with Zipf popularity.
- **H3 (retries):** not tested; M2 is the next build.
- **H4 (a supply-chain mitigation beats the default by at least 20%):** coalescing (the vendor-managed-inventory analogue) meets the margin against jitter in every stable and periodic cell, and against XFetch in most. Staggering alone never meets it in on-demand mode. The one exception to the R̃ rule is the random-workload, uniform-popularity cell, which is why I propose changing the rule to: the upper end of the lift interval is below 0.80 on both R̃ and absolute backend variance, with peak backlog reported alongside.

## 7. Limits

- One parameter set (1,000 keys, TTL 40, fetch latency 2, capacity 40) and no sensitivity sweeps yet. Treat the numbers as a demonstration of the pipeline, not as general results.
- Three seeds per cell, 51,200 ticks each. Intervals come from seed 1; the bootstrap covered 91% in the Weeks 4–7 test, so read them as slightly optimistic.
- Fetch latency is constant, so there is no load-dependent feedback; that belongs to M2.
- On-demand refetching desynchronises identical TTLs over time except for hot keys, and no flush or deploy events are modelled, so the synchronised-start case is only partly represented.
- Staggered phases are assigned round-robin by popularity rank, which is not load-optimal for skewed keys.
- At the cache layer the R̃ independence assumption fails by design, because misses cluster after expiry. R̃ above 1 therefore means amplification beyond independent thinning, which is the intended reading.

## 8. Next steps

1. **M2 retry layers** on the same pipeline: load-dependent failure probability, immediate retries, backoff with jitter and retry budgets, validated against closed form P7.
2. **Scheduled refresh-ahead with phase offsets inside the on-demand cache**, with load-aware phase assignment; this is the faithful balanced-ordering mitigation.
3. **Sensitivity sweeps** over TTL, key count, load, fetch latency, pooler capacity and Zipf exponent.
4. **Deploy or flush events** to recreate synchronised starts.
5. **Testbed instrumentation** (Week 9), reusing the metric code unchanged.
6. Amend H4 as proposed in Section 6 and record it in the metric document’s decision list.

## 9. How to run

```
python m1_selfcheck.py                  # 40 checks, about 20 seconds
python run_m1_matrix.py                 # full matrix, about 7 minutes on one core
python run_m1_matrix.py --report-only   # rewrite m1_results.md from the saved results
```

Requires numpy, scipy and matplotlib, plus ampmetric.py and ampsim.py from the Weeks 4–7 package. m1\_demo.sqlite holds per-tick counts for six stable, Zipf-popularity runs (12,800 ticks, 307,200 rows) in the table workload, with run metadata in runs; the metric queries are in Section 10 of the Weeks 4–7 document.
