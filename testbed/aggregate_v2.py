"""
aggregate_v2.py - Analysis of the v2 real-stack campaign (testbed/runs_v2), exactly as fixed in
testbed/PREREGISTRATION_runs_v2.md before the runs. Nothing here is tuned to the data.

    python testbed/aggregate_v2.py                                  # -> results_v3/realstack_v2/
    python testbed/aggregate_v2.py --runs-dir <dir> --out-dir <dir>  # e.g. a smoke test

Per run: validity (pre-registered rule), backend variance per 0.1 s tick (L2), largest one-tick burst, R~ curve,
PgBouncer clients waiting, delivered-arrival Fano factor. Per contrast: per-seed log ratio of two policies run on
the same arrival schedule (checked by schedule_sha256), mean with a 95% t-interval over seeds, reported as a ratio.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import ampmetric as am  # noqa: E402

BASE_DIR = Path(__file__).resolve().parent
TICK_MS = 100.0
MAX_LOST_FRACTION = 0.01
LADDER = (1, 2, 4, 8, 16)
STAGES = {"L": "400 requests/s, Zipf 1.5, pool 24", "H": "as L, pool 5", "F": "as L, cache flush every 40 s"}

# Pre-registered contrasts (numerator, denominator); the primary family is marked True
CONTRASTS = [
    ("L", "jitter+coalesce", "jitter", True), ("H", "jitter+coalesce", "jitter", True),
    ("L", "coalesce", "identical", True), ("H", "coalesce", "identical", True),
    ("L", "slot-x17", "slot", True), ("F", "slot-x17", "slot", True),
    ("L", "identical", "jitter", False), ("H", "identical", "jitter", False), ("F", "identical", "jitter", False),
    ("L", "slot", "jitter", False), ("L", "slot-x17", "jitter", False),
    ("F", "slot", "jitter", False), ("F", "slot-x17", "jitter", False),
]
INTERACTIONS = [("jitter+coalesce", "jitter"), ("coalesce", "identical")]   # ratio in H divided by ratio in L


def load(runs_dir: Path) -> List[Dict]:
    runs = []
    for stage_dir in sorted(p for p in runs_dir.iterdir() if p.is_dir()):
        for cell in sorted(p for p in stage_dir.iterdir() if p.is_dir()):
            if not (cell / "summary.json").exists():
                continue
            s = json.loads((cell / "summary.json").read_text())
            m = json.loads((cell / "meta.json").read_text())
            pol, _, seed = cell.name.rpartition("_s")
            s.update({"stage": stage_dir.name, "policy_name": pol.rsplit("_", 1)[0], "seed": int(seed), "cell": f"{stage_dir.name}/{cell.name}",
                      "meta": m})
            runs.append(s)
    return runs


def validity(run: Dict, modal_sha: Dict[int, str]) -> List[str]:
    """Pre-registered rule; returns the list of reasons a run fails (empty = valid)."""
    m = run["meta"]
    reasons = []
    if float(m["lag_ms"]["p99"]) >= TICK_MS:
        reasons.append(f"p99 dispatch lag {m['lag_ms']['p99']:.0f} ms >= 100 ms")
    backend = float(run.get("backend_requests", 0.0))
    if backend > 0 and abs(float(run.get("L2_vs_L3_total_gap", 0.0))) / backend > MAX_LOST_FRACTION:
        reasons.append(f"{run['L2_vs_L3_total_gap']:.0f} of {backend:.0f} backend requests lost")
    pool = int(m["load"]["pool"])
    for when in ("stack_before", "stack_after"):
        applied = m.get(when, {}).get("pgbouncer_default_pool_size")
        if applied != pool:
            reasons.append(f"PgBouncer pool {applied} ({when}) != configured {pool}")
    if m.get("schedule_sha256") != modal_sha.get(run["seed"]):
        reasons.append("arrival schedule differs from the other runs of this seed")
    return reasons


def t_ci(x: List[float]):
    x = np.asarray(x, float)
    n = x.size
    mu = float(x.mean())
    if n < 2:
        return mu, float("nan"), float("nan"), float("nan")
    se = float(x.std(ddof=1)) / math.sqrt(n)
    h = float(stats.t.ppf(0.975, n - 1)) * se
    p = float(2 * stats.t.sf(abs(mu) / se, n - 1)) if se > 0 else 0.0
    return mu, mu - h, mu + h, p


def contrast(runs: Dict, stage: str, num: str, den: str, key: str = "var_L2_per_tick") -> Dict:
    a, b = runs.get((stage, num), {}), runs.get((stage, den), {})
    seeds = sorted(set(a) & set(b))
    logs = [math.log(a[s][key] / b[s][key]) for s in seeds if a[s][key] > 0 and b[s][key] > 0]
    mu, lo, hi, p = t_ci(logs) if logs else (float("nan"),) * 4
    out = {"stage": stage, "num": num, "den": den, "n": len(logs), "seeds": seeds, "per_seed": [math.exp(v) for v in logs],
           "ratio": math.exp(mu) if logs else float("nan"), "lo": math.exp(lo) if not math.isnan(lo) else float("nan"),
           "hi": math.exp(hi) if not math.isnan(hi) else float("nan"), "p": p}
    out["decision"] = ("lower" if out["hi"] < 1 else "higher" if out["lo"] > 1 else "not distinguishable") if out["n"] >= 2 else "n < 2"
    return out


def holm(ps: List[float]) -> List[float]:
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run_max = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run_max = max(run_max, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run_max
    return adj


def fmt(c: Dict) -> str:
    if c["n"] == 0:
        return "no pairs"
    if c["n"] == 1:
        return f"{c['ratio']:.2f} (one seed)"
    return f"{c['ratio']:.2f} [{c['lo']:.2f}, {c['hi']:.2f}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", default=str(BASE_DIR / "runs_v2"))
    ap.add_argument("--out-dir", default=str(BASE_DIR.parent / "results_v3" / "realstack_v2"))
    args = ap.parse_args()
    runs_dir, out = Path(args.runs_dir), Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    all_runs = load(runs_dir)
    if not all_runs:
        sys.exit(f"no completed runs under {runs_dir}")
    by_seed: Dict[int, Dict[str, int]] = {}
    for r in all_runs:
        by_seed.setdefault(r["seed"], {}).setdefault(r["meta"].get("schedule_sha256"), 0)
        by_seed[r["seed"]][r["meta"].get("schedule_sha256")] += 1
    modal_sha = {s: max(c, key=c.get) for s, c in by_seed.items()}
    for r in all_runs:
        r["invalid_reasons"] = validity(r, modal_sha)
    valid = [r for r in all_runs if not r["invalid_reasons"]]
    code_hashes = sorted({r["meta"].get("code_sha256") for r in all_runs})

    def index(rs):
        d: Dict = {}
        for r in rs:
            d.setdefault((r["stage"], r["policy_name"]), {})[r["seed"]] = r
        return d

    idx_valid, idx_all = index(valid), index(all_runs)
    results = [contrast(idx_valid, st, a, b) for st, a, b, _ in CONTRASTS]
    sens = [contrast(idx_all, st, a, b) for st, a, b, _ in CONTRASTS]
    bursts = [contrast(idx_valid, st, a, b, "max_L2_burst") for st, a, b, _ in CONTRASTS]
    prim = [i for i, (_, _, _, pr) in enumerate(CONTRASTS) if pr and results[i]["n"] >= 2]
    adj = holm([results[i]["p"] for i in prim])
    for i, pa in zip(prim, adj):
        results[i]["p_holm"] = pa

    inter = []
    for a, b in INTERACTIONS:
        ra, rb = idx_valid.get(("H", a), {}), idx_valid.get(("H", b), {})
        la, lb = idx_valid.get(("L", a), {}), idx_valid.get(("L", b), {})
        seeds = sorted(set(ra) & set(rb) & set(la) & set(lb))
        d = [math.log(ra[s]["var_L2_per_tick"] / rb[s]["var_L2_per_tick"]) - math.log(la[s]["var_L2_per_tick"] / lb[s]["var_L2_per_tick"])
             for s in seeds]
        mu, lo, hi, p = t_ci(d) if d else (float("nan"),) * 4
        inter.append({"num": a, "den": b, "n": len(d), "ratio_of_ratios": math.exp(mu) if d else float("nan"),
                      "lo": math.exp(lo) if d and not math.isnan(lo) else float("nan"),
                      "hi": math.exp(hi) if d and not math.isnan(hi) else float("nan"), "p": p})

    # ------------------------------------------------------------------ report
    L = ["# Real-stack campaign v2 (pre-registered)\n",
         f"Analysis plan: testbed/PREREGISTRATION_runs_v2.md. Runs: {runs_dir}. {len(all_runs)} completed runs, {len(valid)} valid. "
         f"tb.py code versions (sha256): {', '.join(h[:12] for h in code_hashes if h)}.\n",
         "Ratios are paired: both runs of a seed used the same pre-generated arrival schedule (same schedule_sha256). "
         "Mean of the per-seed log ratios with a 95% t-interval over seeds, shown as a ratio [interval]. 'lower' / 'higher' means "
         "the interval excludes 1. Holm-adjusted p-values over the primary family are a sensitivity check.\n",
         "## Per policy (valid runs)\n",
         "| stage | policy | runs | G | backend variance per tick | largest one-tick burst | R~ at 1 / 2 / 4 / 8 / 16 | decisions at own peak | "
         "PgBouncer clients waiting p99 / max | delivered Fano (L1) | dispatch lag p99 max (ms) |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for (st, pol), seeds in sorted(idx_valid.items()):
        rs = list(seeds.values())
        rts = []
        for dlt in LADDER:
            v = [row["Rt"] for r in rs for row in r.get("cache_pair", []) if row["delta"] == dlt]
            rts.append(f"{np.mean(v):.2f}" if v else "n/a")
        tally: Dict[str, int] = {}
        for r in rs:
            pk = max(r["cache_pair"], key=lambda row: row["Rt"])
            k = am.classify(pk["Rt_lo"], pk["Rt_hi"], eps=0.05)
            tally[k] = tally.get(k, 0) + 1
        pw = [r.get("pooler") or {} for r in rs]
        L.append(f"| {st} | {pol} | {len(rs)} | {np.mean([r['G'] for r in rs]):.3f} | {np.mean([r['var_L2_per_tick'] for r in rs]):.2f} | "
                 f"{max(r['max_L2_burst'] for r in rs):.0f} | {' / '.join(rts)} | {', '.join(f'{k} {v}' for k, v in sorted(tally.items()))} | "
                 f"{np.mean([p.get('cl_waiting_p99', float('nan')) for p in pw]):.1f} / {max(p.get('cl_waiting_max', 0) for p in pw)} | "
                 f"{np.mean([r.get('fano_L1_delivered', float('nan')) for r in rs]):.2f} | {max(r['meta']['lag_ms']['p99'] for r in rs):.1f} |")
    L += ["", "## Contrasts: backend variance ratio (valid runs)\n",
          "| stage | contrast | primary | seeds | ratio [95% CI] | decision | Holm p | largest-burst ratio | including invalid runs |",
          "|---|---|---|---|---|---|---|---|---|"]
    for (st, a, b, pr), c, bu, se in zip(CONTRASTS, results, bursts, sens):
        ph = f"{c['p_holm']:.3f}" if "p_holm" in c else "-"
        L.append(f"| {st} | {a} / {b} | {'yes' if pr else 'no'} | {c['n']} | {fmt(c)} | {c['decision']} | {ph} | {fmt(bu)} | {fmt(se)} (n={se['n']}) |")
    L += ["", "## Does the coalescing effect change with utilisation? (H ratio / L ratio, per seed)\n",
          "| contrast | seeds | ratio of ratios [95% CI] |", "|---|---|---|"]
    for it in inter:
        ci = f"{it['ratio_of_ratios']:.2f} [{it['lo']:.2f}, {it['hi']:.2f}]" if it["n"] >= 2 else "n < 2"
        L.append(f"| {it['num']} / {it['den']} | {it['n']} | {ci} |")
    inval = [r for r in all_runs if r["invalid_reasons"]]
    L += ["", "## Excluded runs, reported as outcomes\n"]
    if inval:
        L += ["| run | reasons | requests scheduled | backend requests/s | G | lag mean / p99 / max (ms) | clients waiting max |",
              "|---|---|---|---|---|---|---|"]
        for r in inval:
            m, ld = r["meta"], r["meta"]["load"]
            span = float(ld["duration_s"]) - float(ld["warm_s"])
            L.append(f"| {r['cell']} | {'; '.join(r['invalid_reasons'])} | {m['n_requests']} | {r['backend_requests'] / span:.1f} | {r['G']:.3f} | "
                     f"{m['lag_ms']['mean']:.1f} / {m['lag_ms']['p99']:.1f} / {m['lag_ms']['max']:.1f} | {(r.get('pooler') or {}).get('cl_waiting_max', 'n/a')} |")
    else:
        L.append("None.")
    offs = [r["meta"].get(w, {}).get("clock_offset_ms") for r in all_runs for w in ("stack_before", "stack_after")]
    offs = [o for o in offs if o is not None]
    L += ["", "## Checks\n",
          f"- Arrival schedules: {sum(1 for c in by_seed.values() if len(c) == 1)} of {len(by_seed)} seeds have one schedule for all their runs.",
          f"- Client-server clock offset (server - client): {min(offs):.2f} to {max(offs):.2f} ms." if offs else "- Clock offset: not recorded.",
          f"- Applied PgBouncer pool equals the configured pool in {sum(1 for r in all_runs if not any('PgBouncer pool' in x for x in r['invalid_reasons']))} of {len(all_runs)} runs.",
          ""]
    (out / "realstack_v2_results.md").write_text("\n".join(L), encoding="utf-8")
    slim = [{k: v for k, v in r.items() if k != "meta"} | {"t_start": r["meta"].get("t_start"), "code_sha256": r["meta"].get("code_sha256")}
            for r in all_runs]
    (out / "realstack_v2_results.json").write_text(json.dumps({"runs": slim, "contrasts": results, "contrasts_including_invalid": sens,
                                                               "burst_contrasts": bursts, "interactions": inter}, indent=1), encoding="utf-8")

    # ------------------------------------------------------------------ figure: R~ curves, one panel per stage
    colours = {"identical": "#d62728", "jitter": "#1f77b4", "coalesce": "#2ca02c", "jitter+coalesce": "#bcbd22",
               "slot": "#ff7f0e", "slot-x17": "#e377c2"}
    stages = [s for s in STAGES if any(k[0] == s for k in idx_valid)]
    if stages:
        fig, axes = plt.subplots(1, len(stages), figsize=(5 * len(stages), 4.5), sharey=True, squeeze=False)
        for ax, st in zip(axes[0], stages):
            ax.set_title(f"Stage {st}: {STAGES[st]}", fontsize=10)
            ax.axhline(1.0, color="gray", linestyle="--", alpha=0.7, label="R~ = 1")
            for (s2, pol), seeds in sorted(idx_valid.items()):
                if s2 != st:
                    continue
                y = [np.mean([row["Rt"] for r in seeds.values() for row in r["cache_pair"] if row["delta"] == d]) for d in LADDER]
                ax.plot(LADDER, y, marker="o", color=colours.get(pol, "black"), label=f"{pol} (n={len(seeds)})")
            ax.set_xscale("log", base=2)
            ax.set_xticks(LADDER)
            ax.set_xticklabels([str(x) for x in LADDER])
            ax.set_xlabel("window (0.1 s ticks)")
            ax.grid(True, linestyle=":", alpha=0.5)
            ax.legend(fontsize=7, loc="upper left")
        axes[0][0].set_ylabel("R~ (lookups -> backend)")
        plt.tight_layout()
        plt.savefig(out / "realstack_v2_curves.png", dpi=180)
        plt.close()
    print(f"{len(all_runs)} runs ({len(valid)} valid) -> {out / 'realstack_v2_results.md'}")


if __name__ == "__main__":
    main()
