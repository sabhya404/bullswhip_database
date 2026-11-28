# HANDOFF_PROGRESS.md — Round-3 challenge resolution

Started 17 Oct 2026 (Claude Code desktop, Windows 11, Python 3.14.7, numpy 2.5.3 / scipy 1.18.1 / matplotlib 3.11.2).
> **Cleanup (17 Oct 2026, after the work below):** `challenges/`, `review/`, `review_v2/`, `fix/`, `CONTEXT_HANDOFF.md`, `results_v2/`, the superseded paper drafts (`paper.tex`, `paper_unified_*.tex`, their zips and `docs/paper/figures/`) and the old project documents in `docs/{literature,proposals,reports,workloads}` were moved, at their original relative paths, into `_TO_DELETE_LATER/` (see its README). Paths below are the original ones. The experiment scripts now default to `results/` (scratch); the paper's copies are written only with an explicit `--out-dir results_v3/...` (§8).

Read this file first in a new session. `CONTEXT_HANDOFF.md` is the author's long project history (963 lines, last edited 16 Oct 02:35); it does **not** describe the work below. `challenges/` holds the Round-3 review (R3-001..R3-057, claims CL-01..CL-43) and is the problem definition.

## 1. Project map (short)
- Paper: `docs/paper/paper_unified_anonymized.tex` (anonymous) and `docs/paper/paper_unified_m1_m2.tex` (named twin). Bib: `docs/paper/references.bib`. `paper.tex` = old M1-only draft (superseded).
- Metric library `src/ampmetric.py` (G, A, D, R, F, R~, block bootstrap, streaming estimator). Simulators `src/ampsim.py`, `src/m1sim.py` (cache→pooler→DB), `src/m2sim.py` (retries).
- Real-stack testbed `testbed/` (Redis 6380, PgBouncer 6433, PostgreSQL 5433 via docker-compose). M1: `tb.py`, `run_matrix.py`, `aggregate.py`, raw `testbed/runs/{A,B,C,D}` (40 cells). M2: `tb_m2.py`, `run_m2_matrix.py`, `aggregate_m2.py`, raw `testbed/runs_m2` (15 cells, all L3 = 0 → invalid smoke data).
- Experiment drivers `experiments/run_m1_matrix.py`, `run_m2_matrix.py`, `run_overload_baselines.py`, `run_sensitivity_sweeps.py`. Runners `run_tests.py`, `reproduce.py`.
- Result folders (all are **historical outputs of older code versions**, see §3):
  - `results/` — 15 Oct 22:47–22:51 (3-seed sims, first realstack aggregation). `validation_results.*` and `m1_selfcheck.md` are rewritten by every `run_tests.py` run (deterministic; only the run-time line changes).
  - `results_v2/` — 15 Oct 23:01 – 16 Oct 02:03 (5-seed sims, baselines, sensitivity). Produced by m2sim **before** the 17 Oct edit (see §2), so its M2 numbers are stale w.r.t. current code.
  - New outputs of this session go to `results_v3/` so that old and new results are never mixed.

## 2. Pre-existing undocumented edits found (17 Oct 02:12–02:21, after challenges were added at 01:39)
Files modified after the review with no log entry: `docs/paper/references.bib`, `experiments/run_m1_matrix.py`, `reproduce.py`, `src/m2sim.py`, `testbed/tb_m2.py`, both unified `.tex` files. Audit result:
| File | What changed | Verdict |
|---|---|---|
| references.bib | fabricated authors/venues replaced (huang2022, nishtala2013, zhou2018, cho2020, vattani, bronson pages, brooker year, lindner, akkermans, bray) | matches R3 reference table; page numbers of huang2022 not verified; finch URL missing; new related-work entries absent |
| run_m1_matrix.py | `--report-only` no longer truncates md | partial: still does not regenerate md or Fig. 1 |
| reproduce.py | `--figures` guards M2 aggregation when all success_rate = 0 | partial: `--tables` still unguarded |
| m2sim.py | timed-out requests kept in queue (wasted work) | **introduced CRITICAL bug**: `timed_out_rids` reset every tick → each queued expired attempt re-times-out and schedules a new retry every tick. Evidence: 3,191 fresh requests → 52,927 retries in 40 ticks with max_retries = 3 (cap 9,573). M2 self-check suite hangs. |
| tb_m2.py | retries replay same query type; L2 comment | partial: heavy sleep 120 ms > 80 ms timeout still ⇒ load-independent failures; L2 comment contradicts code; other R3 items untouched |
| tex files | "DRAFT – needs human verification" replaced by "Proof Sketch" | tags removed **without** proof verification (violates the challenge's condition); other claims unchanged |

## 3. Baseline (17 Oct, before any change in this session)
Snapshot of the whole repo: scratchpad `baseline/` (314 files) — used for diffs at the end (repo is not git).
- `python run_tests.py` → validation 141 PASS / 0 FAIL; M1 self-check 40 PASS; **M2 self-check HANG** (killed after ~11 CPU-min, 1.4 GB RSS; caused by the m2sim bug above); Phase-1 regression completed. Exit 1.
- Docker CLI 29.8.2 present, **daemon not running**. pdflatex/latexmk not installed. → no real-stack runs, no PDF compile in this session unless the user starts Docker.

## 4. Challenge triage (R3 id → priority, type, plan)
Legend: CODE = fixable here; RUN-SIM = needs simulation runs (doable here); RUN-HW = needs Docker testbed runs; PAPER = text edit; AUTHOR = author-only decision/fact.
| Priority | Items | Type | Phase |
|---|---|---|---|
| CRITICAL | m2sim retry explosion (new regression); R3-045 wasted work (finish correctly) | CODE | 1 |
| CRITICAL | R3-001/042 Table III has no raw data; R3-038 load-independent M2 testbed | RUN-HW + PAPER | 3 (code), 5 (de-claim); reruns blocked |
| CRITICAL | R3-006 references | PAPER (mostly done; verify) | 5 |
| CRITICAL | R3-002/003/007 template, author block, DRAFT/proofs | AUTHOR(template/author) + PAPER(proofs) | 5 |
| HIGH | R3-046/047/041/055 destructive / non-reproducing harness; seeds | CODE + RUN-SIM | 2, 4 |
| HIGH | R3-004/005/037/039/044 hardware wording, invalid lag cells, Stage A omitted, ρ labels, CI type | CODE (aggregate validity) + PAPER | 2, 5 |
| HIGH | R3-016 Thm 1 regime never simulated (s>1) | RUN-SIM | 4 |
| HIGH | R3-018/019/020/021/024/025/026/029/031/015 unsupported/contradicted numbers | RUN-SIM + PAPER | 4, 5 |
| HIGH | R3-022/023 theorem errors | PAPER | 5 |
| MEDIUM | R3-048/049/054/056 tb_m2 / tb robustness; R3-050/051/053/011 sim semantics & naming | CODE + doc | 1, 3 |
| MEDIUM | R3-032/033/034/035/036 related work, novelty wording, metastability term | PAPER (+RUN-SIM for trigger-removal) | 4, 5 |
| MEDIUM | R3-040 R~ misses retry storm in stable overload | RUN-SIM + PAPER (report as limitation) | 4, 5 |
| LOW | R3-013 vector figs, R3-027 H4 wording, R3-028 counts, R3-043 calibration, R3-052 stagger disclosure, README counts | PAPER/CODE | 2, 5 |
| AUTHOR | R3-008 TMLR status, R3-009 AI disclosure wording, R3-010 reviewer nomination, R3-012 page count, R3-014 public archive + LICENSE choice, venue (Q1), Q2–Q7 | AUTHOR | recorded §7 |

Shared root causes: (a) m2sim timeout/attempt bookkeeping → R3-045, explosion, all M2 sim numbers; (b) paper numbers typed by hand from stale runs → R3-024/025/055/CL-06/CL-11; (c) aggregators without validity rules → R3-005/037/044; (d) testbed failure model → R3-038/001.

## 5. Phase plan
1. **M2 simulator correctness** — per-attempt timeout bookkeeping (each attempt times out once, wasted work kept), terminal-drop counter, doc fixes (immediate = 1 tick, cumulative quota ≠ token bucket, lead time = extra delay, Breakwater venue), add trigger-removal workload. Success: M2 self-check passes in < 2 min; new invariant tests (retries ≤ max_retries × fresh; wasted work > 0 under overload).
2. **Reproduction harness** — `--report-only` regenerates md + Fig. 1 from JSON; `reproduce.py --tables` and `aggregate_m2.py` never overwrite committed tables from invalid raw data; aggregate.py validity filter (p99 lag ≥ 1 tick ⇒ invalid, listed), utilisation ρ per stage, CI-type labels; baselines default seeds 101–105; deterministic bootstrap default; README counts. Success: tests pass; `--report-only` on results_v2 reproduces md byte-identical modulo header line.
3. **Testbed code robustness** (cannot be run here) — per-request RNG, counted connection errors, guard β outside lock, per-layer time-filtered windows, honest L2 definition, heavy query below timeout option, pinned images. Success: `py_compile` + offline unit checks; real runs remain BLOCKED.
4. **Simulation evidence into results_v3/** — M2 matrix (5 seeds), baselines (both regimes), sensitivity, trigger-removal metastability test, Theorem-1 s-sweep (s ∈ {0.8,1.0,1.2,1.5,2.0}, 5 seeds, variance + backlog), M1 matrix rerun. Success: every new number has a file + command.
5. **Paper integrity edits** (both tex files) — remove/correct every CONTRADICTED/UNSUPPORTED claim using results_v3 values; theorems corrected/downgraded; tone; related work + bib; AI disclosure placeholder; Stage A and stable regime reported. Success: grep checks for banned strings; every remaining number traced in §6.
6. **Final acceptance**.

## 6. Progress log (update after every phase)
- Discovery + baseline: DONE (this file).
- **Phase 1 DONE (17 Oct).** `src/m2sim.py`: persistent per-attempt `timed_out_attempts` set keyed (req_id, attempt) — each attempt times out once, stays queued, its later completion counted in new output `wasted`; new output `terminal_drops` (abandoned logical requests; `dropped` keeps old meaning = all drop events); new workload kind `trigger` (trigger_start/end/lam, additive); docstrings corrected (immediate = 1-tick delay; retry_budget = cumulative ratio quota, not token bucket; lead_time = extra retry delay; breakwater/dagor/codel = simplified "inspired" controllers with terminal drops; Breakwater = OSDI '20).
  - Evidence: invariant probe, λ=80, C=25, T=300, all 10 policies: retries ≤ 3×fresh, L1 = L0 + retries (e.g. immediate 69,201 retries for 23,626 fresh, cap 70,878; before fix 52,927 in 40 ticks).
  - New behaviour (corrected model): unbounded FIFO + wasted work ⇒ under *permanent* overload every non-admission policy collapses (success ≈ 0.2–0.7%); trigger-removal run (λ 80→150 for ticks 200–300→80, C=100, T=2000, seed 1): goodput/fresh after removal (ticks 1800+) fail_fast 1.00, retry_budget 1.00, bullwhip_guard 1.00, immediate 0.00, exponential_jitter 0.00 (backlog ≈ 418k) ⇒ the sim now exhibits metastable failure.
  - Tests (`tests/test_m2_selfcheck.py`, 14 → 17): replaced `test_exponential_jitter_vs_fixed_backoff` (asserted jitter success ≥ 0.50 under λ=80>C=50; measured 0.007 for *every* policy incl. fail_fast ⇒ property of the removed defect) by `test_unbudgeted_retries_reduce_goodput_under_transient_overload` (λ=40, peaks 60 > C=50; measured fail_fast 0.84–0.90 vs retries 0.05–0.30 over seeds 333–335); removed the `success ≥ 0.35` line in `test_bullwhip_guard_adaptive_damping` (C/λ = 0.389 artefact; measured 0.003 for all policies); added `test_retry_bookkeeping_invariants`, `test_wasted_work_under_overload`, `test_metastable_failure_after_trigger_removal`. Result: 17/17 PASS in 120 s (baseline: hang). `tests/test_phase1_fixes.py`: 11/11 PASS.
  - Consequence: **every M2 simulation number in results/ and results_v2/ (and in the paper) is from the old no-wasted-work model** and must be regenerated (Phase 4).
  - Performance follow-up (same day): timeouts found via deadline buckets (queue is in admission order, deadline = admission tick + τ) and service loop stops scanning once capacity is used. Equivalence check vs the phase-1 version (scratchpad `m2sim_ref.py`): 58 cases (10 policies × 5 workloads incl. writes/trigger, + queue_limit, base_latency 2, timeout 0) → **0 mismatches** on every output array; 54.0 s → 9.8 s. M2 suite 120 s → 19 s.
- **Phase 2 DONE (17 Oct).**
  - `experiments/run_m1_matrix.py --report-only` now rebuilds md + Fig. 1 from m1_results.json. Check: on results/ and results_v2/ JSON the md is identical except the provenance line; m1_curves.png pixel-identical (max diff 0.0). Finding: `results/simulation/m1_results.md` says "(quick mode)" → first-generation M1 sim numbers are smoke-test numbers.
  - `testbed/aggregate_m2.py`: validity rule (success_rate > 0 and var_L3 > 0); invalid runs excluded; if none valid → writes nothing, exit 2 (`--force` to override); header/plot text from run meta (removed hard-coded "PgBouncer 1.26", "timeout 120ms", advocacy findings, bolding). Check on current runs_m2: 15/15 invalid → exit 2, no file written.
  - `reproduce.py --tables/--figures`: rely on that guard, report "NOT regenerated" instead of overwriting.
  - `testbed/aggregate.py`: cells with p99 lag ≥ 100 ms excluded and listed (A/identical_s3, A/refresh-ahead_s2, A/refresh-ahead_s3 — same 3 as review E13); seed-paired ratios; Little's-law ρ per stage (A 0.78, B 0.14, C 0.15, D 0.15); provenance line (two machines); stage names without "stress/base" labels; lift interval labelled as within-run first-seed bound. Output `results_v3/realstack/`. Check: all B/C/D data rows byte-identical to results_v2 Table II; only Stage A identical (2 seeds) and refresh-ahead (1 seed) rows changed.
  - `experiments/run_overload_baselines.py`: default seeds 101–105 (= committed Table IV seeds), `--out-dir`, ± defined (population std), removed hard-coded "insights" claims and bolding, honest controller names.
  - `src/ampmetric.py`: bootstrap/lift default rng = default_rng(0) (all callers already pass rng; validation JSON hash-identical); streaming-estimator docstring no longer claims eBPF/Prometheus.
  - `run_tests.py` label 14 → 17. **Full suite: 141 + 40 + 17 + 11 = 209 PASS, exit 0, 104 s.**
- **Phase 3 DONE (code only; live runs BLOCKED, Docker daemon off).**
  - `testbed/tb_m2.py`: per-request RNG `default_rng([seed, req_id])` for query class + backoff (R3-054); other exceptions counted (`other_errors`, `other_error_types` in summary) instead of silent break; guard β computed outside `budget_lock` (R3-056); guard window from per-layer time-filtered deques (`log_event`, `recent_ts`) instead of last-300/last-500 interleaved events (R3-049); L2 renamed "dispatch" and documented as not a pooler measurement (R3-048); meta.json now records seed, t_start, PG/PgBouncer versions (`record_versions`, best effort), `heavy_always_times_out`, L2 definition; `--heavy-sleep` CLI; admin DSN overridable via `TB_PGBOUNCER_ADMIN_DSN`; module docstring states the load-independent-failure limitation (R3-038 NOT fixed: needs a client-deadline design + live validation).
  - `testbed/tb.py`: SingleFlight stores the result on a per-call object (no per-key result map, no Timer thread) (R3-054); `compute_ttl` docstring discloses that "staggered" only staggers warm-up expiry (`tb.py:272`) (R3-052).
  - New `tests/test_testbed_offline.py` (5 checks, added to run_tests.py): guard window equal spans (fails on the old slicing: no L0 in the last 300 events → β_max), per-request RNG order independence, SingleFlight result isolation, aggregate_m2 validity (15/15 committed runs invalid), aggregate M1 lag rule (exactly the 3 Stage A cells). 5/5 PASS; py_compile of all changed files OK.
  - Not done: pin `edoburu/pgbouncer:latest` (tag set not verifiable offline); `tb.py` still shares one Generator across threads for jitter TTLs (affects only future M1 runs); session-level `SET statement_timeout` under transaction pooling (works only because all clients use one value).
  - Open: `tests/test_phase1_fixes.py::test_aggregate_m2_var_l1_serialized` asserts the committed Table III value 18.93 (no raw source) — keep until Table III is re-run or removed, then delete/replace.

- **Phase 4 (in progress, 17 Oct 03:51–).** Background chain writes `results_v3/run_log.txt` (one line per step with exit code and runtime) and `results_v3/<step>.log`:
  1. `python experiments/run_m2_metastability.py --out-dir results_v3/simulation` — DONE (167 s). Result: unbudgeted retries (immediate/fixed/exp_jitter) recover 0/5 after both a 50- and 200-tick trigger; fail_fast, load_shedding, retry_budget, bullwhip_guard, codel/dagor/breakwater-inspired all 5/5 (recovery ticks D=200: fail_fast 523, budget 1426, guard 915, admission ~49–55).
  2. `run_m1_skew_sweep.py` (new; s ∈ {0.8,1,1.2,1.5,2}, N ∈ {400,1000}, 5 seeds), 3. `run_overload_baselines.py --out-dir results_v3/baselines`, 4. `run_sensitivity_sweeps.py --out-dir results_v3/sensitivity`, 5. `run_m2_matrix.py --seeds 101..105 --out-dir results_v3/simulation --fig-dir results_v3/figures`, 6. `run_m1_matrix.py --seeds 101..105 ...` — see run_log.txt.
  - Also fixed in Phase 4: `m2sim` service queue → deque (per-tick cost ∝ capacity, not queue length; 90-case equivalence vs phase-1 reference: 0 mismatches; worst cell 132 s → 4 s); `run_m2_matrix.py` R~ null `(1−G)` → `|1−G|` (old one went ≤ 0 for retries and silently returned 1.0) and hard-coded "Key Scientific Findings" (fixed numbers 2.68×, 63.4%, 74.8%, 67.2%) removed; `run_sensitivity_sweeps.py` 4 hard-coded "*Finding:*" paragraphs removed, `--out-dir` added.
- **Phase 5 (user request 17 Oct: "skip VLDB format, write final draft for my mentor").** `docs/paper/paper_revised.tex` (IEEEtran, named author block) written; all numbers are macros from `docs/paper/numbers.tex` and all data tables are `docs/paper/generated/*.tex`, both produced by new `experiments/paper_numbers.py` from results_v3. Figures from `docs/paper/figures_v3/` (copy of results_v3/figures). Originals got a one-line `% SUPERSEDED` comment only. `references.bib`: fixed huang2022 pages (493–508 → 73–90, USENIX page), cho2020 author (Suh-Bong → Seo Jin Park), finch URL; added mehan2026retry, lavi2026difftry, alvaro2025formal, xu2023bouncer (arXiv; no venue listed), cho2023protego (NSDI'23 725–738), heiss1991adaptive (DBLP lists Heiss & Wagner, PDF header lists only Heiss → VERIFY), moenkeberg1992performance — each checked on arxiv.org / usenix.org / web search 17 Oct (DBLP blocked by bot check).

- **Real-stack attempt (17 Oct 04:22, user allowed Docker).** Docker Desktop 29.8.2 was running with tb_redis/tb_postgres/tb_pgbouncer up. Recorded in `results_v3/realstack/testbed_versions_2026-10-17.json`: PostgreSQL 16.15, **PgBouncer 1.26.0**, Redis 7.4.11, `items` = **1,000 rows** (Docker init.sql; the B/D sandbox had 400 rows and Redis 7.0.15 / PgBouncer 1.22.0). `docker-compose.yml` pgbouncer pinned to `edoburu/pgbouncer@sha256:9c78…696a2`. `testbed/run_matrix.py` got `--stage-a-extra-seeds` (additive cells only). Ran `python testbed/run_matrix.py --stage-c-seeds 1 2 3 --stage-a-extra-seeds 4 5` **while the M2 sim matrix used CPU**: first new cell `A/identical_stable_s4` is INVALID (mean lag 22.8 s, p99 186 s) — same failure mode as the old Stage A cells (48 threads, ρ≈0.78, identical-TTL stampedes block workers; CPU contention likely worsened it). Job stopped; the invalid cell is kept (aggregator excludes it); `A/jitter_stable_s4` is an empty dir (could not be removed: access denied/OneDrive lock; harmless). Decision: do NOT add Stage A seeds with this load generator (needs an asyncio/multi-process generator, review U4); run only Stage C seeds 2–3 on an idle CPU after the simulations: `python testbed/run_matrix.py --stage-c-seeds 1 2 3` (note: that also lists A s4/s5 only if `--stage-a-extra-seeds` is passed — do not pass it).
  - `tests/test_testbed_offline.py::test_aggregate_m1_lag_validity_rule` now checks the rule (3 known cells excluded, every excluded cell p99 ≥ 100 ms, no B/D cell excluded) instead of an exact list.
  - **Correction (04:59):** at 04:24 `tb_postgres` exited (0) and `tb_pgbouncer` was killed (137) by something outside this session, and new containers `competent_torvalds` / `gracious_lichterman` (redis:7-alpine, no published ports) appeared — not created by this session, left untouched. `A/identical_stable_s4` ran during that outage (15,949 lookups vs ~22,500 expected; 314 of 5,382 backend requests lost) ⇒ its invalidity is an outage artefact, **not** evidence that the Stage A generator is inherently broken. Added guards: `run_matrix.py::stack_is_up()` aborts before a cell if Redis/PgBouncer/PostgreSQL do not answer; `aggregate.py::cell_is_valid` also rejects cells with > 1% of backend requests lost (all original cells ≤ 0.5%).
  - User approved restart: `docker compose up -d` in testbed/ (tb_pgbouncer recreated from the pinned digest = same image). Then on idle CPU: `python testbed/run_matrix.py --stage-c-seeds 1 2 3` → 12 new Stage C cells (s2, s3), exit 0, 1,817 s, all valid (p99 lag ≈ 0.7 ms, 0 lost). Stage C now 3 seeds per policy: coalescing −74% (periodic), −73% (random) vs jitter (single-seed values were −73%/−77%).
- **Phase 4 DONE.** `results_v3/run_log.txt`: metastability 167 s, skew sweep 360 s, baselines 235 s, sensitivity 1,019 s, M2 matrix 3,522 s, M1 matrix 580 s — all exit 0. M1 matrix (5 seeds) is byte-identical to results_v2 except the runtime line (also run once in parallel: 597 s, same output). Skew sweep: staggered/jitter variance ratio 1.10–1.29, 95% CI above 1 in 10/10 cells (s 0.8–2.0, N 400/1000); staggered peak backlog 0.15–0.58× jitter for s ≤ 1.2 but 0.95–1.02× for s ≥ 1.5. M2 matrix (corrected model): λ=60 all 100% success; λ=C=100 fail_fast 29.1%, all retry policies 9.9%; λ=150 all 0.1%; immediate G = 4.00. Baselines (λ=150): every FIFO policy 0.3% success; CoDel/DAGOR/Breakwater-inspired 61–67%; BullwhipGuard offered var 865 (stable) vs immediate 601, 3,402 (periodic) vs 24,362; R~ of immediate in stable overload = 0.14 (metric misses the storm, R3-040).
- **Phase 5 DONE.** `paper_revised.tex` complete; `python experiments/check_paper.py` → OK (72 macros, 23 cite keys, all inputs/figures present, no flagged phrases). Not compiled: no LaTeX installed on this machine.
- **Final validation (17 Oct 06:05):** `python run_tests.py` → 141 + 40 + 17 + 11 + 5 = **214 PASS, exit 0, 95 s** (baseline: M2 suite hang, exit 1). Diff vs baseline snapshot: 21 files changed, 15 added, 0 removed; no committed file in results/ or results_v2/ changed except the run-time line of `results/simulation/validation_results.md` (rewritten by every test run, as before).

## 7. Challenge status (R3 ids; evidence in §6)
| Status | Items |
|---|---|
| RESOLVED in code + verified | R3-045 (wasted work, now correct + metastability shown), R3-046, R3-047, R3-041, R3-048 (L2 documented, not measurable client-side), R3-049, R3-054 (RNG, errors, SingleFlight, pinned image, deterministic bootstrap), R3-056, R3-005 (validity filter), R3-039 (ρ reported), R3-044 (CI labels), R3-055/R3-024 (all paper numbers generated from results_v3), new defects found in this round (m2sim retry explosion, run_m2_matrix R~ null, hard-coded findings in 3 drivers, huang2022 pages, cho2020 author) |
| RESOLVED in the revised paper (claims removed/corrected, backed by results_v3) | R3-001/042 (Table III withdrawn), R3-004 (two machines stated), R3-006 (refs verified; heiss1991 author list still to VERIFY), R3-007 (proof replaced by Conjecture 1 + evidence), R3-011 (cumulative quota), R3-015/018/051 (write path withdrawn), R3-016 (s-sweep), R3-017 (backlog reported), R3-019/020 (BullwhipGuard described accurately, both regimes), R3-021/050 (lead-time claim withdrawn), R3-022 (Thm 2 → Remark, Var = Θ), R3-023 (Thm 1 → conjecture), R3-025, R3-026 (AQM/latency/wait events withdrawn), R3-027 (H4 wording), R3-028, R3-029, R3-030 (tone), R3-031, R3-032/033/034/035 (related work, novelty wording), R3-036 (trigger-removal experiment), R3-037 (Stage A reported), R3-040 (reported as limitation), R3-052, R3-053 (renamed "inspired", terminal drops stated), R3-057 |
| PARTIAL | R3-009 (AI disclosure present; wording [AUTHOR]); R3-043 (simulator not calibrated — stated as limitation); R3-013 (figures still PNG) |
| OPEN — needs work beyond this session | R3-038 (M2 testbed redesign: load-dependent latency + client deadline), Stage A re-runs with a non-blocking load generator, real query workload (U6), Theorem/Conjecture 1 proof |
| AUTHOR / not applicable now | R3-002/012 (PVLDB template, page count — user said skip), R3-003 (named block used in revised draft), R3-008 (TMLR status), R3-010 (reviewer nomination), R3-014 (LICENSE + public archive), venue choice |

## 8. Reproduce everything (from repo root)
```
python run_tests.py                                                            # 214 checks, ~95 s
python experiments/run_m2_metastability.py --out-dir results_v3/simulation     # ~3 min
python experiments/run_m1_skew_sweep.py --out-dir results_v3/simulation        # ~6 min
python experiments/run_overload_baselines.py --out-dir results_v3/baselines    # ~4 min
python experiments/run_sensitivity_sweeps.py --out-dir results_v3/sensitivity  # ~17 min
python experiments/run_m2_matrix.py --seeds 101 102 103 104 105 --out-dir results_v3/simulation --fig-dir results_v3/figures  # ~59 min
python experiments/run_m1_matrix.py --seeds 101 102 103 104 105 --out-dir results_v3/simulation --fig-dir results_v3/figures  # ~10 min
python testbed/aggregate.py --out-dir results_v3/realstack --fig-dir results_v3/figures                                        # < 1 min
copy results_v3\figures\m1_curves.png and realstack_curves.png, and results_v3\realstack_v2\realstack_v2_curves.png, to docs\paper\figures_v3\
python experiments/paper_numbers.py && python experiments/check_paper.py
```
Real stack (Docker): `cd testbed && docker compose up -d`, then `python testbed/run_matrix.py --list --stage-c-seeds 1 2 3`.

## 9. Next steps (superseded by §10)
1. Author: send `docs/paper/paper_revised.tex` (+ numbers.tex, generated/, figures_v3/, references.bib) to the mentor; compile with any LaTeX (Overleaf works); resolve the `[AUTHOR]` markers (AI-use wording, Lee theorem numbering, heiss1991 author list).
2. Planned focus (user, 17 Oct): a follow-up study on the cache-expiry/staggering result only — real query workload, single machine, ≥5 seeds per cell, non-blocking load generator. (Conjecture 1 has since been withdrawn, see §10.)
3. Later: M2 real-stack redesign (R3-038).

## 10. Simulated VLDB review (`review/00`–`06`), 17 Oct 2026
Scope, as set by the author:
- P1 items, FATAL items and MAJOR code items.
- M2 deferred.
- No invented results.

The item-by-item status with evidence is in **`review/07_response_and_status.md`**. In short:
- **Conjecture 1 is withdrawn.**
  - **Basis:** factorial sweep `experiments/run_m1_phase_factorial.py` (669 s). `k mod R` is worse than jitter only for L_f ≥ 2; `17k mod R` and the golden ratio are better in 43–44 of 45 settings.
  - **The real-stack "staggered" row is withdrawn** (it was warm-up offsets only).
- **Coalescing is reported at a fixed TTL policy.**
  - **Simulation:** `experiments/run_m1_coalesce_2x2.py`.
  - **Real stack:** identical+coalesce vs identical. Low-utilisation stages 74–78 %, Stage A 20 %; the ρ cause is not claimed.
- **The R̃ decision rule is re-validated.**
  - **Basis:** `experiments/run_rt_validation.py` (506 s): FPR ≤ 0.019 on 18 nulls with estimated cF2, plus power (21 % at R̃ ≈ 1.10, 86 % at 1.18).
  - **Provenance:** V9 output now in `results_v3/`, and `check_paper.py` checks provenance.
- **v1 pairing is checked from raw counts.**
  - **Basis:** `testbed/check_pairing.py`.
  - **Finding:** B and D are paired; A and C jitter runs are not.
- **New real-stack outputs.**
  - The excluded runs are a paper table.
  - Table III's lift is per seed.
  - Figure 2 is regenerated.
- **The v2 re-run was run, analysed and integrated into the paper** on 17 Oct 2026 (runs 08:38–09:34 and 19:23–22:00), at the author's request.
  - **Paper:**
    - Section "Mechanism M1 on a Real Stack" now has a "First round (exploratory)" and a "Second round (specified in advance)" subsection.
    - New generated tables: `tab_v2_contrasts`, `tab_v2_policies`, `tab_v2_excluded`.
    - New figure: `figures_v3/realstack_v2_curves.png`.
    - Every v2 number is a `\VTwo…` macro computed by `paper_numbers.py` from `results_v3/realstack_v2/`.
    - The abstract, contribution 3, the limitations and the conclusion are updated.
  - **Specification:** `testbed/PREREGISTRATION_runs_v2.md`. Its code hashes still match `tb.py`, `run_matrix.py` and `aggregate_v2.py`.
  - **Deviations:**
    - D-1: not public before the start. The pre-run SHA-256 `73fc3cca…891ab` is logged in `results_v3/realstack_v2_campaign.log`.
    - D-2: a Windows Update restart at 09:34 killed cell `L/slot-x17_stable_s2` before it wrote data. It was re-run once; its log is `results_v3/realstack_v2_campaign_part2.log`.
    - D-3: after the results, the descriptive diagnostic `testbed/v2_overload_onset.py` was added → `results_v3/realstack_v2/overload_onset.json`. It gives the pooler-queue onset, and it copies the run settings and clock offsets from meta.json for the macros. It is not a test.
  - **Outputs:** 70 runs in `testbed/runs_v2/`, of which 60 are valid; `python testbed/aggregate_v2.py` → `results_v3/realstack_v2/`.
  - **Results:**
    - **P-1, P-3** (coalescing at pool 24): 0.28 [0.25, 0.32] and 0.24 [0.21, 0.27], "lower", as predicted.
    - **P-2, P-4 and the interaction** (pool 5): not estimable. All 10 pool-5 runs without coalescing overloaded: PgBouncer held 155 waiting clients from about one TTL after the warm-up fill. These runs are invalid; all 10 coalescing runs are valid.
    - **P-5, P-6** (slot-x17 / slot): 1.05 [0.80, 1.39] and 0.94 [0.80, 1.11], not distinguishable.
    - Full item-by-item reading: `review/07_response_and_status.md`.
  - **Before long runs on this laptop:** keep it on AC with the lid open, and prevent idle sleep (it enters Modern Standby when idle). Run inside the Windows Update active hours (14:00–05:00).
- **Checks:**
  - `run_tests.py`: 214 checks, exit 0.
  - `paper_numbers.py`: 1,073 macros.
  - `check_paper.py`: OK, with every macro sourced from `results_v3/`.
  - Structural lint of the .tex: environments, braces, inputs, figures and refs all match.
  - The Overleaf zip is rebuilt with 16 files, but no local LaTeX build was possible.

Additional reproduce commands (repo root):
```
python tests/test_validation_suite.py --out-dir results_v3/simulation       # ~2 min (V9 source for the paper)
python experiments/run_m1_phase_factorial.py --out-dir results_v3/simulation # ~11 min (parallel)
python experiments/run_m1_coalesce_2x2.py --out-dir results_v3/simulation
python experiments/run_rt_validation.py --out-dir results_v3/simulation      # ~8.5 min (15 processes)
python testbed/check_pairing.py                                              # < 10 s
python testbed/run_matrix.py --campaign v2                                    # ~3.5 h; keep the machine awake, on AC
python testbed/aggregate_v2.py                                                # < 1 min, analysis fixed in advance
python testbed/v2_overload_onset.py                                           # < 10 s, descriptive (D-3)
```

---

## 11. Research Audit, Option B Remediation & Path B Real-SQL Campaign (26–27 Nov 2026)

### A. User Decisions & Scope
- **Paper-only target:** Focused exclusively on `docs/paper/paper_revised.tex` (`docs/report/report.tex` left untouched per user instruction).
- **Option B (Algorithmic fixes + regeneration):** Approved full fixes across metrics, M1/M2 simulators, experiment runners, tests, `results_v3/`, and `paper_revised.tex`.
- **Path B (Real-SQL M1 & M2 validation):** Approved running live PostgreSQL + PgBouncer + Redis real-SQL experiments on native Ubuntu 26.04 (WSL2) without Docker (`docker` CLI/Desktop absent on Windows host), then integrating measured results into the paper.
- **Pre-registration integrity preserved:** `testbed/tb.py`, `testbed/run_matrix.py`, and `testbed/aggregate_v2.py` were **not** modified; SHA-256 hashes still match `testbed/PREREGISTRATION_runs_v2.md` byte-for-byte (`54780231...`, `d2736ce1...`, `5804cad8...`).

### B. Code Fixes & Engineering Changes (Option B)
- **`src/ampmetric.py`:**
  - `integrated_autocorr_time`: guarded `n < 2` or `acf[0] <= 0.0` (constant / zero-variance arrays) to return `1.0` cleanly instead of dividing by zero.
  - `StreamingDispersionTracker.update`: fixed double `(1 - alpha)` attenuation bias to Finch (2009) recurrence `(1.0 - self.alpha) * (self.var_u + self.alpha * delta_u * delta_u)`.
- **`src/m1sim.py`:** Added `initial_backlog: int = 0` to `pooler()` and computed post-warmup `backlog_end` and `backlog_max` inside `simulate()` starting from the queue state at `t = warmup` (eliminating startup warm-up transient spikes).
- **`src/m2sim.py`:**
  - `bullwhip_guard`: replaced cumulative quota `int(total_fresh_seen * dynamic_beta)` with a bounded leaky retry-credit bucket (`guard_bucket_cap = max(1.0, float(server.capacity) * retry.guard_beta_max)`, refilling `n_fresh * dynamic_beta` per tick).
  - `load_shedding`: fixed degeneracy with `fail_fast` so excess incoming offered requests (`L1`) are rejected at Step 3 when `len(server_queue) >= retry.load_shed_queue_limit` (120).
- **Experiment & Test Hardening:**
  - `experiments/run_m1_phase_factorial.py` & `experiments/run_rt_validation.py`: capped default `--jobs` to `min(8, max(1, (os.cpu_count() or 2) - 1))` to prevent Windows `MemoryError` at 15 worker processes on 16 GB RAM.
  - `experiments/run_m2_matrix.py` & `config/simulation_m2.json`: fixed stale `"Token bucket"` docstring; aligned `T_full = 12288`, `T_quick = 4096`, `seeds = [101..105]`, `outputs = results_v3/...`.
  - `experiments/paper_numbers.py`: changed `SimCoalRed` to use the 5-seed CRN `m1_coalesce_2x2.json` contrast (`87%`) instead of mixing `crn=False` and `crn=True`; added `RqM*` macros (`1,163` total) and generated `tab_rq_m1.tex`, `tab_rq_m2.tex`.
  - `docs/paper/references.bib`: removed stale `VERIFY before submission` note on `heiss1991adaptive` (confirmed Heiss & Wagner, VLDB '91).
  - `tests/`: added regression checks in `test_m1_selfcheck.py` (`S4.8`), `test_m2_selfcheck.py` (`load_shedding` cap + `bullwhip_guard` overload variance), `test_phase1_fixes.py` (zero-var `bootstrap_ci`, Finch `alpha=0.20`), and `test_testbed_offline.py` (`test_real_query_builder_and_deadline` + conditional `importlib.util.find_spec` stubs when `psycopg2`/`redis` are absent locally).

### C. Re-run Simulation Outcomes (`results_v3/`)
Re-ran all 6 simulator scripts affected by Option B fixes (`run_m1_coalesce_2x2.py`, `run_m2_metastability.py`, `run_overload_baselines.py`, `run_m1_skew_sweep.py`, `run_m1_matrix.py`, `run_sensitivity_sweeps.py`) and updated `docs/paper/figures_v3/m1_curves.png`:
- **M1 post-warmup pooler backlog (`N=1000, s=1.0`):** `identical+coalesce` peak backlog dropped from `233` to `3`, `identical+xfetch` from `219` to `8`, `identical` `270`, `jitter` `142`, and `staggered` `161` (`skew_sweep` `staggered/jitter` backlog ratio `0.95–1.26` across `N={400,1000}`, refuting the earlier warm-up artifact that claimed `staggered` lowered peak backlog below `jitter`).
- **M2 Overload Baselines:** `load_shedding` caps backlog at `20.0` (stable) / `16.4` (periodic) with `66.7%` / `65.8%` success and `100.0` / `98.7` throughput. `bullwhip_guard` removes cumulative-quota oscillation (`153.1` stable offered variance, matching `fail_fast`; `2,022.8` periodic variance vs. `24,362.1` for `immediate`).
- **M2 Metastability (`lambda=80`, `C=100`, trigger `150`):** `load_shedding` recovers `5/5` in `49` ticks (`D=50` and `D=200`). `bullwhip_guard` prevents runaway queue divergence (`3,675` final backlog at `D=50`, `14,920` at `D=200`, vs. `559,674–601,775` for unbudgeted retries), but records `0/5` recovery by tick `3000`: under steady timeout saturation, offered arrivals stay smooth (`R~ <= 1.05`), so the leaky credit budget refills at its `beta_max = 0.25` ceiling and holds offered load right at capacity (`80 * 1.25 = 100 = C`).

### D. Path B Real-SQL Workload (WSL2 PostgreSQL 18.6 + PgBouncer + Redis, No Docker)
- **Files created:** `testbed/init_realquery.sql`, `testbed/tb_realquery.py` (`MOD(...)` SQL fix for `psycopg2`), `testbed/setup_wsl_services.sh` (native PostgreSQL 18.6 on `127.0.0.1:5433`, PgBouncer transaction pool on `6433`, Redis on `6380`), `testbed/run_realquery_matrix.py`, `testbed/aggregate_realquery.py`.
- **Dataset (deterministic synthetic relational schema, not TPC-C/IMDB):** `rq_accounts` (`200,000` rows, indexed `branch_id`, 96-byte `pad`) and `rq_orders` (`400,000` rows, `2` per account, indexed `account_id`), `400` hot keys under Zipf skew `s = 1.5`. Uncontended warm medians: point lookup `0.17 ms`; `5,000`-row range+order join `16.7–19.4 ms`; `15,000`-row join `~25–35 ms`.
- **M1 Real-SQL (`400 req/s`, `15,000`-row join on miss, seeds `101–105`):**
  - `pool = 24` (`30/30` valid, `p99` lag `<= 7.7 ms`, zero errors): `coalesce` cuts variance by `55.7%` vs `identical` (`ratio 0.443 [0.326, 0.559]`), `jitter+coalesce` cuts variance by `54.4%` vs `jitter` (`0.456 [0.330, 0.582]`); `slot RR` (`1.041`) and `slot x17` (`1.008`) indistinguishable from `jitter`.
  - `pool = 8`: `coalesce` & `jitter+coalesce` stay `5/5` valid (`lag <= 3.0 ms`), while `13/20` non-coalescing runs overload (`lag` up to `59.1 s`).
- **M2 Real-SQL (`pool = 2`, periodic `lam = 150 req/s`, `depth = 0.5`, `period = 24 s`, `80%` fast / `20%` `5,000`-row join, `45 ms` end-to-end deadline + `SET LOCAL statement_timeout`, `280` workers, seeds `101–105`, zero unexpected errors):**
  - `fail_fast`: `5/5` valid (`1.1 ms` lag), `98.6%` success (`64` wasted queries).
  - Unbudgeted collapse: `immediate` `6.6%` (`13,409` wasted), `fixed` `11.5%` (`12,712` wasted), `exponential_jitter` `5.0%` (`13,651` wasted; all 280 workers saturate, `lag_p99` `8.8–11.4 s`).
  - Controlled (`5/5` open-loop valid, `lag <= 1.7 ms`): `retry_budget` `89.0%` (`842` wasted), `load_shedding` `93.9%` (`425` wasted), `bullwhip_guard` `95.4%` (`293` wasted, `var_L1 = 48.1`).
  - Saved raw runs: `testbed/runs_rq/{m1_pool24,m1_pool8,m2_periodic,m2_stable140}`; summary in `results_v3/realstack_rq/realquery_results.{json,md}`.

### E. Manuscript Updates, Verification & Remaining Author Checks
- **`docs/paper/paper_revised.tex` & `docs/paper/paper_revised_overleaf.zip` (18 files):** Updated Abstract, Contributions, §4 (`rem:dup` `1 + D_k`), §5 (`sec:m1sim` backlog), §6.3 (new `sec:m1rq` + `tab_rq_m1.tex`), §7 (`sec:m2` `load_shedding`, `bullwhip_guard` nuance, plus real-stack PostgreSQL `tab_rq_m2.tex`), §9 Limitations (`Workload` & `M2 on hardware`), §10 Conclusion, and AI disclosure (removed visible `[AUTHOR]` bracketed text).
- **Verified after final edit:**
  - `py -3.14 experiments/check_paper.py` -> `OK` (`255` macros, `23` cite keys).
  - `python run_tests.py` -> exit `0` (`141` PASS / `0` FAIL / `25` INFO validation, `41` M1, `17` M2, `13` Phase 1, `6` offline testbed).
- **Platform & future dataset notes discussed with user:**
  - Local 8-core Ryzen 9 beats free Colab (`~2 vCPUs`); Kaggle (`4 CPUs`, `30 GB` RAM) suits offloading long pure-Python sweeps, whereas live Redis/PgBouncer/PostgreSQL requires local WSL2, Docker Desktop, or a Linux VM/Codespace.
  - Real IMDB / TPC-C datasets: core M1/M2 mechanisms hold, while IMDB adds heavy-tailed selectivity variance and TPC-C adds hot write-row locks and early cache invalidations (making lock-aware / concurrency admission control even more critical than arrival dispersion alone).
- **Remaining manual author items before conference submission:**
  1. Upload `docs/paper/paper_revised_overleaf.zip` to Overleaf, compile PDF, check page limits & table layout.
  2. Set `docs/paper/paper_revised.tex` lines `28–32` for double-blind anonymization or affiliation.
  3. Resolve `% [AUTHOR]` comments at lines `82` (Lee et al. 1997 theorem numbering) and `458` (public repo/Zenodo link + license), and update the AI disclosure line if needed.
- **Additional reproduce commands (from repo root):**
  ```powershell
  wsl -d Ubuntu -- bash testbed/setup_wsl_services.sh
  wsl -d Ubuntu -- python3 testbed/tb_realquery.py --setup-db --n-rows 200000
  wsl -d Ubuntu -- python3 testbed/run_realquery_matrix.py --part campaign
  python testbed/aggregate_realquery.py
  python experiments/paper_numbers.py
  py -3.14 experiments/check_paper.py
  ```

---

## 12. Real IMDb and TPC-C Validation Campaigns (27 Nov 2026)
- **Motivation & Disk Safety:** Requested by user to verify results on authentic real-world schemas before finalizing paper results/conclusions. Because `C:` had `4.9 GB` free (and `D:` had `153.6 GB` free), official IMDb `.tsv.gz` files (`~1.28 GB`) were downloaded to `D:\bullswhip_datasets\` (`/mnt/d/bullswhip_datasets/`), leaving zero download footprint on `C:`.
- **Schemas & Data Loaded (`tb` DB in PostgreSQL 18.6, via `testbed/init_benchmarks.sql` & `testbed/load_benchmarks.py`):**
  - `imdb.*` (`1,113 MB` in PG): authentic IMDb `title_basics` (`367,955` rated movie/series titles with `>= 25` votes), `title_ratings` (`367,955`), `title_principals` (`5,708,132`), and `name_basics` (`1,491,555`). Uncontended medians: single-title lookup `1.17 ms`; 5-table cast co-appearance join `18.48 ms` (`5.43–55.55 ms` range).
  - `tpcc.*` (`387 MB` in PG): Clause 4.3 `W = 4` warehouses (`40` districts, `120,000` customers, `400,000` stock rows, `100,000` items, `120,000` orders, `1,200,000` order lines). Uncontended medians: M1 `order_line`–`stock`–`item` join `17.66 ms`; M2 read/write OLTP txns `8.73 ms` (`2.22–23.04 ms`).
- **Runner & Aggregation:** `testbed/tb_benchmarks.py`, `testbed/run_benchmarks_matrix.py`, `testbed/aggregate_benchmarks.py` -> raw runs in `testbed/runs_bench/`, summary in `results_v3/realstack_bench/bench_results.{json,md}`.
- **M1 Results (`pool = 24`, `lam = 400 req/s`, `400` hot keys, Zipf `1.5`, 5 paired seeds):**
  - **IMDb:** `coalesce/identical` `0.593 [0.496, 0.690]` (`40.7%` reduction); `jitter+coalesce/jitter` `0.662 [0.623, 0.702]` (`33.8%`, `4/5` valid seeds; `s104` `jitter+coalesce` hit `241.6 ms` lag spike); `slot/jitter` `0.950`, `slot-x17/jitter` `0.901` (not distinguishable).
  - **TPC-C:** `coalesce/identical` `0.635 [0.552, 0.717]` (`36.5%` reduction); `jitter+coalesce/jitter` `0.778 [0.719, 0.837]` (`22.2%`, `5/5` valid); `slot/jitter` `0.908`, `slot-x17/jitter` `1.025`.
- **M2 Results (`periodic`, `depth = 0.5`, `period = 24 s`, `5` seeds, zero unexpected errors):**
  - **IMDb (`pool = 2`, `lam = 200`, `55 ms` deadline):** `fail_fast` `99.6%` (`22` wasted, `5/5` valid), `load_shedding` `99.5%` (`28` wasted, `5/5`), `bullwhip_guard` `98.5%` (`108` wasted, `5/5`), `retry_budget` `94.3%` (`488` wasted, `5/5`); unbudgeted collapse (`immediate` `53.0%`, `fixed` `55.0%`, `exp_jitter` `48.6%`, `8,629–9,850` wasted).
  - **TPC-C (`pool = 4`, `lam = 180`, `W = 4`, Clause 2.4–2.8 read/write txns with `FOR UPDATE` row locks, `45 ms` deadline/statement/lock timeout):** `fail_fast` `95.9%` (`235` wasted, `5/5` valid), `load_shedding` `85.5%` (`772` wasted, `5/5`), `retry_budget` `82.0%` (`1,373` wasted, `4/5`), unbudgeted collapse (`immediate` `25.7%`, `fixed` `49.0%`, `exp_jitter` `48.9%`), and **`bullwhip_guard` fails (`32.6%`, `0/5` valid, `4,684` wasted)** because hot write-row lock queues stall DB progress internally before arrival dispersion rises (demonstrating why concurrency/lock admission control is essential alongside retry controls). Recorded deadlocks stay `0` because `lock_timeout = 45 ms` aborts waiters before PostgreSQL's `1 s` deadlock detector triggers.
- **Paper & Verification:** Updated `experiments/paper_numbers.py` (`1,299` macros, `tab_bench_m1.tex`, `tab_bench_m2.tex`), `docs/paper/paper_revised.tex`, and `docs/paper/paper_revised_overleaf.zip` (`20` entries). Re-ran `py -3.14 experiments/check_paper.py` + `python run_tests.py` after final edits.
- **Reproduce commands (inside Ubuntu WSL2, from repo root):**
  ```powershell
  wsl -d Ubuntu -- python3 testbed/load_benchmarks.py --imdb-dir /mnt/d/bullswhip_datasets --min-votes 25 --warehouses 4
  wsl -d Ubuntu -- python3 testbed/run_benchmarks_matrix.py --part all --seeds 101 102 103 104 105 --imdb-m2-lam 200 --imdb-m2-timeout 55 --tpcc-m2-lam 180 --tpcc-m2-pool 4 --tpcc-m2-timeout 45
  python testbed/aggregate_benchmarks.py
  python experiments/paper_numbers.py
  py -3.14 experiments/check_paper.py
  ```

---

## 13. Strict Evidence-Based Research Audit (27–28 Nov 2026)

- **Scope:** Full read-only audit of code, raw testbed runs, `results_v3/`, `docs/paper/paper_revised.tex`, `docs/paper/references.bib`, and `paper_revised_overleaf.zip` (no code or paper files modified).
- **Verified Passing / Reproducible:**
  - Read-only test suites: `tests/test_m2_selfcheck.py` (`17/17` PASS), `tests/test_phase1_fixes.py` (`13/13` PASS), `tests/test_testbed_offline.py` (`6/6` PASS); on-disk reports `results_v3/simulation/validation_results.md` (`141` PASS / `0` FAIL / `25` INFO) and `results/simulation/m1_selfcheck.md` (`41/41` PASS).
  - Pre-registration integrity: `testbed/tb.py`, `testbed/run_matrix.py`, `testbed/aggregate_v2.py` SHA-256 hashes still match `testbed/PREREGISTRATION_runs_v2.md` byte-for-byte.
  - Paper build & figures: `experiments/paper_numbers.py` dry-run reproduces `docs/paper/numbers.tex` (`1,299` macros) and all `14` `docs/paper/generated/*.tex` files byte-for-byte; `py -3.14 experiments/check_paper.py` -> `OK` (`281` macro occurrences, `23` cited keys); all `3` figures in `docs/paper/figures_v3/` match `results_v3/` SHA-256; `docs/paper/paper_revised_overleaf.zip` (`20` entries) matches `docs/paper/`. All `23` cited BibTeX keys exist and are relevant.
  - Simulation & aggregator spot-checks: sampled `results_v3/simulation/` & `results_v3/baselines/` & `results_v3/sensitivity/` JSONs match re-execution (`0.0` diff); `aggregate.py`, `aggregate_v2.py`, `v2_overload_onset.py`, `aggregate_realquery.py`, and `aggregate_benchmarks.py` reproduce their JSON outputs from raw runs.
- **Unresolved Issues Found (to resolve before submission):**
  - **Critical:**
    1. `testbed/run_realquery_matrix.py:79` & `testbed/runs_rq/m2_periodic/fail_fast_s101/summary.json:13` used `work_rows=8000`, contradicting `paper_revised.tex:426` (`5,000`-row joins).
    2. `wasted_work` mismatch: `testbed/tb_benchmarks.py:488-496` counts SQL abort exceptions (`timeouts == wasted_work` in `70/70` M2 runs), whereas `testbed/tb_realquery.py:446-465` counts only post-deadline completions (`27/35` equal).
    3. Uncontended latencies (`0.17`, `16.7`, `1.17`, `18.5`, `5.4–55.6`, `17.7`, `8.73`, `23.0 ms` in `paper_revised.tex:349,426,444-445`) have no generating script or saved output in the repo.
    4. `testbed/runs_rq/m2_stable140/` (`35` completed runs, `96.2–100.0%` success) is silently omitted from `aggregate_realquery.py` and the paper; closed worker-pool saturation invalidates open-loop validity in Stage H (`0/10`), `rq_m2` (`0/5` unbudgeted), `imdb_m2` (`1/5–2/5`), and `tpcc_m2` (`0/5–2/5`).
  - **Major:**
    1. `_guard_beta` in `tb_realquery.py` & `tb_benchmarks.py` mixes `L0` `sched_ts` with `L1` `time.time()` over a `2.0 s` window (confounded under `1.11–2.03 s` lag in `tpcc_m2/bullwhip_guard`), doubles `guard_bucket_cap` vs `src/m2sim.py`, and refills using mean `cfg.lam`.
    2. Undisclosed TPC-C deviations in `tb_benchmarks.py:294,338,470` (`200`-item hotspot out of `100,000`, hardcoded `BETWEEN 2980 AND 3000`, transaction resampling on retry).
    3. `paper_revised.tex:37` Abstract conflates `5 seeds each` / `Clause 2.4--2.8` across IMDb M1 (`n=4` on `jitter+coalesce/jitter`) and TPC-C M1 (read-only join).
    4. `experiments/run_m1_phase_factorial.py:70-78` resets `b=0` post-warmup (vs `src/m1sim.py:219-224` `b_start` carry-over); `aggregate_realquery.py`/`aggregate_benchmarks.py` use `eps=0.0` (vs `0.05`), arithmetic ratio CIs (vs v2 geometric), plug-in `cF2`, and include warmup ticks in scalar M2 counters; host Python `3.9.10` / `py -3.14` environment differs from `requirements.txt`.
  - **Minor:** `14` uncited entries & metadata issues in `references.bib` (`brooker2015timeouts` year `2019`, `chen2000quantifying` DOI `.12069`, `xu2023bouncer` arXiv note, `finch2009incremental` `.tex` URL); `% [AUTHOR]` markers at `paper_revised.tex:83` & `505` (line numbers shifted from `82`/`458`); stale `run_tests.py` counts (`40/11/5`), stale `README.md`, stale `"cumulative retry quota"` label in `run_overload_baselines.py:204`, stale `"0 delay"` docstring in `run_m2_matrix.py:10`, unused `tab_skew.tex` & `m2_curves.png` Panel C label collisions.
- **Next:** Choose **Option A** (update `paper_revised.tex`, `references.bib`, aggregators, and record uncontended latency microbenchmark without re-running full matrices) or **Option B** (fix `tb_realquery.py`/`tb_benchmarks.py` bugs and re-run WSL2 M2 suites before regenerating paper).
