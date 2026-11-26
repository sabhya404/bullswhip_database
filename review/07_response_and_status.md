# 07 — Response to the review and status of each item (17 Oct 2026)

This file records what was done about review files 01–05, item by item, and with what evidence. It was written after the work, not before it.

## Scope

The author set these rules for this round:
- **01 claim audit:** resolve the important priority items; minor ones later.
- **02 reviews:** fix the genuine FATAL issues.
- **03 code audit:** fix FATAL and MAJOR; leave MINOR.
- **04 meta review:** priority-one fixes.
- **05 roadmap:** Priority 1 only (P1.1–P1.13).
- **M2 (retries) is deferred** in full ("we will fix M2 later").
- **No hard-coded or invented results.** Where a fix needs data that does not exist yet, this file says so.

Status words:
- **Fixed:** done, with the evidence named.
- **Partial:** part done; what is missing is stated.
- **Disclosed:** not fixed; the paper now states the limitation.
- **Deferred (M2):** postponed by the author's decision.
- **Not done:** with the reason.

Every number below comes from a file in `results_v3/`. The paper uses the same numbers through `docs/paper/numbers.tex`, and `experiments/check_paper.py` now also checks that every macro's source lies under `results_v3/` and exists.

## What changed, in one list

1. **Conjecture 1 and "staggering is worse than jitter" are withdrawn** (paper, abstract, contributions, conclusion, README). They are replaced by a factorial result:
   - **Setup.** `experiments/run_m1_phase_factorial.py` covers 7 assignments × L_f {1, 2, 4} × R {20, 40, 80} × s {0.8 … 2.0}: 45 settings, 5 seeds, common random numbers.
   - **Round-robin `k mod R`.** Worse than jitter in 30/30 settings with L_f ≥ 2 (variance ratio 1.09–1.89). Better in 14/15 settings at L_f = 1 (0.86–0.98), but with a higher p99 backlog in 43/45 settings.
   - **`17k mod R`.** Lower variance in 43/45 settings and higher in none (0.63–0.98).
   - **Golden-ratio sequence.** Lower variance in 44/45 settings and higher in none (0.64–0.98). Both balanced assignments also lower the peak and p99 backlog in 44–45/45 settings.
   - **Random-once.** Never distinguishable from jitter in variance.
   - **Sources.** `results_v3/simulation/m1_phase_factorial.{json,md}`, paper Table "factorial".
2. **Coalescing is now reported at a fixed TTL policy.**
   - **Simulation.** `experiments/run_m1_coalesce_2x2.py`, common random numbers. jitter+coalesce / jitter = 0.121 at s = 1 (an 88 % reduction); identical+coalesce / identical = 0.041 (96 %). The old confounded figure (identical+coalesce / jitter = 0.126, 87 %) is kept only next to these two, and labelled as confounded.
   - **Real stack.** identical+coalesce / identical:
     - Stage B: 0.25 (0.20–0.29, 3 seeds).
     - Stage C: 0.26 under random arrivals and 0.22 under periodic arrivals.
     - Stage D (slot+coalesce / slot): 0.24.
     - Stage A: 0.80 (2 seeds, one of them unpaired).
   - **Wording.** The abstract quotes 74–78 % for the low-utilisation stages and 20 % for Stage A. It also says Stage A differs in seven factors, so the difference is not attributed to ρ.
3. **The R̃ decision rule was re-validated** (`experiments/run_rt_validation.py`, 506 s; `results_v3/simulation/rt_validation.{json,md}`).
   - **Design.** 18 null pipelines:
     - inputs: Poisson, AR(1)-Cox and MMPP;
     - mechanisms: thinning at m = 0.3 and m = 0.1, and Poisson fan-out;
     - lengths: 1,340 and 4,000 ticks.
     Each has 1,000 replications, with cF2 supplied three ways (oracle, plug-in, re-estimated per resample) and the paper's 1.05 margin.
   - **False-positive rate.** At most 0.002 at window 1. At most 0.019 at the run's own peak (Wilson upper bound 0.029). Without the margin it reaches up to 0.037.
   - **Power.** Under pair batching at constant mean with a Poisson input:
     - true R̃ = 1.10: detected in 21 % of runs;
     - true R̃ = 1.18: 86 %;
     - true R̃ = 1.40: 100 %.

     Under the Cox input the same batching gives a lower R̃ (median 1.07 at p2 = 0.1) and 14 % power.
   - **Per-resample vs fixed cF2.** Re-estimating cF2 per resample makes no material difference at these sample sizes. Both options are now in `ampmetric.bootstrap_ci(cF2_fn=…)`.
4. **Which v1 real-stack comparisons are paired** was checked from the raw counts (`testbed/check_pairing.py`; `results_v3/realstack/pairing_check.{json,md}`).
   - **Stages B and D.** Every same-seed run has the jitter run's arrival schedule (26/26; per-tick L0 correlation ≥ 0.97).
   - **Stages A and C.** No jitter run shares the stream (correlation ≤ 0.09 under stable and random arrivals). Identical and identical+coalesce share one stream in 8 of 9 cases; the exception is A seed 1, whose coalesce run comes from the other machine.
   - **In the paper.** These facts are in the text and in the Table III caption.
5. **Real-stack reporting.**
   - **Excluded runs.** The four excluded runs are a table of outcomes: lag p99, lost requests, backend/s, lookups.
   - **Table III.** Its "R̃ lift" is now per seed, mean (range). Previously it was the first seed only, with a cross-run "bound".
   - **Markers.** † marks cross-session pairs. The legacy "staggered" row is starred and explained; its 1.40× is withdrawn.
   - **Figure 2.** Now `figure*`, with per-panel legends, a fixed policy colour map and ρ in the titles.
   - **The H4 "pre-stated rule" paragraph** was removed.
6. **The v2 re-run is specified** before any v2 data exist, in `testbed/PREREGISTRATION_runs_v2.md`.
   - **Code.** `tb.py`, `run_matrix.py` and `aggregate_v2.py` are hashed in that file; the hashes still match as of this writing.
   - **Recorded per run.** Arrival schedules are pre-generated and hashed; expiry uses the client clock; the applied pool comes from `SHOW CONFIG`; the clock offset, a `SHOW POOLS` sampler and the code hash are stored.
   - **Stack.** All three images are pinned by digest.
   - **Design.** Single-factor stages L / H (pool 5 only) / F (flush only), 70 cells × 5 seeds.
   - **Status.** Run on 17 Oct 2026 (70 runs, 60 valid). Not public before the runs. Now reported in the paper (Section "Second round"); the details are under "Not done" below.
7. **Text corrections.**
   - **Layer definitions (l.95)** now match the testbed: L2 is client dispatch; L3 is the statement start on the server clock.
   - **Circularity (l.83).** The refresh-mode agreement with Lee's formulas is now described as a check of the windowing code only.
   - **Resamples.** B = 200 on the testbed and 100 in the simulation matrix (the old text said 500).
   - **R̃ is mean-blind.** Now stated in the text.
   - **"Classified as smoothing" (l.104)** is now "a point estimate (no interval was computed)", with the two reasons.
   - **The M1 open-loop limitation (C-19)** is stated in the M1 section and in the limitations.
8. **Provenance and housekeeping.**
   - **V9 source.** The V9 output is now written into `results_v3/simulation/validation_results.*` and read from there. It is identical to the old file.
   - **`check_paper.py`** checks macro provenance.
   - **Configs.** `config/testbed_m1.json`, `simulation_m1.json` and `system_env.json` were corrected to match the runs actually made: stage names give ρ, Stage C seeds 1–3, M1 seeds 101–105, and the recorded stack versions.
   - **`requirements.txt`** has the current title.
   - **`src/m1sim.py`** docstrings were updated (stagger maps, CRN, open-loop pooler).
9. **Checks.**
   - `python run_tests.py`: 214 checks, exit 0, 91 s (`results_v3/run_tests_2026-10-17b.log`).
   - `python experiments/paper_numbers.py`: 1,073 macros written (864 before the v2 results were added).
   - `python experiments/check_paper.py`: OK, 126 macros used.
   - `docs/paper/paper_revised_overleaf.zip` was rebuilt.
   - **Not compiled.** No LaTeX compiler is installed in this environment, so the PDF was not built here. Compile on Overleaf and check the three tables wrapped in `\resizebox` (factorial, Table III, excluded runs).

## 05 — Fix roadmap, Priority 1

| Item | Status | Evidence / what is missing |
|---|---|---|
| P1.1 Withdraw Conjecture 1 / contribution 4 | **Fixed** | Conjecture environment removed. Abstract, contributions, §Analytical notes, §M1 sim, related work, conclusion and README rewritten after P1.2, as the roadmap asks. No sentence claims anything about "deterministic staggering" in general. |
| P1.2 Factorial M1 sweep | **Partial** | Varies assignment (rank-RR, ×17, golden, random-once, identical, jitter J = 2/4/8) × L_f × R × s × pooler utilisation (0.5/0.75/0.95), with between-seed CIs. **Not varied:** request rate λ, N, a persistent-slot or greedy-by-load assignment. The paper states this. |
| P1.3 Fix the testbed "staggered" policy | **Partial** | Code: legacy "staggered" is documented as warm-up-only. `slot` (persistent, rank-RR) and `slot-x17` (persistent, ×17) are available, and v2 has an identical control in every stage. README line "1.40×" deleted; the paper withdraws the row. **Data:** v2 stage F (flushes, with identical control) now exists: slot-x17 / slot 0.94 [0.80, 1.11], slot / jitter 0.96 [0.82, 1.14], both not distinguishable. These data are now in the paper (second-round tables). |
| P1.4 Fix the load-generator RNG | **Fixed (code)** | Arrival schedule pre-generated per seed, `schedule_sha256` in `meta.json`, separate request/policy generators. Smoke test: same schedule hash (11,911 requests) for two policies. v1 data cannot be repaired; `check_pairing.py` documents which v1 pairs are real. |
| P1.5 Disentangle coalescing | **Fixed (sim) / Partial (real stack)** | Sim 2 × 2 done. Real stack: identical vs identical+coalesce is reported in every stage (paired except A s1). jitter+coalesce cells exist in v2 but have not been run. |
| P1.6 Re-run on one machine | **Not done (needs approval)** | Code and pinning done (digests, versions, code hash, `SHOW CONFIG` pool, clock offset per run). The ≈ 3.2 h campaign has not been run: it needs the author's machine time and, first, a public upload of the pre-registration file. |
| P1.7 Pre-register; excluded runs as outcomes | **Partial** | The file is written and hashed; the excluded runs are a paper table. **Missing:** a public, timestamped upload (OSF or similar). Only the author can do that, and the paper says "not yet made public". |
| P1.8 Fix Figure 2 | **Fixed** | Per-panel legend, fixed colours, titles from ρ; checked against Table III. Now `figure*`. |
| P1.9 Stop selective reporting (M2) | **Deferred (M2)** | — |
| P1.10 l.194 vs Table VI (M2) | **Deferred (M2)** | — |
| P1.11 Correct the metric statements | **Partial** | Fixed: "classified as smoothing" removed; mean-blindness stated; FPR/power study added. **Deferred (M2):** a correct retry null. |
| P1.12 Correct the layer definitions | **Fixed (text)** | l.95 now matches `tb.py`. v2 also records L4 (client completion) and PgBouncer `SHOW POOLS`. |
| P1.13 Provenance | **Partial** | Fixed: V9 output read from `results_v3/`; provenance check in `check_paper.py`; configs and `requirements.txt` corrected. **Open:** `testbed/runs/A/jitter_stable_s4/` is empty but could not be deleted here (access denied); it is documented in the README, so delete it by hand. **Open:** the `[AUTHOR]` markers need the author: AI-use wording, Lee et al. theorem numbering, the public archive and license, and the v2 run. |

## 03 — Code audit, FATAL and MAJOR

| Item | Severity | Status | Evidence |
|---|---|---|---|
| C-1 rank-RR is one assignment | FATAL | **Fixed** | `CacheCfg.stagger_map` (rank_rr, coprime, golden, random_once); factorial sweep; claims restricted. |
| C-2 4 warm-up phases | FATAL | **Fixed (claim) / Partial (data)** | Row withdrawn and explained; `slot` / `slot-x17` for v2. |
| C-3 no identical control in D | FATAL | **Partial** | v2 stage F has identical, jitter, slot and slot-x17. Not run yet. |
| C-4 coalesce vs jitter (real stack) | MAJOR | **Fixed** | Fixed-TTL contrasts (`_coalescing_fixed_ttl`); v2 has the 2 × 2. |
| C-5 SimCoalRed confound | MAJOR | **Fixed** | 2 × 2 in simulation; the old figure is labelled as confounded. |
| C-6 shared RNG | MAJOR | **Fixed (code)**; v1 pairing documented | See P1.4 and `pairing_check.md`. |
| C-7 L2/L3 definitions, two clocks | MAJOR | **Fixed (text), Partial (instrumentation)** | Text corrected; v2 adds client completion, `SHOW POOLS` sampling and clock offset. |
| C-8 expiry on the server clock (suspected) | MAJOR if skewed | **Fixed (code), Disclosed (v1)** | v2 expiry uses the client clock; smoke offset 0.25–0.52 ms. The v1 offset was not recorded, and the paper says so. |
| C-9 single-process generator | MAJOR | **Partial** | Delivered L0 Fano factor now reported (0.95–1.11 in valid stable runs); the limitation is stated. A multi-process or compiled generator (P2.12) is not done. |
| C-10 swallowed pool errors (suspected) | MAJOR | **Fixed (code); suspicion not confirmed** | `set_pool_size` raises and reads back `SHOW CONFIG`; `pool_applied` is stored. Stage C log: no warning, pool 24. |
| C-11 post-hoc validity filter | MAJOR | **Partial** | Excluded runs are reported as outcomes; the paper says the rule was set after the first runs. v2 fixes the rule in advance (pending public upload). |
| C-12 first-seed lift / cross-run bound | MAJOR | **Partial** | Per-seed lift, mean (range); the caption says it is not a CI. A paired bootstrap across seeds is not done (2–3 seeds; v2 has 5). |
| C-13 unpaired ratios | MAJOR | **Partial** | Disclosed with evidence; coalescing is now reported on paired comparisons; v2 fixes it. |
| C-16 V9 too weak | MAJOR | **Fixed** | `run_rt_validation.py` (see above). |
| C-17 cF2 fixed in the bootstrap | MINOR/MAJOR | **Fixed (option) / measured** | `bootstrap_ci(cF2_fn=…)`; no material difference measured. `tb.py` still uses the plug-in value, which is now justified by that measurement. |
| C-18 refresh mode circular | MAJOR | **Fixed (claim)** | The claim was rewritten. An independent validation against TTL-cache models (P2.10) is not done. |
| C-19 M1 open loop | MAJOR | **Disclosed** | Stated in §M1 sim, the Fig. 1 context and the limitations. A closed-loop model is not built. |
| C-21 skew sweep only | MAJOR | **Fixed** | Factorial sweep. |
| C-22–C-26, C-29 | MAJOR | **Deferred (M2)** | — |
| C-30 Figure 2 labels | MAJOR | **Fixed** | Regenerated figure. |
| C-32 v1 B/D from older code | MAJOR | **Disclosed / Partial** | v2 stores a code hash per run; v1 cannot be regenerated by the current code. The v2 re-run is the remedy. |

MINOR items left for later, as instructed: C-14 (done anyway as part of P1.13), C-15 (the new study tests the stated rule), C-20, C-27, C-28, C-31 (done anyway: images pinned), C-33, C-34, C-35 (done anyway, as part of P1.13).

## 02 — Reviewer FATAL issues

| Item | Status | Note |
|---|---|---|
| R1-F1 retry half has no system evidence | **Deferred (M2)** | Unchanged in this round. |
| R2-F1 no database workload (`pg_sleep`) | **Disclosed, not fixed** | Needs a real query workload (roadmap P2.1, not Priority 1). It remains a likely rejection reason at a database venue. |
| R2-F2 pooler not exercised; Stage A confounded | **Partial** | The causal ρ reading was removed. The v2 design varies the pool alone (stage H). A ρ sweep (P2.2) is not done. |
| R4-F1 M1 headline is one design choice | **Fixed** | Factorial sweep; headline replaced. |
| R4-F2 confounded, unpaired, post-hoc real-stack results | **Partial** | Fixed-TTL coalescing contrasts, the pairing check and excluded runs as outcomes are done. The v2 re-run is pending. |
| R5-F1 counterexample to Conjecture 1 | **Fixed** | Conjecture withdrawn. The ×17 / golden result is reproduced and generalised in the factorial. |
| R6-F1 broken "staggered" policy | **Fixed (claim) / Partial (data)** | See C-2 and C-3. |
| R7-F1 no contribution survives | **Partial** | Contributions rewritten to what the data support: a validated metric with a measured FPR and power; the phase-assignment factorial; coalescing at a fixed TTL policy. Whether that is enough novelty is the reviewers' call. |

## 01 — Claim audit, priority items

| Claim | Status |
|---|---|
| A3 FPR from an oracle, weak test | **Fixed** (C-16 study; the abstract now quotes it). |
| A6 "classified as smoothing" | **Fixed (text)**; the retry null is deferred (M2). |
| A7 coalescing confound | **Fixed** (C-4, C-5). |
| A8 causal ρ reading | **Fixed** (removed; the seven confounds are named). |
| A9 "reproducible" | **Partial** (the word is now "first-round … preliminary"; v2 pending). |
| A10 Stage C pool (suspected) | **Not confirmed**: no warning in the log and pool 24 recorded; v2 stores `pool_applied`. |
| A11–A13, A26, A29 staggering claims | **Fixed** (withdrawn and replaced by the factorial). |
| A14 real-stack "staggered" 1.40× | **Fixed** (withdrawn). |
| A16 "paired by seed" | **Fixed (claim)**; evidence in `pairing_check.md`. |
| A17 circular refresh-mode check | **Fixed (text)**. |
| A25 "agree in direction" | **Fixed (text)**: now limited to coalescing and identical TTLs. |
| A27 numbers not all from `results_v3/` | **Fixed**. |
| A28 layer definitions | **Fixed (text)**. |
| A4, A18–A22 | **Deferred (M2)**. |
| A1, A2, A5, A23 | Unchanged. They concern the workload (P2.1), the M2 mapping (deferred) and novelty framing; A5 is acknowledged in the text. |

## 04 — Meta review, top reasons

1. **The headline is false.** **Fixed** (R5-F1, R4-F1).
2. **Real-stack evidence is not causal or is mislabelled.**
   - Mislabelling fixed: staggered, coalesce, pairing, excluded runs.
   - The causal ρ claim removed.
   - The causal re-run is specified but not run.
3. **No database or pooler behaviour.** **Not fixed** (P2.1); the layer text is corrected and the limitation stated.
4. **Retry results by construction.** **Deferred (M2)**.
5. **No novelty / selective reporting.**
   - M1 side: excluded runs reported; the R̃ power study added.
   - M2 omissions (λ = 60 random, R̃ = 24.63): **Deferred (M2)**.

## Not done in this round, and why

- **v2 real-stack campaign (P1.6): run, analysed and reported in the paper.** It is listed here because the pool-5 part could not be estimated.
  - **In the paper.** It is a new subsection, "Second round (specified in advance)", with three generated tables (`tab_v2_contrasts`, `tab_v2_policies`, `tab_v2_excluded`) and the v2 figure. Every number is a `\VTwo…` macro from `results_v3/realstack_v2/`. The abstract, contribution 3, the limitations and the conclusion are updated.
  - **Deviation D-3.** The descriptive onset diagnostic (`testbed/v2_overload_onset.py`) was added after the results and is labelled as such in the paper.
  - **How it was run.**
    - Started on 17 Oct 2026 at 08:38 at the author's request, **before** the pre-registration file was uploaded publicly (deviation D-1). The file's SHA-256 at the start (`73fc3cca…891ab`) is in `results_v3/realstack_v2_campaign.log`, and removing the Deviations entries reproduces it. The paper must say "specified in advance in a repository file", not "registered".
    - At 09:34 a Windows Update restart killed cell 20 (`L/slot-x17_stable_s2`), which had written no data. It was run once more after the stack was checked (deviation D-2). The campaign finished at 22:00.
    - Analysis: `python testbed/aggregate_v2.py` (hash unchanged) → `results_v3/realstack_v2/`. 70 runs, 60 valid.
  - **Against the predictions.**
    - **P-1** (pool 24, jitter+coalesce / jitter): 0.28 [0.25, 0.32], "lower", as predicted.
    - **P-3** (pool 24, coalesce / identical): 0.24 [0.21, 0.27], "lower", as predicted. This matches v1 (0.18–0.31).
    - **P-2, P-4 (pool 5) and the interaction: not estimable.**
      - All 10 pool-5 runs without coalescing are invalid (p99 dispatch lag about 200 s).
      - Starting about one TTL (4.1–4.4 s) after the warm-up fill, PgBouncer held 155 waiting clients for the rest of the run. Backend throughput was pinned at the pool's capacity (49 requests/s), and G rose from 0.07 to 0.28–0.32.
      - All 10 coalescing runs at pool 5 are valid (at most 8 waiting).
      - Per the plan, this overload is itself the result. The variance ratios that include invalid runs (≈ 9–10) are meaningless, because a saturated pool dispatches at a constant rate.
    - **P-5** (pool 24, slot-x17 / slot): 1.05 [0.80, 1.39], not distinguishable. The prediction "≤ 1, possibly not distinguishable" is met only in its second part: the point estimate is above 1. Per seed the ratios are 1.15, 0.76, 1.39, 1.07 and 1.00. The seed-2 pair, the one split by the restart, is the lowest.
    - **P-6** (flushes, slot-x17 / slot): 0.94 [0.80, 1.11], not distinguishable (no prediction).
    - **Secondary contrasts.** identical / jitter is 1.22× [1.08, 1.36] (pool 24) and 1.38× [1.25, 1.53] (flushes). Neither slot policy is distinguishable from jitter. Every policy without coalescing amplifies (R̃) in 5/5 seeds; every coalescing policy is indeterminate (R̃ ≈ 1).
  - **Checks.** One schedule per seed (5/5); applied pool equals configured pool (70/70); clock offset within ±1 ms.
- **All M2 items**, by the author's decision.
- **P2 items:**
  - a real DB workload (P2.1);
  - a ρ sweep (P2.2);
  - a closed-loop M1 model;
  - an independent TTL-cache validation (P2.10);
  - a multi-process load generator (P2.12).
- **A PDF build** (no LaTeX here).
- **Deleting the empty run folder** (access denied here).

## Acceptance outlook (honest, not a number)

The fatal M1 problems that reviewers could not rebut are gone: the false headline, the mislabelled staggering row, the unpaired-by-seed claim, the confounded coalescing figure and the weak FPR test. What remains is weaker but true.

Three issues would still sink the paper at a database venue:
- R2-F1: there is no real database workload.
- R1-F1: M2 is deferred.
- The real-stack evidence is now one exploratory round plus one round fixed in advance (5 paired seeds). Neither round measures the coalescing effect at high utilisation: at pool 5 the stack without coalescing overloaded.

The meta review's suggestion stands: after the v2 runs, a performance-engineering venue (ICPE / HotCloudPerf) fits better than VLDB. A reliable per-reviewer acceptance probability cannot be given from here.
