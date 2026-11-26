# 04 — Simulated PC panel, R1–R11 + Area Chair (Round 3)

Venue assumed: VLDB 2027 (PVLDB Vol. 20), Regular Research. Scale: Reject / Weak Reject / Major Revision / Minor Revision / Accept. Confidence 1–5.
Every point cites evidence from 01–03 and 10 (CL = claim ID in 02; R3 = issue ID in CONTEXT_R3).

---

## R1 — Database systems (transaction processing, PostgreSQL internals)
**Summary:** Maps cache-expiry stampedes and client retries onto Lee et al.'s bullwhip causes and measures them on Redis/PgBouncer/PostgreSQL. The "database" workload is `pg_sleep` on a 400-row table.
**Recommendation:** Reject. **Confidence:** 4.
- **FATAL**
  - Table III has no raw data behind it (CL-16, 03 §1).
  - The M2 testbed failures are load-independent: heavy 120 ms > 80 ms timeout, and retries are redrawn as heavy w.p. 0.15 (`tb_m2.py:315`; 03 §5).
- **MAJOR**
  - The write-path "real 40P01/40001 exceptions" are a single-tick lock model in simulation (CL-25).
  - Wait-event claims have no data (CL-19).
  - No real DB work (sleep queries; 1,000 vs 400 rows, CL-40).
- **MINOR**
  - PgBouncer version is 1.22 in the paper but the aggregator prints "1.26".
  - statement_timeout is 80 ms in the paper but the M2 report text says 120 ms (`testbed/aggregate_m2.py` output).
- **Hard questions**
  1. Where are the raw files for Table III?
  2. Why does a retry of a cancelled heavy query become a fast query?
  3. Show one PostgreSQL wait-event trace with counts.
- **Missing experiments:** TPC-C or YCSB-style queries with real CPU/IO; contention on hot rows held across statements; real retries of the same statement.
- **To move to Accept:** a real M2 testbed with load-dependent latency and raw data released.
- **Strength:** The M1 real-stack measurement chain is clean and reproducible.

## R2 — Systems overload control (Breakwater/DAGOR/Protego line)
**Summary:** Proposes BullwhipGuard, a dispersion-driven retry budget, and compares it to re-implemented overload controllers in a tick simulator.
**Recommendation:** Reject. **Confidence:** 5.
- **FATAL**
  - The baselines are 8-line strawmen with the wrong venue, title and authors for Breakwater (CL-28; R3-006).
  - BullwhipGuard loses to them on offered variance and backlog, yet is bolded as best (CL-27).
- **MAJOR**
  - The stable regime, where BullwhipGuard is worse than a static budget, is omitted (03 §3).
  - Every policy has 66.7% success because λ > C forever, so "goodput" comparisons are vacuous (CL-27).
  - The simulator removes timed-out work from the server, so there is no wasted work and no goodput collapse (`m2sim.py:291–310`). Metastability cannot occur.
- **MINOR:** "Token bucket" is really a lifetime quota (CL-15).
- **Hard questions**
  1. Why compare against your own re-implementations instead of the released Breakwater/Protego code?
  2. Show a trigger-then-recovery experiment.
  3. Why is the guard's input a 30-tick variance window when the paper says R̃_stream?
- **Missing experiments:** temporary overload followed by return to λ < C; goodput and latency CDFs; Envoy-style retry budget and SRE adaptive throttling as baselines.
- **To move to Accept:** BullwhipGuard beats Envoy budget and adaptive throttling on a real stack with a transient trigger, *or* is removed.
- **Strength:** The retry-amplification framing ties nicely to G.

## R3 — Theory / applied probability
**Summary:** Three theorems: Zipf inversion of staggering, a coalescing threshold, and endogenous skew under retries.
**Recommendation:** Reject. **Confidence:** 4.
- **FATAL:** The proofs of Thm 1 and Thm 3 are labelled "DRAFT – needs human verification" (`:192`, `:248`).
- **MAJOR**
  - Thm 1 asserts Re[S_jk] > 0 without derivation, relies on an unstated "global boundary event", and ignores phase diffusion from Var[C_k] = 1/λ_k² (CL-37).
  - Thm 2: Var[Poisson(Θ)] = Θ, not Θ²; there is no phase transition at Θ = 1 (CL-35).
  - Thm 3: M/M/c/K cannot diverge; the "order of magnitude" conclusion is not derived (CL-36).
  - The retry multiplier assumes independent attempt failures, which contradicts the load-dependent delay the paper is about.
- **MINOR:** a^r vs (a+1)^r (CL-43); discrete vs continuous spectral integral.
- **Hard questions**
  1. State Thm 1's assumptions precisely and give a proof of the sign of the cross-spectrum.
  2. What exactly "transitions" at Θ = 1?
  3. Under which stationary model is Var_closed ≫ Var_M/M/c/K?
- **Missing:** simulation over s ∈ (1, 2] for Thm 1 (only s = 1.0 is simulated, CL-04).
- **To move to Accept:** one correct, non-trivial theorem with tight assumptions and a matching experiment.
- **Strength:** The renewal-reward framing of on-demand refill is a promising start.

## R4 — Experimental methodology and statistics
**Summary:** Multi-seed simulation and a small real-stack matrix with block-bootstrap CIs.
**Recommendation:** Weak Reject. **Confidence:** 4.
- **FATAL:** none beyond R1's.
- **MAJOR**
  - Real-stack seeds are 1–3 per cell. Stage D's CI crosses 1, yet the paper headlines "40%" (CL-03).
  - Within-run and between-seed CIs are mixed (03 §6).
  - Stage A is omitted, and that is exactly where H4 fails (03 §3).
  - "Pre-registered" is overclaimed: the rule was amended after the simulation (CL-08).
  - Numbers in the text come from neither results version (03 §2).
- **MINOR:** "±" is undefined (it is population std); default seeds don't reproduce Table IV.
- **Hard questions**
  1. Report all 4 stages with ≥ 5 seeds.
  2. What multiple-comparison control was applied across ~40 lifts?
  3. Why was Stage A excluded?
- **Missing:** a power analysis for the staggered vs jitter effect.
- **To move to Accept:** a fully pre-specified analysis, all stages, ≥ 5 seeds, between-seed CIs.
- **Strength:** The bootstrap with Sokal block length is properly implemented.

## R5 — Reproducibility / artifact evaluation
**Summary:** The repo has code, 206 passing tests and raw M1 counts.
**Recommendation:** Weak Reject. **Confidence:** 5.
- **FATAL:** M2 real-stack raw data is gone or invalid, and Fig. 4/Table III cannot be regenerated (03 §1, §9).
- **MAJOR**
  - Not a git repo; no public archive or DOI for code.
  - No LICENSE file.
  - Mixed machines: a 1-CPU sandbox without Docker, and a Windows laptop with Docker (CL-09).
  - Unit tests are used as experiments (R3-018).
- **MINOR:** README test counts (201/205/206); stale submission zips.
- **Hard questions**
  1. Which machine produced each Table II row?
  2. Can one command regenerate every number in the paper?
- **Missing:** a `make paper-numbers` target that writes every macro used in the .tex.
- **To move to Accept:** a public, tagged artifact with one-command regeneration.
- **Strength:** M1 aggregation is byte-exact from raw counts.

## R6 — Caching / key-value stores
**Summary:** Compares TTL policies (identical, jitter, staggered, slot, XFetch, refresh-ahead, coalescing) for stampedes.
**Recommendation:** Weak Reject. **Confidence:** 4.
- **MAJOR**
  - Coalescing beating jitter is expected from single-flight and leases (10 N4).
  - The "Zipf inversion" is tested only at s = 1.0 in simulation (CL-04).
  - Staggering's 3–11× lower backlog is hidden (CL-05).
  - "10.57×" is misattributed (CL-02).
  - "First closed-form threshold" ignores Vattani et al. (R3-035).
- **MINOR:** XFetch δ tuning not reported; in-process single-flight only (no distributed lease).
- **Hard questions**
  1. Does staggering still lose when you measure p99 latency instead of variance?
  2. What does XFetch with tuned β give?
- **Missing:** distributed coalescing (leases) across clients; key-count scaling.
- **To move to Accept:** a clean characterisation of when staggering loses, using the metrics operators care about.
- **Strength:** The Stage D flush experiment is a realistic stress.

## R7 — Performance modelling / queueing
**Summary:** Uses dispersion ratios to detect amplification across tiers.
**Recommendation:** Weak Reject. **Confidence:** 4.
- **MAJOR**
  - R̃ classifies the canonical retry storm as smoothing (R̃ = 0.66, immediate, stable overload; 03 §6).
  - The paper's "stress" stages run at ρ = 0.16 and 0.45 (03 §5).
  - The simulator has unit service time and no service distribution.
  - Lead-time claim contradicted by the repo's own sweep (CL-21).
- **MINOR:** R̃_stream's 10–20 ms detection is impossible at 100 ms ticks (CL-30).
- **Hard questions**
  1. Why is the null for retries G·F + (G − 1)? Doesn't it assume geometric independence?
  2. Show R̃ against utilisation.
- **Missing:** a validation of R̃ against known closed-network results (MVA).
- **To move to Accept:** a metric that is provably 1 under the null and > 1 under retry feedback, shown on a real system.
- **Strength:** The thinning false-positive analysis (V9) is careful.

## R8 — Industry practitioner (SRE, large-scale services)
**Summary:** Formalises known operational advice: jitter TTLs, coalesce, budget retries.
**Recommendation:** Weak Reject. **Confidence:** 4.
- **MAJOR**
  - The novelty over Envoy retry budgets, gRPC throttling, the SRE book's adaptive throttling, and Netflix concurrency limits is not discussed (10 N3).
  - The "four architectural laws" are not new to practitioners.
  - No production trace.
- **MINOR:** Tone ("Supremacy", "violently").
- **Hard questions**
  1. What would an operator change after reading this?
  2. Can R̃ be computed from Prometheus counters today?
- **Missing:** a production or public trace (e.g., Twitter cache traces) replayed through the policies.
- **To move to Accept:** a trace-driven study.
- **Strength:** The bullwhip analogy is a memorable teaching device.

## R9 — Operations research / supply chain
**Summary:** Transfers Lee et al. 1997 batching and rationing to software.
**Recommendation:** Major Revision (as an OR-in-systems paper). **Confidence:** 3.
- **MAJOR**
  - Table I's theorem numbering for Lee et al. is unverified (CL-38).
  - The rationing-game mapping is loose: no allocation rule or shortage gaming.
  - Chen et al.'s lead-time result is misapplied: "quadratic confirmation" from one point (CL-21).
  - Lindner et al. 2010 (bullwhip in cloud) is in the .bib but uncited.
- **MINOR:** Forrester/Sterman cited only decoratively.
- **Hard questions**
  1. Which of Lee's four causes is *not* present in DB pipelines, and why?
  2. Is coalescing really VMI (inventory ownership) or just order consolidation?
- **Missing:** a control-theoretic (z-transform) bullwhip analysis of a retry loop.
- **To move to Accept:** a rigorous mapping table with proofs of which theorems carry over.
- **Strength:** The scheduled-refresh Part A matching Lee's closed form to 3 decimals is neat.

## R10 — Ethics, integrity and scholarship
**Summary:** Checks citations, disclosure and reporting practice.
**Recommendation:** Reject. **Confidence:** 5.
- **FATAL**
  - Fabricated author lists in 3 cited references, and the wrong title/venue/authors for Breakwater (R3-006).
  - Numbers in the paper with no raw source (CL-16, CL-18–CL-22, CL-24).
- **MAJOR**
  - No AI-use disclosure (R3-009).
  - Selective reporting: Stage A, the stable regime, backlog (03 §3).
  - Possible concurrent submission to TMLR (R3-008).
- **Hard questions**
  1. How were the references generated?
  2. Is the TMLR submission withdrawn?
- **To move to Accept:** a full integrity pass; every number traceable to a raw file; disclosure.
- **Strength:** The paper does acknowledge some limits (Stage C n = 1, Stage D CI).

## R11 — Senior generalist / "would I champion this?"
**Summary:** An ambitious cross-domain framing with one solid empirical core (M1 coalescing on a real stack) and much unsupported superstructure.
**Recommendation:** Reject (resubmit after rework). **Confidence:** 4.
- **FATAL:** desk-reject format (IEEEtran, anonymous, DRAFT) (01).
- **MAJOR**
  - It reads like 3 papers (M1 measurement, M2 control, theory), none finished.
  - 8 contributions, most overclaimed (02 Prescreen).
- **Hard questions**
  1. What is the one result you want a reader to remember?
  2. Would you stake the paper on Theorem 1 alone?
- **To move to Accept:** cut to M1 + Theorem 1 + R̃, done rigorously. Move M2 to a second paper with a real testbed.
- **Strength:** The question "where does variance amplify in a cache→pool→DB pipeline?" is good.

---

## Area Chair summary
- **Consensus:** Reject (5 Reject, 5 Weak Reject, 1 Major Revision, 0 Accept).
- **Decisive issues**
  1. Unsupported M2 real-stack table, plus a design that cannot test the claim.
  2. Fabricated references.
  3. The headline BullwhipGuard claim contradicted by the paper's own data.
  4. Theorems unproven or wrong.
  5. Format desk-reject.
- **What survives:** the M1 real-stack coalescing measurement (Stages B/C/D, reproducible from raw counts), the R̃ thinning-normalisation idea with its validation suite, and the Zipf-inversion observation as a conjecture worth pursuing.
- **AC recommendation:** Reject. Encourage a narrowed resubmission after a real M2 testbed exists. Under PVLDB rules a research-track reject triggers a one-year embargo on resubmitting the same work, so **the author should not submit this version at all.**
