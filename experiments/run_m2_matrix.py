"""
run_m2_matrix.py - Simulation Experiment Matrix for Mechanism M2
(Retry Cascades, Rationing Games, and Metastable Overload).

Evaluates 5 retry policies across 3 workloads (Stable, Periodic, Random)
under 3 load regimes (Normal, Threshold, Severe Overload).

Policies:
    1. fail_fast:           0 retries allowed (Drop immediately on timeout).
    2. immediate:           Immediate retry with 0 delay (Aggressive retry storm).
    3. fixed:               Fixed backoff delay (4 ticks).
    4. exponential_jitter:  Exponential backoff with full jitter (Brooker / AWS standard).
    5. retry_budget:        Cumulative retry-ratio quota capping retries <= 10% of fresh traffic.

Outputs:
    - results/simulation/m2_results.md
    - results/simulation/m2_results.json
    - results/figures/m2_curves.png
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# Ensure src/ is on sys.path
_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import ampmetric as am
import m2sim as m2

POLICIES = ["fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget"]
WORKLOADS = ["stable", "periodic", "random"]
LOAD_REGIMES = {
    "normal": {"lam": 60.0, "cap": 100, "desc": "Normal Load (60 req/s, Cap 100)"},
    "threshold": {"lam": 100.0, "cap": 100, "desc": "Threshold Load (100 req/s, Cap 100)"},
    "overload": {"lam": 150.0, "cap": 100, "desc": "Severe Overload (150 req/s, Cap 100)"},
}
WINDOWS = (1, 2, 4, 8, 16)


def run_cell(
    policy: str,
    workload_kind: str,
    regime_name: str,
    lam: float,
    cap: int,
    T: int,
    seed: int,
) -> Dict[str, Any]:
    wl = m2.Workload(kind=workload_kind, lam=lam, depth=0.4, period=80, rho=0.85)
    retry_cfg = m2.RetryCfg(
        policy=policy,
        max_retries=3,
        timeout_ticks=4,
        fixed_delay=4,
        backoff_base=2,
        backoff_max=16,
        retry_budget_ratio=0.10,
    )
    server_cfg = m2.ServerCfg(capacity=cap, base_latency=1, queue_limit=None)

    res = m2.simulate_m2(wl, retry_cfg, server_cfg, T=T, seed=seed)

    # Discard warmup transient (first 10% of ticks)
    warmup = T // 10
    L0_steady = res["L0"][warmup:]
    L1_steady = res["L1"][warmup:]
    backlog_steady = res["backlog"][warmup:]

    mean_L0 = float(np.mean(L0_steady))
    mean_L1 = float(np.mean(L1_steady))
    var_L1 = float(np.var(L1_steady))
    mean_gain = mean_L1 / max(1e-6, mean_L0)

    # Compute dispersion ratio R~ across ladder windows
    rt_curve = {}
    for d in WINDOWS:
        w0 = am.window_counts(L0_steady, d)
        w1 = am.window_counts(L1_steady, d)
        m0, v0 = np.mean(w0), np.var(w0)
        m1, v1 = np.mean(w1), np.var(w1)
        f_up = v0 / max(1e-6, m0)
        f_dn = v1 / max(1e-6, m1)
        G = m1 / max(1e-6, m0)
        # R~ = F_dn / (G * F_up + |1 - G|): the same compound (Wald) null as ampmetric, the
        # baselines driver and BullwhipGuard. The former (1 - G) term went negative for retries
        # (G > 1) and silently fell back to R~ = 1.
        denom = G * f_up + abs(1.0 - G)
        rt = f_dn / max(1e-6, denom) if denom > 1e-6 else 1.0
        rt_curve[str(d)] = float(rt)

    peak_rt = max(rt_curve.values())
    peak_delta = int([k for k, v in rt_curve.items() if v == peak_rt][0])

    return {
        "policy": policy,
        "workload": workload_kind,
        "regime": regime_name,
        "seed": seed,
        "mean_L0": mean_L0,
        "mean_L1": mean_L1,
        "mean_gain": mean_gain,
        "var_L1": var_L1,
        "rt_curve": rt_curve,
        "peak_rt": peak_rt,
        "peak_delta": peak_delta,
        "max_backlog": int(np.max(backlog_steady)),
        "mean_backlog": float(np.mean(backlog_steady)),
        "success_rate": float(res["success_rate"][0]),
        "total_timeouts": int(np.sum(res["timeouts"])),
        "total_retries": int(np.sum(res["retries"])),
        "backlog_sample": [int(x) for x in res["backlog"][:500]],
    }


def plot_m2(results: List[Dict[str, Any]], output_path: Path):
    fig, axes = plt.subplots(2, 2, figsize=(15, 11))
    
    # 1. Top-Left: Offered Amplification (G = L1 / L0) under Severe Overload (Stable Workload)
    ax1 = axes[0, 0]
    overload_res = [r for r in results if r["regime"] == "overload" and r["workload"] == "stable"]
    pols = POLICIES
    means_g = []
    stds_g = []
    for p in pols:
        subset = [r["mean_gain"] for r in overload_res if r["policy"] == p]
        means_g.append(np.mean(subset))
        stds_g.append(np.std(subset))
    
    colors = ["#7f7f7f", "#d62728", "#ff7f0e", "#1f77b4", "#2ca02c"]
    bars = ax1.bar(pols, means_g, yerr=stds_g, capsize=5, color=colors, alpha=0.85, edgecolor="black")
    ax1.axhline(1.0, color="black", linestyle="--", alpha=0.7, label="Baseline (G = 1.0)")
    ax1.set_title("A. Offered Load Amplification $G = L_1 / L_0$\n(Severe Overload: 150 req/s vs Cap 100)", fontsize=11, fontweight="bold")
    ax1.set_ylabel("Mean Offered Multiplier ($G$)", fontsize=10)
    ax1.set_xticks(range(len(pols)))
    ax1.set_xticklabels(["Fail-Fast\n(No Retry)", "Immediate\n(Storm)", "Fixed\nBackoff", "Exponential\nFull Jitter", "Retry\nBudget (10%)"][:len(pols)], rotation=15)
    for bar in bars:
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2.0, h + 0.05, f"{h:.2f}x", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax1.legend()
    ax1.grid(axis="y", linestyle=":", alpha=0.6)

    # 2. Top-Right: Peak Dispersion Ratio R~ across Load Regimes
    ax2 = axes[0, 1]
    regimes = ["normal", "threshold", "overload"]
    x = np.arange(len(regimes))
    width = 0.15
    for i, p in enumerate(pols):
        y_vals = []
        for reg in regimes:
            subset = [r["peak_rt"] for r in results if r["policy"] == p and r["regime"] == reg and r["workload"] == "stable"]
            y_vals.append(np.mean(subset))
        ax2.bar(x + (i - 2) * width, y_vals, width, label=p, color=colors[i], alpha=0.85, edgecolor="black")
    
    ax2.set_xticks(x)
    ax2.set_xticklabels(["Normal\n(60 req/s)", "Threshold\n(100 req/s)", "Severe Overload\n(150 req/s)"])
    ax2.axhline(1.0, color="black", linestyle="--", alpha=0.7)
    ax2.set_title("B. Peak Dispersion Ratio $\\tilde{R}$ across Load Regimes\n(Stable Workload)", fontsize=11, fontweight="bold")
    ax2.set_ylabel("Peak Dispersion Ratio $\\tilde{R}$", fontsize=10)
    ax2.legend(fontsize=8)
    ax2.grid(axis="y", linestyle=":", alpha=0.6)

    # 3. Bottom-Left: Success Rate vs Max Backlog under Overload
    ax3 = axes[1, 0]
    for i, p in enumerate(pols):
        subset = [r for r in results if r["policy"] == p and r["regime"] == "overload"]
        avg_succ = np.mean([r["success_rate"] * 100 for r in subset])
        avg_backlog = np.mean([r["max_backlog"] for r in subset])
        ax3.scatter(avg_backlog, avg_succ, color=colors[i], s=160, edgecolor="black", label=p, zorder=4)
        ax3.annotate(f"{p}\n({avg_succ:.1f}%)", (avg_backlog, avg_succ), textcoords="offset points", xytext=(8, -4), fontsize=8, fontweight="bold")
    ax3.set_title("C. Availability vs Backlog Congestion\n(Severe Overload across All Workloads)", fontsize=11, fontweight="bold")
    ax3.set_xlabel("Peak Queue Backlog (Waiting Requests)", fontsize=10)
    ax3.set_ylabel("Successful Request Rate (%)", fontsize=10)
    ax3.grid(True, linestyle=":", alpha=0.6)

    # 4. Bottom-Right: Metastable Backlog Time-Series Sample
    ax4 = axes[1, 1]
    for i, p in enumerate(pols):
        # Pick seed 101 overload trace
        match = [r for r in results if r["policy"] == p and r["regime"] == "overload" and r["workload"] == "stable" and r["seed"] == 101]
        if match:
            series = match[0]["backlog_sample"][:350]
            ax4.plot(series, color=colors[i], label=p, linewidth=1.6 if p in ("immediate", "retry_budget") else 1.2)
    ax4.set_title("D. Queue Backlog Dynamics over Time (Metastable Surge)\n(Stable Load $\\lambda=150$, Cap 100)", fontsize=11, fontweight="bold")
    ax4.set_xlabel("Time (Ticks)", fontsize=10)
    ax4.set_ylabel("In-Flight Server Backlog", fontsize=10)
    ax4.legend(fontsize=8)
    ax4.grid(True, linestyle=":", alpha=0.6)

    fig.tight_layout()
    fig.savefig(output_path, dpi=160)
    plt.close(fig)


def write_markdown_report(results: List[Dict[str, Any]], output_path: Path):
    n_seeds = len({r["seed"] for r in results})
    seed_list = sorted(list({r["seed"] for r in results}))
    lines = [
        "# Mechanism M2: Simulation Experiment Matrix Results",
        "## Client Retry Cascades, Rationing Games, and Metastable Overload",
        "",
        "This report synthesizes the discrete-event simulation matrix for **Mechanism M2**, evaluating 5 retry policies",
        r"across Stable, Periodic, and Random workloads under Normal ($\lambda=60$), Threshold ($\lambda=100$), and Overload ($\lambda=150$) regimes.",
        "",
        "---",
        "",
        f"## 1. Master Simulation Matrix Table (Averaged Across {n_seeds} Seeds: {seed_list})",
        "",
        r"| Load Regime | Policy | Workload | Mean $L_0$ | Mean $L_1$ | Offered Gain $G$ | Var $L_1$ | Peak $\tilde{R}$ ($\Delta$) | Max Backlog | Success Rate |",
        "|---|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|",
    ]

    for reg_key, reg_info in LOAD_REGIMES.items():
        for pol in POLICIES:
            for wl in WORKLOADS:
                subset = [r for r in results if r["regime"] == reg_key and r["policy"] == pol and r["workload"] == wl]
                if not subset:
                    continue
                mean_l0 = np.mean([r["mean_L0"] for r in subset])
                mean_l1 = np.mean([r["mean_L1"] for r in subset])
                gain = np.mean([r["mean_gain"] for r in subset])
                std_gain = np.std([r["mean_gain"] for r in subset], ddof=1) if len(subset) > 1 else 0.0
                var_l1 = np.mean([r["var_L1"] for r in subset])
                std_var_l1 = np.std([r["var_L1"] for r in subset], ddof=1) if len(subset) > 1 else 0.0
                peak_rt = np.mean([r["peak_rt"] for r in subset])
                peak_d = int(subset[0]["peak_delta"])
                max_b = np.max([r["max_backlog"] for r in subset])
                succ = np.mean([r["success_rate"] for r in subset]) * 100.0

                gain_str = f"{gain:.2f} ± {std_gain:.2f}x" if std_gain > 0.005 else f"{gain:.2f}x"
                var_str = f"{var_l1:.1f} ± {std_var_l1:.1f}" if std_var_l1 > 0.05 else f"{var_l1:.1f}"
                lines.append(
                    f"| {reg_info['desc']} | {pol} | {wl} | {mean_l0:.1f} | {mean_l1:.1f} | {gain_str} | {var_str} | {peak_rt:.2f} ($\\Delta={peak_d}$) | {max_b} | {succ:.1f}% |"
                )

    lines.extend([
        "",
        "Notes: values are means over seeds; ± is the sample standard deviation across seeds (ddof = 1). "
        "First 10% of ticks discarded. R~ uses the compound null G·F_up + |1 − G|. Timed-out attempts stay queued "
        "and are still served (wasted work); success rate counts logical requests completed before their client timeout.",
        "",
        "![Mechanism M2 Simulation Curves](../figures/m2_curves.png)",
        "",
    ])

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    base_dir = Path(__file__).resolve().parent.parent
    default_sim_dir = base_dir / "results" / "simulation"
    default_fig_dir = base_dir / "results" / "figures"

    parser = argparse.ArgumentParser(description="Run Mechanism M2 Simulation Experiment Matrix.")
    parser.add_argument("--quick", action="store_true", help="Run with T=4096 ticks for smoke test.")
    parser.add_argument("--seeds", type=int, nargs="+", default=[101, 102, 103], help="Random seeds to evaluate.")
    parser.add_argument("--out-dir", type=str, default=str(default_sim_dir), help="Directory to store JSON and MD outputs.")
    parser.add_argument("--fig-dir", type=str, default=str(default_fig_dir), help="Directory to store generated figures.")
    args = parser.parse_args()

    T = 4096 if args.quick else 12288
    seeds = tuple(args.seeds)

    print("=" * 70)
    print(" MECHANISM M2: RETRY CASCADE & RATIONING GAME EXPERIMENT MATRIX")
    print(f" T = {T} ticks | Seeds = {seeds}")
    print("=" * 70)

    t0 = time.time()
    results: List[Dict[str, Any]] = []

    total_cells = len(LOAD_REGIMES) * len(POLICIES) * len(WORKLOADS) * len(seeds)
    cell_idx = 0

    for reg_key, reg_info in LOAD_REGIMES.items():
        for pol in POLICIES:
            for wl in WORKLOADS:
                for s in seeds:
                    cell_idx += 1
                    cell_data = run_cell(
                        policy=pol,
                        workload_kind=wl,
                        regime_name=reg_key,
                        lam=reg_info["lam"],
                        cap=reg_info["cap"],
                        T=T,
                        seed=s,
                    )
                    results.append(cell_data)
                    if cell_idx % 15 == 0 or cell_idx == total_cells:
                        elapsed = time.time() - t0
                        print(f"[{cell_idx}/{total_cells}] Completed cell: {reg_key} | {pol} | {wl} | seed {s} ({elapsed:.1f}s)")

    # Output paths
    sim_results_dir = Path(args.out_dir)
    figures_dir = Path(args.fig_dir)
    sim_results_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    json_path = sim_results_dir / "m2_results.json"
    md_path = sim_results_dir / "m2_results.md"
    fig_path = figures_dir / "m2_curves.png"

    print("\nSaving JSON summary to:", json_path)
    # Exclude raw backlog traces for clean JSON storage
    clean_results = []
    for r in results:
        r_copy = dict(r)
        r_copy.pop("backlog_sample", None)
        clean_results.append(r_copy)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(clean_results, f, indent=2)

    print("Generating Markdown synthesis report:", md_path)
    write_markdown_report(results, md_path)

    print("Generating comparative figure curves:", fig_path)
    plot_m2(results, fig_path)

    elapsed_total = time.time() - t0
    print("=" * 70)
    print(f" ALL M2 MATRIX RUNS FINISHED IN {elapsed_total:.1f}s!")
    print("=" * 70)


if __name__ == "__main__":
    main()
