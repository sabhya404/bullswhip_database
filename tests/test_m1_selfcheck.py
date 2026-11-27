"""
m1_selfcheck.py - checks the M1 simulator against closed forms and invariants; writes m1_selfcheck.md.

    python m1_selfcheck.py            # full run
    python m1_selfcheck.py --quick    # smaller samples (smoke test)

PASS / FAIL are gated by a tolerance fixed in this file; INFO rows are reported only.
"""
from __future__ import annotations
import sys
from pathlib import Path
_SRC = Path(__file__).resolve().parent.parent / 'src'
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))


import argparse
import sqlite3
import time

import numpy as np

import ampmetric as am
import m1sim as m

RESULTS = []


def record(tid, desc, observed, expected, tol, kind="rel", gate=True):
    if kind == "rel":
        err = abs(observed / expected - 1.0) if expected else abs(observed)
        ok = err <= tol
    elif kind == "abs":
        err = abs(observed - expected)
        ok = err <= tol
    elif kind == "lt":
        err = observed - expected
        ok = observed < expected
    elif kind == "gt":
        err = expected - observed
        ok = observed > expected
    else:
        raise ValueError(kind)
    RESULTS.append(dict(id=tid, desc=desc, observed=float(observed), expected=float(expected), tol=tol, kind=kind,
                        err=float(err), status=("PASS" if ok else "FAIL") if gate else "INFO"))


def fano(x, delta=1):
    w = am.window_counts(x, delta)
    return w.var(ddof=1) / w.mean()


def s1_refresh_closed_forms(quick):
    """Scheduled refresh reproduces closed form P6 for the three regimes (pooler transparent)."""
    T = 40_000 if quick else 400_000
    for N, R in ((100, 10), (103, 10)):
        for regime, key in (("identical", "correlated"), ("random", "random"), ("staggered", "balanced")):
            res = m.simulate(m.Workload("stable"), m.CacheCfg(mode="refresh", n_keys=N, ttl=R, regime=regime),
                             m.PoolerCfg(None), T, seed=11, warmup=400)
            x = res["L2"].astype(float)
            kn = am.refill_known(N, R, key)
            tid = f"S1.N{N}.R{R}.{regime}"
            record(tid + ".mean", f"mean refills per tick ({regime}, N={N}, R={R})", x.mean(), kn["mean"], 0.005)
            if kn["var"] == 0:
                record(tid + ".var", f"variance is zero ({regime}, N={N}, R={R})", x.var(ddof=1), 0.0, 1e-9, kind="abs")
            else:
                record(tid + ".var", f"per-tick variance ({regime}, N={N}, R={R})", x.var(ddof=1), kn["var"], 0.03)
    # ordering of the three regimes at Delta = 1 (N = 103 is not a multiple of R)
    v = {}
    for regime in ("identical", "random", "staggered"):
        res = m.simulate(m.Workload("stable"), m.CacheCfg(mode="refresh", n_keys=103, ttl=10, regime=regime),
                         m.PoolerCfg(None), T, seed=12, warmup=400)
        v[regime] = res["L2"].astype(float).var(ddof=1)
    record("S1.order", "refill variance: identical > random > staggered",
           float(v["identical"] > v["random"] > v["staggered"]), 1.0, 0.0, kind="abs")


def s2_pooler_exact():
    """Pooler with capacity 20 behind a burst of 100 every 10 ticks releases 20,20,20,20,20,0,0,0,0,0 forever."""
    res = m.simulate(m.Workload("stable"), m.CacheCfg(mode="refresh", n_keys=100, ttl=10, regime="identical"),
                     m.PoolerCfg(20), 20_000, seed=3, warmup=400)
    L2, L3 = res["L2"].astype(float), res["L3"].astype(float)
    pattern = np.tile([20, 20, 20, 20, 20, 0, 0, 0, 0, 0], len(L3) // 10)
    record("S2.1", "released-per-tick pattern equals 20,20,20,20,20,0,0,0,0,0", float(np.array_equal(L3[: len(pattern)], pattern)),
           1.0, 0.0, kind="abs")
    st = am.pair_metrics(L2, L3, 1, cF2=0.0)
    record("S2.2", "pooler amplification ratio A = 100/900", st["A"], 100.0 / 900.0, 1e-9)
    record("S2.3", "pooler adjusted ratio R~ equals R (pass-through)", st["Rt"], st["R"], 1e-9)
    record("S2.4", "released never exceeds capacity", float(L3.max()), 20.0, 0.0, kind="abs")
    record("S2.5", "conservation: arrivals - released = change in backlog", float(L2.sum() - L3.sum()),
           float(res["backlog_end"] - res["backlog_start"]), 0.0, kind="abs")
    # at windows that are multiples of the cycle the released count is constant: long-window variance vanishes
    w = am.window_counts(L3, 10)
    record("S2.6", "released count per 10-tick window has zero variance", w.var(ddof=1), 0.0, 1e-9, kind="abs")


def s3_ondemand_renewal(quick):
    """On-demand mean backend load equals the renewal-reward formula (uniform popularity)."""
    T = 40_000 if quick else 150_000
    N, lam_tot, R, Lf = 200, 100.0, 20, 3
    lam = lam_tot / N
    q = 1 - np.exp(-lam)
    EW = (1 - q) / q                      # ticks from expiry to the first request tick
    cycle = R + Lf + EW
    expect = {True: N / cycle, False: N * (lam / q + (Lf - 1) * lam) / cycle}
    for regime in ("identical", "jitter", "staggered"):
        for coalesce in (True, False):
            cfg = m.CacheCfg(n_keys=N, zipf_s=0.0, ttl=R, regime=regime, fetch_latency=Lf, coalesce=coalesce)
            res = m.simulate(m.Workload("stable", lam=lam_tot), cfg, m.PoolerCfg(None), T, seed=21, warmup=2000)
            record(f"S3.{regime}.coalesce{coalesce}", f"mean backend requests per tick vs renewal formula ({regime}, coalesce={coalesce})",
                   res["L2"].mean(), expect[coalesce], 0.02)


def s4_pipeline_and_invariants(quick):
    T = 5_000 if quick else 12_000
    res = m.simulate(m.Workload("random"), m.CacheCfg(), m.PoolerCfg(40), T, seed=5)
    # SQLite path equals numpy path
    conn = sqlite3.connect(":memory:")
    m.store_run(conn, "r1", res)
    worst = 0.0
    for delta in (1, 8, 64):
        for row in am.sql_chain_metrics(conn, "r1", delta, T):
            ref = am.pair_metrics(res[f"L{row['layer'] - 1}"], res[f"L{row['layer']}"], delta)
            for key in ("G", "A", "R"):
                worst = max(worst, abs(row[key] / ref[key] - 1.0))
    record("S4.1", "SQL aggregates reproduce numpy G, A, R on simulator output (worst relative difference)", worst, 0.0, 1e-9, kind="abs")
    # telescoping across the pooler
    a12 = am.pair_metrics(res["L1"], res["L2"], 4)["A"]
    a23 = am.pair_metrics(res["L2"], res["L3"], 4)["A"]
    a13 = am.pair_metrics(res["L1"], res["L3"], 4)["A"]
    record("S4.2", "telescoping: A(1->2) x A(2->3) = A(1->3)", a12 * a23, a13, 1e-9)
    # adjusted ratio identity for a Poisson lookup stream: R~ = F_dn / (G F_up + 1 - G)
    up, dn, cF2 = m.pair_inputs(res, "cache")
    st = am.pair_metrics(up, dn, 1, cF2=cF2)
    ident = st["F_dn"] / (st["G"] * st["F_up"] + 1 - st["G"])
    record("S4.3", "R~ identity for Bernoulli thinning of the lookup stream", st["Rt"], ident, 1e-9)
    # conservation
    record("S4.4", "conservation: backend arrivals - released = change in backlog", float(res["L2"].sum() - res["L3"].sum()),
           float(res["backlog_end"] - res["backlog_start"]), 0.0, kind="abs")
    record("S4.5", "lookups equal client requests", float(np.array_equal(res["L0"], res["L1"])), 1.0, 0.0, kind="abs")
    # determinism
    a = m.simulate(m.Workload("stable"), m.CacheCfg(), m.PoolerCfg(40), 3000, seed=9)
    b = m.simulate(m.Workload("stable"), m.CacheCfg(), m.PoolerCfg(40), 3000, seed=9)
    c = m.simulate(m.Workload("stable"), m.CacheCfg(), m.PoolerCfg(40), 3000, seed=10)
    record("S4.6", "same seed gives identical series", float(all(np.array_equal(a[k], b[k]) for k in ("L0", "L2", "L3"))), 1.0, 0.0,
           kind="abs")
    record("S4.7", "different seed gives a different series", float(not np.array_equal(a["L2"], c["L2"])), 1.0, 0.0, kind="abs")
    # backlog_max must reflect only the analysed span [warmup:], not the initial cold-start warmup spike
    b = a["backlog_start"]
    peak_span = b
    for x in a["L2"]:
        b += int(x)
        b -= 40 if b > 40 else b
        if b > peak_span:
            peak_span = b
    record("S4.8", "backlog_max reflects analysed span only (excludes warmup spike)", float(a["backlog_max"]), float(peak_span), 0.0, kind="abs")


def s5_behaviour(quick):
    """Direction checks on the default on-demand cache (Zipf popularity); two seeds each."""
    T = 15_000 if quick else 30_000
    for seed in (31, 32):
        base = {}
        for name, kw in (("identical", dict(regime="identical")), ("jitter", dict(regime="jitter")),
                         ("identical+coalesce", dict(regime="identical", coalesce=True)),
                         ("identical+xfetch", dict(regime="identical", xfetch=True))):
            res = m.simulate(m.Workload("stable"), m.CacheCfg(**kw), m.PoolerCfg(None), T, seed=seed)
            base[name] = res["L2"].astype(float)
        record(f"S5.coalesce.seed{seed}", "coalescing lowers mean backend load", base["identical+coalesce"].mean(),
               base["identical"].mean(), 0.0, kind="lt")
        record(f"S5.coalesce.var.seed{seed}", "coalescing lowers backend Fano factor at one tick", fano(base["identical+coalesce"]),
               fano(base["identical"]), 0.0, kind="lt")
        record(f"S5.sync.seed{seed}", "identical TTLs give a higher backend Fano factor than jittered TTLs (duplicates present)",
               fano(base["identical"]), fano(base["jitter"]), 0.0, kind="gt")
        record(f"S5.xfetch.seed{seed}", "probabilistic early refresh lowers the backend Fano factor versus identical TTLs",
               fano(base["identical+xfetch"]), fano(base["identical"]), 0.0, kind="lt")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    s1_refresh_closed_forms(args.quick)
    s2_pooler_exact()
    s3_ondemand_renewal(args.quick)
    s4_pipeline_and_invariants(args.quick)
    s5_behaviour(args.quick)
    counts = {s: sum(r["status"] == s for r in RESULTS) for s in ("PASS", "FAIL", "INFO")}
    lines = ["# M1 simulator self-check\n", f"{counts['PASS']} passed, {counts['FAIL']} failed, {counts['INFO']} informational "
             f"({time.time() - t0:.0f} s)\n", "| id | check | observed | expected | tolerance | status |", "|---|---|---|---|---|---|"]
    for r in RESULTS:
        lines.append(f"| {r['id']} | {r['desc']} | {r['observed']:.5g} | {r['expected']:.5g} | {r['kind']} {r['tol']:g} | {r['status']} |")
    out_dir = Path(__file__).resolve().parent.parent / "results" / "simulation"
    out_dir.mkdir(parents=True, exist_ok=True)
    open(out_dir / "m1_selfcheck.md", "w").write("\n".join(lines) + "\n")
    print(counts)
    for r in RESULTS:
        if r["status"] == "FAIL":
            print("FAIL", r["id"], r["desc"], f"observed={r['observed']:.5g} expected={r['expected']:.5g}")


if __name__ == "__main__":
    main()
