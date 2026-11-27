"""
run_rt_validation.py - False-positive rate and power of the R~ decision rule (review C-16, C-17; A3).

The earlier check (tests/test_validation_suite.py, V9) passed the true cF2 to the estimator, used one i.i.d. Poisson
upstream, 100 repetitions and the rule without the 5% margin, and had no power test. This study tests the rule the
paper and the real-stack tables use:

    decision "amplifies" if the 95% block-bootstrap interval of R~ lies above 1.05
    (a) at a single window (1 tick), and (b) at the run's own peak over the windows 1, 2, 4, 8, 16 ticks

under three ways of supplying cF2: the true value ("oracle"); estimated from the whole series and held fixed in the
bootstrap ("plug-in", what tb.py and m1sim do); re-estimated in every resample ("per-resample", fix for C-17).

Null pipelines (R~ = 1 by construction: independent per-request fan-out):
    upstream    Poisson(20) i.i.d.; AR(1)-Cox (rate 20 (1 + 0.5 x_t), x AR(1) with rho 0.9); two-state MMPP (rates 10 / 30,
                switching probability 0.02 per tick)
    mechanism   Bernoulli thinning m = 0.3 and m = 0.1 (cache hits; cF2 = (1-m)/m), Poisson(2) fan-out (cF2 = 1/f)
    length      1,340 ticks (one real-stack run: 134 analysed seconds of 0.1 s ticks) and 4,000 ticks (V9)

Power (thinning m = 0.3, Poisson or AR(1)-Cox upstream, 1,340 ticks): a fraction p2 of downstream events are pairs
(two requests released together), the rest single, with the mean kept at m. For a Poisson upstream the true value is
R~ = m (1 + SCV_K), K = per-request downstream count; for the Cox upstream it is lower (larger upstream Fano).

    python experiments/run_rt_validation.py --out-dir results_v3/simulation
    python experiments/run_rt_validation.py --quick          # 100 reps, scratch output in results/simulation
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
import zlib
from multiprocessing import Pool
from pathlib import Path

import numpy as np

_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import ampmetric as am  # noqa: E402
import ampsim as sim  # noqa: E402

SEED = 20261017
LADDER = (1, 2, 4, 8, 16)
EPS = 0.05          # the paper's margin
B = 200             # bootstrap resamples, as in tb.py
UPSTREAMS = ("poisson", "cox_ar1", "mmpp")
MECHS = {"thin0.3": ("bernoulli", {"m": 0.3}, am.thinning_cF2), "thin0.1": ("bernoulli", {"m": 0.1}, am.thinning_cF2),
         "poisson_f2": ("poisson", {"f": 2.0}, am.poisson_fanout_cF2)}
LENGTHS = (1340, 4000)
P2S = (0.0, 0.05, 0.1, 0.25, 0.5, 1.0)


def upstream(kind: str, n: int, rng: np.random.Generator) -> np.ndarray:
    if kind == "poisson":
        return rng.poisson(20.0, n).astype(float)
    if kind == "cox_ar1":
        return sim.cox_poisson(n, 20.0, 0.5, 0.9, rng)
    if kind == "mmpp":
        flips = rng.random(n) < 0.02
        state = np.cumsum(flips) % 2
        return rng.poisson(np.where(state == 0, 10.0, 30.0)).astype(float)
    raise ValueError(kind)


def paired(up: np.ndarray, m: float, p2: float, rng: np.random.Generator) -> np.ndarray:
    """Each upstream request emits an event with probability m / (1 + p2); a fraction p2 of events are pairs."""
    ev = rng.binomial(up.astype(np.int64), m / (1.0 + p2))
    return (ev + rng.binomial(ev, p2)).astype(float)


def true_rt_poisson(m: float, p2: float) -> float:
    q = m / (1.0 + p2)
    ek = q * (1.0 + p2)                 # = m
    ek2 = q * ((1.0 - p2) + 4.0 * p2)
    scv = (ek2 - ek**2) / ek**2
    return (1.0 + scv) / (1.0 + (1.0 - m) / m)


def decide(up, dn, cF2_true, cF2_fn, rng):
    """Decisions for the three cF2 modes, at window 1 and at the own peak over the ladder."""
    out = {}
    for mode in ("oracle", "plugin", "resample"):
        rows = []
        for delta in LADDER:
            u, d = am.window_counts(up, delta), am.window_counts(dn, delta)
            if mode == "oracle":
                c, fn = cF2_true, None
            elif mode == "plugin":
                c, fn = float(cF2_fn(u[None, :], d[None, :])[0]), None
            else:
                c, fn = float(cF2_fn(u[None, :], d[None, :])[0]), cF2_fn
            point = am.pair_stats(u, d, c)["Rt"]
            lo, hi = am.bootstrap_ci(u, d, cF2=c, B=B, rng=rng, cF2_fn=fn)["Rt"]
            rows.append((point, lo, hi))
        lo1, hi1 = rows[0][1], rows[0][2]
        pk = max(rows, key=lambda r: r[0])
        out[mode] = {"w1": am.classify(lo1, hi1, eps=EPS), "w1_eps0": am.classify(lo1, hi1, eps=0.0),
                     "peak": am.classify(pk[1], pk[2], eps=EPS), "rt1": rows[0][0]}
    return out


def job(args):
    task, key, rep = args
    rng = np.random.default_rng([SEED, zlib.crc32(f"{task}|{key}".encode()), rep])   # stable across processes and runs
    if task == "null":
        up_kind, mech, n = key
        kind, kw, fn = MECHS[mech]
        up = upstream(up_kind, n, rng)
        dn, cF2_true = sim.fanout(up, kind, rng, **kw)
        return task, key, decide(up, dn, cF2_true, fn, rng)
    up_kind, p2 = key
    up = upstream(up_kind, 1340, rng)
    dn = paired(up, 0.3, p2, rng)
    return task, key, decide(up, dn, 0.7 / 0.3, am.thinning_cF2, rng)


def wilson(k: int, n: int, z: float = 1.959964):
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--jobs", type=int, default=min(8, max(1, (os.cpu_count() or 2) - 1)))
    ap.add_argument("--out-dir", default=str(Path(__file__).resolve().parent.parent / "results" / "simulation"))
    args = ap.parse_args()
    reps = 100 if args.quick else args.reps
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    null_keys = [(u, mch, n) for u in UPSTREAMS for mch in MECHS for n in LENGTHS]
    pow_keys = [(u, p2) for u in ("poisson", "cox_ar1") for p2 in P2S]
    jobs = [("null", k, r) for k in null_keys for r in range(reps)] + [("power", k, r) for k in pow_keys for r in range(reps)]
    t0 = time.time()
    print(f"{len(jobs)} replications on {args.jobs} processes", flush=True)
    with Pool(args.jobs) as pool:
        res = pool.map(job, jobs, chunksize=20)

    agg = {}
    for task, key, d in res:
        a = agg.setdefault((task, key), {"n": 0, "rt1": []})
        a["n"] += 1
        for mode, r in d.items():
            for rule in ("w1", "w1_eps0", "peak"):
                a.setdefault(f"{mode}.{rule}", 0)
                a[f"{mode}.{rule}"] += r[rule] == "amplifies"
            if mode == "resample":
                a["rt1"].append(r["rt1"])
    rows = []
    for (task, key), a in agg.items():
        row = {"task": task, "key": list(key), "n": a["n"], "median_rt1": float(np.median(a["rt1"]))}
        for k, v in a.items():
            if "." in k:
                lo, hi = wilson(v, a["n"])
                row[k] = {"rate": v / a["n"], "lo": lo, "hi": hi}
        if task == "power" and key[0] == "poisson":
            row["true_rt"] = true_rt_poisson(0.3, key[1])
        rows.append(row)
    elapsed = time.time() - t0
    meta = {"seed": SEED, "reps": reps, "B": B, "eps": EPS, "ladder": list(LADDER), "elapsed_s": round(elapsed, 1)}
    (out / "rt_validation.json").write_text(json.dumps({"meta": meta, "rows": rows}, indent=1), encoding="utf-8")
    write_md(meta, rows, out / "rt_validation.md")
    print(f"done in {elapsed:.0f}s -> {out / 'rt_validation.md'}")


def write_md(meta, rows, path):
    def f(c):
        return f"{c['rate']:.3f} [{c['lo']:.3f}, {c['hi']:.3f}]"

    L = ["# R~ decision rule: false-positive rate and power\n",
         f"Generated by experiments/run_rt_validation.py ({meta['elapsed_s']:.0f} s). {meta['reps']} replications per row, "
         f"{meta['B']} bootstrap resamples, margin {meta['eps']}. Rates are the fraction of replications classified 'amplifies', "
         "with a 95% Wilson interval. w1 = window of one tick; peak = the run's own peak over windows 1, 2, 4, 8, 16 ticks (the "
         "rule used for the real-stack tables); eps0 = no margin (the old V9 rule). cF2: oracle = true value; plug-in = estimated "
         "from the whole series and held fixed; per-resample = re-estimated in every bootstrap resample.\n",
         "## False-positive rate on null pipelines (true R~ = 1)\n",
         "| upstream | mechanism | ticks | oracle, w1 | plug-in, w1 | per-resample, w1 | per-resample, peak | plug-in, peak | oracle, w1, eps0 | median R~ (w1) |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["task"] != "null":
            continue
        u, mch, n = r["key"]
        L.append(f"| {u} | {mch} | {n} | {f(r['oracle.w1'])} | {f(r['plugin.w1'])} | {f(r['resample.w1'])} | {f(r['resample.peak'])} | "
                 f"{f(r['plugin.peak'])} | {f(r['oracle.w1_eps0'])} | {r['median_rt1']:.3f} |")
    L += ["", "## Power against injected pair batching (thinning m = 0.3, 1,340 ticks)\n",
          "| upstream | pair fraction p2 | true R~ (Poisson upstream) | median R~ (w1) | per-resample, w1 | per-resample, peak | plug-in, w1 |",
          "|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["task"] != "power":
            continue
        u, p2 = r["key"]
        tr = f"{r['true_rt']:.3f}" if "true_rt" in r else "lower (Cox)"
        L.append(f"| {u} | {p2} | {tr} | {r['median_rt1']:.3f} | {f(r['resample.w1'])} | {f(r['resample.peak'])} | {f(r['plugin.w1'])} |")
    L.append("")
    path.write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
