# M1 matrix results

Generated in 61 s (quick mode). Windows: (1, 2, 4, 8, 16, 32, 64, 128, 256). R~ is the fan-out-adjusted ratio of the cache layer (lookups -> backend requests).

## Part A: scheduled refresh versus closed form P6 (R = 40 ticks, pooler capacity 40)

| N | regime | mean refills/tick | Fano at 1 tick (sim) | Fano at 1 tick (P6) | Fano of released at 1 tick | pooler A | peak backlog |
|---|---|---|---|---|---|---|---|
| 1000 | identical | 25.02 | 975.095 | 975.000 | 14.977 | 0.015 | 960 |
| 1000 | random | 25.00 | 0.965 | 0.975 | 0.961 | 0.995 | 5 |
| 1000 | staggered | 25.00 | 0.000 | 0.000 | 0.000 | 0.000 | 0 |
| 1013 | identical | 25.35 | 987.771 | 987.675 | 14.306 | 0.014 | 973 |
| 1013 | random | 25.32 | 0.965 | 0.975 | 0.960 | 0.995 | 5 |
| 1013 | staggered | 25.33 | 0.009 | 0.009 | 0.009 | 1.000 | 0 |

## Part B: stable workload, zipf popularity

| policy | backend gain G | requests finding key expired | F of backend at 1 tick | backend variance per tick | peak R~ (window) | R~ at 1 / 8 / 64 ticks (95% CI, seed 1) | decision at peak (3 seeds) | pooler peak backlog |
|---|---|---|---|---|---|---|---|---|
| identical | 0.101 | 0.101 | 19.41 | 589.7 | 38.74 (4) | 20.10 [19.19, 21.46] / 37.94 [36.18, 39.75] / 8.81 [7.88, 9.64] | amplifies | 663 |
| jitter | 0.101 | 0.101 | 4.95 | 150.5 | 7.56 (4) | 5.05 [4.79, 5.28] / 7.00 [6.54, 7.38] / 1.77 [1.43, 2.31] | amplifies | 519 |
| staggered | 0.101 | 0.101 | 6.18 | 187.6 | 17.41 (8) | 6.09 [5.66, 6.37] / 16.41 [15.63, 17.25] / 4.26 [3.67, 4.92] | amplifies | 154 |
| identical+coalesce | 0.063 | 0.101 | 1.06 | 20.0 | 1.08 (2) | 1.03 [1.00, 1.06] / 0.97 [0.89, 1.05] / 0.23 [0.19, 0.29] | mixed | 231 |
| identical+xfetch | 0.077 | 0.062 | 1.13 | 26.0 | 1.23 (4) | 1.11 [1.08, 1.13] / 1.12 [1.06, 1.21] / 0.42 [0.32, 0.47] | amplifies | 217 |
| staggered+coalesce | 0.063 | 0.101 | 0.98 | 18.5 | 0.98 (1) | 0.95 [0.93, 0.98] / 0.82 [0.76, 0.88] / 0.16 [0.13, 0.21] | indeterminate | 0 |

## Part B: stable workload, uniform popularity

| policy | backend gain G | requests finding key expired | F of backend at 1 tick | backend variance per tick | peak R~ (window) | R~ at 1 / 8 / 64 ticks (95% CI, seed 1) | decision at peak (3 seeds) | pooler peak backlog |
|---|---|---|---|---|---|---|---|---|
| identical | 0.108 | 0.108 | 1.52 | 49.4 | 3.97 (16) | 1.53 [1.47, 1.61] / 3.38 [2.62, 3.92] / 1.20 [0.61, 1.82] | amplifies | 972 |
| jitter | 0.108 | 0.108 | 1.35 | 43.7 | 1.91 (8) | 1.32 [1.28, 1.35] / 1.71 [1.47, 1.95] / 0.67 [0.48, 0.84] | amplifies | 794 |
| staggered | 0.108 | 0.108 | 1.25 | 40.7 | 1.50 (4) | 1.27 [1.23, 1.30] / 1.53 [1.44, 1.67] / 0.55 [0.43, 0.70] | amplifies | 34 |
| identical+coalesce | 0.074 | 0.108 | 1.15 | 25.7 | 2.50 (16) | 1.16 [1.11, 1.22] / 2.16 [1.64, 2.52] / 0.72 [0.23, 1.20] | amplifies | 601 |
| identical+xfetch | 0.103 | 0.074 | 1.23 | 38.0 | 1.54 (8) | 1.22 [1.18, 1.26] / 1.55 [1.37, 1.75] / 0.57 [0.42, 0.70] | amplifies | 700 |
| staggered+coalesce | 0.074 | 0.108 | 0.97 | 21.7 | 0.97 (1) | 0.98 [0.96, 1.01] / 0.89 [0.82, 0.98] / 0.17 [0.14, 0.21] | indeterminate | 3 |

## Part B: random workload, zipf popularity

| policy | backend gain G | requests finding key expired | F of backend at 1 tick | backend variance per tick | peak R~ (window) | R~ at 1 / 8 / 64 ticks (95% CI, seed 1) | decision at peak (3 seeds) | pooler peak backlog |
|---|---|---|---|---|---|---|---|---|
| identical | 0.102 | 0.102 | 19.02 | 567.9 | 2.23 (1) | 2.67 [2.45, 2.85] / 1.37 [1.27, 1.47] / 0.39 [0.31, 0.48] | amplifies | 770 |
| jitter | 0.103 | 0.103 | 12.25 | 366.2 | 1.43 (1) | 1.41 [1.29, 1.49] / 0.83 [0.79, 0.88] / 0.35 [0.31, 0.40] | amplifies | 614 |
| staggered | 0.102 | 0.102 | 16.38 | 488.7 | 1.92 (1) | 2.31 [2.13, 2.48] / 1.14 [1.07, 1.25] / 0.37 [0.31, 0.47] | amplifies | 463 |
| identical+coalesce | 0.063 | 0.102 | 4.49 | 82.0 | 0.80 (1) | 0.80 [0.74, 0.85] / 0.60 [0.53, 0.65] / 0.12 [0.10, 0.16] | smooths | 266 |
| identical+xfetch | 0.077 | 0.063 | 6.12 | 138.1 | 0.91 (1) | 0.92 [0.86, 0.97] / 0.70 [0.64, 0.75] / 0.16 [0.13, 0.21] | mixed | 331 |
| staggered+coalesce | 0.063 | 0.102 | 4.48 | 81.7 | 0.79 (1) | 0.79 [0.74, 0.84] / 0.60 [0.53, 0.65] / 0.12 [0.10, 0.16] | smooths | 79 |

## Part B: random workload, uniform popularity

| policy | backend gain G | requests finding key expired | F of backend at 1 tick | backend variance per tick | peak R~ (window) | R~ at 1 / 8 / 64 ticks (95% CI, seed 1) | decision at peak (3 seeds) | pooler peak backlog |
|---|---|---|---|---|---|---|---|---|
| identical | 0.111 | 0.111 | 15.01 | 485.6 | 1.63 (2) | 1.66 [1.48, 1.79] / 1.39 [1.24, 1.58] / 0.29 [0.23, 0.38] | amplifies | 1083 |
| jitter | 0.111 | 0.111 | 11.94 | 386.5 | 1.30 (1) | 1.31 [1.21, 1.41] / 1.10 [0.96, 1.26] / 0.24 [0.19, 0.31] | amplifies | 962 |
| staggered | 0.111 | 0.111 | 15.01 | 485.8 | 1.63 (2) | 1.65 [1.48, 1.79] / 1.39 [1.23, 1.57] / 0.29 [0.23, 0.38] | amplifies | 649 |
| identical+coalesce | 0.075 | 0.111 | 9.29 | 202.3 | 1.42 (1) | 1.43 [1.29, 1.54] / 1.20 [1.05, 1.38] / 0.15 [0.11, 0.23] | amplifies | 625 |
| identical+xfetch | 0.105 | 0.078 | 12.82 | 392.8 | 1.46 (1) | 1.55 [1.42, 1.69] / 1.31 [1.14, 1.47] / 0.23 [0.18, 0.33] | amplifies | 861 |
| staggered+coalesce | 0.075 | 0.111 | 9.29 | 202.2 | 1.42 (1) | 1.42 [1.29, 1.54] / 1.19 [1.04, 1.38] / 0.15 [0.11, 0.22] | amplifies | 292 |

## Part B: periodic workload, zipf popularity

| policy | backend gain G | requests finding key expired | F of backend at 1 tick | backend variance per tick | peak R~ (window) | R~ at 1 / 8 / 64 ticks (95% CI, seed 1) | decision at peak (3 seeds) | pooler peak backlog |
|---|---|---|---|---|---|---|---|---|
| identical | 0.100 | 0.100 | 16.37 | 491.0 | 35.04 (8) | 17.27 [15.93, 18.99] / 35.15 [31.19, 36.85] / 7.42 [6.49, 8.70] | amplifies | 998 |
| jitter | 0.100 | 0.100 | 5.49 | 164.8 | 8.58 (4) | 5.59 [5.34, 5.88] / 8.85 [7.88, 9.42] / 2.52 [2.03, 3.33] | amplifies | 879 |
| staggered | 0.100 | 0.100 | 6.45 | 193.4 | 18.01 (8) | 6.36 [5.89, 6.65] / 17.29 [16.01, 19.66] / 4.12 [3.52, 5.01] | amplifies | 272 |
| identical+coalesce | 0.062 | 0.100 | 0.98 | 18.1 | 0.99 (2) | 0.96 [0.93, 0.98] / 1.00 [0.86, 1.09] / 0.24 [0.19, 0.33] | indeterminate | 329 |
| identical+xfetch | 0.075 | 0.061 | 1.08 | 24.2 | 1.17 (2) | 1.10 [1.07, 1.13] / 1.12 [1.02, 1.19] / 0.35 [0.28, 0.40] | mixed | 330 |
| staggered+coalesce | 0.062 | 0.100 | 0.94 | 17.3 | 0.94 (1) | 0.92 [0.89, 0.94] / 0.92 [0.84, 1.01] / 0.24 [0.20, 0.31] | mixed | 0 |

## Part B: periodic workload, uniform popularity

| policy | backend gain G | requests finding key expired | F of backend at 1 tick | backend variance per tick | peak R~ (window) | R~ at 1 / 8 / 64 ticks (95% CI, seed 1) | decision at peak (3 seeds) | pooler peak backlog |
|---|---|---|---|---|---|---|---|---|
| identical | 0.108 | 0.108 | 1.40 | 45.0 | 2.72 (16) | 1.37 [1.32, 1.42] / 2.46 [2.00, 2.80] / 1.04 [0.58, 1.64] | amplifies | 1276 |
| jitter | 0.108 | 0.108 | 1.27 | 41.1 | 1.71 (8) | 1.29 [1.24, 1.31] / 1.78 [1.57, 1.92] / 0.76 [0.51, 1.05] | amplifies | 1075 |
| staggered | 0.108 | 0.108 | 1.25 | 40.4 | 1.54 (4) | 1.25 [1.22, 1.30] / 1.50 [1.41, 1.61] / 0.57 [0.43, 0.68] | amplifies | 85 |
| identical+coalesce | 0.074 | 0.108 | 1.05 | 23.3 | 1.70 (16) | 1.04 [1.01, 1.08] / 1.49 [1.22, 1.72] / 0.56 [0.23, 0.83] | amplifies | 683 |
| identical+xfetch | 0.102 | 0.074 | 1.20 | 36.7 | 1.59 (8) | 1.20 [1.15, 1.24] / 1.64 [1.48, 1.80] / 0.63 [0.47, 0.89] | amplifies | 861 |
| staggered+coalesce | 0.074 | 0.108 | 0.95 | 21.0 | 0.96 (1) | 0.96 [0.93, 0.99] / 0.83 [0.77, 0.91] / 0.23 [0.17, 0.28] | indeterminate | 2 |

## Mechanism lift at the window where the denominator peaks (seed 1, 95% block-bootstrap interval)

| workload | popularity | numerator / denominator | window | R~ lift | 95% interval (seed 1) | R~ lift range over 3 seeds | absolute backend variance ratio (3 seeds) | beats denominator by 20% or more on R~ (upper end below 0.80) |
|---|---|---|---|---|---|---|---|---|
| stable | zipf | staggered / jitter | 4 | 1.76 | [1.58, 1.95] | 1.76 to 1.92 | 1.75 to 1.92 | no |
| stable | zipf | identical+coalesce / jitter | 4 | 0.14 | [0.12, 0.15] | 0.13 to 0.14 | 0.08 to 0.09 | yes |
| stable | zipf | staggered+coalesce / jitter | 4 | 0.12 | [0.11, 0.13] | 0.12 to 0.13 | 0.07 to 0.08 | yes |
| stable | zipf | identical+coalesce / identical+xfetch | 4 | 0.88 | [0.81, 0.96] | 0.80 to 0.88 | 0.66 to 0.72 | no |
| stable | zipf | staggered+coalesce / identical+xfetch | 4 | 0.76 | [0.69, 0.84] | 0.72 to 0.76 | 0.59 to 0.62 | no |
| stable | zipf | identical+xfetch / jitter | 4 | 0.15 | [0.14, 0.17] | 0.15 to 0.17 | 0.12 to 0.13 | yes |
| stable | zipf | jitter / identical | 4 | 0.19 | [0.18, 0.21] | 0.19 to 0.20 | 0.19 to 0.20 | yes |
| stable | uniform | staggered / jitter | 8 | 0.89 | [0.78, 1.03] | 0.70 to 0.89 | 0.70 to 0.89 | no |
| stable | uniform | identical+coalesce / jitter | 8 | 1.26 | [0.92, 1.54] | 0.86 to 1.26 | 0.59 to 0.86 | no |
| stable | uniform | staggered+coalesce / jitter | 8 | 0.52 | [0.44, 0.60] | 0.38 to 0.52 | 0.26 to 0.36 | yes |
| stable | uniform | identical+coalesce / identical+xfetch | 8 | 1.40 | [1.01, 1.76] | 1.30 to 1.40 | 0.94 to 1.00 | no |
| stable | uniform | staggered+coalesce / identical+xfetch | 8 | 0.57 | [0.49, 0.68] | 0.44 to 0.57 | 0.31 to 0.41 | yes |
| stable | uniform | identical+xfetch / jitter | 8 | 0.90 | [0.75, 1.05] | 0.66 to 0.91 | 0.63 to 0.87 | no |
| stable | uniform | jitter / identical | 16 | 0.40 | [0.24, 0.80] | 0.37 to 0.61 | 0.37 to 0.61 | yes |
| random | zipf | staggered / jitter | 1 | 1.64 | [1.42, 1.81] | 1.11 to 1.64 | 1.09 to 1.63 | no |
| random | zipf | identical+coalesce / jitter | 1 | 0.56 | [0.50, 0.62] | 0.55 to 0.56 | 0.22 to 0.23 | yes |
| random | zipf | staggered+coalesce / jitter | 1 | 0.56 | [0.50, 0.61] | 0.55 to 0.56 | 0.22 to 0.22 | yes |
| random | zipf | identical+coalesce / identical+xfetch | 1 | 0.86 | [0.79, 0.93] | 0.86 to 0.90 | 0.59 to 0.61 | no |
| random | zipf | staggered+coalesce / identical+xfetch | 1 | 0.86 | [0.79, 0.92] | 0.86 to 0.90 | 0.58 to 0.60 | no |
| random | zipf | identical+xfetch / jitter | 1 | 0.65 | [0.59, 0.71] | 0.62 to 0.65 | 0.37 to 0.38 | yes |
| random | zipf | jitter / identical | 1 | 0.53 | [0.45, 0.58] | 0.53 to 0.86 | 0.53 to 0.88 | yes |
| random | uniform | staggered / jitter | 1 | 1.26 | [1.12, 1.45] | 1.23 to 1.28 | 1.23 to 1.28 | no |
| random | uniform | identical+coalesce / jitter | 1 | 1.09 | [0.96, 1.26] | 1.09 to 1.11 | 0.52 to 0.53 | no |
| random | uniform | staggered+coalesce / jitter | 1 | 1.08 | [0.96, 1.26] | 1.08 to 1.12 | 0.51 to 0.53 | no |
| random | uniform | identical+coalesce / identical+xfetch | 1 | 0.92 | [0.81, 1.04] | 0.92 to 1.03 | 0.48 to 0.55 | no |
| random | uniform | staggered+coalesce / identical+xfetch | 1 | 0.91 | [0.80, 1.04] | 0.91 to 1.03 | 0.48 to 0.55 | no |
| random | uniform | identical+xfetch / jitter | 1 | 1.18 | [1.06, 1.33] | 1.06 to 1.18 | 0.96 to 1.07 | no |
| random | uniform | jitter / identical | 2 | 0.78 | [0.66, 0.89] | 0.78 to 0.80 | 0.77 to 0.80 | no |
| periodic | zipf | staggered / jitter | 4 | 1.51 | [1.28, 1.72] | 1.51 to 1.84 | 1.51 to 1.84 | no |
| periodic | zipf | identical+coalesce / jitter | 4 | 0.11 | [0.10, 0.12] | 0.11 to 0.11 | 0.07 to 0.07 | yes |
| periodic | zipf | staggered+coalesce / jitter | 4 | 0.10 | [0.09, 0.12] | 0.10 to 0.10 | 0.06 to 0.06 | yes |
| periodic | zipf | identical+coalesce / identical+xfetch | 2 | 0.84 | [0.78, 0.89] | 0.82 to 0.88 | 0.67 to 0.72 | no |
| periodic | zipf | staggered+coalesce / identical+xfetch | 2 | 0.79 | [0.73, 0.83] | 0.77 to 0.82 | 0.63 to 0.67 | no |
| periodic | zipf | identical+xfetch / jitter | 4 | 0.13 | [0.12, 0.15] | 0.13 to 0.14 | 0.10 to 0.11 | yes |
| periodic | zipf | jitter / identical | 8 | 0.25 | [0.22, 0.29] | 0.22 to 0.25 | 0.22 to 0.25 | yes |
| periodic | uniform | staggered / jitter | 8 | 0.84 | [0.73, 0.98] | 0.84 to 0.88 | 0.83 to 0.88 | no |
| periodic | uniform | identical+coalesce / jitter | 8 | 0.83 | [0.63, 1.00] | 0.76 to 1.13 | 0.52 to 0.78 | no |
| periodic | uniform | staggered+coalesce / jitter | 8 | 0.46 | [0.41, 0.54] | 0.45 to 0.51 | 0.31 to 0.35 | yes |
| periodic | uniform | identical+coalesce / identical+xfetch | 8 | 0.91 | [0.72, 1.06] | 0.91 to 1.08 | 0.66 to 0.78 | no |
| periodic | uniform | staggered+coalesce / identical+xfetch | 8 | 0.50 | [0.44, 0.57] | 0.48 to 0.54 | 0.35 to 0.39 | yes |
| periodic | uniform | identical+xfetch / jitter | 8 | 0.92 | [0.80, 1.06] | 0.84 to 1.05 | 0.79 to 0.99 | no |
| periodic | uniform | jitter / identical | 16 | 0.57 | [0.38, 0.84] | 0.44 to 0.70 | 0.44 to 0.70 | no |
