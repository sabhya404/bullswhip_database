"""
run_m1_phase_factorial.py - Factorial M1 sweep of TTL phase assignment under on-demand refill (review P1.2, C-1, C-21).

The earlier skew sweep (run_m1_skew_sweep.py) tested one deterministic stagger only: phase = k mod R over keys
sorted by popularity, which puts consecutive popularity ranks in consecutive ticks. This driver varies the
phase assignment together with the other factors that could change the sign of the result:

    regime      identical TTL; per-refill jitter J in {2, 4, 8}; deterministic staggers with a fixed TTL R:
                rank_rr (k mod R), coprime (17k mod R), golden (golden-ratio sequence); random_once (one uniform
                phase per key at start, then fixed TTL R)
    L_f         fetch latency in {1, 2, 4} ticks
    R           TTL in {20, 40, 80} ticks
    s           Zipf skew in {0.8, 1.0, 1.2, 1.5, 2.0}
    pooler load capacity = ceil(mean backend rate under jitter J=4 / rho) for rho in {0.5, 0.75, 0.95};
                the M1 pooler is open-loop (applied to the backend trace), so all three loads come from one run

Fixed: N = 1000 keys, stable Poisson load 300 requests/tick, T = 51,200 analysed ticks after a 400-tick warm-up,
seeds 101-105. Common random numbers (CacheCfg.crn=True): every regime with the same seed sees the identical
request sequence, so per-seed ratios are paired. Backend variance = per-tick variance of pooler inflow (L2, ddof = 1).
Backlog statistics are computed on the analysed span, starting from an empty queue.

    python experiments/run_m1_phase_factorial.py --out-dir results_v3/simulation   # the paper's copy
    python experiments/run_m1_phase_factorial.py --quick                            # default output: results/simulation (scratch)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import m1sim as m  # noqa: E402

REGIMES = {
    "identical": dict(regime="identical"),
    "jitter2": dict(regime="jitter", jitter=2),
    "jitter4": dict(regime="jitter", jitter=4),
    "jitter8": dict(regime="jitter", jitter=8),
    "rank_rr": dict(regime="staggered", stagger_map="rank_rr"),
    "coprime17": dict(regime="staggered", stagger_map="coprime", stagger_mult=17),
    "golden": dict(regime="staggered", stagger_map="golden"),
    "random_once": dict(regime="staggered", stagger_map="random_once"),
}
REFERENCE = "jitter4"   # the jitter setting of every earlier experiment
STAGGERS = ("rank_rr", "coprime17", "golden", "random_once")
RHOS = (0.5, 0.75, 0.95)
T_STUDENT_975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262}


def mean_ci(x):
    x = np.asarray(x, float)
    n = len(x)
    mu = float(x.mean())
    if n < 2:
        return mu, float("nan"), float("nan")
    half = T_STUDENT_975.get(n - 1, 1.96) * float(x.std(ddof=1)) / math.sqrt(n)
    return mu, mu - half, mu + half


def backlog_stats(L2: np.ndarray, cap: int):
    """Peak and 99th-percentile backlog of a FIFO with a per-tick release cap, starting empty."""
    b = 0
    series = np.empty(L2.size, dtype=np.int64)
    for t, x in enumerate(L2.tolist()):
        b += x
        b -= cap if b > cap else b
        series[t] = b
    return int(series.max()), float(np.percentile(series, 99))


def run_one(job):
    name, Lf, R, s, seed, T, N, lam = job
    cache = m.CacheCfg(n_keys=N, zipf_s=s, ttl=R, fetch_latency=Lf, crn=True, **REGIMES[name])
    res = m.simulate(m.Workload("stable", lam=lam), cache, m.PoolerCfg(None), T, seed=seed)
    L2 = res["L2"].astype(np.int64)
    return {"regime": name, "Lf": Lf, "R": R, "s": s, "seed": seed,
            "mean_L2": float(L2.mean()), "var_L2": float(L2.astype(float).var(ddof=1)), "L2": L2}


def summary_counts(cells, cond=lambda c: True):
    """Per regime: in how many cells (meeting cond) the variance-ratio CI lies above / below 1, the range of the
    mean ratio, and in how many cells the peak / p99 backlog-ratio CI lies below / above 1 at each load."""
    counts = {}
    sel = [c for c in cells if cond(c)]
    for name in REGIMES:
        if name == REFERENCE:
            continue
        v = [c["regimes"][name]["var_over_ref"] for c in sel]
        bl = {str(rho): [c["regimes"][name]["backlog"][str(rho)] for c in sel] for rho in RHOS}
        counts[name] = {"cells": len(sel), "ci_above_1": sum(1 for x in v if x["lo"] > 1), "ci_below_1": sum(1 for x in v if x["hi"] < 1),
                        "ratio_min": float(min(x["mean"] for x in v)), "ratio_max": float(max(x["mean"] for x in v)),
                        "peak_backlog_ci_below_1": {k: sum(1 for b in xs if b["peak_over_ref"][2] < 1) for k, xs in bl.items()},
                        "peak_backlog_ci_above_1": {k: sum(1 for b in xs if b["peak_over_ref"][1] > 1) for k, xs in bl.items()},
                        "p99_backlog_ci_below_1": {k: sum(1 for b in xs if b["p99_over_ref"][2] < 1) for k, xs in bl.items()},
                        "p99_backlog_ci_above_1": {k: sum(1 for b in xs if b["p99_over_ref"][1] > 1) for k, xs in bl.items()}}
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--seeds", type=int, nargs="+", default=[101, 102, 103, 104, 105])
    ap.add_argument("--jobs", type=int, default=min(8, max(1, (os.cpu_count() or 2) - 1)))
    ap.add_argument("--out-dir", type=str, default=str(Path(__file__).resolve().parent.parent / "results" / "simulation"))
    ap.add_argument("--render-only", action="store_true", help="rebuild the summaries and .md from an existing m1_phase_factorial.json")
    args = ap.parse_args()

    if args.render_only:
        out = Path(args.out_dir)
        d = json.loads((out / "m1_phase_factorial.json").read_text(encoding="utf-8"))
        d["counts"] = summary_counts(d["cells"])
        d["counts_by_Lf"] = {str(lf): summary_counts(d["cells"], lambda c, lf=lf: c["Lf"] == lf) for lf in d["meta"]["Lf"]}
        (out / "m1_phase_factorial.json").write_text(json.dumps(d, indent=1), encoding="utf-8")
        write_md(d["meta"], d["counts"], d["cells"], out / "m1_phase_factorial.md", d["counts_by_Lf"])
        print(f"re-rendered {out / 'm1_phase_factorial.md'}")
        return

    N, lam = 1000, 300.0
    T = 8_192 if args.quick else 51_200
    seeds = tuple(args.seeds[:2] if args.quick else args.seeds)
    lfs = (2,) if args.quick else (1, 2, 4)
    ttls = (40,) if args.quick else (20, 40, 80)
    skews = (1.0, 1.5) if args.quick else (0.8, 1.0, 1.2, 1.5, 2.0)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    jobs = [(name, Lf, R, s, sd, T, N, lam) for Lf in lfs for R in ttls for s in skews for name in REGIMES for sd in seeds]
    t0 = time.time()
    print(f"{len(jobs)} runs on {args.jobs} processes", flush=True)
    with Pool(args.jobs) as pool:
        raw = pool.map(run_one, jobs, chunksize=4)

    # pooler loads: capacity from the reference regime's mean backend rate, same capacity for every regime of a cell/seed
    idx = {(r["regime"], r["Lf"], r["R"], r["s"], r["seed"]): r for r in raw}
    for r in raw:
        ref = idx[(REFERENCE, r["Lf"], r["R"], r["s"], r["seed"])]
        r["backlog"] = {}
        for rho in RHOS:
            cap = int(math.ceil(ref["mean_L2"] / rho))
            peak, p99 = backlog_stats(r["L2"], cap)
            r["backlog"][str(rho)] = {"capacity": cap, "peak": peak, "p99": p99}
    for r in raw:
        del r["L2"]

    cells = []
    for Lf in lfs:
        for R in ttls:
            for s in skews:
                cell = {"Lf": Lf, "R": R, "s": s, "regimes": {}}
                for name in REGIMES:
                    rs = [idx[(name, Lf, R, s, sd)] for sd in seeds]
                    refs = [idx[(REFERENCE, Lf, R, s, sd)] for sd in seeds]
                    vr = [a["var_L2"] / b["var_L2"] for a, b in zip(rs, refs)]
                    mu, lo, hi = mean_ci(vr)
                    entry = {"var_L2": float(np.mean([a["var_L2"] for a in rs])),
                             "mean_L2": float(np.mean([a["mean_L2"] for a in rs])),
                             "var_over_ref": {"mean": mu, "lo": lo, "hi": hi, "per_seed": vr}, "backlog": {}}
                    for rho in RHOS:
                        k = str(rho)
                        pk = [a["backlog"][k]["peak"] / max(1, b["backlog"][k]["peak"]) for a, b in zip(rs, refs)]
                        p9 = [a["backlog"][k]["p99"] / max(1.0, b["backlog"][k]["p99"]) for a, b in zip(rs, refs)]
                        entry["backlog"][k] = {"peak": float(np.mean([a["backlog"][k]["peak"] for a in rs])),
                                               "peak_over_ref": mean_ci(pk), "p99_over_ref": mean_ci(p9)}
                    cell["regimes"][name] = entry
                cells.append(cell)
    elapsed = time.time() - t0

    # headline counts: in how many cells is each regime's variance ratio CI entirely above / below 1
    counts = summary_counts(cells)
    counts_by_lf = {str(lf): summary_counts(cells, lambda c, lf=lf: c["Lf"] == lf) for lf in lfs}

    meta = {"T": T, "warmup": 400, "N": N, "lam": lam, "seeds": list(seeds), "Lf": list(lfs), "R": list(ttls),
            "s": list(skews), "rhos": list(RHOS), "reference": REFERENCE, "crn": True, "elapsed_s": round(elapsed, 1)}
    (out / "m1_phase_factorial.json").write_text(json.dumps({"meta": meta, "counts": counts, "counts_by_Lf": counts_by_lf,
                                                             "cells": cells, "runs": raw}, indent=1), encoding="utf-8")
    write_md(meta, counts, cells, out / "m1_phase_factorial.md", counts_by_lf)
    print(f"done in {elapsed:.0f}s -> {out / 'm1_phase_factorial.md'}")


def _count_rows(counts):
    rows = []
    for name, c in counts.items():
        pk, pa = c["peak_backlog_ci_below_1"], c.get("peak_backlog_ci_above_1")
        qk, qa = c.get("p99_backlog_ci_below_1"), c.get("p99_backlog_ci_above_1")
        row = (f"| {name} | {c['cells']} | {c['ci_above_1']} | {c['ci_below_1']} | {c['ratio_min']:.3f} - {c['ratio_max']:.3f} | "
               f"{pk['0.5']} / {pk['0.75']} / {pk['0.95']} |")
        if pa is not None:
            row += f" {pa['0.5']} / {pa['0.75']} / {pa['0.95']} | {qk['0.75']} / {qk['0.95']} | {qa['0.75']} / {qa['0.95']} |"
        rows.append(row)
    return rows


COUNT_HEADER = ["| regime | cells | variance ratio CI above 1 | CI below 1 | mean ratio range | peak backlog CI below 1 (rho 0.5 / 0.75 / 0.95) | "
                "peak backlog CI above 1 (0.5 / 0.75 / 0.95) | p99 backlog CI below 1 (0.75 / 0.95) | p99 backlog CI above 1 (0.75 / 0.95) |",
                "|---|---|---|---|---|---|---|---|---|"]


def write_md(meta, counts, cells, path, counts_by_lf=None):
    L = ["# M1 factorial sweep: TTL phase assignment under on-demand refill\n",
         f"Generated by experiments/run_m1_phase_factorial.py in {meta['elapsed_s']:.0f} s. N = {meta['N']} keys, stable load "
         f"{meta['lam']:.0f} req/tick, T = {meta['T']} analysed ticks, seeds {meta['seeds']}, common random numbers across regimes. "
         f"Ratios are per-seed ratios against `{meta['reference']}` (same seed, same request sequence), mean over seeds with a 95% "
         "t-interval across seeds. Pooler capacity = ceil(reference mean backend rate / rho). At rho = 0.5 most backlogs are zero, "
         "so backlog ratios there are close to undefined (a zero reference is replaced by 1).\n",
         "## Summary over all cells (L_f x R x s)\n"] + COUNT_HEADER + _count_rows(counts)
    for lf, cnt in (counts_by_lf or {}).items():
        L += ["", f"## Summary for L_f = {lf} (R x s)\n"] + COUNT_HEADER + _count_rows(cnt)
    L += ["", "## Variance ratio against jitter J = 4, per cell (mean [95% CI])\n",
          "| L_f | R | s | " + " | ".join(n for n in REGIMES if n != meta["reference"]) + " |",
          "|---|---|---|" + "---|" * (len(REGIMES) - 1)]
    for c in cells:
        row = [str(c["Lf"]), str(c["R"]), str(c["s"])]
        for n in REGIMES:
            if n == meta["reference"]:
                continue
            v = c["regimes"][n]["var_over_ref"]
            row.append(f"{v['mean']:.3f} [{v['lo']:.3f}, {v['hi']:.3f}]")
        L.append("| " + " | ".join(row) + " |")
    L += ["", "## Peak pooler backlog against jitter J = 4 at rho = 0.75, per cell (mean ratio)\n",
          "| L_f | R | s | " + " | ".join(n for n in REGIMES if n != meta["reference"]) + " |",
          "|---|---|---|" + "---|" * (len(REGIMES) - 1)]
    for c in cells:
        row = [str(c["Lf"]), str(c["R"]), str(c["s"])]
        for n in REGIMES:
            if n == meta["reference"]:
                continue
            row.append(f"{c['regimes'][n]['backlog']['0.75']['peak_over_ref'][0]:.2f}")
        L.append("| " + " | ".join(row) + " |")
    L.append("")
    path.write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
