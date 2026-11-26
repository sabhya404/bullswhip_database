"""
run_tests.py - Unified test runner for Bullwhip Database research suites.

Runs:
1. Mathematical validation suite (V1-V11, 141 gated checks)
2. M1 layered simulator self-check suite (S1-S5, 40 checks)
3. M2 retry simulator self-checks (17 checks)
4. Phase 1 regression suite (11 checks)
5. Testbed offline checks (5 checks; no database needed)

Usage:
    python run_tests.py          # Full verification run
    python run_tests.py --quick  # Fast smoke test
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Run all Bullwhip Database test suites.")
    parser.add_argument("--quick", action="store_true", help="Run with reduced sample sizes for fast smoke testing.")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    tests = [
        ("Mathematical Validation Suite (141 checks)", root / "tests" / "test_validation_suite.py"),
        ("M1 Simulator Self-Check Suite (40 checks)", root / "tests" / "test_m1_selfcheck.py"),
        ("M2 Retry Simulator Self-Check Suite (17 checks)", root / "tests" / "test_m2_selfcheck.py"),
        ("Phase 1 Regression Suite (11 checks)", root / "tests" / "test_phase1_fixes.py"),
        ("Testbed Offline Checks (5 checks)", root / "tests" / "test_testbed_offline.py"),
    ]

    print("=" * 70)
    print(" BULLWHIP DATABASE RESEARCH - UNIFIED TEST SUITE")
    print("=" * 70)

    all_passed = True
    for name, script in tests:
        print(f"\n>>> Running: {name}")
        cmd = [sys.executable, str(script)]
        if args.quick:
            cmd.append("--quick")
        res = subprocess.run(cmd, cwd=str(root))
        if res.returncode != 0:
            all_passed = False
            print(f"FAILED: {name} (exit code {res.returncode})")
        else:
            print(f"COMPLETED: {name}")

    print("\n" + "=" * 70)
    if all_passed:
        print(" ALL TEST SUITES FINISHED SUCCESSFULLY!")
    else:
        print(" SOME TESTS ENCOUNTERED FAILURES.")
    print("=" * 70)
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
