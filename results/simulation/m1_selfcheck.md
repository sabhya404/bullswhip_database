# M1 simulator self-check

41 passed, 0 failed, 0 informational (136 s)

| id | check | observed | expected | tolerance | status |
|---|---|---|---|---|---|
| S1.N100.R10.identical.mean | mean refills per tick (identical, N=100, R=10) | 10 | 10 | rel 0.005 | PASS |
| S1.N100.R10.identical.var | per-tick variance (identical, N=100, R=10) | 900 | 900 | rel 0.03 | PASS |
| S1.N100.R10.random.mean | mean refills per tick (random, N=100, R=10) | 10 | 10 | rel 0.005 | PASS |
| S1.N100.R10.random.var | per-tick variance (random, N=100, R=10) | 8.9801 | 9 | rel 0.03 | PASS |
| S1.N100.R10.staggered.mean | mean refills per tick (staggered, N=100, R=10) | 10 | 10 | rel 0.005 | PASS |
| S1.N100.R10.staggered.var | variance is zero (staggered, N=100, R=10) | 0 | 0 | abs 1e-09 | PASS |
| S1.N103.R10.identical.mean | mean refills per tick (identical, N=103, R=10) | 10.3 | 10.3 | rel 0.005 | PASS |
| S1.N103.R10.identical.var | per-tick variance (identical, N=103, R=10) | 954.81 | 954.81 | rel 0.03 | PASS |
| S1.N103.R10.random.mean | mean refills per tick (random, N=103, R=10) | 10.3 | 10.3 | rel 0.005 | PASS |
| S1.N103.R10.random.var | per-tick variance (random, N=103, R=10) | 9.2508 | 9.27 | rel 0.03 | PASS |
| S1.N103.R10.staggered.mean | mean refills per tick (staggered, N=103, R=10) | 10.3 | 10.3 | rel 0.005 | PASS |
| S1.N103.R10.staggered.var | per-tick variance (staggered, N=103, R=10) | 0.21 | 0.21 | rel 0.03 | PASS |
| S1.order | refill variance: identical > random > staggered | 1 | 1 | abs 0 | PASS |
| S2.1 | released-per-tick pattern equals 20,20,20,20,20,0,0,0,0,0 | 1 | 1 | abs 0 | PASS |
| S2.2 | pooler amplification ratio A = 100/900 | 0.11111 | 0.11111 | rel 1e-09 | PASS |
| S2.3 | pooler adjusted ratio R~ equals R (pass-through) | 0.11111 | 0.11111 | rel 1e-09 | PASS |
| S2.4 | released never exceeds capacity | 20 | 20 | abs 0 | PASS |
| S2.5 | conservation: arrivals - released = change in backlog | 0 | 0 | abs 0 | PASS |
| S2.6 | released count per 10-tick window has zero variance | 0 | 0 | abs 1e-09 | PASS |
| S3.identical.coalesceTrue | mean backend requests per tick vs renewal formula (identical, coalesce=True) | 8.149 | 8.1495 | rel 0.02 | PASS |
| S3.identical.coalesceFalse | mean backend requests per tick vs renewal formula (identical, coalesce=False) | 18.504 | 18.505 | rel 0.02 | PASS |
| S3.jitter.coalesceTrue | mean backend requests per tick vs renewal formula (jitter, coalesce=True) | 8.1507 | 8.1495 | rel 0.02 | PASS |
| S3.jitter.coalesceFalse | mean backend requests per tick vs renewal formula (jitter, coalesce=False) | 18.512 | 18.505 | rel 0.02 | PASS |
| S3.staggered.coalesceTrue | mean backend requests per tick vs renewal formula (staggered, coalesce=True) | 8.149 | 8.1495 | rel 0.02 | PASS |
| S3.staggered.coalesceFalse | mean backend requests per tick vs renewal formula (staggered, coalesce=False) | 18.504 | 18.505 | rel 0.02 | PASS |
| S4.1 | SQL aggregates reproduce numpy G, A, R on simulator output (worst relative difference) | 5.107e-15 | 0 | abs 1e-09 | PASS |
| S4.2 | telescoping: A(1->2) x A(2->3) = A(1->3) | 0.0055975 | 0.0055975 | rel 1e-09 | PASS |
| S4.3 | R~ identity for Bernoulli thinning of the lookup stream | 2.5632 | 2.5632 | rel 1e-09 | PASS |
| S4.4 | conservation: backend arrivals - released = change in backlog | -95 | -95 | abs 0 | PASS |
| S4.5 | lookups equal client requests | 1 | 1 | abs 0 | PASS |
| S4.6 | same seed gives identical series | 1 | 1 | abs 0 | PASS |
| S4.7 | different seed gives a different series | 1 | 1 | abs 0 | PASS |
| S4.8 | backlog_max reflects analysed span only (excludes warmup spike) | 241 | 241 | abs 0 | PASS |
| S5.coalesce.seed31 | coalescing lowers mean backend load | 18.86 | 30.427 | lt 0 | PASS |
| S5.coalesce.var.seed31 | coalescing lowers backend Fano factor at one tick | 1.0204 | 16.144 | lt 0 | PASS |
| S5.sync.seed31 | identical TTLs give a higher backend Fano factor than jittered TTLs (duplicates present) | 16.144 | 5.0515 | gt 0 | PASS |
| S5.xfetch.seed31 | probabilistic early refresh lowers the backend Fano factor versus identical TTLs | 1.1192 | 16.144 | lt 0 | PASS |
| S5.coalesce.seed32 | coalescing lowers mean backend load | 18.843 | 30.382 | lt 0 | PASS |
| S5.coalesce.var.seed32 | coalescing lowers backend Fano factor at one tick | 1.0187 | 17.138 | lt 0 | PASS |
| S5.sync.seed32 | identical TTLs give a higher backend Fano factor than jittered TTLs (duplicates present) | 17.138 | 5.0525 | gt 0 | PASS |
| S5.xfetch.seed32 | probabilistic early refresh lowers the backend Fano factor versus identical TTLs | 1.1075 | 17.138 | lt 0 | PASS |
