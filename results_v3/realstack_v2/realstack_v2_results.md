# Real-stack campaign v2 (pre-registered)

Analysis plan: testbed/PREREGISTRATION_runs_v2.md. Runs: C:\Users\ronchi\OneDrive\Desktop\bullswhip_database-main\testbed\runs_v2. 70 completed runs, 60 valid. tb.py code versions (sha256): 54780231937d.

Ratios are paired: both runs of a seed used the same pre-generated arrival schedule (same schedule_sha256). Mean of the per-seed log ratios with a 95% t-interval over seeds, shown as a ratio [interval]. 'lower' / 'higher' means the interval excludes 1. Holm-adjusted p-values over the primary family are a sensitivity check.

## Per policy (valid runs)

| stage | policy | runs | G | backend variance per tick | largest one-tick burst | R~ at 1 / 2 / 4 / 8 / 16 | decisions at own peak | PgBouncer clients waiting p99 / max | delivered Fano (L1) | dispatch lag p99 max (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| F | identical | 5 | 0.097 | 18.43 | 48 | 4.72 / 6.64 / 8.10 / 8.94 / 7.68 | amplifies 5 | 2.3 / 27 | 1.05 | 0.7 |
| F | jitter | 5 | 0.097 | 13.37 | 49 | 3.42 / 4.68 / 5.67 / 6.46 / 6.09 | amplifies 5 | 0.0 / 23 | 1.05 | 0.7 |
| F | slot | 5 | 0.101 | 12.85 | 49 | 3.17 / 4.53 / 5.25 / 5.91 / 5.44 | amplifies 5 | 0.0 / 19 | 1.05 | 0.7 |
| F | slot-x17 | 5 | 0.100 | 12.15 | 44 | 3.00 / 4.00 / 4.11 / 4.06 / 3.32 | amplifies 5 | 0.0 / 26 | 1.05 | 0.7 |
| H | coalesce | 5 | 0.071 | 2.84 | 11 | 0.99 / 0.98 / 0.99 / 0.94 / 0.87 | indeterminate 5 | 3.3 / 6 | 1.05 | 0.7 |
| H | jitter+coalesce | 5 | 0.071 | 2.85 | 12 | 1.00 / 1.00 / 0.97 / 0.97 / 0.88 | indeterminate 5 | 3.0 / 8 | 1.05 | 0.7 |
| L | coalesce | 5 | 0.071 | 2.90 | 11 | 1.01 / 1.01 / 1.01 / 0.98 / 0.91 | indeterminate 5 | 0.0 / 0 | 1.05 | 1.2 |
| L | identical | 5 | 0.094 | 12.28 | 35 | 3.24 / 4.22 / 5.19 / 5.42 / 4.69 | amplifies 5 | 0.0 / 10 | 1.05 | 1.2 |
| L | jitter | 5 | 0.094 | 10.12 | 32 | 2.67 / 3.07 / 3.35 / 3.29 / 3.10 | amplifies 5 | 0.0 / 8 | 1.05 | 1.2 |
| L | jitter+coalesce | 5 | 0.071 | 2.84 | 11 | 0.99 / 0.98 / 0.97 / 0.95 / 0.83 | indeterminate 5 | 0.0 / 0 | 1.05 | 0.7 |
| L | slot | 5 | 0.098 | 10.27 | 28 | 2.60 / 3.36 / 3.87 / 4.20 / 3.75 | amplifies 5 | 0.0 / 5 | 1.05 | 0.7 |
| L | slot-x17 | 5 | 0.098 | 10.91 | 33 | 2.76 / 3.15 / 2.73 / 2.24 / 1.54 | amplifies 5 | 0.0 / 5 | 1.05 | 0.7 |

## Contrasts: backend variance ratio (valid runs)

| stage | contrast | primary | seeds | ratio [95% CI] | decision | Holm p | largest-burst ratio | including invalid runs |
|---|---|---|---|---|---|---|---|---|
| L | jitter+coalesce / jitter | yes | 5 | 0.28 [0.25, 0.32] | lower | 0.000 | 0.37 [0.30, 0.45] | 0.28 [0.25, 0.32] (n=5) |
| H | jitter+coalesce / jitter | yes | 0 | no pairs | n < 2 | - | no pairs | 10.02 [7.24, 13.86] (n=5) |
| L | coalesce / identical | yes | 5 | 0.24 [0.21, 0.27] | lower | 0.000 | 0.31 [0.27, 0.37] | 0.24 [0.21, 0.27] (n=5) |
| H | coalesce / identical | yes | 0 | no pairs | n < 2 | - | no pairs | 9.26 [8.06, 10.63] (n=5) |
| L | slot-x17 / slot | yes | 5 | 1.05 [0.80, 1.39] | not distinguishable | 0.773 | 1.08 [0.87, 1.35] | 1.05 [0.80, 1.39] (n=5) |
| F | slot-x17 / slot | yes | 5 | 0.94 [0.80, 1.11] | not distinguishable | 0.773 | 0.93 [0.71, 1.23] | 0.94 [0.80, 1.11] (n=5) |
| L | identical / jitter | no | 5 | 1.22 [1.08, 1.36] | higher | - | 1.15 [0.93, 1.43] | 1.22 [1.08, 1.36] (n=5) |
| H | identical / jitter | no | 0 | no pairs | n < 2 | - | no pairs | 1.08 [0.78, 1.50] (n=5) |
| F | identical / jitter | no | 5 | 1.38 [1.25, 1.53] | higher | - | 0.97 [0.86, 1.10] | 1.38 [1.25, 1.53] (n=5) |
| L | slot / jitter | no | 5 | 1.02 [0.87, 1.19] | not distinguishable | - | 0.95 [0.78, 1.15] | 1.02 [0.87, 1.19] (n=5) |
| L | slot-x17 / jitter | no | 5 | 1.07 [0.81, 1.42] | not distinguishable | - | 1.03 [0.83, 1.27] | 1.07 [0.81, 1.42] (n=5) |
| F | slot / jitter | no | 5 | 0.96 [0.82, 1.14] | not distinguishable | - | 0.99 [0.93, 1.05] | 0.96 [0.82, 1.14] (n=5) |
| F | slot-x17 / jitter | no | 5 | 0.91 [0.81, 1.01] | not distinguishable | - | 0.92 [0.70, 1.20] | 0.91 [0.81, 1.01] (n=5) |

## Does the coalescing effect change with utilisation? (H ratio / L ratio, per seed)

| contrast | seeds | ratio of ratios [95% CI] |
|---|---|---|
| jitter+coalesce / jitter | 0 | n < 2 |
| coalesce / identical | 0 | n < 2 |

## Excluded runs, reported as outcomes

| run | reasons | requests scheduled | backend requests/s | G | lag mean / p99 / max (ms) | clients waiting max |
|---|---|---|---|---|---|---|
| H/identical_stable_s1 | p99 dispatch lag 231052 ms >= 100 ms | 59974 | 49.2 | 0.312 | 103802.4 / 231051.7 / 233000.1 | 155 |
| H/identical_stable_s2 | p99 dispatch lag 198359 ms >= 100 ms | 60174 | 49.2 | 0.276 | 88311.2 / 198359.4 / 200682.1 | 155 |
| H/identical_stable_s3 | p99 dispatch lag 210205 ms >= 100 ms | 59970 | 49.2 | 0.294 | 95691.8 / 210205.4 / 212288.0 | 155 |
| H/identical_stable_s4 | p99 dispatch lag 208798 ms >= 100 ms | 60136 | 49.2 | 0.293 | 94511.7 / 208798.5 / 211233.8 | 155 |
| H/identical_stable_s5 | p99 dispatch lag 201708 ms >= 100 ms | 59977 | 49.2 | 0.282 | 90007.6 / 201708.3 / 203324.8 | 155 |
| H/jitter_stable_s1 | p99 dispatch lag 195088 ms >= 100 ms | 59974 | 49.2 | 0.281 | 87274.1 / 195088.2 / 198249.5 | 155 |
| H/jitter_stable_s2 | p99 dispatch lag 200047 ms >= 100 ms | 60174 | 49.2 | 0.301 | 95492.9 / 200047.5 / 203613.9 | 155 |
| H/jitter_stable_s3 | p99 dispatch lag 218657 ms >= 100 ms | 59970 | 49.2 | 0.315 | 103048.3 / 218656.8 / 220032.2 | 155 |
| H/jitter_stable_s4 | p99 dispatch lag 205402 ms >= 100 ms | 60136 | 49.2 | 0.305 | 98119.4 / 205401.7 / 207843.4 | 155 |
| H/jitter_stable_s5 | p99 dispatch lag 208161 ms >= 100 ms | 59977 | 49.2 | 0.321 | 103779.5 / 208161.2 / 209360.8 | 155 |

## Checks

- Arrival schedules: 5 of 5 seeds have one schedule for all their runs.
- Client-server clock offset (server - client): -0.95 to 0.97 ms.
- Applied PgBouncer pool equals the configured pool in 70 of 70 runs.
