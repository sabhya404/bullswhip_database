# Validation results

141 passed, 0 failed, 25 informational (117 s)

| id | check | observed | expected | tolerance | status |
|---|---|---|---|---|---|
| V1.1 | deterministic fan-out x3: R unchanged (=1) | 1 | 1 | rel 1e-09 | PASS |
| V1.2 | deterministic fan-out x3: A scales by f^2 (=9) | 9 | 9 | rel 1e-09 | PASS |
| V1.3 | deterministic fan-out x3: G = 3 | 3 | 3 | rel 1e-09 | PASS |
| V1.4 | telescoping: A01*A12 = A02 | 2.006 | 2.006 | rel 1e-09 | PASS |
| V1.5 | telescoping: R01*R12 = R02 | 2.006 | 2.006 | rel 1e-09 | PASS |
| V1.6 | pure 7-tick delay leaves A unchanged (=1) | 1 | 1 | rel 0.01 | PASS |
| V1.7 | pure 7-tick delay leaves R unchanged (=1) | 1 | 1 | rel 0.01 | PASS |
| V1.8 | Poisson Fano factor = 1 at every window (worst deviation) | 0.003093 | 0 | abs 0.03 | PASS |
| V1.9 | periodic Poisson: raw Fano is inflated by the seasonal swing (>2) | 3.505 | 2 | ge 0 | PASS |
| V1.10 | periodic Poisson: deseasonalised Fano = 1 | 1.004 | 1 | rel 0.04 | PASS |
| V1.11 | SQL aggregates reproduce numpy G, A, R (worst relative difference) | 1.887e-14 | 0 | abs 1e-09 | PASS |
| V2.rho0.3.v0 | Lee Thm 1 variance ratio (rho=0.3, v=0) | 1.546 | 1.546 | rel 0.03 | PASS |
| V2.rho0.3.v1 | Lee Thm 1 variance ratio (rho=0.3, v=1) | 1.758 | 1.759 | rel 0.03 | PASS |
| V2.rho0.3.v3 | Lee Thm 1 variance ratio (rho=0.3, v=3) | 1.85 | 1.848 | rel 0.03 | PASS |
| V2.rho0.6.v0 | Lee Thm 1 variance ratio (rho=0.6, v=0) | 1.77 | 1.768 | rel 0.03 | PASS |
| V2.rho0.6.v1 | Lee Thm 1 variance ratio (rho=0.6, v=1) | 2.504 | 2.505 | rel 0.03 | PASS |
| V2.rho0.6.v3 | Lee Thm 1 variance ratio (rho=0.6, v=3) | 3.405 | 3.408 | rel 0.03 | PASS |
| V2.rho0.9.v0 | Lee Thm 1 variance ratio (rho=0.9, v=0) | 1.343 | 1.342 | rel 0.03 | PASS |
| V2.rho0.9.v1 | Lee Thm 1 variance ratio (rho=0.9, v=1) | 1.922 | 1.927 | rel 0.03 | PASS |
| V2.rho0.9.v3 | Lee Thm 1 variance ratio (rho=0.9, v=3) | 3.533 | 3.535 | rel 0.03 | PASS |
| V3.L1.p3 | Chen single-stage ratio equals bound at zero safety stock (L=1, p=3) | 1.89 | 1.889 | rel 0.015 | PASS |
| V3.L1.p5 | Chen single-stage ratio equals bound at zero safety stock (L=1, p=5) | 1.48 | 1.48 | rel 0.015 | PASS |
| V3.L1.p10 | Chen single-stage ratio equals bound at zero safety stock (L=1, p=10) | 1.22 | 1.22 | rel 0.015 | PASS |
| V3.L2.p3 | Chen single-stage ratio equals bound at zero safety stock (L=2, p=3) | 3.224 | 3.222 | rel 0.015 | PASS |
| V3.L2.p5 | Chen single-stage ratio equals bound at zero safety stock (L=2, p=5) | 2.12 | 2.12 | rel 0.015 | PASS |
| V3.L2.p10 | Chen single-stage ratio equals bound at zero safety stock (L=2, p=10) | 1.48 | 1.48 | rel 0.015 | PASS |
| V3.L4.p3 | Chen single-stage ratio equals bound at zero safety stock (L=4, p=3) | 7.227 | 7.222 | rel 0.015 | PASS |
| V3.L4.p5 | Chen single-stage ratio equals bound at zero safety stock (L=4, p=5) | 3.88 | 3.88 | rel 0.015 | PASS |
| V3.L4.p10 | Chen single-stage ratio equals bound at zero safety stock (L=4, p=10) | 2.119 | 2.12 | rel 0.015 | PASS |
| V3.chain.distinct p | multi-stage ratio matches exact filter-norm formula (distinct p) | 4.718 | 4.716 | rel 0.03 | PASS |
| V3.bound.distinct p | multi-stage ratio >= product of single-stage bounds (distinct p) | 4.718 | 4.716 | ge 0.03 | PASS |
| V3.chain.equal p | multi-stage ratio matches exact filter-norm formula (equal p) | 7.265 | 7.266 | rel 0.03 | PASS |
| V3.bound.equal p | multi-stage ratio >= product of single-stage bounds (equal p) | 7.265 | 6.19 | ge 0.03 | PASS |
| V3.chain.three stages | multi-stage ratio matches exact filter-norm formula (three stages) | 8.915 | 8.908 | rel 0.03 | PASS |
| V3.bound.three stages | multi-stage ratio >= product of single-stage bounds (three stages) | 8.915 | 8.908 | ge 0.03 | PASS |
| V4.correlated | Lee Thm 3 total-order variance, correlated ordering | 8.468e+05 | 8.468e+05 | rel 0.03 | PASS |
| V4.mean.correlated | mean total orders = N m (correlated) | 460 | 460 | rel 0.01 | PASS |
| V4.random | Lee Thm 3 total-order variance, random ordering | 3.718e+04 | 3.717e+04 | rel 0.03 | PASS |
| V4.mean.random | mean total orders = N m (random) | 459.9 | 460 | rel 0.01 | PASS |
| V4.balanced | Lee Thm 3 total-order variance, balanced ordering | 2766 | 2768 | rel 0.03 | PASS |
| V4.mean.balanced | mean total orders = N m (balanced) | 460 | 460 | rel 0.01 | PASS |
| V4.order | ordering correlated >= random >= balanced | 1 | 1 | abs 0 | PASS |
| V5.N23.R5.correlated | refill per-tick variance (N=23, R=5, correlated) | 84.64 | 84.64 | rel 0.02 | PASS |
| V5.N23.R5.correlated.F | refill Fano factor (N=23, R=5, correlated) | 18.4 | 18.4 | rel 0.02 | PASS |
| V5.N23.R5.random | refill per-tick variance (N=23, R=5, random) | 3.693 | 3.68 | rel 0.02 | PASS |
| V5.N23.R5.random.F | refill Fano factor (N=23, R=5, random) | 0.8029 | 0.8 | rel 0.02 | PASS |
| V5.N23.R5.balanced | refill per-tick variance (N=23, R=5, balanced) | 0.24 | 0.24 | rel 0.02 | PASS |
| V5.N23.R5.balanced.F | refill Fano factor (N=23, R=5, balanced) | 0.05217 | 0.05217 | rel 0.02 | PASS |
| V5.N100.R10.correlated | refill per-tick variance (N=100, R=10, correlated) | 900 | 900 | rel 0.02 | PASS |
| V5.N100.R10.correlated.F | refill Fano factor (N=100, R=10, correlated) | 90 | 90 | rel 0.02 | PASS |
| V5.N100.R10.random | refill per-tick variance (N=100, R=10, random) | 9.001 | 9 | rel 0.02 | PASS |
| V5.N100.R10.random.F | refill Fano factor (N=100, R=10, random) | 0.9001 | 0.9 | rel 0.02 | PASS |
| V5.N100.R10.balanced | refill variance is zero (N=100, R=10, balanced) | 0 | 0 | abs 1e-09 | PASS |
| V5.N64.R8.correlated | refill per-tick variance (N=64, R=8, correlated) | 448 | 448 | rel 0.02 | PASS |
| V5.N64.R8.correlated.F | refill Fano factor (N=64, R=8, correlated) | 56 | 56 | rel 0.02 | PASS |
| V5.N64.R8.random | refill per-tick variance (N=64, R=8, random) | 7.012 | 7 | rel 0.02 | PASS |
| V5.N64.R8.random.F | refill Fano factor (N=64, R=8, random) | 0.8765 | 0.875 | rel 0.02 | PASS |
| V5.N64.R8.balanced | refill variance is zero (N=64, R=8, balanced) | 0 | 0 | abs 1e-09 | PASS |
| V6.poisson.deterministic f=3.d1 | R equals fan-out null 1+cF2/F_up (poisson upstream, deterministic f=3, delta=1) | 1 | 1 | rel 0.03 | PASS |
| V6.poisson.deterministic f=3.d1.Rt | adjusted ratio R~ = 1 (poisson upstream, deterministic f=3, delta=1) | 1 | 1 | rel 0.03 | PASS |
| V6.poisson.deterministic f=3.d10 | R equals fan-out null 1+cF2/F_up (poisson upstream, deterministic f=3, delta=10) | 1 | 1 | rel 0.03 | PASS |
| V6.poisson.deterministic f=3.d10.Rt | adjusted ratio R~ = 1 (poisson upstream, deterministic f=3, delta=10) | 1 | 1 | rel 0.03 | PASS |
| V6.poisson.bernoulli m=0.3.d1 | R equals fan-out null 1+cF2/F_up (poisson upstream, bernoulli m=0.3, delta=1) | 3.336 | 3.334 | rel 0.03 | PASS |
| V6.poisson.bernoulli m=0.3.d1.Rt | adjusted ratio R~ = 1 (poisson upstream, bernoulli m=0.3, delta=1) | 1.001 | 1 | rel 0.03 | PASS |
| V6.poisson.bernoulli m=0.3.d10 | R equals fan-out null 1+cF2/F_up (poisson upstream, bernoulli m=0.3, delta=10) | 3.338 | 3.328 | rel 0.03 | PASS |
| V6.poisson.bernoulli m=0.3.d10.Rt | adjusted ratio R~ = 1 (poisson upstream, bernoulli m=0.3, delta=10) | 1.003 | 1 | rel 0.03 | PASS |
| V6.poisson.poisson f=2.d1 | R equals fan-out null 1+cF2/F_up (poisson upstream, poisson f=2, delta=1) | 1.499 | 1.5 | rel 0.03 | PASS |
| V6.poisson.poisson f=2.d1.Rt | adjusted ratio R~ = 1 (poisson upstream, poisson f=2, delta=1) | 0.9993 | 1 | rel 0.03 | PASS |
| V6.poisson.poisson f=2.d10 | R equals fan-out null 1+cF2/F_up (poisson upstream, poisson f=2, delta=10) | 1.496 | 1.499 | rel 0.03 | PASS |
| V6.poisson.poisson f=2.d10.Rt | adjusted ratio R~ = 1 (poisson upstream, poisson f=2, delta=10) | 0.9979 | 1 | rel 0.03 | PASS |
| V6.poisson.geometric f=2.d1 | R equals fan-out null 1+cF2/F_up (poisson upstream, geometric f=2, delta=1) | 2.501 | 2.5 | rel 0.03 | PASS |
| V6.poisson.geometric f=2.d1.Rt | adjusted ratio R~ = 1 (poisson upstream, geometric f=2, delta=1) | 1 | 1 | rel 0.03 | PASS |
| V6.poisson.geometric f=2.d10 | R equals fan-out null 1+cF2/F_up (poisson upstream, geometric f=2, delta=10) | 2.5 | 2.496 | rel 0.03 | PASS |
| V6.poisson.geometric f=2.d10.Rt | adjusted ratio R~ = 1 (poisson upstream, geometric f=2, delta=10) | 1.001 | 1 | rel 0.03 | PASS |
| V6.overdispersed.deterministic f=3.d1 | R equals fan-out null 1+cF2/F_up (overdispersed upstream, deterministic f=3, delta=1) | 1 | 1 | rel 0.03 | PASS |
| V6.overdispersed.deterministic f=3.d1.Rt | adjusted ratio R~ = 1 (overdispersed upstream, deterministic f=3, delta=1) | 1 | 1 | rel 0.03 | PASS |
| V6.overdispersed.deterministic f=3.d10 | R equals fan-out null 1+cF2/F_up (overdispersed upstream, deterministic f=3, delta=10) | 1 | 1 | rel 0.03 | PASS |
| V6.overdispersed.deterministic f=3.d10.Rt | adjusted ratio R~ = 1 (overdispersed upstream, deterministic f=3, delta=10) | 1 | 1 | rel 0.03 | PASS |
| V6.overdispersed.bernoulli m=0.3.d1 | R equals fan-out null 1+cF2/F_up (overdispersed upstream, bernoulli m=0.3, delta=1) | 1.403 | 1.403 | rel 0.03 | PASS |
| V6.overdispersed.bernoulli m=0.3.d1.Rt | adjusted ratio R~ = 1 (overdispersed upstream, bernoulli m=0.3, delta=1) | 0.9997 | 1 | rel 0.03 | PASS |
| V6.overdispersed.bernoulli m=0.3.d10 | R equals fan-out null 1+cF2/F_up (overdispersed upstream, bernoulli m=0.3, delta=10) | 1.085 | 1.086 | rel 0.03 | PASS |
| V6.overdispersed.bernoulli m=0.3.d10.Rt | adjusted ratio R~ = 1 (overdispersed upstream, bernoulli m=0.3, delta=10) | 0.999 | 1 | rel 0.03 | PASS |
| V6.overdispersed.poisson f=2.d1 | R equals fan-out null 1+cF2/F_up (overdispersed upstream, poisson f=2, delta=1) | 1.086 | 1.086 | rel 0.03 | PASS |
| V6.overdispersed.poisson f=2.d1.Rt | adjusted ratio R~ = 1 (overdispersed upstream, poisson f=2, delta=1) | 0.9996 | 1 | rel 0.03 | PASS |
| V6.overdispersed.poisson f=2.d10 | R equals fan-out null 1+cF2/F_up (overdispersed upstream, poisson f=2, delta=10) | 1.018 | 1.018 | rel 0.03 | PASS |
| V6.overdispersed.poisson f=2.d10.Rt | adjusted ratio R~ = 1 (overdispersed upstream, poisson f=2, delta=10) | 0.9994 | 1 | rel 0.03 | PASS |
| V6.overdispersed.geometric f=2.d1 | R equals fan-out null 1+cF2/F_up (overdispersed upstream, geometric f=2, delta=1) | 1.259 | 1.259 | rel 0.03 | PASS |
| V6.overdispersed.geometric f=2.d1.Rt | adjusted ratio R~ = 1 (overdispersed upstream, geometric f=2, delta=1) | 1 | 1 | rel 0.03 | PASS |
| V6.overdispersed.geometric f=2.d10 | R equals fan-out null 1+cF2/F_up (overdispersed upstream, geometric f=2, delta=10) | 1.057 | 1.055 | rel 0.03 | PASS |
| V6.overdispersed.geometric f=2.d10.Rt | adjusted ratio R~ = 1 (overdispersed upstream, geometric f=2, delta=10) | 1.002 | 1 | rel 0.03 | PASS |
| V7a.M/M/1.rho0.3 | inter-departure SCV vs linking equation 1.000 (M/M/1, rho=0.3) | 1 | 1 | rel 0.06 | PASS |
| V7b.M/M/1.rho0.3 | long-window (3000) departure Fano equals arrival value 1.0 (M/M/1, rho=0.3) | 0.9884 | 1 | rel 0.12 | PASS |
| V7a.M/M/1.rho0.6 | inter-departure SCV vs linking equation 1.000 (M/M/1, rho=0.6) | 1.001 | 1 | rel 0.06 | PASS |
| V7b.M/M/1.rho0.6 | long-window (3000) departure Fano equals arrival value 1.0 (M/M/1, rho=0.6) | 0.9786 | 1 | rel 0.12 | PASS |
| V7a.M/M/1.rho0.9 | inter-departure SCV vs linking equation 1.000 (M/M/1, rho=0.9) | 1.002 | 1 | rel 0.06 | PASS |
| V7a.M/D/1.rho0.3 | inter-departure SCV vs linking equation 0.910 (M/D/1, rho=0.3) | 0.9094 | 0.91 | rel 0.06 | PASS |
| V7b.M/D/1.rho0.3 | long-window (3000) departure Fano equals arrival value 1.0 (M/D/1, rho=0.3) | 0.9586 | 1 | rel 0.12 | PASS |
| V7a.M/D/1.rho0.6 | inter-departure SCV vs linking equation 0.640 (M/D/1, rho=0.6) | 0.6409 | 0.64 | rel 0.06 | PASS |
| V7b.M/D/1.rho0.6 | long-window (3000) departure Fano equals arrival value 1.0 (M/D/1, rho=0.6) | 1.021 | 1 | rel 0.12 | PASS |
| V7a.M/D/1.rho0.9 | inter-departure SCV vs linking equation 0.190 (M/D/1, rho=0.9) | 0.1878 | 0.19 | rel 0.06 | PASS |
| V7a.M/H2/1.rho0.3 | inter-departure SCV vs linking equation 1.270 (M/H2/1, rho=0.3) | 1.271 | 1.27 | rel 0.06 | PASS |
| V7b.M/H2/1.rho0.3 | long-window (3000) departure Fano equals arrival value 1.0 (M/H2/1, rho=0.3) | 0.9979 | 1 | rel 0.12 | PASS |
| V7a.M/H2/1.rho0.6 | inter-departure SCV vs linking equation 2.080 (M/H2/1, rho=0.6) | 2.073 | 2.08 | rel 0.06 | PASS |
| V7b.M/H2/1.rho0.6 | long-window (3000) departure Fano equals arrival value 1.0 (M/H2/1, rho=0.6) | 0.9865 | 1 | rel 0.12 | PASS |
| V7a.M/H2/1.rho0.9 | inter-departure SCV vs linking equation 3.430 (M/H2/1, rho=0.9) | 3.438 | 3.43 | rel 0.06 | PASS |
| V7a.E4/M/1.rho0.3 | inter-departure SCV vs linking equation 0.318 (E4/M/1, rho=0.3) | 0.3788 | 0.3175 | rel 0.25 | PASS |
| V7b.E4/M/1.rho0.3 | long-window (3000) departure Fano equals arrival value 0.25 (E4/M/1, rho=0.3) | 0.2647 | 0.25 | rel 0.12 | PASS |
| V7a.E4/M/1.rho0.6 | inter-departure SCV vs linking equation 0.520 (E4/M/1, rho=0.6) | 0.6198 | 0.52 | rel 0.25 | PASS |
| V7b.E4/M/1.rho0.6 | long-window (3000) departure Fano equals arrival value 0.25 (E4/M/1, rho=0.6) | 0.249 | 0.25 | rel 0.12 | PASS |
| V7a.E4/M/1.rho0.9 | inter-departure SCV vs linking equation 0.858 (E4/M/1, rho=0.9) | 0.9014 | 0.8575 | rel 0.25 | PASS |
| V7a.E4/H2/1.rho0.3 | inter-departure SCV vs linking equation 0.588 (E4/H2/1, rho=0.3) | 0.6724 | 0.5875 | rel 0.25 | PASS |
| V7b.E4/H2/1.rho0.3 | long-window (3000) departure Fano equals arrival value 0.25 (E4/H2/1, rho=0.3) | 0.2523 | 0.25 | rel 0.12 | PASS |
| V7a.E4/H2/1.rho0.6 | inter-departure SCV vs linking equation 1.600 (E4/H2/1, rho=0.6) | 1.714 | 1.6 | rel 0.25 | PASS |
| V7b.E4/H2/1.rho0.6 | long-window (3000) departure Fano equals arrival value 0.25 (E4/H2/1, rho=0.6) | 0.266 | 0.25 | rel 0.12 | PASS |
| V7a.E4/H2/1.rho0.9 | inter-departure SCV vs linking equation 3.288 (E4/H2/1, rho=0.9) | 3.334 | 3.288 | rel 0.25 | PASS |
| V7c.1 | M/D/1 at rho=0.9 smooths: minimum departure Fano over the ladder (arrivals = 1) <= 0.2 | 0.09917 | 0.2 | le 0 | PASS |
| V7c.2 | M/H2/1 at rho=0.9 amplifies: maximum departure Fano over the ladder (arrivals = 1) >= 2 | 3.155 | 2 | ge 0 | PASS |
| V7d.M/D/1.rho0.9.W1 | departure Fano at window 1 service times (M/D/1, rho=0.9) | 0.09917 | 1 | abs 0 | INFO |
| V7d.M/D/1.rho0.9.W3 | departure Fano at window 3 service times (M/D/1, rho=0.9) | 0.1597 | 1 | abs 0 | INFO |
| V7d.M/D/1.rho0.9.W10 | departure Fano at window 10 service times (M/D/1, rho=0.9) | 0.2783 | 1 | abs 0 | INFO |
| V7d.M/D/1.rho0.9.W30 | departure Fano at window 30 service times (M/D/1, rho=0.9) | 0.4424 | 1 | abs 0 | INFO |
| V7d.M/D/1.rho0.9.W100 | departure Fano at window 100 service times (M/D/1, rho=0.9) | 0.6674 | 1 | abs 0 | INFO |
| V7d.M/D/1.rho0.9.W300 | departure Fano at window 300 service times (M/D/1, rho=0.9) | 0.8531 | 1 | abs 0 | INFO |
| V7d.M/D/1.rho0.9.W1000 | departure Fano at window 1000 service times (M/D/1, rho=0.9) | 0.9688 | 1 | abs 0 | INFO |
| V7d.M/D/1.rho0.9.W3000 | departure Fano at window 3000 service times (M/D/1, rho=0.9) | 0.9869 | 1 | abs 0 | INFO |
| V7d.M/H2/1.rho0.9.W1 | departure Fano at window 1 service times (M/H2/1, rho=0.9) | 1.47 | 1 | abs 0 | INFO |
| V7d.M/H2/1.rho0.9.W3 | departure Fano at window 3 service times (M/H2/1, rho=0.9) | 2.105 | 1 | abs 0 | INFO |
| V7d.M/H2/1.rho0.9.W10 | departure Fano at window 10 service times (M/H2/1, rho=0.9) | 2.926 | 1 | abs 0 | INFO |
| V7d.M/H2/1.rho0.9.W30 | departure Fano at window 30 service times (M/H2/1, rho=0.9) | 3.155 | 1 | abs 0 | INFO |
| V7d.M/H2/1.rho0.9.W100 | departure Fano at window 100 service times (M/H2/1, rho=0.9) | 2.894 | 1 | abs 0 | INFO |
| V7d.M/H2/1.rho0.9.W300 | departure Fano at window 300 service times (M/H2/1, rho=0.9) | 2.353 | 1 | abs 0 | INFO |
| V7d.M/H2/1.rho0.9.W1000 | departure Fano at window 1000 service times (M/H2/1, rho=0.9) | 1.628 | 1 | abs 0 | INFO |
| V7d.M/H2/1.rho0.9.W3000 | departure Fano at window 3000 service times (M/H2/1, rho=0.9) | 1.231 | 1 | abs 0 | INFO |
| V7e.1 | ordering policy amplifies at the decision period (A = Chen bound, L=2, p=5) | 2.121 | 2.12 | rel 0.02 | PASS |
| V7e.d5 | A at window 5 (conservation drives it to 1 at long windows) | 2.118 | 1 | abs 0 | INFO |
| V7e.d25 | A at window 25 (conservation drives it to 1 at long windows) | 1.265 | 1 | abs 0 | INFO |
| V7e.d125 | A at window 125 (conservation drives it to 1 at long windows) | 1.052 | 1 | abs 0 | INFO |
| V7e.d500 | A at window 500 (conservation drives it to 1 at long windows) | 1.012 | 1 | abs 0 | INFO |
| V7e.2 | ordering policy conserves long-window variance (A at window 500 within 10% of 1) | 1.012 | 1 | rel 0.1 | PASS |
| V8.1 | 95% block-bootstrap CI coverage of A (true A = 2.505, 150 reps) | 0.9133 | 0.95 | ge 0.05 | PASS |
| V8.2 | power: real amplification (A about 2.4) is detected | 1 | 0.95 | ge 0.05 | PASS |
| V9.deterministic x3 | false-positive rate of the decision rule on a null pipeline (deterministic x3, uses R) | 0 | 0 | le 0.1 | PASS |
| V9.pure 5-tick delay | false-positive rate of the decision rule on a null pipeline (pure 5-tick delay, uses R) | 0 | 0 | le 0.1 | PASS |
| V9.bernoulli thinning m=0.3 | false-positive rate of the decision rule on a null pipeline (bernoulli thinning m=0.3, uses Rt) | 0.05 | 0 | le 0.1 | PASS |
| V9.bernoulli thinning m=0.3.plainR | for contrast: false-positive rate if raw R were used (bernoulli thinning m=0.3) | 1 | 0 | le 0.1 | INFO |
| V9.poisson fan-out f=2 | false-positive rate of the decision rule on a null pipeline (poisson fan-out f=2, uses Rt) | 0.03 | 0 | le 0.1 | PASS |
| V9.poisson fan-out f=2.plainR | for contrast: false-positive rate if raw R were used (poisson fan-out f=2) | 1 | 0 | le 0.1 | INFO |
| V9.width.T500 | median 95% CI half-width of R~ with 500 windows (null pipeline) | 0.1178 | 0 | abs 1 | INFO |
| V9.width.T2000 | median 95% CI half-width of R~ with 2000 windows (null pipeline) | 0.05957 | 0 | abs 1 | INFO |
| V9.width.T8000 | median 95% CI half-width of R~ with 8000 windows (null pipeline) | 0.03046 | 0 | abs 1 | INFO |
| V10.1 | mechanism-lift point estimate equals ratio of bounds (5.92) | 5.966 | 5.92 | rel 0.04 | PASS |
| V10.2 | mechanism-lift CI covers the true ratio | 1 | 1 | abs 0 | PASS |
| V10.3 | mechanism-lift CI excludes 1 | 1 | 1 | abs 0 | PASS |
| V11.a3.r3.f0.3 | mean attempts at the bottom, 3 layers x 3 attempts, failure prob 0.3 | 1.427 | 1.429 | rel 0.03 | PASS |
| V11.a3.r3.f0.6 | mean attempts at the bottom, 3 layers x 3 attempts, failure prob 0.6 | 2.496 | 2.5 | rel 0.03 | PASS |
| V11.a3.r3.f0.9 | mean attempts at the bottom, 3 layers x 3 attempts, failure prob 0.9 | 9.449 | 9.419 | rel 0.03 | PASS |
| V11.a3.r3.f0.99 | mean attempts at the bottom, 3 layers x 3 attempts, failure prob 0.99 | 23.74 | 23.77 | rel 0.03 | PASS |
| V11.a3.r5.f0.3 | mean attempts at the bottom, 5 layers x 3 attempts, failure prob 0.3 | 1.428 | 1.429 | rel 0.03 | PASS |
| V11.a3.r5.f0.6 | mean attempts at the bottom, 5 layers x 3 attempts, failure prob 0.6 | 2.503 | 2.5 | rel 0.03 | PASS |
| V11.a3.r5.f0.9 | mean attempts at the bottom, 5 layers x 3 attempts, failure prob 0.9 | 10.01 | 10 | rel 0.03 | PASS |
| V11.a3.r5.f0.99 | mean attempts at the bottom, 5 layers x 3 attempts, failure prob 0.99 | 91.11 | 91.3 | rel 0.03 | PASS |
| V11.a2.r4.f0.3 | mean attempts at the bottom, 4 layers x 2 attempts, failure prob 0.3 | 1.427 | 1.429 | rel 0.03 | PASS |
| V11.a2.r4.f0.6 | mean attempts at the bottom, 4 layers x 2 attempts, failure prob 0.6 | 2.495 | 2.499 | rel 0.03 | PASS |
| V11.a2.r4.f0.9 | mean attempts at the bottom, 4 layers x 2 attempts, failure prob 0.9 | 8.142 | 8.147 | rel 0.03 | PASS |
| V11.a2.r4.f0.99 | mean attempts at the bottom, 4 layers x 2 attempts, failure prob 0.99 | 14.85 | 14.85 | rel 0.03 | PASS |
| V11.cap | worst case (failure prob -> 1): gain approaches a**r = 243 for a=3, r=5 | 243 | 243 | rel 0.01 | PASS |
