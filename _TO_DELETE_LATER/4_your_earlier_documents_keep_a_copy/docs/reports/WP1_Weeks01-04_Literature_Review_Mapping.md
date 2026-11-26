# Weeks 1–4 Work Package: Literature Review, Theoretical Mapping and Scope Lock

Variance amplification in layered database systems (bullwhip-effect synopsis) · prepared 8 October 2026

## 1. What Weeks 1–4 require

Section 9 of the synopsis gives Weeks 1–4 three jobs and one deliverable. This document covers all of them:

- Literature review finalized → Section 3
- Theoretical mapping of the four bullwhip causes onto database mechanisms, with the limits of the analogy stated → Section 4
- Scope locked to one or two mechanisms → Section 5
- Deliverable ‘Synopsis + mapping note’ → the mapping note is Sections 4–5; the edits the synopsis needs are in Section 3.6, with paste-ready text in Section 6

Reference key: ✔ means I read or confirmed the source in this session; ◇ means it is cited from background knowledge and should be checked in a library database before submission (Section 7).

## 2. Bottom line

- **Scope.** Lock to order batching (primary) and the rationing game, i.e. retry amplification (secondary). Treat demand-signal processing (prefetching, autoscaling) as future work and exclude price variations.
- **Why.** Batching is the only cause with a closed-form variance result (Lee et al., Theorem 3) that carries over almost verbatim to databases: synchronised cache expiry, flush windows, cron-aligned jobs. It explains two of the three failures in the problem statement (cache stampede, thundering herd); retries explain the third. I checked the key formulas numerically (Section 4.4), so the simulation in Weeks 6–11 already has known-answer tests.
- **A prediction the synopsis does not yet use.** Randomised jitter, the practitioner default, matches Lee’s ‘random ordering’ case; deterministic staggering matches the ‘balanced ordering’ case, which has provably the lowest variance. That gives the ‘supply-chain mitigation beats the default heuristic’ result in synopsis §6.5 a concrete, falsifiable form.
- **Fix before submission.** The novelty claim (queueing-network theory and metastable-failure research already cover part of the ground), the $75–100 billion and 12.5–25% figures (stronger than the source supports), and the metric definitions (time window and mean scaling are not pinned down). See 3.6.
- **Keep in mind.** A plain queue mostly passes variability through: the departure stream’s variability lies between that of its arrivals and that of its service times. Amplification beyond that baseline needs a mechanism that ties a stage’s output to forecasts, batching or feedback, and that is exactly what the project tests.

## 3. Literature review

### 3.1 Supply-chain core

**Lee, Padmanabhan and Whang (1997) \[1\] ✔.** Defines the bullwhip effect as order variance exceeding sales variance, with the distortion growing upstream. Their organising idea: a baseline inventory system (stationary demand not used for forecasting, infinite supply with fixed lead time, no fixed ordering cost, stationary price) passes demand through undistorted, and relaxing each condition in turn produces one of the four causes. Results the project can reuse:

- Theorem 1 (demand signal processing). With AR(1) demand D(t) = d + ρ·D(t−1) + u(t), 0 < ρ < 1, an order-up-to retailer with lead time v has Var(order) = Var(D) + 2ρ(1−ρ^(v+1))(1−ρ^(v+2))σ² / ((1+ρ)(1−ρ)²). Amplification is strict and grows with v; even at v = 0 the excess is 2ρσ². The proof assumes backlogging and costless returns.
- Theorem 2 (rationing game). Under proportional allocation, the equilibrium order is at least the newsvendor quantity (strictly above it under mild conditions), so orders inflate when demand is high. This is an existence result, not a variance formula.
- Theorem 3 (order batching). N retailers, review cycle R, i.i.d. demand with mean m and variance σ². Total orders have mean Nm in all three timing regimes, with variance Nσ² + m²N²(R−1) if everyone orders in the same period (correlated), Nσ² + m²N(R−1) if phases are random, and Nσ² + m²k(R−k) if phases are evenly balanced (k = N mod R). So correlated ≥ random ≥ balanced ≥ Nσ², and amplification disappears only under perfect balance (N a multiple of R).
- Theorems 4–5 (price variations). A two-state purchase price induces forward buying and Var(orders) > Var(sales).
- Counter-measures they list: sell-through data sharing, single-point replenishment (vendor-managed inventory), lead-time reduction, lower ordering cost (EDI), regular delivery appointments, everyday-low pricing, allocation by past sales rather than current orders, and forecast-flexibility contracts that cap how far a buyer may revise (their example: 30% then 15% bands).

**Chen, Drezner, Ryan and Simchi-Levi (2000) \[2\] ✔.** For an order-up-to retailer with a p-period moving-average forecast and lead time L, Var(order)/Var(demand) ≥ 1 + 2L/p + 2L²/p², tight when there is no safety-stock term. The paper extends this to multiple stages and shows that sharing customer demand information reduces the amplification but cannot remove it; without sharing, the stage-wise bounds compound. I verified the bound by simulation (Section 4.4).

**Lineage \[3–5\] ✔.** Forrester (1961) showed through industrial-dynamics case studies that a firm’s own policies generate oscillation. Sterman (1989) reproduced amplification in the Beer Distribution Game and attributed it to misperceptions of feedback. Lee et al. contrast both with a rational-optimiser explanation. Economists had a parallel puzzle: production smoothing predicts production should vary less than sales, yet data show the opposite. Per Lee et al., Caplin and Blinder showed that (s, S) policies make replenishment orders more variable than demand, and Kahn (1987) showed that positively serially correlated demand with backlogging does too. This sharpens the description of Kahn in the synopsis.

**Control-theoretic view \[17\]\[18\] ◇.** Dejonckheere et al. (2003) and Disney and Towill (2003) analyse ordering policies as linear feedback systems and measure amplification in the frequency domain. Relevance: periodic workloads are natural inputs for frequency-response analysis, and a batch period should show up as a resonance. I have not read these two in this session.

**Empirical evidence is mixed \[12\]\[13\] ✔.** Cachon, Randall and Schmidt (2007) found that US wholesale industries show bullwhip but most retail and manufacturing industries do not, and that strongly seasonal industries tend to smooth while non-seasonal ones amplify. Bray and Mendelson (2012) found that roughly two-thirds of 4,689 public US firms bullwhip. Implication: amplification is conditional, so the project should report layers that smooth as well as layers that amplify, and compare periodic against random workloads explicitly.

**Reviews and extensions \[15\]\[16\].** Wang and Disney (2016, EJOR; title ✔, details ◇) review causes, measures (variance, standard deviation or coefficient of variation) and remedies. Akkermans and Voss (2013, IJOPM; authors ◇) document a ‘service bullwhip’ in telecom service chains, which is precedent for applying the idea beyond physical goods; the drivers they identify (manual rework, delayed data) are organisational rather than algorithmic.

### 3.2 Queueing-network variability: the closest existing theory

Whitt’s Queueing Network Analyzer \[6\] ✔ (1983) describes each flow by a rate and a squared coefficient of variation (SCV), treats nodes as separate GI/G/m queues and passes the variability parameter from node to node. For a single server, the standard linking approximation is c\_d² ≈ ρ²·c\_s² + (1−ρ²)·c\_a², where ρ is utilisation, c\_s² the service-time SCV and c\_a² the arrival SCV (as in Whitt’s work and in Hopp and Spearman’s Factory Physics \[19\] ◇). Three consequences:

- Flow conservation: long-run throughput out equals throughput in, so a stable stage cannot amplify the mean.
- Departure variability sits between arrival and service variability: a stage can raise SCV only if its service times are more variable than its arrivals, and at high utilisation a regular server smooths bursts.
- Any amplification beyond what this approximation predicts must come from mechanisms it leaves out: batching, forecast-driven sizing and retry feedback. Use the linking equation as the null model in the Weeks 6–11 simulation.

This also sharpens the novelty claim. The project is not about whether variance propagates through stages (queueing theory covers that); it is about whether supply-chain ordering-policy mechanisms explain and predict the excess.

### 3.3 Database and distributed-systems side

- **Metastable failures \[7\]\[8\] ✔.** Bronson et al. (HotOS 2021) give a framework: a trigger pushes a system into a vulnerable state and a sustaining feedback loop (retries are a prominent one) keeps it overloaded after the trigger is gone. Huang et al. (OSDI 2022) studied 22 such failures from 11 organisations and report that at least 4 of 15 major AWS outages in a decade were metastable. This is the closest systems-side framework and the project must position itself against it: metastability is nonlinear bistability, whereas the Lee and Chen results are linear variance statements. The two are complementary, since variance amplification may be a precursor or trigger.
- **Retries \[9\] ✔.** Brooker’s Amazon Builders’ Library article explains that retries rescue transient and partial failures but worsen overload, that retrying at every layer multiplies traffic (five layers with three attempts each give 3^5 = 243 times the original load, the article’s own illustration), and that the practical countermeasures are capped exponential backoff, jitter, token-bucket retry budgets (in the AWS SDK since 2016) and retrying at one layer only. The Google SRE book chapter on cascading failures \[22\] ◇ covers similar ground.
- **Cache stampede and thundering herd \[10\]\[11\] ✔.** Nishtala et al. (NSDI 2013, pp. 385–398) use leases so that one client refills an expired key while others wait, preventing thundering herds and stale sets. Vattani, Chierichetti and Lowenstein (PVLDB 8(8), 886–897, 2015) give optimal probabilistic early recomputation (XFetch). These are the default heuristics the project’s mitigations will be compared against.
- **Fan-out and time scales \[20\]\[21\] ◇.** Dean and Barroso (2013) show latency tails growing with fan-out, a different phenomenon from variance amplification that should be kept out of the metric. Leland et al. (1994) popularised variance–time analysis of bursty network traffic, which supports reporting variance at several aggregation windows.

### 3.4 Closest cross-over work

Lindner et al. \[14\] ✔ (ServiceWave 2010, pp. 26–37) apply the bullwhip idea to cloud computing and VM sprawl, derive indicators and prototype monitoring. It is conceptual and about provisioning, not request-level variance bounds on database layers. Cite it and state the difference.

In the searches run for this note (one extended and several standard) I found no work applying the Lee \[1\] or Chen \[2\] results to database layers, caches, pools or retry policies. That is absence of evidence, not proof; Section 8 gives a 30-minute check to run before claiming novelty.

### 3.5 The gap, restated

Variance propagation through stages is well studied in queueing theory. Retry-, cache- and overload-driven failures are well documented and mitigated one symptom at a time. The supply-chain results give closed-form bounds on how ordering mechanisms amplify variance. What appears to be missing is the link: using those bounds to predict, per layer, when batching and retry mechanisms amplify variance beyond a queueing baseline, and to compare mitigations on one scale. Paste-ready wording is in Section 6.

### 3.6 Corrections and gaps in the current synopsis

| # | Where | Issue | Fix |
| --- | --- | --- | --- |
| 1 | §1 | ‘a decade earlier’ lacks its article and understates the age of the work (Forrester 1961, Lee et al. 1997). Several sentences also read as if dashes were lost in the PDF text (before ‘Procter & Gamble’s…’, before ‘which is the usual risk…’) | ‘decades earlier’; check punctuation in the source file |
| 2 | §2, Lee et al. | ‘Strictly exceeds whenever demand is positively autocorrelated’ is Theorem 1, but only for AR(1) demand, order-up-to policy, backlogging and costless returns. Autocorrelation is sufficient, not necessary: batching and i.i.d. demand with an estimated mean also amplify | State the conditions; note amplification grows with lead time |
| 3 | §2, Chen et al. | ‘Explicit lower bound’ is right but incomplete | Add: order-up-to policy, p-period moving average, bound 1 + 2L/p + 2L²/p², tight without safety stock, compounds across stages, information sharing reduces but does not eliminate |
| 4 | §2, Kahn \[5\] | ‘showed relationships between inventory policies, demand variability and production volatility’ is vague | Kahn showed that positive serial correlation in demand with backlogging makes production more variable than sales |
| 5 | §2, gap claim | ‘Not widely applied’ ignores queueing-network variability (Whitt), metastable-failure work and the cloud bullwhip paper | Use the wording in 6.2 after the Section 8 check |
| 6 | §4, Motivation | $75–100 billion and 12.5–25% read as the cost of bullwhip and carry no citation. In Lee et al. they are 1993 trade estimates: distortion bears ‘part responsibility’ for $75–100 billion of pipeline inventory in a $300 billion grocery industry (Fuller et al.), and 12.5–25% is the excess-cost range for the resulting activities (Kurt Salmon Associates) | Say ‘partly attributable to’, give the year, cite \[1\] as the source of these estimates or the originals |
| 7 | §6.4 | Isolating mechanisms by ‘toggling prefetching’ conflicts with the scope lock (prefetch belongs to demand-signal processing) | Replace with TTL alignment, batch window and size, and retry-policy toggles (6.4) |
| 8 | §6.5 | ‘Backoff as a form of lead-time control’ is a weak analogy: backoff spreads retries in time, which is de-synchronisation (balanced ordering), not lead-time reduction | Jitter and staggering ↔ balanced ordering; retry budgets ↔ forecast-flexibility contracts; coalescing ↔ single-point replenishment |
| 9 | §5, §6.2 | D(i) = Var/mean² is the squared coefficient of variation, not a ‘variance ratio’. Neither metric states the aggregation window. A(i) is inflated by fan-out: if W(i) = f·W(i−1), A(i) = f² while SCV is unchanged | Call D(i) the SCV; define W(i) as counts per window Δ; report at several Δ; consider the Fano factor (variance/mean, equal to 1 for Poisson counts) |
| 10 | §8 vs §9 | As I read Figure 1, Literature Review spans weeks 1–5 and Metric Definition weeks 4–8, while the timeline table says weeks 1–4 and 4–7 | Align both |
| 11 | §12, \[4\] | Title differs from the printed one | ‘Modeling managerial behavior: Misperceptions of feedback in a dynamic decision making experiment’ (as in Lee et al.’s reference list) |

## 4. Mapping note: bullwhip causes and database mechanisms

### 4.1 Summary

| Cause | Database counterpart | Formal handle | Fit |
| --- | --- | --- | --- |
| Demand signal processing | Autoscaling and pool resizing from recent load; prefetch and read-ahead from observed access | Lee Thm 1; Chen bound in L and p | Strong in form; loosest in the synopsis’s ‘prefetching’ instance |
| Order batching | Synchronised cache expiry, flush and commit windows, cron-aligned jobs, pool refills | Lee Thm 3 (closed form) | Strong |
| Rationing game | Client retries under overload; proportional load shedding | Lee Thm 2 (existence); retry multiplication across layers | Moderate: structural, not strategic |
| Price variations | Priority tiers, rate-limit tiers, off-peak windows | Lee Thms 4–5 | Weak |

### 4.2 Cause by cause

**Demand signal processing (deferred).** Supply chain: a retailer reads a demand surge as a trend, raises the forecast and the order-up-to level, and orders more than it sold; lead time magnifies this. Database counterpart: an autoscaler or pool resizer that sizes capacity from a moving average of recent load, with a provisioning delay, is almost literally Chen’s model (p-period moving average, lead time L). Read-ahead and application prefetchers extrapolate from observed accesses. Holds: the structure of forecast, delay and target level. Breaks: what gets amplified is capacity or prefetch decisions, not necessarily user-visible request load; prefetch volume depends on cache state rather than a replenishment rule; and ‘prefetching’ is the loosest of these instances. Why deferred: strong theory but the weakest observability in the planned stack. Autoscaling is the best future-work target.

**Order batching (primary).** Supply chain: a fixed ordering cost makes retailers order every R periods, and if phases coincide the supplier sees a spike (Lee’s ‘MRP jitters’ and ‘hockey stick’). Database counterparts: (a) cache entries sharing one TTL expire together and trigger refills; (b) flush windows, bulk loaders and group commit; (c) cron-aligned jobs; (d) pool warm-up after a restart. Holds: exact structure. The Theorem 3 formulas apply with m the per-key or per-client rate, N the number of keys or clients and R the cycle in ticks; for a cache refilling each key once per TTL, set m = 1/R and σ = 0. Breaks: (i) supply chains preserve total quantity, whereas a stampede adds duplicate fetches that raise the mean, so mean amplification and variance amplification must be measured separately; (ii) variance depends on the window Δ, because batching moves load in time and variance at windows longer than R collapses; (iii) database batching often reduces work (group commit amortises a sync), so shrinking the batch trades burstiness for cost, an EOQ-style trade-off. The analogue of Lee’s ‘reduce ordering cost’ is cheaper per-request overhead such as persistent connections and pipelining. Observable: per-tick request counts at the cache and at the database.

**Rationing game (secondary).** Supply chain: when demand may exceed supply and the supplier allocates in proportion to orders, each buyer orders more than it needs; Theorem 2 shows the equilibrium order exceeds the newsvendor quantity, and the game recurs at every tier. Database counterparts: clients retry on timeouts and errors, and admission control sheds load roughly proportionally, so attempts per user action rise exactly when capacity is short and multiply across layers. Holds: positive feedback that inflates offered load under shortage, and layer-wise multiplication (Lee’s three-tier story; 243× in Brooker’s example). Breaks: (i) retries are a fixed client policy, not a strategic best response, so the Nash logic of Theorem 2 does not carry over and the analogy is structural, not game-theoretic; (ii) failure probability depends on load, so the system is nonlinear and can be bistable (metastable), beyond what linear variance bounds describe; (iii) the dominant effect may be mean amplification of offered load rather than variance. Observable: attempts per logical request, and offered versus completed load, per layer. Why secondary: highest practical relevance, but no closed-form variance result and a harder regime to measure cleanly.

**Price variations (excluded).** Supply chain: promotions cause forward buying (Theorems 4–5). Database counterparts: priority tiers, rate-limit tiers, off-peak windows. The fit is loose because a static scheduler has no incentive to stockpile. The one real analogue is incentive-induced synchronisation (everyone schedules heavy jobs in the cheap window), which is a batching sub-case and is covered there.

### 4.3 Where the analogy breaks, across all causes

1. **Stock versus queue.** Supply-chain stages hold inventory they can build up or draw down; database stages mostly hold queues and caches. Flow conservation holds in both, so the contest is over short-horizon variance, not mean throughput.
2. **Rational versus mechanical.** The synopsis flags this as a core question. Operationalise it: if amplification persists with fixed, non-adaptive components (no forecasts, no strategic behaviour), the source is batching or feedback structure, not rational signal processing.
3. **Lead time is endogenous.** In Chen’s model L is fixed; in a database, latency rises with utilisation, so L grows exactly when the system is stressed, which feeds back.
4. **Time scale.** Variance of counts depends on the window Δ. Fix Δ, sweep it, and report the whole variance–window curve rather than one number.
5. **Fan-out.** Joins and microservice calls multiply load: variance scales by f² while SCV is unchanged. Use mean-normalised measures and keep tail-at-scale effects out.
6. **Nonlinearity.** Retries and timeouts make the loop state-dependent. Treat the linear results as baselines and expect departures near saturation.
7. **Information is cheaper to share in databases.** A pooler or proxy sees all client traffic, so the supply chain’s best remedy (information sharing, single-point replenishment) is more available here than in firms. That is a feature to test, not only a difference.

### 4.4 Known-answer tests (checked numerically)

I simulated the three closed-form results in Python so the Weeks 6–11 simulation has targets to reproduce.

| Result | Setup | Outcome |
| --- | --- | --- |
| Lee Thm 1 | AR(1) demand, 400,000 periods, ρ in {0.3, 0.6, 0.9}, v in {0, 1, 3} | Simulated variance ratio within about 1% of the closed form in all nine cases (for example ρ = 0.6, v = 3: 3.415 vs 3.408) |
| Chen bound | i.i.d. demand, 2,000,000 periods, zero safety stock, L in {1, 2, 4}, p in {3, 5, 10} | Matches 1 + 2L/p + 2L²/p² within 0.3% in all nine cases (L = 4, p = 3: 7.216 vs 7.222) |
| Lee Thm 3 | N = 23, R = 5, m = 20, σ = 4 | Mean orders 460 in all regimes; correlated variance 846,698 vs 846,768 predicted; balanced 2,768 vs 2,768; random 31,894 averaged over 60 phase draws vs 37,168 predicted (about 1.9 standard errors, consistent) |

Two notes. First, L here counts the periods covered by the order-up-to level (order lead time plus review period); fix one convention in the project. Second, in the random case a single draw of phases ranged widely (standard deviation across draws 22,074 against a mean near 32,000), while balanced is the same every time: random phase assignment is a lottery, deterministic staggering is guaranteed. Treat that as a toy-model observation until the real stack confirms it.

## 5. Scope lock

### 5.1 Selection criteria

| Cause | Closed-form baseline | Observable per layer | Names a failure | Isolated by one toggle | Mitigation analogue |
| --- | --- | --- | --- | --- | --- |
| Demand signal processing | High (Thm 1, Chen) | Medium (needs orchestrator or engine counters) | Low–Medium | Medium | High |
| Order batching | High (Thm 3) | High | High (cache stampede, thundering herd) | High (TTL alignment, flush window) | High |
| Rationing game, retries | Medium (Thm 2 existence, retry arithmetic) | High (attempt counters) | High (retry storm) | High (retry policy on or off, induced overload) | Medium |
| Price variations | Medium | Low | Low | Low | Medium |

### 5.2 Decision

- **Primary (M1): order batching** ↔ synchronised batching, expiry and scheduling.
- **Secondary (M2): rationing game** ↔ retry amplification under overload.
- **Deferred: demand-signal processing** (autoscaling is the preferred future-work instance).
- **Excluded: price variations** (weak analogue; the incentive-synchronisation case is inside M1).

M1 and M2 together cover all three failures named in the problem statement. The synopsis already names the risk that the testbed slips; if it does, M1 alone, validated in simulation and confirmed on one real stack, is a complete project, and M2 becomes simulation-only.

### 5.3 Falsifiable hypotheses

- **H1 (simulation).** Per-tick variance of aggregate orders under random, correlated and balanced timing matches Lee Theorem 3 within a proposed 5% tolerance (random averaged over phase draws) and respects correlated ≥ random ≥ balanced. Falsified by a tolerance breach or an ordering violation.
- **H2 (real stack, M1).** At a fixed window Δ, identical TTLs give higher backend SCV than randomised-jitter TTLs, and deterministic staggering gives the lowest, in the rank order theory predicts, with the gap surviving a mean-normalised comparison that removes duplicate fetches. Falsified if there is no rank-ordered difference after controlling for the mean. The predicted gap between random and balanced is m²\[N(R−1) − k(R−k)\] in the Theorem 3 notation.
- **H3 (real stack, M2).** Under induced overload, attempts per logical request at the database layer grow with failure probability toward the product of per-layer attempt limits, and backoff without jitter shows higher SCV than with jitter. Falsified if attempts do not grow as the layer-wise product predicts or jitter makes no measurable difference.
- **H4 (mitigation, synopsis §6.5).** At least one supply-chain-derived mitigation (deterministic staggering or request coalescing) reduces the downstream SCV ratio by more than the default heuristic it replaces (randomised jitter; probabilistic early expiration), by a margin fixed in advance in the Weeks 4–7 validation plan. Falsified if no such margin appears.

### 5.4 Mitigations to evaluate

- **M1:** deterministic phase staggering (hash-based TTL or job offsets) ↔ balanced ordering and regular delivery appointments; randomised jitter ↔ random ordering (the default baseline); request coalescing or leases ↔ single-point replenishment; shorter batch windows ↔ lower ordering cost. XFetch is the strongest non-supply-chain baseline.
- **M2:** retry budgets or token buckets ↔ forecast-flexibility contracts that cap revisions; retrying at one layer only ↔ single-member forecasting and ordering; jittered backoff ↔ de-synchronisation (balanced ordering); load shedding by historical per-tenant usage rather than current request volume ↔ allocation by past sales.

### 5.5 In scope and out of scope

- In: per-layer variance and mean amplification for batching and retry mechanisms on an application pool, Redis, pooler and PostgreSQL stack, under stable, random and periodic workloads, with a queueing null model as baseline.
- Out: autoscaling and prefetch dynamics, price and priority incentives, latency-tail effects of fan-out, multi-region and replication behaviour.

## 6. Paste-ready text for the synopsis

**6.1 Replace the descriptions of Lee et al. and Chen et al.** Lee et al. \[1\] showed that order variance exceeds demand variance when a retailer following an order-up-to policy faces positively autocorrelated (AR(1)) demand, and that the excess grows with replenishment lead time; the same paper derives closed-form variance expressions for order batching under random, correlated and balanced ordering, and shows that rationing and price variation also inflate orders. Chen et al. \[2\] showed that for an order-up-to retailer using a p-period moving-average forecast with lead time L, the ratio of order variance to demand variance is bounded below by 1 + 2L/p + 2L²/p² (tight without safety stock), that the bounds compound across stages, and that sharing demand information reduces but does not remove amplification.

**6.2 Replace the gap statement.** Variance propagation through stages is well studied in queueing-network analysis \[6\], and a systems literature documents retry-driven and cache-driven overload failures, describing them as metastable \[7\]\[8\]. Retry storms, cache stampedes and thundering herds are mitigated separately: capped exponential backoff with jitter and retry budgets \[9\], leases and request coalescing \[10\], and probabilistic early expiration \[11\]. To the authors’ knowledge, no prior work uses the supply-chain bullwhip results \[1\]\[2\] to predict variance amplification across the layers of a database stack or to compare mitigations on a common scale; the closest prior use of the bullwhip idea in computing is conceptual and concerns cloud provisioning \[14\]. \[Confirm with the Section 8 check before submission.\]

**6.3 Add to §6.1 (scope).** Of the four causes, this project examines two in depth: order batching, mapped to synchronised batching, expiry and scheduling, and the rationing game, mapped to retry amplification under overload. Demand-signal processing is left as future work and price variation is excluded because its database analogue is weak; the reasons are given in the mapping note.

**6.4 Replace the mechanism-isolation sentence in §6.4.** Mechanisms are isolated by toggling TTL alignment, varying the batch window and size, and inducing overload with and without client retries, so that the dominant source of amplification can be identified under each workload.

**6.5 Replace the mitigation sentence in §6.5.** Deterministic phase staggering (balanced ordering) and request coalescing (single-point replenishment) are compared against randomised jitter and probabilistic early expiration, and retry budgets against capped exponential backoff with jitter, using the downstream squared-coefficient-of-variation ratio measured over a fixed set of aggregation windows.

## 7. References

&#91;1\] H. L. Lee, V. Padmanabhan and S. Whang, ‘Information distortion in a supply chain: The bullwhip effect,’ Management Science, vol. 43, no. 4, pp. 546–558, 1997. ✔ (full text read)

&#91;2\] F. Chen, Z. Drezner, J. K. Ryan and D. Simchi-Levi, ‘Quantifying the bullwhip effect in a simple supply chain: The impact of forecasting, lead times, and information,’ Management Science, vol. 46, no. 3, pp. 436–443, 2000. ✔ (abstract and bound confirmed; bound checked by simulation)

&#91;3\] J. W. Forrester, Industrial Dynamics. MIT Press, 1961. ✔ (as cited in \[1\])

&#91;4\] J. D. Sterman, ‘Modeling managerial behavior: Misperceptions of feedback in a dynamic decision making experiment,’ Management Science, vol. 35, no. 3, pp. 321–339, 1989. ✔ (title as printed in \[1\])

&#91;5\] J. A. Kahn, ‘Inventories and the volatility of production,’ American Economic Review, vol. 77, no. 4, pp. 667–679, 1987. ✔ (as cited in \[1\])

&#91;6\] W. Whitt, ‘The Queueing Network Analyzer,’ Bell System Technical Journal, vol. 62, no. 9, Nov. 1983. ✔ (abstract)

&#91;7\] N. Bronson, A. Aghayev, A. Charapko and T. Zhu, ‘Metastable failures in distributed systems,’ HotOS ’21, 2021. ✔

&#91;8\] L. Huang, M. Magnusson, A. B. Muralikrishna, S. Estyak, R. Isaacs, A. Aghayev, T. Zhu and A. Charapko, ‘Metastable failures in the wild,’ OSDI ’22, 2022. ✔

&#91;9\] M. Brooker, ‘Timeouts, retries, and backoff with jitter,’ Amazon Builders’ Library, Amazon Web Services; accessed 8 Oct 2026. ✔

&#91;10\] R. Nishtala et al., ‘Scaling Memcache at Facebook,’ NSDI ’13, pp. 385–398, 2013. ✔

&#91;11\] A. Vattani, F. Chierichetti and K. Lowenstein, ‘Optimal probabilistic cache stampede prevention,’ PVLDB, vol. 8, no. 8, pp. 886–897, 2015. ✔

&#91;12\] G. P. Cachon, T. Randall and G. M. Schmidt, ‘In search of the bullwhip effect,’ Manufacturing & Service Operations Management, vol. 9, no. 4, pp. 457–479, 2007. ✔

&#91;13\] G. R. Bray and H. Mendelson, ‘Information transmission and the bullwhip effect: An empirical investigation,’ Management Science, vol. 58, no. 5, 2012. ✔

&#91;14\] M. Lindner, P. Robinson, B. McLarnon and F. McDonald, ‘The bullwhip effect and VM sprawl in the cloud supply chain,’ in Towards a Service-Based Internet (ServiceWave 2010 Workshops), LNCS, Springer, pp. 26–37, 2011. ✔

&#91;15\] H. Akkermans and C. Voss, ‘The service bullwhip effect,’ International Journal of Operations & Production Management, 2013. ✔ title, ◇ authors

&#91;16\] X. Wang and S. M. Disney, ‘The bullwhip effect: Progress, trends and directions,’ European Journal of Operational Research, 2016. ✔ title, ◇ details

&#91;17\] J. Dejonckheere, S. M. Disney, M. R. Lambrecht and D. R. Towill, ‘Measuring and avoiding the bullwhip effect: A control theoretic approach,’ European Journal of Operational Research, vol. 147, 2003. ◇

&#91;18\] S. M. Disney and D. R. Towill, ‘On the bullwhip and inventory variance produced by an ordering policy,’ Omega, vol. 31, 2003. ◇

&#91;19\] W. J. Hopp and M. L. Spearman, Factory Physics, McGraw-Hill. ◇

&#91;20\] J. Dean and L. A. Barroso, ‘The tail at scale,’ Communications of the ACM, 2013. ◇

&#91;21\] W. E. Leland, M. S. Taqqu, W. Willinger and D. V. Wilson, ‘On the self-similar nature of Ethernet traffic,’ IEEE/ACM Transactions on Networking, 1994. ◇

&#91;22\] B. Beyer, C. Jones, J. Petoff and N. R. Murphy (eds.), Site Reliability Engineering, O’Reilly, 2016, ch. 22 ‘Addressing Cascading Failures.’ ◇

Secondary citations for the cost figures, as cited in \[1\]: J. B. Fuller, J. O’Conor and R. Rawlinson, ‘Tailored logistics: The next advantage,’ Harvard Business Review, May–June 1993; Kurt Salmon Associates, Efficient Consumer Response, 1993.

## 8. Open items and next steps

1. **Confirm or change the scope.** M1 primary, M2 secondary, demand-signal processing deferred, price variations excluded. If you want a different pair, the mapping in Section 4 still stands and only Section 5 changes.
2. **Novelty check (about 30 minutes).** Search Google Scholar, ACM DL, IEEE Xplore and arXiv for ‘bullwhip effect’ combined with database, cache, connection pool, retry, microservices and autoscaling; for ‘variance amplification’ with ‘retry storm’; and for ‘order batching’ with ‘cache expiry’. Record the date and hits; keep the 6.2 wording only if nothing close turns up.\

3. **Verify the ◇ references** in a library database and fill in the missing volume and page details.
4. **Apply the synopsis edits** in Section 3.6 and the replacement text in Section 6, and align the Gantt chart with the timeline table.
5. **Hand-off to Weeks 4–7 (metric).** Fix the window Δ and the report set of windows; choose SCV and Fano factor definitions; define a fan-out-neutral version of the amplification ratio; adopt the Section 4.4 tests as the validation plan; fix the H4 margin; and add the queueing linking equation as the null model.
