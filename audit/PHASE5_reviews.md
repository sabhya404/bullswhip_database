# Phase 5 — Reviewer Simulation

Three strict reviews of `docs/paper/paper_revised.tex`, each through a different venue lens so you can see how three communities weight the same work:

- **R1 — ACM SoCC lens** (cloud systems, overload/admission control, metastability)
- **R2 — VLDB lens** (databases, caching, connection pooling, measurement & analysis)
- **R3 — USENIX ATC lens** (practical systems, measurement studies, reproducibility)

Scale (common systems/DB): **Overall merit** 1 Reject · 2 Weak Reject · 3 Weak Accept · 4 Accept · 5 Strong Accept. **Confidence** 1 (outsider) – 4 (expert). Reviews are grounded in the audit (Phases 1–4): the work is reproducible and honest, so the fights are over novelty, significance, and scale, not integrity.

---

## Reviewer 1 — ACM SoCC lens

**Overall merit: 2 (Weak Reject). Confidence: 4.**

**Summary.** The paper frames cache stampedes and retry storms in a Redis→PgBouncer→PostgreSQL pipeline as instances of the supply-chain bullwhip effect, proposes a thinning-normalised dispersion ratio R̃, and evaluates request coalescing (M1) and retry/overload policies (M2) in simulation and on a real stack across three SQL workloads.

**Strengths.**
- Unusually **honest and reproducible**: pre-registered second round, every number traced to a result file, explicit withdrawals of earlier overclaims, and a negative result (BullwhipGuard fails under TPC-C lock contention and loses to baselines under sustained overload). This is the kind of integrity the community should reward.
- The **wasted-work metastability model** (timed-out work keeps consuming capacity) and the trigger-then-removal experiment are a clean, correct reproduction of the Bronson/Huang phenomenology.
- The metric's **false-positive / power characterisation** (oracle vs plug-in vs per-resample null) is more rigorous than most systems papers bother with.

**Weaknesses (ranked).**
1. **Significance/novelty for a full paper is thin.** Coalescing, TTL jitter, retry budgets, and admission control are all established; the metastability-from-retries phenomenon is Huang '22. The contribution is a *combination* plus measurement, and the paper itself concedes BullwhipGuard is not a good controller. Net new mechanism/insight for the SoCC bar is limited.
2. **The core overload result is not actually measured.** The high-utilisation × coalescing interaction — arguably the most interesting systems question — is *un-estimable* because every Stage-H no-coalescing run is invalid (overloaded). The paper is honest about this, but it means the headline "coalescing keeps small pools stable" is an *outcome report*, not a controlled contrast.
3. **Open-loop M1 simulator** cannot show cross-tier amplification (pooler backlog doesn't feed back to the cache), and the M2 simulator uses unit service time and single-tick locks. For a cloud-systems venue the models are too stylised to carry systems claims on their own.
4. **Scale.** Round 1: 2–3 seeds, two machines, two clocks, validity rule set post-hoc. One laptop throughout. No multi-node, no real contention beyond a 4-warehouse TPC-C.

**Missing experiments / baselines.**
- A **closed-loop** cache model (or a real-stack run) that actually measures the utilisation×coalescing interaction without the generator saturating.
- Comparison of BullwhipGuard against a **real adaptive throttle** (SRE client-side throttling, Envoy retry budgets) and Protego (cited but not compared).
- A non-synchronised-start overload run to show the collapse isn't an artifact of the warm-up fill (the paper flags this itself).

**Most likely rejection reason.** "Careful and honest, but the systems novelty/significance is below the bar; the central overload interaction is not measured, and the simulators are too stylised to substitute."

---

## Reviewer 2 — VLDB lens

**Overall merit: 2 (Weak Reject), leaning Reject. Confidence: 3.**

**Summary.** As above, with emphasis on the database-tier claims (PgBouncer pooling, PostgreSQL, IMDb/TPC-C).

**Strengths.**
- Real SQL on PostgreSQL 18.6 with IMDb 5-table joins and a Clause-2.4–2.8 TPC-C read/write mix is a genuine step up from `pg_sleep`, and the write-lock regime where the method fails is an honest, instructive result.
- Reproducibility is exemplary for a DB paper; raw counts committed, aggregators deterministic.

**Weaknesses (ranked).**
1. **The metric is a normalisation of a classical quantity and the closest DB/queueing line is uncited.** R̃ is the index of dispersion for counts with a thinning/compounding null; Whitt & You's RQNA (indices of dispersion for multi-tier queueing networks, arXiv:2003.11174) is the obvious relative and is absent. As stated, C2 reads as "IDC + a hit-rate correction." I need the paper to position precisely against the IDC/RQNA literature.
2. **"IMDb/TPC-C" access pattern is synthetic.** Key popularity is synthetic Zipf(1.5) over the 400 most-voted titles (`empirical_imdb_weights=False`); the real vote-weighted distribution is available but unused. The query *content* is real, but a DB reviewer reads "official IMDb 367,955 titles" as empirical access, which it is not. This gap between prose and workload is a credibility problem.
3. **Database-systems depth is shallow.** The pooler is treated as a FIFO with a connection cap; there is no engagement with PostgreSQL internals (buffer pool, lock manager beyond `lock_timeout`, autovacuum, plan stability), nor with pooling modes beyond transaction pooling. For VLDB this is a measurement of a configuration, not a DB contribution.
4. **Few seeds / single host.** CIs rest on 5 paired seeds; no statement about variance across hardware, PG versions, or data sizes.

**Missing experiments / baselines.**
- **Empirical IMDb popularity** (flip the existing flag) and a sensitivity to skew, so the "real dataset" claim is about access, not just rows.
- A real-stack **utilisation sweep** (vary pool/λ) to actually chart where coalescing stops helping.
- Comparison to **database-native** stampede/freshness mechanisms and to materialised-view / result-cache invalidation, which a DB audience will expect.
- Positioning + empirical contrast against **IDC/RQNA** as the variability-characterisation baseline.

**Most likely rejection reason.** "The database contribution is a configuration measurement; the metric overlaps uncited queueing work; the 'real dataset' workloads use synthetic access. Not enough new for VLDB."

---

## Reviewer 3 — USENIX ATC lens (most sympathetic)

**Overall merit: 3 (Weak Accept), borderline. Confidence: 4.**

**Summary.** A measurement + simulation study connecting cache-expiry and retry variance to the bullwhip effect, with a thinning-normalised dispersion metric and honest, reproducible experiments.

**Strengths.**
- ATC values **solid, reproducible measurement with negative results**, and this paper delivers: the withdrawn-claims table, the pre-registration, the committed raw data, and the frank "BullwhipGuard fails on TPC-C" are exactly right.
- The **phase-assignment result** (C4) is the freshest nugget: under on-demand refill, deterministic staggering beats jitter *only* if it keeps popular keys apart; round-robin-in-popularity-order is worse. That is non-obvious and useful to practitioners.
- The metric's **blind spots are stated** (mean-blind; misses retry storms under stable overload), which is rare and welcome.

**Weaknesses (ranked).**
1. **Novelty is a combination, not a new mechanism** — and the single most interesting result (C4) is simulation-only with a heuristic (no proof, open-loop model). I want at least a real-stack confirmation of the phase-assignment effect (the testbed has `slot`/`slot-x17` but found them indistinguishable on this stack — so the sim result is currently unconfirmed on hardware).
2. **Scale and single-host** limit external validity; the overloaded runs partly measure the Python generator's backlog (the paper says so).
3. **The two halves (M1 cache, M2 retries) are loosely coupled** — unified only by the bullwhip framing and the metric; no experiment exercises both mechanisms together, so the "joint" contribution (C1) is conceptual.

**Missing experiments / baselines.**
- A real-stack (or closed-loop sim) demonstration of the **phase-assignment sign-flip** with a setting where it actually bites (refetch latency ≥ 2 ticks at a utilisation where backlog matters).
- An end-to-end run where **M1 and M2 interact** (a stampede that triggers retries), to make C1 more than an analogy.
- Streaming-estimator **detector evaluation** (it's implemented but explicitly unevaluated).

**Most likely rejection reason (if rejected).** "Nice, honest measurement, but each result is individually small and the flagship simulation result is unconfirmed on hardware; borderline for a full paper."

---

## Cross-reviewer synthesis

| Dimension | Verdict |
| :--- | :--- |
| Integrity / reproducibility | **Strong** across all three (a differentiator) |
| Writing / honesty / scoping | **Strong** (hedged, artifact-tied) |
| Novelty (per contribution) | **Thin–Medium**; combination, not new mechanism |
| Significance for a *full paper* at a top venue | **Below bar** (R1/R2), **borderline** (R3) |
| Experimental scale | **Weak** (few seeds, one host, synthetic access, un-measured core interaction) |
| Likely aggregate outcome at ATC/SoCC/VLDB | **Weak Reject** (reject-leaning at VLDB, borderline at ATC) |

**Consensus rejection reasons (most probable first):**
1. Novelty/significance insufficient for a full paper — contributions are a combination of established ideas; the metric overlaps uncited IDC/RQNA work.
2. The central overload interaction (utilisation × coalescing) is **not measured**, only reported as outcomes.
3. Scale / external validity: few seeds, single host, synthetic key popularity labelled as real datasets, open-loop simulators.
4. The flagship novel result (C4 phase assignment) is simulation-only and unconfirmed on hardware.

---

## How to fix each weakness (prioritised)

**Tier 1 — changes that move the verdict:**
1. **Measure the utilisation × coalescing interaction.** Fix the closed worker-pool so the generator doesn't saturate (async/multi-process dispatch), then sweep pool/λ so Stage-H no-coalescing runs are *valid*. This converts the headline from an outcome report to a controlled result. (Addresses R1-2, R2-2, R3-2.)
2. **Confirm C4 on hardware.** Re-run `slot`/`slot-x17` at refetch latency ≥ 2 ticks and a utilisation where backlog matters, so the phase-assignment sign-flip is shown on the real stack, not only in the open-loop sim. (Addresses R3-1.)
3. **Position against IDC/RQNA and add the missing related work.** Cite Whitt & You (arXiv:2003.11174) and MSF-Model (SRDS 2024); add one sentence/experiment contrasting R̃ with the plain IDC as a variability characterisation. (Addresses R2-1.)

**Tier 2 — credibility:**
4. **Use empirical IMDb popularity** (flip `empirical_imdb_weights=True`) or re-label the workloads precisely as "real schema/queries, synthetic Zipf access." (Addresses R2-2 — this is audit finding P2-4.)
5. **Add a real adaptive-throttle baseline** (SRE client throttling / Envoy budgets) and, if feasible, Protego, so BullwhipGuard is compared to a real controller, not only simplified ones. (Addresses R1 missing-baselines.)
6. **One joint M1×M2 experiment** (stampede → retries) so C1 is demonstrated, not just asserted. (Addresses R3-3.)

**Tier 3 — scope/venue:**
7. If full-paper novelty cannot be raised in time, **retarget**: a measurement/industry track or a workshop (HotOS/HotCloud-style) fits the honest, focused contribution far better than a top full-paper track, and the reproducibility becomes a headline strength rather than a consolation.
8. Evaluate the **streaming detector** (implemented, unevaluated) to add a forward-looking systems angle.

**Note for Phase 6:** the draft is **not anonymised** (author name + email on the title page). SoCC, VLDB, and ATC are **double-blind** — submitting as-is is an automatic desk reject. This is a submission-gating issue handled in Phase 6, independent of the review scores above.
