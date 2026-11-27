# Real-SQL Testbed Results (`testbed/tb_realquery.py`)

## M1 Real-SQL Low-Utilization Matrix (`pool = 24`, `lam = 400 req/s`, join on miss)

| policy | valid/n | max p99 lag (ms) | mean L2/tick | var L2 (mean [95% CI]) | G_cache | peak R~ | amplifies |
|---|---:|---:|---:|---|---:|---:|---:|
| identical | 5/5 | 4.74 | 3.41 | 7.19 [5.33, 9.05] | 0.085 | 4.15 | 5/5 |
| jitter | 5/5 | 4.49 | 3.41 | 6.86 [4.90, 8.81] | 0.086 | 3.41 | 5/5 |
| coalesce | 5/5 | 1.35 | 2.91 | 3.08 [2.69, 3.46] | 0.073 | 1.50 | 1/5 |
| jitter+coalesce | 5/5 | 1.35 | 2.91 | 3.01 [2.65, 3.36] | 0.073 | 1.26 | 1/5 |
| slot | 5/5 | 4.73 | 3.53 | 6.51 [2.88, 10.14] | 0.088 | 3.96 | 5/5 |
| slot-x17 | 5/5 | 7.66 | 3.42 | 6.82 [4.54, 9.10] | 0.086 | 2.13 | 5/5 |

### M1 (`pool = 24`) Paired Contrasts

| contrast (paired valid seeds) | n | var ratio [95% CI] | variance reduction (%) |
|---|---:|---|---:|
| coalesce/identical | 5 | 0.443 [0.326, 0.559] | 55.7% |
| jitter+coalesce/jitter | 5 | 0.456 [0.330, 0.582] | 54.4% |
| coalesce/jitter | 5 | 0.470 [0.320, 0.619] | 53.0% |
| jitter/identical | 5 | 0.964 [0.737, 1.191] | 3.6% |
| slot/jitter | 5 | 1.041 [0.190, 1.892] | -4.1% |
| slot-x17/jitter | 5 | 1.008 [0.693, 1.324] | -0.8% |
| slot-x17/slot | 5 | 1.215 [0.553, 1.877] | -21.5% |

## M1 Real-SQL High-Utilization Overload Onset (`pool = 8`, `lam = 400 req/s`, join on miss)

| policy | valid/n | max p99 lag (ms) | valid mean L2 | valid var L2 |
|---|---:|---:|---:|---:|
| identical | 2/5 | 47792.1 | 3.43 | 7.37 |
| jitter | 2/5 | 59072.4 | 3.51 | 7.71 |
| coalesce | 5/5 | 3.0 | 2.89 | 2.82 |
| jitter+coalesce | 5/5 | 2.2 | 2.88 | 2.80 |
| slot | 2/5 | 22135.7 | 3.64 | 6.52 |
| slot-x17 | 1/5 | 29158.7 | 3.48 | 7.64 |

## M2 Real-SQL Periodic Overload (`pool = 2`, `lam = 150 req/s`, `45 ms` deadline)

| policy | open-loop valid | max p99 lag (ms) | mean L1/tick | var L1 [95% CI] | success (%) | wasted queries |
|---|---:|---:|---:|---|---|---:|
| fail_fast | 5/5 | 1.1 | 15.07 | 45.11 [41.22, 49.00] | 98.6% [98.0, 99.3] | 64 |
| immediate | 0/5 | 11425.3 | 35.13 | 119.09 [92.96, 145.22] | 6.6% [0.5, 12.8] | 13409 |
| fixed | 0/5 | 8835.3 | 35.80 | 103.27 [79.66, 126.89] | 11.5% [-2.3, 25.3] | 12712 |
| exponential_jitter | 0/5 | 9161.0 | 35.61 | 98.54 [83.39, 113.68] | 5.0% [-0.8, 10.9] | 13651 |
| retry_budget | 5/5 | 1.1 | 16.03 | 75.38 [50.30, 100.47] | 89.0% [84.5, 93.5] | 842 |
| load_shedding | 5/5 | 1.1 | 15.35 | 47.98 [43.90, 52.06] | 93.9% [91.0, 96.8] | 425 |
| bullwhip_guard | 5/5 | 1.7 | 15.28 | 48.12 [44.60, 51.64] | 95.4% [92.9, 98.0] | 293 |
