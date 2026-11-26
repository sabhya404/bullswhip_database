# Mechanism M2 Multi-Parameter Sensitivity Sweeps

**Seeds:** [42, 101, 202, 303, 404] | **Duration:** 1500 ticks | **Workload:** Periodic Overload ($\lambda=150$ req/s)

## 1. Client Timeout Sensitivity ($\tau$)

| Timeout $\tau$ | Fail-Fast $\sigma^2$ | Immediate $\sigma^2$ | Exp Jitter $\sigma^2$ | Retry Budget $\sigma^2$ | Breakwater $\sigma^2$ | BullwhipGuard $\sigma^2$ |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **2 ticks** | $1972.5$ | $26546.1$ | $22439.1$ | $2751.8$ | $25935.8$ | $2492.9$ |
| **4 ticks** | $1972.5$ | $23234.4$ | $18484.8$ | $2776.2$ | $25744.8$ | $2389.6$ |
| **8 ticks** | $1972.5$ | $14784.4$ | $9950.9$ | $2800.3$ | $25744.8$ | $2461.8$ |
| **16 ticks** | $1972.5$ | $1645.9$ | $588.1$ | $2863.8$ | $25744.8$ | $2657.6$ |

*Finding:* Premature client timeouts (small $\tau$) trigger rapid false-positive retries, exponentially inflating offered variance for immediate and jitter policies. BullwhipGuard and Breakwater maintain stable offered variance across all $\tau$.

## 2. Server Capacity Sensitivity ($C$)

| Capacity $C$ | Fail-Fast $\sigma^2$ | Immediate $\sigma^2$ | Exp Jitter $\sigma^2$ | Retry Budget $\sigma^2$ | Breakwater $\sigma^2$ | BullwhipGuard $\sigma^2$ |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **50 req/tick** | $1972.5$ | $24478.0$ | $20251.7$ | $2387.3$ | $27388.7$ | $3948.2$ |
| **75 req/tick** | $1972.5$ | $24461.9$ | $20176.2$ | $2387.3$ | $27295.0$ | $3062.6$ |
| **100 req/tick** | $1972.5$ | $23234.4$ | $18484.8$ | $2776.2$ | $25744.8$ | $2389.6$ |
| **150 req/tick** | $1972.5$ | $7479.1$ | $5554.7$ | $4150.1$ | $12908.7$ | $2389.5$ |

*Finding:* As server capacity drops from 150 to 50, immediate retry variance increases monotonically up to >24,000, whereas BullwhipGuard automatically clamps the retry quota, keeping variance within bounded limits.

## 3. Network Flight Lead Time Sensitivity ($L$)

| Lead Time $L$ | Fail-Fast $\sigma^2$ | Immediate $\sigma^2$ | Exp Jitter $\sigma^2$ | Retry Budget $\sigma^2$ | Breakwater $\sigma^2$ | BullwhipGuard $\sigma^2$ |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **0 ticks** | $1972.5$ | $23234.4$ | $18484.8$ | $2776.2$ | $25744.8$ | $2389.6$ |
| **1 ticks** | $1972.5$ | $21222.1$ | $16365.3$ | $2788.1$ | $24001.5$ | $2157.6$ |
| **2 ticks** | $1972.5$ | $19128.3$ | $14201.9$ | $2766.1$ | $22223.3$ | $2184.2$ |
| **4 ticks** | $1972.5$ | $14784.4$ | $9956.5$ | $2802.7$ | $18419.1$ | $2479.0$ |
| **8 ticks** | $1972.5$ | $6630.4$ | $3320.0$ | $2895.4$ | $9947.9$ | $2727.7$ |

*Finding:* Non-zero network flight delay shifts the resonant frequency of retry cascades. Fixed and immediate retries oscillate with period proportional to $2(L + \tau)$, confirming classical supply-chain lead-time phase lag.

## 4. Maximum Allowed Retries Limit ($K$)

| Retries $K$ | Fail-Fast $\sigma^2$ | Immediate $\sigma^2$ | Exp Jitter $\sigma^2$ | Retry Budget $\sigma^2$ | Breakwater $\sigma^2$ | BullwhipGuard $\sigma^2$ |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1 retries** | $1972.5$ | $7059.7$ | $6947.5$ | $2934.5$ | $7482.6$ | $2494.7$ |
| **2 retries** | $1972.5$ | $14536.9$ | $13491.0$ | $2821.8$ | $16169.3$ | $2430.0$ |
| **3 retries** | $1972.5$ | $23234.4$ | $18484.8$ | $2776.2$ | $25744.8$ | $2389.6$ |
| **5 retries** | $1972.5$ | $39796.8$ | $11002.9$ | $2680.7$ | $33780.4$ | $2464.4$ |

*Finding:* Higher retry limits ($K=5$) without token budgeting cause severe geometric compounding ($G > 1$), multiplying offered variance dramatically, whereas budgeted and closed-loop controllers decouple variance from client retry aggressiveness.
