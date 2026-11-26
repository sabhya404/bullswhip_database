# Overload Control Baselines: Comprehensive Comparative Evaluation

**Seeds:** [101, 102, 103, 104, 105] | **Duration:** 2000 ticks (first 10% discarded) | **Capacity:** 100 req/tick | **Arrival Rate:** 150 req/tick

Values are means over seeds; +/- is the population standard deviation across seeds (np.std, ddof = 0). Success rate = logical requests completed before their client timeout / fresh requests. Mean backlog = mean server-queue length (includes timed-out attempts that are still queued).

## Stable Overload Regime

| Policy | Control Paradigm | Offered Var $\sigma_{L1}^2$ | Offered Mean $\mu_{L1}$ | Throughput $\mu_{L3}$ | Success Rate | Mean Backlog | Dispersion $\tilde{R}$ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| fail_fast | No retries (Lower baseline) | $153.1 \pm 3.3$ | $150.0$ | $0.0$ | $0.3\%$ | $54881.4$ | $1.00$ |
| immediate | Uncoordinated 0-delay storm | $601.4 \pm 23.8$ | $600.2$ | $0.0$ | $0.3\%$ | $542078.4$ | $0.14$ |
| fixed | Static lock-step backoff (4 ticks) | $614.3 \pm 21.6$ | $600.1$ | $0.0$ | $0.3\%$ | $539377.9$ | $0.14$ |
| exponential_jitter | Randomized exponential backoff (AWS) | $610.2 \pm 15.9$ | $600.1$ | $0.0$ | $0.3\%$ | $540877.9$ | $0.14$ |
| retry_budget | Cumulative retry-ratio quota (10% of fresh) | $185.4 \pm 4.0$ | $165.1$ | $0.0$ | $0.3\%$ | $71374.1$ | $0.92$ |
| load_shedding | Static queue threshold cutoff | $153.1 \pm 3.3$ | $150.0$ | $0.0$ | $0.3\%$ | $54881.4$ | $1.00$ |
| codel | Sojourn-time head drop (CoDel-inspired) | $153.1 \pm 3.3$ | $150.0$ | $100.0$ | $66.7\%$ | $200.1$ | $1.00$ |
| dagor | Probabilistic admission (DAGOR-inspired) | $153.1 \pm 3.3$ | $150.0$ | $98.9$ | $65.8\%$ | $90.2$ | $1.00$ |
| breakwater | Credit AIMD on queue length (Breakwater-inspired) | $153.1 \pm 3.3$ | $150.0$ | $100.0$ | $66.7\%$ | $101.8$ | $1.00$ |
| bullwhip_guard | Dispersion-adjusted cumulative retry quota (this work) | $865.2 \pm 18.0$ | $154.9$ | $0.0$ | $0.3\%$ | $61111.2$ | $5.15$ |

## Periodic Overload Regime

| Policy | Control Paradigm | Offered Var $\sigma_{L1}^2$ | Offered Mean $\mu_{L1}$ | Throughput $\mu_{L3}$ | Success Rate | Mean Backlog | Dispersion $\tilde{R}$ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| fail_fast | No retries (Lower baseline) | $1960.4 \pm 38.2$ | $149.2$ | $0.0$ | $0.3\%$ | $55636.6$ | $1.00$ |
| immediate | Uncoordinated 0-delay storm | $24362.1 \pm 479.4$ | $597.7$ | $0.0$ | $0.3\%$ | $545476.7$ | $0.73$ |
| fixed | Static lock-step backoff (4 ticks) | $17730.4 \pm 378.0$ | $598.7$ | $0.0$ | $0.3\%$ | $542781.3$ | $0.53$ |
| exponential_jitter | Randomized exponential backoff (AWS) | $20263.7 \pm 389.1$ | $598.1$ | $0.0$ | $0.3\%$ | $544278.4$ | $0.61$ |
| retry_budget | Cumulative retry-ratio quota (10% of fresh) | $2372.2 \pm 46.1$ | $164.1$ | $0.0$ | $0.3\%$ | $72204.8$ | $0.99$ |
| load_shedding | Static queue threshold cutoff | $1960.4 \pm 38.2$ | $149.2$ | $0.0$ | $0.3\%$ | $55636.6$ | $1.00$ |
| codel | Sojourn-time head drop (CoDel-inspired) | $1960.4 \pm 38.2$ | $149.2$ | $99.7$ | $66.4\%$ | $183.2$ | $1.00$ |
| dagor | Probabilistic admission (DAGOR-inspired) | $1964.2 \pm 38.4$ | $149.2$ | $92.1$ | $61.2\%$ | $61.2$ | $1.00$ |
| breakwater | Credit AIMD on queue length (Breakwater-inspired) | $1960.4 \pm 38.2$ | $149.2$ | $99.1$ | $66.1\%$ | $63.6$ | $1.00$ |
| bullwhip_guard | Dispersion-adjusted cumulative retry quota (this work) | $3402.0 \pm 84.4$ | $161.3$ | $0.0$ | $0.3\%$ | $70114.2$ | $1.48$ |

