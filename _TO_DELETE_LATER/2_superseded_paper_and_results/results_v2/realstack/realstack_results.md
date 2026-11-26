# Real-stack M1 experiment results

40 completed runs (150 s each, 16 s warm-up discarded, 0.1 s ticks). R~ is the fan-out-adjusted ratio for lookups -> backend requests; decisions use a 95% block-bootstrap interval and a 5% margin.

## Stage B: stress (400 requests/s, Zipf 1.5, 24 server connections)

Windows are 0.1 s ticks: 1, 2, 4, 8, 16 ticks. Ratios are against jittered TTLs, paired by seed; lift is R~ lift at the window where jitter's R~ peaks; interval from seed 1.

| policy | seeds | backend gain G | backend variance per tick | variance ratio vs jitter (range) | R~ at 1 / 2 / 4 / 8 / 16 ticks | decision at own peak (all seeds agree?) | R~ lift vs jitter [95% interval, seed 1] | largest one-tick burst |
|---|---|---|---|---|---|---|---|---|
| coalesce | 3 | 0.071 | 2.83 | 0.32 (0.29 to 0.36) | 0.99 / 0.98 / 0.99 / 0.93 / 0.73 | indeterminate at 4 (peak 1.07) | 0.22 [0.14, 0.37] | 11 |
| identical | 3 | 0.095 | 11.79 | 1.32 (0.97 to 1.52) | 3.09 / 3.95 / 5.09 / 5.73 / 5.03 | amplifies at 8 (peak 5.75) | 1.95 [1.30, 2.95] | 34 |
| jitter | 3 | 0.093 | 9.01 | 1.00 (1.00 to 1.00) | 2.39 / 2.79 / 2.99 / 3.00 / 2.62 | amplifies at 16 (peak 2.89) | 1.00 | 25 |
| refresh-ahead | 3 | 0.079 | 3.21 | 0.36 (0.32 to 0.39) | 1.01 / 1.00 / 0.95 / 0.89 / 0.72 | indeterminate at 1 (peak 1.04) | 0.21 [0.13, 0.34] | 10 |

## Stage D: stress plus a cache flush every 40 s

Windows are 0.1 s ticks: 1, 2, 4, 8, 16 ticks. Ratios are against jittered TTLs, paired by seed; lift is R~ lift at the window where jitter's R~ peaks; interval from seed 1.

| policy | seeds | backend gain G | backend variance per tick | variance ratio vs jitter (range) | R~ at 1 / 2 / 4 / 8 / 16 ticks | decision at own peak (all seeds agree?) | R~ lift vs jitter [95% interval, seed 1] | largest one-tick burst |
|---|---|---|---|---|---|---|---|---|
| coalesce | 2 | 0.073 | 3.55 | 0.24 (0.23 to 0.26) | 1.21 / 1.34 / 1.49 / 1.72 / 1.55 | amplifies at 8 (peak 1.69) | 0.29 [0.13, 0.65] | 22 |
| jitter | 2 | 0.097 | 14.61 | 1.00 (1.00 to 1.00) | 3.73 / 4.82 / 5.73 / 6.31 / 5.57 | amplifies at 8 (peak 5.83) | 1.00 | 53 |
| slot | 2 | 0.101 | 15.00 | 1.02 (1.01 to 1.04) | 3.67 / 4.58 / 4.90 / 6.07 / 5.86 | amplifies at 16 (peak 5.21) | 0.89 [0.34, 2.12] | 53 |
| slot+coalesce | 2 | 0.075 | 3.53 | 0.24 (0.23 to 0.25) | 1.16 / 1.27 / 1.33 / 1.50 / 1.44 | indeterminate at 8 (peak 1.44) | 0.25 [0.10, 0.56] | 22 |
| staggered | 2 | 0.099 | 20.37 | 1.40 (1.35 to 1.44) | 5.11 / 7.07 / 8.52 / 9.73 / 7.96 | amplifies at 8 (peak 10.57) | 1.81 [0.93, 3.53] | 53 |

## Stage A: base load (150 requests/s, Zipf 1.0, 8 server connections)

Windows are 0.1 s ticks: 1, 2, 4, 8, 16 ticks. Ratios are against jittered TTLs, paired by seed; lift is R~ lift at the window where jitter's R~ peaks; interval from seed 1.

| policy | seeds | backend gain G | backend variance per tick | variance ratio vs jitter (range) | R~ at 1 / 2 / 4 / 8 / 16 ticks | decision at own peak (all seeds agree?) | R~ lift vs jitter [95% interval, seed 1] | largest one-tick burst |
|---|---|---|---|---|---|---|---|---|
| coalesce | 3 | 0.254 | 3.82 | 0.81 (0.77 to 0.83) | 1.00 / 0.99 / 0.96 / 0.88 / 0.82 | indeterminate at 2 (peak 1.06) | 0.86 [0.58, 1.23] | 12 |
| identical | 3 | 0.288 | 4.78 | 1.01 (0.96 to 1.07) | 1.11 / 1.17 / 1.27 / 1.27 / 1.17 | amplifies at 4 (peak 1.35) | 1.16 [0.79, 1.70] | 17 |
| jitter | 3 | 0.285 | 4.72 | 1.00 (1.00 to 1.00) | 1.11 / 1.11 / 1.07 / 1.11 / 0.98 | indeterminate at 8 (peak 1.16) | 1.00 | 17 |
| refresh-ahead | 3 | 0.317 | 5.93 | 1.26 (0.95 to 1.86) | 0.93 / 0.90 / 0.85 / 0.81 / 0.75 | indeterminate at 2 (peak 1.09) | 0.90 [0.63, 1.33] | 14 |

## Stage C: workloads (400 requests/s, Zipf 1.5, random & periodic arrivals)

Windows are 0.1 s ticks: 1, 2, 4, 8, 16 ticks. Ratios are against jittered TTLs, paired by seed; lift is R~ lift at the window where jitter's R~ peaks; interval from seed 1.

| policy | seeds | backend gain G | backend variance per tick | variance ratio vs jitter (range) | R~ at 1 / 2 / 4 / 8 / 16 ticks | decision at own peak (all seeds agree?) | R~ lift vs jitter [95% interval, seed 1] | largest one-tick burst |
|---|---|---|---|---|---|---|---|---|
| coalesce_periodic | 1 | 0.071 | 3.08 | 0.27 (0.27 to 0.27) | 0.83 / 0.88 / 0.80 / 0.77 / 0.66 | indeterminate at 2 (peak 0.88) | 0.25 [0.17, 0.38] | 9 |
| coalesce_random | 1 | 0.070 | 3.96 | 0.23 (0.23 to 0.23) | 0.82 / 0.75 / 0.66 / 0.59 / 0.47 | smooths at 1 (peak 0.82) | 0.36 [0.27, 0.51] | 11 |
| identical_periodic | 1 | 0.096 | 13.33 | 1.19 (1.19 to 1.19) | 2.95 / 3.94 / 5.31 / 5.66 / 5.38 | amplifies at 8 (peak 5.66) | 1.67 [1.15, 2.53] | 31 |
| identical_random | 1 | 0.093 | 12.69 | 0.74 (0.74 to 0.74) | 1.74 / 1.67 / 1.45 / 1.14 / 0.88 | amplifies at 1 (peak 1.74) | 0.75 [0.54, 1.14] | 32 |
| jitter_periodic | 1 | 0.096 | 11.24 | 1.00 (1.00 to 1.00) | 2.39 / 2.87 / 3.17 / 2.86 / 2.67 | amplifies at 4 (peak 3.17) | 1.00 | 33 |
| jitter_random | 1 | 0.097 | 17.12 | 1.00 (1.00 to 1.00) | 2.30 / 2.04 / 1.55 / 1.12 / 0.86 | amplifies at 1 (peak 2.30) | 1.00 | 61 |

## Validity checks

- Scheduling lag: worst 99th percentile 191827.6 ms and worst maximum 192219.2 ms against a 100 ms tick, over 40 runs.
- Backend requests sent versus statements received at PostgreSQL: worst difference 34.00 requests.
- Requests per run: 22139 to 62734.
