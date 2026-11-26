"""
run_m1_matrix.py - the Weeks 6-11 M1 experiment matrix.

Part A  scheduled refresh (closed form P6): identical / random / staggered refill phases.
Part B  on-demand cache: 6 policies x 3 workloads x 2 popularity settings x 3 seeds.

Outputs: m1_results.md, m1_results.json, m1_curves.png, m1_demo.sqlite (per-tick counts of a few demo runs).

    python run_m1_matrix.py            # full matrix (about 10 minutes on one core)
    python run_m1_matrix.py --quick    # small smoke test
"""
from __future__ import annotations
import sys
from pathlib import Path
_SRC = Path(__file__).resolve().parent.parent / 'src'
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))


import argparse
import json
import os
import sqlite3
import sys
import time
from collections import defaultdict
from typing import Optional

import numpy as np

import ampmetric as am
import m1sim as m

POLICIES = {
    "identical": dict(regime="identical"),
    "jitter": dict(regime="jitter"),
    "staggered": dict(regime="staggered"),
    "identical+coalesce": dict(regime="identical", coalesce=True),
    "identical+xfetch": dict(regime="identical", xfetch=True),
    "staggered+coalesce": dict(regime="staggered", coalesce=True),
}
WORKLOADS = ("stable", "random", "periodic")
POPULARITY = {"zipf": 1.0, "uniform": 0.0}
LADDER = (1, 2, 4, 8, 16, 32, 64, 128, 256)
CI_DELTAS = (1, 8, 64)
EPS = 0.05


def log(msg):
    print(msg, flush=True)


def series_for(res, pair, period):
    up, dn, cF2 = m.pair_inputs(res, pair)
    if period:
        up, dn = am.deseasonalize(up, period), am.deseasonalize(dn, period)
    return up, dn, cF2


def curve(res, pair, period):
    """Point estimates of R~ (and R, F_dn) over the ladder for one layer pair."""
    up, dn, cF2 = m.pair_inputs(res, pair)
    out = []
    for d in LADDER:
        st = am.pair_metrics(up, dn, d, cF2=cF2, period=period)
        out.append({"delta": d, "Rt": st["Rt"], "R": st["R"], "F_dn": st["F_dn"], "F_up": st["F_up"], "G": st["G"], "A": st["A"]})
    return out


def part_a(T, seeds, rng):
    rows = []
    for N in (1000, 1013):
        for regime, key in (("identical", "correlated"), ("random", "random"), ("staggered", "balanced")):
            for seed in seeds:
                res = m.simulate(m.Workload("stable"), m.CacheCfg(mode="refresh", n_keys=N, ttl=40, regime=regime),
                                 m.PoolerCfg(40), T, seed=seed)
                L2, L3 = res["L2"].astype(float), res["L3"].astype(float)
                kn = am.refill_known(N, 40, key)
                st = am.pair_metrics(L2, L3, 1, cF2=0.0)
                f2 = {d: float(am.window_counts(L2, d).var(ddof=1) / am.window_counts(L2, d).mean()) for d in LADDER}
                f3 = {d: float(am.window_counts(L3, d).var(ddof=1) / am.window_counts(L3, d).mean()) for d in LADDER}
                rows.append({"N": N, "regime": regime, "seed": seed, "mean_L2": float(L2.mean()), "F2_1": f2[1], "F2_pred": kn["F"],
                             "F3_1": f3[1], "pooler_A": st["A"], "pooler_R": st["R"], "backlog_max": res["backlog_max"],
                             "F2_curve": f2, "F3_curve": f3})
        log(f"  part A N={N} done")
    return rows


def part_b(T, seeds, quick, rng, demo_conn=None):
    results = []
    total = len(WORKLOADS) * len(POPULARITY) * len(POLICIES) * len(seeds)
    n = 0
    t0 = time.time()
    for wname in WORKLOADS:
        wl = m.Workload(wname)
        period = wl.period if wname == "periodic" else None
        for pname, zs in POPULARITY.items():
            for polname, kw in POLICIES.items():
                for seed in seeds:
                    cfg = m.CacheCfg(zipf_s=zs, **kw)
                    res = m.simulate(wl, cfg, m.PoolerCfg(40), T, seed=seed)
                    rec = {"workload": wname, "popularity": pname, "policy": polname, "seed": seed,
                           "mean_L1": float(res["L1"].mean()), "mean_L2": float(res["L2"].mean()), "mean_L3": float(res["L3"].mean()),
                           "miss_frac": float(res["miss_req"].sum() / res["L1"].sum()), "backlog_max": int(res["backlog_max"]),
                           "curves": {p: curve(res, p, period) for p in ("cache", "pooler", "chain")}}
                    ci = {}
                    for pair in ("cache", "pooler"):
                        up, dn, cF2 = m.pair_inputs(res, pair)
                        rows = am.analyze_pair(up, dn, CI_DELTAS, cF2=cF2, period=period, B=100 if not quick else 40,
                                               rng=np.random.default_rng(seed))
                        ci[pair] = [{k: float(v) for k, v in r.items() if k in ("delta", "Rt", "Rt_lo", "Rt_hi", "R", "R_lo", "R_hi")} for r in rows]
                    rec["ci"] = ci
                    if seed == seeds[0]:
                        rec["_series"] = (res, period)  # kept in memory for lift computation
                    results.append(rec)
                    if demo_conn is not None and wname == "stable" and pname == "zipf" and seed == seeds[0]:
                        short = m.simulate(wl, cfg, m.PoolerCfg(40), 12800, seed=seed)
                        short["meta"]["label"] = f"{polname}|{wname}|{pname}"
                        m.store_run(demo_conn, f"r{len(POLICIES) and list(POLICIES).index(polname) + 1}", short)
                    n += 1
                    if n % 6 == 0:
                        log(f"  part B {n}/{total}  ({time.time() - t0:.0f}s)")
    return results


def lifts(results, B):
    """Lift of one policy over another at the window where the denominator's R~ peaks (seed-mean curve)."""
    comps = [("staggered", "jitter"), ("identical+coalesce", "jitter"), ("staggered+coalesce", "jitter"),
             ("identical+coalesce", "identical+xfetch"), ("staggered+coalesce", "identical+xfetch"),
             ("identical+xfetch", "jitter"), ("jitter", "identical")]
    idx = defaultdict(dict)
    for r in results:
        idx[(r["workload"], r["popularity"])].setdefault(r["policy"], []).append(r)
    out = []
    for (wname, pname), pol in idx.items():
        for num, den in comps:
            dcurve = np.mean([[c["Rt"] for c in r["curves"]["cache"]] for r in pol[den]], axis=0)
            k = int(np.nanargmax(dcurve))
            delta = LADDER[k]
            a, b = [r for r in pol[num] if "_series" in r][0], [r for r in pol[den] if "_series" in r][0]
            (res_a, period), (res_b, _) = a["_series"], b["_series"]
            ua, da, ca = series_for(res_a, "cache", period)
            ub, db, cb = series_for(res_b, "cache", period)
            ci = am.lift_ci(am.window_counts(ua, delta), am.window_counts(da, delta), am.window_counts(ub, delta),
                            am.window_counts(db, delta), stat="Rt", cF2_on=ca, cF2_off=cb, B=B, rng=np.random.default_rng(7))
            out.append({"workload": wname, "popularity": pname, "num": num, "den": den, "delta": delta, **ci})
    return out


def write_report(partA, partB, lift_rows, elapsed, quick, out_md: Optional[Path] = None):
    lines = ["# M1 matrix results\n", (f"Generated in {elapsed:.0f} s{' (quick mode)' if quick else ''}." if elapsed else "Regenerated from the saved matrix output (m1_results.json).") + f" Windows: "
             f"{LADDER}. R~ is the fan-out-adjusted ratio of the cache layer (lookups -> backend requests).\n"]
    # Part A
    lines += ["## Part A: scheduled refresh versus closed form P6 (R = 40 ticks, pooler capacity 40)\n",
              "| N | regime | mean refills/tick | Fano at 1 tick (sim) | Fano at 1 tick (P6) | Fano of released at 1 tick | pooler A | peak backlog |",
              "|---|---|---|---|---|---|---|---|"]
    agg = defaultdict(list)
    for r in partA:
        agg[(r["N"], r["regime"])].append(r)
    for (N, regime), rs in agg.items():
        f = lambda key: np.mean([r[key] for r in rs])
        pa = np.nanmean([r["pooler_A"] for r in rs]) if not all(np.isnan(r["pooler_A"]) for r in rs) else float("nan")
        pa_txt = "n/a (no variance to compare)" if np.isnan(pa) else f"{pa:.3f}"
        lines.append(f"| {N} | {regime} | {f('mean_L2'):.2f} | {f('F2_1'):.3f} | {rs[0]['F2_pred']:.3f} | {f('F3_1'):.3f} | {pa_txt} | {f('backlog_max'):.0f} |")
    # Part B
    by = defaultdict(lambda: defaultdict(list))
    for r in results_iter(partB):
        by[(r["workload"], r["popularity"])][r["policy"]].append(r)
    for (wname, pname), pols in by.items():
        lines += [f"\n## Part B: {wname} workload, {pname} popularity\n",
                  "| policy | backend gain G | requests finding key expired | F of backend at 1 tick | backend variance per tick | peak R~ (window) | R~ at 1 / 8 / 64 ticks (95% CI, seed 1) | decision at peak (3 seeds) | pooler peak backlog |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for pol, rs in pols.items():
            G = np.mean([r["mean_L2"] / r["mean_L1"] for r in rs])
            miss = np.mean([r["miss_frac"] for r in rs])
            cur = np.mean([[c["Rt"] for c in r["curves"]["cache"]] for r in rs], axis=0)
            f1 = np.mean([r["curves"]["cache"][0]["F_dn"] for r in rs])
            k = int(np.nanargmax(cur))
            ci0 = rs[0]["ci"]["cache"]
            ci_txt = " / ".join(f"{c['Rt']:.2f} [{c['Rt_lo']:.2f}, {c['Rt_hi']:.2f}]" for c in ci0)
            # decision at the peak window per seed: use the CI window closest to the peak
            labels = []
            for r in rs:
                near = min(r["ci"]["cache"], key=lambda c: abs(np.log2(c["delta"]) - np.log2(LADDER[k])))
                labels.append(am.classify(near["Rt_lo"], near["Rt_hi"], EPS))
            dec = labels[0] if len(set(labels)) == 1 else "mixed"
            bl = np.mean([r["backlog_max"] for r in rs])
            var1 = np.mean([r["curves"]["cache"][0]["F_dn"] * r["mean_L2"] for r in rs])
            lines.append(f"| {pol} | {G:.3f} | {miss:.3f} | {f1:.2f} | {var1:.1f} | {cur[k]:.2f} ({LADDER[k]}) | {ci_txt} | {dec} | {bl:.0f} |")
    lines += ["\n## Mechanism lift at the window where the denominator peaks (seed 1, 95% block-bootstrap interval)\n",
              "| workload | popularity | numerator / denominator | window | R~ lift | 95% interval (seed 1) | R~ lift range over 3 seeds | absolute backend variance ratio (3 seeds) | beats denominator by 20% or more on R~ (upper end below 0.80) |",
              "|---|---|---|---|---|---|---|---|---|"]
    idx2 = defaultdict(lambda: defaultdict(dict))
    for rr in partB:
        idx2[(rr["workload"], rr["popularity"])][rr["policy"]][rr["seed"]] = rr
    for r in lift_rows:
        pol = idx2[(r["workload"], r["popularity"])]
        k = LADDER.index(r["delta"])
        rt, av = [], []
        for seed in pol[r["num"]]:
            a, b = pol[r["num"]][seed], pol[r["den"]][seed]
            rt.append(a["curves"]["cache"][k]["Rt"] / b["curves"]["cache"][k]["Rt"])
            va = a["curves"]["cache"][k]["F_dn"] * a["mean_L2"] * r["delta"]
            vb = b["curves"]["cache"][k]["F_dn"] * b["mean_L2"] * r["delta"]
            av.append(va / vb)
        lines.append(f"| {r['workload']} | {r['popularity']} | {r['num']} / {r['den']} | {r['delta']} | {r['lift']:.2f} | [{r['lo']:.2f}, {r['hi']:.2f}] | {min(rt):.2f} to {max(rt):.2f} | {min(av):.2f} to {max(av):.2f} | {'yes' if r['hi'] < 0.80 else 'no'} |")
    target = out_md or Path("m1_results.md")
    with open(target, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def results_iter(partB):
    return partB


def plot(partA, partB, out_png: Optional[Path] = None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))
    # panel a: scheduled refresh Fano of refills vs window (N = 1013)
    ax = axes[0]
    for regime, color in (("identical", "tab:red"), ("random", "tab:orange"), ("staggered", "tab:green")):
        rs = [r for r in partA if r["N"] == 1013 and r["regime"] == regime]
        y = np.mean([[r["F2_curve"][d] for d in LADDER] for r in rs], axis=0)
        ax.plot(LADDER, np.maximum(y, 1e-3), marker="o", color=color, label=regime)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_title("A. Scheduled refresh: Fano factor of refills\n(N = 1013 keys, R = 40 ticks)")
    ax.set_xlabel("window (ticks)")
    ax.set_ylabel("Fano factor")
    ax.axvline(40, color="grey", ls=":", lw=1)
    ax.legend()
    for ax, pname, title in ((axes[1], "zipf", "B. On-demand cache, Zipf popularity (stable load)"),
                             (axes[2], "uniform", "C. On-demand cache, uniform popularity (stable load)")):
        for pol in POLICIES:
            rs = [r for r in partB if r["workload"] == "stable" and r["popularity"] == pname and r["policy"] == pol]
            y = np.mean([[c["Rt"] for c in r["curves"]["cache"]] for r in rs], axis=0)
            ax.plot(LADDER, y, marker="o", ms=3, label=pol)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.axhline(1.0, color="black", lw=0.8)
        ax.set_title(title)
        ax.set_xlabel("window (ticks)")
        ax.set_ylabel("R~ (cache layer)")
    axes[1].legend(fontsize=7)
    fig.tight_layout()
    target_path = out_png or Path("m1_curves.png")
    fig.savefig(str(target_path), dpi=130)
    plt.close(fig)


def main():
    base_dir = Path(__file__).resolve().parent.parent
    sim_dir = base_dir / "results" / "simulation"
    fig_dir = base_dir / "results" / "figures"

    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--report-only", action="store_true", help="rewrite m1_results.md from m1_results.json")
    ap.add_argument("--out-dir", type=str, default=str(sim_dir), help="Directory to store JSON and MD results")
    ap.add_argument("--fig-dir", type=str, default=str(fig_dir), help="Directory to store figures")
    ap.add_argument("--seeds", type=int, nargs="+", default=[101, 102, 103], help="Random seeds to evaluate")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    fig_dir = Path(args.fig_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / "m1_results.json"
    md_path = out_dir / "m1_results.md"
    fig_path = fig_dir / "m1_curves.png"
    sqlite_path = out_dir / "m1_demo.sqlite"

    if args.report_only:
        if not json_path.exists():
            print(f"ERROR: {json_path} not found. Run without --report-only first.")
            return
        with open(json_path, encoding="utf-8") as f:
            d = json.load(f)
        partA, partB, lift_rows = d["partA"], d["partB"], d["lifts"]
        for r in partA:
            # JSON turns the integer window keys of the Fano curves into strings
            for key in ("F2_curve", "F3_curve"):
                r[key] = {int(k): v for k, v in r[key].items()}
        write_report(partA, partB, lift_rows, 0, False, out_md=md_path)
        plot(partA, partB, out_png=fig_path)
        print(f"Report-only mode: regenerated {md_path} and {fig_path} from {json_path}")
        return

    T = 8_192 if args.quick else 51_200
    seeds = tuple(args.seeds)
    t0 = time.time()
    rng = np.random.default_rng(0)
    if sqlite_path.exists():
        os.remove(sqlite_path)
    demo = sqlite3.connect(str(sqlite_path))
    log("Part A")
    partA = part_a(T, seeds, rng)
    log("Part B")
    partB = part_b(T, seeds, args.quick, rng, demo_conn=demo)
    demo.close()
    log("Lifts")
    lift_rows = lifts(partB, B=60 if args.quick else 150)
    for r in partB:
        r.pop("_series", None)
    
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"partA": partA, "partB": partB, "lifts": lift_rows}, f, indent=2)
    
    # Write report directly to md_path
    write_report(partA, partB, lift_rows, time.time() - t0, args.quick, out_md=md_path)
    # Remove old cwd file if exists
    if Path("m1_results.md").exists() and Path("m1_results.md").resolve() != md_path.resolve():
        try:
            Path("m1_results.md").unlink()
        except OSError:
            pass

    plot(partA, partB, out_png=fig_path)
    log(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()

