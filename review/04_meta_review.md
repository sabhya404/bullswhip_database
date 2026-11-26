# 04 — Committee Discussion (STEP 3) and Area Chair Meta-Review (STEP 4)

**Assumed venue:** VLDB 2027, Research Track (see 00).

---

## Part I — Committee discussion (STEP 3)

**Scores before discussion.**

| Reviewer | Expertise | Score | Confidence |
|---|---|---|---|
| R1 | Distributed systems | Reject | 4 |
| R2 | Database systems | Strong Reject | 5 |
| R3 | Networking | Reject | 3 |
| R4 | Methodology & statistics | Strong Reject | 5 |
| R5 | Theory & formal correctness | Strong Reject | 4 |
| R6 | Code & artifact | Reject | 5 |
| R7 | Novelty & related work | Reject | 4 |

**AC opening.** The scores are unanimously negative. I want to settle three things:
1. Is there *any* contribution that survives the reviews?
2. Which problems are presentation, and which are substance?
3. What do we tell the author so that the next version is viable?

**R5.** The staggering result is the paper's only candidate for a new insight, and it is false as stated. I re-ran the authors' own simulator at their settings, and the re-implementation reproduces their `staggered` numbers exactly. Changing only the rank→phase map from `k mod 40` to `17k mod 40` keeps exactly 25 keys per phase, which is the premise of Conjecture 1. That one change gives 0.89–0.95× jitter's variance at every skew, in every seed, and with a lower peak backlog. The conjecture is not "unproven". It is refuted.

**R4.** I agree, and I would add that this was predictable from the design: the skew sweep never varies the assignment. On the real stack it is worse. The "staggered" policy is not a stagger (R6), "coalesce" is two changes bundled together, and the "paired by seed" ratios are not paired, because one RNG is shared across threads (the n_requests differ). The validity filter was added after seeing the data and removed the unstable high-ρ runs. I cannot accept any inferential statement in Section V.

**R6.** For the record, the artifact is wired better than most submissions: every number traces to a file, there is a static paper checker, and 214 tests pass. But the wiring faithfully carries flawed inputs into the paper. Figure 2 mislabels three of the five Stage D curves. B and D were produced by an older `tb.py` that is not shipped. The applied PgBouncer pool is not recorded, and the setter swallows errors. The README calls the broken stagger "the most novel result".

**R2.** From the database side there is no database in this paper. The statement is `pg_sleep` on a few hundred rows, and the pooler runs at ρ ≈ 0.15 in three of four stages. The one loaded stage differs in seven variables. Even if every bug were fixed, the paper would still say nothing about PostgreSQL or PgBouncer.

**R1.** On retries, the collapse is built into the model: an unbounded FIFO that serves timed-out work, with no deadline drop. Bronson and Huang already showed this. The paper's "BullwhipGuard benefit" is measured against a cumulative budget that the authors themselves say is slow because it banks credit. My guess is that the guard wins by revoking banked credit when β drops, not by sensing dispersion. I have marked that as suspected. The authors can confirm or refute it by logging β and the remaining quota.

**R5 (adding).** The metric side has the same pattern. R̃ = 0.14 for immediate retries is exactly 1/7: F_dn ≈ 1 over a denominator of 4·1 + |1 − 4|. The |1 − G| null is wrong when every request uses all four attempts, and a retry storm under stable overload is a pure mean effect that a dispersion ratio ignores by design. The paper presents this "known failure" as an empirical discovery. It is a specification error plus a blind spot of the metric's design.

**R3.** I am the least negative. The vocabulary is useful to practitioners, and the paper is honest in its limitations section. But the M1 headline depends on tick quantisation and slot adjacency. There is no network in the testbed, and the CoDel/Breakwater names are not earned. I do not see an argument for acceptance.

**R7.** Then the question is the AC's first one. Going through the contributions:
- Contribution 1 is an analogy, rated "Partial" by the authors for half of it.
- Contribution 2 is admitted not to be a new statistic.
- Contribution 3 is the confounded measurement.
- Contribution 4 is refuted.
- Contribution 5 reproduces known metastability.
Nothing survives. Related work also misses the analytical TTL-cache literature that directly models Conjecture 1's subject, and the production retry budgets that BullwhipGuard competes with.

**AC.** Is there any disagreement on the facts?

**R3.** One nuance. Coalescing reducing duplicate-miss variance is real and expected (Remark 1). The direction of the real-stack coalescing result is plausible even if its magnitude and attribution are not.

**R4.** Agreed on the direction. The disagreement is only about whether "plausible direction" has any value at VLDB. It does not: it is the textbook expectation.

**R2.** Agreed.

**R6.** One further fact for the record. `load_shedding` is row-for-row identical to `fail_fast` in both M2 tables, because a retry exists only after a timeout, which needs a queue of about 400, while the shed threshold is 120. Counting it as a separate recovering policy inflates the result.

**AC.** Then the committee agrees on these points:
- (i) Conjecture 1 is refuted in the authors' own simulator.
- (ii) The real-stack evidence is not causal and partly mislabelled.
- (iii) The M2 results follow from the model's construction.
- (iv) R̃ is neither new nor validated for power.
- (v) Selective reporting is present: the random workload at λ = 60, R̃ = 24.63 for the budget, and the excluded runs.

Does anyone wish to change their score?

*No reviewer changes score. R3 keeps Reject (confidence 3). The others are unchanged.*

**Points of residual disagreement, recorded for the author.**
- R3 vs R4 on the value of directional coalescing evidence. Both agree it is insufficient.
- R6 vs the rest on artifact quality. The traceability is above average. The *content* is the problem.

---

## Part II — Meta-review (STEP 4)

**Decision: REJECT.**

**Estimated acceptance probability at VLDB 2027 in the current form: ≈ 1%.**
- Seven independent negative reviews.
- One refuted headline result that any reviewer can reproduce in minutes.
- The IEEEtran conference format is not the PVLDB template, which is a desk-reject risk on its own.
- **SUSPECTED – verify** the current VLDB anonymity policy against the 2027 call before re-submitting. The draft carries a named author block and an email (paper l.29–33).

**Summary of the paper.** The paper maps cache expiry and client retries onto the supply-chain bullwhip effect. It proposes a fan-out-adjusted dispersion ratio R̃. It measures TTL policies and coalescing on a Redis–PgBouncer–PostgreSQL testbed. It simulates on-demand staggering and retry-induced metastability.

**Assessment.** The paper is careful in places: a limitations section, withdrawn results, and number traceability. But its claims do not survive inspection of its own artifact.

### Top 5 reasons for rejection

1. **The headline result is false (R5-F1, R4-F1; C-1).** "Deterministic TTL staggering gives 10–29% higher backend variance than random jitter" (abstract) and Conjecture 1 hold only for the rank-ordered assignment `k mod R` (`src/m1sim.py:127`). An exactly balanced deterministic stagger (`17k mod 40`) gives 0.89–0.95× jitter's variance and a lower peak backlog at every skew and in every seed of the paper's own setting (`03`, Appendix A.1).
2. **The real-stack evidence is not causal and partly mislabelled (R4-F2, R2-F2, R6-F1; C-2–C-6, C-11–C-13).** In detail:
   - "Staggered" is identical TTL in the analysed window (`tb.py:273`, `:184`, `:300–305`).
   - "Coalesce" is identical+coalesce (`tb.py:60`).
   - The ρ effect is one stage confounded in seven factors.
   - Same-seed runs have different arrival streams (shared RNG).
   - Stage A seed 1 is paired across machines.
   - A post-hoc filter removed the high-ρ instability runs.
3. **There is no database or pooler behaviour to study (R2-F1).** The workload is `pg_sleep` on 400/1,000 rows, ρ ≈ 0.15 in 3 of 4 stages, and there are no DB-side metrics. The L2/L3 definitions do not match what is measured (`tb.py:190, 245, 250`).
4. **The retry results follow from the model's construction and use strawman baselines (R1-F1, R1-M3; C-22–C-26).** The model has an unbounded FIFO that serves timed-out work. The budget is cumulative and never expiring. `load_shedding` ≡ `fail_fast`. The admission "controllers" drop at the door. The paper also declares permanent overload uninformative (l.194) and then draws conclusions from it (l.234).
5. **No surviving novelty, and selective reporting (R7-F1, R4-M2, R5-M3).** R̃ is "not a new statistic" (l.102). It has a mis-specified retry null (R̃ = 1/7 by construction) and no power study. The metastability result is known. Results that cut against the narrative are omitted:
   - immediate retries succeed only 79.2% at λ = 60 under random load;
   - R̃ = 24.63 flags the retry budget as the most amplifying policy at λ = C;
   - the excluded runs are not reported.

### The most dangerous comments (the ones that cannot be rebutted, only fixed)

- **R5-F1 / A.1 probe.** A ten-line change in the authors' own code reverses the headline. No rebuttal text can answer it.
- **R6-F1.** The testbed "staggered" policy has 4 phases that all expire inside the discarded warm-up. Any reviewer who opens `tb.py:273` will find it, and it calls the integrity of the whole real-stack section into question.
- **R4-F2 (shared RNG / "paired by seed").** It contradicts a statement printed in the paper's own generated report, with evidence in the raw `summary.json`.
- **R2-F1.** `pg_sleep` as the database is fatal for a database venue regardless of any other fix.
- **R6-M4 / C-30.** A visibly mislabelled figure tells reviewers the results were not checked.

### What the author must do before any resubmission
See `05_fix_roadmap.md`. The minimum is:
- withdraw or re-derive Conjecture 1 with a factorial sweep and an analytical treatment of phase assignment;
- re-run the real stack on one machine with a fixed load-generator RNG, a real query workload, a controlled ρ sweep, and a pre-registered analysis;
- replace the M2 strawmen with deadline-aware servers and windowed budgets, and either produce real-stack retry data or drop M2.

### Better venues

**As is:** none at the top tier. arXiv as a technical report is acceptable after the false claims are removed.

**After Priority-1 fixes:**

| Venue | Why it fits | What to submit |
|---|---|---|
| A performance-engineering venue such as ICPE (research or WIP track), or the HotCloudPerf workshop at ICPE | Measurement plus simulation of caching and retry dynamics is in scope, and practitioners value it | The corrected real-stack study with a real workload and a ρ sweep |
| SIGMETRICS/Performance workshops such as MAMA (Mathematical performance Modeling and Analysis) | The phase-assignment question under on-demand TTL refill is a clean modelling problem | A theorem or analysis of optimal phase assignment, validated in simulation |
| MASCOTS | Simulation-centric performance studies with honest scope | The M1 simulator study, factorial and corrected |
| DBTest (SIGMOD workshop) or an industry track | A testbed methodology for cache–pooler–DB stacks | Only if the testbed is fixed and generalised |

**For VLDB/SIGMOD later:** this needs a real DB workload, a coupled cache–retry result on hardware, and a novel, proven insight, such as optimal phase assignment or a detector with measured power. **SUSPECTED – verify** each venue's current scope and deadlines; the venue names are suggestions, not checked against 2027 calls.
