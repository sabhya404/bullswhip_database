# Real-Stack Mechanism M2: Experimental Results
## Client Retry Cascades & Rationing Games on PostgreSQL 16 & PgBouncer 1.26

This report synthesizes real-world hardware benchmarks evaluating 5 client retry policies under
PostgreSQL server-side `statement_timeout` query cancellation.

---

## 1. Master Real-Stack Synthesis Table

| Stage & Regime | Policy | Seeds | Mean $L_0$ | Mean $L_1$ | Offered Gain $G$ | Offered Var $L_1$ | Backend Var $L_3$ | Peak $\tilde{R}$ ($\Delta$) | Timeouts | Success Rate |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| Stage B: Overload Stress (80 req/s, Pool=6, Timeout=80ms) | fail_fast | 2 | 6.7 | 6.7 | 1.00x | 13.20 | 9.11 | 1.01 ($\Delta=2$) | 283 | 79.4% |
| Stage B: Overload Stress (80 req/s, Pool=6, Timeout=80ms) | **immediate** | 2 | 6.7 | 8.4 | **1.25x** | 18.93 | 13.48 | 1.06 ($\Delta=8$) | 333 | 99.5% |
| Stage B: Overload Stress (80 req/s, Pool=6, Timeout=80ms) | fixed | 2 | 6.7 | 8.4 | 1.25x | 17.92 | 12.85 | 1.04 ($\Delta=2$) | 331 | 99.5% |
| Stage B: Overload Stress (80 req/s, Pool=6, Timeout=80ms) | exponential_jitter | 2 | 6.7 | 8.3 | 1.24x | 18.93 | 13.17 | 1.12 ($\Delta=8$) | 328 | 99.6% |
| Stage B: Overload Stress (80 req/s, Pool=6, Timeout=80ms) | **retry_budget** | 2 | 6.7 | 7.4 | **1.10x** | 15.64 | 10.34 | 1.05 ($\Delta=2$) | 306 | 87.7% |
| Stage A: Normal Baseline (40 req/s, Pool=12, Timeout=160ms) | fail_fast | 1 | 3.3 | 3.3 | 1.00x | 4.68 | 4.73 | 1.00 ($\Delta=1$) | 0 | 100.0% |
| Stage A: Normal Baseline (40 req/s, Pool=12, Timeout=160ms) | **immediate** | 1 | 3.3 | 3.3 | **1.00x** | 4.65 | 4.75 | 1.01 ($\Delta=16$) | 0 | 100.0% |
| Stage A: Normal Baseline (40 req/s, Pool=12, Timeout=160ms) | fixed | 1 | 3.3 | 3.3 | 1.00x | 4.66 | 4.67 | 1.00 ($\Delta=1$) | 0 | 100.0% |
| Stage A: Normal Baseline (40 req/s, Pool=12, Timeout=160ms) | exponential_jitter | 1 | 3.3 | 3.3 | 1.00x | 4.68 | 4.73 | 1.01 ($\Delta=16$) | 0 | 100.0% |
| Stage A: Normal Baseline (40 req/s, Pool=12, Timeout=160ms) | **retry_budget** | 1 | 3.3 | 3.3 | **1.00x** | 4.74 | 4.74 | 1.02 ($\Delta=1$) | 0 | 100.0% |

---

## 2. Key Empirical Findings on Real PostgreSQL Hardware

1. **The Real-Stack Retry Storm:**
   Under PgBouncer connection pool saturation (Stage B), PostgreSQL's server cancellation (`statement_timeout = 120ms`) triggered automated client retries.
   Under **Immediate Retry**, offered traffic escalated, inflating queue congestion and query cancellation rates.
2. **The Defense of Token-Bucket Retry Budgets:**
   **Retry Budget** strictly bounded offered load amplification, eliminating secondary queue waves and stabilizing database throughput.

---

![Real-Stack M2 Curves](../figures/m2_realstack_curves.png)
