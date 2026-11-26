# Pre-registration: real-stack campaign v2 (M1, cache expiry)

Written on 17 Oct 2026, **before any v2 run**. The only stack runs made with the v2 code before this file was written were two 30-second smoke tests (seed 1, `slot-x17` and `jitter+coalesce`) into a scratch folder. They checked the instrumentation, are not part of the campaign and are not analysed.

**Status of the registration.** This file is in the repository only; it is **not** publicly registered yet. To get a public timestamp, upload this file unchanged to OSF (or another registry) before starting the runs and add the link here. `run_matrix.py --campaign v2` writes this file's SHA-256 into `testbed/runs_v2/progress.log` when it starts, so later edits are detectable.

It answers review items P1.3–P1.7 and C-2–C-13 (`review/05_fix_roadmap.md`, `review/03_code_audit.md`).

## 1. Code and stack

The code is fixed before the runs:

| File | SHA-256 |
|---|---|
| `testbed/tb.py` | `54780231937dd9aafffcb957b5aea5dac8e1b9b95635b2e4aae7e031ba7b1629` |
| `testbed/aggregate_v2.py` (the analysis) | `5804cad86148ad1e9ad6042b63d746ae7fcf2ba87401d637b4a3b4ee857a252d` |
| `testbed/run_matrix.py` (the run order) | `d2736ce13bbc601abbe906fd491add8c7655b7c5bd8d4e00f1322f7df65853b8` |

Each run also stores the `tb.py` hash in its `meta.json` (`code_sha256`).

**Machine and stack.** One machine: the Windows 11 laptop (AMD Ryzen 9 6900HS) with Docker Desktop. The stack is `testbed/docker-compose.yml`, with every image pinned by digest:
- Redis 7.4.11;
- PgBouncer 1.26.0, transaction pooling;
- PostgreSQL 16.15.

**Recorded per run** (in `meta.json`):
- service versions;
- the PgBouncer `default_pool_size` read back with `SHOW CONFIG` before and after the run;
- the client–server clock offset before and after;
- the SHA-256 of the pre-generated arrival schedule;
- PgBouncer `SHOW POOLS` every 0.1 s (`pooler.npz`).

**Load generator.** One Python process with a dispatcher thread and 160 worker threads.

**Arrival schedule.** The schedule (times and keys) is generated before dispatch from its own random stream, so every policy with the same seed gets the identical request sequence. Per-request draws (TTL jitter) use a generator keyed by (seed, request id).

**Cache expiry** is set and checked on the client clock.

## 2. Design

**Common settings.**
- **Arrivals:** stable Poisson at 400 requests/s.
- **Keys:** Zipf s = 1.5 over 400 keys.
- **Backend statement:** `pg_sleep(0.1)` plus a one-row primary-key read.
- **TTL:** R = 4 s; jitter ± 0.4 s.
- **Slot policies:** 40 slots of 0.1 s.
- **Runs:** each run lasts 150 s; the first 16 s are discarded; counts are binned in 0.1 s ticks.

**Stages.** Each stage differs from stage L in one factor only.

| Stage | Change from L | Policies |
|---|---|---|
| L | none: PgBouncer pool 24 | identical, jitter, coalesce (= identical + coalescing), jitter+coalesce, slot, slot-x17 |
| H | pool 5 | identical, jitter, coalesce, jitter+coalesce |
| F | `FLUSHDB` every 40 s | identical, jitter, slot, slot-x17 |

**Seeds and run order.**
- Seeds 1, 2, 3, 4 and 5: 70 runs, about 3.2 hours.
- Order is seed-major (seed 1: L, H, F; then seed 2; …), so slow drift of the machine affects all policies alike.
- The order is fixed in `run_matrix.build_matrix_v2`.

**Policies.**
- `slot`: key k (popularity rank k + 1) has the persistent phase (k mod 40) × 0.1 s. Consecutive popularity ranks are in consecutive slots ("rank round-robin").
- `slot-x17`: the phase is ((17k) mod 40) × 0.1 s. Every slot has the same number of keys, but consecutive ranks are 17 slots apart.
- In both, a refilled key expires at the next occurrence of its phase at least R/2 after the refill.
- The v1 policy `staggered`, which put offsets in the warm-up only, is not run.

**Expected utilisation.** By Little's law, ρ = λ·G·S/pool. With the v1 backend gains G ≈ 0.07–0.10, ρ ≈ 0.12–0.17 in L and ρ ≈ 0.56–0.80 in H. The measured G and ρ per policy will be reported, whatever they are.

## 3. Outcomes

- **Primary:** the per-tick variance of backend dispatches (L2, count of backend queries sent per 0.1 s tick, ddof = 1) in the analysed window.
- **Secondary:**
  - the largest one-tick L2 burst;
  - the R̃ curve (lookups → backend) at windows of 1, 2, 4, 8 and 16 ticks, with the 95% block-bootstrap decision rule and the 5% margin used in v1;
  - the backend gain G;
  - PgBouncer clients waiting, p99 and maximum over the `SHOW POOLS` samples.
- **Diagnostics (reported, not tested):**
  - dispatch lag (mean, p99, maximum);
  - the Fano factor of scheduled (L0) and delivered (L1) arrivals;
  - backend requests not seen by PostgreSQL (L2 − L3);
  - the clock offset;
  - the applied pool.

## 4. Contrasts and statistics

**How a contrast is computed.**
1. For each seed, take the ratio of the outcome between two policies run on the same schedule.
2. Take the mean of the per-seed **log** ratios, with a 95% t-interval (n − 1 degrees of freedom), and report it back as a ratio [interval].
3. The decision is "lower" or "higher" if the interval excludes 1, and "not distinguishable" otherwise.

No other test is planned. Holm-adjusted p-values over the primary family are reported as a sensitivity check.

**Primary family** (backend variance):

| # | Stage | Contrast | Question |
|---|---|---|---|
| P-1 | L | jitter+coalesce / jitter | Effect of coalescing with jittered TTLs (review C-4) |
| P-2 | H | jitter+coalesce / jitter | Same, at high utilisation |
| P-3 | L | coalesce / identical | Effect of coalescing with identical TTLs |
| P-4 | H | coalesce / identical | Same, at high utilisation |
| P-5 | L | slot-x17 / slot | Does the phase assignment matter on hardware? |
| P-6 | F | slot-x17 / slot | Same, with periodic flushes |

**Secondary contrasts:**
- identical / jitter, in L, H and F;
- slot / jitter and slot-x17 / jitter, in L and F;
- for every contrast, the largest-burst ratio.

**Interaction.** Does the coalescing effect change with utilisation? For each seed compute (P-2 ratio) / (P-1 ratio), and (P-4 ratio) / (P-3 ratio), with a t-interval over seeds. This is the only test of a ρ effect. It is a two-level, single-factor change (pool 24 → 5), not a ρ sweep.

## 5. Predictions (written before the runs)

**Coalescing (P-1 to P-4).**
- **Source:** in v1 at low utilisation, identical+coalesce / identical was 0.18–0.31 per seed (stages B and C) and 0.24 / 0.22 for slot+coalesce / slot (stage D). This is the fixed-TTL comparison in `results_v3/realstack/realstack_results.md`.
- **Prediction:** P-1 and P-3 are "lower", with ratios well below 0.5.
- **No directional prediction for H or the interaction.** The v1 stage A (0.77–0.82) differed from B/C in seven factors, so it predicts nothing about pool size alone. Two effects pull in opposite directions:
  - longer fetches at pool 5 lengthen the stampede window, which favours coalescing;
  - queueing in the pooler can also spread the misses.

**Phase assignment (P-5, P-6).**
- **Source:** the M1 factorial sweep (`results_v3/simulation/m1_phase_factorial.md`, 17 Oct 2026). At TTL R = 40 ticks, relative to jitter J = 4:
  - **fetch latency 1 tick:** rank round-robin is 0.91–0.98 and ×17 is 0.95–0.97;
  - **fetch latency 2 ticks:** rank round-robin is 1.10–1.29 and ×17 is 0.89–0.95.
- **Caveat:** on this stack the fetch takes slightly more than one 0.1 s tick. The simulator is not calibrated to this workload: 1,000 keys and 300 requests per tick there, against 400 keys and 40 requests per tick here.
- **Prediction:** P-5 ≤ 1 (slot-x17 not worse than slot), possibly "not distinguishable", since the predicted difference is small when the fetch takes about one tick. No prediction for P-6.

Every result is reported whatever its direction.

## 6. Validity rule (fixed now)

A run is **valid** only if all four hold:
1. p99 dispatch lag < 100 ms (one tick);
2. at most 1% of its backend requests are missing at PostgreSQL (|L2 − L3| / L2 ≤ 0.01);
3. the PgBouncer `default_pool_size` read back before and after the run equals the configured pool;
4. its arrival-schedule SHA-256 equals that of the other runs of its seed.

**Invalid runs**
- They are kept on disk and never replaced or re-run.
- They are reported as outcomes in their own table: backend rate, G, scheduled requests, lag, clients waiting, and the reason.
- An invalid run in stage H means the load generator or the stack could not sustain the schedule at that utilisation, and that is a result.
- Every contrast is also reported with invalid runs included, as a sensitivity analysis.

**Infrastructure failures.** If the stack is unreachable at the start of a cell, `run_matrix.py` stops before the run and no `summary.json` is written. Such a cell is run once more after the stack is restored, and this is logged in `progress.log`. No other re-runs are allowed.

## 7. Stopping rule and deviations

- Exactly the 70 runs above. No seeds are added after looking at results.
- If the campaign cannot be completed, the completed runs are reported with the reason.
- Any change to the code, the design or the analysis after the first v2 run goes in a dated "Deviations" section appended below. It is reported in the paper.

## 8. Known limitations (not addressed by v2)

- The backend statement is a timer (`pg_sleep`) on a 1,000-row table. There is no buffer-pool, I/O or lock behaviour (review P2.1).
- There is a single Python load-generator process. Delivered-arrival dispersion is reported per run (C-9), but the generator is not replaced (P2.12).
- Only two utilisation levels exist (pool 24 and 5), which is not a ρ sweep (P2.2).
- Everything runs on one host with Docker Desktop (WSL2): network round trips are sub-millisecond, and the client and the services share CPUs.

## Deviations

**D-1 (17 Oct 2026, 08:38 local).** The campaign was started before this file was uploaded to a public registry, at the author's request. The file has therefore **no independent public timestamp**: the only record that the plan predates the data is the SHA-256 that `run_matrix.py` logged at the start of the campaign (`results_v3/realstack_v2_campaign.log` and `testbed/runs_v2/progress.log`): `73fc3ccaa044dab6c8287375cbb493035258aa97463e29762250dfb5bab891ab`. That hash covers this file as it was then, i.e. with this section reading "None yet." To check it, replace everything below the heading "## Deviations" by the single line "None yet." (with one blank line between the heading and that line, and a final newline; LF line endings) and hash the file; this was checked to give the logged hash. The code, the design and the analysis are unchanged; the hashes in Section 1 still match `tb.py`, `run_matrix.py` and `aggregate_v2.py`. The paper must call the analysis "specified in advance in a repository file", not "publicly registered".

**D-2 (17 Oct 2026, 19:25 local). Operating-system restart in the middle of a cell.**
- **What happened.** At 09:34:09 Windows Update (`MoUsoCoreWorker.exe`, reason "Operating System: Service pack (Planned)") restarted the machine. It shut down at 09:34:52 and booted at 09:35:04 (System event log, events 1074, 13 and 12). The campaign was in cell 20 of 70, `L/slot-x17_stable_s2`, which had started at about 09:33:41, so about 30 s into its 150 s run. The process was killed. The cell wrote no data: its directory is empty and has no `summary.json`. The 19 cells before it had all finished by 09:33:39 and are not affected.
- **Rule applied.** Section 6 covers a stack that is unreachable at the start of a cell, not a failure in the middle of one. Because the killed run wrote no data and nothing from it was seen, it is treated the same way: the cell is run once more, after the stack was restored, and this is logged in `progress.log`. No other cell is re-run.
- **Stack after the restart.**
  - The same three containers (created 11 and 16 Oct, restart policy `unless-stopped`) came back on their own.
  - Versions read back: PostgreSQL 16.15 and Redis 7.4.11.
  - Table `items` has 1,000 rows.
  - The code hashes still match Section 1.
  - `run_matrix.py` sets and reads back the PgBouncer pool size when it starts, as before.
- **Consequence for the design.** Seed 2 is split by the restart. Its L cells identical, jitter, coalesce, jitter+coalesce and slot ran before it; L slot-x17 and all of its H and F cells run after it. So:
  - the seed-2 pair of P-5 (slot-x17 / slot) straddles a restart of the machine and the containers;
  - the seed-2 pairs of P-1 and P-3 are entirely before the restart;
  - those of P-2, P-4 and P-6 are entirely after it.
  This is reported with the results. The analysis is unchanged.
- **Precautions for the rest of the campaign.**
  - The session holds a keep-awake request so that the machine does not idle-sleep. No system setting was changed, and Windows Update settings were not touched.
  - No restart was pending when the campaign resumed (the `RebootRequired` and `RebootPending` keys are absent), and the remaining runs fall inside the configured active hours (14:00–05:00).
- **Logs.** The resumed campaign writes to `results_v3/realstack_v2_campaign_part2.log`, so the first log, which holds the hash quoted in D-1, is not overwritten. When `run_matrix.py` starts again it logs this file's new SHA-256. This file differs from the hashed version only below "## Deviations".

**D-3 (17 Oct 2026, after the campaign and after reading its results). Descriptive additions to the analysis.**
- **What was added.**
  - All 10 stage-H runs without coalescing were invalid, so P-2, P-4 and the interaction cannot be estimated.
  - To describe what happened in those runs, `testbed/v2_overload_onset.py` was written after the results were seen. For every run it reads the raw `SHOW POOLS` samples and gives:
    - the first time 10, 50 and 100 clients were waiting;
    - the maximum number waiting;
    - the actual run length.
  - The output is `results_v3/realstack_v2/overload_onset.json`. The script also copies each run's settings and clock offsets from `meta.json` into that file, so the paper takes every v2 number from `results_v3/`.
  - The paper also reports these quantities, which the plan did not list:
    - the per-seed range of each contrast;
    - ρ per policy (Section 2 lists measured ρ; the formula is the v1 one, λ·G·S/pool);
    - the ρ that the policies without coalescing would have at pool 5 with the G they had at pool 24.
- **Status.** These are descriptive and are labelled as not pre-specified wherever they are used. No test, contrast, decision rule or validity rule was changed or added, and `aggregate_v2.py` is unchanged.
