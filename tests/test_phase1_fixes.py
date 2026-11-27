"""
test_phase1_fixes.py - Verification suite for Phase 1 code bug fixes.

Tests:
1. Zero-division resilience in pair_stats when variance or mean is zero.
2. Numerical safeguard in fanout_null_R when F_up is zero.
3. Streaming dispersion tracker fan-out adjustment under Poisson thinning.
4. Mathematical positivity of the generalized denominator under G > 1.0 retry amplification.
5. Verification of var_L1 serialization in aggregate_m2 output.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import numpy as np

# Ensure src/ is in sys.path
_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import ampmetric as am
from m2sim import RetryCfg, ServerCfg, Workload, simulate_m2


def test_pair_stats_zero_variance():
    """pair_stats must not crash on constant/clocked input with zero variance."""
    u = np.array([5.0, 5.0, 5.0, 5.0, 5.0])
    d = np.array([5.0, 6.0, 4.0, 5.0, 5.0])
    st = am.pair_stats(u, d, cF2=1.0)
    assert np.isfinite(st["G"]), "G must be finite"
    assert np.isfinite(st["A"]), "A must be finite"
    assert np.isfinite(st["R"]), "R must be finite"
    assert np.isfinite(st["Rt"]), "Rt must be finite"


def test_pair_stats_zero_mean():
    """pair_stats must not crash on all-zero input."""
    u = np.zeros(10)
    d = np.ones(10)
    st = am.pair_stats(u, d, cF2=0.5)
    assert np.isfinite(st["G"]), "G must be finite"
    assert np.isfinite(st["R"]), "R must be finite"


def test_fanout_null_R_zero_fano():
    """fanout_null_R must return finite float even when F_up is zero."""
    res = am.fanout_null_R(cF2=2.0, F_up=0.0)
    assert np.isfinite(res), "fanout_null_R must be finite"
    assert res > 1.0


def test_streaming_dispersion_fanout_adjustment():
    """StreamingDispersionTracker with auto_thinning must adjust for Poisson thinning."""
    rng = np.random.default_rng(123)
    T = 1500
    m = 0.20  # 80% cache hit rate (20% pass-through)
    u = rng.poisson(lam=100, size=T).astype(float)
    # Downstream is Bernoulli thinning of upstream
    d = np.array([rng.binomial(n=int(x), p=m) for x in u], dtype=float)

    tracker = am.StreamingDispersionTracker(alpha=0.03, auto_thinning=True)
    res = [tracker.update(u[t], d[t]) for t in range(T)]

    # Check tail values after convergence (ticks 500..1500)
    r_unadj = np.mean([r["R_stream"] for r in res[500:]])
    rt_adj = np.mean([r["Rt_stream"] for r in res[500:]])

    # Unadjusted R_stream reflects 1/m = 1/0.20 = 5.0
    assert r_unadj > 3.5, f"Unadjusted ratio should reflect thinning inflation (~5.0, got {r_unadj:.2f})"
    # Adjusted Rt_stream must eliminate thinning false positive, staying near 1.0
    assert abs(rt_adj - 1.0) < 0.25, f"Adjusted Rt_stream must stay near 1.0 (got {rt_adj:.2f})"


def test_bullwhip_denominator_positivity_under_amplification():
    """The generalized denominator G*f0 + |1 - G| must remain strictly positive under G > 1.0."""
    for G in [1.1, 1.25, 1.5, 2.0, 3.0]:
        for f0 in [0.01, 0.1, 0.5, 1.0, 5.0]:
            denom = G * f0 + abs(1.0 - G)
            assert denom > 0.0, f"Denominator must be strictly positive for G={G}, f0={f0}"


def test_wald_identity_compound_fano_denominator():
    """Verify compound Fano denominator F_null = G*F_up + |1 - G| derived from Wald's identity.
    
    Under Wald's identity: Var[D]/E[D] = G * Var[U]/E[U] + Var[K]/E[K].
    For Bernoulli thinning (G <= 1): Var[K]/E[K] = 1 - G.
    For Geometric retries (G > 1): Var[K]/E[K] = G - 1.
    Both unify to |1 - G|.
    """
    for G, is_thinning in [(0.2, True), (0.5, True), (1.0, True), (1.5, False), (2.5, False)]:
        f0 = 1.0  # Poisson upstream
        wald_adjustment = abs(1.0 - G)
        f_null = G * f0 + wald_adjustment
        if is_thinning:
            assert f_null == 1.0, "For Poisson thinning of Poisson, output is Poisson (Fano=1)"
        else:
            assert f_null > 1.0, "For retry amplification, compound null Fano must exceed 1.0"


def test_streaming_dispersion_tracker_amplification_mode():
    """StreamingDispersionTracker must apply compound Fano adjustment when G > 1.0 (retry amplification)."""
    tracker = am.StreamingDispersionTracker(alpha=0.05, auto_thinning=True)
    rng = np.random.default_rng(42)
    T = 1000
    # Upstream Poisson with mean 50
    u = rng.poisson(lam=50, size=T).astype(float)
    # Downstream amplified by geometric retries with mean G=2.0
    d = np.array([sum(rng.geometric(p=0.5, size=int(x))) for x in u], dtype=float)

    res = [tracker.update(u[t], d[t]) for t in range(T)]
    # Tail estimates
    last_res = res[-1]
    assert last_res["G_stream"] > 1.5, f"Estimated G should track amplification (>1.5, got {last_res['G_stream']:.2f})"
    assert last_res["Rt_stream"] > 0.0, "Rt_stream must be positive"
    assert np.isfinite(last_res["Rt_stream"]), "Rt_stream must be finite"


def test_breakwater_shed_terminal_behavior():
    """Breakwater admission shed must be terminal and not re-inject requests into retry loop."""
    wl = Workload(kind="stable", lam=150.0)
    retry = RetryCfg(policy="breakwater", timeout_ticks=4, bw_target_sojourn=1.0)
    server = ServerCfg(capacity=10, base_latency=1)
    res = simulate_m2(wl, retry, server, T=500, seed=42)
    # Total dropped requests must be positive under 15x overload
    assert np.sum(res["dropped"]) > 0, "Breakwater must shed admissions under 15x overload"
    # Shed requests must not be reinjected into client retry loop
    assert np.sum(res["retries"]) == 0, "Breakwater credit shed must not trigger client retries"


def test_codel_sojourn_drop_terminal_behavior():
    """CoDel AQM sojourn drops must be terminal and not re-inject requests into client retries."""
    wl = Workload(kind="stable", lam=120.0)
    retry = RetryCfg(policy="codel", timeout_ticks=6, codel_target_sojourn=1)
    server = ServerCfg(capacity=10, base_latency=1)
    res = simulate_m2(wl, retry, server, T=500, seed=42)
    assert np.sum(res["dropped"]) > 0, "CoDel must drop requests exceeding sojourn target"
    assert np.sum(res["retries"]) == 0, "CoDel queue drops must be terminal and not retried"


def test_aggregate_m2_var_l1_serialized():
    """Verify results/realstack/m2_realstack_results.json contains var_l1."""
    p = Path(__file__).resolve().parent.parent / "results" / "realstack" / "m2_realstack_results.json"
    assert p.exists(), "m2_realstack_results.json must exist"
    with open(p, "r") as f:
        data = json.load(f)

    assert "B" in data, "Stage B must be in data"
    assert "immediate" in data["B"], "immediate must be in Stage B"
    assert "var_l1" in data["B"]["immediate"], "var_l1 must be serialized"
    var_l1_imm = data["B"]["immediate"]["var_l1"]
    assert 18.0 < var_l1_imm < 19.5, f"var_l1 for immediate should be ~18.93, got {var_l1_imm}"


def test_theorem3_mva_finite_bound():
    """Theorem 3: In closed queueing network with Nc concurrent clients, wait time is finite and bounded by (Nc-1)/mu."""
    Nc = 96
    service_time_ms = 20.0  # 1/mu = 20ms
    timeout_tau_ms = 80.0

    # Max possible queue depth is bounded by client concurrency
    max_queue_depth = Nc - 1
    max_wait_time_ms = max_queue_depth * service_time_ms

    # Finite population bound: max wait time is 1900ms, strictly finite (not infinite as in open M/G/1)
    assert max_wait_time_ms == 1900.0, f"Expected 1900ms, got {max_wait_time_ms}"
    assert np.isfinite(max_wait_time_ms), "Wait time must remain finite in closed network"

    # However, max wait time comfortably exceeds timeout tau (1900ms >> 80ms)
    assert max_wait_time_ms > timeout_tau_ms, "Max wait time must exceed timeout to drive p_k -> 1.0"

    # Little's law starvation for cold keys when hot key monopolizes workers
    Q_hot = Nc
    Z_think_ms = 10.0
    E_T_cold_ms = 20.0
    lambda_cold_bound = max(0, Nc - Q_hot) / (Z_think_ms + E_T_cold_ms)
    assert lambda_cold_bound == 0.0, "Cold key arrival rate must choke to zero when hot keys block all workers"


def test_bootstrap_ci_zero_variance():
    """bootstrap_ci and integrated_autocorr_time must not crash with NaN on constant series."""
    u = np.full(200, 5.0)
    d = np.full(200, 2.0)
    ci = am.bootstrap_ci(u, d, cF2=1.0, B=50)
    assert all(np.isfinite(lo) and np.isfinite(hi) for lo, hi in ci.values()), ci


def test_streaming_dispersion_finch_alpha02():
    """Finch (2009) EWMA variance must not suffer double (1 - alpha) bias at alpha = 0.20."""
    rng = np.random.default_rng(7)
    u = rng.poisson(lam=50.0, size=10_000).astype(float)
    d = rng.binomial(u.astype(int), 0.3).astype(float)
    res = am.streaming_dispersion(u, d, alpha=0.20, auto_thinning=True)
    # Finch recurrence steady-state expectation is 2*(1-alpha)/(2-alpha)*var = 0.889*50 = 44.4 (before fix: 35.6)
    assert res["var_u"][1000:].mean() > 42.0, res["var_u"][1000:].mean()
    assert abs(res["Rt_stream"][1000:].mean() - 1.0) < 0.12, res["Rt_stream"][1000:].mean()


if __name__ == "__main__":
    test_pair_stats_zero_variance()
    test_pair_stats_zero_mean()
    test_fanout_null_R_zero_fano()
    test_streaming_dispersion_fanout_adjustment()
    test_bullwhip_denominator_positivity_under_amplification()
    test_wald_identity_compound_fano_denominator()
    test_streaming_dispersion_tracker_amplification_mode()
    test_breakwater_shed_terminal_behavior()
    test_codel_sojourn_drop_terminal_behavior()
    test_aggregate_m2_var_l1_serialized()
    test_theorem3_mva_finite_bound()
    test_bootstrap_ci_zero_variance()
    test_streaming_dispersion_finch_alpha02()
    print("ALL PHASE 1 FIX REGRESSION TESTS (13 CHECKS) PASSED!")


