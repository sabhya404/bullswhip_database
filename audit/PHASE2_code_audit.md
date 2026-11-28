# Phase 2 — Code Audit & Reproduction

**Scope chosen by author:** Fast verification (~30–45 min): pinned env rebuild, full re-aggregation of all committed real-stack raw data, reduced-seed sim determinism/reproduction, the full automated suite, and a full read-audit of the claim-driving code.
**Env:** Python **3.14.0** venv (scratch), pinned **numpy 2.5.3 / scipy 1.18.1 / matplotlib 3.11.2** installed cleanly (Phase-1 "3.9 vs pinned" risk resolved by using `py -3.14`). `psycopg2`/`redis` skipped — the live stack (Docker/PostgreSQL/Redis) is **not available** on this machine, so real-stack data cannot be *re-collected*; it is verified via committed raw data + aggregators.
**Tagging:** VERIFIED (ran it / read the exact line), INFERRED, UNVERIFIED.

> No existing file modified. All regenerated output went to scratch; the one new file under the repo is `audit/phase2_checks/verify_core.py` (audit-authored test).

---

## 1. Headline

**The code runs, every automated check passes, and the committed results reproduce. No correctness bug was found in the metric, the two simulators, the real-SQL/benchmark drivers, or the five aggregators.** The issues below are reproducibility and transparency items (mostly LOW), and almost all are already disclosed in the paper/README. Two things stand out positively and are worth stating up front:

- **Baselines are not strawmen.** Under sustained overload the author's *own* method (BullwhipGuard) **loses** to the CoDel/DAGOR/Breakwater-inspired baselines (0.3% vs 61–67% success), and the paper says so. This is the opposite of baseline-rigging.
- **The "null estimated from the data" concern is analysed, not hidden.** `run_rt_validation.py` compares oracle / plug-in / per-resample cF2 and shows the choice is immaterial — the correct way to handle that quasi-leakage.

---

## 2. What was executed (VERIFIED)

| Action | Result |
| :--- | :--- |
| Build Python 3.14 venv + pinned deps | numpy 2.5.3 / scipy 1.18.1 / matplotlib 3.11.2 — clean install |
| `run_tests.py` suites (run individually; 5-min combined timeout is just slowness) | **218 checks, 0 failures**: validation 141, m1 self-check 41, m2 self-check 17, phase1 13, offline 6 |
| Re-aggregate v1 (`aggregate.py`) | JSON **bit-identical** to committed `results_v3/realstack/` |
| Re-aggregate v2 (`aggregate_v2.py`) | JSON **bit-identical** to committed `results_v3/realstack_v2/` |
| Re-aggregate IMDb+TPC-C (`aggregate_benchmarks.py`) | Identical except bootstrap-CI endpoints at ~1e-14 (point estimates exact) |
| Re-aggregate real-SQL (`aggregate_realquery.py`) | Identical except bootstrap-CI endpoints at ~1e-14 (point estimates exact) |
| Determinism of bench aggregation (run twice here) | **Byte-identical** → the 1e-14 vs committed is cross-env BLAS summation order, not RNG |
| `audit/phase2_checks/verify_core.py` (8 independent checks) | **All PASS** (see §4) |
| Reduced-seed sim re-run vs committed (metastability / coalesce / baselines) | *see §7 — folded in on completion* |

**⇒ Contributions C3 (two real-stack rounds) and C6 (IMDb/TPC-C/real-SQL) reproduce from committed raw data.** The raw *measurements* themselves cannot be independently re-collected here (no live stack); that limit is noted in every relevant finding.

---

## 3. Data-leakage / contamination review (VERIFIED — none hidden)

This is a measurement/simulation paper, so "train/test contamination" maps to *using the data to set the null or the decision*. Three places were examined:

1. **Null parameter (miss ratio / cF2) estimated from the same run used to decide.** Real, and **explicitly analysed**: `run_rt_validation.py` runs oracle (true cF2), plug-in (whole-run estimate), and per-resample modes; the paper reports "no material difference." Not hidden leakage.
2. **Peak-window selection** (pick the window where R̃ peaks, then test its CI) is a multiple-comparison. **Mitigated**: the FPR validation measures the false-positive rate *at the peak*, so the reported FPR already prices in the selection.
3. **Round-1 validity rule set after seeing runs**, and all excluded runs sit in the most-utilised stage. This is post-hoc selection. **Disclosed** as a limitation; excluded runs reported as outcomes. (Reviewer-facing; Phase 5.)

No covert leakage. Seeds are explicit (101–105) and simulators are byte-deterministic (verify_core check 8).

---

## 4. Independent verification (VERIFIED — `audit/phase2_checks/verify_core.py`, all PASS)

Re-derives the central mechanisms from `src/` rather than trusting the author's tests:

| Check | Result |
| :--- | :--- |
| R̃ code == paper closed form `F_dn/(G·F_up+|1−G|)` | match to **2.2e-16** |
| Thinning null reads R̃≈1 (not amplification) | R̃=1.006 where raw R=3.29 would falsely flag |
| Pure duplication reads as amplification | R̃=2.37 (>1) |
| M1 coalescing lowers backend variance (same seed) | 509.7 → 19.3 var(L2) |
| M2 fail_fast offered gain G=1 (no retries) | G=1.0000 |
| M2 immediate amplifies offered load | G=3.975 |
| M2 wasted work occurs under overload (metastability ingredient) | 199,063 wasted completions |
| M1 simulator deterministic for fixed seed | identical L2 |

---

## 5. Findings (ranked by severity; file/line/fix)

No finding is a correctness bug. Severity reflects risk to the submission, not to execution.

### P2-1 — Pinned stack needs Python ≥3.11; no floor is enforced — **MEDIUM (reproducibility)**
- **Where:** `requirements.txt` (numpy==2.5.3, scipy==1.18.1). Header says "Python 3.14.7" but nothing enforces it; the box default is Python 3.9.10, on which the pins **cannot install**.
- **Impact:** A reviewer running `pip install -r requirements.txt` on a default interpreter fails with no clear message. (The artifact otherwise reproduces on 3.14.)
- **Fix:** Add a `.python-version` / `python_requires>=3.11`, or a one-line interpreter check at the top of `run_tests.py`/`reproduce.py` (`sys.version_info >= (3,11)`), and state the floor in the README quick-start. *(Audit will not edit until approved.)*

### P2-4 — "IMDb/TPC-C" access popularity is synthetic Zipf, not data-derived — **MEDIUM (transparency; also Phase 3)**
- **Where:** `testbed/tb_benchmarks.py:143–149` — `empirical_imdb_weights=False` (default), so the 400 hot keys (top-voted titles, `:123–142`) are accessed with a synthetic Zipf(1.5) ranking, **not** by real vote counts. The *query content* is real IMDb/TPC-C SQL (true 5-table cast join `:219–230`; real `FOR UPDATE` New-Order `:288–302`).
- **Impact:** Paper prose "official IMDb datasets (367,955 rated…)" can read as if the access distribution is empirical. The table captions **do** state "400 hot keys, Zipf s=1.5", so it is disclosed, but the prose/caption gap is a likely reviewer snag. The code even has the empirical path built and switched off.
- **Fix:** One clause in §V.C / §VII making explicit that key *popularity* is synthetic Zipf over real rows (vote-weighting available but unused), or flip `empirical_imdb_weights=True` for IMDb and re-run (needs the stack).

### P2-7 — No offline test for the IMDb/TPC-C driver or the bench/rq aggregators — **MEDIUM (coverage)**
- **Where:** `tests/test_testbed_offline.py` covers `tb_m2` and `tb_realquery` (`build_query_spec`, `deadline_exceeded`, single-flight) but **nothing imports `tb_benchmarks.py`**, and only `aggregate_m1/m2` validity rules are tested — `aggregate_benchmarks.py` / `aggregate_realquery.py` have no unit test.
- **Impact:** C6's cross-workload generalization rests on driver code that (a) can't be re-run here and (b) has no offline check of its query builders, deadline/wasted-work accounting, single-flight, or TPC-C txn mix. A silent regression there would be invisible.
- **Fix:** Add offline unit tests mirroring the `tb_realquery` ones for `tb_benchmarks` (`_exec_imdb`/`_exec_tpcc_*` SQL shape & params, `_compute_m1_ttl` slot phase, SingleFlight follower semantics) and a tiny synthetic-fixture test for `aggregate_benchmarks`/`aggregate_realquery` (paired ratio + validity). *(Audit can supply these to `/audit` on request.)*

### P2-3 — Stale automated-check count — **LOW (docs)**
- **Where:** `README.md` ("all 214 checks"; table lists 141/40/17/11/5). Actual: **218** (141/41/17/13/6). Individual suites self-report 41, 13, 6.
- **Fix:** Update the four numbers and the total.

### P2-5 — Ratio-averaging convention differs across aggregators — **LOW (consistency)**
- **Where:** `aggregate_v2.py:100` uses the **geometric** mean (mean of per-seed log ratios); `aggregate_benchmarks.py:107` and `aggregate_realquery.py:114` use the **arithmetic** mean of per-seed ratios, with `reduction_pct = 100*(1−arithmetic_mean)` (`:109`/`:116`).
- **Impact:** Both are valid and each matches its own table caption, but the paper mixes conventions across Tables (v2 vs bench/rq). For near-1 ratios the gap is tiny; it grows with per-seed spread.
- **Fix:** Unify on the geometric (log-ratio) mean used by the pre-registered v2 analysis, or add a sentence noting bench/rq use the arithmetic mean.

### P2-6 — `ddof` convention differs M1 vs M2 — **LOW (consistency, negligible numerically)**
- **Where:** M1 variances & cross-seed SDs use `ddof=1`; M2 per-run offered variance (`run_m2_matrix.py:84`, `run_overload_baselines.py:92`) uses `np.var` default `ddof=0`, and the across-seed "±" is `ddof=0` in overload_baselines vs `ddof=1` in m2_matrix.
- **Impact:** (n−1)/n with n=2000–12288 → <0.05% on reported variances. Documented per-report, so not misleading.
- **Fix:** Unify to `ddof=1`, or leave (documented).

### P2-2 — Bootstrap-CI endpoints not bit-stable across environments — **LOW (reproducibility, informational)**
- **Where:** `ampmetric.bootstrap_ci` via `aggregate_benchmarks`/`aggregate_realquery`. Deterministic within one environment (verified: two runs here byte-identical); differs from committed only at ~1e-14 (BLAS summation order).
- **Impact:** None on any paper number (all round to 2–3 sig figs).
- **Fix:** None required; optionally note "CI endpoints may differ beyond ~12 sig figs across BLAS builds."

---

## 6. Methodology items that are NOT Phase-2 code bugs (cross-ref Phase 3/5)

All disclosed in the paper; listed so they are not lost:
- **High-utilisation × coalescing interaction is un-estimable** (every Stage-H no-coalescing run is invalid). A core comparison has no estimate (paper states this). → Phase 5.
- **Round-1:** 2–3 seeds, two machines/two clocks (offset unrecorded), validity rule set post-hoc, stages A/C ratios unpaired. → Phase 5.
- **Round-2 "pre-registration"** was a private repo file, hash logged at start (D-1), one run repeated after an OS restart (D-2), descriptive quantities added post-hoc (D-3). All disclosed. → Phase 5/6.
- **Simplified CoDel/DAGOR/Breakwater controllers** — disclosed as not the published systems. → Phase 5.
- **Simulators open-loop (M1) / unit-service, single-tick locks (M2)** — disclosed in Limitations. → Phase 5.

---

## 7. Simulation reproduction (reduced-seed) — VERIFIED

Re-ran three sim drivers to scratch and diffed JSON against committed `results_v3/simulation`:

| Driver | Result |
| :--- | :--- |
| `run_m2_metastability.py` (C5 metastability, all 10 policies × 3 durations × 5 seeds) | **BIT-IDENTICAL** to committed |
| `run_m1_coalesce_2x2.py` (C4 sim coalescing) | identical except ~1e-14 float (var computations) |
| `run_overload_baselines.py` (C5 baselines) | **BIT-IDENTICAL** to committed |

All three reproduced: two bit-identical, one matching to ~14 significant figures (BLAS summation order on variance, same benign effect seen in the bench/rq aggregation). The simulators are byte-deterministic (verify_core check 8). (Note: the metastability sim builds very large overload backlogs — hundreds of thousands of queued items, as the paper reports — which stresses memory on a small box.)

---

## 8. Phase 2 conclusion

- Pinned env reproduces; **218/218 automated checks pass**; **8/8 independent audit checks pass**.
- **All real-stack tables (incl. IMDb/TPC-C) reproduce from committed raw data**; sims are deterministic.
- **No correctness bug, no hidden data leakage, no rigged baselines.** Code quality is high (relative paths, explicit seeds, honest self-limiting).
- Open items: **P2-1** (Python floor, MEDIUM), **P2-4** (synthetic IMDb/TPC-C popularity labeling, MEDIUM), **P2-7** (no offline test for the IMDb/TPC-C driver, MEDIUM); the rest LOW.
- Hard limit of this environment: the live-stack measurements (v1/v2 `pg_sleep`, real-SQL, IMDb/TPC-C) **cannot be independently re-collected** — only their committed raw data → tables path is verified.
