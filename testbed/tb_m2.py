"""
tb_m2.py - Real-stack testbed driver for Mechanism M2 (Retry Cascades & Rationing Games).
Stack: Load Generator (Python) -> PgBouncer (Port 6433) -> PostgreSQL 16 (Port 5433).

Features:
  - Real PostgreSQL server-side timeout cancellation (`statement_timeout`).
  - Evaluates 5 client retry policies on real production software:
      1. fail_fast:           0 retries allowed (Drop immediately on QueryCanceled).
      2. immediate:           Immediate retry with 0s delay (Triggers retry storm).
      3. fixed:               Fixed backoff delay (100ms).
      4. exponential_jitter:  Exponential backoff with full jitter U(0, min(D_max, D_0 * 2^(k-1))).
      5. retry_budget:        Cumulative retry-ratio quota: retries so far <= 10% of fresh requests so far
                              (not a token bucket).
  - Event recording across:
      Layer 0 (Clients):  Scheduled arrival timestamp of fresh request
      Layer 1 (Offered):  All query attempts issued by clients (fresh + retries)
      Layer 2 (Dispatch): Client-side timestamp just before the statement is sent to PgBouncer.
                          This is NOT a pooler measurement: with transaction pooling the server
                          connection is assigned inside PgBouncer and the client cannot observe it,
                          so L2 is within microseconds of L1 by construction (R3-048).
      Layer 3 (Database): Server statement_timestamp() returned from PostgreSQL

Known design limitation (R3-038): with workload_type="sleep", a heavy statement sleeps heavy_sleep_s
(default 120 ms) against statement_timeout (default 80 ms), so every heavy statement fails at any load
and failures are load-independent. statement_timeout counts server execution only, not time spent
waiting in PgBouncer, so pool queueing never triggers a timeout. Such runs cannot show a load-driven
retry feedback loop; meta.json records `heavy_always_times_out` for every run.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import queue
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

# Ensure src/ is on sys.path
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import ampmetric as am
import psycopg2
import psycopg2.errors


@dataclass
class RetryPolicy:
    name: str = "exponential_jitter"  # fail_fast | immediate | fixed | exponential_jitter | retry_budget | load_shedding | bullwhip_guard
    max_retries: int = 2              # additional attempts allowed (total <= 3)
    timeout_ms: int = 80              # statement_timeout in milliseconds (80ms triggers on heavy queries)
    fixed_backoff_s: float = 0.08     # seconds for fixed backoff
    backoff_base_s: float = 0.03      # base seconds for exponential
    backoff_max_s: float = 0.20       # max backoff seconds
    budget_ratio: float = 0.10        # beta: max retries as fraction of fresh arrivals
    load_shed_threshold: int = 12     # active in-flight threshold for load_shedding early drop
    # BullwhipGuard Closed-Loop Controller parameters
    guard_target_rt: float = 1.05     # setpoint target for dispersion ratio R~
    guard_beta_max: float = 0.25      # maximum retry budget under calm/low dispersion
    guard_beta_min: float = 0.02      # minimum emergency budget under severe resonance
    guard_kp: float = 0.60            # proportional damping gain


@dataclass
class M2Load:
    lam: float = 90.0                 # requests per second
    duration_s: float = 25.0          # run duration
    warmup_s: float = 5.0             # warmup transient to discard
    tick_s: float = 0.10              # binning tick
    fast_sleep_s: float = 0.02        # fast query duration (20ms) for sleep workload
    heavy_sleep_s: float = 0.12       # heavy query duration (120ms) for sleep workload
    heavy_prob: float = 0.20          # 20% of queries are heavy
    n_keys: int = 200                 # key footprint
    workers: int = 64                 # concurrent worker threads
    pool_size: int = 6                # PgBouncer active pool size
    workload_type: str = "sleep"      # sleep | compute (real shared-buffer hashing and aggregation)
    compute_rows_fast: int = 10       # rows scanned/hashed for fast query
    compute_rows_heavy: int = 4000    # rows scanned/hashed for heavy query
    network_lead_time_ms: float = 0.0 # inter-tier transmission delay (L)
    txn_mode: str = "read"            # read | write_oltp (ACID transaction with SELECT FOR UPDATE)
    write_ratio: float = 0.20         # fraction of write transactions in write_oltp mode


class TestbedM2Runner:
    def __init__(self, policy: RetryPolicy, load: M2Load, seed: int, out_dir: Path):
        self.policy = policy
        self.load = load
        self.seed = seed
        self.out_dir = out_dir
        # Used only by the (single) scheduling thread for the arrival schedule. Worker threads draw
        # from per-request generators seeded by (seed, req_id), so results do not depend on thread
        # scheduling (R3-054).
        self.rng = np.random.default_rng(seed)

        self.pg_dsn = "host=127.0.0.1 port=6433 dbname=tb user=postgres"
        self.admin_dsn = os.environ.get("TB_PGBOUNCER_ADMIN_DSN", "host=127.0.0.1 port=6433 dbname=pgbouncer user=postgres password=tbadmin")
        self.direct_pg_dsn = "host=127.0.0.1 port=5433 dbname=tb user=postgres"

        # Events: (layer, timestamp, key, req_id, attempt)
        self.events: List[Tuple[int, float, int, int, int]] = []
        self.events_lock = threading.Lock()
        # Per-layer timestamps for the BullwhipGuard window (filtered by time only, R3-049)
        self.recent_ts: Dict[int, collections.deque] = {0: collections.deque(), 1: collections.deque()}
        self.guard_window_s = 2.0

        # Token bucket / Budget tracking
        self.budget_lock = threading.Lock()
        self.fresh_seen = 0
        self.retries_allowed = 0
        self.retries_used = 0

        # In-flight concurrency tracking for load shedding
        self.in_flight_lock = threading.Lock()
        self.in_flight_queries = 0

        # PostgreSQL wait-event sampling telemetry
        self.wait_events_sampler_stop = threading.Event()
        self.wait_event_profile: Dict[str, int] = {}

        # Stats
        self.timeouts_count = 0
        self.success_count = 0
        self.other_errors_count = 0          # connection/other exceptions (previously dropped silently)
        self.other_errors: Dict[str, int] = {}
        self.stats_lock = threading.Lock()
        self.versions: Dict[str, str] = {}

        # Thread-local storage for PG connection
        self.local = threading.local()

    def set_pgbouncer_pool_size(self, size: int):
        """Sets PgBouncer default_pool_size via admin connection."""
        try:
            conn = psycopg2.connect(self.admin_dsn)
            conn.autocommit = True
            cur = conn.cursor()
            cur.execute(f"SET default_pool_size = {size};")
            conn.close()
        except Exception as e:
            print(f"[WARN] Failed to set PgBouncer pool size: {e}")

    def get_pg_conn(self):
        if not hasattr(self.local, "conn") or self.local.conn.closed:
            conn = psycopg2.connect(self.pg_dsn)
            conn.autocommit = True
            # Configure statement timeout for this client connection
            cur = conn.cursor()
            cur.execute(f"SET statement_timeout = {self.policy.timeout_ms};")
            cur.close()
            self.local.conn = conn
        return self.local.conn

    def _sample_wait_events(self):
        """Background daemon polling PostgreSQL wait events from pg_stat_activity."""
        try:
            conn = psycopg2.connect(self.direct_pg_dsn, connect_timeout=3)
            conn.autocommit = True
            cur = conn.cursor()
            while not self.wait_events_sampler_stop.is_set():
                try:
                    cur.execute(
                        """
                        SELECT coalesce(wait_event_type, 'CPU/Active') || ':' || coalesce(wait_event, 'Compute'), count(*)
                        FROM pg_stat_activity
                        WHERE state = 'active' AND pid != pg_backend_pid()
                        GROUP BY 1;
                        """
                    )
                    rows = cur.fetchall()
                    with self.stats_lock:
                        for event_name, count in rows:
                            self.wait_event_profile[event_name] = self.wait_event_profile.get(event_name, 0) + int(count)
                except Exception:
                    pass
                time.sleep(0.05)
            cur.close()
            conn.close()
        except Exception as e:
            # PostgreSQL direct connection may not be reachable if using alternative port
            print(f"[WARN] Wait-event telemetry daemon failed to connect to {self.direct_pg_dsn}: {e}")

    def execute_query(self, key: int, is_heavy: bool, is_write: bool = False) -> Tuple[float, str]:
        """Executes query on PostgreSQL via PgBouncer. Supports read queries and transactional write OLTP."""
        conn = self.get_pg_conn()
        cur = conn.cursor()
        if self.load.txn_mode == "write_oltp" and is_write:
            # Real ACID write transaction: exclusive row lock contention
            cur.execute("BEGIN;")
            cur.execute("SELECT extract(epoch from statement_timestamp()), payload FROM items WHERE id = %s FOR UPDATE;", (key,))
            row = cur.fetchone()
            cur.execute("UPDATE items SET payload = md5(payload || %s::text) WHERE id = %s;", (str(key), key))
            if is_heavy:
                if self.load.workload_type == "compute":
                    cur.execute(
                        "SELECT md5(coalesce(string_agg(payload, ''), '')) FROM (SELECT payload FROM items ORDER BY id LIMIT %s) sub;",
                        (self.load.compute_rows_heavy,),
                    )
                else:
                    cur.execute("SELECT pg_sleep(%s);", (self.load.heavy_sleep_s,))
            cur.execute("COMMIT;")
            cur.close()
            return float(row[0]), str(row[1])

        if self.load.workload_type == "compute":
            if is_heavy:
                # Real CPU hashing and table scan across shared buffers
                cur.execute(
                    """
                    SELECT extract(epoch from statement_timestamp()), 
                           count(*)::text, 
                           md5(coalesce(string_agg(payload, ''), '')) 
                    FROM (SELECT payload FROM items ORDER BY id LIMIT %s) sub;
                    """,
                    (self.load.compute_rows_heavy,),
                )
            else:
                # Fast indexed point scan with md5 verification
                cur.execute(
                    "SELECT extract(epoch from statement_timestamp()), payload, md5(payload) FROM items WHERE id=%s;",
                    (key,),
                )
        else:
            # Synthetic pg_sleep baseline
            sleep_dur = self.load.heavy_sleep_s if is_heavy else self.load.fast_sleep_s
            cur.execute(
                "SELECT extract(epoch from statement_timestamp()), payload, pg_sleep(%s)::text FROM items WHERE id=%s;",
                (sleep_dur, key),
            )
        row = cur.fetchone()
        cur.close()
        return float(row[0]), str(row[1])

    def calculate_backoff(self, attempt: int, rng: Optional[np.random.Generator] = None) -> float:
        """Returns backoff delay in seconds."""
        if self.policy.name == "immediate":
            return 0.0
        if self.policy.name == "fixed":
            return self.policy.fixed_backoff_s
        if self.policy.name in ("exponential_jitter", "retry_budget", "load_shedding", "bullwhip_guard"):
            max_backoff = min(self.policy.backoff_max_s, self.policy.backoff_base_s * (2 ** (attempt - 1)))
            return float((rng or self.rng).uniform(0.005, max_backoff))
        return 0.0

    def log_event(self, layer: int, ts: float, key: int, req_id: int, attempt: int):
        with self.events_lock:
            self.events.append((layer, ts, key, req_id, attempt))
            if layer in self.recent_ts:
                dq = self.recent_ts[layer]
                dq.append(ts)
                horizon = ts - 2.0 * self.guard_window_s
                while dq and dq[0] < horizon:
                    dq.popleft()

    def get_dynamic_bullwhip_beta(self, now: Optional[float] = None) -> float:
        """Computes online dispersion R~ over the last guard_window_s seconds and regulates beta.
        Both layers are filtered by the same time window (R3-049)."""
        now = time.time() if now is None else now
        win = self.guard_window_s
        t_min = now - win
        with self.events_lock:
            ts_l0 = [ts for ts in self.recent_ts[0] if t_min <= ts <= now]
            ts_l1 = [ts for ts in self.recent_ts[1] if t_min <= ts <= now]

        if len(ts_l0) < 10 or len(ts_l1) < 10:
            return self.policy.guard_beta_max

        bins = np.linspace(t_min, now, 20)
        c0, _ = np.histogram(ts_l0, bins=bins)
        c1, _ = np.histogram(ts_l1, bins=bins)

        m0, v0 = float(np.mean(c0)), float(np.var(c0))
        m1, v1 = float(np.mean(c1)), float(np.var(c1))

        f0 = v0 / max(1e-6, m0)
        f1 = v1 / max(1e-6, m1)
        G_w = m1 / max(1e-6, m0)
        # Compound generation variance under Wald's identity: F_null = G * F_up + |1 - G|
        sigma2_K_over_G = abs(1.0 - G_w)
        denom = G_w * f0 + sigma2_K_over_G
        rt_obs = f1 / max(1e-6, denom) if denom > 1e-6 else 1.0

        if rt_obs > self.policy.guard_target_rt:
            excess = rt_obs - self.policy.guard_target_rt
            return max(self.policy.guard_beta_min, self.policy.guard_beta_max - self.policy.guard_kp * excess)
        return self.policy.guard_beta_max

    def handle_request(self, req_id: int, key: int, sched_ts: float):
        # Network lead time emulation (L)
        if self.load.network_lead_time_ms > 0:
            time.sleep(self.load.network_lead_time_ms / 1000.0)

        # Per-request generator: query class and backoff draws do not depend on thread scheduling
        rng = np.random.default_rng([self.seed, req_id])

        # 1. Log Layer 0: Scheduled arrival of fresh request
        self.log_event(0, sched_ts, key, req_id, 0)

        with self.budget_lock:
            self.fresh_seen += 1

        attempt = 0
        succeeded = False

        while attempt <= self.policy.max_retries and not succeeded:
            # 2. Check retry policy constraints
            if attempt > 0:
                if self.policy.name == "retry_budget":
                    with self.budget_lock:
                        allowed = int(self.fresh_seen * self.policy.budget_ratio)
                        if self.retries_used >= allowed:
                            # Budget exhausted: drop retry
                            break
                        self.retries_used += 1
                elif self.policy.name == "bullwhip_guard":
                    # beta is computed outside budget_lock so the histogram work does not
                    # serialise every retry decision (R3-056)
                    dynamic_beta = self.get_dynamic_bullwhip_beta()
                    with self.budget_lock:
                        allowed = int(self.fresh_seen * dynamic_beta)
                        if self.retries_used >= allowed:
                            break
                        self.retries_used += 1
                elif self.policy.name == "load_shedding":
                    with self.in_flight_lock:
                        if self.in_flight_queries >= self.policy.load_shed_threshold:
                            # Active queue saturation: drop retry early (load shedding / CoDel)
                            break

            # 3. Log Layer 1: Offered query attempt
            t_offered = time.time()
            self.log_event(1, t_offered, key, req_id, attempt)

            # 4. Issue execution against PgBouncer / PostgreSQL

            # Determine query class. On retries the SAME query class is replayed, not a new
            # random draw. (With the sleep workload a heavy query therefore fails on every
            # attempt; see the module docstring.)
            if attempt == 0:
                is_heavy = (rng.random() < self.load.heavy_prob)
                is_write = (self.load.txn_mode == "write_oltp" and (rng.random() < self.load.write_ratio))
                # Store classification for retries
                _cached_heavy = is_heavy
                _cached_write = is_write
            else:
                # Retry: replay the exact same query type
                is_heavy = _cached_heavy
                is_write = _cached_write

            with self.in_flight_lock:
                self.in_flight_queries += 1

            try:
                # L2 = client-side dispatch time, just before the statement is sent to PgBouncer.
                # PgBouncer's pool wait happens after this point and is not observable here.
                t_dispatch = time.time()
                self.log_event(2, t_dispatch, key, req_id, attempt)
                stmt_ts, _ = self.execute_query(key, is_heavy, is_write)
                # Success!
                self.log_event(3, stmt_ts, key, req_id, attempt)
                succeeded = True
                with self.stats_lock:
                    self.success_count += 1
            except (psycopg2.errors.QueryCanceled, psycopg2.errors.DeadlockDetected, psycopg2.errors.SerializationFailure, psycopg2.errors.LockNotAvailable):
                # Query timed out or hit row lock conflict in PgBouncer / Postgres!
                try:
                    conn = self.get_pg_conn()
                    cur = conn.cursor()
                    cur.execute("ROLLBACK;")
                    cur.close()
                except Exception:
                    pass
                with self.stats_lock:
                    self.timeouts_count += 1
                
                if self.policy.name == "fail_fast" or attempt >= self.policy.max_retries:
                    break  # Do not retry

                attempt += 1
                backoff_s = self.calculate_backoff(attempt, rng)
                if backoff_s > 0:
                    time.sleep(backoff_s)
            except Exception as e:
                # Other (e.g. connection) error: counted and reported instead of hidden (R3-054)
                with self.stats_lock:
                    self.other_errors_count += 1
                    name = type(e).__name__
                    self.other_errors[name] = self.other_errors.get(name, 0) + 1
                break
            finally:
                with self.in_flight_lock:
                    self.in_flight_queries -= 1

    def record_versions(self):
        """Best effort: record the PostgreSQL and PgBouncer versions actually used into the run meta."""
        try:
            conn = psycopg2.connect(self.direct_pg_dsn, connect_timeout=3)
            cur = conn.cursor()
            cur.execute("SELECT version();")
            self.versions["postgresql"] = str(cur.fetchone()[0])
            conn.close()
        except Exception as e:
            self.versions["postgresql"] = f"unknown ({type(e).__name__})"
        try:
            conn = psycopg2.connect(self.admin_dsn, connect_timeout=3)
            conn.autocommit = True
            cur = conn.cursor()
            cur.execute("SHOW VERSION;")
            self.versions["pgbouncer"] = " ".join(str(c) for c in cur.fetchone())
            conn.close()
        except Exception as e:
            self.versions["pgbouncer"] = f"unknown ({type(e).__name__})"

    def run(self):
        self.record_versions()
        print(f"[{time.strftime('%H:%M:%S')}] Configuring PgBouncer pool_size = {self.load.pool_size}...")
        self.set_pgbouncer_pool_size(self.load.pool_size)

        # Launch wait-event background telemetry sampler
        self.wait_events_sampler_stop.clear()
        sampler_thread = threading.Thread(target=self._sample_wait_events, daemon=True)
        sampler_thread.start()

        # Generate Poisson arrival epochs
        print(f"[{time.strftime('%H:%M:%S')}] Generating Poisson arrival schedule (lam={self.load.lam})...")
        t_start = time.time() + 1.0  # start in 1 second
        arrivals = []
        curr = t_start
        end_time = t_start + self.load.duration_s
        arrivals_end = end_time - 2.0  # stop fresh arrivals 2s before end to let in-flight retries settle

        while curr < arrivals_end:
            inter = self.rng.exponential(1.0 / self.load.lam)
            curr += inter
            if curr < arrivals_end:
                key = int(self.rng.integers(0, self.load.n_keys))
                arrivals.append((curr, key))

        total_reqs = len(arrivals)
        print(f"[{time.strftime('%H:%M:%S')}] Generated {total_reqs} requests (workload={self.load.workload_type}). Launching {self.load.workers} workers...")

        # Execute load using ThreadPoolExecutor
        t0 = time.time()
        try:
            with ThreadPoolExecutor(max_workers=self.load.workers) as executor:
                futures = []
                for req_id, (sched_ts, key) in enumerate(arrivals):
                    # Sleep until scheduled arrival tick
                    now = time.time()
                    if sched_ts > now:
                        time.sleep(sched_ts - now)
                    futures.append(executor.submit(self.handle_request, req_id, key, sched_ts))

                for f in futures:
                    f.result()
        finally:
            self.wait_events_sampler_stop.set()
            sampler_thread.join(timeout=1.0)

        elapsed = time.time() - t0
        print(f"[{time.strftime('%H:%M:%S')}] Execution finished in {elapsed:.1f}s. Processing metrics...")

        # Process and Bin Events
        self.process_results(t_start, end_time)

    def process_results(self, t_start: float, end_time: float):
        tick_s = self.load.tick_s
        n_ticks = int((end_time - t_start) / tick_s)
        counts = {0: np.zeros(n_ticks, dtype=np.int64),
                  1: np.zeros(n_ticks, dtype=np.int64),
                  2: np.zeros(n_ticks, dtype=np.int64),
                  3: np.zeros(n_ticks, dtype=np.int64)}

        with self.events_lock:
            for layer, ts, key, req_id, att in self.events:
                if t_start <= ts < end_time:
                    idx = int((ts - t_start) / tick_s)
                    if 0 <= idx < n_ticks:
                        counts[layer][idx] += 1

        # Cut warmup
        warmup_ticks = int(self.load.warmup_s / tick_s)
        L0 = counts[0][warmup_ticks:]
        L1 = counts[1][warmup_ticks:]
        L2 = counts[2][warmup_ticks:]
        L3 = counts[3][warmup_ticks:]

        mean_L0 = float(np.mean(L0))
        mean_L1 = float(np.mean(L1))
        var_L1 = float(np.var(L1))
        var_L3 = float(np.var(L3))
        offered_gain = mean_L1 / max(1e-6, mean_L0)

        # Dispersion ratio R~ ladder
        windows = [d for d in [1, 2, 4, 8, 16] if d <= len(L0)]
        if not windows:
            windows = [1]
        rt_curve = {}
        for d in windows:
            w0 = am.window_counts(L0, d)
            w1 = am.window_counts(L1, d)
            m0, v0 = np.mean(w0), np.var(w0)
            m1, v1 = np.mean(w1), np.var(w1)
            f_up = v0 / max(1e-6, m0)
            f_dn = v1 / max(1e-6, m1)
            G = m1 / max(1e-6, m0)
            sigma2_K_over_G = abs(1.0 - G)
            denom = G * f_up + sigma2_K_over_G
            rt = f_dn / max(1e-6, denom) if denom > 1e-6 else 1.0
            rt_curve[str(d)] = float(rt)

        peak_rt = max(rt_curve.values())
        peak_delta = int([k for k, v in rt_curve.items() if v == peak_rt][0])

        summary = {
            "policy": self.policy.name,
            "seed": self.seed,
            "mean_L0": mean_L0,
            "mean_L1": mean_L1,
            "offered_gain": offered_gain,
            "var_L1": var_L1,
            "var_L3": var_L3,
            "peak_rt": peak_rt,
            "peak_delta": peak_delta,
            "rt_curve": rt_curve,
            "total_timeouts": self.timeouts_count,
            "success_rate": self.success_count / max(1, self.fresh_seen),
            "other_errors": self.other_errors_count,
            "other_error_types": self.other_errors,
            "wait_event_profile": self.wait_event_profile,
        }

        # Save to disk
        self.out_dir.mkdir(parents=True, exist_ok=True)
        with open(self.out_dir / "summary.json", "w") as f:
            json.dump(summary, f, indent=2)

        heavy_s = self.load.heavy_sleep_s if self.load.workload_type == "sleep" else None
        with open(self.out_dir / "meta.json", "w") as f:
            json.dump({
                "policy": asdict(self.policy),
                "load": asdict(self.load),
                "seed": self.seed,
                "t_start": t_start,
                "versions": self.versions,
                # True when every heavy statement exceeds statement_timeout regardless of load (R3-038)
                "heavy_always_times_out": bool(heavy_s is not None and heavy_s * 1000.0 >= self.policy.timeout_ms),
                "layer2_definition": "client-side dispatch timestamp (not a PgBouncer pool measurement)",
            }, f, indent=2)

        np.savez_compressed(self.out_dir / "counts.npz", L0=L0, L1=L1, L2=L2, L3=L3)
        print(f"[{time.strftime('%H:%M:%S')}] Saved run results to {self.out_dir}")
        print(f"Summary: Policy={self.policy.name} | Gain G={offered_gain:.2f}x | Var L1={var_L1:.1f} | Peak R~={peak_rt:.2f}")


def main():
    parser = argparse.ArgumentParser(description="Run real-stack M2 testbed cell.")
    parser.add_argument(
        "--policy",
        choices=["fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget", "load_shedding", "bullwhip_guard"],
        default="exponential_jitter",
    )
    parser.add_argument("--lam", type=float, default=90.0, help="Requests per second")
    parser.add_argument("--duration", type=float, default=25.0, help="Duration in seconds")
    parser.add_argument("--pool-size", type=int, default=6, help="PgBouncer pool size")
    parser.add_argument("--timeout-ms", type=int, default=80, help="Statement timeout in ms")
    parser.add_argument("--workload-type", choices=["sleep", "compute"], default="sleep", help="Workload execution mode")
    parser.add_argument("--load-shed-threshold", type=int, default=12, help="Active concurrency drop limit")
    parser.add_argument("--lead-time-ms", type=float, default=0.0, help="Simulated network flight delay")
    parser.add_argument("--txn-mode", choices=["read", "write_oltp"], default="read", help="Transaction workload mode")
    parser.add_argument("--write-ratio", type=float, default=0.20, help="Fraction of write transactions in write_oltp mode")
    parser.add_argument("--heavy-sleep", type=float, default=0.12, help="Heavy statement sleep in seconds (sleep workload); below the timeout, failures can only come from slow execution")
    parser.add_argument("--seed", type=int, default=101)
    parser.add_argument("--out-dir", type=str, default="testbed/runs_m2/test_cell")
    args = parser.parse_args()

    pol = RetryPolicy(
        name=args.policy,
        timeout_ms=args.timeout_ms,
        load_shed_threshold=args.load_shed_threshold,
    )
    load = M2Load(
        lam=args.lam,
        duration_s=args.duration,
        pool_size=args.pool_size,
        workload_type=args.workload_type,
        network_lead_time_ms=args.lead_time_ms,
        txn_mode=args.txn_mode,
        write_ratio=args.write_ratio,
        heavy_sleep_s=args.heavy_sleep,
    )
    runner = TestbedM2Runner(pol, load, args.seed, Path(args.out_dir))
    runner.run()


if __name__ == "__main__":
    main()
