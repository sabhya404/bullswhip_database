"""
v2_overload_onset.py - Descriptive diagnostic of the v2 campaign, NOT part of the pre-specified analysis
(testbed/PREREGISTRATION_runs_v2.md, deviation D-3): when does the PgBouncer client queue build up?

For every v2 run it reads the raw SHOW POOLS samples (pooler.npz, 0.1 s) and reports, relative to the start of
dispatch (meta.json t_start; the warm-up fills every key just before it, so the first expiry wave is at about one TTL),
the first time the number of waiting clients reaches 10, 50 and 100, the median number waiting after 20 s, the
maximum, and how long the run actually took. It also copies each run's settings (load, TTL) and the client-server
clock offsets from meta.json, so that experiments/paper_numbers.py can take every v2 number from results_v3/.

    python testbed/v2_overload_onset.py      # -> results_v3/realstack_v2/overload_onset.json
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

BASE_DIR = Path(__file__).resolve().parent
RUNS = BASE_DIR / "runs_v2"
OUT = BASE_DIR.parent / "results_v3" / "realstack_v2" / "overload_onset.json"
THRESHOLDS = (10, 50, 100)


def main():
    rows = []
    for stage_dir in sorted(p for p in RUNS.iterdir() if p.is_dir()):
        for cell in sorted(p for p in stage_dir.iterdir() if p.is_dir()):
            if not (cell / "summary.json").exists():
                continue
            meta = json.loads((cell / "meta.json").read_text())
            z = np.load(cell / "pooler.npz")
            t = z["t"] - float(meta["t_start"])
            w = z["cl_waiting"]
            pol, _, seed = cell.name.rpartition("_s")
            row = {"stage": stage_dir.name, "policy": pol.rsplit("_", 1)[0], "seed": int(seed), "cell": f"{stage_dir.name}/{cell.name}",
                   "ttl_s": float(meta["policy"]["ttl_s"]), "pool": int(meta["load"]["pool"]),
                   "waiting_max": int(w.max()), "waiting_median_after_20s": float(np.median(w[t > 20.0])),
                   "run_length_s": float(t[-1]), "t_start": float(meta["t_start"]),
                   "settings": {k: meta["load"][k] for k in ("lam", "pool", "db_sleep_s", "workers", "duration_s", "warm_s", "flush_every_s")},
                   "clock_offset_ms": [meta.get(w_, {}).get("clock_offset_ms") for w_ in ("stack_before", "stack_after")]}
            for th in THRESHOLDS:
                hit = np.nonzero(w >= th)[0]
                row[f"first_waiting_ge_{th}_s"] = float(t[hit[0]]) if hit.size else None
            rows.append(row)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"note": "descriptive diagnostic, not part of the pre-specified analysis (deviation D-3)",
                               "time_origin": "start of dispatch (meta.json t_start)", "runs": rows}, indent=1), encoding="utf-8")
    print(f"{len(rows)} runs -> {OUT}")


if __name__ == "__main__":
    main()
