#!/usr/bin/env python3
"""
reproduce.py - Master Reproduction Harness for:
"A Unified Theory of Two-Sided Variance Amplification in Multi-Tier Databases:
Forward Batching (M1) and Reverse Rationing Loops (M2)"

This CLI utility provides single-command reproduction of all paper figures,
tables, simulation matrices, and physical real-stack hardware benchmarks.

Usage Examples:
    python reproduce.py --env                      # Inspect hardware, OS, and package dependencies
    python reproduce.py --verify                   # Run full regression and mathematical test suite (run_tests.py)
    python reproduce.py --sim-all --quick          # Run fast smoke test of all simulations
    python reproduce.py --sim-m1                   # Reproduce Mechanism M1 simulation matrix & Fig. 1 curves
    python reproduce.py --sim-m2                   # Reproduce Mechanism M2 simulation matrix & Fig. 2 curves
    python reproduce.py --tables                   # Re-aggregate and print Table II and Table III from raw logs
    python reproduce.py --figures                  # Re-generate all PNG figures from raw experiment data
    python reproduce.py --testbed-m1               # Run M1 real-stack testbed (requires Docker services)
    python reproduce.py --testbed-m2               # Run M2 real-stack testbed (requires Docker services)
    python reproduce.py --guide                    # Print table-by-table & figure-by-figure reproduction guide
"""

from __future__ import annotations

import argparse
import os
import platform
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"
RESULTS_DIR = ROOT_DIR / "results"
TESTBED_DIR = ROOT_DIR / "testbed"
EXPERIMENTS_DIR = ROOT_DIR / "experiments"


def print_banner(title: str):
    print("=" * 78)
    print(f"  {title}")
    print("=" * 78)


def check_env():
    """Prints hardware, operating system, and dependency status."""
    print_banner("SYSTEM & REPRODUCIBILITY ENVIRONMENT")
    print(f"  Platform:          {platform.platform()}")
    print(f"  Machine/Arch:      {platform.machine()} ({platform.architecture()[0]})")
    print(f"  Processor:         {platform.processor() or 'AMD64 Family'}")
    print(f"  Python Version:    {sys.version.splitlines()[0]}")
    print(f"  Workspace Root:    {ROOT_DIR}")

    print("\n[Package Dependencies]")
    required_pkgs = ["numpy", "scipy", "matplotlib", "psycopg2", "redis"]
    all_ok = True
    for pkg in required_pkgs:
        try:
            mod = __import__(pkg)
            version = getattr(mod, "__version__", "installed")
            print(f"  [OK]  {pkg:18s} -> {version}")
        except ImportError:
            print(f"  [ERR] {pkg:18s} -> NOT INSTALLED (run: pip install -r requirements.txt)")
            all_ok = False

    print("\n[Docker Testbed Containers (for Real-Stack Experiments)]")
    try:
        res = subprocess.run(["docker", "ps", "--format", "{{.Names}}: {{.Status}}"], capture_output=True, text=True)
        if res.returncode == 0:
            lines = [l.strip() for l in res.stdout.strip().splitlines() if l.strip()]
            if lines:
                for line in lines:
                    print(f"  [CONTAINER] {line}")
            else:
                print("  [WARN] Docker daemon is running, but no containers are active.")
                print("         Start stack with: cd testbed && docker compose up -d")
        else:
            print("  [INFO] Docker engine not currently reachable or stopped.")
            print("         (Simulations and metric tests do NOT require Docker.)")
    except FileNotFoundError:
        print("  [INFO] Docker CLI not found in PATH.")

    return all_ok


def run_verify(quick: bool = False):
    """Executes the master verification test suite."""
    print_banner("RUNNING TEST SUITE (run_tests.py)")
    cmd = [sys.executable, str(ROOT_DIR / "run_tests.py")]
    if quick:
        cmd.append("--quick")
    return subprocess.run(cmd).returncode


def run_m1_sim(quick: bool = False, seeds: list[int] | None = None):
    """Executes the M1 simulation matrix."""
    print_banner("RUNNING MECHANISM M1 SIMULATION MATRIX")
    cmd = [sys.executable, str(EXPERIMENTS_DIR / "run_m1_matrix.py")]
    if quick:
        cmd.append("--quick")
    if seeds:
        cmd.extend(["--seeds"] + [str(s) for s in seeds])
    return subprocess.run(cmd).returncode


def run_m2_sim(quick: bool = False, seeds: list[int] | None = None):
    """Executes the M2 simulation matrix."""
    print_banner("RUNNING MECHANISM M2 SIMULATION MATRIX")
    cmd = [sys.executable, str(EXPERIMENTS_DIR / "run_m2_matrix.py")]
    if quick:
        cmd.append("--quick")
    if seeds:
        cmd.extend(["--seeds"] + [str(s) for s in seeds])
    return subprocess.run(cmd).returncode


def run_baselines(quick: bool = False, seeds: list[int] | None = None):
    """Executes overload controller baselines (Breakwater, DAGOR, CoDel, BullwhipGuard)."""
    print_banner("RUNNING OVERLOAD CONTROLLER BASELINES (Breakwater, DAGOR, CoDel, BullwhipGuard)")
    cmd = [sys.executable, str(EXPERIMENTS_DIR / "run_overload_baselines.py")]
    if quick:
        cmd.append("--quick")
    if seeds:
        cmd.extend(["--seeds"] + [str(s) for s in seeds])
    return subprocess.run(cmd).returncode


def run_sensitivity(quick: bool = False, seeds: list[int] | None = None):
    """Executes multi-parameter sensitivity sweeps."""
    print_banner("RUNNING MULTI-PARAMETER SENSITIVITY SWEEPS")
    cmd = [sys.executable, str(EXPERIMENTS_DIR / "run_sensitivity_sweeps.py")]
    if quick:
        cmd.append("--quick")
    if seeds:
        cmd.extend(["--seeds"] + [str(s) for s in seeds])
    return subprocess.run(cmd).returncode


def run_tables():
    """Aggregates and formats Table II and Table III from raw testbed run logs."""
    print_banner("AGGREGATING PAPER TABLES (Table II & Table III)")

    print("\n--> Aggregating Table II (Mechanism M1 Real-Stack Results)...")
    res1 = subprocess.run([sys.executable, str(TESTBED_DIR / "aggregate.py")])

    print("\n--> Aggregating Table III (Mechanism M2 Real-Stack Results)...")
    # aggregate_m2.py refuses to write (exit 2) when testbed/runs_m2 holds no valid runs,
    # so committed tables are never replaced by smoke data (R3-047).
    res2 = subprocess.run([sys.executable, str(TESTBED_DIR / "aggregate_m2.py")])

    print("\nSummary Tables:")
    print(f"  - Table II:  {RESULTS_DIR / 'realstack' / 'realstack_results.md'}")
    if res2.returncode == 0:
        print(f"  - Table III: {RESULTS_DIR / 'realstack' / 'm2_realstack_results.md'}")
    else:
        print("  - Table III: NOT regenerated (no valid M2 raw runs); committed file left untouched.")
    return 0 if (res1.returncode == 0 and res2.returncode == 0) else 1


def run_figures():
    """Regenerates all figures from simulation and testbed outputs."""
    print_banner("REGENERATING PAPER FIGURES")

    print("\n--> 1. Regenerating M1 Simulation Curves (results/figures/m1_curves.png)...")
    cmd_m1 = [sys.executable, str(EXPERIMENTS_DIR / "run_m1_matrix.py"), "--report-only"]
    subprocess.run(cmd_m1)

    print("\n--> 2. Regenerating Table II / Realstack Curves (results/figures/realstack_curves.png)...")
    subprocess.run([sys.executable, str(TESTBED_DIR / "aggregate.py")])

    print("\n--> 3. Regenerating Table III / M2 Realstack Curves (results/figures/m2_realstack_curves.png)...")
    # aggregate_m2.py skips invalid runs and writes nothing if none are valid (R3-047).
    res = subprocess.run([sys.executable, str(TESTBED_DIR / "aggregate_m2.py")])
    if res.returncode != 0:
        print("  M2 real-stack figure NOT regenerated (no valid raw runs); committed files left untouched.")

    print("\nGenerated Figures in results/figures/:")
    for fig_file in (RESULTS_DIR / "figures").glob("*.png"):
        size_kb = fig_file.stat().st_size / 1024.0
        print(f"  - {fig_file.name:25s} ({size_kb:.1f} KB)")
    return 0


def check_docker_services(require_redis: bool = False) -> bool:
    """Verifies that testbed Docker services (Postgres/PgBouncer/Redis) are accessible."""
    pg_ok = False
    for port in (6433, 5433):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1.0):
                pg_ok = True
                break
        except (OSError, socket.timeout):
            pass

    redis_ok = True
    if require_redis:
        redis_ok = False
        try:
            with socket.create_connection(("127.0.0.1", 6380), timeout=1.0):
                redis_ok = True
        except (OSError, socket.timeout):
            pass

    if not (pg_ok and redis_ok):
        print("\n" + "!" * 78)
        print("  [ERROR] Required database services are not reachable on localhost.")
        print("  Physical testbed benchmarks require Docker containers to be running.")
        print("\n  How to start the testbed stack:")
        print("    1. Open Docker Desktop (or start the Docker daemon)")
        print("    2. Run: cd testbed && docker compose up -d")
        print("    3. Verify running containers: docker ps")
        print("!" * 78 + "\n")
        return False
    return True


def run_m1_testbed(stage: str = "all"):
    """Executes physical M1 testbed runs against Docker containers."""
    print_banner(f"RUNNING MECHANISM M1 REAL-STACK TESTBED (Stage: {stage})")
    if not check_docker_services(require_redis=True):
        return 1
    cmd = [sys.executable, str(TESTBED_DIR / "run_matrix.py")]
    return subprocess.run(cmd).returncode


def run_m2_testbed(stage: str = "all", quick: bool = False):
    """Executes physical M2 testbed runs against Docker containers."""
    print_banner(f"RUNNING MECHANISM M2 REAL-STACK TESTBED (Stage: {stage})")
    if not check_docker_services(require_redis=False):
        return 1
    cmd = [sys.executable, str(TESTBED_DIR / "run_m2_matrix.py"), "--stage", stage]
    if quick:
        cmd.append("--quick")
    return subprocess.run(cmd).returncode



def print_guide():
    """Prints the comprehensive artifact-to-result reproduction guide."""
    guide_text = """
==============================================================================
               COMPREHENSIVE REPRODUCTION MAPPING GUIDE
==============================================================================

1. MATHEMATICAL FORMULATION & THEOREMS
   - Closed-Form Metric Proofs (P1-P8):
     * Code: src/ampmetric.py
     * Validation Test: python run_tests.py (141 mathematical assertions)
   - Online Streaming Estimator R~_stream (Eq. 176):
     * Code: src/ampmetric.py (StreamingDispersionTracker)
     * Test: python tests/test_phase1_fixes.py (checks running gain & fan-out adjustment)

2. SIMULATION EXPERIMENTS (Mechanisms M1 & M2)
   - Mechanism M1 (Forward Batching & On-Demand Cache):
     * Code: src/m1sim.py, experiments/run_m1_matrix.py
     * Config: config/simulation_m1.json
     * Command: python reproduce.py --sim-m1
     * Artifacts: results/simulation/m1_results.md, results/figures/m1_curves.png
   - Mechanism M2 (Client Retry Cascades & BullwhipGuard):
     * Code: src/m2sim.py, experiments/run_m2_matrix.py
     * Config: config/simulation_m2.json
     * Command: python reproduce.py --sim-m2
     * Artifacts: results/simulation/m2_results.md, results/figures/m2_curves.png

3. REAL-STACK HARDWARE EXPERIMENTS (PostgreSQL 16 + PgBouncer + Redis)
   - Prerequisite:
     * cd testbed && docker compose up -d
     * Initial schema loaded automatically via testbed/init.sql
   - Table II: Forward M1 Real-Stack Validation across Stages A, B, C, D:
     * Harness: testbed/tb.py
     * Orchestrator: testbed/run_matrix.py
     * Config: config/testbed_m1.json
     * Aggregator: testbed/aggregate.py
     * Command: python reproduce.py --tables
     * Raw Data: testbed/runs/ (per-run summary.json)
     * Output: results/realstack/realstack_results.md & realstack_results.json
   - Table III: Reverse M2 Retry Amplification & Overload Cascades:
     * Harness: testbed/tb_m2.py
     * Orchestrator: testbed/run_m2_matrix.py
     * Config: config/testbed_m2.json
     * Aggregator: testbed/aggregate_m2.py
     * Command: python reproduce.py --tables
     * Raw Data: testbed/runs_m2/ (per-run summary.json)
     * Output: results/realstack/m2_realstack_results.md & m2_realstack_results.json

4. GENERATING FIGURES
   - All Figures (m1_curves, m2_curves, realstack_curves, m2_realstack_curves):
     * Command: python reproduce.py --figures
     * Output Directory: results/figures/
==============================================================================
"""
    print(guide_text)


def main():
    parser = argparse.ArgumentParser(
        description="Master reproduction harness for the Bullwhip Database research paper.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--env", action="store_true", help="Inspect OS, hardware, and python package environment.")
    parser.add_argument("--verify", action="store_true", help="Run master regression and invariant test suite.")
    parser.add_argument("--quick", action="store_true", help="Use abbreviated run durations for smoke tests.")
    parser.add_argument("--sim-m1", action="store_true", help="Reproduce Mechanism M1 simulation matrix.")
    parser.add_argument("--sim-m2", action="store_true", help="Reproduce Mechanism M2 simulation matrix.")
    parser.add_argument("--sim-all", action="store_true", help="Reproduce both M1 and M2 simulation matrices.")
    parser.add_argument("--baselines", action="store_true", help="Run overload controller baselines (Breakwater, DAGOR, CoDel).")
    parser.add_argument("--sensitivity", action="store_true", help="Run multi-parameter sensitivity sweeps.")
    parser.add_argument("--seeds", type=int, nargs="+", default=None, help="Custom seeds for simulation runs.")
    parser.add_argument("--tables", action="store_true", help="Re-aggregate and print Table II and Table III.")
    parser.add_argument("--figures", action="store_true", help="Regenerate all figures into results/figures/.")
    parser.add_argument("--testbed-m1", action="store_true", help="Run M1 real-stack testbed experiments.")
    parser.add_argument("--testbed-m2", action="store_true", help="Run M2 real-stack testbed experiments.")
    parser.add_argument("--stage", type=str, default="all", help="Target testbed stage (e.g., A, B, C, D, all).")
    parser.add_argument("--guide", action="store_true", help="Display artifact-to-table/figure reproduction guide.")

    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(0)

    args = parser.parse_args()

    if args.env:
        check_env()
    if args.guide:
        print_guide()
    if args.verify:
        run_verify(quick=args.quick)
    if args.sim_m1 or args.sim_all:
        run_m1_sim(quick=args.quick, seeds=args.seeds)
    if args.sim_m2 or args.sim_all:
        run_m2_sim(quick=args.quick, seeds=args.seeds)
    if args.baselines:
        run_baselines(quick=args.quick, seeds=args.seeds)
    if args.sensitivity:
        run_sensitivity(quick=args.quick, seeds=args.seeds)
    if args.tables:
        run_tables()
    if args.figures:
        run_figures()
    if args.testbed_m1:
        run_m1_testbed(stage=args.stage)
    if args.testbed_m2:
        run_m2_testbed(stage=args.stage, quick=args.quick)


if __name__ == "__main__":
    main()
