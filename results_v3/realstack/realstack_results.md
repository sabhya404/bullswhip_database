# Real-stack M1 experiment results

53 completed runs, 49 valid (150 s each, 16 s warm-up discarded, 0.1 s ticks). R~ is the fan-out-adjusted ratio for lookups -> backend requests; decisions use a 95% block-bootstrap interval and a 5% margin.

Provenance: stages B and D (and Stage A coalesce/refresh-ahead seed 1) ran on 10 Oct 2026 in a 1-CPU Ubuntu sandbox with native (non-container) services; the other Stage A runs and Stage C seed 1 ran on 11 Oct 2026, and Stage C seeds 2-3 plus one excluded Stage A run on 17 Oct 2026, on a Windows 11 laptop (Ryzen 9 6900HS) with Docker Desktop (per-run meta.json t_start).

Policy names: `identical+coalesce` is the v1 policy called `coalesce` (identical TTL plus request coalescing; review C-4). `staggered (warm-up offsets only)` gave 4 one-second offsets to the warm-up expiry, all inside the discarded 16 s warm-up, and plain TTL afterwards; in the analysed window it is an identical-TTL policy and does not measure staggering (review C-2/C-3). `slot (rank round-robin)` keeps a persistent per-key phase, with consecutive popularity ranks in consecutive 0.1 s slots.

## Stage B: 400 requests/s, Zipf 1.5, 24 server connections

Mean pool utilisation (Little's law) rho = lambda * G * S / pool = 400 * 0.085 * 0.10 s / 24 = **0.14** (configured pool; the applied pool was not recorded for v1 runs).

Windows are 0.1 s ticks: 1, 2, 4, 8, 16 ticks. Only valid cells are included (excluded runs are listed as outcomes below). Ratios are between same-seed runs. They are not paired samples against jitter: in these v1 runs the seed does not fix the arrival stream of policies that draw per-request random numbers (review C-6). The note (x-day) marks ratios that combine runs from runs started more than 6 h apart (in v1: a different machine or code version). The R~ lift is computed per seed at the window where that seed's jitter R~ peaks; mean (range over seeds). Decisions are per run at its own peak, counted over seeds.

| policy | valid seeds | backend gain G | backend variance per tick | variance ratio vs jitter (range) | R~ at 1 / 2 / 4 / 8 / 16 ticks | decisions at own peak (runs) | R~ lift vs jitter, per seed (range) | largest one-tick burst | delivered arrival Fano (L1) |
|---|---|---|---|---|---|---|---|---|---|
| identical+coalesce | 3 | 0.071 | 2.83 | 0.32 (0.29 to 0.36) | 0.99 / 0.98 / 0.99 / 0.93 / 0.73 | indeterminate 3 | 0.27 (0.22 to 0.30) | 11 | 1.05 |
| identical | 3 | 0.095 | 11.79 | 1.32 (0.97 to 1.52) | 3.09 / 3.95 / 5.09 / 5.73 / 5.03 | amplifies 3 | 1.80 (1.24 to 2.21) | 34 | 1.05 |
| jitter | 3 | 0.093 | 9.01 | 1.00 | 2.39 / 2.79 / 2.99 / 3.00 / 2.62 | amplifies 3 | 1.00 | 25 | 1.06 |
| refresh-ahead | 3 | 0.079 | 3.21 | 0.36 (0.32 to 0.39) | 1.01 / 1.00 / 0.95 / 0.89 / 0.72 | indeterminate 3 | 0.26 (0.21 to 0.33) | 10 | 1.05 |

## Stage D: as B, plus a cache flush every 40 s

Mean pool utilisation (Little's law) rho = lambda * G * S / pool = 400 * 0.089 * 0.10 s / 24 = **0.15** (configured pool; the applied pool was not recorded for v1 runs).

Windows are 0.1 s ticks: 1, 2, 4, 8, 16 ticks. Only valid cells are included (excluded runs are listed as outcomes below). Ratios are between same-seed runs. They are not paired samples against jitter: in these v1 runs the seed does not fix the arrival stream of policies that draw per-request random numbers (review C-6). The note (x-day) marks ratios that combine runs from runs started more than 6 h apart (in v1: a different machine or code version). The R~ lift is computed per seed at the window where that seed's jitter R~ peaks; mean (range over seeds). Decisions are per run at its own peak, counted over seeds.

| policy | valid seeds | backend gain G | backend variance per tick | variance ratio vs jitter (range) | R~ at 1 / 2 / 4 / 8 / 16 ticks | decisions at own peak (runs) | R~ lift vs jitter, per seed (range) | largest one-tick burst | delivered arrival Fano (L1) |
|---|---|---|---|---|---|---|---|---|---|
| identical+coalesce | 2 | 0.073 | 3.55 | 0.24 (0.23 to 0.26) | 1.21 / 1.34 / 1.49 / 1.72 / 1.55 | amplifies 2 | 0.27 (0.26 to 0.29) | 22 | 1.06 |
| jitter | 2 | 0.097 | 14.61 | 1.00 | 3.73 / 4.82 / 5.73 / 6.31 / 5.57 | amplifies 2 | 1.00 | 53 | 1.07 |
| slot (rank round-robin) | 2 | 0.101 | 15.00 | 1.02 (1.01 to 1.04) | 3.67 / 4.58 / 4.90 / 6.07 / 5.86 | amplifies 2 | 0.96 (0.89 to 1.02) | 53 | 1.09 |
| slot+coalesce | 2 | 0.075 | 3.53 | 0.24 (0.23 to 0.25) | 1.16 / 1.27 / 1.33 / 1.50 / 1.44 | indeterminate 2 | 0.24 (0.23 to 0.25) | 22 | 1.04 |
| staggered (warm-up offsets only) | 2 | 0.099 | 20.37 | 1.40 (1.35 to 1.44) | 5.11 / 7.07 / 8.52 / 9.73 / 7.96 | amplifies 2 | 1.56 (1.31 to 1.81) | 53 | 1.09 |

## Stage A: 150 requests/s, Zipf 1.0, 8 server connections

Mean pool utilisation (Little's law) rho = lambda * G * S / pool = 150 * 0.276 * 0.15 s / 8 = **0.78** (configured pool; the applied pool was not recorded for v1 runs).

Windows are 0.1 s ticks: 1, 2, 4, 8, 16 ticks. Only valid cells are included (excluded runs are listed as outcomes below). Ratios are between same-seed runs. They are not paired samples against jitter: in these v1 runs the seed does not fix the arrival stream of policies that draw per-request random numbers (review C-6). The note (x-day) marks ratios that combine runs from runs started more than 6 h apart (in v1: a different machine or code version). The R~ lift is computed per seed at the window where that seed's jitter R~ peaks; mean (range over seeds). Decisions are per run at its own peak, counted over seeds.

| policy | valid seeds | backend gain G | backend variance per tick | variance ratio vs jitter (range) | R~ at 1 / 2 / 4 / 8 / 16 ticks | decisions at own peak (runs) | R~ lift vs jitter, per seed (range) | largest one-tick burst | delivered arrival Fano (L1) |
|---|---|---|---|---|---|---|---|---|---|
| identical+coalesce | 3 | 0.254 | 3.82 | 0.81 (0.77 to 0.83) (x-day) | 1.00 / 0.99 / 0.96 / 0.88 / 0.82 | indeterminate 3 | 0.79 (0.60 to 0.90) | 12 | 1.01 |
| identical | 2 | 0.291 | 4.93 | 1.04 (1.00 to 1.07) | 1.13 / 1.20 / 1.30 / 1.23 / 1.06 | amplifies 2 | 1.05 (0.94 to 1.16) | 14 | 1.04 |
| jitter | 3 | 0.285 | 4.72 | 1.00 | 1.11 / 1.11 / 1.07 / 1.11 / 0.98 | indeterminate 3 | 1.00 | 17 | 0.98 |
| refresh-ahead | 1 | 0.285 | 4.60 | 0.95 (x-day) | 1.06 / 1.09 / 1.07 / 1.04 / 0.86 | indeterminate 1 | 0.90 | 12 | 1.06 |

## Stage C: 400 requests/s, Zipf 1.5, random & periodic arrivals

Mean pool utilisation (Little's law) rho = lambda * G * S / pool = 400 * 0.087 * 0.10 s / 24 = **0.15** (configured pool; the applied pool was not recorded for v1 runs).

Windows are 0.1 s ticks: 1, 2, 4, 8, 16 ticks. Only valid cells are included (excluded runs are listed as outcomes below). Ratios are between same-seed runs. They are not paired samples against jitter: in these v1 runs the seed does not fix the arrival stream of policies that draw per-request random numbers (review C-6). The note (x-day) marks ratios that combine runs from runs started more than 6 h apart (in v1: a different machine or code version). The R~ lift is computed per seed at the window where that seed's jitter R~ peaks; mean (range over seeds). Decisions are per run at its own peak, counted over seeds.

| policy | valid seeds | backend gain G | backend variance per tick | variance ratio vs jitter (range) | R~ at 1 / 2 / 4 / 8 / 16 ticks | decisions at own peak (runs) | R~ lift vs jitter, per seed (range) | largest one-tick burst | delivered arrival Fano (L1) |
|---|---|---|---|---|---|---|---|---|---|
| identical+coalesce_periodic | 3 | 0.071 | 2.91 | 0.26 (0.24 to 0.28) | 0.78 / 0.79 / 0.74 / 0.69 / 0.56 | indeterminate 1, smooths 2 | 0.24 (0.21 to 0.26) | 9 | 6.13 |
| identical+coalesce_random | 3 | 0.070 | 4.08 | 0.27 (0.23 to 0.32) | 0.85 / 0.79 / 0.71 / 0.61 / 0.50 | indeterminate 1, smooths 2 | 0.41 (0.36 to 0.48) | 12 | 10.56 |
| identical_periodic | 3 | 0.095 | 13.46 | 1.21 (1.14 to 1.31) | 3.00 / 4.05 / 5.30 / 5.69 / 5.17 | amplifies 3 | 1.84 (1.67 to 2.17) | 37 | 6.13 |
| identical_random | 3 | 0.095 | 16.16 | 1.08 (0.74 to 1.35) | 2.14 / 2.03 / 1.76 / 1.41 / 1.07 | amplifies 3 | 1.03 (0.75 to 1.27) | 42 | 10.56 |
| jitter_periodic | 3 | 0.095 | 11.06 | 1.00 | 2.30 / 2.73 / 2.90 / 2.73 / 2.21 | amplifies 3 | 1.00 | 38 | 6.07 |
| jitter_random | 3 | 0.096 | 15.22 | 1.00 | 2.10 / 1.94 / 1.57 / 1.20 / 0.90 | amplifies 3 | 1.00 | 61 | 10.08 |

## Coalescing at a fixed TTL policy

Variance ratio of the same TTL policy with and without request coalescing, per seed. Neither policy draws per-request random numbers, so same-seed runs on the same day and code version get the same arrival stream; the equal request counts below check this. (x-day) marks pairs started more than 6 h apart.

| stage | with coalescing | without | mean ratio | per seed (seed: ratio) |
|---|---|---|---|---|
| B | identical+coalesce | identical | 0.25 | s1: 0.24; s2: 0.20; s3: 0.29 |
| D | slot+coalesce | slot | 0.24 | s1: 0.25; s2: 0.22 |
| A | identical+coalesce | identical | 0.80 | s1: 0.82 (request counts differ) (x-day); s2: 0.77 |
| C | identical+coalesce_random | identical_random | 0.26 | s1: 0.31; s2: 0.19; s3: 0.28 |
| C | identical+coalesce_periodic | identical_periodic | 0.22 | s1: 0.23; s2: 0.18; s3: 0.24 |

## Excluded runs, reported as outcomes

Rule: a run is excluded if its p99 dispatch lag is at least one tick (100 ms) or more than 1% of its backend requests never reached PostgreSQL. This rule was set after the v1 data were seen (review C-11); the v2 campaign fixes it in advance (testbed/PREREGISTRATION_runs_v2.md). An excluded run means the load generator or the stack did not sustain the schedule, which is itself a result.

| run | day (UTC) | requests scheduled | lookups in analysed window | backend requests/s | statements/s | backend lost | G | lag mean / p99 / max (ms) |
|---|---|---|---|---|---|---|---|---|
| A/identical_stable_s3 | 2026-10-11 | 22525 | 20124 | 42.5 | 42.5 | 0 | 0.283 | 6.3 / 296.1 / 579.4 |
| A/identical_stable_s4 | 2026-10-16 | 22733 | 15949 | 40.2 | 37.8 | 314 | 0.337 | 22761.5 / 186284.9 / 194991.5 |
| A/refresh-ahead_stable_s2 | 2026-10-11 | 22441 | 19019 | 51.2 | 50.9 | 34 | 0.361 | 2193.2 / 7374.1 / 7610.9 |
| A/refresh-ahead_stable_s3 | 2026-10-11 | 22254 | 4272 | 9.8 | 9.8 | 0 | 0.306 | 131951.6 / 191827.6 / 192219.2 |

## Validity checks

- Scheduling lag: worst 99th percentile 191827.6 ms and worst maximum 194991.5 ms against a 100 ms tick, over 53 runs.
- Backend requests sent versus statements received at PostgreSQL: worst difference 314.00 requests.
- Requests per run: 22139 to 66112.
- Arrival dispersion per 0.1 s tick in the stable-load runs (review C-9): Fano factor of scheduled arrivals (L0) 0.95 to 1.11; of delivered arrivals (L1, every request does one GET) 0.94 to 1.11 in valid runs (0.94 to 12.59 over all runs). A Poisson schedule has Fano 1 for stable load; delivered values above the scheduled ones are clustering added by the load generator.
