"""
test_m2_selfcheck.py - Analytical self-checks and invariants for Mechanism M2 simulator.

Verifies:
  1. Zero-timeout flow conservation (baseline: 100% success, 0 retries, G = 1.0).
  2. Fail-fast policy strictly emits 0 retries under heavy overload.
  3. Closed-form geometric retry multiplier matches simulation under constant loss.
  4. Immediate retry policy amplifies offered load under capacity saturation.
  5. Retry budget strictly caps total retries <= beta * total fresh requests.
  6. Unbudgeted retries lower goodput below fail-fast under transient overload (wasted-work model).
  7. Retry bookkeeping invariants; wasted work under overload; metastable failure after trigger removal.
"""
import sys
from pathlib import Path

# Ensure src/ is on path
_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import numpy as np

import ampmetric as am
import m2sim as m2


def test_zero_timeout_flow_conservation():
    """When server capacity easily handles arrivals, no requests time out, L1 == L0, success == 1.0."""
    wl = m2.Workload(kind="stable", lam=30.0)
    retry = m2.RetryCfg(policy="exponential_jitter", timeout_ticks=20)
    server = m2.ServerCfg(capacity=100, base_latency=1)
    
    res = m2.simulate_m2(wl, retry, server, T=500, seed=123)
    
    assert np.all(res["retries"] == 0), "Expected 0 retries under infinite capacity"
    assert np.all(res["timeouts"] == 0), "Expected 0 timeouts under infinite capacity"
    assert np.array_equal(res["L0"], res["L1"]), "L1 must equal L0 with zero retries"
    assert res["success_rate"][0] == 1.0, "Success rate must be exactly 100%"
    assert res["mean_attempts"][0] == 1.0, "Mean attempts per request must be exactly 1.0"


def test_fail_fast_zero_retries_under_overload():
    """Under severe overload, fail_fast drops timed-out requests without emitting retries."""
    wl = m2.Workload(kind="stable", lam=100.0)
    retry = m2.RetryCfg(policy="fail_fast", timeout_ticks=2)
    server = m2.ServerCfg(capacity=20, base_latency=1)  # Capacity 20 << Load 100
    
    res = m2.simulate_m2(wl, retry, server, T=300, seed=456)
    
    assert np.sum(res["retries"]) == 0, "fail_fast must never issue retries"
    assert np.sum(res["timeouts"]) > 0, "Overload must cause timeouts"
    assert np.array_equal(res["L0"], res["L1"]), "L1 must equal L0 under fail_fast"
    assert res["mean_attempts"][0] == 1.0


def test_closed_form_retry_multiplier():
    """Closed-form formula (1 - p^(a+1))/(1 - p) must compute exact geometric series."""
    # Test p = 0.5, max_retries = 2 (total 3 attempts) -> 1 + 0.5 + 0.25 = 1.75
    val = m2.theoretical_retry_multiplier(0.5, 2)
    assert abs(val - 1.75) < 1e-12

    # Test p = 0.0 -> 1.0
    assert abs(m2.theoretical_retry_multiplier(0.0, 3) - 1.0) < 1e-12

    # Test p = 1.0 -> 4.0
    assert abs(m2.theoretical_retry_multiplier(1.0, 3) - 4.0) < 1e-12


def test_immediate_retry_amplification():
    """Immediate retries under overload amplify offered traffic (L1 > L0)."""
    wl = m2.Workload(kind="stable", lam=80.0)
    retry = m2.RetryCfg(policy="immediate", max_retries=3, timeout_ticks=2)
    server = m2.ServerCfg(capacity=25, base_latency=1)
    
    res = m2.simulate_m2(wl, retry, server, T=300, seed=789)
    
    mean_attempts = res["mean_attempts"][0]
    assert mean_attempts > 2.0, f"Expected massive retry amplification (got {mean_attempts:.2f})"
    assert np.sum(res["L1"]) > np.sum(res["L0"]), "Total offered load must strictly exceed fresh arrivals"


def test_retry_budget_enforcement():
    """Retry budget policy must strictly limit total retries to <= beta * total fresh requests."""
    beta = 0.10
    wl = m2.Workload(kind="stable", lam=100.0)
    retry = m2.RetryCfg(policy="retry_budget", max_retries=3, timeout_ticks=2, retry_budget_ratio=beta)
    server = m2.ServerCfg(capacity=30, base_latency=1)
    
    res = m2.simulate_m2(wl, retry, server, T=500, seed=999)
    
    total_fresh = np.sum(res["L0"])
    total_retries = np.sum(res["retries"])
    observed_ratio = total_retries / max(1, total_fresh)
    
    assert observed_ratio <= beta + 0.005, f"Retry budget exceeded! {observed_ratio:.4f} > {beta}"


def test_unbudgeted_retries_reduce_goodput_under_transient_overload():
    """With wasted work, retries without a budget lower goodput below fail-fast when load peaks exceed capacity.

    Replaces the earlier 'jitter success >= 0.50' check: that threshold held only while timed-out
    requests were removed from the server queue for free (R3-045). Mean load 40 < C = 50, peaks 60 > C."""
    wl = m2.Workload(kind="periodic", lam=40.0, depth=0.5, period=60)
    server = m2.ServerCfg(capacity=50, base_latency=1)
    succ = {}
    for name, cfg in (
        ("fail_fast", m2.RetryCfg(policy="fail_fast", timeout_ticks=3)),
        ("fixed", m2.RetryCfg(policy="fixed", max_retries=2, timeout_ticks=3, fixed_delay=6)),
        ("exponential_jitter", m2.RetryCfg(policy="exponential_jitter", max_retries=2, timeout_ticks=3, backoff_base=2, backoff_max=12)),
        ("immediate", m2.RetryCfg(policy="immediate", max_retries=2, timeout_ticks=3)),
    ):
        res = m2.simulate_m2(wl, cfg, server, T=500, seed=333)
        succ[name] = res["success_rate"][0]
        if name != "fail_fast":
            assert np.sum(res["retries"]) > 0
    for name in ("fixed", "exponential_jitter", "immediate"):
        assert succ[name] < succ["fail_fast"], f"{name} goodput {succ[name]:.3f} not below fail_fast {succ['fail_fast']:.3f}"


def test_retry_bookkeeping_invariants():
    """Each attempt times out at most once: retries <= max_retries * fresh, L1 = L0 + retries, timeouts <= attempts."""
    wl = m2.Workload(kind="stable", lam=80.0)
    server = m2.ServerCfg(capacity=25, base_latency=1)
    for pol in ("immediate", "fixed", "exponential_jitter", "retry_budget", "bullwhip_guard", "load_shedding",
                "fail_fast", "breakwater", "dagor", "codel"):
        res = m2.simulate_m2(wl, m2.RetryCfg(policy=pol, max_retries=3, timeout_ticks=2), server, T=200, seed=789)
        fresh, retries, attempts = int(res["L0"].sum()), int(res["retries"].sum()), int(res["L1"].sum())
        assert retries <= 3 * fresh, f"{pol}: {retries} retries for {fresh} fresh requests"
        assert attempts == fresh + retries, pol
        assert int(res["timeouts"].sum()) <= attempts, pol
        assert int(res["terminal_drops"].sum()) <= fresh, pol


def test_wasted_work_under_overload():
    """Timed-out attempts stay queued and are still served: under overload the server completes wasted work."""
    res = m2.simulate_m2(m2.Workload(kind="stable", lam=80.0), m2.RetryCfg(policy="fail_fast", timeout_ticks=2),
                         m2.ServerCfg(capacity=25, base_latency=1), T=200, seed=789)
    assert int(res["wasted"].sum()) > 0, "overload must produce completions of already-timed-out attempts"
    # successes + wasted completions never exceed capacity per tick
    assert np.all(res["L3"] + res["wasted"] <= 25)


def test_metastable_failure_after_trigger_removal():
    """A transient trigger (lam 80 -> 150 -> 80, C = 100) leaves unbudgeted retries in a sustained collapsed
    state after the trigger is removed, while fail-fast and a retry budget recover (metastability)."""
    wl = m2.Workload(kind="trigger", lam=80.0, trigger_start=200, trigger_end=300, trigger_lam=150.0)
    server = m2.ServerCfg(capacity=100, base_latency=1)
    post = {}
    for pol in ("fail_fast", "retry_budget", "immediate"):
        res = m2.simulate_m2(wl, m2.RetryCfg(policy=pol, max_retries=3, timeout_ticks=4), server, T=1500, seed=1)
        good = res["L3"] / np.maximum(1, res["L0"])
        assert good[100:200].mean() > 0.95, f"{pol} must be healthy before the trigger"
        post[pol] = float(good[1300:].mean())
    assert post["fail_fast"] > 0.95 and post["retry_budget"] > 0.95, post
    assert post["immediate"] < 0.10, f"immediate retries should stay collapsed after the trigger: {post}"


def test_load_shedding_caps_overload_backlog():
    """Load shedding drops retries when queue exceeds threshold, bounding backlog."""
    wl = m2.Workload(kind="stable", lam=90.0)
    server = m2.ServerCfg(capacity=30, base_latency=1)
    
    # 1. Unconstrained immediate retries (unbounded growth)
    unconstrained_cfg = m2.RetryCfg(policy="immediate", max_retries=3, timeout_ticks=3)
    res_unconstrained = m2.simulate_m2(wl, unconstrained_cfg, server, T=400, seed=101)
    
    # 2. Load shedding baseline (drops retries if server_queue >= limit)
    shed_limit = 50
    shed_cfg = m2.RetryCfg(policy="load_shedding", max_retries=3, timeout_ticks=3, load_shed_queue_limit=shed_limit)
    res_shed = m2.simulate_m2(wl, shed_cfg, server, T=400, seed=101)
    
    # Load shedding must drop requests and cap max backlog near load_shed_queue_limit
    assert np.sum(res_shed["dropped"]) > 0, "Load shedding must actively drop requests during overload"
    max_backlog_shed = int(np.max(res_shed["backlog"]))
    max_backlog_unconstrained = int(np.max(res_unconstrained["backlog"]))
    assert max_backlog_shed <= shed_limit, (
        f"Expected static queue cutoff to cap backlog <= {shed_limit} (got {max_backlog_shed})"
    )
    assert max_backlog_shed < max_backlog_unconstrained, (
        f"Expected bounded backlog under load shedding ({max_backlog_shed} vs {max_backlog_unconstrained})"
    )


def test_lead_time_delay_scaling():
    """Lead time L shifts retry waves into future ticks, altering arrival dispersion."""
    wl = m2.Workload(kind="stable", lam=60.0)
    server = m2.ServerCfg(capacity=20, base_latency=1)
    
    # Baseline with zero lead time
    cfg_l0 = m2.RetryCfg(policy="fixed", max_retries=2, timeout_ticks=2, fixed_delay=2, lead_time_ticks=0)
    res_l0 = m2.simulate_m2(wl, cfg_l0, server, T=300, seed=42)
    
    # Emulated inter-tier lead time L = 6 ticks
    cfg_l6 = m2.RetryCfg(policy="fixed", max_retries=2, timeout_ticks=2, fixed_delay=2, lead_time_ticks=6)
    res_l6 = m2.simulate_m2(wl, cfg_l6, server, T=300, seed=42)
    
    # Retries in L=6 are delayed: check that retries occur later than in L=0
    first_retry_tick_l0 = int(np.where(res_l0["retries"] > 0)[0][0])
    first_retry_tick_l6 = int(np.where(res_l6["retries"] > 0)[0][0])
    assert first_retry_tick_l6 >= first_retry_tick_l0 + 6, (
        f"Expected lead time to delay first retry wave by >= 6 ticks ({first_retry_tick_l6} vs {first_retry_tick_l0})"
    )


def test_bullwhip_guard_adaptive_damping():
    """BullwhipGuard dynamically adjusts retry budget based on real-time dispersion R~."""
    wl = m2.Workload(kind="stable", lam=90.0)
    server = m2.ServerCfg(capacity=35, base_latency=1)

    # 1. Immediate retries (unconstrained failure)
    imm_cfg = m2.RetryCfg(policy="immediate", max_retries=3, timeout_ticks=3)
    res_imm = m2.simulate_m2(wl, imm_cfg, server, T=500, seed=555)

    # 2. BullwhipGuard closed-loop regulation
    guard_cfg = m2.RetryCfg(
        policy="bullwhip_guard",
        max_retries=3,
        timeout_ticks=3,
        guard_window=30,
        guard_beta_max=0.25,
        guard_beta_min=0.02,
        guard_kp=0.60,
    )
    res_guard = m2.simulate_m2(wl, guard_cfg, server, T=500, seed=555)

    # Invariants:
    # 1. BullwhipGuard must strictly constrain offered amplification compared to immediate
    mean_att_imm = res_imm["mean_attempts"][0]
    mean_att_guard = res_guard["mean_attempts"][0]
    assert mean_att_guard < mean_att_imm, (
        f"BullwhipGuard must dampen retry amplification ({mean_att_guard:.2f} vs {mean_att_imm:.2f})"
    )

    # 2. BullwhipGuard must achieve strictly lower queue backlog variance than immediate
    var_backlog_imm = np.var(res_imm["backlog"][50:])
    var_backlog_guard = np.var(res_guard["backlog"][50:])
    assert var_backlog_guard < var_backlog_imm, (
        f"BullwhipGuard must smooth backlog variance ({var_backlog_guard:.1f} vs {var_backlog_imm:.1f})"
    )

    # 3. Under permanent overload (lam=150 > C=100), leaky-bucket BullwhipGuard must not
    # oscillate above immediate retries' offered variance
    res_imm_150 = m2.simulate_m2(m2.Workload(kind="stable", lam=150.0), m2.RetryCfg(policy="immediate", max_retries=3, timeout_ticks=4), m2.ServerCfg(capacity=100, base_latency=1), T=2000, seed=101)
    res_guard_150 = m2.simulate_m2(m2.Workload(kind="stable", lam=150.0), m2.RetryCfg(policy="bullwhip_guard", max_retries=3, timeout_ticks=4, guard_window=30, guard_target_rt=1.05), m2.ServerCfg(capacity=100, base_latency=1), T=2000, seed=101)
    assert np.var(res_guard_150["L1"][200:]) < np.var(res_imm_150["L1"][200:]), (
        f"BullwhipGuard must not amplify offered variance above immediate retries under stable overload"
    )

    # (A former third check, success_rate >= 0.35, only held while timed-out work was free (R3-045):
    # under permanent overload lam = 90 > C = 35 with an unbounded FIFO every policy collapses.
    # Goodput recovery is checked in test_metastable_failure_after_trigger_removal.)


def test_transactional_write_lock_contention():
    """Transactional write contention on skewed keys triggers lock blocking and abort cascades."""
    # 40% write transactions contending on 20 keys with Zipf theta = 1.3 (> 1.0)
    wl_oltp = m2.Workload(kind="stable", lam=80.0, write_ratio=0.40, n_keys=20, zipf_theta=1.3)
    server = m2.ServerCfg(capacity=35, base_latency=1)

    # 1. Immediate retries under write lock contention
    cfg_imm = m2.RetryCfg(policy="immediate", max_retries=3, timeout_ticks=3)
    res_imm = m2.simulate_m2(wl_oltp, cfg_imm, server, T=400, seed=777)

    # 2. BullwhipGuard closed-loop regulator under write lock contention
    cfg_guard = m2.RetryCfg(
        policy="bullwhip_guard",
        max_retries=3,
        timeout_ticks=3,
        guard_window=30,
        guard_beta_max=0.25,
        guard_beta_min=0.02,
        guard_kp=0.60,
    )
    res_guard = m2.simulate_m2(wl_oltp, cfg_guard, server, T=400, seed=777)

    # Invariants under write lock contention:
    # Contention causes timeouts in both
    assert np.sum(res_imm["timeouts"]) > 0, "Write lock contention must cause transaction aborts/timeouts"
    assert np.sum(res_guard["timeouts"]) > 0, "Write lock contention must cause transaction aborts/timeouts"

    # BullwhipGuard dampens retry amplification on hot rows compared to immediate
    att_imm = res_imm["mean_attempts"][0]
    att_guard = res_guard["mean_attempts"][0]
    assert att_guard < att_imm, (
        f"BullwhipGuard must dampen lock contention retry storms ({att_guard:.2f} vs {att_imm:.2f})"
    )

    # BullwhipGuard reduces offered traffic variance under write lock storms
    var_imm = np.var(res_imm["L1"][50:])
    var_guard = np.var(res_guard["L1"][50:])
    assert var_guard < var_imm, (
        f"BullwhipGuard must reduce offered variance under write contention ({var_guard:.1f} vs {var_imm:.1f})"
    )


def test_streaming_dispersion_estimator():
    """O(1) Streaming dispersion estimator tracks variance ratios without offline window lag."""
    rng = np.random.default_rng(42)

    # 1. Stationary Poisson stream: identical upstream and downstream
    T_stat = 500
    u_stat = rng.poisson(lam=50, size=T_stat)
    d_stat = u_stat.copy()

    res_stat = am.streaming_dispersion(u_stat, d_stat, alpha=0.04)
    # After warmup (e.g. 100 ticks), R_stream must stabilize near 1.0
    r_tail = res_stat["R_stream"][150:]
    assert np.all(np.isfinite(r_tail)), "R_stream must remain finite"
    assert np.abs(np.mean(r_tail) - 1.0) < 0.05, (
        f"R_stream on identical stream must converge to 1.0 (got {np.mean(r_tail):.3f})"
    )

    # 2. Sudden burst anomaly detection:
    # First 200 ticks: quiet stationary (R ~ 1.0)
    # At tick 200: downstream suffers massive bimodal retry burst spikes
    T_burst = 350
    u_burst = rng.poisson(lam=40, size=T_burst)
    d_burst = u_burst.copy()
    # Inject large burst spikes every 5 ticks after tick 200
    for t in range(200, T_burst, 5):
        d_burst[t] += rng.integers(120, 200)

    res_burst = am.streaming_dispersion(u_burst, d_burst, alpha=0.08)

    # Check baseline before anomaly
    r_before = res_burst["R_stream"][150:195]
    assert np.mean(r_before) < 1.3, f"Baseline R_stream before burst must be calm (got {np.mean(r_before):.2f})"

    # Must react instantly (< 20 ticks) without waiting for an offline 100-tick batch window
    r_during = res_burst["R_stream"][210:240]
    assert np.max(r_during) > 2.5, (
        f"Streaming estimator must detect retry burst immediately (got {np.max(r_during):.2f})"
    )


def test_breakwater_credit_admission():
    """Breakwater credit-based controller limits queue backlog under severe overload."""
    wl = m2.Workload(kind="stable", lam=150.0)
    retry = m2.RetryCfg(policy="breakwater", timeout_ticks=4, bw_target_sojourn=1.0)
    server = m2.ServerCfg(capacity=100, base_latency=1)
    res = m2.simulate_m2(wl, retry, server, T=500, seed=42)

    # Backlog should remain controlled and not explode
    mean_backlog = float(np.mean(res["backlog"][50:]))
    assert mean_backlog < 250, f"Breakwater backlog exploded: {mean_backlog}"
    assert np.sum(res["dropped"]) > 0, "Breakwater must drop excess requests under overload"


def test_dagor_adaptive_shedding():
    """DAGOR probability shedding throttles admission and prevents infinite backlog growth."""
    wl = m2.Workload(kind="stable", lam=150.0)
    retry = m2.RetryCfg(policy="dagor", timeout_ticks=4, dagor_target_sojourn=1.0)
    server = m2.ServerCfg(capacity=100, base_latency=1)
    res = m2.simulate_m2(wl, retry, server, T=500, seed=42)

    mean_backlog = float(np.mean(res["backlog"][50:]))
    assert mean_backlog < 250, f"DAGOR backlog exploded: {mean_backlog}"
    assert np.sum(res["dropped"]) > 0, "DAGOR must drop excess requests under overload"


def test_codel_sojourn_head_drop():
    """CoDel AQM drops stale requests at queue head under congestion."""
    wl = m2.Workload(kind="stable", lam=150.0)
    retry = m2.RetryCfg(policy="codel", timeout_ticks=6, codel_target_sojourn=1)
    server = m2.ServerCfg(capacity=100, base_latency=1)
    res = m2.simulate_m2(wl, retry, server, T=500, seed=42)

    assert np.sum(res["dropped"]) > 0, "CoDel must drop timed-out/stale packets"
    assert res["success_rate"][0] > 0.0, "CoDel must still successfully process valid traffic"


if __name__ == "__main__":
    print("Running M2 self-checks...")
    test_zero_timeout_flow_conservation()
    print("PASS: test_zero_timeout_flow_conservation")
    test_fail_fast_zero_retries_under_overload()
    print("PASS: test_fail_fast_zero_retries_under_overload")
    test_closed_form_retry_multiplier()
    print("PASS: test_closed_form_retry_multiplier")
    test_immediate_retry_amplification()
    print("PASS: test_immediate_retry_amplification")
    test_retry_budget_enforcement()
    print("PASS: test_retry_budget_enforcement")
    test_unbudgeted_retries_reduce_goodput_under_transient_overload()
    print("PASS: test_unbudgeted_retries_reduce_goodput_under_transient_overload")
    test_retry_bookkeeping_invariants()
    print("PASS: test_retry_bookkeeping_invariants")
    test_wasted_work_under_overload()
    print("PASS: test_wasted_work_under_overload")
    test_metastable_failure_after_trigger_removal()
    print("PASS: test_metastable_failure_after_trigger_removal")
    test_load_shedding_caps_overload_backlog()
    print("PASS: test_load_shedding_caps_overload_backlog")
    test_lead_time_delay_scaling()
    print("PASS: test_lead_time_delay_scaling")
    test_bullwhip_guard_adaptive_damping()
    print("PASS: test_bullwhip_guard_adaptive_damping")
    test_transactional_write_lock_contention()
    print("PASS: test_transactional_write_lock_contention")
    test_streaming_dispersion_estimator()
    print("PASS: test_streaming_dispersion_estimator")
    test_breakwater_credit_admission()
    print("PASS: test_breakwater_credit_admission")
    test_dagor_adaptive_shedding()
    print("PASS: test_dagor_adaptive_shedding")
    test_codel_sojourn_head_drop()
    print("PASS: test_codel_sojourn_head_drop")
    print("\nALL M2 SELF-CHECKS PASSED!")


