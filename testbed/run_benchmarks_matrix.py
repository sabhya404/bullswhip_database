"""
run_benchmarks_matrix.py - Paired multi-seed IMDb and TPC-C campaign runner
against live PostgreSQL 18.6 + PgBouncer + Redis.

Usage:
    python3 testbed/run_benchmarks_matrix.py --part cal
    python3 testbed/run_benchmarks_matrix.py --part all
    python3 testbed/run_benchmarks_matrix.py --part imdb
    python3 testbed/run_benchmarks_matrix.py --part tpcc
"""
from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

_TB = Path(__file__).resolve().parent
if str(_TB) not in sys.path:
    sys.path.insert(0, str(_TB))

import tb_benchmarks as tb  # noqa: E402

M1_POLICIES = ["identical", "jitter", "coalesce", "jitter+coalesce", "slot", "slot-x17"]
M2_POLICIES = ["fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget", "load_shedding", "bullwhip_guard"]
DEFAULT_SEEDS = [101, 102, 103]


def run_cal_imdb():
    out = Path("/tmp/bench_cal_imdb")
    shutil.rmtree(out, ignore_errors=True)
    for lam in (190.0, 220.0):
        for pol in ("fail_fast", "exponential_jitter", "load_shedding", "bullwhip_guard"):
            cfg = tb.BenchCfg(bench="imdb", mode="m2", policy=pol, kind="periodic", lam=lam,
                              pool=2, workers=280, timeout_ms=65, duration_s=24, warm_s=6)
            r = tb.BenchmarkRunner(cfg, seed=101, out_dir=out / f"{int(lam)}_{pol}").run()
            print(
                f"lam={int(lam)} {pol:18s} | lag={r['lag_ms_p99']:6.1f}ms | L1={r['mean_L1']:5.2f} "
                f"var1={r['var_L1']:5.1f} | succ={100*r['success_rate']:5.1f}% wasted={r['wasted_work']} errs={r['other_errors']}",
                flush=True,
            )


def run_cal():
    out = Path("/tmp/bench_cal")
    shutil.rmtree(out, ignore_errors=True)
    cases = [
        ("imdb_m1_id",   tb.BenchCfg(bench="imdb", mode="m1", policy="identical", lam=400, pool=24, workers=160, duration_s=22, warm_s=6)),
        ("imdb_m1_co",   tb.BenchCfg(bench="imdb", mode="m1", policy="coalesce",  lam=400, pool=24, workers=160, duration_s=22, warm_s=6)),
        ("imdb_m2_ff",   tb.BenchCfg(bench="imdb", mode="m2", policy="fail_fast", kind="periodic", lam=130, pool=2, workers=280, timeout_ms=65, duration_s=24, warm_s=6)),
        ("imdb_m2_jit",  tb.BenchCfg(bench="imdb", mode="m2", policy="exponential_jitter", kind="periodic", lam=130, pool=2, workers=280, timeout_ms=65, duration_s=24, warm_s=6)),
        ("tpcc_m1_id",   tb.BenchCfg(bench="tpcc", mode="m1", policy="identical", lam=400, pool=24, workers=160, duration_s=22, warm_s=6)),
        ("tpcc_m1_co",   tb.BenchCfg(bench="tpcc", mode="m1", policy="coalesce",  lam=400, pool=24, workers=160, duration_s=22, warm_s=6)),
        ("tpcc_m2_ff",   tb.BenchCfg(bench="tpcc", mode="m2", policy="fail_fast", kind="periodic", lam=180, pool=4, workers=280, timeout_ms=45, duration_s=24, warm_s=6)),
        ("tpcc_m2_jit",  tb.BenchCfg(bench="tpcc", mode="m2", policy="exponential_jitter", kind="periodic", lam=180, pool=4, workers=280, timeout_ms=45, duration_s=24, warm_s=6)),
        ("tpcc_m2_shed", tb.BenchCfg(bench="tpcc", mode="m2", policy="load_shedding", kind="periodic", lam=180, pool=4, workers=280, timeout_ms=45, duration_s=24, warm_s=6)),
        ("tpcc_m2_bg",   tb.BenchCfg(bench="tpcc", mode="m2", policy="bullwhip_guard", kind="periodic", lam=180, pool=4, workers=280, timeout_ms=45, duration_s=24, warm_s=6)),
    ]
    for name, cfg in cases:
        r = tb.BenchmarkRunner(cfg, seed=101, out_dir=out / name).run()
        succ = "n/a" if r["success_rate"] is None else f"{100.0 * r['success_rate']:.1f}%"
        print(
            f"{name:14s} | lag={r['lag_ms_p99']:6.1f}ms | L1={r['mean_L1']:5.2f} var1={r['var_L1']:6.1f} | "
            f"L2={r['mean_L2']:5.2f} var2={r['var_L2']:6.1f} | succ={succ} wasted={r['wasted_work']} "
            f"dl={r['deadlocks']} errs={r['other_errors']}",
            flush=True,
        )


def _run_suite(bench: str, out_root: Path, seeds, m1_pool: int, m1_dur: float, m1_warm: float,
               m2_lam: float, m2_pool: int, m2_timeout_ms: int, m2_dur: float, m2_warm: float):
    # M1
    m1_dir = out_root / f"{bench}_m1"
    for seed in seeds:
        for pol in M1_POLICIES:
            cell_dir = m1_dir / f"{pol}_s{seed}"
            if (cell_dir / "summary.json").exists():
                print(f"[skip] {bench}_m1 {pol} s{seed}", flush=True)
                continue
            cfg = tb.BenchCfg(
                bench=bench, mode="m1", policy=pol, kind="stable", lam=400.0,
                pool=m1_pool, workers=160, duration_s=m1_dur, warm_s=m1_warm,
            )
            t0 = time.time()
            r = tb.BenchmarkRunner(cfg, seed=seed, out_dir=cell_dir).run()
            print(
                f"[{bench}_m1] {pol:16s} s{seed} ({time.time()-t0:.1f}s) | mean_L2={r['mean_L2']:.2f} "
                f"var_L2={r['var_L2']:.2f} lag={r['lag_ms_p99']:.2f}ms errs={r['other_errors']}",
                flush=True,
            )

    # M2
    m2_dir = out_root / f"{bench}_m2"
    for seed in seeds:
        for pol in M2_POLICIES:
            cell_dir = m2_dir / f"{pol}_s{seed}"
            if (cell_dir / "summary.json").exists():
                print(f"[skip] {bench}_m2 {pol} s{seed}", flush=True)
                continue
            cfg = tb.BenchCfg(
                bench=bench, mode="m2", policy=pol, kind="periodic", lam=m2_lam,
                depth=0.5, period_s=24.0, pool=m2_pool, workers=280,
                timeout_ms=m2_timeout_ms, duration_s=m2_dur, warm_s=m2_warm,
            )
            t0 = time.time()
            r = tb.BenchmarkRunner(cfg, seed=seed, out_dir=cell_dir).run()
            print(
                f"[{bench}_m2] {pol:18s} s{seed} ({time.time()-t0:.1f}s) | mean_L1={r['mean_L1']:.2f} "
                f"var_L1={r['var_L1']:.1f} succ={r['success_rate']*100:.1f}% wasted={r['wasted_work']} "
                f"dl={r['deadlocks']} lag={r['lag_ms_p99']:.1f}ms errs={r['other_errors']}",
                flush=True,
            )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=["cal", "cal_imdb", "imdb", "tpcc", "all"], default="cal")
    ap.add_argument("--seeds", type=int, nargs="+", default=DEFAULT_SEEDS)
    ap.add_argument("--imdb-m2-lam", type=float, default=130.0)
    ap.add_argument("--imdb-m2-pool", type=int, default=2)
    ap.add_argument("--imdb-m2-timeout", type=int, default=65)
    ap.add_argument("--tpcc-m2-lam", type=float, default=180.0)
    ap.add_argument("--tpcc-m2-pool", type=int, default=4)
    ap.add_argument("--tpcc-m2-timeout", type=int, default=45)
    ap.add_argument("--out-root", type=Path, default=_TB / "runs_bench")
    args = ap.parse_args()

    if args.part == "cal":
        run_cal()
        return
    if args.part == "cal_imdb":
        run_cal_imdb()
        return
    if args.part in ("all", "imdb"):
        _run_suite(
            "imdb", args.out_root, args.seeds, m1_pool=24, m1_dur=32.0, m1_warm=8.0,
            m2_lam=args.imdb_m2_lam, m2_pool=args.imdb_m2_pool, m2_timeout_ms=args.imdb_m2_timeout,
            m2_dur=30.0, m2_warm=6.0,
        )
    if args.part in ("all", "tpcc"):
        _run_suite(
            "tpcc", args.out_root, args.seeds, m1_pool=24, m1_dur=32.0, m1_warm=8.0,
            m2_lam=args.tpcc_m2_lam, m2_pool=args.tpcc_m2_pool, m2_timeout_ms=args.tpcc_m2_timeout,
            m2_dur=30.0, m2_warm=6.0,
        )


if __name__ == "__main__":
    main()
