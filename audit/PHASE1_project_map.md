# Phase 1 — Project Map & Contribution→Evidence Mapping

**Audit target:** `bullswhip_database-main` (branch `v2`)
**Paper draft:** `docs/paper/paper_revised.tex` ("Bullwhip-Style Variance Amplification in Cache–Pooler–Database Pipelines: A Measurement and Simulation Study of Cache Expiry and Client Retries")
**Author (non-anonymized in draft):** Sabhya Agarwal
**Draft status (per README):** "draft for mentor review, 17 October 2026 (not submitted anywhere)"
**Audit date:** 2026-11-28
**Tagging convention:** `VERIFIED` = I confirmed it directly (file/line or command output). `INFERRED` = strongly implied by code/docs but not independently executed. `UNVERIFIED` = asserted but not yet checked (deferred to a later phase).

> Ground-rule compliance: no existing file has been modified. This report is new, under `/audit`. No code has been *run* yet — Phase 1 is read-only mapping. Execution/reproduction begins in Phase 2.

---

## 1. What the project is

A measurement + simulation study arguing that two failure modes in a Redis→PgBouncer→PostgreSQL pipeline are instances of the supply-chain **bullwhip effect**:

- **M1** = cache stampede ↔ Lee et al.'s *order batching* (synchronized TTL expiry → duplicate backend reads).
- **M2** = retry storm / metastable failure ↔ Lee et al.'s *rationing game* (client timeouts → retries that add load when the backend is slow).

The central metric is a **fan-out-adjusted dispersion ratio** `R̃` (thinning-normalised Fano factor). Evidence comes from (a) two simulators, (b) a `pg_sleep`-based real-stack testbed (two measurement rounds), and (c) a real-SQL testbed on PostgreSQL 18.6 across three schemas (synthetic range joins, IMDb, TPC-C).

The repository is unusually **self-critical**: `README.md` contains a "What was withdrawn, and why" table, and `review/` holds the author's own prior review rounds. Many overclaims from an earlier preprint (ResearchGate DOI `10.13140/RG.2.2.26891.04646`) are explicitly retracted in this draft.

---

## 2. Reproduction architecture (how a number reaches the paper)

```
src/*.py  ──►  experiments/*.py ───►  results_v3/**/*.json(+.md)  ─┐
(simulators   (sim drivers,                                        │
 & metric)     seeds 101–105)                                      ├─► experiments/paper_numbers.py
                                                                   │      ├─► docs/paper/numbers.tex  (1299 \newcommand macros)
testbed/tb*.py ─► testbed/runs*/  ─► testbed/aggregate*.py ───────┘      └─► docs/paper/generated/*.tex (14 data tables)
(real-stack      (committed raw                                                         │
 load gens)       .npz/.json)                                                           ▼
                                                                          docs/paper/paper_revised.tex
                                                                                        │
                                               experiments/check_paper.py  ◄────────────┘  (static validator)
```

Two facts that matter for the rest of the audit (both **VERIFIED**):

1. **All raw testbed data is committed.** `testbed/runs/` (53 v1 runs), `testbed/runs_v2/` (70 v2 runs), `testbed/runs_rq/` (130 real-SQL runs), `testbed/runs_bench/` (130 IMDb+TPC-C runs), `testbed/runs_m2/` (15 discarded M2 smoke runs). The aggregators read these files. **⇒ The real-stack tables can be regenerated WITHOUT Docker/Postgres**, which is the primary reproduction path for Phase 2. Only *collecting new* runs needs the live stack.
2. **`check_paper.py` enforces numeric provenance.** Every `\newcommand` macro in `numbers.tex` carries a trailing comment naming a `results_v3/...` source file, and the checker fails if that file is missing or not under `results_v3/`. So every *numeric* claim in the paper is mechanically tied to a result file. (It does **not** check that the value equals what the result file currently contains — that is Phase 3.)

---

## 3. Project map (directories that matter)

| Path | Role |
| :--- | :--- |
| `src/ampmetric.py` | Metric suite: `G`, Fano `F`, `R̃` (`pair_stats`/`Rt`), block bootstrap, `classify` decision rule, closed forms (Lee Thm3, Chen bounds), `StreamingDispersionTracker` (EWMA). |
| `src/m1sim.py` | M1 simulator: clients → on-demand/scheduled cache (TTL policies, 4 phase maps, coalescing, xfetch) → FIFO pooler. Open-loop. |
| `src/m2sim.py` | M2 simulator: Poisson arrivals, FIFO server, timeout-once + **wasted work**, 10 retry/overload policies incl. BullwhipGuard. |
| `src/ampsim.py` | Reference generators (AR(1), refill counts) used by the validation suite. |
| `experiments/` | Drivers producing paper results + `paper_numbers.py` (macro generator) + `check_paper.py` (static LaTeX check). |
| `testbed/tb.py` / `tb_realquery.py` / `tb_benchmarks.py` / `tb_m2.py` | Real-stack load generators (v1 `pg_sleep`; real-SQL; IMDb/TPC-C; discarded M2). |
| `testbed/aggregate*.py` | Raw runs → `results_v3/` (validity filtering, contrasts, pairing). |
| `testbed/PREREGISTRATION_runs_v2.md` | Pre-specified design/contrasts/validity for round 2. |
| `results_v3/` | **The results the paper uses.** (`results/` is scratch — README says "do not quote".) |
| `tests/` | `test_validation_suite.py` (metric, V1–V11), `test_m1_selfcheck.py`, `test_m2_selfcheck.py`, `test_phase1_fixes.py`, `test_testbed_offline.py`. `run_tests.py` claims 214 checks. |
| `docs/paper/` | `paper_revised.tex` (the draft), `numbers.tex`, `generated/*.tex`, `figures_v3/`, `references.bib`. |
| `docs/report/` | A longer project report (`report.tex`, 1433 lines) — separate artifact, same results. |
| `review/` | Author's own prior review rounds (00–07). Context, not a deliverable. |
| `_TO_DELETE_LATER/` | Superseded drafts/results. README: "not part of the project." **Excluded from this audit** unless a claim traces into it. |
| `graphify-out/` | Third-party code-graph tool cache. Not project code. |

---

## 4. Claimed contributions (verbatim intent from `paper_revised.tex` §Introduction, lines 50–57)

- **C1.** A *mapping* of order batching→cache expiry (M1) and rationing game→client retries (M2), with where the analogy breaks. Novelty hedge: "to our knowledge [bullwhip ideas] have not been applied jointly to cache expiry and client retries in front of a database."
- **C2.** A dispersion ratio `R̃` (thinning/fan-out-normalised Fano factor), with measured false-positive rate on independent/autocorrelated/regime-switching nulls and measured power against injected batching; plus stated blind spots (mean-blind; misses retry storms under stable overload).
- **C3.** Two rounds of real-stack measurement of TTL policies + request coalescing. Round 2 pre-specified (contrasts/predictions/validity fixed in a repo file before runs), 5 paired seeds, one machine.
- **C4.** A factorial simulation of TTL phase assignment under on-demand refill, showing deterministic staggering can beat or lose to jitter depending on whether popular keys are kept apart.
- **C5.** A retry simulator with wasted work + a trigger-then-removal experiment showing metastable collapse under unbudgeted retries and recovery under budget/shedding/admission control.
- **C6.** A real-SQL testbed (PostgreSQL 18.6) across three workloads (synthetic range joins, IMDb 5-table joins, TPC-C read/write OLTP) replicating M1 coalescing + M2 retry collapse "without synthetic `pg_sleep`."

---

## 5. Contribution → Code → Evidence mapping

Status column = Phase-1 evidence linkage only (files exist + code implements the mechanism). Whether the numbers *reproduce* and *match the paper* is Phase 2/3.

| # | Contribution | Implementing code | Driver(s) | Result artifact(s) in `results_v3/` | Paper location | Status |
| :-- | :--- | :--- | :--- | :--- | :--- | :--- |
| C1 | Bullwhip→pipeline mapping + analogy limits | `src/ampmetric.py` (`lee_thm3_var`, `retry_mean_gain`), `src/m2sim.py` (`theoretical_retry_multiplier`) | — (analytical) | — (Eqs 1–6, derivations) | §II (Tab. I `tab:mapping`), §III | **VERIFIED** code exists; **UNVERIFIED** novelty (Phase 4) |
| C2 | `R̃` metric + FPR/power characterization | `src/ampmetric.py` (`pair_stats`→`Rt`, `bootstrap_ci`, `classify`, `StreamingDispersionTracker`) | `experiments/run_rt_validation.py`; `tests/test_validation_suite.py` (V9) | `simulation/rt_validation.{json,md}`; `simulation/validation_results.{json,md}` | §III Metrics (macros `Rtv*`, `FPRthinR`) | **VERIFIED** linkage; formula matches paper (see §6) |
| C3 | Two rounds real-stack TTL + coalescing | `testbed/tb.py`, `run_matrix.py`, `aggregate.py`, `aggregate_v2.py`, `check_pairing.py`, `PREREGISTRATION_runs_v2.md` | raw: `testbed/runs/{A..D}` (53), `testbed/runs_v2/{L,H,F}` (70) | `realstack/realstack_results.*`, `realstack/pairing_check.*`, `realstack_v2/realstack_v2_results.*`, `realstack_v2/overload_onset.json` | §V (Tabs `m1_realstack`,`excluded`,`v2_contrasts`,`v2_policies`,`v2_excluded`; Figs `realstack_curves`,`v2`) | **VERIFIED** raw data + code present |
| C4 | Phase-assignment factorial (simulation) | `src/m1sim.py` (`stagger_phases`: rank_rr/coprime/golden/random_once), `pooler` | `run_m1_phase_factorial.py`, `run_m1_coalesce_2x2.py`, `run_m1_matrix.py`, `run_m1_skew_sweep.py` (superseded) | `simulation/m1_phase_factorial.*`, `m1_coalesce_2x2.*`, `m1_results.*`, `m1_skew_sweep.*` | §IV (Tab `factorial`, Fig `m1_sim`) | **VERIFIED** linkage |
| C5 | Retry simulator + metastability + baselines | `src/m2sim.py` (10 policies, wasted work) | `run_m2_metastability.py`, `run_m2_matrix.py`, `run_overload_baselines.py`, `run_sensitivity_sweeps.py` | `simulation/m2_metastability.*`, `m2_results.*`, `baselines/overload_baselines.*`, `sensitivity/sensitivity_results.*` | §VII (Tabs `m2_matrix`,`meta`,`baselines`) | **VERIFIED** linkage |
| C6 | Real-SQL testbed (synthetic / IMDb / TPC-C) | `testbed/tb_realquery.py`, `tb_benchmarks.py`, `run_realquery_matrix.py`, `run_benchmarks_matrix.py`, `load_benchmarks.py`, `aggregate_realquery.py`, `aggregate_benchmarks.py`, `init_realquery.sql`, `init_benchmarks.sql` | raw: `testbed/runs_rq/` (130), `testbed/runs_bench/` (130) | `realstack_rq/realquery_results.*`, `realstack_bench/bench_results.*` | §V.C (`sec:m1rq`, Tabs `rq_m1`,`bench_m1`), §VII (Tabs `rq_m2`,`bench_m2`) | **VERIFIED** raw data + code present |

**Every one of the 6 contributions has both implementing code and a committed result artifact.** No contribution is unsupported at the file level. (Whether results reproduce/match is Phase 2–3.)

---

## 6. Early spot-checks performed in Phase 1

- **`R̃` formula consistency — VERIFIED.** Code computes `Rt = R / (1 + cF2/F_up)` with `R = D_dn/D_up` and `cF2 = (1−m)/m`, `m = G`. This is algebraically identical to the paper's `R̃ = F_dn / (G·F_up + |1−G|)` for Bernoulli thinning (I expanded both). Consistent.
- **Numeric provenance — VERIFIED (mechanism).** `check_paper.py` requires every macro to name an existing `results_v3/` source. 1299 macros defined in `numbers.tex`.
- **Honesty markers — VERIFIED.** The streaming estimator docstring states "No eBPF or Prometheus integration exists in this repository"; `check_paper.py` BANS stale phrases ("eBPF", "10.57", "382", "we prove", "token bucket", "pre-registered" unless qualified). This is consistent with the README's withdrawn-claims table.

---

## 7. Claims that are NOT backed by a repository artifact (flagged)

The paper is carefully scoped, so there are few. These are the Phase-1 flags (to be resolved in later phases):

| Flag | Claim | Why flagged | Resolve in |
| :-- | :--- | :--- | :--- |
| F1 | Novelty: "to our knowledge not applied jointly to cache expiry and client retries in front of a database" (C1) | Novelty is a literature claim; no artifact can support it | Phase 4 |
| F2 | 3 recent refs `mehan2026retry`, `lavi2026difftry`, `alvaro2025formal` (`@misc`, 2025–2026) positioned as "closest to our M2 part" | 2026-dated `@misc` entries must be confirmed to exist and say what's claimed | Phase 4 |
| F3 | "High-utilisation coalescing effect could not be measured" (both rounds) | Honestly stated as a *gap*, not a claim — but means a headline comparison (util × coalescing interaction) has **no estimate**; reviewers may read this as an incomplete core result | Phase 5 |
| F4 | Abstract reductions "36.5%–55.7% (22.2%–54.4% over jitter)" and all `\…Red`/success-rate macros | Mechanically provenanced, but values not yet checked against current result files | Phase 3 |
| F5 | Round-2 "pre-specified" status (D-1: plan not public before runs; hash logged) | Not a false claim — the paper discloses it — but "pre-registration in a private repo file" is weaker than it may sound and is a likely reviewer target | Phase 5/6 |

No claim in the draft was found that is *contradicted* by the presence/absence of code at this stage. (Earlier-preprint overclaims such as "10.57×", "382×", eBPF/Prometheus, "first closed-form", Conjecture 1 are already withdrawn per README §"What was withdrawn" and actively banned by `check_paper.py`.)

---

## 8. Reproduction-readiness notes (for Phase 2)

- **Python version mismatch — VERIFIED risk.** `requirements.txt` pins `numpy==2.5.3`, `scipy==1.18.1`, `matplotlib==3.11.2` (require Python ≥3.11; README says Python 3.14.7 was used). The machine's default interpreter is **Python 3.9.10**, and `python3` is not on PATH. The pinned stack will not install on 3.9. Phase 2 must locate a ≥3.11 interpreter or install version-compatible packages, and note any numeric drift.
- **Two reproduction tiers:**
  - *No-stack (should run anywhere with Python+numpy+scipy):* all simulations (`experiments/*.py`), the metric validation suite, the testbed **aggregators** over committed raw data, `paper_numbers.py`, `check_paper.py`, `run_tests.py`.
  - *Live-stack (Docker + Postgres/PgBouncer/Redis, optional):* only *new* data collection via `tb*.py`. Not required to reproduce existing tables. IMDb/TPC-C also need bulk data loads (`load_benchmarks.py`, external IMDb datasets) — likely **not reproducible here**; will be reported as such.
- **Determinism:** README claims fixed seeds (101–105) make JSON reruns exact. To be tested in Phase 2.

---

## 9. Open question for you (needed for Phases 4–6)

The brief says "Review the paper as three strict reviewers for **[conference]**" and the novelty check targets "recent proceedings of the **target conference**." The draft is in **IEEEtran `conference` 10pt** format and is **not anonymized** (author name + email on the title page). To calibrate Phases 4 (venue proceedings), 5 (reviewer norms/scores), and 6 (page limit, anonymity, reproducibility/ethics checklist), I need the intended venue.

I will ask this explicitly in the summary message so we can lock it before Phase 4/5.

---

## 10. Phase 1 conclusion

- Project structure fully mapped; all 6 claimed contributions have implementing code **and** a committed result artifact (file-level **VERIFIED**).
- Numeric provenance is enforced by tooling; `R̃` formula matches the paper.
- No contribution is evidence-less at the file level; 5 claims are flagged for later phases (novelty, 2026 refs, the un-measured high-utilisation interaction, un-checked numbers, private-"pre-registration" framing).
- Key Phase-2 risk identified: **Python 3.9 vs. pinned 3.11+/3.14 stack.**
- Need the **target conference** from you before Phase 4/5.
