"""
validate.py - runs the Weeks 4-7 validation plan (V1-V9) and writes validation_results.md/json.

    python validate.py            # full run (a few minutes)
    python validate.py --quick    # smaller samples, for a smoke test

Status codes:  PASS / FAIL = gated by a pre-set tolerance;  INFO = reported, not gated.
"""
from __future__ import annotations
import sys
from pathlib import Path
_SRC = Path(__file__).resolve().parent.parent / 'src'
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))


import argparse
import json
import sqlite3
import time

import numpy as np

import ampmetric as am
import ampsim as sim

RESULTS: list[dict] = []


def record(tid, desc, observed, expected, tol, kind="rel", gate=True):
    """kind='rel': |obs/exp - 1| <= tol ; 'abs': |obs - exp| <= tol ; 'ge': obs >= expected - tol ; 'le': obs <= expected + tol"""
    if kind == "rel":
        err = abs(observed / expected - 1.0) if expected != 0 else abs(observed)
        ok = err <= tol
    elif kind == "abs":
        err = abs(observed - expected)
        ok = err <= tol
    elif kind == "ge":
        err = expected - observed
        ok = observed >= expected - tol
    elif kind == "le":
        err = observed - expected
        ok = observed <= expected + tol
    else:
        raise ValueError(kind)
    status = ("PASS" if ok else "FAIL") if gate else "INFO"
    RESULTS.append(dict(id=tid, desc=desc, observed=float(observed), expected=float(expected), tol=tol, kind=kind,
                        err=float(err), status=status))


def scale(quick, full, small):
    return small if quick else full


# ----------------------------------------------------------------------------- V1 identities


def v1_identities(rng, quick):
    n = scale(quick, 400_000, 60_000)
    u = rng.poisson(20, n).astype(float)

    # U1 scale invariance under deterministic fan-out
    m = am.pair_metrics(u, 3 * u, 1)
    record("V1.1", "deterministic fan-out x3: R unchanged (=1)", m["R"], 1.0, 1e-9)
    record("V1.2", "deterministic fan-out x3: A scales by f^2 (=9)", m["A"], 9.0, 1e-9)
    record("V1.3", "deterministic fan-out x3: G = 3", m["G"], 3.0, 1e-9)

    # U2 telescoping over three layers
    l1 = sim.fanout(u, "poisson", rng, f=2.0)[0]
    l2 = sim.fanout(l1, "bernoulli", rng, m=0.5)[0]
    a01, a12, a02 = (am.pair_metrics(x, y, 1) for x, y in ((u, l1), (l1, l2), (u, l2)))
    record("V1.4", "telescoping: A01*A12 = A02", a01["A"] * a12["A"], a02["A"], 1e-9)
    record("V1.5", "telescoping: R01*R12 = R02", a01["R"] * a12["R"], a02["R"], 1e-9)

    # U3 pure delay does not change A or R (stationary series)
    d = rng.poisson(20, n + 7).astype(float)
    base = am.pair_metrics(d[7:], d[7:], 1)
    lag = am.pair_metrics(d[7:], d[:-7], 1)
    record("V1.6", "pure 7-tick delay leaves A unchanged (=1)", lag["A"], 1.0, 0.01)
    record("V1.7", "pure 7-tick delay leaves R unchanged (=1)", lag["R"], base["R"], 0.01)

    # U4 Poisson: Fano flat across the window ladder, SCV = 1/(lambda*delta)
    lam, big = 5.0, rng.poisson(5.0, scale(quick, 2_000_000, 400_000)).astype(float)
    worst = 0.0
    for delta in (1, 2, 5, 10, 50, 100):
        w = am.window_counts(big, delta)
        worst = max(worst, abs(w.var(ddof=1) / w.mean() - 1.0))
    record("V1.8", "Poisson Fano factor = 1 at every window (worst deviation)", worst, 0.0, 0.03, kind="abs")

    # U5 deseasonalising removes a deterministic periodic profile
    T, period = scale(quick, 400_000, 100_000), 100
    rate = 20 * (1 + 0.5 * np.sin(2 * np.pi * np.arange(T) / period))
    x = rng.poisson(rate).astype(float)
    raw = am.window_counts(x, 1)
    des = am.window_counts(am.deseasonalize(x, period), 1)
    record("V1.9", "periodic Poisson: raw Fano is inflated by the seasonal swing (>2)", raw.var(ddof=1) / raw.mean(), 2.0,
           0.0, kind="ge", gate=True)
    record("V1.10", "periodic Poisson: deseasonalised Fano = 1", des.var(ddof=1) / des.mean(), 1.0, 0.04)

    # U6 SQLite path equals numpy path
    conn = sqlite3.connect(":memory:")
    am.sql_init(conn)
    nn = 20_000
    series = {0: u[:nn], 1: l1[:nn], 2: l2[:nn]}
    am.sql_store(conn, "run1", series)
    worst = 0.0
    for delta in (1, 5, 25):
        sq = am.sql_chain_metrics(conn, "run1", delta, nn)
        for row in sq:
            up, dn = series[row["layer"] - 1], series[row["layer"]]
            ref = am.pair_metrics(up, dn, delta)
            for key in ("G", "A", "R"):
                worst = max(worst, abs(row[key] / ref[key] - 1.0))
    record("V1.11", "SQL aggregates reproduce numpy G, A, R (worst relative difference)", worst, 0.0, 1e-9, kind="abs")


# ----------------------------------------------------------------------------- V2-V5 known answers


def v2_lee_thm1(rng, quick):
    n = scale(quick, 1_000_000, 200_000)
    for rho in (0.3, 0.6, 0.9):
        for v in (0, 1, 3):
            D = sim.ar1(n, rho, 1.0, 50.0, rng)
            z = sim.lee_orders(D, rho, v)
            obs = z.var(ddof=1) / D.var(ddof=1)
            record(f"V2.rho{rho}.v{v}", f"Lee Thm 1 variance ratio (rho={rho}, v={v})", obs, am.lee_thm1_ratio(rho, v), 0.03)


def v3_chen(rng, quick):
    n = scale(quick, 2_000_000, 400_000)
    D = rng.normal(100, 10, n)
    for L in (1, 2, 4):
        for p in (3, 5, 10):
            q = sim.chen_stage(D, L, p)
            record(f"V3.L{L}.p{p}", f"Chen single-stage ratio equals bound at zero safety stock (L={L}, p={p})",
                   q.var(ddof=1) / D.var(ddof=1), am.chen_bound(L, p), 0.015)
    for name, Ls, ps in (("distinct p", (2, 3), (5, 7)), ("equal p", (2, 3), (5, 5)), ("three stages", (1, 2, 3), (3, 5, 7))):
        x = D
        for L, p in zip(Ls, ps):
            x = sim.chen_stage(x, L, p)
        obs = x.var(ddof=1) / D.var(ddof=1)
        record(f"V3.chain.{name}", f"multi-stage ratio matches exact filter-norm formula ({name})", obs,
               am.chen_chain_exact(Ls, ps), 0.03)
        record(f"V3.bound.{name}", f"multi-stage ratio >= product of single-stage bounds ({name})", obs,
               am.chen_chain_bound(Ls, ps), 0.03, kind="ge")


def v4_lee_thm3(rng, quick):
    N, R, m, s = 23, 5, 20.0, 4.0
    T = scale(quick, 2_000_000, 400_000)
    vars_ = {}
    for regime in ("correlated", "random", "balanced"):
        z = sim.batching_orders(N, R, m, s, T, regime, rng)
        vars_[regime] = z.var(ddof=1)
        record(f"V4.{regime}", f"Lee Thm 3 total-order variance, {regime} ordering", vars_[regime],
               am.lee_thm3_var(N, R, m, s**2, regime), 0.03)
        record(f"V4.mean.{regime}", f"mean total orders = N m ({regime})", z.mean(), N * m, 0.01)
    record("V4.order", "ordering correlated >= random >= balanced", float(vars_["correlated"] >= vars_["random"] >= vars_["balanced"]),
           1.0, 0.0, kind="abs")


def v5_refill(rng, quick):
    T = scale(quick, 1_000_000, 200_000)
    for N, R in ((23, 5), (100, 10), (64, 8)):
        for regime in ("correlated", "random", "balanced"):
            x = sim.refill_counts(N, R, T, regime, rng)
            kn = am.refill_known(N, R, regime)
            tid = f"V5.N{N}.R{R}.{regime}"
            if kn["var"] == 0:
                record(tid, f"refill variance is zero (N={N}, R={R}, {regime})", x.var(ddof=1), 0.0, 1e-9, kind="abs")
            else:
                record(tid, f"refill per-tick variance (N={N}, R={R}, {regime})", x.var(ddof=1), kn["var"], 0.02)
                w = am.window_counts(x, 1)
                record(tid + ".F", f"refill Fano factor (N={N}, R={R}, {regime})", w.var(ddof=1) / w.mean(), kn["F"], 0.02)


# ----------------------------------------------------------------------------- V6 fan-out null


def v6_fanout(rng, quick):
    n = scale(quick, 2_000_000, 400_000)
    ups = {"poisson upstream": rng.poisson(20, n).astype(float),
           "overdispersed upstream": sim.cox_poisson(n, 20.0, 0.5, 0.8, rng)}
    kinds = [("deterministic f=3", "deterministic", dict(f=3.0)), ("bernoulli m=0.3", "bernoulli", dict(m=0.3)),
             ("poisson f=2", "poisson", dict(f=2.0)), ("geometric f=2", "geometric", dict(f=2.0))]
    for uname, up in ups.items():
        for kname, kind, kw in kinds:
            dn, cF2 = sim.fanout(up, kind, rng, **kw)
            for delta in (1, 10):
                u, d = am.window_counts(up, delta), am.window_counts(dn, delta)
                st = am.pair_stats(u, d, cF2)
                pred = am.fanout_null_R(cF2, st["F_up"])
                record(f"V6.{uname.split()[0]}.{kname}.d{delta}", f"R equals fan-out null 1+cF2/F_up ({uname}, {kname}, delta={delta})",
                       st["R"], pred, 0.03)
                record(f"V6.{uname.split()[0]}.{kname}.d{delta}.Rt", f"adjusted ratio R~ = 1 ({uname}, {kname}, delta={delta})",
                       st["Rt"], 1.0, 0.03)


# ----------------------------------------------------------------------------- V7 queueing null


def v7_queue(rng, quick):
    """What a plain queue does to a stream. Time unit = mean service time. Three separate facts:
    (a) the QNA linking equation predicts the SCV of inter-departure times;
    (b) long-window departure counts keep the arrival index of dispersion (flow conservation);
    (c) at short/intermediate windows the server reshapes variability (smooths if regular, amplifies if variable)."""
    n = scale(quick, 3_000_000, 800_000)
    ca2 = {"M": 1.0, "D": 0.0, "E4": 0.25}
    cs2 = {"M": 1.0, "D": 0.0, "H2": 4.0}
    ladder = (1, 3, 10, 30, 100, 300, 1000, 3000)
    curves = {}
    for arr, srv in [("M", "M"), ("M", "D"), ("M", "H2"), ("E4", "M"), ("E4", "H2")]:
        for rho in (0.3, 0.6, 0.9):
            dep = sim.gg1_departure_times(n, arr, srv, rho, rng)
            iat = np.diff(dep[int(0.05 * n):])
            scv = iat.var() / iat.mean() ** 2
            pred = am.qna_linking_scv(rho, cs2[srv], ca2[arr])
            tol = 0.06 if arr == "M" else 0.25
            record(f"V7a.{arr}/{srv}/1.rho{rho}", f"inter-departure SCV vs linking equation {pred:.3f} ({arr}/{srv}/1, rho={rho})",
                   scv, pred, tol)
            fan = {}
            for W in ladder:
                c = np.bincount((dep // W).astype(np.int64))[3:-1].astype(float)
                fan[W] = c.var(ddof=1) / c.mean()
            curves[(arr, srv, rho)] = fan
            if rho <= 0.6:  # windows of 3000 service times are far beyond the busy-period scale here
                record(f"V7b.{arr}/{srv}/1.rho{rho}", f"long-window (3000) departure Fano equals arrival value {ca2[arr]} ({arr}/{srv}/1, rho={rho})",
                       fan[3000], max(ca2[arr], 1e-9) if ca2[arr] > 0 else 1e-9, 0.12, kind="rel" if ca2[arr] > 0 else "abs")
    smooth = min(curves[("M", "D", 0.9)].values())
    amplify = max(curves[("M", "H2", 0.9)].values())
    record("V7c.1", "M/D/1 at rho=0.9 smooths: minimum departure Fano over the ladder (arrivals = 1) <= 0.2", smooth, 0.2, 0.0, kind="le")
    record("V7c.2", "M/H2/1 at rho=0.9 amplifies: maximum departure Fano over the ladder (arrivals = 1) >= 2", amplify, 2.0, 0.0, kind="ge")
    for key in (("M", "D", 0.9), ("M", "H2", 0.9)):
        for W in ladder:
            record(f"V7d.{key[0]}/{key[1]}/1.rho{key[2]}.W{W}", f"departure Fano at window {W} service times ({key[0]}/{key[1]}/1, rho={key[2]})",
                   curves[key][W], 1.0, 0.0, kind="abs", gate=False)


def v7e_ordering_closure(rng, quick):
    """Ordering policies amplify at the decision period but conserve long-window variance (orders telescope)."""
    n = scale(quick, 2_000_000, 600_000)
    D = rng.normal(100, 10, n)
    q = sim.chen_stage(D, 2, 5)
    u, d = D[6:], q  # aligned lengths irrelevant for windowed variance ratios
    for delta in (1, 5, 25, 125, 500):
        m = am.pair_metrics(u, d, delta)
        if delta == 1:
            record("V7e.1", "ordering policy amplifies at the decision period (A = Chen bound, L=2, p=5)", m["A"], am.chen_bound(2, 5), 0.02)
        else:
            record(f"V7e.d{delta}", f"A at window {delta} (conservation drives it to 1 at long windows)", m["A"], 1.0, 0.0, kind="abs", gate=False)
    record("V7e.2", "ordering policy conserves long-window variance (A at window 500 within 10% of 1)",
           am.pair_metrics(u, d, 500)["A"], 1.0, 0.10)


# ----------------------------------------------------------------------------- V8/V9 estimator


def v8_coverage(rng, quick):
    reps, n, B = scale(quick, 150, 40), 3000, 300
    rho, v = 0.6, 1
    true_A = am.lee_thm1_ratio(rho, v)
    cover, amp = 0, 0
    for _ in range(reps):
        D = sim.ar1(n + 1, rho, 1.0, 50.0, rng)
        z = sim.lee_orders(D, rho, v)
        u, d = D[1:], z
        ci = am.bootstrap_ci(u, d, B=B, rng=rng)
        lo, hi = ci["A"]
        cover += lo <= true_A <= hi
        amp += am.classify(lo, hi) == "amplifies"
    record("V8.1", f"95% block-bootstrap CI coverage of A (true A = {true_A:.3f}, {reps} reps)", cover / reps, 0.95, 0.05, kind="ge")
    record("V8.2", "power: real amplification (A about 2.4) is detected", amp / reps, 0.95, 0.05, kind="ge")


def v9_false_positive(rng, quick):
    reps, n, B = scale(quick, 100, 30), 4000, 300
    scenarios = {
        "deterministic x3": lambda up: (3 * up, 0.0, "R"),
        "pure 5-tick delay": lambda up: (np.roll(up, 5), 0.0, "R"),
        "bernoulli thinning m=0.3": lambda up: (sim.fanout(up, "bernoulli", rng, m=0.3)[0], 0.7 / 0.3, "Rt"),
        "poisson fan-out f=2": lambda up: (sim.fanout(up, "poisson", rng, f=2.0)[0], 0.5, "Rt"),
    }
    for name, make in scenarios.items():
        fp, fp_plain = 0, 0
        for _ in range(reps):
            up = rng.poisson(20, n).astype(float)
            dn, cF2, key = make(up)
            ci = am.bootstrap_ci(up, dn, cF2=cF2 if key == "Rt" else None, B=B, rng=rng)
            fp += am.classify(*ci[key]) == "amplifies"
            fp_plain += am.classify(*ci["R"]) == "amplifies"
        record(f"V9.{name}", f"false-positive rate of the decision rule on a null pipeline ({name}, uses {key})", fp / reps, 0.0, 0.10,
               kind="le")
        if key == "Rt":
            record(f"V9.{name}.plainR", f"for contrast: false-positive rate if raw R were used ({name})", fp_plain / reps, 0.0, 0.10,
                   kind="le", gate=False)
    # precision: CI half-width of R~ versus number of windows
    for T in (500, 2000, 8000):
        hw = []
        for _ in range(scale(quick, 40, 15)):
            up = rng.poisson(20, T).astype(float)
            dn, cF2 = sim.fanout(up, "bernoulli", rng, m=0.3)
            lo, hi = am.bootstrap_ci(up, dn, cF2=cF2, B=B, rng=rng)["Rt"]
            hw.append((hi - lo) / 2)
        record(f"V9.width.T{T}", f"median 95% CI half-width of R~ with {T} windows (null pipeline)", float(np.median(hw)), 0.0, 1.0,
               kind="abs", gate=False)


def v11_retries(rng, quick):
    """M2 closed form for mean retry amplification, checked against an explicit nested-retry simulation."""
    n = scale(quick, 200_000, 50_000)
    for a, r in ((3, 3), (3, 5), (2, 4)):
        for f in (0.3, 0.6, 0.9, 0.99):
            _, att = sim.nested_retries(n, a, r, f, rng)
            record(f"V11.a{a}.r{r}.f{f}", f"mean attempts at the bottom, {r} layers x {a} attempts, failure prob {f}",
                   att.mean(), am.retry_mean_gain(a, r, f), 0.03)
    record("V11.cap", "worst case (failure prob -> 1): gain approaches a**r = 243 for a=3, r=5", am.retry_mean_gain(3, 5, 0.999999), 243.0, 0.01)


def v10_lift(rng, quick):
    """Mechanism lift between two policies with known single-stage bounds."""
    n = scale(quick, 20_000, 10_000)
    D = rng.normal(100, 10, n)
    on = sim.chen_stage(D, 4, 3)
    off = sim.chen_stage(D, 1, 10)
    true = am.chen_bound(4, 3) / am.chen_bound(1, 10)
    r = am.lift_ci(D[4:], on, D[11:], off, stat="A", B=300, rng=rng)
    record("V10.1", f"mechanism-lift point estimate equals ratio of bounds ({true:.2f})", r["lift"], true, 0.04)
    record("V10.2", "mechanism-lift CI covers the true ratio", float(r["lo"] <= true <= r["hi"]), 1.0, 0.0, kind="abs")
    record("V10.3", "mechanism-lift CI excludes 1", float(r["lo"] > 1.0), 1.0, 0.0, kind="abs")


# ----------------------------------------------------------------------------- driver


def write_report(elapsed, out_dir=None):
    out_dir = Path(out_dir) if out_dir else Path(__file__).resolve().parent.parent / "results" / "simulation"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "validation_results.json", "w") as fh:
        json.dump(RESULTS, fh, indent=1)
    counts = {s: sum(r["status"] == s for r in RESULTS) for s in ("PASS", "FAIL", "INFO")}
    lines = [f"# Validation results\n", f"{counts['PASS']} passed, {counts['FAIL']} failed, {counts['INFO']} informational "
             f"({elapsed:.0f} s)\n", "| id | check | observed | expected | tolerance | status |", "|---|---|---|---|---|---|"]
    for r in RESULTS:
        lines.append(f"| {r['id']} | {r['desc']} | {r['observed']:.4g} | {r['expected']:.4g} | {r['kind']} {r['tol']:g} | {r['status']} |")
    with open(out_dir / "validation_results.md", "w") as fh:
        fh.write("\n".join(lines) + "\n")
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--seed", type=int, default=20261008)
    ap.add_argument("--out-dir", default=None,
                    help="where to write validation_results.{json,md} (default results/simulation; the paper's copy is results_v3/simulation)")
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)
    t0 = time.time()
    for fn in (v1_identities, v2_lee_thm1, v3_chen, v4_lee_thm3, v5_refill, v6_fanout, v7_queue, v7e_ordering_closure,
               v8_coverage, v9_false_positive, v10_lift, v11_retries):
        t1 = time.time()
        fn(rng, args.quick)
        print(f"{fn.__name__:<22} done in {time.time() - t1:5.1f}s", flush=True)
    counts = write_report(time.time() - t0, args.out_dir)
    print(counts)
    for r in RESULTS:
        if r["status"] == "FAIL":
            print("FAIL", r["id"], r["desc"], f"observed={r['observed']:.4g} expected={r['expected']:.4g}")


if __name__ == "__main__":
    main()
