"""
aggregate_m2.py - Aggregates real-stack M2 experiment runs from testbed/runs_m2/ into:
  - results/realstack/m2_realstack_results.md
  - results/realstack/m2_realstack_results.json
  - results/figures/m2_realstack_curves.png
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE_DIR = Path(__file__).resolve().parent
RUNS_DIR = BASE_DIR / "runs_m2"
RESULTS_DIR = BASE_DIR.parent / "results" / "realstack"
FIGURES_DIR = BASE_DIR.parent / "results" / "figures"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

POLICIES = ["fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget"]


def run_is_valid(s: Dict[str, Any]) -> bool:
    """A run is usable only if the database actually completed statements: smoke runs without a
    reachable database leave success_rate = 0 and an all-zero L3 series (R3-042)."""
    return float(s.get("success_rate", 0.0)) > 0.0 and float(s.get("var_L3", 0.0)) > 0.0


def load_runs(include_invalid: bool = False):
    """Returns ({stage: {policy: [summary, ...]}}, [invalid cell paths]). Each summary carries its run meta."""
    data: Dict[str, Dict[str, List[Dict[str, Any]]]] = {}
    invalid: List[str] = []
    if not RUNS_DIR.exists():
        return data, invalid

    for stage_dir in sorted(RUNS_DIR.iterdir()):
        if not stage_dir.is_dir() or stage_dir.name not in ("A", "B"):
            continue
        stage = stage_dir.name
        data[stage] = {}
        for cell_dir in sorted(stage_dir.iterdir()):
            summary_file = cell_dir / "summary.json"
            if not summary_file.exists():
                continue
            with open(summary_file, "r") as f:
                s = json.load(f)
            meta_file = cell_dir / "meta.json"
            if meta_file.exists():
                with open(meta_file, "r") as f:
                    s["_meta"] = json.load(f)
            if not run_is_valid(s):
                invalid.append(f"{stage}/{cell_dir.name}")
                if not include_invalid:
                    continue
            pol = s["policy"]
            data[stage].setdefault(pol, []).append(s)
    data = {stg: pols for stg, pols in data.items() if pols}
    return data, invalid


def _stage_desc(stage: str, runs: List[Dict[str, Any]]) -> str:
    """Stage label built from the recorded run meta, not from hard-coded text."""
    meta = runs[0].get("_meta", {})
    load, pol = meta.get("load", {}), meta.get("policy", {})
    return (f"Stage {stage} ({load.get('lam', '?')} req/s, pool {load.get('pool_size', '?')}, "
            f"timeout {pol.get('timeout_ms', '?')} ms, {load.get('duration_s', '?')} s runs, workload {load.get('workload_type', '?')})")


def generate_report_and_plots(out_dir: Optional[Path] = None, fig_dir: Optional[Path] = None, force: bool = False) -> int:
    target_results_dir = out_dir or RESULTS_DIR
    target_figures_dir = fig_dir or FIGURES_DIR

    data, invalid = load_runs(include_invalid=force)
    if invalid:
        print(f"WARNING: {len(invalid)} M2 run(s) have success_rate = 0 or zero backend variance "
              f"(no database work recorded): {', '.join(invalid)}")
    if not data:
        print("ERROR: no valid M2 runs in testbed/runs_m2/; nothing written "
              "(existing tables are left untouched; use --force to aggregate invalid runs anyway).")
        return 2
    target_results_dir.mkdir(parents=True, exist_ok=True)
    target_figures_dir.mkdir(parents=True, exist_ok=True)

    # Master markdown report
    lines = [
        "# Real-Stack Mechanism M2: Experimental Results",
        "## Client retry policies against PostgreSQL behind PgBouncer (versions are not recorded in the run meta)",
        "",
        "Per-cell summaries from testbed/runs_m2 aggregated by testbed/aggregate_m2.py. Values are means over the listed seeds.",
        (f"Excluded as invalid (no database work recorded): {', '.join(invalid)}." if invalid and not force else
         ("**--force: invalid runs are included below.**" if invalid else "All runs passed the validity check.")),
        "",
        "---",
        "",
        "## 1. Master Real-Stack Synthesis Table",
        "",
        "| Stage & Regime | Policy | Seeds | Mean $L_0$ | Mean $L_1$ | Offered Gain $G$ | Offered Var $L_1$ | Backend Var $L_3$ | Peak $\\tilde{R}$ ($\\Delta$) | Timeouts | Success Rate |",
        "|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|",
    ]

    summary_json: Dict[str, Any] = {}

    for stage in ("B", "A"):
        stage_data = data.get(stage, {})
        if not stage_data:
            continue
        stage_desc = _stage_desc(stage, next(iter(stage_data.values())))
        summary_json[stage] = {}

        for pol in POLICIES:
            runs = stage_data.get(pol, [])
            if not runs:
                continue

            n_seeds = len(runs)
            mean_l0 = float(np.mean([r["mean_L0"] for r in runs]))
            mean_l1 = float(np.mean([r["mean_L1"] for r in runs]))
            gain = float(np.mean([r["offered_gain"] for r in runs]))
            var_l1 = float(np.mean([r.get("var_L1", r.get("var_L3", 0.0)) for r in runs]))
            var_l3 = float(np.mean([r["var_L3"] for r in runs]))
            peak_rt = float(np.mean([r["peak_rt"] for r in runs]))
            peak_d = int(runs[0]["peak_delta"])
            timeouts = int(np.mean([r["total_timeouts"] for r in runs]))
            succ = float(np.mean([r["success_rate"] for r in runs])) * 100.0

            summary_json[stage][pol] = {
                "n_seeds": n_seeds,
                "mean_l0": mean_l0,
                "mean_l1": mean_l1,
                "offered_gain": gain,
                "var_l1": var_l1,
                "var_l3": var_l3,
                "peak_rt": peak_rt,
                "peak_delta": peak_d,
                "timeouts": timeouts,
                "success_rate": succ,
            }

            lines.append(
                f"| {stage_desc} | {pol} | {n_seeds} | {mean_l0:.1f} | {mean_l1:.1f} | {gain:.2f}x | {var_l1:.2f} | {var_l3:.2f} | {peak_rt:.2f} ($\\Delta={peak_d}$) | {timeouts} | {succ:.1f}% |"
            )

    lines.extend([
        "",
        "Timeouts are mean counts per run; success rate = successful logical requests / fresh requests.",
        "",
        "![Real-Stack M2 Curves](../figures/m2_realstack_curves.png)",
        "",
    ])

    md_path = target_results_dir / "m2_realstack_results.md"
    json_path = target_results_dir / "m2_realstack_results.json"

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary_json, f, indent=2)

    print(f"Generated {md_path}")
    print(f"Generated {json_path}")

    # Plot real-stack curves
    if "B" in data:
        plot_realstack_m2(data["B"], target_figures_dir / "m2_realstack_curves.png", _stage_desc("B", next(iter(data["B"].values()))))
    return 0


def plot_realstack_m2(stage_b_data: Dict[str, List[Dict[str, Any]]], fig_path: Path, stage_desc: str = "Stage B"):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    colors = ["#7f7f7f", "#d62728", "#ff7f0e", "#1f77b4", "#2ca02c"]

    # Panel 1: Offered Gain G on Real Hardware
    ax1 = axes[0]
    pols = [p for p in POLICIES if p in stage_b_data]
    gains = [float(np.mean([r["offered_gain"] for r in stage_b_data[p]])) for p in pols]
    bars = ax1.bar(pols, gains, color=colors[:len(pols)], alpha=0.85, edgecolor="black")
    ax1.axhline(1.0, color="black", linestyle="--", alpha=0.7)
    ax1.set_title(f"A. Offered gain $G = L_1 / L_0$\n({stage_desc})", fontsize=9, fontweight="bold")
    ax1.set_ylabel("Offered Load Multiplier ($G$)", fontsize=10)
    ax1.set_xticks(range(len(pols)))
    ax1.set_xticklabels(pols, rotation=15)
    for bar in bars:
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2.0, h + 0.02, f"{h:.2f}x", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax1.grid(axis="y", linestyle=":", alpha=0.6)

    # Panel 2: PostgreSQL Backend Variance (L3)
    ax2 = axes[1]
    vars_l3 = [float(np.mean([r["var_L3"] for r in stage_b_data[p]])) for p in pols]
    bars2 = ax2.bar(pols, vars_l3, color=colors[:len(pols)], alpha=0.85, edgecolor="black")
    ax2.set_title("B. PostgreSQL completed-statement variance per tick ($L_3$)", fontsize=9, fontweight="bold")
    ax2.set_ylabel("Backend Variance $\\sigma^2_{L_3}$", fontsize=10)
    ax2.set_xticks(range(len(pols)))
    ax2.set_xticklabels(pols, rotation=15)
    for bar in bars2:
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2.0, h + 0.05, f"{h:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax2.grid(axis="y", linestyle=":", alpha=0.6)

    fig.tight_layout()
    fig.savefig(fig_path, dpi=160)
    plt.close(fig)
    print(f"Generated {fig_path}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Aggregate M2 real-stack results")
    parser.add_argument("--out-dir", type=str, default=str(RESULTS_DIR), help="Output directory for results")
    parser.add_argument("--fig-dir", type=str, default=str(FIGURES_DIR), help="Output directory for figures")
    parser.add_argument("--force", action="store_true", help="Aggregate runs that fail the validity check (never use for paper tables)")
    args = parser.parse_args()

    raise SystemExit(generate_report_and_plots(out_dir=Path(args.out_dir), fig_dir=Path(args.fig_dir), force=args.force))
