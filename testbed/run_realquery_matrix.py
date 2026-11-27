"""
run_realquery_matrix.py - Paired multi-seed M1 and M2 real-SQL campaign runner.

Executes RealQueryRunner from testbed/tb_realquery.py against PostgreSQL + PgBouncer + Redis
and saves raw runs under testbed/runs_rq/{m1_pool24,m1_pool8,m2_periodic}/<policy>_s<seed>/.

Usage:
    python3 testbed/run_realquery_matrix.py --part campaign   # runs m1_low (pool=24) + m2_periodic
    python3 testbed/run_realquery_matrix.py --part m1_low
    python3 testbed/run_realquery_matrix.py --part m1_high
    python3 testbed/run_realquery_matrix.py --part m2_periodic
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

_TB = Path(__file__).resolve().parent
if str(_TB) not in sys.path:
    sys.path.insert(0, str(_TB))

import tb_realquery as rq  # noqa: E402

M1_POLICIES = ["identical", "jitter", "coalesce", "jitter+coalesce", "slot", "slot-x17"]
M2_POLICIES = ["fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget", "load_shedding", "bullwhip_guard"]
DEFAULT_SEEDS = [101, 102, 103, 104, 105]


def run_m1(out_dir: Path, pool: int, seeds, duration_s: float, warm_s: float):
    tag = f"m1_p{pool}"
    for seed in seeds:
        for pol in M1_POLICIES:
            cell_dir = out_dir / f"{pol}_s{seed}"
            summary_path = cell_dir / "summary.json"
            if summary_path.exists():
                print(f"[skip] {tag} {pol} s{seed}", flush=True)
                continue
            cfg = rq.RealQueryCfg(
                mode="m1",
                policy=pol,
                kind="stable",
                lam=400.0,
                n_rows=200_000,
                work_rows=15_000,
                join_queries=True,
                pool=pool,
                workers=160,
                duration_s=duration_s,
                warm_s=warm_s,
            )
            t0 = time.time()
            res = rq.RealQueryRunner(cfg, seed=seed, out_dir=cell_dir).run()
            dt = time.time() - t0
            print(
                f"[{tag}] {pol:16s} s{seed} ({dt:.1f}s) | mean_L2={res['mean_L2']:.2f} var_L2={res['var_L2']:.2f} "
                f"lag_p99={res['lag_ms_p99']:.2f}ms errs={res['other_errors']}",
                flush=True,
            )


def run_m2_periodic(out_dir: Path, seeds, duration_s: float, warm_s: float):
    for seed in seeds:
        for pol in M2_POLICIES:
            cell_dir = out_dir / f"{pol}_s{seed}"
            summary_path = cell_dir / "summary.json"
            if summary_path.exists():
                print(f"[skip] m2_periodic {pol} s{seed}", flush=True)
                continue
            cfg = rq.RealQueryCfg(
                mode="m2",
                policy=pol,
                kind="periodic",
                lam=150.0,
                depth=0.5,
                period_s=24.0,
                n_rows=200_000,
                work_rows=8_000,
                heavy_prob=0.20,
                join_queries=True,
                pool=2,
                workers=280,
                timeout_ms=45,
                max_retries=2,
                fixed_backoff_s=0.05,
                backoff_base_s=0.02,
                backoff_max_s=0.15,
                budget_ratio=0.10,
                load_shed_threshold=16,
                duration_s=duration_s,
                warm_s=warm_s,
            )
            t0 = time.time()
            res = rq.RealQueryRunner(cfg, seed=seed, out_dir=cell_dir).run()
            dt = time.time() - t0
            print(
                f"[m2_per] {pol:18s} s{seed} ({dt:.1f}s) | mean_L1={res['mean_L1']:.2f} var_L1={res['var_L1']:.2f} "
                f"succ={res['success_rate']*100:.1f}% wasted={res['wasted_work']} "
                f"lag_p99={res['lag_ms_p99']:.2f}ms errs={res['other_errors']}",
                flush=True,
            )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=["campaign", "m1_low", "m1_high", "m2_periodic"], default="campaign")
    ap.add_argument("--seeds", type=int, nargs="+", default=DEFAULT_SEEDS)
    ap.add_argument("--out-root", type=Path, default=_TB / "runs_rq")
    args = ap.parse_args()

    counts = rq.setup_database("host=127.0.0.1 port=5433 dbname=tb user=postgres", n_rows=200_000)
    print(f"Database ready: {counts}", flush=True)

    if args.part in ("campaign", "m1_low"):
        run_m1(args.out_root / "m1_pool24", pool=24, seeds=args.seeds, duration_s=35.0, warm_s=8.0)
    if args.part == "m1_high":
        run_m1(args.out_root / "m1_pool8", pool=8, seeds=args.seeds, duration_s=40.0, warm_s=8.0)
    if args.part in ("campaign", "m2_periodic"):
        run_m2_periodic(args.out_root / "m2_periodic", seeds=args.seeds, duration_s=30.0, warm_s=6.0)


if __name__ == "__main__":
    main()
