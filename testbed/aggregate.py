"""
aggregate.py - Aggregates real-stack experiment runs from testbed/runs/ into:
  - results/realstack/realstack_results.md
  - results/realstack/realstack_results.json
  - results/figures/realstack_curves.png
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# Ensure src/ is on sys.path
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import ampmetric as am

BASE_DIR = Path(__file__).resolve().parent
RUNS_DIR = BASE_DIR / "runs"
RESULTS_DIR = BASE_DIR.parent / "results" / "realstack"
FIGURES_DIR = BASE_DIR.parent / "results" / "figures"
CONFIG_FILE = BASE_DIR.parent / "config" / "testbed_m1.json"
TICK_MS = 100.0  # 0.1 s ticks


MAX_LOST_FRACTION = 0.01  # backend requests that never reached PostgreSQL, as a fraction of all backend requests


def cell_is_valid(summary: Dict) -> bool:
    """A cell is valid only if the load generator delivered the scheduled arrivals (p99 dispatch lag below
    one tick; larger lag delays and bunches arrivals and distorts every layer, R3-005) and the database
    received essentially every backend request (at most 1% lost; a larger gap means the stack failed
    during the run)."""
    if float(summary.get("lag_ms", {}).get("p99", 0.0)) >= TICK_MS:
        return False
    backend = float(summary.get("backend_requests", 0.0) or 0.0)
    gap = abs(float(summary.get("L2_vs_L3_total_gap", 0.0) or 0.0))
    return backend <= 0 or gap / backend <= MAX_LOST_FRACTION


def stage_utilisation(stage: str, stage_runs: Dict[str, List[Dict]]) -> Dict[str, float]:
    """Mean pool utilisation by Little's law, rho = (lambda * G) * S / pool, using the stage's backend
    gain G averaged over its cells, the per-statement sleep S and the PgBouncer pool size."""
    cfg = {}
    if CONFIG_FILE.exists():
        cfg = json.loads(CONFIG_FILE.read_text()).get("stages", {}).get(stage, {})
    runs = [s for rs in stage_runs.values() for s in rs]
    load = runs[0].get("load", {}) if runs else {}
    lam = float(load.get("lam", cfg.get("lam", float("nan"))))
    S = float(load.get("db_sleep_s", cfg.get("db_sleep", float("nan"))))
    pool = float(load.get("pool", cfg.get("pool", float("nan"))))
    G = float(np.mean([s["G"] for s in runs])) if runs else float("nan")
    return {"lam": lam, "G": G, "S": S, "pool": pool, "rho": lam * G * S / pool}


def fano(x: np.ndarray) -> float:
    x = np.asarray(x, float)
    return float(x.var(ddof=1) / x.mean()) if x.size > 1 and x.mean() > 0 else float("nan")


def run_day(summary: Dict) -> str:
    """UTC date of the run start."""
    t = summary.get("t_start")
    return time.strftime("%Y-%m-%d", time.gmtime(float(t))) if t else "unknown"


def different_sessions(a: Dict, b: Dict, gap_s: float = 6 * 3600.0) -> bool:
    """True if two runs started more than 6 h apart (v1: a different machine or code version; a seed's runs within one
    campaign start minutes apart). Unknown start times count as different."""
    ta, tb = a.get("t_start"), b.get("t_start")
    return ta is None or tb is None or abs(float(ta) - float(tb)) > gap_s


def load_runs() -> Dict[str, Dict[str, List[Dict]]]:
    """Returns {stage: {policy: [summary_dict, ...]}} for all completed cells (valid or not)."""
    data: Dict[str, Dict[str, List[Dict]]] = {}
    for stage_dir in sorted(RUNS_DIR.iterdir()):
        if not stage_dir.is_dir() or stage_dir.name not in ("A", "B", "C", "D"):
            continue
        stage = stage_dir.name
        data[stage] = {}
        for cell_dir in sorted(stage_dir.iterdir()):
            summary_file = cell_dir / "summary.json"
            if not summary_file.exists():
                continue
            meta_file = cell_dir / "meta.json"
            summary = json.loads(summary_file.read_text())
            if meta_file.exists():
                meta = json.loads(meta_file.read_text())
                summary["lag_ms"] = meta.get("lag_ms", summary.get("lag_ms", {}))
                summary["n_requests"] = meta.get("n_requests", summary.get("n_requests", 0))
                summary.setdefault("load", meta.get("load", {}))
                summary["t_start"] = meta.get("t_start")
            counts_file = cell_dir / "counts.npz"
            if counts_file.exists() and "fano_L1_delivered" not in summary:
                with np.load(counts_file) as z:
                    # review C-9: scheduled (L0) vs delivered (L1, every request does one GET) arrival dispersion
                    summary["fano_L0_scheduled"] = fano(z["L0"]) if "L0" in z.files else float("nan")
                    summary["fano_L1_delivered"] = fano(z["L1"]) if "L1" in z.files else float("nan")
            summary["cell"] = f"{stage}/{cell_dir.name}"

            pol_key = cell_dir.name.split("_")[0]
            if stage == "C":
                # For Stage C, differentiate random vs periodic
                kind = cell_dir.name.split("_")[1]
                pol_key = f"{pol_key}_{kind}"

            data[stage].setdefault(pol_key, []).append(summary)
    return data


LADDER = (1, 2, 4, 8, 16)

# Display names: the v1 "staggered" policy had offsets in the warm-up only (review C-2/C-3)
DISPLAY = {"staggered": "staggered (warm-up offsets only)", "coalesce": "identical+coalesce",
           "coalesce_random": "identical+coalesce_random", "coalesce_periodic": "identical+coalesce_periodic",
           "slot": "slot (rank round-robin)"}


def display(pol: str) -> str:
    return DISPLAY.get(pol, pol)


def ref_key_for(stage: str, pol: str, jitter_key: str = "jitter") -> str:
    if stage == "C":
        return "jitter_random" if pol.endswith("_random") else "jitter_periodic"
    return jitter_key


def rt_at(summary: Dict, delta: int):
    return next((r for r in summary.get("cache_pair", []) if r.get("delta") == delta), None)


def same_seed_pairs(summaries: List[Dict], ref_summaries: List[Dict]):
    """(run, reference run) pairs with the same seed. In v1 the seed does not fix the arrival stream for policies
    with per-request draws (jitter, refresh-ahead, xfetch; review C-6), so these are not paired samples."""
    by_seed = {s.get("seed"): s for s in ref_summaries}
    return [(s, by_seed[s.get("seed")]) for s in summaries if s.get("seed") in by_seed]


def var_ratios(summaries: List[Dict], ref_summaries: List[Dict]):
    """Per-seed variance ratios, and whether any pair mixes runs started more than 6 h apart (machines / code versions)."""
    pairs = [(s, r) for s, r in same_seed_pairs(summaries, ref_summaries) if r["var_L2_per_tick"] > 0]
    ratios = [s["var_L2_per_tick"] / r["var_L2_per_tick"] for s, r in pairs]
    mixed = any(different_sessions(s, r) for s, r in pairs)
    return ratios, mixed


def per_seed_lift(summaries: List[Dict], ref_summaries: List[Dict]) -> List[float]:
    """R~ lift against the reference for each seed, at the window where that seed's reference R~ peaks (review C-12:
    replaces the first-seed bound built from two runs' interval ends)."""
    out = []
    for s, r in same_seed_pairs(summaries, ref_summaries):
        cp = r.get("cache_pair", [])
        if not cp:
            continue
        d = max(cp, key=lambda row: row.get("Rt", 0.0)).get("delta")
        a, b = rt_at(s, d), rt_at(r, d)
        if a and b and b.get("Rt", 0.0) > 0:
            out.append(a["Rt"] / b["Rt"])
    return out


def decisions(summaries: List[Dict]) -> str:
    """Decision of every run at its own R~ peak (95% block-bootstrap interval, 5% margin), counted over seeds."""
    tally: Dict[str, int] = {}
    for s in summaries:
        cp = s.get("cache_pair", [])
        if not cp:
            continue
        pk = max(cp, key=lambda row: row.get("Rt", 0.0))
        st = am.classify(pk.get("Rt_lo", pk["Rt"]), pk.get("Rt_hi", pk["Rt"]), eps=0.05)
        tally[st] = tally.get(st, 0) + 1
    return ", ".join(f"{k} {v}" for k, v in sorted(tally.items())) or "n/a"


def fmt_range(xs: List[float]) -> str:
    if not xs:
        return "n/a"
    return f"{np.mean(xs):.2f} ({min(xs):.2f} to {max(xs):.2f})" if len(xs) > 1 else f"{xs[0]:.2f}"


def format_stage_table(stage: str, stage_name: str, stage_runs: Dict[str, List[Dict]], jitter_key: str = "jitter") -> List[str]:
    u = stage_utilisation(stage, stage_runs)
    lines = [
        f"## Stage {stage}: {stage_name}\n",
        f"Mean pool utilisation (Little's law) rho = lambda * G * S / pool = {u['lam']:.0f} * {u['G']:.3f} * {u['S']:.2f} s / {u['pool']:.0f} = **{u['rho']:.2f}** "
        "(configured pool; the applied pool was not recorded for v1 runs).\n",
        "Windows are 0.1 s ticks: 1, 2, 4, 8, 16 ticks. Only valid cells are included (excluded runs are listed as outcomes below). "
        "Ratios are between same-seed runs. They are not paired samples against jitter: in these v1 runs the seed does not fix the "
        "arrival stream of policies that draw per-request random numbers (review C-6). The note (x-day) marks ratios that combine runs from "
        "runs started more than 6 h apart (in v1: a different machine or code version). The R~ lift is computed per seed at the window where that seed's jitter "
        "R~ peaks; mean (range over seeds). Decisions are per run at its own peak, counted over seeds.\n",
        "| policy | valid seeds | backend gain G | backend variance per tick | variance ratio vs jitter (range) | R~ at 1 / 2 / 4 / 8 / 16 ticks | decisions at own peak (runs) | R~ lift vs jitter, per seed (range) | largest one-tick burst | delivered arrival Fano (L1) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]

    for pol, summaries in sorted(stage_runs.items()):
        ref_key = ref_key_for(stage, pol, jitter_key)
        j_summaries = stage_runs.get(ref_key, [])

        n_seeds = len(summaries)
        g_mean = float(np.mean([s["G"] for s in summaries]))
        var_mean = float(np.mean([s["var_L2_per_tick"] for s in summaries]))
        max_burst = int(max(s["max_L2_burst"] for s in summaries))

        if pol == ref_key:
            vr_str, lift_str = "1.00", "1.00"
        else:
            vr, mixed = var_ratios(summaries, j_summaries)
            vr_str = fmt_range(vr) + (" (x-day)" if mixed else "")
            lift_str = fmt_range(per_seed_lift(summaries, j_summaries))

        rts = []
        for delta in LADDER:
            vals = [r["Rt"] for r in (rt_at(s, delta) for s in summaries) if r]
            rts.append(f"{np.mean(vals):.2f}" if vals else "n/a")
        fl = [s.get("fano_L1_delivered", float("nan")) for s in summaries]
        fl = [x for x in fl if not math.isnan(x)]
        fano_str = f"{np.mean(fl):.2f}" if fl else "n/a"

        lines.append(f"| {display(pol)} | {n_seeds} | {g_mean:.3f} | {var_mean:.2f} | {vr_str} | {' / '.join(rts)} | "
                     f"{decisions(summaries)} | {lift_str} | {max_burst} | {fano_str} |")

    lines.append("")
    return lines


# Fixed-TTL coalescing contrasts (review C-4/C-5, P1.5): same TTL policy with and without coalescing.
# Neither side draws per-request random numbers, so same-seed runs from the same day share the arrival stream.
COALESCE_PAIRS = (("B", "coalesce", "identical"), ("D", "slot+coalesce", "slot"), ("A", "coalesce", "identical"),
                  ("C", "coalesce_random", "identical_random"), ("C", "coalesce_periodic", "identical_periodic"))


def coalescing_rows(data: Dict[str, Dict[str, List[Dict]]]) -> List[Dict]:
    rows = []
    for stage, num, den in COALESCE_PAIRS:
        st = data.get(stage, {})
        pairs = same_seed_pairs(st.get(num, []), st.get(den, []))
        if not pairs:
            continue
        per_seed = []
        for s, r in pairs:
            per_seed.append({"seed": s.get("seed"), "ratio": s["var_L2_per_tick"] / r["var_L2_per_tick"],
                             "same_session": not different_sessions(s, r),
                             "same_request_count": int(s.get("n_requests", -1)) == int(r.get("n_requests", -2))})
        rows.append({"stage": stage, "with": num, "without": den, "per_seed": per_seed,
                     "mean": float(np.mean([p["ratio"] for p in per_seed]))})
    return rows


def excluded_rows(invalid: List[Dict]) -> List[Dict]:
    """Excluded runs as outcomes (review C-11): what the stack did in them, not only why they were dropped."""
    out = []
    for s in invalid:
        load = s.get("load", {})
        span = max(1e-9, float(load.get("duration_s", 150.0)) - float(load.get("warm_s", 16.0)))
        out.append({"cell": s["cell"], "day": run_day(s), "requests_scheduled": int(s.get("n_requests", 0)),
                    "lookups_in_window": float(s.get("lookups", 0.0)),
                    "backend_per_s": float(s.get("backend_requests", 0.0)) / span,
                    "statements_per_s": float(s.get("statements", 0.0)) / span,
                    "backend_lost": float(s.get("L2_vs_L3_total_gap", 0.0)), "G": float(s.get("G", float("nan"))),
                    "lag_ms": s.get("lag_ms", {})})
    return out


# Fixed colour per policy across every panel (review C-30)
POLICY_COLOURS = {"identical": "#d62728", "jitter": "#1f77b4", "coalesce": "#2ca02c", "refresh-ahead": "#9467bd",
                  "staggered": "#8c564b", "slot": "#ff7f0e", "slot+coalesce": "#17becf", "jitter+coalesce": "#bcbd22",
                  "slot-x17": "#e377c2", "xfetch": "#7f7f7f"}


def plot_curves(data: Dict[str, Dict[str, List[Dict]]], out_png: Path, stage_names: Dict[str, str]):
    """R~ against the window for stages B, D and A; one legend per panel, titles from the stage parameters and rho."""
    stages = ("B", "D", "A")
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), sharey=True)
    for ax, stage in zip(axes, stages):
        stage_data = data.get(stage, {})
        u = stage_utilisation(stage, stage_data) if stage_data else {"rho": float("nan")}
        ax.set_title(f"Stage {stage}: {stage_names[stage]}\n(rho = {u['rho']:.2f})", fontsize=10)
        ax.set_xlabel("window (0.1 s ticks)", fontsize=10)
        ax.axhline(1.0, color="gray", linestyle="--", alpha=0.7, label="R~ = 1")
        for pol, summaries in sorted(stage_data.items()):
            rts = [np.nanmean([r["Rt"] if r else np.nan for r in (rt_at(s, d) for s in summaries)]) for d in LADDER]
            ax.plot(LADDER, rts, marker="o", linewidth=1.8, color=POLICY_COLOURS.get(pol, "black"),
                    label=f"{display(pol)} (n={len(summaries)})")
        ax.set_xscale("log", base=2)
        ax.set_xticks(LADDER)
        ax.set_xticklabels([str(x) for x in LADDER])
        ax.grid(True, linestyle=":", alpha=0.5)
        ax.legend(fontsize=7, loc="upper left")
    axes[0].set_ylabel("fan-out-adjusted dispersion R~ (lookups -> backend)", fontsize=10)
    plt.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_png, dpi=180)
    plt.close()


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Aggregate M1 real-stack results")
    parser.add_argument("--out-dir", type=str, default=str(RESULTS_DIR), help="Output directory for results")
    parser.add_argument("--fig-dir", type=str, default=str(FIGURES_DIR), help="Output directory for figures")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    fig_dir = Path(args.fig_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    all_data = load_runs()
    total_runs = sum(len(runs) for s in all_data.values() for runs in s.values())
    invalid = [s for stg in all_data.values() for runs in stg.values() for s in runs if not cell_is_valid(s)]
    data = {stg: {pol: [s for s in runs if cell_is_valid(s)] for pol, runs in pols.items()} for stg, pols in all_data.items()}
    data = {stg: {pol: runs for pol, runs in pols.items() if runs} for stg, pols in data.items()}
    n_valid = total_runs - len(invalid)

    # Build report lines
    doc_lines = [
        "# Real-stack M1 experiment results\n",
        f"{total_runs} completed runs, {n_valid} valid (150 s each, 16 s warm-up discarded, 0.1 s ticks). R~ is the fan-out-adjusted ratio for lookups -> backend requests; decisions use a 95% block-bootstrap interval and a 5% margin.\n",
        "Provenance: stages B and D (and Stage A coalesce/refresh-ahead seed 1) ran on 10 Oct 2026 in a 1-CPU Ubuntu sandbox with native "
        "(non-container) services; the other Stage A runs and Stage C seed 1 ran on 11 Oct 2026, and Stage C seeds 2-3 plus one excluded Stage A run "
        "on 17 Oct 2026, on a Windows 11 laptop (Ryzen 9 6900HS) with Docker Desktop (per-run meta.json t_start).\n",
    ]

    stage_names = {
        "B": "400 requests/s, Zipf 1.5, 24 server connections",
        "D": "as B, plus a cache flush every 40 s",
        "A": "150 requests/s, Zipf 1.0, 8 server connections",
        "C": "400 requests/s, Zipf 1.5, random & periodic arrivals",
    }

    doc_lines.append(
        "Policy names: `identical+coalesce` is the v1 policy called `coalesce` (identical TTL plus request coalescing; review C-4). "
        "`staggered (warm-up offsets only)` gave 4 one-second offsets to the warm-up expiry, all inside the discarded 16 s warm-up, "
        "and plain TTL afterwards; in the analysed window it is an identical-TTL policy and does not measure staggering "
        "(review C-2/C-3). `slot (rank round-robin)` keeps a persistent per-key phase, with consecutive popularity ranks in "
        "consecutive 0.1 s slots.\n")

    for stg in ("B", "D", "A", "C"):
        if stg in data and data[stg]:
            doc_lines.extend(format_stage_table(stg, stage_names[stg], data[stg]))

    # Coalescing at a fixed TTL policy (P1.5)
    coal = coalescing_rows(data)
    if coal:
        doc_lines += ["## Coalescing at a fixed TTL policy\n",
                      "Variance ratio of the same TTL policy with and without request coalescing, per seed. Neither policy draws "
                      "per-request random numbers, so same-seed runs on the same day and code version get the same arrival stream; "
                      "the equal request counts below check this. (x-day) marks pairs started more than 6 h apart.\n",
                      "| stage | with coalescing | without | mean ratio | per seed (seed: ratio) |", "|---|---|---|---|---|"]
        for r in coal:
            per = "; ".join(f"s{p['seed']}: {p['ratio']:.2f}" + ("" if p["same_request_count"] else " (request counts differ)")
                            + ("" if p["same_session"] else " (x-day)") for p in r["per_seed"])
            doc_lines.append(f"| {r['stage']} | {display(r['with'])} | {r['without']} | {r['mean']:.2f} | {per} |")
        doc_lines.append("")

    # Validity checks (over all completed runs, including the excluded ones)
    all_summaries = [s for stg in all_data.values() for runs in stg.values() for s in runs]
    exc = excluded_rows(invalid)
    if exc:
        doc_lines += ["## Excluded runs, reported as outcomes\n",
                      "Rule: a run is excluded if its p99 dispatch lag is at least one tick (100 ms) or more than 1% of its backend "
                      "requests never reached PostgreSQL. This rule was set after the v1 data were seen (review C-11); the v2 "
                      "campaign fixes it in advance (testbed/PREREGISTRATION_runs_v2.md). An excluded run means the load generator "
                      "or the stack did not sustain the schedule, which is itself a result.\n",
                      "| run | day (UTC) | requests scheduled | lookups in analysed window | backend requests/s | statements/s | backend lost | G | lag mean / p99 / max (ms) |",
                      "|---|---|---|---|---|---|---|---|---|"]
        for e in exc:
            lg = e["lag_ms"]
            doc_lines.append(f"| {e['cell']} | {e['day']} | {e['requests_scheduled']} | {e['lookups_in_window']:.0f} | {e['backend_per_s']:.1f} | "
                             f"{e['statements_per_s']:.1f} | {e['backend_lost']:.0f} | {e['G']:.3f} | "
                             f"{lg.get('mean', float('nan')):.1f} / {lg.get('p99', float('nan')):.1f} / {lg.get('max', float('nan')):.1f} |")
        doc_lines.append("")
    if all_summaries:
        p99_lags = [s.get("lag_ms", {}).get("p99", 0.0) for s in all_summaries]
        max_lags = [s.get("lag_ms", {}).get("max", 0.0) for s in all_summaries]
        req_counts = [s.get("n_requests", 0) for s in all_summaries]
        gaps = [s.get("L2_vs_L3_total_gap", 0.0) for s in all_summaries]
        stable = [s for s in all_summaries if "_stable_" in s["cell"]]   # random/periodic loads are non-Poisson by design
        f0 = [s["fano_L0_scheduled"] for s in stable if not math.isnan(s.get("fano_L0_scheduled", float("nan")))]
        f1 = [s["fano_L1_delivered"] for s in stable if not math.isnan(s.get("fano_L1_delivered", float("nan")))]
        f1v = [s["fano_L1_delivered"] for s in stable if cell_is_valid(s) and not math.isnan(s.get("fano_L1_delivered", float("nan")))]

        doc_lines.extend([
            "## Validity checks\n",
            f"- Scheduling lag: worst 99th percentile {max(p99_lags):.1f} ms and worst maximum {max(max_lags):.1f} ms against a 100 ms tick, over {total_runs} runs.",
            f"- Backend requests sent versus statements received at PostgreSQL: worst difference {max(gaps):.2f} requests.",
            f"- Requests per run: {min(req_counts)} to {max(req_counts)}.",
            (f"- Arrival dispersion per 0.1 s tick in the stable-load runs (review C-9): Fano factor of scheduled arrivals (L0) {min(f0):.2f} to {max(f0):.2f}; "
             f"of delivered arrivals (L1, every request does one GET) {min(f1v):.2f} to {max(f1v):.2f} in valid runs "
             f"({min(f1):.2f} to {max(f1):.2f} over all runs). A Poisson schedule has Fano 1 for stable load; delivered values "
             "above the scheduled ones are clustering added by the load generator." if f0 and f1v else
             "- Arrival dispersion: counts.npz not available."),
            "",
        ])

    report_text = "\n".join(doc_lines)
    (out_dir / "realstack_results.md").write_text(report_text, encoding="utf-8")

    # Save JSON (valid cells only; keys starting with "_" are not stages)
    out_json = dict(data)
    out_json["_excluded"] = exc
    out_json["_coalescing_fixed_ttl"] = coal
    (out_dir / "realstack_results.json").write_text(json.dumps(out_json, indent=2), encoding="utf-8")

    # Plot curves
    plot_curves(data, fig_dir / "realstack_curves.png", stage_names)

    print(f"Aggregation complete! Wrote results to {out_dir} and figures to {fig_dir}")


if __name__ == "__main__":
    main()
