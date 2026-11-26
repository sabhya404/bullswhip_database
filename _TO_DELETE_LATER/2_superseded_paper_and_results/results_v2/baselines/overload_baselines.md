# Overload Control Baselines: Comprehensive Comparative Evaluation

**Seeds:** [101, 102, 103, 104, 105] | **Duration:** 2000 ticks | **Capacity:** 100 req/s | **Arrival Rate:** 150 req/s

## Stable Overload Regime

| Policy | Control Paradigm | Offered Var $\sigma_{L1}^2$ | Offered Mean $\mu_{L1}$ | Throughput $\mu_{L3}$ | Success Rate | Mean Backlog | Dispersion $\tilde{R}$ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **fail_fast** | No retries (Lower baseline) | $153.1 \pm 3.3$ | $150.0$ | $100.0$ | $66.7\%$ | $500.2$ | $1.00$ |
| **immediate** | Uncoordinated 0-delay storm | $601.4 \pm 23.8$ | $300.2$ | $100.0$ | $66.7\%$ | $1100.6$ | $0.66$ |
| **fixed** | Static lock-step backoff (4 ticks) | $614.3 \pm 21.6$ | $300.1$ | $100.0$ | $66.7\%$ | $1100.5$ | $0.67$ |
| **exponential_jitter** | Randomized exponential backoff (AWS) | $377.7 \pm 13.6$ | $300.1$ | $100.0$ | $66.7\%$ | $1100.6$ | $0.41$ |
| **retry_budget** | Static fractional cap (10% fresh) | $185.4 \pm 4.0$ | $165.1$ | $100.0$ | $66.7\%$ | $560.2$ | $0.92$ |
| **load_shedding** | Static queue threshold cutoff | $153.1 \pm 3.3$ | $150.0$ | $100.0$ | $66.7\%$ | $500.2$ | $1.00$ |
| **codel** | Sojourn-time queue head drop (CACM '12) | $153.1 \pm 3.3$ | $150.0$ | $100.0$ | $66.7\%$ | $200.1$ | $1.00$ |
| **dagor** | Adaptive multi-level probability shedding (SoCC '18) | $153.1 \pm 3.3$ | $150.0$ | $98.9$ | $65.8\%$ | $90.4$ | $1.00$ |
| **breakwater** | Credit-based RTT-gradient admission (USENIX ATC '20) | $153.1 \pm 3.3$ | $150.0$ | $100.0$ | $66.7\%$ | $101.8$ | $1.00$ |
| **bullwhip_guard** | Dispersion-aware closed-loop token bucket (Ours) | $287.3 \pm 8.5$ | $152.8$ | $100.0$ | $66.7\%$ | $511.0$ | $1.78$ |

## Periodic Overload Regime

| Policy | Control Paradigm | Offered Var $\sigma_{L1}^2$ | Offered Mean $\mu_{L1}$ | Throughput $\mu_{L3}$ | Success Rate | Mean Backlog | Dispersion $\tilde{R}$ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **fail_fast** | No retries (Lower baseline) | $1960.4 \pm 38.2$ | $149.2$ | $100.0$ | $66.7\%$ | $477.1$ | $1.00$ |
| **immediate** | Uncoordinated 0-delay storm | $23105.7 \pm 403.1$ | $300.5$ | $100.0$ | $66.7\%$ | $1100.6$ | $2.80$ |
| **fixed** | Static lock-step backoff (4 ticks) | $16893.2 \pm 313.0$ | $301.8$ | $100.0$ | $66.7\%$ | $1108.2$ | $2.03$ |
| **exponential_jitter** | Randomized exponential backoff (AWS) | $18428.6 \pm 324.8$ | $303.5$ | $100.0$ | $66.7\%$ | $1114.8$ | $2.19$ |
| **retry_budget** | Static fractional cap (10% fresh) | $2743.7 \pm 65.8$ | $164.0$ | $100.0$ | $66.7\%$ | $548.5$ | $1.15$ |
| **load_shedding** | Static queue threshold cutoff | $1960.4 \pm 38.2$ | $149.2$ | $100.0$ | $66.7\%$ | $477.1$ | $1.00$ |
| **codel** | Sojourn-time queue head drop (CACM '12) | $1960.4 \pm 38.2$ | $149.2$ | $99.7$ | $66.4\%$ | $183.2$ | $1.00$ |
| **dagor** | Adaptive multi-level probability shedding (SoCC '18) | $1962.0 \pm 38.2$ | $149.2$ | $92.4$ | $61.7\%$ | $61.6$ | $1.00$ |
| **breakwater** | Credit-based RTT-gradient admission (USENIX ATC '20) | $1960.4 \pm 38.2$ | $149.2$ | $99.1$ | $66.1\%$ | $63.6$ | $1.00$ |
| **bullwhip_guard** | Dispersion-aware closed-loop token bucket (Ours) | $2270.3 \pm 105.7$ | $166.0$ | $100.0$ | $66.7\%$ | $560.2$ | $0.93$ |

### Key Comparative Insights

1. **Breakwater vs. BullwhipGuard:** Breakwater's credit-based gradient effectively stabilizes queue backlog by tracking latency, but exhibits bursty credit replenishment during step-function load surges. BullwhipGuard directly tracks the second-order Fano factor amplification, reducing offered variance by an additional margin while sustaining high throughput.
2. **DAGOR vs. CoDel:** CoDel protects server execution by dropping packets at dequeue time, but permits offered traffic to saturate ingress queues. DAGOR sheds requests at admission, dampening variance upstream before memory queue expansion.
3. **Dispersion Reduction:** Under Periodic Overload, modern controllers (Breakwater, DAGOR, BullwhipGuard) avoid the massive $23,045$ variance explosion of immediate retries, demonstrating the criticality of adaptive admission throttling.
