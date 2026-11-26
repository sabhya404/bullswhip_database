# Mechanism M2: Simulation Experiment Matrix Results
## Client Retry Cascades, Rationing Games, and Metastable Overload

This report synthesizes the discrete-event simulation matrix for **Mechanism M2**, evaluating 5 retry policies
across Stable, Periodic, and Random workloads under Normal ($\lambda=60$), Threshold ($\lambda=100$), and Overload ($\lambda=150$) regimes.

---

## 1. Master Simulation Matrix Table (Averaged Across 5 Seeds: [101, 102, 103, 104, 105])

| Load Regime | Policy | Workload | Mean $L_0$ | Mean $L_1$ | Offered Gain $G$ | Var $L_1$ | Peak $\tilde{R}$ ($\Delta$) | Max Backlog | Success Rate |
|---|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| Normal Load (60 req/s, Cap 100) | fail_fast | stable | 60.0 | 60.0 | 1.00x | 59.5 ± 0.9 | 1.00 ($\Delta=1$) | 0 | 100.0% |
| Normal Load (60 req/s, Cap 100) | fail_fast | periodic | 60.0 | 60.0 | 1.00x | 350.2 ± 2.4 | 1.00 ($\Delta=1$) | 20 | 100.0% |
| Normal Load (60 req/s, Cap 100) | fail_fast | random | 58.9 | 58.9 | 1.00x | 629.2 ± 14.3 | 1.00 ($\Delta=1$) | 473 | 100.0% |
| Normal Load (60 req/s, Cap 100) | immediate | stable | 60.0 | 60.0 | 1.00x | 59.5 ± 0.9 | 1.00 ($\Delta=1$) | 0 | 100.0% |
| Normal Load (60 req/s, Cap 100) | immediate | periodic | 60.0 | 60.0 | 1.00x | 350.2 ± 2.4 | 1.00 ($\Delta=1$) | 20 | 100.0% |
| Normal Load (60 req/s, Cap 100) | immediate | random | 58.9 | 99.7 | 1.69 ± 0.96x | 4305.7 ± 5029.2 | 2.29 ($\Delta=16$) | 921036 | 79.2% |
| Normal Load (60 req/s, Cap 100) | fixed | stable | 60.0 | 60.0 | 1.00x | 59.5 ± 0.9 | 1.00 ($\Delta=1$) | 0 | 100.0% |
| Normal Load (60 req/s, Cap 100) | fixed | periodic | 60.0 | 60.0 | 1.00x | 350.2 ± 2.4 | 1.00 ($\Delta=1$) | 20 | 100.0% |
| Normal Load (60 req/s, Cap 100) | fixed | random | 58.9 | 77.5 | 1.32 ± 0.70x | 2403.3 ± 3961.5 | 1.76 ($\Delta=16$) | 784700 | 90.5% |
| Normal Load (60 req/s, Cap 100) | exponential_jitter | stable | 60.0 | 60.0 | 1.00x | 59.5 ± 0.9 | 1.00 ($\Delta=1$) | 0 | 100.0% |
| Normal Load (60 req/s, Cap 100) | exponential_jitter | periodic | 60.0 | 60.0 | 1.00x | 350.2 ± 2.4 | 1.00 ($\Delta=1$) | 20 | 100.0% |
| Normal Load (60 req/s, Cap 100) | exponential_jitter | random | 58.9 | 77.5 | 1.32 ± 0.71x | 2404.2 ± 3962.2 | 1.77 ($\Delta=16$) | 785300 | 90.5% |
| Normal Load (60 req/s, Cap 100) | retry_budget | stable | 60.0 | 60.0 | 1.00x | 59.5 ± 0.9 | 1.00 ($\Delta=1$) | 0 | 100.0% |
| Normal Load (60 req/s, Cap 100) | retry_budget | periodic | 60.0 | 60.0 | 1.00x | 350.2 ± 2.4 | 1.00 ($\Delta=1$) | 20 | 100.0% |
| Normal Load (60 req/s, Cap 100) | retry_budget | random | 58.9 | 59.7 | 1.01 ± 0.03x | 769.2 ± 306.5 | 1.40 ($\Delta=16$) | 31834 | 98.1% |
| Threshold Load (100 req/s, Cap 100) | fail_fast | stable | 100.0 | 100.0 | 1.00x | 99.1 ± 1.1 | 1.00 ($\Delta=1$) | 2374 | 29.1% |
| Threshold Load (100 req/s, Cap 100) | fail_fast | periodic | 100.0 | 100.0 | 1.00x | 898.9 ± 5.7 | 1.00 ($\Delta=1$) | 3394 | 10.7% |
| Threshold Load (100 req/s, Cap 100) | fail_fast | random | 98.2 | 98.2 | 1.00x | 1688.4 ± 34.5 | 1.00 ($\Delta=1$) | 15442 | 13.7% |
| Threshold Load (100 req/s, Cap 100) | immediate | stable | 100.0 | 395.4 | 3.95 ± 0.04x | 1738.3 ± 1257.4 | 8.32 ($\Delta=16$) | 3547167 | 9.9% |
| Threshold Load (100 req/s, Cap 100) | immediate | periodic | 100.0 | 400.3 | 4.00x | 10917.4 ± 64.1 | 0.81 ($\Delta=16$) | 3688465 | 0.2% |
| Threshold Load (100 req/s, Cap 100) | immediate | random | 98.2 | 392.6 | 4.00x | 12601.5 ± 593.2 | 0.75 ($\Delta=16$) | 3623512 | 0.4% |
| Threshold Load (100 req/s, Cap 100) | fixed | stable | 100.0 | 395.3 | 3.95 ± 0.05x | 1780.0 ± 1293.8 | 8.47 ($\Delta=16$) | 3543683 | 9.9% |
| Threshold Load (100 req/s, Cap 100) | fixed | periodic | 100.0 | 400.3 | 4.00x | 7989.9 ± 46.3 | 0.59 ($\Delta=16$) | 3686232 | 0.2% |
| Threshold Load (100 req/s, Cap 100) | fixed | random | 98.2 | 392.6 | 4.00x | 10013.3 ± 650.6 | 0.58 ($\Delta=16$) | 3622012 | 0.4% |
| Threshold Load (100 req/s, Cap 100) | exponential_jitter | stable | 100.0 | 395.4 | 3.95 ± 0.04x | 1747.3 ± 1266.5 | 8.33 ($\Delta=16$) | 3546142 | 9.9% |
| Threshold Load (100 req/s, Cap 100) | exponential_jitter | periodic | 100.0 | 400.3 | 4.00x | 9108.9 ± 48.4 | 0.67 ($\Delta=16$) | 3687443 | 0.2% |
| Threshold Load (100 req/s, Cap 100) | exponential_jitter | random | 98.2 | 392.6 | 4.00x | 10141.8 ± 631.5 | 0.64 ($\Delta=16$) | 3622932 | 0.4% |
| Threshold Load (100 req/s, Cap 100) | retry_budget | stable | 100.0 | 110.7 | 1.11 ± 0.01x | 339.2 ± 201.4 | 24.63 ($\Delta=16$) | 124825 | 9.9% |
| Threshold Load (100 req/s, Cap 100) | retry_budget | periodic | 100.0 | 110.0 | 1.10x | 1087.8 ± 6.9 | 1.00 ($\Delta=16$) | 125900 | 0.2% |
| Threshold Load (100 req/s, Cap 100) | retry_budget | random | 98.2 | 108.0 | 1.10x | 2043.7 ± 42.2 | 1.00 ($\Delta=16$) | 110768 | 0.6% |
| Severe Overload (150 req/s, Cap 100) | fail_fast | stable | 150.0 | 150.0 | 1.00x | 149.1 ± 1.6 | 1.00 ($\Delta=1$) | 616286 | 0.1% |
| Severe Overload (150 req/s, Cap 100) | fail_fast | periodic | 150.1 | 150.1 | 1.00x | 1946.3 ± 10.6 | 1.00 ($\Delta=1$) | 617678 | 0.0% |
| Severe Overload (150 req/s, Cap 100) | fail_fast | random | 147.2 | 147.2 | 1.00x | 3728.0 ± 76.8 | 1.00 ($\Delta=1$) | 596396 | 0.1% |
| Severe Overload (150 req/s, Cap 100) | immediate | stable | 150.0 | 600.2 | 4.00x | 600.5 ± 7.5 | 0.35 ($\Delta=16$) | 6143852 | 0.1% |
| Severe Overload (150 req/s, Cap 100) | immediate | periodic | 150.1 | 600.4 | 4.00x | 24236.1 ± 123.5 | 0.82 ($\Delta=16$) | 6150022 | 0.0% |
| Severe Overload (150 req/s, Cap 100) | immediate | random | 147.2 | 588.9 | 4.00x | 28079.2 ± 1431.6 | 0.75 ($\Delta=16$) | 6056038 | 0.1% |
| Severe Overload (150 req/s, Cap 100) | fixed | stable | 150.0 | 600.2 | 4.00x | 601.8 ± 10.5 | 0.25 ($\Delta=16$) | 6141121 | 0.1% |
| Severe Overload (150 req/s, Cap 100) | fixed | periodic | 150.1 | 600.4 | 4.00x | 17656.6 ± 90.8 | 0.59 ($\Delta=16$) | 6146751 | 0.0% |
| Severe Overload (150 req/s, Cap 100) | fixed | random | 147.2 | 588.8 | 4.00x | 22260.0 ± 1484.8 | 0.59 ($\Delta=16$) | 6053841 | 0.1% |
| Severe Overload (150 req/s, Cap 100) | exponential_jitter | stable | 150.0 | 600.2 | 4.00x | 600.6 ± 8.0 | 0.30 ($\Delta=16$) | 6142677 | 0.1% |
| Severe Overload (150 req/s, Cap 100) | exponential_jitter | periodic | 150.1 | 600.4 | 4.00x | 20168.1 ± 112.1 | 0.68 ($\Delta=16$) | 6148580 | 0.0% |
| Severe Overload (150 req/s, Cap 100) | exponential_jitter | random | 147.2 | 588.9 | 4.00x | 22545.3 ± 1489.2 | 0.64 ($\Delta=16$) | 6055190 | 0.1% |
| Severe Overload (150 req/s, Cap 100) | retry_budget | stable | 150.0 | 165.1 | 1.10x | 180.6 ± 2.0 | 0.92 ($\Delta=1$) | 800794 | 0.1% |
| Severe Overload (150 req/s, Cap 100) | retry_budget | periodic | 150.1 | 165.1 | 1.10x | 2355.2 ± 12.9 | 1.00 ($\Delta=16$) | 802325 | 0.0% |
| Severe Overload (150 req/s, Cap 100) | retry_budget | random | 147.2 | 162.0 | 1.10x | 4512.3 ± 93.9 | 1.00 ($\Delta=16$) | 778860 | 0.1% |

Notes: values are means over seeds; ± is the sample standard deviation across seeds (ddof = 1). First 10% of ticks discarded. R~ uses the compound null G·F_up + |1 − G|. Timed-out attempts stay queued and are still served (wasted work); success rate counts logical requests completed before their client timeout.

![Mechanism M2 Simulation Curves](../figures/m2_curves.png)
