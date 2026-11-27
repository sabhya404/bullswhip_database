"""
aggregate_benchmarks.py - Aggregate paired IMDb and TPC-C M1/M2 runs into results_v3/realstack_bench/.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List

import numpy as np
from scipy import stats

_ROOT = Path(__file__).resolve().parent.parent
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import ampmetric as am  # noqa: E402

M1_POLICIES = ["identical", "jitter", "coalesce", "jitter+coalesce", "slot", "slot-x17"]
M2_POLICIES = ["fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget", "load_shedding", "bullwhip_guard"]


def _ci95_t(vals: List[float]) -> Dict[str, float]:
    arr = np.asarray(vals, dtype=float)
    mean = float(np.mean(arr))
    if arr.size < 2:
        return {"mean": mean, "lo": mean, "hi": mean, "min": float(np.min(arr)), "max": float(np.max(arr)), "n": int(arr.size)}
    se = float(np.std(arr, ddof=1) / np.sqrt(arr.size))
    tcrit = float(stats.t.ppf(0.975, df=arr.size - 1))
    return {
        "mean": mean,
        "lo": mean - tcrit * se,
        "hi": mean + tcrit * se,
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "n": int(arr.size),
    }


def _load_runs(mode_dir: Path, policies: List[str], is_m1: bool) -> Dict[str, Dict[int, dict]]:
    out: Dict[str, Dict[int, dict]] = {p: {} for p in policies}
    if not mode_dir.exists():
        return out
    for cell in sorted(mode_dir.iterdir()):
        sp = cell / "summary.json"
        cp = cell / "counts.npz"
        if not sp.exists() or not cp.exists():
            continue
        s = json.loads(sp.read_text(encoding="utf-8"))
        pol = s["cfg"]["policy"]
        seed = int(s["seed"])
        if pol not in out:
            continue
        if is_m1:
            npz = np.load(cp)
            L1 = npz["L1"].astype(float)
            L2 = npz["L2"].astype(float)
            G_cache = float(L2.mean() / max(1e-9, L1.mean()))
            cF2 = (1.0 - G_cache) / max(1e-9, G_cache)
            curve = am.analyze_pair(L1, L2, (1, 2, 4, 8, 16), cF2=cF2, B=200)
            peak_row = max(curve, key=lambda c: c["Rt"])
            s["G_cache"] = G_cache
            s["peak_Rt"] = float(peak_row["Rt"])
            s["decision"] = am.classify(float(peak_row["Rt_lo"]), float(peak_row["Rt_hi"]))
        s["valid"] = bool(s["lag_ms_p99"] < 100.0 and not s.get("other_errors"))
        out[pol][seed] = s
    return out


def _summarize_m1(m1_runs: Dict[str, Dict[int, dict]]) -> tuple[dict, dict]:
    summary = {}
    for pol in M1_POLICIES:
        rs = [m1_runs[pol][k] for k in sorted(m1_runs[pol])]
        if not rs:
            continue
        valid_rs = [r for r in rs if r["valid"]]
        use_rs = valid_rs if valid_rs else rs
        summary[pol] = {
            "n_runs": len(rs),
            "n_valid": len(valid_rs),
            "max_lag_p99": max(r["lag_ms_p99"] for r in rs),
            "mean_L2": float(np.mean([r["mean_L2"] for r in use_rs])),
            "var_L2": _ci95_t([r["var_L2"] for r in use_rs]),
            "G_cache": float(np.mean([r["G_cache"] for r in use_rs])),
            "peak_Rt": float(np.mean([r["peak_Rt"] for r in use_rs])),
            "n_amplifies": sum(1 for r in use_rs if r["decision"] == "amplifies"),
        }

    contrasts = {}
    for num, den in [
        ("coalesce", "identical"),
        ("jitter+coalesce", "jitter"),
        ("coalesce", "jitter"),
        ("jitter", "identical"),
        ("slot", "jitter"),
        ("slot-x17", "jitter"),
    ]:
        common = sorted(
            k for k in (set(m1_runs.get(num, {})) & set(m1_runs.get(den, {})))
            if m1_runs[num][k]["valid"] and m1_runs[den][k]["valid"]
        )
        if not common:
            continue
        ratios = [m1_runs[num][k]["var_L2"] / max(1e-9, m1_runs[den][k]["var_L2"]) for k in common]
        ci = _ci95_t(ratios)
        ci["reduction_pct"] = 100.0 * (1.0 - ci["mean"])
        contrasts[f"{num}/{den}"] = ci
    return summary, contrasts


def _summarize_m2(m2_runs: Dict[str, Dict[int, dict]]) -> dict:
    out = {}
    for pol in M2_POLICIES:
        rs = [m2_runs[pol][k] for k in sorted(m2_runs[pol])]
        if not rs:
            continue
        out[pol] = {
            "n_runs": len(rs),
            "n_valid_open_loop": sum(1 for r in rs if r["valid"]),
            "max_lag_p99": max(r["lag_ms_p99"] for r in rs),
            "total_other_errors": sum(sum(r.get("other_errors", {}).values()) for r in rs),
            "mean_L1": float(np.mean([r["mean_L1"] for r in rs])),
            "var_L1": _ci95_t([r["var_L1"] for r in rs]),
            "success_rate_pct": _ci95_t([100.0 * float(r["success_rate"]) for r in rs]),
            "wasted_work_mean": float(np.mean([r["wasted_work"] for r in rs])),
            "deadlocks_mean": float(np.mean([r.get("deadlocks", 0) for r in rs])),
        }
    return out


def aggregate(runs_root: Path, out_dir: Path) -> Dict:
    payload = {}
    lines = ["# Real Benchmark Results: IMDb and TPC-C\n"]
    for bench in ("imdb", "tpcc"):
        m1_runs = _load_runs(runs_root / f"{bench}_m1", M1_POLICIES, is_m1=True)
        m2_runs = _load_runs(runs_root / f"{bench}_m2", M2_POLICIES, is_m1=False)
        m1_sum, m1_con = _summarize_m1(m1_runs)
        m2_sum = _summarize_m2(m2_runs)
        payload[bench] = {"m1": {"policies": m1_sum, "contrasts": m1_con}, "m2": {"policies": m2_sum}}

        if m1_sum:
            lines.append(f"## {bench.upper()} M1 Cache + Pooler (`pool = 24`, `lam = 400 req/s`)\n")
            lines.append("| policy | valid | max lag (ms) | mean L2 | var L2 [95% CI] | peak R~ |")
            lines.append("|---|---:|---:|---:|---|---:|")
            for pol in M1_POLICIES:
                if pol not in m1_sum:
                    continue
                r = m1_sum[pol]
                v = r["var_L2"]
                lines.append(f"| {pol} | {r['n_valid']}/{r['n_runs']} | {r['max_lag_p99']:.2f} | {r['mean_L2']:.2f} | {v['mean']:.2f} [{v['lo']:.2f}, {v['hi']:.2f}] | {r['peak_Rt']:.2f} |")
            lines.append("\n| contrast | n | var ratio [95% CI] | reduction |")
            lines.append("|---|---:|---|---:|")
            for k, c in m1_con.items():
                lines.append(f"| {k} | {c['n']} | {c['mean']:.3f} [{c['lo']:.3f}, {c['hi']:.3f}] | {c['reduction_pct']:.1f}% |")
            lines.append("")

        if m2_sum:
            lines.append(f"## {bench.upper()} M2 Retries (`periodic` overload)\n")
            lines.append("| policy | open-loop valid | max lag (ms) | mean L1 | var L1 | success % (range) | wasted | deadlocks |")
            lines.append("|---|---:|---:|---:|---|---|---:|---:|")
            for pol in M2_POLICIES:
                if pol not in m2_sum:
                    continue
                r = m2_sum[pol]
                s = r["success_rate_pct"]
                lines.append(
                    f"| {pol} | {r['n_valid_open_loop']}/{r['n_runs']} | {r['max_lag_p99']:.1f} | {r['mean_L1']:.2f} | "
                    f"{r['var_L1']['mean']:.1f} | {s['mean']:.1f}% ({s['min']:.1f}--{s['max']:.1f}) | "
                    f"{r['wasted_work_mean']:.0f} | {r['deadlocks_mean']:.1f} |"
                )
            lines.append("")

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "bench_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (out_dir / "bench_results.md").write_text("\n".join(lines), encoding="utf-8")
    return payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-root", type=Path, default=_ROOT / "testbed" / "runs_bench")
    ap.add_argument("--out-dir", type=Path, default=_ROOT / "results_v3" / "realstack_bench")
    args = ap.parse_args()
    aggregate(args.runs_root, args.out_dir)
    print((args.out_dir / "bench_results.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
