"""
run_matrix.py - Resumable orchestrator for the real-stack experiment matrix.
Executes Stages B, D, A, C across Redis, PgBouncer, and PostgreSQL.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, NamedTuple

import psycopg2

BASE_DIR = Path(__file__).resolve().parent
RUNS_DIR = BASE_DIR / "runs"
LOG_FILE = RUNS_DIR / "progress.log"


class Cell(NamedTuple):
    stage: str
    policy: str
    kind: str
    seed: int
    lam: float
    zipf: float
    db_sleep: float
    workers: int
    pool: int
    flush: float
    duration: float = 150.0
    warm: float = 16.0


def set_pool_size(size: int):
    """Set PgBouncer default_pool_size via the admin console and read it back (review C-10: this used to print
    a warning and continue on failure). Raises if the value cannot be set or does not read back."""
    conn = psycopg2.connect(host="127.0.0.1", port=6433, dbname="pgbouncer", user="postgres")
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute(f"SET default_pool_size = {int(size)};")
    cur.execute("SHOW CONFIG;")
    cols = [d[0] for d in cur.description]
    cfg = {row[cols.index("key")]: row[cols.index("value")] for row in cur.fetchall()}
    conn.close()
    applied = int(cfg.get("default_pool_size", -1))
    if applied != int(size):
        raise RuntimeError(f"PgBouncer default_pool_size reads back {applied}, expected {size}")
    log_progress(f"PgBouncer default_pool_size = {applied}")


def log_progress(msg: str):
    ts = time.strftime("%H:%M:%S")
    line = f"{ts} {msg}"
    print(line, flush=True)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")


def build_matrix(stage_c_seeds: Tuple[int, ...] = (1, 2), stage_a_extra_seeds: Tuple[int, ...] = ()) -> List[Cell]:
    cells: List[Cell] = []

    # Stage B (stress): 400 req/s, Zipf 1.5, db_sleep 0.1s, pool 24, 96 workers
    for s in (1, 2, 3):
        for pol in ("identical", "jitter", "coalesce", "refresh-ahead"):
            cells.append(Cell("B", pol, "stable", s, 400.0, 1.5, 0.1, 96, 24, 0.0))

    # Stage D (flush): Stage B + FLUSHDB every 40s
    for s in (1, 2):
        for pol in ("jitter", "staggered", "slot", "coalesce", "slot+coalesce"):
            cells.append(Cell("D", pol, "stable", s, 400.0, 1.5, 0.1, 96, 24, 40.0))

    # Stage A (base): 150 req/s, Zipf 1.0, db_sleep 0.15s, pool 8, 48 workers
    # Extra seeds are new cells; existing runs (including ones excluded for lag) are never overwritten.
    for s in (1, 2, 3) + tuple(stage_a_extra_seeds):
        for pol in ("identical", "jitter", "coalesce", "refresh-ahead"):
            cells.append(Cell("A", pol, "stable", s, 150.0, 1.0, 0.15, 48, 8, 0.0))

    # Stage C (workloads): Stage B load with random and periodic workloads
    for kind in ("random", "periodic"):
        for pol in ("jitter", "identical", "coalesce"):
            for s in stage_c_seeds:
                cells.append(Cell("C", pol, kind, s, 400.0, 1.5, 0.1, 96, 24, 0.0))

    return cells


V2_SEEDS = (1, 2, 3, 4, 5)
V2_LOW = dict(lam=400.0, zipf=1.5, db_sleep=0.1, workers=160, pool=24, flush=0.0)   # rho ~ 0.15 under jitter
V2_HIGH = dict(V2_LOW, pool=5)                                                       # only the pool size differs
V2_FLUSH = dict(V2_LOW, flush=40.0)                                                  # only the 40 s FLUSHDB differs
V2_POLICIES = {
    "L": ("identical", "jitter", "coalesce", "jitter+coalesce", "slot", "slot-x17"),
    "H": ("identical", "jitter", "coalesce", "jitter+coalesce"),
    "F": ("identical", "jitter", "slot", "slot-x17"),   # replaces old Stage D; has the identical control (C-3)
}
V2_LOADS = {"L": V2_LOW, "H": V2_HIGH, "F": V2_FLUSH}


def build_matrix_v2(stages=("L", "H", "F")) -> List[Cell]:
    """Campaign v2 (17 Oct 2026, see testbed/PREREGISTRATION_runs_v2.md): one machine, current tb.py, 5 seeds,
    pre-generated arrival schedules. Seed-major order so slow drift affects every policy alike.
    Stage L: low utilisation; stage H: identical load with a 5-connection pool (single-factor change);
    stage F: stage L plus a cache flush every 40 s."""
    cells: List[Cell] = []
    for s in V2_SEEDS:
        for st in stages:
            for pol in V2_POLICIES[st]:
                cells.append(Cell(st, pol, "stable", s, **V2_LOADS[st]))
    return cells


def cell_dir_name(c: Cell) -> str:
    return f"{c.policy}_{c.kind}_s{c.seed}"


def stack_is_up() -> bool:
    """Redis and PostgreSQL-through-PgBouncer must answer before a cell starts; a cell run against a
    stopped stack produces corrupted data (17 Oct 2026: containers stopped externally mid-run)."""
    try:
        conn = psycopg2.connect(host="127.0.0.1", port=6433, dbname="tb", user="postgres", connect_timeout=3)
        cur = conn.cursor()
        cur.execute("SELECT 1;")
        conn.close()
        import redis
        return bool(redis.Redis(host="127.0.0.1", port=6380, socket_connect_timeout=3).ping())
    except Exception as e:
        print(f"Stack check failed: {e}")
        return False


def run_cell(c: Cell, runs_dir: Path = RUNS_DIR) -> bool:
    target_dir = runs_dir / c.stage / cell_dir_name(c)
    summary_path = target_dir / "summary.json"
    if summary_path.exists():
        return True  # Already completed
    if not stack_is_up():
        log_progress(f"ABORT before {c.stage} {cell_dir_name(c)}: Redis/PgBouncer/PostgreSQL not reachable")
        return False

    target_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable,
        str(BASE_DIR / "tb.py"),
        "--policy", c.policy,
        "--kind", c.kind,
        "--lam", str(c.lam),
        "--zipf", str(c.zipf),
        "--duration", str(c.duration),
        "--warm", str(c.warm),
        "--db-sleep", str(c.db_sleep),
        "--workers", str(c.workers),
        "--pool", str(c.pool),
        "--flush", str(c.flush),
        "--seed", str(c.seed),
        "--out", str(target_dir),
    ]

    t0 = time.time()
    res = subprocess.run(cmd)
    elapsed = int(time.time() - t0)

    if res.returncode == 0 and summary_path.exists():
        log_progress(f"done {c.stage} {cell_dir_name(c)} in {elapsed}s")
        return True
    else:
        log_progress(f"FAILED {c.stage} {cell_dir_name(c)} (code {res.returncode})")
        return False


def main():
    parser = argparse.ArgumentParser(description="Matrix runner")
    parser.add_argument("--list", action="store_true", help="List done and pending cells")
    parser.add_argument("--force-rerun-stage-a1", action="store_true", help="Rerun Stage A seed 1 identical and jitter")
    parser.add_argument("--stage-c-seeds", type=int, nargs="+", default=[1], help="Seeds for Stage C (default: [1])")
    parser.add_argument("--stage-a-extra-seeds", type=int, nargs="*", default=[], help="Additional Stage A seeds beyond 1-3")
    parser.add_argument("--campaign", choices=["v1", "v2"], default="v1",
                        help="v1: the original stages A-D in testbed/runs; v2: the one-machine re-run in testbed/runs_v2")
    parser.add_argument("--v2-stages", nargs="+", choices=["L", "H", "F"], default=["L", "H", "F"],
                        help="v2 only: which stages to run (all three are pre-registered)")
    args = parser.parse_args()

    if args.campaign == "v2":
        global RUNS_DIR, LOG_FILE
        RUNS_DIR = BASE_DIR / "runs_v2"
        LOG_FILE = RUNS_DIR / "progress.log"
        cells = build_matrix_v2(tuple(args.v2_stages))
        prereg = BASE_DIR / "PREREGISTRATION_runs_v2.md"
        if not prereg.exists():
            sys.exit("testbed/PREREGISTRATION_runs_v2.md is missing; write the analysis plan before running v2")
    else:
        cells = build_matrix(stage_c_seeds=tuple(args.stage_c_seeds), stage_a_extra_seeds=tuple(args.stage_a_extra_seeds))

    if args.force_rerun_stage_a1:
        for p in ("identical_stable_s1", "jitter_stable_s1"):
            target = RUNS_DIR / "A" / p / "summary.json"
            if target.exists():
                target.unlink()
                print(f"Removed {target} for clean rerun.")

    done = [c for c in cells if (RUNS_DIR / c.stage / cell_dir_name(c) / "summary.json").exists()]
    todo = [c for c in cells if not (RUNS_DIR / c.stage / cell_dir_name(c) / "summary.json").exists()]

    if args.list:
        print(f"Total cells: {len(cells)}")
        print(f"Done: {len(done)} / {len(cells)}")
        for c in done:
            print(f"  [DONE] {c.stage}/{cell_dir_name(c)}")
        print(f"Pending: {len(todo)} / {len(cells)}")
        for c in todo:
            print(f"  [TODO] {c.stage}/{cell_dir_name(c)}")
        return

    if args.campaign == "v2":
        import hashlib
        log_progress(f"pre-registration sha256 {hashlib.sha256((BASE_DIR / 'PREREGISTRATION_runs_v2.md').read_bytes()).hexdigest()}")
    log_progress(f"{len(done)}/{len(cells)} cells already done")

    current_pool = None
    for c in todo:
        if current_pool != c.pool:
            set_pool_size(c.pool)
            current_pool = c.pool

        ok = run_cell(c, RUNS_DIR)
        if not ok:
            print(f"Aborting matrix on cell failure: {c.stage}/{cell_dir_name(c)}")
            sys.exit(1)

    print("All matrix runs completed!")


if __name__ == "__main__":
    main()
