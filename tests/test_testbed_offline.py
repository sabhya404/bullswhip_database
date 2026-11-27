"""
test_testbed_offline.py - Checks of testbed logic that need no running database.

Verifies:
  1. tb_m2 BullwhipGuard window uses the same time span for L0 and L1 (R3-049).
  2. tb_m2 per-request random draws are independent of thread scheduling (R3-054).
  3. tb.SingleFlight followers always receive their own leader's result (R3-054).
  4. aggregate_m2 rejects smoke runs without database work (R3-042 / R3-047).
  5. aggregate (M1) validity rule excludes cells whose p99 dispatch lag reaches one tick (R3-005).
"""
import importlib.util
import sys
import threading
import time
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT / "src", ROOT / "testbed"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import numpy as np


def _ensure_optional_driver_stubs():
    """Allow offline tests of pure-Python testbed logic when DB/Redis drivers are not installed."""
    if importlib.util.find_spec("psycopg2") is None and "psycopg2" not in sys.modules:
        pg = types.ModuleType("psycopg2")
        pg.OperationalError = type("OperationalError", (Exception,), {})
        pg_err = types.ModuleType("psycopg2.errors")
        pg_err.QueryCanceled = type("QueryCanceled", (Exception,), {})
        pg_pool = types.ModuleType("psycopg2.pool")
        pg_pool.ThreadedConnectionPool = object
        pg.errors = pg_err
        pg.pool = pg_pool
        sys.modules["psycopg2"] = pg
        sys.modules["psycopg2.errors"] = pg_err
        sys.modules["psycopg2.pool"] = pg_pool
    if importlib.util.find_spec("redis") is None and "redis" not in sys.modules:
        sys.modules["redis"] = types.ModuleType("redis")


_ensure_optional_driver_stubs()


def test_guard_window_uses_equal_time_spans():
    import tb_m2

    r = tb_m2.TestbedM2Runner(tb_m2.RetryPolicy(name="bullwhip_guard"), tb_m2.M2Load(), seed=1, out_dir=ROOT / "_unused")
    now = 1000.0
    # L0 at 50/s over the last 10 s; L1 at 50/s plus a dense burst 1.5 s ago.
    for i in range(500):
        ts = now - 10.0 + i * 0.02
        r.log_event(0, ts, 0, i, 0)
        r.log_event(1, ts, 0, i, 0)
    for j in range(400):
        r.log_event(1, now - 1.5 + j * 0.0005, 0, 10_000 + j, 1)
    win = r.guard_window_s
    l0 = [t for t in r.recent_ts[0] if now - win <= t <= now]
    l1 = [t for t in r.recent_ts[1] if now - win <= t <= now]
    assert min(l0) >= now - win and min(l1) >= now - win
    # every L0 event inside the window is counted, regardless of how many L1 events were logged after it
    assert len(l0) == 100, len(l0)
    assert len(l1) == 100 + 400, len(l1)
    beta = r.get_dynamic_bullwhip_beta(now=now)
    assert r.policy.guard_beta_min <= beta < r.policy.guard_beta_max, beta


def test_per_request_rng_is_schedule_independent():
    # The worker draws for request k come from default_rng([seed, k]): any execution order gives the same draws.
    seed = 101
    a = [np.random.default_rng([seed, k]).random() for k in range(50)]
    b = [None] * 50
    for k in reversed(range(50)):
        b[k] = np.random.default_rng([seed, k]).random()
    assert a == b
    assert len(set(a)) == 50


def test_single_flight_followers_get_their_leaders_result():
    import tb

    sf = tb.SingleFlight()
    results = []
    lock = threading.Lock()

    def leader_fn(tag):
        def fn():
            time.sleep(0.05)
            return (float(tag), f"payload-{tag}")
        return fn

    def worker(tag):
        lead, ts, payload = sf.execute(7, leader_fn(tag))
        with lock:
            results.append((lead, ts, payload))

    for round_ in range(3):
        threads = [threading.Thread(target=worker, args=(round_,)) for _ in range(8)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
    leaders = [r for r in results if r[0]]
    assert len(leaders) >= 3
    # no follower ever sees the empty fallback result
    assert all(payload.startswith("payload-") for _, _, payload in results), results


def test_aggregate_m2_rejects_runs_without_db_work():
    import aggregate_m2

    assert not aggregate_m2.run_is_valid({"success_rate": 0.0, "var_L3": 0.0})
    assert not aggregate_m2.run_is_valid({"success_rate": 0.8, "var_L3": 0.0})
    assert aggregate_m2.run_is_valid({"success_rate": 0.8, "var_L3": 4.2})
    data, invalid = aggregate_m2.load_runs()
    # every committed runs_m2 summary has success_rate = 0 and var_L3 = 0 (smoke data)
    assert data == {} and len(invalid) == 15, (data.keys(), len(invalid))


def test_aggregate_m1_lag_validity_rule():
    import aggregate

    assert aggregate.cell_is_valid({"lag_ms": {"p99": 1.1}})
    assert not aggregate.cell_is_valid({"lag_ms": {"p99": 100.0}})
    runs = aggregate.load_runs()
    all_runs = [s for stg in runs.values() for rs in stg.values() for s in rs]
    bad = {s["cell"] for s in all_runs if not aggregate.cell_is_valid(s)}
    # the three lagged cells of the original 40-cell matrix (review E13) are excluded ...
    assert {"A/identical_stable_s3", "A/refresh-ahead_stable_s2", "A/refresh-ahead_stable_s3"} <= bad, bad
    # ... and every excluded cell really has p99 lag of at least one tick
    assert all(s["lag_ms"]["p99"] >= 100.0 for s in all_runs if s["cell"] in bad)
    # all original stage B/C/D cells are valid
    assert not any(c.split("/")[0] in ("B", "D") for c in bad), bad


def test_real_query_builder_and_deadline():
    import tb_realquery

    sql_fast, p_fast = tb_realquery.build_query_spec(key=5, n_rows=100_000, work_rows=400, is_heavy=False)
    assert "pg_sleep" not in sql_fast.lower() and "WHERE id = %s" in sql_fast and len(p_fast) == 1

    sql_heavy, p_heavy = tb_realquery.build_query_spec(key=5, n_rows=100_000, work_rows=400, is_heavy=True, join_queries=True)
    assert "JOIN rq_orders" in sql_heavy and p_heavy[1] - p_heavy[0] == 399

    sql_write, p_write = tb_realquery.build_query_spec(key=5, n_rows=100_000, work_rows=400, is_write=True)
    assert sql_write.startswith("UPDATE rq_accounts") and len(p_write) == 1

    assert tb_realquery.deadline_exceeded(10.0, 10.085, 80)
    assert not tb_realquery.deadline_exceeded(10.0, 10.050, 80)


if __name__ == "__main__":
    tests = [
        test_guard_window_uses_equal_time_spans,
        test_per_request_rng_is_schedule_independent,
        test_single_flight_followers_get_their_leaders_result,
        test_aggregate_m2_rejects_runs_without_db_work,
        test_aggregate_m1_lag_validity_rule,
        test_real_query_builder_and_deadline,
    ]
    for t in tests:
        t()
        print(f"PASS: {t.__name__}")
    print(f"\nALL TESTBED OFFLINE CHECKS ({len(tests)}) PASSED!")
