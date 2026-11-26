# M1 matrix results

Generated in 578 s. Windows: (1, 2, 4, 8, 16, 32, 64, 128, 256). R~ is the fan-out-adjusted ratio of the cache layer (lookups -> backend requests).

## Part A: scheduled refresh versus closed form P6 (R = 40 ticks, pooler capacity 40)

| N | regime | mean refills/tick | Fano at 1 tick (sim) | Fano at 1 tick (P6) | Fano of released at 1 tick | pooler A | peak backlog |
|---|---|---|---|---|---|---|---|
| 1000 | identical | 25.00 | 975.019 | 975.000 | 15.000 | 0.015 | 960 |
| 1000 | random | 25.00 | 0.974 | 0.975 | 0.970 | 0.996 | 8 |
| 1000 | staggered | 25.00 | 0.000 | 0.000 | 0.000 | 0.000 | 0 |
| 1013 | identical | 25.32 | 987.694 | 987.675 | 14.329 | 0.015 | 973 |
| 1013 | random | 25.32 | 0.974 | 0.975 | 0.969 | 0.994 | 10 |
| 1013 | staggered | 25.32 | 0.009 | 0.009 | 0.009 | 1.000 | 0 |

## Part B: stable workload, zipf popularity

| policy | backend gain G | requests finding key expired | F of backend at 1 tick | backend variance per tick | peak R~ (window) | R~ at 1 / 8 / 64 ticks (95% CI, seed 1) | decision at peak (3 seeds) | pooler peak backlog |
|---|---|---|---|---|---|---|---|---|
| identical | 0.101 | 0.101 | 15.59 | 474.1 | 30.32 (4) | 16.25 [15.77, 16.69] / 29.37 [28.55, 30.00] / 6.61 [6.24, 6.96] | amplifies | 678 |
| jitter | 0.101 | 0.101 | 5.02 | 152.5 | 7.61 (4) | 5.08 [4.99, 5.15] / 7.54 [7.30, 7.77] / 1.98 [1.85, 2.12] | amplifies | 520 |
| staggered | 0.101 | 0.101 | 6.17 | 187.7 | 16.97 (8) | 6.14 [6.00, 6.29] / 16.87 [16.52, 17.28] / 4.64 [4.35, 4.92] | amplifies | 161 |
| identical+coalesce | 0.063 | 0.101 | 1.02 | 19.2 | 1.02 (1) | 1.03 [1.02, 1.04] / 0.92 [0.89, 0.95] / 0.22 [0.19, 0.25] | indeterminate | 233 |
| identical+xfetch | 0.077 | 0.062 | 1.11 | 25.6 | 1.21 (2) | 1.13 [1.12, 1.14] / 1.19 [1.16, 1.23] / 0.46 [0.42, 0.50] | amplifies | 219 |
| staggered+coalesce | 0.063 | 0.101 | 0.98 | 18.4 | 0.98 (1) | 0.98 [0.97, 1.00] / 0.87 [0.84, 0.90] / 0.21 [0.18, 0.23] | indeterminate | 1 |

## Part B: stable workload, uniform popularity

| policy | backend gain G | requests finding key expired | F of backend at 1 tick | backend variance per tick | peak R~ (window) | R~ at 1 / 8 / 64 ticks (95% CI, seed 1) | decision at peak (3 seeds) | pooler peak backlog |
|---|---|---|---|---|---|---|---|---|
| identical | 0.108 | 0.108 | 1.31 | 42.6 | 1.79 (8) | 1.30 [1.28, 1.32] / 1.79 [1.68, 1.92] / 0.68 [0.56, 0.79] | amplifies | 992 |
| jitter | 0.108 | 0.108 | 1.27 | 41.4 | 1.57 (4) | 1.27 [1.25, 1.28] / 1.51 [1.45, 1.60] / 0.58 [0.52, 0.64] | amplifies | 802 |
| staggered | 0.108 | 0.108 | 1.26 | 41.0 | 1.52 (4) | 1.26 [1.24, 1.27] / 1.47 [1.42, 1.52] / 0.56 [0.50, 0.62] | amplifies | 35 |
| identical+coalesce | 0.074 | 0.108 | 1.01 | 22.5 | 1.06 (8) | 1.00 [0.99, 1.01] / 1.07 [0.98, 1.17] / 0.27 [0.19, 0.35] | indeterminate | 594 |
| identical+xfetch | 0.103 | 0.074 | 1.19 | 37.0 | 1.41 (4) | 1.20 [1.19, 1.21] / 1.38 [1.31, 1.46] / 0.54 [0.49, 0.59] | amplifies | 702 |
| staggered+coalesce | 0.074 | 0.108 | 0.98 | 21.8 | 0.98 (1) | 0.97 [0.96, 0.98] / 0.84 [0.80, 0.87] / 0.17 [0.16, 0.19] | indeterminate | 4 |

## Part B: random workload, zipf popularity

| policy | backend gain G | requests finding key expired | F of backend at 1 tick | backend variance per tick | peak R~ (window) | R~ at 1 / 8 / 64 ticks (95% CI, seed 1) | decision at peak (3 seeds) | pooler peak backlog |
|---|---|---|---|---|---|---|---|---|
| identical | 0.101 | 0.101 | 17.06 | 518.3 | 2.06 (1) | 1.88 [1.82, 1.95] / 0.99 [0.95, 1.03] / 0.36 [0.34, 0.38] | amplifies | 772 |
| jitter | 0.101 | 0.101 | 11.93 | 362.7 | 1.44 (1) | 1.42 [1.39, 1.46] / 0.83 [0.81, 0.86] / 0.35 [0.34, 0.37] | amplifies | 601 |
| staggered | 0.101 | 0.101 | 16.07 | 488.2 | 1.94 (1) | 1.83 [1.77, 1.90] / 0.96 [0.92, 1.00] / 0.36 [0.34, 0.38] | amplifies | 626 |
| identical+coalesce | 0.061 | 0.101 | 4.27 | 78.7 | 0.79 (1) | 0.79 [0.77, 0.81] / 0.58 [0.56, 0.60] / 0.13 [0.12, 0.14] | smooths | 251 |
| identical+xfetch | 0.076 | 0.062 | 5.80 | 132.3 | 0.90 (1) | 0.89 [0.87, 0.92] / 0.66 [0.63, 0.69] / 0.16 [0.15, 0.17] | smooths | 331 |
| staggered+coalesce | 0.061 | 0.101 | 4.27 | 78.6 | 0.79 (1) | 0.79 [0.77, 0.81] / 0.58 [0.56, 0.60] / 0.13 [0.12, 0.14] | smooths | 121 |

## Part B: random workload, uniform popularity

| policy | backend gain G | requests finding key expired | F of backend at 1 tick | backend variance per tick | peak R~ (window) | R~ at 1 / 8 / 64 ticks (95% CI, seed 1) | decision at peak (3 seeds) | pooler peak backlog |
|---|---|---|---|---|---|---|---|---|
| identical | 0.109 | 0.109 | 14.69 | 481.2 | 1.67 (2) | 1.63 [1.57, 1.69] / 1.36 [1.30, 1.45] / 0.30 [0.28, 0.33] | amplifies | 1026 |
| jitter | 0.109 | 0.109 | 11.25 | 368.6 | 1.27 (1) | 1.25 [1.22, 1.30] / 1.01 [0.96, 1.07] / 0.26 [0.23, 0.28] | amplifies | 861 |
| staggered | 0.109 | 0.109 | 14.68 | 481.2 | 1.67 (2) | 1.62 [1.57, 1.69] / 1.36 [1.29, 1.45] / 0.30 [0.27, 0.32] | amplifies | 813 |
| identical+coalesce | 0.073 | 0.109 | 9.06 | 198.1 | 1.45 (1) | 1.43 [1.38, 1.48] / 1.19 [1.13, 1.27] / 0.16 [0.14, 0.18] | amplifies | 583 |
| identical+xfetch | 0.103 | 0.076 | 11.66 | 359.9 | 1.39 (1) | 1.40 [1.36, 1.46] / 1.14 [1.07, 1.21] / 0.19 [0.18, 0.22] | amplifies | 835 |
| staggered+coalesce | 0.073 | 0.109 | 9.06 | 198.0 | 1.45 (1) | 1.42 [1.37, 1.48] / 1.19 [1.12, 1.27] / 0.16 [0.14, 0.18] | amplifies | 376 |

## Part B: periodic workload, zipf popularity

| policy | backend gain G | requests finding key expired | F of backend at 1 tick | backend variance per tick | peak R~ (window) | R~ at 1 / 8 / 64 ticks (95% CI, seed 1) | decision at peak (3 seeds) | pooler peak backlog |
|---|---|---|---|---|---|---|---|---|
| identical | 0.100 | 0.100 | 12.22 | 366.9 | 24.87 (4) | 12.43 [12.03, 12.89] / 24.92 [23.71, 25.92] / 5.79 [5.44, 6.19] | amplifies | 1020 |
| jitter | 0.100 | 0.100 | 5.52 | 165.8 | 8.45 (4) | 5.52 [5.38, 5.66] / 7.98 [7.65, 8.42] / 1.75 [1.61, 1.95] | amplifies | 855 |
| staggered | 0.100 | 0.100 | 6.43 | 193.1 | 16.52 (8) | 6.85 [6.66, 7.05] / 18.16 [17.57, 18.85] / 4.40 [4.05, 4.67] | amplifies | 272 |
| identical+coalesce | 0.062 | 0.100 | 0.99 | 18.3 | 0.99 (1) | 0.99 [0.98, 1.00] / 0.85 [0.82, 0.87] / 0.21 [0.19, 0.23] | indeterminate | 330 |
| identical+xfetch | 0.075 | 0.061 | 1.11 | 25.0 | 1.22 (4) | 1.12 [1.11, 1.13] / 1.14 [1.10, 1.18] / 0.42 [0.38, 0.47] | amplifies | 346 |
| staggered+coalesce | 0.062 | 0.100 | 0.97 | 18.0 | 0.97 (1) | 0.98 [0.97, 0.99] / 0.83 [0.80, 0.85] / 0.20 [0.18, 0.23] | indeterminate | 1 |

## Part B: periodic workload, uniform popularity

| policy | backend gain G | requests finding key expired | F of backend at 1 tick | backend variance per tick | peak R~ (window) | R~ at 1 / 8 / 64 ticks (95% CI, seed 1) | decision at peak (3 seeds) | pooler peak backlog |
|---|---|---|---|---|---|---|---|---|
| identical | 0.108 | 0.108 | 1.30 | 42.1 | 1.64 (4) | 1.29 [1.27, 1.30] / 1.53 [1.45, 1.63] / 0.59 [0.51, 0.67] | amplifies | 1290 |
| jitter | 0.108 | 0.108 | 1.28 | 41.3 | 1.56 (4) | 1.29 [1.28, 1.31] / 1.55 [1.49, 1.63] / 0.63 [0.55, 0.70] | amplifies | 1075 |
| staggered | 0.108 | 0.108 | 1.28 | 41.4 | 1.56 (4) | 1.27 [1.25, 1.29] / 1.42 [1.37, 1.47] / 0.55 [0.49, 0.61] | amplifies | 93 |
| identical+coalesce | 0.074 | 0.108 | 0.99 | 21.9 | 0.99 (1) | 0.99 [0.97, 1.00] / 0.87 [0.82, 0.94] / 0.20 [0.16, 0.26] | indeterminate | 689 |
| identical+xfetch | 0.102 | 0.073 | 1.18 | 36.1 | 1.39 (4) | 1.18 [1.17, 1.19] / 1.31 [1.27, 1.36] / 0.51 [0.46, 0.55] | amplifies | 854 |
| staggered+coalesce | 0.074 | 0.108 | 0.98 | 21.6 | 0.98 (1) | 0.98 [0.96, 0.99] / 0.79 [0.76, 0.81] / 0.16 [0.14, 0.18] | indeterminate | 5 |

## Mechanism lift at the window where the denominator peaks (seed 1, 95% block-bootstrap interval)

| workload | popularity | numerator / denominator | window | R~ lift | 95% interval (seed 1) | R~ lift range over 3 seeds | absolute backend variance ratio (3 seeds) | beats denominator by 20% or more on R~ (upper end below 0.80) |
|---|---|---|---|---|---|---|---|---|
| stable | zipf | staggered / jitter | 4 | 1.77 | [1.71, 1.85] | 1.76 to 1.89 | 1.76 to 1.89 | no |
| stable | zipf | identical+coalesce / jitter | 4 | 0.13 | [0.12, 0.13] | 0.12 to 0.13 | 0.08 to 0.08 | yes |
| stable | zipf | staggered+coalesce / jitter | 4 | 0.12 | [0.12, 0.13] | 0.12 to 0.13 | 0.07 to 0.08 | yes |
| stable | zipf | identical+coalesce / identical+xfetch | 2 | 0.83 | [0.81, 0.85] | 0.82 to 0.86 | 0.67 to 0.71 | no |
| stable | zipf | staggered+coalesce / identical+xfetch | 2 | 0.79 | [0.77, 0.81] | 0.79 to 0.81 | 0.65 to 0.66 | no |
| stable | zipf | identical+xfetch / jitter | 4 | 0.16 | [0.15, 0.17] | 0.15 to 0.17 | 0.12 to 0.13 | yes |
| stable | zipf | jitter / identical | 4 | 0.25 | [0.24, 0.26] | 0.24 to 0.27 | 0.24 to 0.27 | yes |
| stable | uniform | staggered / jitter | 4 | 0.98 | [0.94, 1.02] | 0.94 to 1.00 | 0.94 to 1.00 | no |
| stable | uniform | identical+coalesce / jitter | 4 | 0.67 | [0.64, 0.71] | 0.65 to 0.68 | 0.44 to 0.47 | yes |
| stable | uniform | staggered+coalesce / jitter | 4 | 0.59 | [0.57, 0.62] | 0.56 to 0.60 | 0.38 to 0.41 | yes |
| stable | uniform | identical+coalesce / identical+xfetch | 4 | 0.73 | [0.70, 0.77] | 0.73 to 0.75 | 0.53 to 0.54 | yes |
| stable | uniform | staggered+coalesce / identical+xfetch | 4 | 0.64 | [0.62, 0.67] | 0.64 to 0.67 | 0.46 to 0.48 | yes |
| stable | uniform | identical+xfetch / jitter | 4 | 0.92 | [0.89, 0.95] | 0.87 to 0.92 | 0.83 to 0.88 | no |
| stable | uniform | jitter / identical | 8 | 0.85 | [0.78, 0.91] | 0.82 to 0.88 | 0.82 to 0.89 | no |
| random | zipf | staggered / jitter | 1 | 1.29 | [1.24, 1.35] | 1.23 to 1.44 | 1.23 to 1.44 | no |
| random | zipf | identical+coalesce / jitter | 1 | 0.56 | [0.54, 0.58] | 0.54 to 0.56 | 0.21 to 0.22 | yes |
| random | zipf | staggered+coalesce / jitter | 1 | 0.56 | [0.54, 0.58] | 0.54 to 0.56 | 0.21 to 0.22 | yes |
| random | zipf | identical+coalesce / identical+xfetch | 1 | 0.89 | [0.86, 0.91] | 0.88 to 0.89 | 0.59 to 0.60 | no |
| random | zipf | staggered+coalesce / identical+xfetch | 1 | 0.88 | [0.86, 0.91] | 0.88 to 0.89 | 0.59 to 0.60 | no |
| random | zipf | identical+xfetch / jitter | 1 | 0.63 | [0.61, 0.65] | 0.61 to 0.63 | 0.36 to 0.37 | yes |
| random | zipf | jitter / identical | 1 | 0.75 | [0.72, 0.80] | 0.66 to 0.75 | 0.66 to 0.75 | yes |
| random | uniform | staggered / jitter | 1 | 1.30 | [1.24, 1.36] | 1.29 to 1.33 | 1.29 to 1.33 | no |
| random | uniform | identical+coalesce / jitter | 1 | 1.14 | [1.09, 1.19] | 1.13 to 1.16 | 0.53 to 0.55 | no |
| random | uniform | staggered+coalesce / jitter | 1 | 1.14 | [1.09, 1.19] | 1.13 to 1.16 | 0.53 to 0.55 | no |
| random | uniform | identical+coalesce / identical+xfetch | 1 | 1.02 | [0.98, 1.07] | 1.02 to 1.07 | 0.54 to 0.56 | no |
| random | uniform | staggered+coalesce / identical+xfetch | 1 | 1.02 | [0.98, 1.07] | 1.02 to 1.07 | 0.53 to 0.56 | no |
| random | uniform | identical+xfetch / jitter | 1 | 1.12 | [1.07, 1.17] | 1.08 to 1.12 | 0.97 to 1.00 | no |
| random | uniform | jitter / identical | 2 | 0.76 | [0.72, 0.80] | 0.74 to 0.76 | 0.74 to 0.76 | yes |
| periodic | zipf | staggered / jitter | 4 | 1.86 | [1.77, 1.97] | 1.46 to 1.86 | 1.46 to 1.86 | no |
| periodic | zipf | identical+coalesce / jitter | 4 | 0.11 | [0.11, 0.12] | 0.11 to 0.11 | 0.07 to 0.07 | yes |
| periodic | zipf | staggered+coalesce / jitter | 4 | 0.11 | [0.10, 0.11] | 0.10 to 0.11 | 0.06 to 0.07 | yes |
| periodic | zipf | identical+coalesce / identical+xfetch | 4 | 0.77 | [0.74, 0.80] | 0.75 to 0.79 | 0.62 to 0.65 | yes |
| periodic | zipf | staggered+coalesce / identical+xfetch | 4 | 0.75 | [0.72, 0.78] | 0.72 to 0.77 | 0.59 to 0.63 | yes |
| periodic | zipf | identical+xfetch / jitter | 4 | 0.14 | [0.14, 0.15] | 0.14 to 0.15 | 0.11 to 0.11 | yes |
| periodic | zipf | jitter / identical | 4 | 0.34 | [0.32, 0.36] | 0.32 to 0.36 | 0.32 to 0.36 | yes |
| periodic | uniform | staggered / jitter | 4 | 0.96 | [0.93, 1.00] | 0.96 to 1.03 | 0.96 to 1.03 | no |
| periodic | uniform | identical+coalesce / jitter | 4 | 0.59 | [0.57, 0.62] | 0.59 to 0.65 | 0.41 to 0.45 | yes |
| periodic | uniform | staggered+coalesce / jitter | 4 | 0.57 | [0.55, 0.59] | 0.57 to 0.61 | 0.39 to 0.42 | yes |
| periodic | uniform | identical+coalesce / identical+xfetch | 4 | 0.70 | [0.66, 0.72] | 0.67 to 0.73 | 0.48 to 0.53 | yes |
| periodic | uniform | staggered+coalesce / identical+xfetch | 4 | 0.66 | [0.63, 0.68] | 0.63 to 0.68 | 0.46 to 0.49 | yes |
| periodic | uniform | identical+xfetch / jitter | 4 | 0.85 | [0.83, 0.89] | 0.85 to 0.91 | 0.81 to 0.86 | no |
| periodic | uniform | jitter / identical | 4 | 1.00 | [0.97, 1.04] | 0.92 to 1.00 | 0.92 to 1.00 | no |
