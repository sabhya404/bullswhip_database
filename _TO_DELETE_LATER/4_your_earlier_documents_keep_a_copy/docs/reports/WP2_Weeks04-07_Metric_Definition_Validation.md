# Weeks 4–7 Work Package: Metric Definition and Validation Plan

Variance amplification in layered database systems · scope: M1 order batching (primary), M2 retry amplification (secondary) · prepared 8 October 2026

## 1. What Weeks 4–7 require

Section 9 of the synopsis gives Weeks 4–7 one milestone and one deliverable, and the simulation milestone starts overlapping in Week 6:

- Weeks 4–7: amplification metric defined formally (variance ratio and mean-normalised dispersion ratio) → deliverable ‘Metric definition + validation plan’.
- Weeks 6–11 (starts in Week 6): simulation built and validated on controlled data (toy SQLite, then refined) → ‘Working simulation + verified metric’.

This package delivers the metric definition (Sections 3–4), the properties I derived and tested (Section 5), estimation and decision rules (Section 6), a measurement spec for the real stack (Section 7), the validation plan with results (Section 8), the decisions I fixed (Section 9) and a week-by-week close-out (Section 10). The code behind every result is attached in the chat: ampmetric.py (metric library and SQLite path), ampsim.py (simulators) and validate.py (the validation plan as an executable suite).

## 2. Bottom line

- **Metric suite.** Seven quantities per layer pair: mean gain G, raw amplification ratio A (the synopsis’s variance ratio), squared coefficient of variation D (the synopsis’s D(i)), mean-normalised dispersion ratio R = D(i)/D(i−1), Fano factor F, fan-out-adjusted ratio R̃, and mechanism lift (mechanism on versus off). Section 4 defines them.
- **Everything is a curve over the window Δ, not a single number.** Ordering mechanisms amplify at their decision period and conserve variance at long windows: for the tested ordering policy A is 2.12 at Δ = 1 and 1.01 at Δ = 500. A single-window number would hide or invent amplification.
- **Fan-out is separated exactly.** Under independent random fan-out the expected ratio is R = 1 + c²\_F/F(i−1), where c²\_F is the squared coefficient of variation of the per-request fan-out. R̃ divides that out. Thinning a Poisson stream with a 30% pass-through rate raises raw R to 3.33 while R̃ = 1.00; a decision rule built on raw R flagged amplification in 100% of null runs, one built on R̃ in 3–5%.
- **A correction to the Weeks 1–4 note: a queue is not neutral.** The queueing linking equation describes inter-departure times, not counts per window. By simulation, long-window departure counts keep the arrival Fano factor, but at intermediate windows a single server smooths (M/D/1 at utilisation 0.9: Fano 0.10 at Δ = 1) or amplifies (M/H₂/1 at 0.9: peak 3.16 against an arrival value of 1). So the null for every layer is a mechanism-off control run, not an analytic formula. I have corrected Sections 2, 3.2 and 8 of that document.
- **Validation.** 141 gated checks pass and none fail, plus 25 informational readings. Exact closed-form checks agree within 1%. The 95% bootstrap interval covers the true value 91% of the time (150 repetitions), slightly optimistic, so borderline calls should stay ‘indeterminate’. False-positive rates on null pipelines are 0–5%.
- **Two new closed forms for the project.** M1: per-tick refill variance for identical, random and staggered expiry (P6). M2: mean retry amplification (1 − f^(a^r))/(1 − f), which reproduces the 243× worst case in the AWS article and shows the gain stays near 2× until the failure probability f passes about 0.9 (P7).

## 3. Setting and notation

Layers are i = 0 … K. For the planned stack (application pool, Redis cache, connection pooler, PostgreSQL) I propose the layer map below. W(i) counts requests arriving at layer i (its offered load), so W(i) is what layer i−1 emitted.

| i | Layer | Counted event | Source |
| --- | --- | --- | --- |
| 0 | Clients | Logical user requests | Load-generator log |
| 1 | Cache (Redis) | Lookups arriving at the cache | Application log or Redis counters |
| 2 | Pooler (PgBouncer or HikariCP) | Backend requests leaving the cache: misses plus refills | Application log or pooler statistics |
| 3 | PostgreSQL | Statements or transactions arriving at the database | Database counters |

Time is cut into ticks; for a window of Δ ticks, W(i; Δ) is the event count in non-overlapping windows. Write μ(i) and σ²(i) for its mean and sample variance (n−1 denominator) after warm-up. Δ is measured in ticks and omitted from the notation below.

## 4. The metric suite

| Symbol | Name | Definition | Reads as |
| --- | --- | --- | --- |
| G(i) | Mean gain | μ(i)/μ(i−1) | Fan-out, duplicate work, retries. Same at every Δ in steady state |
| A(i) | Raw amplification ratio | σ²(i)/σ²(i−1) | The synopsis’s A(i) and the Lee/Chen variance ratio. Inflated by pure scaling: deterministic fan-out f gives A = f² |
| D(i) | Squared coefficient of variation | σ²(i)/μ(i)² | The synopsis’s D(i); it is a squared CV, not a variance ratio |
| R(i) | Mean-normalised dispersion ratio | D(i)/D(i−1) = A(i)/G(i)² | Fan-out-invariant: deterministic fan-out gives R = 1 |
| F(i) | Fano factor | σ²(i)/μ(i) | Index of dispersion for counts, equal to 1 for Poisson; D(i) = F(i)/μ(i) |
| R̃(i) | Fan-out-adjusted ratio | R(i) / (1 + c²\_F/F(i−1)) | R divided by what independent random fan-out alone produces; R̃ > 1 is amplification beyond fan-out |
| Lift | Mechanism lift | R̃(on)/R̃(off), or A(on)/A(off) | Effect of switching a mechanism or mitigation on, same workload and Δ |

Cumulative versions telescope: A(0→i) is the product of the A(j), and R(0→i) the product of the R(j). Reporting rules:

- Every quantity is reported over a ladder of windows Δ = 1, 2, 4, … up to the largest Δ that still leaves about 200 windows, with 95% intervals (Section 6).
- Summary scalars per layer: the peak of R̃ over Δ and the window where it occurs, the set of windows where the interval lies wholly above 1, and the long-window closure value (R̃ at the largest Δ).
- Periodic workloads are reported twice, raw and after removing the known periodic profile (deseasonalised), because the deterministic swing otherwise dominates the variance.
- c²\_F is measured per request from request-id traces. For a cache with pass-through (miss) probability m treated as independent thinning, c²\_F = (1−m)/m.

## 5. Derived properties, each verified in Section 8

**P1 Invariances.** R is unchanged by deterministic scaling and by pure delay; A scales by f². Cumulative A and R are products of layer values.

**P2 The fan-out null.** Suppose each upstream request independently produces a random number of downstream requests with mean f and squared CV c²\_F. Then μ(i) = f·μ(i−1) and σ²(i) = μ(i−1)·σ²\_F + f²·σ²(i−1), so D(i) = D(i−1) + c²\_F/μ(i−1), and therefore R(i) = 1 + c²\_F/F(i−1). With a Poisson upstream (F = 1) and a cache passing a fraction m through, R = 1/m although nothing was amplified; R̃ = 1. The assumption is that per-request fan-out is independent of the upstream count. Check it by correlating per-request fan-out with the window count, and report R and R̃ side by side when it fails.

**P3 Relation to the literature.** A is the Lee–Chen variance ratio and R its coefficient-of-variation analogue. For lossless layers G = 1 and A = R. Single-stage closed forms at the decision period: Lee Theorem 1 for AR(1) demand, Chen’s bound 1 + 2L/p + 2L²/p² (equality at zero safety stock) and Lee Theorem 3 for batching.

**P4 Scale dependence.** Ordering policies telescope: window sums of orders differ from window sums of demand only by boundary terms, so A(Δ) → 1 as Δ grows. In the tested policy (L = 2, p = 5), A = 2.12, 2.12, 1.27, 1.05 and 1.01 at Δ = 1, 5, 25, 125 and 500. Bullwhip is a statement about windows near the decision period, which is why the metric is a curve.

**P5 Multi-stage ordering chains.** With i.i.d. demand and zero safety stock, the ratio for K stages equals the squared norm of the convolved stage filters (my derivation, checked by simulation). If the stages use different forecast windows p, it equals the product of the single-stage bounds exactly; if two stages share p, it is larger (L = 2 and 3 with p = 5 and 5: 7.27 against a product of 6.19).

**P6 M1 closed forms.** For N keys each refilled once per cycle of R ticks, with k = N mod R, per-tick refill counts have mean N/R and variance N²(R−1)/R² (identical TTLs), N(R−1)/R² (each key picks a fresh random tick every cycle) or k(R−k)/R² (deterministic even staggering). The Fano factors are N(R−1)/R, (R−1)/R and k(R−k)/(NR). Worked example, N = 23 and R = 5: 18.4, 0.80 and 0.052. The same three regimes give the Lee Theorem 3 variances for batched orders.

**P7 M2 closed form.** If r layers each retry immediately up to a times and the bottom resource fails each attempt independently with probability f, the nested caps telescope into one cap of a^r attempts, and the mean number of attempts reaching the bottom is (1 − f^(a^r))/(1 − f). For a = 3 and r = 5: 2.0 at f = 0.5, 10 at f = 0.9, 91 at f = 0.99 and 243 as f → 1. Amplification is gentle until failure is nearly certain, and f itself rises with load, which is the feedback loop behind metastable failures. The assumptions are immediate retries and independent failures; backoff and load-dependent f belong to the simulation.

**P8 What a queue does.** (a) The linking equation c²\_d ≈ ρ²c²\_s + (1−ρ²)c²\_a predicts the SCV of inter-departure times (within 1% for Poisson arrivals). (b) Departure counts over long windows keep the arrival Fano factor, by flow conservation. (c) At shorter windows the server reshapes variability. Departure Fano factors at Δ = 1, 3, 10, 30, 100, 300, 1000 and 3000 service times, for Poisson arrivals at ρ = 0.9: deterministic service 0.10, 0.16, 0.28, 0.44, 0.67, 0.85, 0.97, 0.99; hyperexponential service with SCV 4: 1.47, 2.11, 2.93, 3.16, 2.89, 2.35, 1.63, 1.23.

## 6. Estimation, uncertainty and decision rules

- **Estimator.** Sample variance on non-overlapping windows after warm-up; both layers use the same windows from the same run.
- **Confidence intervals.** Paired circular moving-block bootstrap: the same resampled window indices for both layers, block length twice the integrated autocorrelation time of the slower series, 500 resamples, percentile 95% interval. A plain bootstrap would understate uncertainty because window counts are autocorrelated. Even this version covered 91% in testing, so treat intervals as slightly optimistic.
- **Decision rule.** A layer amplifies at Δ if the interval for R̃ lies wholly above 1 + ε, smooths if wholly below 1 − ε, and is indeterminate otherwise. Proposed ε = 0.05.
- **Precision.** For the thinning null pipeline, the median 95% half-width of R̃ is 0.12 with 500 windows, 0.060 with 2,000 and 0.030 with 8,000, falling as 1/√windows. Resolving ε = 0.05 needs about 2,500 windows at the longest reported Δ.
- **Mechanism lift and H4.** Lift uses two independent runs with the same workload seed, mechanism on and off, and an independent bootstrap for each. Proposed H4 rule: a mitigation beats the default if the upper end of the lift interval (mitigation over default) is below 0.80 at the window where the default’s R̃ peaks, in at least two of the three workload types.
- **Replication.** At least three independent seeds per cell; call a cell amplifying only if every seed agrees with the pooled decision.
- **Stationarity check.** Split each run in halves; the metrics should agree within their intervals, otherwise lengthen the warm-up.

## 7. Measuring the real stack

Principle: count events by timestamp at the arrival side and bin offline. Reading counters at a polling interval close to a batch period aliases the very effect being measured. Use one clock or synchronised clocks and record offsets.

| Layer | Preferred source | Fallback |
| --- | --- | --- |
| Clients | Load-generator log with a timestamp and request id per logical request | None needed |
| Cache | Application-side lookup log | Redis INFO stats (keyspace hits plus misses), counter deltas per tick |
| Pooler | Application-side log of backend requests (misses, refills) | PgBouncer SHOW STATS (query and transaction counts), deltas per tick |
| PostgreSQL | Statement log or pg\_stat\_statements call counts | pg\_stat\_database transaction counts, deltas per tick |

Confirm the exact counter names against the versions you install; I have not checked them against your versions.

- **Fan-out and retries.** Tag every downstream call with the logical request id and an attempt number. Then c²\_F is the SCV of calls per request, and G for M2 is attempts per logical request per layer.
- **Workloads.** Stable: constant-rate Poisson. Random: Poisson with an AR(1)-modulated rate (ampsim.cox\_poisson). Periodic: sinusoidal rate (ampsim.periodic\_poisson). Use the same seeds for mechanism-on and mechanism-off runs.
- **Controls.** Every cell has a mechanism-off control: identical TTLs versus jittered or staggered TTLs for M1; retries disabled versus enabled for M2. The lift against the control, not an analytic formula, is the evidence for a mechanism.
- **Tick choice.** Choose the tick so the shortest mechanism period (TTL spread, flush interval, retry base delay) spans at least 10 ticks. If the sparsest layer then averages under one event per tick, rely on F and R̃, which stay valid, and treat raw A with care.

## 8. Validation plan and results

Run `python validate.py` (about 25 seconds). Pass rules were fixed in the code before running. ‘Gated’ means a failure fails the suite; ‘info’ means reported only. Final run: 141 gated checks passed, 0 failed, 25 informational.

| ID | What is checked | Pass rule | Result |
| --- | --- | --- | --- |
| V1 | Invariances: scale, telescoping, delay; Poisson Fano flat across Δ; deseasonalising; SQL equals numpy | Exact to 1e-9, or within 1–4% where sampled | 11/11 pass; SQL and numpy agree to 2e-14; raw periodic Fano 3.5, deseasonalised 1.004 |
| V2 | Lee Theorem 1 variance ratio, 9 cases (ρ 0.3–0.9, v 0–3) | Within 3% | 9/9; worst 0.23% |
| V3 | Chen bound (9 cases); multi-stage filter-norm formula; product-bound inequality | Within 1.5–3% | 15/15; worst 0.08% |
| V4 | Lee Theorem 3 variances in three regimes; mean orders; ordering of regimes | Within 3% | 7/7; worst 0.06% |
| V5 | M1 refill variance and Fano factor, 3 sizes × 3 regimes | Within 2% | 16/16; worst 0.36% |
| V6 | Fan-out null R = 1 + c²\_F/F and R̃ = 1; 4 fan-out types × 2 upstreams × 2 windows | Within 3% | 32/32; worst 0.31% |
| V7 | Queue: interval SCV vs linking equation (a); long-window Fano equals arrival value (b); smoothing and amplification at intermediate windows (c); Fano profiles (d, info) | 6% (Poisson arrivals) or 25% (Erlang arrivals); 12%; thresholds 0.2 and 2 | 27/27 gated; worst Poisson-arrival error under 1%, Erlang-arrival error up to 19% (the formula is an approximation there) |
| V7e | Ordering policy: A equals Chen bound at Δ = 1 and falls to about 1 at Δ = 500 | 2%; 10% | 2.121 vs 2.12; 1.012 |
| V8 | Bootstrap coverage of a known A (150 repetitions); power | Coverage ≥ 0.90; power ≥ 0.90 | Coverage 0.91; power 1.00 |
| V9 | False-positive rate on null pipelines: ×3 deterministic fan-out, 5-tick delay, 30% thinning, Poisson fan-out | ≤ 10% | 0%, 0%, 5%, 3%; raw R on the two random-fan-out pipelines: 100% (info) |
| V10 | Mechanism lift between two Chen policies | Within 4%; interval covers truth and excludes 1 | 5.97 vs 5.92; covered |
| V11 | M2 retry closed form against an explicit nested-retry simulation, 12 cases plus the 243× limit | Within 3% | 13/13; worst 0.33% |

What the suite does not yet cover: the layered simulator itself (Weeks 6–11), real-stack counters, and non-independent fan-out. The batching tests (V4) use the per-tick formulation at Δ = 1 period; the long-window behaviour of batching is covered by the refill process (V5) and the ordering-closure test (V7e).

## 9. Decisions fixed in this package (confirm or change)

1. **Window ladder:** Δ = 1, 2, 4, … up to the largest value leaving about 200 windows; tick chosen so the shortest mechanism period spans at least 10 ticks.
2. **Reported outputs:** curves of F, A, R, R̃ and lift over Δ, plus peak, band and closure scalars.
3. **Practical-significance margin:** ε = 0.05 on R̃.
4. **Intervals:** 95% paired circular block bootstrap, block length twice the integrated autocorrelation time, 500 resamples.
5. **Sample size:** about 2,500 windows at the longest reported Δ.
6. **Replication:** at least three seeds per cell; all must agree.
7. **Seasonality:** periodic workloads reported raw and deseasonalised.
8. **Controls:** a mechanism-off control for every cell; the lift is the evidence.
9. **H1 tolerance:** keep 5% for the layered simulation (the isolated formulas already agree within 1%, and queueing noise is added there).
10. **H4 margin:** at least 20% lower R̃ than the default heuristic (lift interval upper end below 0.80), in at least two of three workloads. This is a proposal; fix it now, before real-stack data exist.

## 10. Week-by-week close-out

| Week | Task | Status |
| --- | --- | --- |
| 4 | Fix definitions, layer map and window ladder (Sections 3–4); implement the library | Done in this package |
| 5 | Derive and test closed forms: fan-out null, refill process, retry gain; wire the SQLite path | Done in this package |
| 6 | Validate the estimator (coverage, false positives, lift); freeze the metric as v1.0; start the layered simulator | Estimator validation done; freeze needs your confirmation of Section 9; simulator starts |
| 7 | Dry-run generator → layers → SQLite → SQL metrics → curves on the toy layered model; sign off the deliverable | Pipeline pieces exist; the toy layered model is yours to build next |

What remains for you: run validate.py on your own machine and keep the output; read Sections 5 and 8 until you can derive P2, P4 and P7 on a whiteboard (a viva will ask); confirm or change Section 9; then build the layered model (generator, cache with TTL regimes, retry layers) on top of ampsim.py.

For the Week 6–7 SQLite path, per-tick counts go into one table and the metric is computed with SQL, as in synopsis §6.3:

```
CREATE TABLE workload(run_id TEXT, layer INTEGER, tick INTEGER, cnt REAL,
                      PRIMARY KEY (run_id, layer, tick)) WITHOUT ROWID;

SELECT layer, COUNT(*) AS n, AVG(c) AS mu, AVG(c*c) AS m2
FROM (SELECT layer, tick / :delta AS w, SUM(cnt) AS c
      FROM workload WHERE run_id = :run AND tick < :limit
      GROUP BY layer, w)
GROUP BY layer ORDER BY layer;
```

Sample variance is (m2 − mu²)·n/(n−1); G, A and R follow from consecutive layers (ampmetric.sql\_chain\_metrics does this and matches numpy to 2e-14).

## 11. Correction to the Weeks 1–4 note

That note treated the queueing linking equation as a null model for counts per window and said a queue can only raise variability if its service times are more variable than its arrivals. Both statements were too loose. The equation describes inter-departure-time SCV. For counts, a stable queue preserves the arrival Fano factor at long windows and reshapes it at shorter ones, smoothing under regular service and amplifying under variable service (Section 5, P8). The consequences, now fixed in that document: Section 2 (last bullet), Section 3.2 and Section 8 (item 5) say that the baseline is a mechanism-off control run plus the flow-conservation check at long windows, with the linking equation kept only as an interval-SCV sanity check. The paste-ready text in its Section 6 is unaffected.

## 12. Using the code

- ampmetric.py: windowing, deseasonalising, G/A/D/R/F/R̃, paired block bootstrap, lift, closed forms (Lee, Chen, refill, retry, fan-out null, linking equation) and the SQLite path.
- ampsim.py: AR(1) demand, Lee and Chen ordering policies, batching, refill regimes, fan-out, overdispersed and periodic workloads, single-server queue, nested retries.
- validate.py: `python validate.py` runs everything and writes validation\_results.md and .json; `--quick` runs a smaller smoke test. Requires numpy and scipy.

Typical analysis of a pair of per-tick series:

```
import ampmetric as am
rows = am.analyze_pair(up_ticks, dn_ticks, deltas=[1, 2, 4, 8, 16, 32], cF2=cF2, period=None)
for r in rows:
    print(r['delta'], r['R'], r['Rt'], r['Rt_lo'], r['Rt_hi'], am.classify(r['Rt_lo'], r['Rt_hi'], eps=0.05))
```

## 13. References used here

&#91;1\] H. L. Lee, V. Padmanabhan and S. Whang, ‘Information distortion in a supply chain: The bullwhip effect,’ Management Science, vol. 43, no. 4, pp. 546–558, 1997.

&#91;2\] F. Chen, Z. Drezner, J. K. Ryan and D. Simchi-Levi, ‘Quantifying the bullwhip effect in a simple supply chain,’ Management Science, vol. 46, no. 3, pp. 436–443, 2000.

&#91;6\] W. Whitt, ‘The Queueing Network Analyzer,’ Bell System Technical Journal, vol. 62, no. 9, 1983.

&#91;9\] M. Brooker, ‘Timeouts, retries, and backoff with jitter,’ Amazon Builders’ Library.

&#91;16\] X. Wang and S. M. Disney, ‘The bullwhip effect: Progress, trends and directions,’ European Journal of Operational Research, 2016.

Numbering follows the Weeks 1–4 note. The derivations in P2, P5, P6, P7 and P8(c) are mine, checked by simulation in this package, not taken from a source.
