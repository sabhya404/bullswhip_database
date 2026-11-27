# Real Benchmark Results: IMDb and TPC-C

## IMDB M1 Cache + Pooler (`pool = 24`, `lam = 400 req/s`)

| policy | valid | max lag (ms) | mean L2 | var L2 [95% CI] | peak R~ |
|---|---:|---:|---:|---|---:|
| identical | 5/5 | 46.76 | 3.16 | 5.26 [3.82, 6.71] | 2.58 |
| jitter | 5/5 | 31.27 | 3.14 | 4.44 [3.60, 5.28] | 2.14 |
| coalesce | 5/5 | 2.37 | 2.89 | 3.06 [2.61, 3.51] | 1.56 |
| jitter+coalesce | 4/5 | 241.58 | 2.91 | 3.08 [2.67, 3.49] | 1.38 |
| slot | 5/5 | 5.03 | 3.24 | 4.18 [3.68, 4.67] | 1.77 |
| slot-x17 | 5/5 | 3.02 | 3.19 | 3.96 [3.25, 4.66] | 1.31 |

| contrast | n | var ratio [95% CI] | reduction |
|---|---:|---|---:|
| coalesce/identical | 5 | 0.593 [0.496, 0.690] | 40.7% |
| jitter+coalesce/jitter | 4 | 0.662 [0.623, 0.702] | 33.8% |
| coalesce/jitter | 5 | 0.696 [0.600, 0.792] | 30.4% |
| jitter/identical | 5 | 0.859 [0.698, 1.020] | 14.1% |
| slot/jitter | 5 | 0.950 [0.836, 1.063] | 5.0% |
| slot-x17/jitter | 5 | 0.901 [0.732, 1.071] | 9.9% |

## IMDB M2 Retries (`periodic` overload)

| policy | open-loop valid | max lag (ms) | mean L1 | var L1 | success % (range) | wasted | deadlocks |
|---|---:|---:|---:|---|---|---:|---:|
| fail_fast | 5/5 | 1.5 | 19.92 | 72.6 | 99.6% (98.9--100.0) | 22 | 0.0 |
| immediate | 2/5 | 10871.2 | 35.44 | 153.4 | 53.0% (6.2--100.0) | 8942 | 0.0 |
| fixed | 2/5 | 7399.6 | 37.70 | 238.5 | 55.0% (15.5--100.0) | 8629 | 0.0 |
| exponential_jitter | 1/5 | 10142.6 | 39.50 | 315.4 | 48.6% (4.1--100.0) | 9850 | 0.0 |
| retry_budget | 5/5 | 75.2 | 20.35 | 90.3 | 94.3% (71.6--100.0) | 488 | 0.0 |
| load_shedding | 5/5 | 1.5 | 19.91 | 72.0 | 99.5% (99.1--100.0) | 28 | 0.0 |
| bullwhip_guard | 5/5 | 3.0 | 19.95 | 73.1 | 98.5% (93.6--100.0) | 108 | 0.0 |

## TPCC M1 Cache + Pooler (`pool = 24`, `lam = 400 req/s`)

| policy | valid | max lag (ms) | mean L2 | var L2 [95% CI] | peak R~ |
|---|---:|---:|---:|---|---:|
| identical | 5/5 | 2.46 | 3.10 | 4.63 [3.91, 5.35] | 2.42 |
| jitter | 5/5 | 3.22 | 3.07 | 3.79 [3.22, 4.37] | 1.82 |
| coalesce | 5/5 | 1.85 | 2.89 | 2.91 [2.65, 3.18] | 1.52 |
| jitter+coalesce | 5/5 | 2.45 | 2.89 | 2.94 [2.64, 3.23] | 1.44 |
| slot | 5/5 | 2.24 | 3.14 | 3.40 [2.93, 3.88] | 1.21 |
| slot-x17 | 5/5 | 2.27 | 3.17 | 3.85 [3.46, 4.24] | 1.36 |

| contrast | n | var ratio [95% CI] | reduction |
|---|---:|---|---:|
| coalesce/identical | 5 | 0.635 [0.552, 0.717] | 36.5% |
| jitter+coalesce/jitter | 5 | 0.778 [0.719, 0.837] | 22.2% |
| coalesce/jitter | 5 | 0.774 [0.679, 0.870] | 22.6% |
| jitter/identical | 5 | 0.821 [0.736, 0.907] | 17.9% |
| slot/jitter | 5 | 0.908 [0.720, 1.096] | 9.2% |
| slot-x17/jitter | 5 | 1.025 [0.853, 1.198] | -2.5% |

## TPCC M2 Retries (`periodic` overload)

| policy | open-loop valid | max lag (ms) | mean L1 | var L1 | success % (range) | wasted | deadlocks |
|---|---:|---:|---:|---|---|---:|---:|
| fail_fast | 5/5 | 2.8 | 18.12 | 59.7 | 95.9% (85.9--99.6) | 235 | 0.0 |
| immediate | 1/5 | 9921.6 | 38.51 | 64.2 | 25.7% (0.1--100.0) | 12794 | 0.0 |
| fixed | 2/5 | 14073.5 | 31.12 | 62.0 | 49.0% (6.0--100.0) | 8794 | 0.0 |
| exponential_jitter | 2/5 | 10223.0 | 33.80 | 70.9 | 48.9% (7.3--100.0) | 8864 | 0.0 |
| retry_budget | 4/5 | 536.1 | 19.15 | 92.2 | 82.0% (64.3--98.6) | 1373 | 0.0 |
| load_shedding | 5/5 | 5.0 | 18.01 | 60.7 | 85.5% (63.4--99.4) | 772 | 0.0 |
| bullwhip_guard | 0/5 | 2029.4 | 21.18 | 67.8 | 32.6% (18.1--43.2) | 4684 | 0.0 |
