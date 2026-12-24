# Viva & Presentation Preparation
### Project: Bullwhip-Style Variance Amplification in Cache–Pooler–Database Pipelines (ARP455)

This pack has four parts:
- **Part A** — slide-by-slide presentation script (what to say, with timing)
- **Part B** — likely viva questions with strong answers
- **Part C** — numbers & definitions to memorise (cheat sheet)
- **Part D** — weak-point attacks and how to defend them

The single theme to carry through the whole viva: **"We measured honestly. The direction of every claim reproduces on real hardware; where a number could not be measured, we say so instead of inventing one."** Examiners reward that far more than inflated results.

---

## PART A — Presentation script (≈ 8–10 minutes, 11 slides)

**Pacing:** aim for ~45–60 seconds per content slide. Don't read the slide — say the one idea it carries.

**Slide 1 — Title (15 s).**
"Good morning. Our project studies how small timing patterns in a cache can turn into large, bursty load on a database — using the supply-chain *bullwhip effect* as a lens. I'm [name], supervised by [supervisor]."

**Slide 2 — Introduction (60 s).**
"A modern read travels cache → pooler → database. On average this is great, but the tiers are coupled: when many cache entries expire together, or many clients retry together, the database sees a *spike*, not a smooth stream. Dashboards track averages and hide this. Our contribution is a way to *measure* that burstiness and test what reduces it."
→ Land the line: **"Averages hide burstiness, and burstiness is what causes outages."**

**Slide 3 — Literature Review (60 s).**
"Four strands. Lee et al. (1997) gave us the bullwhip framing. Cache-stampede work — Nishtala 2013, Vattani 2015 — knows how to suppress duplicate work but measures counts, not variance. Metastable-failure work — Bronson 2021, Huang 2022 — explains retry collapse but reacts to delay, not dispersion. And Whitt 1983 gives the queueing formula our metric builds on. **The gap: nobody measures *where variance is amplified* across this path.**"

**Slide 4 — Problem & Objectives (45 s).**
"So the problem is: caching reduces the *mean* load but doesn't control the *variance*. Our three objectives: (1) define a dispersion metric that isn't fooled by a cache simply removing traffic; (2) test cache-expiry mitigations; (3) test retry policies under contention."

**Slide 5 — Methodology, workflow (60 s).**
"Three layers of evidence that check each other: analytical framing, simulation, and real-stack measurement. We only believe a result when the simulator *and* the real stack agree in direction. The experiments were **pre-registered** — hypotheses and the validity rule were committed before the runs — and **paired by seed**, so every policy sees the identical request stream."
→ Point at the flow: Frame → Metric → Simulate → Build & pre-register → Measure → Analyze.

**Slide 6 — Methodology, the metric (60 s).**
"Our metric is R-tilde. Take the Fano factor — variance over mean — of a tier's output, and divide it by the Fano factor you'd *expect* if the cache merely thinned the traffic. So a cache that removes 90% of requests gives R-tilde ≈ 1 — no amplification — while genuine bursting gives R-tilde > 1. BullwhipGuard is the controller this enables: throttle when recent dispersion crosses a threshold."
→ Land: **"R-tilde ≈ 1 means the cache only thinned traffic; greater than 1 means real amplification."**

**Slide 7 — Results: coalescing (60 s).**
"Headline result. Request coalescing — collapsing concurrent misses for the same key into one query — reduces backend variance. On a cheap query it's only 4.4%, but on *real IMDb five-table joins* it's **29.5%, and statistically significant**, and tail latency drops from 17 ms to 1 ms. The lesson: **the benefit scales with query cost** — expensive queries leave misses overlapping long enough to collapse."

**Slide 8 — Results: staggering (45 s).**
"We tested deterministic staggering of expiry times versus random jitter. The non-obvious finding: staggering helps *only if it keeps popular keys apart*. Ordering them round-robin by popularity is ~22% *worse* than jitter. Coprime staggering matches jitter. The signs match theory, though at five seeds the intervals cross one — so it's directional, not yet significant, and we say that plainly."

**Slide 9 — Results: retry storms (45 s).**
"Under TPC-C write-lock contention: unbudgeted exponential-jitter retries collapse completely — 0.1% success, 16-second latency. Simple load shedding and fail-fast survive. And our own dispersion throttle, BullwhipGuard, *fails* here — 29.8%. That's an honest negative result: dispersion control is not a substitute for admission control under write contention."

**Slide 10 — Conclusion & Future Scope (45 s).**
"So: the bullwhip framing holds in sign on real hardware; magnitude depends on query cost; and we found one honest limit — the dispersion throttle fails under write contention. The single highest-value next step is a non-blocking load generator, which would let us measure the one interaction we currently can't."

**Slide 11 — References (10 s).**
"These are our main references, in APA. Thank you — I'm happy to take questions."

**If you have only 5 minutes:** do slides 1, 2, 6 (metric), 7 (coalescing), 9 (retry), 10. That's the whole story.

---

## PART B — Likely viva questions & strong answers

### Conceptual / framing

**Q1. In one sentence, what did you do?**
"We showed that cache timing can amplify database load like a supply-chain bullwhip effect, built a metric that measures that amplification without being fooled by the cache thinning traffic, and tested mitigations on a real Redis–PgBouncer–PostgreSQL stack."

**Q2. Why bring the bullwhip effect into computer systems at all? Isn't it just an analogy?**
"It's a *productive* analogy because it gives named causes and a vocabulary of variance amplification. Two of Lee et al.'s four causes map cleanly: order batching = synchronized cache expiry, and the rationing game = retries under scarcity. It's a lens, not a claim of new physics — and it points directly at the right metric (dispersion) and the right mitigations (coalescing, staggering, admission control)."

**Q3. Which bullwhip causes did you *not* use, and why?**
"Demand-signal processing and price variation. They don't map cleanly to a stateless request path — there's no forecasting or pricing in a cache miss — so including them would be over-claiming."

### The metric (R̃)

**Q4. Define R-tilde precisely.**
"For a tier, R-tilde is the observed Fano factor of its output — variance divided by mean of the count per time window — divided by the Fano factor you'd expect if the tier merely thinned or batched its input independently. That expected value comes from the classical queueing splitting formula. So pure thinning gives ≈ 1, and genuine amplification gives > 1."

**Q5. Why not just use the raw variance ratio?**
"Because a cache *removes* traffic, and random removal (thinning) changes variance in a known way. A 90%-hit cache would look like 10× 'amplification' on a raw ratio even though nothing is amplified. R-tilde divides that artefact out, so it only flags *excess* dispersion."

**Q6. Is R-tilde novel? Isn't the Fano factor standard?**
"The Fano factor and its Poisson null are completely standard — we don't claim them. What we do is operationalise the *thinning-normalized* null as an observed-over-expected diagnostic and apply it to a cache miss stream, which we didn't find in prior work. We're explicit that the null itself follows from Whitt's 1983 splitting formula — we cite it so we're not accused of reinventing it."

**Q7. What are the metric's blind spots?**
"Two, and we document both. It's mean-blind — it says nothing about the level of load, only its evenness — so it must be read alongside a utilisation figure. And it can miss a retry storm under *stable* overload, which is exactly why the retry experiments are judged by success rate and latency, not by R-tilde."

### Methodology

**Q8. Why both simulators and a real stack?**
"They check each other. Simulators isolate one mechanism with everything else controlled, but they make idealised assumptions. The real stack breaks those assumptions but is noisier. We only trust a result when both agree in direction — and we report where they disagree in magnitude rather than hiding it."

**Q9. What does 'pre-registered' mean and why does it matter?**
"Before running the second real-stack campaign, we committed the hypotheses, the exact contrasts, the decision rule and the validity rule to the repository, with a hash of the code. That stops us from cherry-picking after seeing the data — it's the systems-measurement equivalent of a pre-registered trial."

**Q10. What is a 'paired seed' design and why use it?**
"Each seed fixes the arrival schedule, verified by hash. So when we compare two policies, they're running on the *identical* request stream. Any difference between them therefore can't be an accident of arrival timing — that noise is removed from every contrast."

**Q11. How do you decide a run is valid?**
"A run counts only if the generator wasn't saturated — 99th-percentile dispatch lag under one tick — at most 1% of backend requests failed, and the schedule hash matched. Crucially, invalid (overloaded) runs are *reported as outcomes*, not silently dropped."

**Q12. Why synthetic Zipf popularity instead of real traces?**
"The table contents and the SQL are real — real IMDb joins, real TPC-C locks. We varied *query cost and schema*, not the demand model, so we used a synthetic Zipf popularity and said so plainly. Using a real trace is listed as future work; we didn't want to imply an empirical access pattern we didn't have."

### Results

**Q13. Your coalescing result is 4.4% in one place and 29.5% in another. Isn't that inconsistent?**
"No — it's the key finding. The effect *scales with query cost*. On a cheap query the backend is barely loaded, so there's almost no stampede to collapse (4.4%). On expensive IMDb joins, concurrent misses overlap long enough to collapse into one query, so the reduction is large and significant (29.5%). Same mechanism, different regime."

**Q14. Why is round-robin-by-popularity worse than random jitter? That's counter-intuitive.**
"Because round-robin *in popularity order* places the hottest keys in adjacent phases, so their refills still cluster. Jitter scatters them randomly, which is more effective. Staggering only helps if it actively keeps popular keys apart — a coprime multiplier does; naive round-robin doesn't."

**Q15. Your own controller, BullwhipGuard, failed. Why include it?**
"Because honesty is the point. It protects read surges, but under TPC-C write-lock contention the bottleneck is lock contention, not request dispersion — so a dispersion signal throttles the wrong thing and simple load shedding wins. Reporting that teaches the reader where the dispersion lens *doesn't* apply, which is as useful as where it does."

**Q16. Why are the real numbers smaller than the simulator's ~55%?**
"The simulator is open-loop and can run in a saturated regime where the effect is huge. The real stack is closed-loop: any load high enough to show that big effect saturates the generator and makes the run invalid. So the dramatic simulator magnitude is a regime artefact — the *sign* reproduces, the magnitude is regime-dependent."

### Limitations & the big one

**Q17. What's the single biggest limitation?**
"The utilisation × coalescing interaction can't be measured on our closed-loop blocking generator, because any load high enough to reveal it saturates the generator first. We refuse to report a misleading number for it. The fix is a non-blocking load generator — that's our top future-work item."

**Q18. So is your project a success if the headline interaction is unmeasured?**
"Yes, as an honest *measurement study*. We set out to measure where variance is amplified and to test mitigations on a real stack, and we did — coalescing, staggering and retry policies all gave clear, reproducible-in-sign results. We also precisely characterised the one thing current tooling can't measure, which defines the next experiment. We don't over-claim it as a general model."

### Deeper / trick questions

**Q19. Don't token buckets / rate limiters already handle bursts? Why is this new?**
"Token buckets *shape* traffic to an a-priori bound — open-loop. Our question is different: *measure* the dispersion that's actually occurring and react to it. Shaping-to-a-bound and reacting-to-measured-dispersion are different mechanisms; we don't compete with token buckets, we measure what they'd be constraining."

**Q20. How would this help a real engineer?**
"Two ways. First, R-tilde is a diagnostic: it tells you a tier is amplifying variance even when hit rate and latency look fine. Second, the coalescing result gives a concrete rule — coalescing pays off most on expensive backend queries — and the staggering result warns against naive popularity-ordered schedules."

**Q21. If you had three more months, what's the one experiment?**
"The non-blocking load generator, to measure the utilisation × coalescing interaction at scale. Everything else — more seeds, multi-host, production traces — is incremental; that one unlocks the measurement we currently can't make."

**Q22. How do we know you didn't fabricate or cherry-pick numbers?**
"Every number in the report is regenerated from committed raw data by a single command — the text can't drift from the measurements. The committed result files were never overwritten during reproduction, runs are seeded and deterministic, and the references were checked against arXiv/OpenAlex. Nothing was invented."

---

## PART C — Cheat sheet (memorise these)

**Pipeline:** Redis (cache) → PgBouncer (pooler, transaction mode) → PostgreSQL (DB). Counts at four layers L0–L3.

**Metric:** R̃ = F_out / F_null, where F = variance/mean (Fano factor), F_null = expected Fano under thinning. **≈1 = benign thinning; >1 = amplification.**

**Two mechanisms:** M1 = cache TTL expiry (↔ order batching). M2 = client retries (↔ rationing game).

**Headline numbers:**
- Coalescing: **4.4%** variance reduction on cheap query → **29.5% (significant)** on IMDb joins; tail latency **17.1 ms → 1.0 ms**.
- Staggering: round-robin-by-popularity **1.22× (≈22% worse)** than jitter; coprime ≈ jitter (directional, n.s. at 5 seeds).
- Retry/TPC-C: load shedding **85.6%** (best), fail-fast **82.5%**, BullwhipGuard **29.8%** (fails), exponential-jitter **0.1% / 16,556 ms** (collapse).

**Stats:** geometric-mean of per-seed log-ratios, 95% t-CI, Holm correction, paired circular block bootstrap.

**Design words:** pre-registered, paired seeds, validity rule, invalid runs reported not dropped.

**One honest gap:** utilisation × coalescing interaction — un-measurable on a closed-loop blocking generator. **Fix:** non-blocking generator.

**Key citations:** Lee et al. 1997 (bullwhip); Nishtala 2013 (coalescing); Vattani 2015 (stampede); Bronson 2021 / Huang 2022 (metastable); Whitt 1983 (R̃'s null); Zhou 2018 / Cho 2020 (overload control).

---

## PART D — Weak points and how to defend them

| If the examiner attacks… | Your calm response |
|---|---|
| "The analogy is superficial." | "It's a lens that produced a concrete metric and testable predictions — order batching and the rationing game map cleanly; we dropped the two causes that don't." |
| "R̃ is just the Fano factor." | "The Fano factor is standard and we don't claim it; the contribution is the *thinning-normalized null* applied to a cache miss stream — and we cite Whitt 1983 for the null itself." |
| "Your effect is tiny (4.4%)." | "On cheap queries, yes — because there's nothing to coalesce. On real heavy joins it's 29.5% and significant. The scaling *is* the result." |
| "Your controller failed." | "Deliberately reported. It shows the dispersion lens doesn't replace admission control under write contention — a boundary of the approach." |
| "You couldn't measure the main interaction." | "Correct, and we say so rather than fake it. The closed-loop generator saturates first; a non-blocking generator is the fix, and it's our top future-work item." |
| "Only single host / few seeds." | "A stated limitation. The *directions* reproduced across simulator and real stack, which is what transfers; magnitudes and significance need more scale, which we scope as future work." |

**Golden rule for the viva:** if you don't know, say "We didn't test that; here's how we *would*." Never bluff a number — the whole project's credibility is that you only state what you measured.
