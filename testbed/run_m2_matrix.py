"""
run_m2_matrix.py - Executes the real-stack experiment matrix for Mechanism M2
(Retry Cascades & Rationing Games against PgBouncer and PostgreSQL).

Stages:
  - Stage B (Overload Stress): lam = 80 req/s, pool = 6, timeout = 80ms
    Induces server queue congestion and active query timeout cancellation.
    5 policies x 2 seeds (101, 102) = 10 cells.
  - Stage A (Normal Baseline): lam = 40 req/s, pool = 12, timeout = 160ms
    Under-saturated baseline (zero timeouts).
    5 policies x 1 seed (101) = 5 cells.

Outputs stored in testbed/runs_m2/<stage>/<cell_name>/
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RUNS_DIR = BASE_DIR / "runs_m2"

POLICIES = ["fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget"]

STAGE_B_CELLS = [
    {"stage": "B", "policy": pol, "seed": s, "lam": 80.0, "pool": 6, "duration": 20.0, "timeout_ms": 80}
    for pol in POLICIES
    for s in (101, 102)
]

STAGE_A_CELLS = [
    {"stage": "A", "policy": pol, "seed": 101, "lam": 40.0, "pool": 12, "duration": 20.0, "timeout_ms": 160}
    for pol in POLICIES
]

ALL_CELLS = STAGE_B_CELLS + STAGE_A_CELLS


def main():
    parser = argparse.ArgumentParser(description="Run real-stack M2 experiment matrix.")
    parser.add_argument("--stage", choices=["all", "B", "A"], default="all")
    parser.add_argument("--quick", action="store_true", help="Run 10s cells for smoke testing")
    args = parser.parse_args()

    cells = ALL_CELLS
    if args.stage == "B":
        cells = STAGE_B_CELLS
    elif args.stage == "A":
        cells = STAGE_A_CELLS

    total = len(cells)
    print("=" * 70)
    print(" REAL-STACK M2 EXPERIMENT MATRIX (PostgreSQL + PgBouncer)")
    print(f" Total cells to run: {total}")
    print("=" * 70)

    t0 = time.time()
    for idx, c in enumerate(cells, 1):
        cell_name = f"{c['policy']}_s{c['seed']}"
        out_dir = RUNS_DIR / c["stage"] / cell_name
        duration = 10.0 if args.quick else c["duration"]

        print(f"\n[{idx}/{total}] Launching Stage {c['stage']} | Policy: {c['policy']} | Seed: {c['seed']} (Pool={c['pool']}, Timeout={c['timeout_ms']}ms, Duration={duration}s)...")
        cmd = [
            sys.executable,
            str(BASE_DIR / "tb_m2.py"),
            "--policy", c["policy"],
            "--lam", str(c["lam"]),
            "--duration", str(duration),
            "--pool-size", str(c["pool"]),
            "--timeout-ms", str(c["timeout_ms"]),
            "--seed", str(c["seed"]),
            "--out-dir", str(out_dir),
        ]

        res = subprocess.run(cmd, cwd=str(BASE_DIR.parent))
        if res.returncode != 0:
            print(f"[ERROR] Cell failed with code {res.returncode}")
        else:
            print(f"[DONE] Cell completed successfully.")

    elapsed = time.time() - t0
    print("\n" + "=" * 70)
    print(f" ALL REAL-STACK M2 CELLS COMPLETED IN {elapsed:.1f}s!")
    print("=" * 70)


if __name__ == "__main__":
    main()
