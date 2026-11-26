# Bullwhip-Style Variance Amplification in Cache–Pooler–Database Pipelines

**A measurement and simulation study of cache expiry and client retries**

Author: Sabhya Agarwal, Department of Artificial Intelligence and Data Science
Status: **draft for mentor review, 17 October 2026** (not submitted anywhere)

This repository holds the source code, raw data, results and LaTeX source of the paper draft [`docs/paper/paper_revised.tex`](docs/paper/paper_revised.tex). Every number in the draft is generated from the result files in [`results_v3/`](results_v3/); none is typed by hand.

> **Earlier version.** An earlier version was posted as a preprint, *"A Unified Theory of Two-Sided Variance Amplification in Multi-Tier Databases"* (DOI [10.13140/RG.2.2.26891.04646](https://doi.org/10.13140/RG.2.2.26891.04646)). This draft replaces it. Several of its claims are withdrawn because the repository's own data do not support them (see [What was withdrawn](#what-was-withdrawn-and-why)).

---

## 1. The question in one paragraph

A database read usually passes through a cache (Redis) and a connection pooler (PgBouncer) before it reaches the database (PostgreSQL). Each tier acts on local information. Supply-chain research calls the resulting effect the **bullwhip effect**: variance grows from stage to stage. Lee et al. (1997) give four causes for it, and two of them have direct counterparts in such a pipeline:

| Supply-chain cause | Pipeline counterpart | Called |
| :--- | :--- | :--- |
| Order batching | Many cache keys expiring together → bursts of duplicate database reads (cache stampede) | **M1** |
| Rationing game | Client timeouts → retries that add load exactly when the database is slow (retry storm) | **M2** |

**Research question:** how far does this analogy carry in practice? Can supply-chain metrics show *where* variance is amplified in a cache → pooler → database pipeline, and which mitigations remove it?

## 2. Main results

All numbers come from `results_v3/` through `experiments/paper_numbers.py`.

1. **A dispersion metric with few false alarms but limited power.** R̃ (R-tilde) is a tier's Fano factor (variance/mean of counts per window) divided by the value expected under independent thinning or fan-out.
   - **False alarms.** The paper's decision rule (95 % interval above 1.05) was tested on 18 null pipelines, where nothing amplifies. These cover Poisson, autocorrelated (AR(1)-Cox) and regime-switching (MMPP) inputs, at two run lengths, with 1,000 replications each and the miss ratio estimated from the data. Its false-positive rate is at most **0.019**. The unadjusted variance ratio flags every thinned null (**1.00**).
   - **Power.** At the length of one testbed run it detects R̃ ≈ 1.18 in **86 %** of runs, but R̃ ≈ 1.10 in only **21 %**.
   - **Blind spots.** R̃ is blind to the mean, and it does **not** flag retry storms under stable overload.
2. **Real stack (Redis + PgBouncer + PostgreSQL), first round.** Adding request coalescing (single-flight) to a fixed TTL policy lowers backend variance in the three stages with low pool utilisation (ρ ≈ 0.14–0.15) and much less in the one stage with high utilisation (ρ ≈ 0.78).
   - **Effect size.** Identical TTL + coalescing against identical TTL, same seed, same arrival stream: **74–78 %** lower at low utilisation, **20 %** lower at high utilisation (2 seeds, one of them unpaired).
   - **The cause is open.** The high-utilisation stage also differs in request rate, skew, cache hit rate, pool size and machine.
   - **Basis.** 53 runs. 49 are valid; 4 were excluded by the validity filter, all of them in Stage A, and they are reported as outcomes.
   - **Status.** The runs are preliminary: 2–3 seeds, two machines. A one-machine second round (v2) was run on 17 Oct 2026; see the next bullet. The paper reports both rounds.
   - **Second round (v2).** One machine, 5 seeds, 70 runs, of which 60 are valid. The analysis was fixed in advance in `testbed/PREREGISTRATION_runs_v2.md`; the file was not public before the runs (deviations D-1 and D-2 are recorded in it). Output: `results_v3/realstack_v2/realstack_v2_results.md`.
     - **Coalescing, pool 24 (ρ ≈ 0.15):** backend variance ×**0.28** [0.25, 0.32] with jittered TTLs and ×**0.24** [0.21, 0.27] with identical TTLs (5 paired seeds each), as predicted. With coalescing R̃ is ≈ 1 and no amplification is detected; every policy without coalescing amplifies in 5/5 seeds.
     - **Pool 5:** all 10 runs without coalescing (identical, jitter) overloaded.
       - About one TTL after the warm-up fill, PgBouncer's queue rose to 155 waiting clients and stayed there.
       - Backend throughput was pinned at the pool's capacity (49 requests/s), and dispatch lag reached about 200 s.
       - These runs are invalid by the fixed rule, so the pool-5 contrasts and the utilisation interaction cannot be estimated.
       - With coalescing, all 10 runs are valid (at most 8 clients waiting).
     - **Phase assignment:** slot-x17 / slot is 1.05 [0.80, 1.39] at pool 24 and 0.94 [0.80, 1.11] with flushes: not distinguishable. Neither slot policy is distinguishable from jitter.
     - **Identical vs jitter:** identical TTLs give 1.22× [1.08, 1.36] (pool 24) and 1.38× [1.25, 1.53] (flushes) the variance of jitter.
3. **TTL staggering: it depends on how phases are assigned (simulation).** A factorial sweep covers 7 assignments × refetch latency L_f ∈ {1, 2, 4} × TTL R ∈ {20, 40, 80} × Zipf s ∈ {0.8 … 2.0}: 45 settings, 5 seeds each, common random numbers.
   - **Round-robin in popularity order** (`k mod R`, the "staggered" policy of earlier drafts) is worse than random jitter whenever L_f ≥ 2 (30/30 settings, 1.09–1.89× the variance) and slightly better at L_f = 1 (14/15 settings).
   - **Assignments that keep popular keys apart** are better than jitter: `17k mod R` in 43/45 settings and the golden-ratio sequence in 44/45. Neither is ever worse, and both lower the peak and p99 pooler backlog.
   - **Withdrawn.** The earlier claim "staggered TTLs are worse than jitter" and Conjecture 1 rested on the round-robin assignment only, so both are withdrawn. The real-stack "staggered" row (1.40×) did not measure staggering (see below).
4. **Metastable failure from retries (simulation).** In this simulator, timed-out requests stay queued and still use server time ("wasted work"). The experiment applies a short overload (λ = 150 against capacity 100 for 50 or 200 ticks), then returns to λ = 80.
   - Unbudgeted retries (immediate, fixed backoff, exponential backoff with jitter) **never recover: 0/5 seeds**.
   - Fail-fast, load shedding, the static retry budget, BullwhipGuard and the admission-control baselines recover in **5/5** seeds.
5. **Baselines: BullwhipGuard, the adaptive retry controller from the earlier version, is *not* better.**
   - Under sustained overload, only the admission-control baselines inspired by CoDel, DAGOR and Breakwater keep a success rate of **61–67 %**. All other policies, BullwhipGuard included, reach **0.3 %**.
   - BullwhipGuard's one measured advantage: after the 200-tick trigger it recovers in **915** ticks, against **1,426** for a static retry budget.

### What was withdrawn, and why

| Earlier claim | Why it is withdrawn |
| :--- | :--- |
| Real-stack retry table (Table III of earlier drafts) | Its raw runs in `testbed/runs_m2/` contain no database work (success rate 0, backend variance 0), so the table cannot be regenerated. |
| Write-path / row-lock abort results | No raw data in the repository supports them. |
| Lead-time effect | The swept parameter is extra retry backoff, not an information delay between tiers. |
| "BullwhipGuard is superior" | The baseline tables above contradict it. |
| 10.57×, 382×, eBPF/Prometheus claims | Not supported by any experiment in the repository. |
| "Theorems" on Zipf inversion, staggering and similar | Downgraded to a remark (duplicate misses). |
| "Deterministic staggering is worse than jitter" (Conjecture 1, the "most novel result") | It holds only for round-robin phases in popularity order; balanced assignments that separate popular keys are better than jitter (factorial sweep). |
| Real-stack "staggered TTLs gave 1.40× the variance of jitter" (Stage D) | The testbed's "staggered" policy offset only the warm-up expiries, which all fall inside the discarded warm-up; in the analysed window it is identical TTL with flushes, and Stage D had no identical control. |
| "Coalescing lowers variance by 68–76 % relative to jitter" | That comparison changed the TTL policy too. The paper now reports coalescing at a fixed TTL policy (74–78 %). |
| Paired-by-seed real-stack ratios against jitter in stages A and C | The v1 load generator shared one RNG between arrivals and jitter TTLs, so those jitter runs had a different arrival stream (`testbed/check_pairing.py`). |

The M2 numbers in earlier drafts came from a simulator in which timed-out work left the server at no cost. The simulator now keeps timed-out attempts queued (wasted work), and every M2 result was regenerated on 17 Oct 2026 (see [`HANDOFF_PROGRESS.md`](HANDOFF_PROGRESS.md)).

---

## 3. Repository layout

```text
.
├── README.md                    this file
├── HANDOFF_PROGRESS.md          detailed log of this revision: each fix, its evidence, measured runtimes
├── requirements.txt             pinned Python packages
├── run_tests.py                 runs all 214 automated checks (no Docker needed)
├── reproduce.py                 convenience CLI; writes to results/ (scratch), never to results_v3/
│
├── src/                         library code
│   ├── ampmetric.py             metrics: gain G, Fano factor, R̃, block bootstrap, streaming (EWMA) estimator
│   ├── ampsim.py                small reference simulators used by the metric validation suite
│   ├── m1sim.py                 M1 simulator: clients → cache (TTL policies, coalescing) → pooler → database
│   └── m2sim.py                 M2 simulator: timeouts, retries, wasted work, 10 retry/overload policies
│
├── experiments/                 drivers that produce the paper's results
│   ├── run_m1_matrix.py         M1 simulation matrix + Figure 1
│   ├── run_m1_phase_factorial.py  phase assignment × L_f × R × s factorial (Table "factorial")
│   ├── run_m1_coalesce_2x2.py   {identical, jitter} × {no coalescing, coalescing} in simulation
│   ├── run_m1_skew_sweep.py     earlier round-robin vs jitter sweep across Zipf skew (superseded, kept)
│   ├── run_rt_validation.py     false-positive rate and power of the R̃ decision rule
│   ├── run_m2_matrix.py         M2 simulation matrix (Table "M2 matrix")
│   ├── run_m2_metastability.py  trigger-then-removal experiment (Table "metastability")
│   ├── run_overload_baselines.py  10 policies under overload (Table "baselines")
│   ├── run_sensitivity_sweeps.py  timeout / capacity / retry-delay / max-retries sweeps
│   ├── paper_numbers.py         results_v3/ → docs/paper/numbers.tex (1,073 macros) + docs/paper/generated/*.tex
│   └── check_paper.py           static check of the LaTeX: macros, citations, files, flagged phrases, macro provenance
│
├── testbed/                     real-stack harness (Docker: Redis 6380, PgBouncer 6433, PostgreSQL 5433)
│   ├── docker-compose.yml       pinned images; init.sql creates the 1,000-row table
│   ├── tb.py                    M1 load generator and per-tier counters (one run = one cell); v2: pre-generated
│   │                            arrival schedule, client-clock expiry, pooler sampler, applied pool and versions
│   ├── run_matrix.py            runs the v1 cells of stages A–D, or the v2 campaign (--campaign v2)
│   ├── PREREGISTRATION_runs_v2.md  design, contrasts, predictions and validity rule of the v2 re-run
│   ├── aggregate.py             v1 raw runs → results_v3/realstack/ (validity filter, excluded runs as outcomes)
│   ├── aggregate_v2.py          v2 raw runs → results_v3/realstack_v2/ (implements the pre-registration file)
│   ├── v2_overload_onset.py     v2 pooler-queue onset + run settings → results_v3/realstack_v2/overload_onset.json
│   │                            (descriptive, added after the results: deviation D-3)
│   ├── check_pairing.py         which v1 same-seed runs share an arrival stream
│   ├── runs/{A,B,C,D}/<cell>/   raw v1 data: meta.json, summary.json, counts.npz (53 runs)
│   ├── runs_v2/{L,H,F}/<cell>/  raw v2 data: meta.json, summary.json, counts.npz, pooler.npz (70 runs) + progress.log
│   ├── tb_m2.py, run_m2_matrix.py, aggregate_m2.py   M2 real-stack harness (needs redesign, see §7)
│   └── runs_m2/                 M2 smoke runs without database work (kept as evidence, not used)
│
├── tests/                       141 metric checks + 40 M1 + 17 M2 + 11 regression + 5 offline testbed
├── config/                      experiment parameters as JSON (stages, grids, seeds)
│
├── results_v3/                  ★ the results the paper uses (17 Oct 2026)
│   ├── simulation/              m1_results, m1_phase_factorial, m1_coalesce_2x2, m1_skew_sweep, rt_validation,
│   │                            validation_results, m2_results, m2_metastability (.json + .md)
│   ├── realstack/               realstack_results, pairing_check (.json + .md), stack versions
│   ├── realstack_v2/            realstack_v2_results (.json + .md), realstack_v2_curves.png, overload_onset.json
│   ├── baselines/, sensitivity/ overload baselines and sweeps
│   ├── figures/                 m1_curves.png, m2_curves.png, realstack_curves.png
│   └── *.log, run_log*.txt      run logs with exit codes and runtimes
├── results/                     scratch default output folder; old contents, do not quote (see results/README.md)
│
└── docs/paper/
    ├── paper_revised.tex        ★ the draft
    ├── numbers.tex              generated: every number in the draft
    ├── generated/               generated: the data tables
    ├── figures_v3/              the three figures the draft includes
    ├── references.bib
    └── paper_revised_overleaf.zip   upload to Overleaf to compile
```

`_TO_DELETE_LATER/` (old drafts, old results, review notes, earlier documents) and `.claude/` (local editor settings) are not part of the project. Do not send them.

---

## 4. Quick start (about 5 minutes, no Docker)

Requirements: Python 3.14.7 was used; other versions have not been tested. The packages are pinned in `requirements.txt`: numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2, psycopg2-binary 2.9.13, redis 8.1.0. The last two are needed only for the real-stack testbed.

```bash
pip install -r requirements.txt
```

```bash
python run_tests.py
```

`run_tests.py` runs all **214 checks**:

| Suite | Checks |
| :--- | ---: |
| Metric validation (V1–V11) | 141 |
| M1 simulator self-check | 40 |
| M2 simulator self-check | 17 |
| Regression | 11 |
| Offline testbed checks | 5 |

On the development laptop the suite takes about 95 s and exits 0.

To regenerate every number and table in the paper from `results_v3/`, then check the LaTeX:

```bash
python experiments/paper_numbers.py
```

```bash
python experiments/check_paper.py
```

To compile the paper, upload `docs/paper/paper_revised_overleaf.zip` to Overleaf (*New project → Upload project*). A local build works too: run `pdflatex`, then `bibtex`, then `pdflatex` twice, on `paper_revised.tex` inside `docs/paper/`.

---

## 5. Where each result in the paper comes from

Runtimes were measured on the development laptop: AMD Ryzen 9 6900HS, 16 GB RAM, Windows 11, single process. Simulations use fixed seeds (101–105), so a rerun reproduces the JSON exactly; only the runtime line in the `.md` reports changes.

| Paper item | Produced by | Output in `results_v3/` | Runtime |
| :--- | :--- | :--- | ---: |
| R̃ false-positive rate and power (Metrics section) | `experiments/run_rt_validation.py` | `simulation/rt_validation.*` | 506 s (15 processes) |
| Unadjusted-ratio false-positive rate (check V9) | `tests/test_validation_suite.py --out-dir results_v3/simulation` | `simulation/validation_results.*` | about 2 min |
| Figure 1: M1 simulation curves | `experiments/run_m1_matrix.py` | `simulation/m1_results.*`, `figures/m1_curves.png` | 580 s |
| Table: phase-assignment factorial | `experiments/run_m1_phase_factorial.py` | `simulation/m1_phase_factorial.*` | 669 s (parallel) |
| Coalescing at a fixed TTL policy (simulation) | `experiments/run_m1_coalesce_2x2.py` | `simulation/m1_coalesce_2x2.*` | not recorded |
| Earlier round-robin skew sweep (cited, superseded) | `experiments/run_m1_skew_sweep.py` | `simulation/m1_skew_sweep.*` | 360 s |
| Tables + Figure 2: real-stack M1, all stages, excluded runs | `testbed/aggregate.py` on `testbed/runs/` | `realstack/realstack_results.*`, `figures/realstack_curves.png` | < 1 min (collection: 150 s per run) |
| Pairing check (real stack) | `testbed/check_pairing.py` | `realstack/pairing_check.*` | < 10 s |
| Table: M2 simulation matrix | `experiments/run_m2_matrix.py` (5 seeds) | `simulation/m2_results.*`, `figures/m2_curves.png` | 3,522 s |
| Table: metastability (trigger-then-removal) | `experiments/run_m2_metastability.py` | `simulation/m2_metastability.*` | 167 s |
| Table: overload baselines | `experiments/run_overload_baselines.py` | `baselines/overload_baselines.*` | 235 s |
| Retry-delay paragraph | `experiments/run_sensitivity_sweeps.py` | `sensitivity/sensitivity_results.*` | 1,019 s |

### Regenerating `results_v3/` from scratch

With no `--out-dir`, every script writes to `results/`, so a quick or partial run never overwrites the paper's results. To regenerate the paper's copies, pass the output folder explicitly. Run from the repository root:

```bash
python experiments/run_m2_metastability.py --out-dir results_v3/simulation
```

```bash
python experiments/run_m1_skew_sweep.py --out-dir results_v3/simulation
```

```bash
python experiments/run_m1_phase_factorial.py --out-dir results_v3/simulation
```

```bash
python experiments/run_m1_coalesce_2x2.py --out-dir results_v3/simulation
```

```bash
python experiments/run_rt_validation.py --out-dir results_v3/simulation
```

```bash
python tests/test_validation_suite.py --out-dir results_v3/simulation
```

```bash
python experiments/run_overload_baselines.py --out-dir results_v3/baselines
```

```bash
python experiments/run_sensitivity_sweeps.py --out-dir results_v3/sensitivity
```

```bash
python experiments/run_m2_matrix.py --seeds 101 102 103 104 105 --out-dir results_v3/simulation --fig-dir results_v3/figures
```

```bash
python experiments/run_m1_matrix.py --seeds 101 102 103 104 105 --out-dir results_v3/simulation --fig-dir results_v3/figures
```

```bash
python testbed/aggregate.py --out-dir results_v3/realstack --fig-dir results_v3/figures
```

```bash
python testbed/check_pairing.py
```

Then copy `results_v3/figures/m1_curves.png` and `realstack_curves.png`, and `results_v3/realstack_v2/realstack_v2_curves.png`, into `docs/paper/figures_v3/`, and run `paper_numbers.py` and `check_paper.py` as in §4. The whole sequence takes about 2 h.

`reproduce.py` wraps the same scripts with shorter flags (`--env`, `--verify`, `--sim-m1`, `--sim-m2`, `--baselines`, `--sensitivity`, `--tables`, `--figures`, `--quick`, `--guide`). It writes to `results/`.

---

## 6. Real-stack testbed (optional, needs Docker)

```bash
cd testbed
docker compose up -d
```

This starts Redis (port 6380), PgBouncer in transaction-pooling mode (port 6433) and PostgreSQL 16 (port 5433). All three images are pinned by digest. The versions recorded for the 17 Oct runs are PostgreSQL 16.15, PgBouncer 1.26.0 and Redis 7.4.11 (`results_v3/realstack/testbed_versions_2026-10-17.json`).

**v2 re-run (run on 17 Oct 2026).** `testbed/PREREGISTRATION_runs_v2.md` fixed the design before any v2 data existed:
- **Cells and seeds.** Three single-factor stages: L = low utilisation, H = as L with pool 5, F = as L with a flush every 40 s. 14 cells × 5 seeds = 70 runs, about 3.2 h of machine time as planned (3.5 h in practice, because the 10 overloaded pool-5 runs took about 6 min each).
- **What it tests.** Its contrasts, decision rule, predictions and validity rule.
- **How it was run.**
  - The campaign was started before the file was made public (deviation D-1).
  - A Windows Update restart killed one cell that had written no data; that cell was run once more (deviation D-2).
  - After the results were seen, a descriptive diagnostic of the pooler-queue onset was added (`testbed/v2_overload_onset.py`, deviation D-3). It is not a test.
  - The machine must not sleep or restart during the runs.
- **To reproduce** (cells with a `summary.json` are skipped):

```bash
python testbed/run_matrix.py --campaign v2 --list
```

```bash
python testbed/run_matrix.py --campaign v2
```

```bash
python testbed/aggregate_v2.py
```

```bash
python testbed/v2_overload_onset.py
```

Then copy `results_v3/realstack_v2/realstack_v2_curves.png` into `docs/paper/figures_v3/` and rerun `experiments/paper_numbers.py`.

**v1 cells.** Back in the repository root, list the cells that are done and pending, then run the missing ones:

```bash
python testbed/run_matrix.py --list --stage-c-seeds 1 2 3
```

```bash
python testbed/run_matrix.py --stage-c-seeds 1 2 3
```

**The four stages:**

| Stage | Load | Pool | Utilisation ρ | Notes |
| :--- | :--- | :--- | :--- | :--- |
| A | 150 req/s, Zipf 1.0 | 8 connections | ≈ 0.78 | High utilisation |
| B | 400 req/s, Zipf 1.5 | 24 connections | ≈ 0.14 | |
| C | 400 req/s, Zipf 1.5 | 24 connections | ≈ 0.15 | Random or periodic arrivals |
| D | as B | 24 connections | ≈ 0.15 | Cache flush every 40 s |

- **Run length:** 150 s per run, 0.1 s ticks, first 16 s discarded as warm-up.
- **Validity filter:** a run counts only if the load generator's 99th-percentile dispatch lag is below one tick (100 ms) and at most 1 % of backend requests were lost. The filter was set after the first runs had been seen. Excluded runs are reported as outcomes in the paper (Table "excluded") and at the end of `results_v3/realstack/realstack_results.md`.
- **Pairing (v1):** in stages B and D all same-seed runs share one arrival stream. In stages A and C the jitter runs do not (`results_v3/realstack/pairing_check.md`).
- **`testbed/runs/A/jitter_stable_s4/` is empty.** No data was recorded for that cell. The folder was created on 17 Oct 2026 at 04:28, one second after the excluded seed-4 identical run ended; that run had been hit by the external stop of the stack. The folder could not be removed from the assistant's environment (access denied); delete it by hand.
- **"staggered" (v1):** offsets only the warm-up expiries and equals identical TTL in the analysed window. Use `slot` (persistent per-key phase, round-robin) or `slot-x17` (persistent, `17k mod 40`) for staggering.
- **Machines.** Two machines were used (recorded per run in `meta.json`):
  - Stages B and D, plus Stage A coalesce/refresh-ahead seed 1, ran on 10 Oct 2026 in a 1-CPU Ubuntu sandbox with native services, using a 400-row table.
  - All other runs used a Windows 11 laptop with Docker Desktop: Stages A and C on 11 Oct, and Stage C seeds 2–3 on 17 Oct.

**Database workload:** each backend request is a primary-key lookup plus `pg_sleep` (0.15 s in Stage A, 0.10 s in the others) on a 1,000-row table, not a real query mix. The Ubuntu sandbox runs used a 400-row table.

Stage parameters (rates, skew, pool sizes, sleep times, seeds, policies) are in `config/testbed_m1.json`.

---

## 7. Limitations and open work

- **Few seeds, partly unpaired:** 2–3 seeds per real-stack cell, and only 1 for Stage A refresh-ahead. In stages A and C the ratios against jitter are unpaired. The v2 re-run (5 seeds, one machine) is in the paper, but at pool 5 only its coalescing runs are valid, so neither round measures the coalescing effect at high utilisation.
- **Two machines, two clocks, a synthetic workload:** real-stack v1 runs come from two machines. Their expiry used the server clock while the comparison used the client clock, with the offset not recorded. The database work is `pg_sleep`.
- **M1 simulator is open loop:** the refetch latency does not depend on the pooler backlog, so the model cannot show amplification across tiers.
- **No real-stack retry (M2) data.** `tb_m2.py` needs a redesign: its failures are load-independent, and `statement_timeout` does not cover time spent waiting in PgBouncer.
- **Stage A load generator:** it needs a non-blocking redesign. Three of the four excluded runs come from its scheduling lag.
- **The phase-assignment result has only a heuristic explanation** (overlapping miss windows of hot keys), no proof.
- **M2 review items are deferred:** the retry-related findings of the October review (simulator queue model, retry budget, `load_shedding` ≡ `fail_fast`, retry null of R̃, Table IV/VI reporting) are not addressed in this revision. See `review/07_response_and_status.md`.
- **The retry baselines are simplified.** The CoDel-, DAGOR- and Breakwater-inspired policies are approximations, not the published systems. Envoy retry budgets, SRE adaptive throttling and Protego are not compared.
- **Items for the author to fill in** are marked `[AUTHOR]` in the draft: AI-use statement wording, Lee et al. theorem numbering, the author list of Heiss & Wagner (1991).
- **No license yet.** Add a `LICENSE` file before any public release. The earlier README showed a CC BY 4.0 badge, but there is no license file.

Planned next study: report the v2 campaign in the paper; then a closed-loop cache model, a real query workload and an analysis of the phase-assignment effect.

---

## 8. AI assistance

The 17 Oct 2026 revision (simulator fix, validity filters, regenerated results, the rewritten draft and this README) was prepared with the help of an AI coding assistant (Claude Code). [`HANDOFF_PROGRESS.md`](HANDOFF_PROGRESS.md) logs every change and its evidence. The draft's acknowledgment section has an `[AUTHOR]` marker for the final wording.
