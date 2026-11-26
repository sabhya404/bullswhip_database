"""
run_overload_baselines.py - Multi-Baseline Overload Controller Evaluation for M2.

Evaluates 10 overload control strategies under Stable Overload and Periodic Overload:
    1. fail_fast:           0 retries allowed (Hard timeout drop)
    2. immediate:           Retry at the next tick (1-tick delay)
    3. fixed:               Fixed backoff delay (4 ticks)
    4. exponential_jitter:  Full jitter exponential backoff (Brooker/AWS standard)
    5. retry_budget:        Static cumulative retry-ratio quota (retries <= 10% of fresh so far; not a token bucket)
    6. load_shedding:       Coarse queue threshold early rejection
    7. codel:               Sojourn-time head drop inspired by CoDel (Nichols & Jacobson, CACM '12)
    8. dagor:               Probabilistic admission inspired by DAGOR (SoCC '18); not the published system
    9. breakwater:          Credit AIMD on queue length inspired by Breakwater (OSDI '20); not the published system
   10. bullwhip_guard:      Cumulative retry quota whose ratio is lowered when a 30-tick windowed dispersion ratio rises

Default seeds 101-105 (the seeds behind results_v3/baselines and the baselines table of paper_revised.tex).
"+/-" in the report is the population standard deviation (np.std, ddof = 0) across seeds.
Default output: results/baselines/ (scratch); the paper's copy is written with --out-dir results_v3/baselines.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

# Ensure src/ is on sys.path
_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import ampmetric as am
import m2sim as m2

POLICIES = [
    "fail_fast",
    "immediate",
    "fixed",
    "exponential_jitter",
    "retry_budget",
    "load_shedding",
    "codel",
    "dagor",
    "breakwater",
    "bullwhip_guard",
]

DEFAULT_SEEDS = [101, 102, 103, 104, 105]


def evaluate_policy_workload(
    policy: str,
    workload_kind: str,
    seeds: List[int],
    T: int = 2000,
    lam: float = 150.0,
    cap: int = 100,
) -> Dict[str, Any]:
    runs = []
    for s in seeds:
        wl = m2.Workload(kind=workload_kind, lam=lam, depth=0.4, period=80, rho=0.85)
        retry_cfg = m2.RetryCfg(
            policy=policy,
            max_retries=3,
            timeout_ticks=4,
            fixed_delay=4,
            backoff_base=2,
            backoff_max=16,
            retry_budget_ratio=0.10,
            load_shed_queue_limit=120,
            bw_target_sojourn=1.0,
            dagor_target_sojourn=1.0,
            codel_target_sojourn=1,
            guard_window=30,
            guard_target_rt=1.05,
        )
        server_cfg = m2.ServerCfg(capacity=cap, base_latency=1, queue_limit=None)
        res = m2.simulate_m2(wl, retry_cfg, server_cfg, T=T, seed=s)

        # Discard warmup transient (first 10%)
        warmup = T // 10
        L0_steady = res["L0"][warmup:]
        L1_steady = res["L1"][warmup:]
        L3_steady = res["L3"][warmup:]
        backlog_steady = res["backlog"][warmup:]

        m0, v0 = float(np.mean(L0_steady)), float(np.var(L0_steady))
        m1, v1 = float(np.mean(L1_steady)), float(np.var(L1_steady))
        m3 = float(np.mean(L3_steady))

        f0 = v0 / max(1e-6, m0)
        f1 = v1 / max(1e-6, m1)
        G = m1 / max(1e-6, m0)
        denom = G * f0 + abs(1.0 - G)
        rt = f1 / max(1e-6, denom) if denom > 1e-6 else 1.0

        runs.append({
            "seed": s,
            "mean_L0": m0,
            "mean_L1": m1,
            "var_L1": v1,
            "mean_L3": m3,
            "mean_backlog": float(np.mean(backlog_steady)),
            "success_rate": float(res["success_rate"][0]),
            "mean_attempts": float(res["mean_attempts"][0]),
            "rt": float(rt),
        })

    # Compute aggregates across seeds
    var_L1_vals = [r["var_L1"] for r in runs]
    mean_L1_vals = [r["mean_L1"] for r in runs]
    mean_L3_vals = [r["mean_L3"] for r in runs]
    succ_vals = [r["success_rate"] for r in runs]
    backlog_vals = [r["mean_backlog"] for r in runs]
    rt_vals = [r["rt"] for r in runs]

    return {
        "policy": policy,
        "workload": workload_kind,
        "seeds": seeds,
        "runs": runs,
        "var_L1_mean": float(np.mean(var_L1_vals)),
        "var_L1_std": float(np.std(var_L1_vals)),
        "mean_L1_mean": float(np.mean(mean_L1_vals)),
        "mean_L1_std": float(np.std(mean_L1_vals)),
        "mean_L3_mean": float(np.mean(mean_L3_vals)),
        "mean_L3_std": float(np.std(mean_L3_vals)),
        "success_rate_mean": float(np.mean(succ_vals)),
        "success_rate_std": float(np.std(succ_vals)),
        "backlog_mean": float(np.mean(backlog_vals)),
        "backlog_std": float(np.std(backlog_vals)),
        "rt_mean": float(np.mean(rt_vals)),
        "rt_std": float(np.std(rt_vals)),
    }


def main():
    parser = argparse.ArgumentParser(description="Evaluate overload control baselines for M2.")
    parser.add_argument("--seeds", nargs="+", type=int, default=DEFAULT_SEEDS)
    parser.add_argument("--quick", action="store_true")
    root_dir = Path(__file__).resolve().parent.parent
    parser.add_argument("--out-dir", type=str, default=str(root_dir / "results" / "baselines"))
    args = parser.parse_args()

    T = 600 if args.quick else 2000
    seeds = args.seeds[:2] if args.quick else args.seeds

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 78)
    print(" EVALUATING OVERLOAD CONTROL BASELINES (Breakwater, DAGOR, CoDel, BullwhipGuard)")
    print(f" Seeds: {seeds} | T: {T} ticks | Load: 150 req/s | Cap: 100 req/s")
    print("=" * 78)

    all_results = {}
    for wl_kind in ["stable", "periodic"]:
        all_results[wl_kind] = {}
        print(f"\n>>> Workload: {wl_kind.upper()} OVERLOAD")
        for pol in POLICIES:
            res = evaluate_policy_workload(pol, wl_kind, seeds, T=T)
            all_results[wl_kind][pol] = res
            print(
                f"  {pol:20s} | Var(L1): {res['var_L1_mean']:10.1f} +/- {res['var_L1_std']:6.1f} | "
                f"Offered: {res['mean_L1_mean']:6.1f} | Success: {res['success_rate_mean']*100:5.1f}% | "
                f"Backlog: {res['backlog_mean']:6.1f} | R~: {res['rt_mean']:5.2f}"
            )

    # Save JSON
    json_path = out_dir / "overload_baselines.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2)
    print(f"\n[OK] Saved raw baseline results: {json_path}")

    # Generate Markdown Report
    md_path = out_dir / "overload_baselines.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Overload Control Baselines: Comprehensive Comparative Evaluation\n\n")
        f.write(f"**Seeds:** {seeds} | **Duration:** {T} ticks (first 10% discarded) | **Capacity:** 100 req/tick | **Arrival Rate:** 150 req/tick\n\n")
        f.write("Values are means over seeds; +/- is the population standard deviation across seeds (np.std, ddof = 0). "
                "Success rate = logical requests completed before their client timeout / fresh requests. "
                "Mean backlog = mean server-queue length (includes timed-out attempts that are still queued).\n\n")

        for wl_kind in ["stable", "periodic"]:
            f.write(f"## {wl_kind.capitalize()} Overload Regime\n\n")
            f.write("| Policy | Control Paradigm | Offered Var $\\sigma_{L1}^2$ | Offered Mean $\\mu_{L1}$ | Throughput $\\mu_{L3}$ | Success Rate | Mean Backlog | Dispersion $\\tilde{R}$ |\n")
            f.write("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |\n")

            ff_var = all_results[wl_kind]["fail_fast"]["var_L1_mean"]
            paradigms = {
                "fail_fast": "No retries (Lower baseline)",
                "immediate": "Uncoordinated 0-delay storm",
                "fixed": "Static lock-step backoff (4 ticks)",
                "exponential_jitter": "Randomized exponential backoff (AWS)",
                "retry_budget": "Cumulative retry-ratio quota (10% of fresh)",
                "load_shedding": "Static queue threshold cutoff",
                "codel": "Sojourn-time head drop (CoDel-inspired)",
                "dagor": "Probabilistic admission (DAGOR-inspired)",
                "breakwater": "Credit AIMD on queue length (Breakwater-inspired)",
                "bullwhip_guard": "Dispersion-adjusted cumulative retry quota (this work)",
            }

            for pol in POLICIES:
                r = all_results[wl_kind][pol]
                par = paradigms.get(pol, "Baseline")
                f.write(
                    f"| {pol} | {par} | "
                    f"${r['var_L1_mean']:.1f} \\pm {r['var_L1_std']:.1f}$ | "
                    f"${r['mean_L1_mean']:.1f}$ | "
                    f"${r['mean_L3_mean']:.1f}$ | "
                    f"${r['success_rate_mean']*100:.1f}\\%$ | "
                    f"${r['backlog_mean']:.1f}$ | "
                    f"${r['rt_mean']:.2f}$ |\n"
                )
            f.write("\n")

    print(f"[OK] Saved formatted baseline markdown report: {md_path}")


if __name__ == "__main__":
    main()
