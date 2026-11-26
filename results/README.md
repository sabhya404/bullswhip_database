# results/ — default (scratch) output folder

**The paper does not use the files in this folder. Its results are in `../results_v3/`.**

When run without `--out-dir`, `reproduce.py`, the experiment scripts and the aggregators write here, so a quick run or a rerun cannot overwrite the paper's results.

What is here now:
- `simulation/validation_results.{json,md}` and `simulation/m1_selfcheck.md` are rewritten by every `python run_tests.py`. `experiments/paper_numbers.py` reads the V9 false-positive rates from `validation_results.json`.
- `realstack/m2_realstack_results.{json,md}` is the old real-stack retry table (Table III of earlier drafts). That table is **withdrawn**, because its raw runs in `testbed/runs_m2/` contain no database work. The file stays only because `tests/test_phase1_fixes.py` checks its format.
- Everything else (`simulation/m1_*`, `simulation/m2_*`, `figures/`, `realstack/realstack_results.*`) is output from older code. Before 17 Oct 2026 the M2 simulator dropped timed-out work at no cost, and `m1_results.md` here came from a quick-mode run. Do not quote these numbers.
