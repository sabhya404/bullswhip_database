# 05 — Fix Roadmap (STEP 5)

**How to read this.**
- Priority 1 is required before *any* submission.
- Priority 2 is required for a top venue (VLDB/SIGMOD/OSDI-class).
- Priority 3 is polish.
- Effort assumes one person who knows the code, with M = person-days of work, not counting machine time. Machine time is listed separately where it dominates.
- References point to `01` (A#, M#), `02` (R#-F/M/m) and `03` (C-#).

This file is a plan only. Nothing in the project was changed.

---

## Priority 1 — Must fix (otherwise the paper makes false or unsupported claims)

| # | Fix | Addresses | Effort | Done when |
|---|---|---|---|---|
| P1.1 | **Withdraw Conjecture 1 and contribution 4 as stated.** Remove the "deterministic staggering is worse" claims from the abstract, l.55, l.140, l.257, the conclusion (l.276) and the README. Replace them with "the *rank-ordered round-robin* assignment is worse than jitter; balanced assignments that separate popular keys are better" only after P1.2. | A11–A13, A26, A29; R5-F1, R4-F1; C-1 | 0.5 M | No sentence claims anything about "deterministic staggering" in general. |
| P1.2 | **Factorial M1 sweep** over five factors (see the design below). | C-1, C-21; R4-F1, R3-M3 | 2 M + about 1–2 machine-days (pure Python; vectorise or use numba) | A table or heatmap of var/jitter and backlog/jitter for every assignment × L_f × s, with between-seed CIs. |
| P1.3 | **Fix or delete the testbed "staggered" policy.** Make "staggered" a persistent per-key phase (the existing `slot` logic, `tb.py:178–183`), with phases spread over the full TTL rather than `int(R)` = 4 phases. Add an `identical` control to Stage D. Delete the README line "On the real stack (Stage D, 2 seeds), staggered TTLs gave 1.40×…". | C-2, C-3; R6-F1; A14 | 0.5 M code + re-run | Stage D has identical, jitter, staggered (persistent) and slot cells on one machine. |
| P1.4 | **Fix the load-generator RNG.** Pre-generate the arrival schedule (time, key) per seed from a dedicated `SeedSequence` child before dispatch. Give each worker thread its own generator for jitter and xfetch draws. Assert equal `n_requests` across policies for the same seed. | C-6, C-13; R4-F2; A16 | 1 M | All policies with the same seed have identical L0 key/time streams (a checksum stored in `meta.json`). |
| P1.5 | **Disentangle coalescing.** Run the 2 × 2 design {identical, jitter} × {no coalesce, coalesce} in every stage and in simulation. Report the effect of coalescing at fixed TTL policy. | C-4, C-5; R1-M2; A7 | 0.5 M + re-run | The abstract's coalescing number compares jitter vs jitter+coalesce (or identical vs identical+coalesce), stated explicitly. |
| P1.6 | **Re-run the real stack on one machine with one code version.** Pin all images by digest. Record versions, a code hash, the applied pool (`SHOW CONFIG`) and the client–server clock offset per run. Raise on a `set_pool_size` failure. Use ≥ 5 seeds per cell. | C-10, C-31, C-32; R6-M2, R6-M3, R2-M1; A9 | 1.5 M + about 2 machine-days (≈ 40 cells × 5 seeds × 3 min) | `meta.json` holds `pool_applied`, versions, code hash and clock offset. The `[AUTHOR]` note at l.158 is resolved. |
| P1.7 | **Pre-register the analysis and the validity rule** (e.g., on OSF) before P1.6. Report every excluded run as an outcome row (backend rate, completed requests, lag), not only as a footnote. | C-11; R4-F2, R4-M3; A8 | 0.5 M | A link to the pre-registration. The excluded runs appear in a table. |
| P1.8 | **Fix Figure 2.** Draw a per-panel legend, use a fixed policy→colour map, and take titles from the actual ρ. Check every curve against Table III. | C-30; M-9, M-10 | 0.25 M | Every curve in every panel is labelled correctly. |
| P1.9 | **Stop selective reporting.** Report the random and periodic workloads in Table IV, including immediate retries at 79.2% for λ = 60 random. Report R̃ = 24.63 for `retry_budget` at λ = C. Disclose that `load_shedding` ≡ `fail_fast`, or fix its threshold. | A4, A19–A20; C-26; R4-M2 | 0.5 M | Every computed diagnostic of the M2 matrix appears in the paper or its appendix. |
| P1.10 | **Resolve the internal contradiction** between l.194 ("permanent overload … not a useful regime") and Table VI. Either drop Table VI, or replace it with a regime the paper considers meaningful (e.g., periodic λ oscillating across C). | A19 | 0.25 M | No table relies on a regime the text calls uninformative. |
| P1.11 | **Correct the metric statements.** Remove "classified as smoothing" for a point estimate (l.104), or compute the bootstrap interval. State that R̃ is mean-blind. Fix the retry null (σ_K² from per-request attempt counts, lag-aware window) or drop the retry use of R̃. | A6; C-25, C-28; R5-M3 | 1 M | R̃ for retries is computed with the correct null, and the paper says what R̃ cannot see. |
| P1.12 | **Correct the layer definitions** (L2 = client dispatch, L3 = statement start on the server clock), or change the instrumentation to match the stated definitions (P2.4). | A28; C-7; R2-M2 | 0.25 M (text) | l.95 matches the code. |
| P1.13 | **Make the provenance consistent.** Move the V9 output to `results_v3/` and read it from there. Regenerate the configs from the run metadata. Fix the `requirements.txt` title. Remove the empty `A/jitter_stable_s4`. Resolve the five `[AUTHOR]` markers. | C-14, C-33, C-35; A27 | 0.5 M | `check_paper.py` also checks that every macro source lies under `results_v3/`. |

**Design for P1.2 (factorial M1 sweep).**

| Factor | Levels |
|---|---|
| Phase assignment | rank-RR (`k mod R`, current); ×17 (`17k mod R`, any multiplier coprime to R); golden ratio; random-once; persistent slot; greedy-by-load |
| L_f | 1, 2, 4 |
| J (jitter width) | 2, 4, 8 |
| R (TTL) | 20, 40, 80 |
| λ / pooler capacity | 0.5, 0.75, 0.95 of saturation |
| s (Zipf) | 0.8 … 2.0 |

Use common random numbers (requests from a dedicated stream) and ≥ 5 seeds. Report variance, peak backlog and p99 backlog.

**Priority-1 total:** ≈ 9 M of person effort and ≈ 3–4 machine-days.

---

## Priority 2 — Required for a top-tier venue

| # | Fix | Addresses | Effort |
|---|---|---|---|
| P2.1 | **A real database workload.** Use YCSB-B/C or TPC-C/TPC-H-lite reads on a dataset larger than `shared_buffers` (e.g., 10–50 GB). Include cold-cache stampedes and a write mix. Report `pg_stat_statements`, buffer hits/reads, lock waits and PgBouncer `SHOW POOLS` wait times. | R2-F1, R2-M2, R2-M4 | 5–8 M + about 3 machine-days |
| P2.2 | **A controlled utilisation sweep.** Fix λ, s, the machine and the table, and vary the pool size or statement cost so that ρ ∈ {0.2, 0.4, 0.6, 0.8, 0.95}. Use ≥ 5 seeds per point and report the coalescing benefit against ρ with CIs. This replaces the confounded A-vs-B comparison. | A8, R2-F2, R4-F2 | 2 M + about 2 machine-days |
| P2.3 | **A real-stack retry experiment** with load-dependent latency (the real workload from P2.1), an end-to-end client deadline, the same statement on retry, and server-side cancellation on/off. Show trigger → collapse → recovery or non-recovery on hardware, or drop M2 from the paper. | R1-F1; paper l.251 | 5–7 M |
| P2.4 | **Correct instrumentation.** Record client-side completion (L3) and pooler wait (from PgBouncer stats), use a single clock domain, and report the offset. | C-7, C-8; R1-M5 | 1.5 M |
| P2.5 | **Fair M2 baselines.** Add three things: (a) a server that drops attempts whose client deadline has passed (one check before service); (b) bounded queues; (c) windowed/decaying retry budgets (Finagle-style ratio over a sliding window, Envoy retry budget, gRPC retry throttling with token ratio and threshold, AWS SDK adaptive retry). Ablate BullwhipGuard: replace the R̃ signal with queue length and with a constant low β, and log `dynamic_beta` and the remaining quota per tick. | C-22–C-24; R1-M3, R7-M2; A21 | 4 M |
| P2.6 | **Faithful or renamed controllers.** Implement CoDel's interval/target control law and Breakwater's credit protocol, and validate them against figures in the original papers. Otherwise rename them to "queue-length head-drop", "probabilistic admission" and "AIMD credit". | R3-M2 | 2–3 M (or 0.25 M to rename) |
| P2.7 | **A coupled M1+M2 pipeline.** In simulation make refetch latency depend on pooler/DB queueing (fix C-19) and let client timeouts retry cache misses. On hardware, run one experiment with both a TTL cache and retries. Show a pipeline interaction, such as a stampede triggering a retry storm, that neither mechanism shows alone. This is the experiment that would justify the "jointly" novelty. | R1-M4; A23; C-19 | 5–8 M |
| P2.8 | **R̃ validation with power.** Use nulls with AR(1)-Cox and MMPP upstreams, estimated cF2 re-estimated inside the bootstrap (fix C-17), and ≥ 1,000 reps under the stated 1.05/0.95 rule. Draw power curves against injected batching of known size and against injected retry clustering. Compare against simple baselines: the raw Fano factor of L2, the variance ratio, and the peak-to-mean. | C-15–C-17; R4-M1 | 3 M |
| P2.9 | **Theory: optimal phase assignment under on-demand refill.** Model hot keys as cycles R + L_f with fixed relative offsets. Write the per-tick variance as variance plus the cross-covariance of overlapping stampede windows, and derive the assignment that minimises it, e.g. maximising the minimum phase gap between keys weighted by λ_i·λ_j. Prove at least a special case (two classes of keys, or top-m keys with L_f ≥ 2). Validate it against the factorial sweep (P1.2) and against the renewal-based TTL-cache models. This could become the paper's real novel result. | R5-F1, R5-M1, R5-M2 | 8–15 M (research risk) |
| P2.10 | **Validate the simulator against an independent model.** Compare the on-demand miss rate and per-key miss-interval distribution with renewal-theoretic TTL cache results (Jung et al. 2003, Fofack et al., Berger et al. – verify citations). Drop the circular "reproduces (1)–(3)" claim for refresh mode. | C-18; R5-M2 | 2 M |
| P2.11 | **Distributed coalescing.** Run ≥ 4 load-generator processes and compare per-process single-flight with Redis-lease coalescing (lease TTL, lease-miss rate). | R1-M1 | 3 M |
| P2.12 | **Networking realism.** Add `tc netem` RTT/jitter/loss between client, Redis and PgBouncer (RTT ∈ {0.5, 5, 50} ms). Use a proper open-loop generator (wrk2 / Lancet / a multi-process Python generator) and report the delivered L0 Fano factor per run. | R3-M1, R3-M4; C-9 | 3–4 M |
| P2.13 | **Related work.** Add the following, all verify before citing: analytical TTL-cache models (Jung, Berger & Balakrishnan; Fofack, Nain, Neglia & Towsley; Berger et al.; the Che approximation); production retry control (Finagle RetryBudget, Envoy, gRPC retry throttling, AWS SDK adaptive retry); bullwhip/oscillation work in autoscaling and microservices (search needed). Compare experimentally with Mehan & Saluja on one shared scenario. | R7-M1–M4 | 2–3 M |
| P2.14 | **Venue formatting.** Use the PVLDB template and check the anonymity rules of the 2027 call. | 04 | 0.5 M |

**Priority-2 total:** ≈ 45–65 M. P2.9 carries research risk.

---

## Priority 3 — Polish

| # | Fix | Addresses | Effort |
|---|---|---|---|
| P3.1 | Use vector figures (PDF/PGF) instead of PNG, compile with pdflatex, and check the page limit and overfull boxes. | R6-m5 | 0.5 M |
| P3.2 | Fix the bib: `brooker2015timeouts` should be `@misc` with year 2019 and the key renamed. Verify the `heiss1991adaptive` authors and Lee et al.'s theorem numbering (`[AUTHOR]` l.83). | R7-m1, R7-m2, R5-m2 | 0.25 M |
| P3.3 | Compute the success rate over the analysed span only (C-27). Use the sample SD (ddof = 1) and report n everywhere (C-28). Use the common seeds 101–105 in the sensitivity sweeps, and sweep C/λ across 1 (C-29). | C-27–C-29; R4-M5 | 0.5 M |
| P3.4 | Remove or fix `testbed/tb_m2.py` (load-independent failure, C-34), so the artifact does not ship a known-invalid experiment. | C-34 | 0.5 M |
| P3.5 | Add a LICENSE, a Zenodo DOI and a Dockerfile for the load generator. Write a top-level `REPRODUCE.md` that does not depend on `HANDOFF_PROGRESS.md`. | R6-m4; `[AUTHOR]` l.279 | 1 M |
| P3.6 | Complete the AI-use statement (`[AUTHOR]` l.282): which tasks, and confirmation that the derivations, results and references were checked by the author. | l.282 | 0.25 M |
| P3.7 | Either evaluate `StreamingDispersionTracker` as a detector (delay, FPR, power) or remove it from the paper (l.106). | l.106 | 1–2 M or 0.1 M |
| P3.8 | Calibrate the tick length to real time (state what a tick represents), or run M1 in continuous time. | R3-M3, R1-m2 | 1–2 M |

---

## New experiments, proofs and baselines (consolidated checklist)

**Experiments**
- [ ] Factorial M1 sweep: phase assignment × L_f × J × R × load × s (P1.2).
- [ ] Real-stack M1 re-run on one machine, ≥ 5 seeds, paired arrival streams, including an identical control in Stage D (P1.3–P1.6).
- [ ] 2 × 2 coalescing design (P1.5).
- [ ] ρ sweep at fixed workload (P2.2).
- [ ] Real DB workload, larger than memory (P2.1).
- [ ] Real-stack retry / metastability with deadlines and cancellation (P2.3).
- [ ] Coupled cache + retry pipeline, in simulation and on hardware (P2.7).
- [ ] Network RTT / loss sweep with a proper open-loop generator (P2.12).
- [ ] Distributed coalescing with leases (P2.11).

**Proofs / analysis**
- [ ] Phase-assignment covariance analysis and optimal assignment (P2.9).
- [ ] Correct, lag-aware R̃ null for retries (P1.11).
- [ ] Simulator validation against renewal-theoretic TTL-cache models (P2.10).
- [ ] A high-probability bound for the coalescing state, or restate it as an expectation (R5-M4).

**Baselines**
- [ ] Deadline-dropping server; bounded queue (P2.5).
- [ ] Windowed retry budget, Envoy budget, gRPC throttling, AWS adaptive retry (P2.5).
- [ ] Faithful CoDel / Breakwater, or renamed (P2.6).
- [ ] BullwhipGuard ablations: queue-length signal and constant β (P2.5).
- [ ] Metric baselines for R̃: raw Fano, variance ratio, peak-to-mean (P2.8).
- [ ] PgBouncer `query_wait_timeout` / `reserve_pool` as DB-side admission (R2-M4).

## Suggested order of work

1. P1.1, P1.8, P1.9, P1.10, P1.12 and P1.13. These are text and figure fixes, about 2 M.
2. P1.2, the factorial sweep. It decides what, if anything, the staggering story becomes.
3. P1.4 then P1.3, P1.5, P1.6 and P1.7. Fix the code, pre-register, then re-run once on one machine.
4. Decide the paper's identity:
   - **(A)** A modelling paper on phase assignment: P2.9 + P2.10 → MAMA / MASCOTS / Performance.
   - **(B)** A systems paper on cache–retry coupling: P2.1, P2.3, P2.7 → ICPE, then VLDB/SIGMOD with P2.2, P2.4, P2.5.
   Trying to be both is part of why the current draft has no single result that holds up.
