"""
tb_realquery.py - Real SQL query workload driver for Redis -> PgBouncer -> PostgreSQL.

Replaces synthetic pg_sleep() with real PostgreSQL work on rq_accounts and rq_orders:
  - Setup: populates rq_accounts (default 200,000 rows) and rq_orders (400,000 rows).
  - Mode m1 (cache -> pooler -> DB):
      Cache misses run real indexed range aggregations / joins against PostgreSQL instead
      of pg_sleep, producing real CPU and buffer-pool refetch latency.
      Supports identical, jitter, coalesce, jitter+coalesce, slot, slot-x17.
  - Mode m2 (retries -> pooler -> DB):
      Mixes fast point lookups and heavier aggregation queries whose standalone latency is
      below the client deadline, while timeouts use an end-to-end client deadline
      (PgBouncer wait + PostgreSQL execution) and transaction-local SET LOCAL
      statement_timeout so failures emerge organically from queue and CPU load (R3-038).

Usage (requires Docker stack running: cd testbed && docker compose up -d):
    python testbed/tb_realquery.py --setup-db --n-rows 200000
    python testbed/tb_realquery.py --mode m1 --policy coalesce --work-rows 400 --out testbed/runs_rq/m1_coal
    python testbed/tb_realquery.py --mode m2 --policy exponential_jitter --lam 120 --pool 6 --timeout-ms 80 --heavy-rows 800 --out testbed/runs_rq/m2_jit
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import ampmetric as am  # noqa: E402
import ampsim as sim  # noqa: E402


@dataclass
class RealQueryCfg:
    mode: str = "m1"                  # m1 | m2
    policy: str = "jitter"            # m1: identical|jitter|coalesce|jitter+coalesce|slot|slot-x17 ; m2: fail_fast|immediate|fixed|exponential_jitter|retry_budget|load_shedding|bullwhip_guard
    kind: str = "stable"              # stable | random | periodic
    lam: float = 200.0                # requests/s
    depth: float = 0.5
    rho: float = 0.9
    period_s: float = 24.0
    tick_s: float = 0.1
    n_keys: int = 400                 # hot/working key space (0..n_keys-1)
    n_rows: int = 200_000             # total rows in rq_accounts
    work_rows: int = 400              # rows aggregated per M1 miss (or M2 heavy query)
    fast_rows: int = 1                # rows read per fast M2 query
    heavy_prob: float = 0.20          # M2 fraction of heavy aggregation queries
    join_queries: bool = False        # include rq_orders join in heavy query
    write_ratio: float = 0.0          # optional M2 UPDATE contention fraction
    zipf_s: float = 1.5
    ttl_s: float = 4.0
    jitter_s: float = 0.4
    slots: int = 40
    slot_mult: int = 1
    duration_s: float = 60.0
    warm_s: float = 10.0
    workers: int = 96
    pool: int = 12
    timeout_ms: int = 80              # M2 end-to-end client deadline (ms)
    max_retries: int = 2
    fixed_backoff_s: float = 0.05
    backoff_base_s: float = 0.02
    backoff_max_s: float = 0.15
    budget_ratio: float = 0.10
    load_shed_threshold: int = 16
    guard_window_s: float = 2.0
    guard_target_rt: float = 1.05
    guard_beta_max: float = 0.25
    guard_beta_min: float = 0.02
    guard_kp: float = 0.60


def build_query_spec(
    key: int,
    n_rows: int,
    work_rows: int,
    is_heavy: bool = True,
    is_write: bool = False,
    join_queries: bool = False,
    fast_rows: int = 1,
) -> Tuple[str, Tuple]:
    """Build parameterized real SQL query (no pg_sleep) for PostgreSQL."""
    span = max(1, work_rows if is_heavy else fast_rows)
    start_id = (int(key) * 397) % max(1, n_rows - span)
    end_id = start_id + span - 1

    if is_write:
        sql = (
            "UPDATE rq_accounts SET balance = balance + 1 "
            "WHERE id = %s RETURNING extract(epoch from statement_timestamp()), balance::text;"
        )
        return sql, (start_id,)

    if not is_heavy and span == 1:
        sql = (
            "SELECT extract(epoch from statement_timestamp()), balance::text || ':' || pad "
            "FROM rq_accounts WHERE id = %s;"
        )
        return sql, (start_id,)

    if join_queries:
        sql = (
            "SELECT extract(epoch from statement_timestamp()), "
            "(count(*)::text || ':' || coalesce(sum(o.amount), 0)::text || ':' || md5(coalesce(string_agg(a.pad, ''), ''))) "
            "FROM rq_accounts a JOIN rq_orders o ON o.account_id = a.id "
            "WHERE a.id BETWEEN %s AND %s;"
        )
        return sql, (start_id, end_id)

    sql = (
        "SELECT extract(epoch from statement_timestamp()), "
        "(count(*)::text || ':' || coalesce(sum(balance), 0)::text || ':' || md5(coalesce(string_agg(pad, ''), ''))) "
        "FROM rq_accounts WHERE id BETWEEN %s AND %s;"
    )
    return sql, (start_id, end_id)


def deadline_exceeded(t_dispatch_mono: float, t_done_mono: float, timeout_ms: int) -> bool:
    """True when end-to-end client latency (PgBouncer wait + PostgreSQL execution) exceeds deadline."""
    return (t_done_mono - t_dispatch_mono) * 1000.0 > float(timeout_ms)


def setup_database(pg_dsn: str, n_rows: int = 200_000) -> Dict[str, int]:
    """Create and populate rq_accounts and rq_orders in PostgreSQL."""
    import psycopg2

    ddl_path = Path(__file__).resolve().parent / "init_realquery.sql"
    conn = psycopg2.connect(pg_dsn)
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute(ddl_path.read_text(encoding="utf-8"))
    cur.execute("SELECT count(*) FROM rq_accounts;")
    cur_acc = int(cur.fetchone()[0])
    if cur_acc < n_rows:
        cur.execute(
            """
            INSERT INTO rq_accounts (id, branch_id, balance, pad)
            SELECT g, MOD(g, 100), MOD(g * 17, 10000), repeat(md5(g::text), 3)
            FROM generate_series(%s, %s) AS g
            ON CONFLICT (id) DO NOTHING;
            """,
            (0, n_rows - 1),
        )
    n_orders = 2 * n_rows
    cur.execute("SELECT count(*) FROM rq_orders;")
    cur_ord = int(cur.fetchone()[0])
    if cur_ord < n_orders:
        cur.execute(
            """
            INSERT INTO rq_orders (order_id, account_id, amount, status)
            SELECT g, MOD(g, %s), MOD(g * 13, 500), MOD(g, 4)
            FROM generate_series(%s, %s) AS g
            ON CONFLICT (order_id) DO NOTHING;
            """,
            (n_rows, 0, n_orders - 1),
        )
    cur.execute("ANALYZE rq_accounts;")
    cur.execute("ANALYZE rq_orders;")
    cur.execute("SELECT count(*) FROM rq_accounts;")
    acc_final = int(cur.fetchone()[0])
    cur.execute("SELECT count(*) FROM rq_orders;")
    ord_final = int(cur.fetchone()[0])
    cur.close()
    conn.close()
    return {"rq_accounts": acc_final, "rq_orders": ord_final}


class _Call:
    __slots__ = ("event", "result")

    def __init__(self):
        self.event = threading.Event()
        self.result: Tuple[float, str] = (0.0, "")


class SingleFlight:
    def __init__(self):
        self._lock = threading.Lock()
        self._calls: Dict[int, _Call] = {}

    def execute(self, key: int, fn) -> Tuple[bool, float, str]:
        with self._lock:
            call = self._calls.get(key)
            if call is not None:
                is_leader = False
            else:
                call = _Call()
                self._calls[key] = call
                is_leader = True
        if is_leader:
            try:
                res = fn()
                call.result = res
                return True, res[0], res[1]
            finally:
                with self._lock:
                    self._calls.pop(key, None)
                call.event.set()
        else:
            call.event.wait()
            res = call.result
            return False, res[0], res[1]


class RealQueryRunner:
    """Runs either M1 (Redis + PgBouncer + PostgreSQL) or M2 (PgBouncer + PostgreSQL) with real SQL."""

    def __init__(self, cfg: RealQueryCfg, seed: int, out_dir: Path):
        import psycopg2
        import redis

        self.cfg = cfg
        self.seed = seed
        self.out_dir = out_dir
        self._psycopg2 = psycopg2
        self.r = redis.Redis(host="127.0.0.1", port=6380, decode_responses=True) if cfg.mode == "m1" else None
        self.pg_dsn = "host=127.0.0.1 port=6433 dbname=tb user=postgres"
        self.admin_dsn = os.environ.get("TB_PGBOUNCER_ADMIN_DSN", "host=127.0.0.1 port=6433 dbname=pgbouncer user=postgres")
        self.sched_rng = np.random.default_rng([seed, 0])

        k = np.arange(1, cfg.n_keys + 1, dtype=float)
        p = k ** (-cfg.zipf_s) if cfg.zipf_s > 0 else np.ones(cfg.n_keys)
        p /= p.sum()
        self.cdf = np.cumsum(p)
        self.cdf[-1] = 1.0

        self.sf = SingleFlight()
        self.local = threading.local()
        self.events: List[Tuple[int, float, int, int, int]] = []
        self.events_lock = threading.Lock()
        self.recent_ts: Dict[int, collections.deque] = {0: collections.deque(), 1: collections.deque()}
        self.lags: List[float] = []
        self.lags_lock = threading.Lock()
        self.in_flight = 0
        self.in_flight_lock = threading.Lock()

        # M2 stats & leaky token bucket for bullwhip_guard
        self.stats_lock = threading.Lock()
        self.fresh_seen = 0
        self.retries_used = 0
        self.timeouts_count = 0
        self.success_count = 0
        self.wasted_count = 0
        self.other_errors: Dict[str, int] = {}
        self.guard_bucket_cap = max(1.0, float(cfg.pool) * cfg.guard_beta_max * 2.0)
        self.guard_tokens = self.guard_bucket_cap
        self.last_token_refill = time.monotonic()

    def get_pg_conn(self):
        if not hasattr(self.local, "conn") or self.local.conn.closed:
            conn = self._psycopg2.connect(self.pg_dsn)
            conn.autocommit = True
            self.local.conn = conn
        return self.local.conn

    def set_pool_size(self, size: int):
        conn = self._psycopg2.connect(self.admin_dsn)
        conn.autocommit = True
        cur = conn.cursor()
        cur.execute(f"SET default_pool_size = {int(size)};")
        conn.close()

    def log_event(self, layer: int, ts: float, key: int, req_id: int, attempt: int = 0):
        with self.events_lock:
            self.events.append((layer, ts, key, req_id, attempt))
            if layer in self.recent_ts:
                dq = self.recent_ts[layer]
                dq.append(ts)
                horizon = ts - 2.0 * self.cfg.guard_window_s
                while dq and dq[0] < horizon:
                    dq.popleft()

    def execute_real_query(self, key: int, is_heavy: bool, is_write: bool, timeout_ms: Optional[int] = None) -> Tuple[float, str]:
        conn = self.get_pg_conn()
        cur = conn.cursor()
        sql, params = build_query_spec(
            key=key,
            n_rows=self.cfg.n_rows,
            work_rows=self.cfg.work_rows,
            is_heavy=is_heavy,
            is_write=is_write,
            join_queries=self.cfg.join_queries,
            fast_rows=self.cfg.fast_rows,
        )
        if timeout_ms is not None:
            # Transaction-local statement_timeout is safe under PgBouncer transaction pooling
            cur.execute("BEGIN;")
            cur.execute(f"SET LOCAL statement_timeout = {int(timeout_ms)};")
            cur.execute(sql, params)
            row = cur.fetchone()
            cur.execute("COMMIT;")
        else:
            cur.execute(sql, params)
            row = cur.fetchone()
        cur.close()
        return float(row[0]), str(row[1])

    def build_schedule(self) -> Tuple[np.ndarray, np.ndarray]:
        rng = self.sched_rng
        n_ticks = int(self.cfg.duration_s / self.cfg.tick_s)
        dt = self.cfg.tick_s
        if self.cfg.kind == "random":
            x = sim.ar1(n_ticks, self.cfg.rho, np.sqrt(1 - self.cfg.rho**2), 0.0, rng)
            rates = self.cfg.lam * np.maximum(0.0, 1.0 + self.cfg.depth * x)
        elif self.cfg.kind == "periodic":
            t_axis = np.arange(n_ticks) * dt
            rates = self.cfg.lam * (1.0 + self.cfg.depth * np.sin(2 * np.pi * t_axis / self.cfg.period_s))
        else:
            rates = np.full(n_ticks, self.cfg.lam)
        n = rng.poisson(rates * dt)
        tick_of = np.repeat(np.arange(n_ticks), n)
        offs = tick_of * dt + rng.uniform(0, dt, tick_of.size)
        order = np.argsort(offs, kind="stable")
        keys = np.searchsorted(self.cdf, rng.random(tick_of.size))
        return offs[order], keys[order]

    def _compute_m1_ttl(self, key: int, now: float, rng: np.random.Generator) -> float:
        R = self.cfg.ttl_s
        if self.cfg.policy in ("jitter", "jitter+coalesce"):
            return R + float(rng.uniform(-self.cfg.jitter_s, self.cfg.jitter_s))
        if self.cfg.policy in ("slot", "slot-x17"):
            mult = 17 if self.cfg.policy == "slot-x17" else self.cfg.slot_mult
            phase = ((mult * key) % self.cfg.slots) * (R / self.cfg.slots)
            base = now + R / 2.0
            return (base + ((phase - base) % R)) - now
        return R

    def handle_m1(self, req_id: int, key: int, sched_ts: float):
        self.log_event(0, sched_ts, key, req_id)
        with self.lags_lock:
            self.lags.append((time.time() - sched_ts) * 1000.0)
        self.log_event(1, time.time(), key, req_id)
        cached = self.r.get(f"rq:{key}")
        hit = False
        if cached:
            try:
                exp_str, _ = cached.split("|", 1)
                if float(exp_str) > time.time():
                    hit = True
            except ValueError:
                hit = False
        if not hit:
            rng = np.random.default_rng([self.seed, 1, req_id])

            def fetch():
                self.log_event(2, time.time(), key, req_id)
                stmt_ts, payload = self.execute_real_query(key, is_heavy=True, is_write=False)
                t_done = time.time()
                self.log_event(3, stmt_ts, key, req_id)
                ttl = self._compute_m1_ttl(key, t_done, rng)
                self.r.set(f"rq:{key}", f"{t_done + ttl}|{payload}", px=max(100, int(ttl * 1000)))
                return stmt_ts, payload

            if "coalesce" in self.cfg.policy:
                self.sf.execute(key, fetch)
            else:
                fetch()

    def _guard_beta(self, now: float) -> float:
        t_min = now - self.cfg.guard_window_s
        with self.events_lock:
            l0 = [ts for ts in self.recent_ts[0] if t_min <= ts <= now]
            l1 = [ts for ts in self.recent_ts[1] if t_min <= ts <= now]
        if len(l0) < 10 or len(l1) < 10:
            return self.cfg.guard_beta_max
        bins = np.linspace(t_min, now, 20)
        c0, _ = np.histogram(l0, bins=bins)
        c1, _ = np.histogram(l1, bins=bins)
        m0, v0 = float(np.mean(c0)), float(np.var(c0))
        m1, v1 = float(np.mean(c1)), float(np.var(c1))
        f0 = v0 / max(1e-6, m0)
        f1 = v1 / max(1e-6, m1)
        G_w = m1 / max(1e-6, m0)
        denom = G_w * f0 + abs(1.0 - G_w)
        rt = f1 / max(1e-6, denom) if denom > 1e-6 else 1.0
        if rt > self.cfg.guard_target_rt:
            return max(self.cfg.guard_beta_min, self.cfg.guard_beta_max - self.cfg.guard_kp * (rt - self.cfg.guard_target_rt))
        return self.cfg.guard_beta_max

    def handle_m2(self, req_id: int, key: int, sched_ts: float):
        rng = np.random.default_rng([self.seed, 1, req_id])
        self.log_event(0, sched_ts, key, req_id, 0)
        with self.lags_lock:
            self.lags.append((time.time() - sched_ts) * 1000.0)
        with self.stats_lock:
            self.fresh_seen += 1
            if self.cfg.policy == "bullwhip_guard":
                now_m = time.monotonic()
                dt_m = max(0.0, now_m - self.last_token_refill)
                self.last_token_refill = now_m
                beta = self._guard_beta(time.time())
                self.guard_tokens = min(self.guard_bucket_cap, self.guard_tokens + self.cfg.lam * dt_m * beta)

        is_heavy = bool(rng.random() < self.cfg.heavy_prob)
        is_write = bool(self.cfg.write_ratio > 0 and rng.random() < self.cfg.write_ratio)
        attempt = 0
        while attempt <= self.cfg.max_retries:
            if attempt > 0:
                if self.cfg.policy == "fail_fast":
                    break
                if self.cfg.policy == "retry_budget":
                    with self.stats_lock:
                        if self.retries_used >= int(self.fresh_seen * self.cfg.budget_ratio):
                            break
                        self.retries_used += 1
                elif self.cfg.policy == "bullwhip_guard":
                    with self.stats_lock:
                        if self.guard_tokens < 1.0:
                            break
                        self.guard_tokens -= 1.0
                elif self.cfg.policy == "load_shedding":
                    with self.in_flight_lock:
                        if self.in_flight >= self.cfg.load_shed_threshold:
                            break

            if self.cfg.policy == "load_shedding" and attempt == 0:
                with self.in_flight_lock:
                    if self.in_flight >= self.cfg.load_shed_threshold:
                        break

            self.log_event(1, time.time(), key, req_id, attempt)
            with self.in_flight_lock:
                self.in_flight += 1
            t_disp = time.time()
            t_disp_mono = time.monotonic()
            self.log_event(2, t_disp, key, req_id, attempt)
            timed_out = False
            try:
                stmt_ts, _ = self.execute_real_query(key, is_heavy=is_heavy, is_write=is_write, timeout_ms=self.cfg.timeout_ms)
                t_done_mono = time.monotonic()
                self.log_event(3, stmt_ts, key, req_id, attempt)
                if deadline_exceeded(t_disp_mono, t_done_mono, self.cfg.timeout_ms):
                    # Real wasted work: PostgreSQL completed after the end-to-end client deadline expired
                    timed_out = True
                    with self.stats_lock:
                        self.wasted_count += 1
                        self.timeouts_count += 1
                else:
                    with self.stats_lock:
                        self.success_count += 1
                    return
            except Exception as e:
                err_name = type(e).__name__
                try:
                    self.get_pg_conn().cursor().execute("ROLLBACK;")
                except Exception:
                    pass
                if "QueryCanceled" in err_name or "Deadlock" in err_name or "LockNotAvailable" in err_name:
                    timed_out = True
                    with self.stats_lock:
                        self.timeouts_count += 1
                else:
                    with self.stats_lock:
                        self.other_errors[err_name] = self.other_errors.get(err_name, 0) + 1
                    return
            finally:
                with self.in_flight_lock:
                    self.in_flight -= 1

            if not timed_out or self.cfg.policy == "fail_fast" or attempt >= self.cfg.max_retries:
                break
            attempt += 1
            if self.cfg.policy == "fixed":
                time.sleep(self.cfg.fixed_backoff_s)
            elif self.cfg.policy != "immediate":
                hi = min(self.cfg.backoff_max_s, self.cfg.backoff_base_s * (2 ** (attempt - 1)))
                time.sleep(float(rng.uniform(0.005, max(0.006, hi))))

    def run(self) -> Dict:
        self.set_pool_size(self.cfg.pool)
        if self.r is not None:
            self.r.flushdb()
        offs, keys = self.build_schedule()
        sched_sha = hashlib.sha256(np.round(offs, 6).tobytes() + keys.astype(np.int64).tobytes()).hexdigest()
        t_start = time.time()
        handler = self.handle_m1 if self.cfg.mode == "m1" else self.handle_m2
        with ThreadPoolExecutor(max_workers=self.cfg.workers) as pool:
            for req_id, (off, key) in enumerate(zip(offs.tolist(), keys.tolist()), 1):
                wait = (t_start + off) - time.time()
                if wait > 0.002:
                    time.sleep(wait)
                pool.submit(handler, req_id, int(key), t_start + off)
            end_wait = t_start + self.cfg.duration_s - time.time()
            if end_wait > 0:
                time.sleep(end_wait)

        warm_cut = t_start + self.cfg.warm_s
        t_end = t_start + self.cfg.duration_s
        n_ticks = max(1, int(round((self.cfg.duration_s - self.cfg.warm_s) / self.cfg.tick_s)))
        counts = {f"L{i}": np.zeros(n_ticks, dtype=np.int64) for i in range(4)}
        for layer, ts, _, _, _ in self.events:
            if warm_cut <= ts < t_end:
                idx = int((ts - warm_cut) / self.cfg.tick_s)
                if 0 <= idx < n_ticks:
                    counts[f"L{layer}"][idx] += 1

        self.out_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(self.out_dir / "counts.npz", **counts)
        L0, L1, L2, L3 = (counts[f"L{i}"].astype(float) for i in range(4))
        summary = {
            "cfg": asdict(self.cfg),
            "seed": self.seed,
            "schedule_sha256": sched_sha,
            "lag_ms_p99": float(np.percentile(self.lags or [0.0], 99)),
            "mean_L0": float(L0.mean()),
            "mean_L1": float(L1.mean()),
            "mean_L2": float(L2.mean()),
            "mean_L3": float(L3.mean()),
            "var_L1": float(L1.var(ddof=1)) if L1.size > 1 else 0.0,
            "var_L2": float(L2.var(ddof=1)) if L2.size > 1 else 0.0,
            "var_L3": float(L3.var(ddof=1)) if L3.size > 1 else 0.0,
            "success_rate": float(self.success_count / max(1, self.fresh_seen)) if self.cfg.mode == "m2" else None,
            "wasted_work": int(self.wasted_count),
            "timeouts": int(self.timeouts_count),
            "other_errors": self.other_errors,
        }
        (self.out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary


def main():
    ap = argparse.ArgumentParser(description="Real SQL query workload driver (no pg_sleep).")
    ap.add_argument("--setup-db", action="store_true", help="Create and populate rq_accounts / rq_orders, then exit if --out omitted")
    ap.add_argument("--n-rows", type=int, default=200_000)
    ap.add_argument("--mode", choices=["m1", "m2"], default="m1")
    ap.add_argument("--policy", default="jitter")
    ap.add_argument("--kind", choices=["stable", "random", "periodic"], default="stable")
    ap.add_argument("--lam", type=float, default=200.0)
    ap.add_argument("--work-rows", type=int, default=400)
    ap.add_argument("--heavy-rows", type=int, default=800)
    ap.add_argument("--join-queries", action="store_true")
    ap.add_argument("--write-ratio", type=float, default=0.0)
    ap.add_argument("--duration", type=float, default=60.0)
    ap.add_argument("--warm", type=float, default=10.0)
    ap.add_argument("--pool", type=int, default=12)
    ap.add_argument("--workers", type=int, default=96)
    ap.add_argument("--timeout-ms", type=int, default=80)
    ap.add_argument("--seed", type=int, default=101)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    if args.setup_db:
        counts = setup_database("host=127.0.0.1 port=5433 dbname=tb user=postgres", n_rows=args.n_rows)
        print("Database populated:", counts)
        if args.out is None:
            return

    if args.out is None:
        ap.error("--out is required unless only --setup-db is given")

    cfg = RealQueryCfg(
        mode=args.mode,
        policy=args.policy,
        kind=args.kind,
        lam=args.lam,
        n_rows=args.n_rows,
        work_rows=args.heavy_rows if args.mode == "m2" else args.work_rows,
        join_queries=args.join_queries,
        write_ratio=args.write_ratio,
        duration_s=args.duration,
        warm_s=args.warm,
        pool=args.pool,
        workers=args.workers,
        timeout_ms=args.timeout_ms,
    )
    res = RealQueryRunner(cfg, seed=args.seed, out_dir=args.out).run()
    print(json.dumps({k: v for k, v in res.items() if k != "cfg"}, indent=2))


if __name__ == "__main__":
    main()
