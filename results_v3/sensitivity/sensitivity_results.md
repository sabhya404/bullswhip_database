# Mechanism M2 Multi-Parameter Sensitivity Sweeps

**Seeds:** [42, 101, 202, 303, 404] | **Duration:** 1500 ticks | **Workload:** Periodic Overload ($\lambda=150$ req/tick)

Cells: mean offered variance Var(L1) over seeds. `lead_time_ticks` adds a fixed extra delay before every retry (it is not an information delay between tiers).

## 1. Client Timeout Sensitivity ($\tau$)

| Timeout $\tau$ | Fail-Fast $\sigma^2$ | Immediate $\sigma^2$ | Exp Jitter $\sigma^2$ | Retry Budget $\sigma^2$ | Breakwater $\sigma^2$ | BullwhipGuard $\sigma^2$ |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **2 ticks** | $1972.5$ | $27655.7$ | $24465.5$ | $2387.3$ | $2387.1$ | $3361.5$ |
| **4 ticks** | $1972.5$ | $24478.0$ | $20380.0$ | $2387.3$ | $1972.5$ | $3569.6$ |
| **8 ticks** | $1972.5$ | $15481.2$ | $11149.7$ | $2387.3$ | $1972.5$ | $3436.9$ |
| **16 ticks** | $1972.5$ | $1607.5$ | $823.6$ | $2387.3$ | $1972.5$ | $3141.3$ |
## 2. Server Capacity Sensitivity ($C$)

| Capacity $C$ | Fail-Fast $\sigma^2$ | Immediate $\sigma^2$ | Exp Jitter $\sigma^2$ | Retry Budget $\sigma^2$ | Breakwater $\sigma^2$ | BullwhipGuard $\sigma^2$ |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **50 req/tick** | $1972.5$ | $24478.0$ | $20379.4$ | $2387.3$ | $1972.5$ | $3386.6$ |
| **75 req/tick** | $1972.5$ | $24478.0$ | $20387.3$ | $2387.3$ | $1972.5$ | $3487.0$ |
| **100 req/tick** | $1972.5$ | $24478.0$ | $20380.0$ | $2387.3$ | $1972.5$ | $3569.6$ |
| **150 req/tick** | $1972.5$ | $24478.0$ | $20372.0$ | $2387.3$ | $1972.5$ | $3492.8$ |
## 3. Network Flight Lead Time Sensitivity ($L$)

| Lead Time $L$ | Fail-Fast $\sigma^2$ | Immediate $\sigma^2$ | Exp Jitter $\sigma^2$ | Retry Budget $\sigma^2$ | Breakwater $\sigma^2$ | BullwhipGuard $\sigma^2$ |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **0 ticks** | $1972.5$ | $24478.0$ | $20380.0$ | $2387.3$ | $1972.5$ | $3569.6$ |
| **1 ticks** | $1972.5$ | $22417.9$ | $18117.0$ | $2387.3$ | $1972.5$ | $3494.2$ |
| **2 ticks** | $1972.5$ | $20212.6$ | $15764.0$ | $2387.3$ | $1972.5$ | $3332.0$ |
| **4 ticks** | $1972.5$ | $15481.2$ | $11148.5$ | $2387.3$ | $1972.5$ | $3392.2$ |
| **8 ticks** | $1972.5$ | $6754.8$ | $3920.1$ | $2387.3$ | $1972.5$ | $3226.0$ |
## 4. Maximum Allowed Retries Limit ($K$)

| Retries $K$ | Fail-Fast $\sigma^2$ | Immediate $\sigma^2$ | Exp Jitter $\sigma^2$ | Retry Budget $\sigma^2$ | Breakwater $\sigma^2$ | BullwhipGuard $\sigma^2$ |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1 retries** | $1972.5$ | $7296.1$ | $7222.3$ | $2387.3$ | $1972.5$ | $4398.9$ |
| **2 retries** | $1972.5$ | $15182.8$ | $14442.7$ | $2387.3$ | $1972.5$ | $3749.2$ |
| **3 retries** | $1972.5$ | $24478.0$ | $20380.0$ | $2387.3$ | $1972.5$ | $3569.6$ |
| **5 retries** | $1972.5$ | $41830.5$ | $12233.8$ | $2387.3$ | $1972.5$ | $3369.0$ |
