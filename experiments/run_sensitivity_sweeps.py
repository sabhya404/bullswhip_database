"""
run_sensitivity_sweeps.py - Comprehensive Multi-Parameter Sensitivity Sweeps for M2.

Sweeps:
    1. Client Timeout Sensitivity:   tau in [2, 4, 8, 16] ticks
    2. Server Capacity Sensitivity:  C in [50, 75, 100, 150] req/tick
    3. Network Lead Time:            L in [0, 1, 2, 4, 8] ticks
    4. Maximum Retry Attempts:       K in [1, 2, 3, 5] attempts

Evaluates key policies:
    - fail_fast
    - immediate
    - exponential_jitter
    - retry_budget
    - breakwater
    - bullwhip_guard

Outputs (default results/sensitivity/, scratch; the paper's copy is written with --out-dir results_v3/sensitivity):
    - sensitivity_results.json
    - sensitivity_results.md
"""
from __future__ import annotations

import argparse
import json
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

SWEEP_POLICIES = [
    "fail_fast",
    "immediate",
    "exponential_jitter",
    "retry_budget",
    "breakwater",
    "bullwhip_guard",
]

DEFAULT_SEEDS = [42, 101, 202, 303, 404]


def run_sweep_point(
    policy: str,
    wl_kind: str,
    lam: float,
    cap: int,
    tau: int,
    L: int,
    K: int,
    seeds: List[int],
    T: int = 1500,
) -> Dict[str, float]:
    var_L1_list = []
    mean_L1_list = []
    succ_list = []
    backlog_list = []

    for s in seeds:
        wl = m2.Workload(kind=wl_kind, lam=lam, depth=0.4, period=80, rho=0.85)
        retry_cfg = m2.RetryCfg(
            policy=policy,
            max_retries=K,
            timeout_ticks=tau,
            fixed_delay=4,
            backoff_base=2,
            backoff_max=16,
            retry_budget_ratio=0.10,
            lead_time_ticks=L,
            bw_target_sojourn=1.0,
            guard_window=30,
            guard_target_rt=1.05,
        )
        server_cfg = m2.ServerCfg(capacity=cap, base_latency=1, queue_limit=None)
        res = m2.simulate_m2(wl, retry_cfg, server_cfg, T=T, seed=s)

        warmup = T // 10
        L1_steady = res["L1"][warmup:]
        backlog_steady = res["backlog"][warmup:]

        var_L1_list.append(float(np.var(L1_steady)))
        mean_L1_list.append(float(np.mean(L1_steady)))
        succ_list.append(float(res["success_rate"][0]))
        backlog_list.append(float(np.mean(backlog_steady)))

    return {
        "var_L1_mean": float(np.mean(var_L1_list)),
        "var_L1_std": float(np.std(var_L1_list)),
        "mean_L1": float(np.mean(mean_L1_list)),
        "success_rate": float(np.mean(succ_list)),
        "mean_backlog": float(np.mean(backlog_list)),
    }


def main():
    parser = argparse.ArgumentParser(description="Run sensitivity sweeps for M2.")
    parser.add_argument("--seeds", nargs="+", type=int, default=DEFAULT_SEEDS)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--out-dir", type=str, default=str(Path(__file__).resolve().parent.parent / "results" / "sensitivity"))
    args = parser.parse_args()

    T = 600 if args.quick else 1500
    seeds = args.seeds[:2] if args.quick else args.seeds

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 78)
    print(" EXECUTING PARAMETER SENSITIVITY SWEEPS")
    print(f" Seeds: {seeds} | T: {T} ticks")
    print("=" * 78)

    results = {}

    # 1. Timeout Sweep (tau in [2, 4, 8, 16], lam=150, cap=100, L=0, K=3)
    print("\n--> 1. Timeout Sensitivity Sweep (tau in [2, 4, 8, 16])...")
    timeout_res = {}
    for tau in [2, 4, 8, 16]:
        timeout_res[str(tau)] = {}
        for pol in SWEEP_POLICIES:
            pt = run_sweep_point(pol, "periodic", lam=150.0, cap=100, tau=tau, L=0, K=3, seeds=seeds, T=T)
            timeout_res[str(tau)][pol] = pt
            print(f"  tau={tau:2d} | {pol:20s} | Var(L1): {pt['var_L1_mean']:10.1f} | Backlog: {pt['mean_backlog']:6.1f}")
    results["timeout_sweep"] = timeout_res

    # 2. Capacity Sweep (C in [50, 75, 100, 150], lam=150, tau=4, L=0, K=3)
    print("\n--> 2. Server Capacity Sweep (C in [50, 75, 100, 150])...")
    cap_res = {}
    for cap in [50, 75, 100, 150]:
        cap_res[str(cap)] = {}
        for pol in SWEEP_POLICIES:
            pt = run_sweep_point(pol, "periodic", lam=150.0, cap=cap, tau=4, L=0, K=3, seeds=seeds, T=T)
            cap_res[str(cap)][pol] = pt
            print(f"  C={cap:3d} | {pol:20s} | Var(L1): {pt['var_L1_mean']:10.1f} | Backlog: {pt['mean_backlog']:6.1f}")
    results["capacity_sweep"] = cap_res

    # 3. Lead Time Sweep (L in [0, 1, 2, 4, 8], lam=150, cap=100, tau=4, K=3)
    print("\n--> 3. Network Flight Lead Time Sweep (L in [0, 1, 2, 4, 8])...")
    lead_res = {}
    for L in [0, 1, 2, 4, 8]:
        lead_res[str(L)] = {}
        for pol in SWEEP_POLICIES:
            pt = run_sweep_point(pol, "periodic", lam=150.0, cap=100, tau=4, L=L, K=3, seeds=seeds, T=T)
            lead_res[str(L)][pol] = pt
            print(f"  L={L:2d} | {pol:20s} | Var(L1): {pt['var_L1_mean']:10.1f} | Backlog: {pt['mean_backlog']:6.1f}")
    results["lead_time_sweep"] = lead_res

    # 4. Max Retries Sweep (K in [1, 2, 3, 5], lam=150, cap=100, tau=4, L=0)
    print("\n--> 4. Max Retries Limit Sweep (K in [1, 2, 3, 5])...")
    retries_res = {}
    for K in [1, 2, 3, 5]:
        retries_res[str(K)] = {}
        for pol in SWEEP_POLICIES:
            pt = run_sweep_point(pol, "periodic", lam=150.0, cap=100, tau=4, L=0, K=K, seeds=seeds, T=T)
            retries_res[str(K)][pol] = pt
            print(f"  K={K:2d} | {pol:20s} | Var(L1): {pt['var_L1_mean']:10.1f} | Backlog: {pt['mean_backlog']:6.1f}")
    results["retries_sweep"] = retries_res

    # Save JSON
    json_path = out_dir / "sensitivity_results.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\n[OK] Saved raw sensitivity results: {json_path}")

    # Generate Markdown Report
    md_path = out_dir / "sensitivity_results.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Mechanism M2 Multi-Parameter Sensitivity Sweeps\n\n")
        f.write(f"**Seeds:** {seeds} | **Duration:** {T} ticks | **Workload:** Periodic Overload ($\\lambda=150$ req/tick)\n\n")
        f.write("Cells: mean offered variance Var(L1) over seeds. `lead_time_ticks` adds a fixed extra delay before every retry (it is not an information delay between tiers).\n\n")

        # Table 1: Timeout Sensitivity
        f.write("## 1. Client Timeout Sensitivity ($\\tau$)\n\n")
        f.write("| Timeout $\\tau$ | Fail-Fast $\\sigma^2$ | Immediate $\\sigma^2$ | Exp Jitter $\\sigma^2$ | Retry Budget $\\sigma^2$ | Breakwater $\\sigma^2$ | BullwhipGuard $\\sigma^2$ |\n")
        f.write("| :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n")
        for tau in [2, 4, 8, 16]:
            row = timeout_res[str(tau)]
            f.write(
                f"| **{tau} ticks** | "
                f"${row['fail_fast']['var_L1_mean']:.1f}$ | "
                f"${row['immediate']['var_L1_mean']:.1f}$ | "
                f"${row['exponential_jitter']['var_L1_mean']:.1f}$ | "
                f"${row['retry_budget']['var_L1_mean']:.1f}$ | "
                f"${row['breakwater']['var_L1_mean']:.1f}$ | "
                f"${row['bullwhip_guard']['var_L1_mean']:.1f}$ |\n"
            )

        # Table 2: Capacity Sensitivity
        f.write("## 2. Server Capacity Sensitivity ($C$)\n\n")
        f.write("| Capacity $C$ | Fail-Fast $\\sigma^2$ | Immediate $\\sigma^2$ | Exp Jitter $\\sigma^2$ | Retry Budget $\\sigma^2$ | Breakwater $\\sigma^2$ | BullwhipGuard $\\sigma^2$ |\n")
        f.write("| :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n")
        for cap in [50, 75, 100, 150]:
            row = cap_res[str(cap)]
            f.write(
                f"| **{cap} req/tick** | "
                f"${row['fail_fast']['var_L1_mean']:.1f}$ | "
                f"${row['immediate']['var_L1_mean']:.1f}$ | "
                f"${row['exponential_jitter']['var_L1_mean']:.1f}$ | "
                f"${row['retry_budget']['var_L1_mean']:.1f}$ | "
                f"${row['breakwater']['var_L1_mean']:.1f}$ | "
                f"${row['bullwhip_guard']['var_L1_mean']:.1f}$ |\n"
            )

        # Table 3: Lead Time Sensitivity
        f.write("## 3. Network Flight Lead Time Sensitivity ($L$)\n\n")
        f.write("| Lead Time $L$ | Fail-Fast $\\sigma^2$ | Immediate $\\sigma^2$ | Exp Jitter $\\sigma^2$ | Retry Budget $\\sigma^2$ | Breakwater $\\sigma^2$ | BullwhipGuard $\\sigma^2$ |\n")
        f.write("| :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n")
        for L in [0, 1, 2, 4, 8]:
            row = lead_res[str(L)]
            f.write(
                f"| **{L} ticks** | "
                f"${row['fail_fast']['var_L1_mean']:.1f}$ | "
                f"${row['immediate']['var_L1_mean']:.1f}$ | "
                f"${row['exponential_jitter']['var_L1_mean']:.1f}$ | "
                f"${row['retry_budget']['var_L1_mean']:.1f}$ | "
                f"${row['breakwater']['var_L1_mean']:.1f}$ | "
                f"${row['bullwhip_guard']['var_L1_mean']:.1f}$ |\n"
            )

        # Table 4: Max Retries Sensitivity
        f.write("## 4. Maximum Allowed Retries Limit ($K$)\n\n")
        f.write("| Retries $K$ | Fail-Fast $\\sigma^2$ | Immediate $\\sigma^2$ | Exp Jitter $\\sigma^2$ | Retry Budget $\\sigma^2$ | Breakwater $\\sigma^2$ | BullwhipGuard $\\sigma^2$ |\n")
        f.write("| :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n")
        for K in [1, 2, 3, 5]:
            row = retries_res[str(K)]
            f.write(
                f"| **{K} retries** | "
                f"${row['fail_fast']['var_L1_mean']:.1f}$ | "
                f"${row['immediate']['var_L1_mean']:.1f}$ | "
                f"${row['exponential_jitter']['var_L1_mean']:.1f}$ | "
                f"${row['retry_budget']['var_L1_mean']:.1f}$ | "
                f"${row['breakwater']['var_L1_mean']:.1f}$ | "
                f"${row['bullwhip_guard']['var_L1_mean']:.1f}$ |\n"
            )

    print(f"[OK] Saved formatted sensitivity markdown report: {md_path}")


if __name__ == "__main__":
    main()
