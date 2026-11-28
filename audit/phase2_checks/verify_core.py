"""
verify_core.py - Independent audit verification of the paper's core mechanisms.

Written by the AUDIT (Phase 2), separate from the author's own tests/. It re-derives the
central claims from first principles against src/ to confirm they are implemented as the paper
states. Run with the pinned env:

    PYTHONPATH=src <venv>/python audit/phase2_checks/verify_core.py

Exit 0 = all audit checks pass. Each check prints PASS/FAIL with the quantity verified.
These are verification tests (they confirm correct behaviour), not fix-regression tests:
the audit found no correctness bug requiring a code change, so there is nothing to "fix-and-prove".
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import ampmetric as am          # noqa: E402
import m1sim                    # noqa: E402
import m2sim                    # noqa: E402

fails = []


def check(name: str, ok: bool, detail: str) -> None:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    if not ok:
        fails.append(name)


# 1. R~ code formula == paper closed form  R~ = F_dn / (G*F_up + |1-G|)  for Bernoulli thinning.
#    pair_stats returns Rt = R/(1+cF2/F_up); the audit claims this equals the paper's denominator form.
rng = np.random.default_rng(0)
up = rng.poisson(30.0, 5000).astype(float)
dn = rng.binomial(up.astype(int), 0.3).astype(float)      # Bernoulli thinning, m=0.3
G = dn.mean() / up.mean()
cF2 = (1.0 - G) / G
st = am.pair_stats(up, dn, cF2)
F_up, F_dn = st["F_up"], st["F_dn"]
paper_rt = F_dn / (G * F_up + abs(1.0 - G))
check("Rtilde_formula_matches_paper", abs(st["Rt"] - paper_rt) < 1e-9,
      f"code Rt={st['Rt']:.6f} vs paper-form={paper_rt:.6f} (|diff|={abs(st['Rt']-paper_rt):.2e})")

# 2. Thinning null must NOT read as amplification: R~ ~ 1 (mean-blind to the 1/m blow-up of raw R).
check("thinning_null_Rtilde_near_one", 0.9 < st["Rt"] < 1.1,
      f"Rt={st['Rt']:.3f} on a pure-thinning null (raw R={st['R']:.2f} would falsely flag)")

# 3. Pure duplication (every event doubled) MUST read as amplification under the retry/compound null.
dup = (dn * 2).astype(float)
Gd = dup.mean() / up.mean()
cF2d = abs(1.0 - Gd)                                        # |1-G| null for G>1 (retry side)
std = am.pair_stats(up, dup, cF2d)
check("duplication_reads_as_amplification", std["Rt"] > 1.2,
      f"Rt={std['Rt']:.2f} when every thinned event is duplicated (should exceed 1)")

# 4. m1 coalescing lowers backend variance vs no coalescing, same seed (the headline M1 result).
wl = m1sim.Workload(kind="stable", lam=300.0)
pool = m1sim.PoolerCfg(capacity=40)
base = dict(n_keys=1000, zipf_s=1.0, ttl=40, regime="identical", fetch_latency=2, mode="ondemand", crn=True)
v_no = m1sim.simulate(wl, m1sim.CacheCfg(coalesce=False, **base), pool, T=20000, seed=101)["L2"].astype(float).var(ddof=1)
v_co = m1sim.simulate(wl, m1sim.CacheCfg(coalesce=True, **base), pool, T=20000, seed=101)["L2"].astype(float).var(ddof=1)
check("m1_coalescing_reduces_backend_variance", v_co < v_no,
      f"var(L2) no-coalesce={v_no:.1f} -> coalesce={v_co:.1f} ({100*(1-v_co/v_no):.0f}% lower)")

# 5. m2 wasted-work model: under sustained overload (lam>C) immediate retries collapse vs fail_fast,
#    and fail_fast does not amplify offered load (G ~ 1, no retries issued).
srv = m2sim.ServerCfg(capacity=100, base_latency=1, queue_limit=None)
ff = m2sim.simulate_m2(m2sim.Workload(kind="stable", lam=150.0),
                       m2sim.RetryCfg(policy="fail_fast", max_retries=3, timeout_ticks=4), srv, T=2000, seed=101)
imm = m2sim.simulate_m2(m2sim.Workload(kind="stable", lam=150.0),
                        m2sim.RetryCfg(policy="immediate", max_retries=3, timeout_ticks=4), srv, T=2000, seed=101)
ff_gain = float(ff["L1"].sum() / max(1, ff["L0"].sum()))
imm_gain = float(imm["L1"].sum() / max(1, imm["L0"].sum()))
check("m2_failfast_no_offered_amplification", abs(ff_gain - 1.0) < 1e-6,
      f"fail_fast offered gain G={ff_gain:.4f} (must be 1: no retries)")
check("m2_immediate_amplifies_offered_load", imm_gain > ff_gain + 0.5,
      f"immediate offered gain G={imm_gain:.3f} > fail_fast {ff_gain:.3f} (retry amplification present)")
check("m2_wasted_work_occurs_under_overload", int(imm["wasted"].sum()) > 0,
      f"wasted completions under immediate retries = {int(imm['wasted'].sum())} (the metastability ingredient)")

# 6. Determinism: simulators are byte-reproducible for a fixed seed (reproducibility claim).
r1 = m1sim.simulate(wl, m1sim.CacheCfg(coalesce=True, **base), pool, T=5000, seed=101)["L2"]
r2 = m1sim.simulate(wl, m1sim.CacheCfg(coalesce=True, **base), pool, T=5000, seed=101)["L2"]
check("m1_simulator_deterministic", bool(np.array_equal(r1, r2)),
      "two runs of the same seed produce identical L2")

print("\n" + ("ALL AUDIT CHECKS PASSED" if not fails else f"{len(fails)} AUDIT CHECK(S) FAILED: {fails}"))
sys.exit(0 if not fails else 1)
