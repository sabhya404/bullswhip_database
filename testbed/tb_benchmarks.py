"""
tb_benchmarks.py - Benchmark runner for real IMDb and Clause 2.4-2.8 TPC-C workloads
over Redis -> PgBouncer (transaction mode, port 6433) -> PostgreSQL 18.6 (port 5433).

Supports:
  --bench imdb --mode m1|m2
  --bench tpcc --mode m1|m2
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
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
class BenchCfg:
    bench: str = "imdb"               # imdb | tpcc
    mode: str = "m1"                  # m1 | m2
    policy: str = "jitter"
    kind: str = "stable"              # stable | periodic
    lam: float = 300.0
    depth: float = 0.5
    period_s: float = 24.0
    tick_s: float = 0.1
    n_keys: int = 400
    zipf_s: float = 1.5
    empirical_imdb_weights: bool = False
    warehouses: int = 4
    heavy_prob: float = 0.20          # IMDb M2 fraction of 5-table cast joins
    ttl_s: float = 4.0
    jitter_s: float = 0.4
    slots: int = 40
    slot_mult: int = 1
    duration_s: float = 35.0
    warm_s: float = 8.0
    workers: int = 160
    pool: int = 24
    timeout_ms: int = 60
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


class BenchmarkRunner:
    def __init__(self, cfg: BenchCfg, seed: int, out_dir: Path):
        import psycopg2
        import redis

        self.cfg = cfg
        self.seed = seed
        self.out_dir = out_dir
        self._psycopg2 = psycopg2
        self.pg_dsn = "host=127.0.0.1 port=6433 dbname=tb user=postgres"
        self.direct_dsn = "host=127.0.0.1 port=5433 dbname=tb user=postgres"
        self.admin_dsn = os.environ.get("TB_PGBOUNCER_ADMIN_DSN", "host=127.0.0.1 port=6433 dbname=pgbouncer user=postgres")
        self.r = redis.Redis(host="127.0.0.1", port=6380, decode_responses=True) if cfg.mode == "m1" else None
        self.sched_rng = np.random.default_rng([seed, 0])

        self.imdb_keys: List[str] = []
        if cfg.bench == "imdb":
            conn = psycopg2.connect(self.direct_dsn)
            cur = conn.cursor()
            cur.execute(
                """
                SELECT r.tconst, r.num_votes
                FROM imdb.title_ratings r
                JOIN imdb.title_basics b ON b.tconst = r.tconst
                ORDER BY r.num_votes DESC
                LIMIT %s;
                """,
                (cfg.n_keys,),
            )
            rows = cur.fetchall()
            cur.close()
            conn.close()
            if len(rows) < cfg.n_keys:
                raise RuntimeError(f"Expected {cfg.n_keys} IMDb rows, found {len(rows)}")
            self.imdb_keys = [row[0] for row in rows]
            if cfg.empirical_imdb_weights:
                w = np.array([float(row[1]) for row in rows], dtype=float)
                p = w / w.sum()
            else:
                k = np.arange(1, cfg.n_keys + 1, dtype=float)
                p = k ** (-cfg.zipf_s)
                p /= p.sum()
        else:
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

        self.stats_lock = threading.Lock()
        self.fresh_seen = 0
        self.retries_used = 0
        self.timeouts_count = 0
        self.deadlocks_count = 0
        self.lock_waits_count = 0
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

    def _exec_imdb(self, key: int, is_heavy: bool, timeout_ms: Optional[int]) -> Tuple[float, str]:
        tconst = self.imdb_keys[key % len(self.imdb_keys)]
        conn = self.get_pg_conn()
        cur = conn.cursor()
        if is_heavy:
            sql = """
                SELECT extract(epoch from statement_timestamp()),
                       count(*)::text || ':' || coalesce(round(avg(r2.average_rating)::numeric, 2)::text, '0')
                       || ':' || coalesce(sum(r2.num_votes), 0)::text
                FROM imdb.title_principals p1
                JOIN imdb.title_principals p2 ON p2.nconst = p1.nconst
                JOIN imdb.title_basics t2 ON t2.tconst = p2.tconst
                JOIN imdb.title_ratings r2 ON r2.tconst = t2.tconst
                JOIN imdb.name_basics nb ON nb.nconst = p1.nconst
                WHERE p1.tconst = %s;
            """
        else:
            sql = """
                SELECT extract(epoch from statement_timestamp()),
                       t.primary_title || ':' || coalesce(r.average_rating::text, '0')
                FROM imdb.title_basics t
                JOIN imdb.title_ratings r ON r.tconst = t.tconst
                WHERE t.tconst = %s;
            """
        if timeout_ms is not None:
            cur.execute("BEGIN;")
            cur.execute(f"SET LOCAL statement_timeout = {int(timeout_ms)};")
            cur.execute(sql, (tconst,))
            row = cur.fetchone()
            cur.execute("COMMIT;")
        else:
            cur.execute(sql, (tconst,))
            row = cur.fetchone()
        cur.close()
        return float(row[0]), str(row[1])

    def _exec_tpcc_m1_read(self, key: int) -> Tuple[float, str]:
        w = 1 + (key % self.cfg.warehouses)
        d = 1 + ((key // self.cfg.warehouses) % 10)
        slice_idx = (key // (self.cfg.warehouses * 10)) % 10
        o_lo = 1 + slice_idx * 300
        o_hi = o_lo + 299
        conn = self.get_pg_conn()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT extract(epoch from statement_timestamp()),
                   count(DISTINCT ol.ol_i_id)::text || ':' || coalesce(sum(s.s_quantity), 0)::text || ':' || coalesce(round(sum(i.i_price)::numeric, 2)::text, '0')
            FROM tpcc.order_line ol
            JOIN tpcc.stock s ON s.s_w_id = ol.ol_w_id AND s.s_i_id = ol.ol_i_id
            JOIN tpcc.item i ON i.i_id = s.s_i_id
            WHERE ol.ol_w_id = %s AND ol.ol_d_id = %s AND ol.ol_o_id BETWEEN %s AND %s;
            """,
            (w, d, o_lo, o_hi),
        )
        row = cur.fetchone()
        cur.close()
        return float(row[0]), str(row[1])

    def _exec_tpcc_m2_txn(self, req_rng: np.random.Generator, timeout_ms: int) -> Tuple[float, str]:
        """Clause 2.4-2.8 mix: 45% New-Order, 43% Payment, 8% Order-Status, 4% Stock-Level."""
        W = self.cfg.warehouses
        roll = float(req_rng.random())
        w_id = int(req_rng.integers(1, W + 1))
        d_id = int(req_rng.integers(1, 11))
        c_id = int(req_rng.integers(1, 3001))

        conn = self.get_pg_conn()
        cur = conn.cursor()
        cur.execute("BEGIN;")
        cur.execute(f"SET LOCAL statement_timeout = {int(timeout_ms)};")
        cur.execute(f"SET LOCAL lock_timeout = {int(timeout_ms)};")

        if roll < 0.45:
            # New-Order (read/write + row locks on district & stock; unsorted items can deadlock)
            cur.execute("SELECT extract(epoch from statement_timestamp()), d_next_o_id FROM tpcc.district WHERE d_w_id = %s AND d_id = %s FOR UPDATE;", (w_id, d_id))
            ts_val, next_o_id = cur.fetchone()
            cur.execute("UPDATE tpcc.district SET d_next_o_id = d_next_o_id + 1 WHERE d_w_id = %s AND d_id = %s;", (w_id, d_id))
            ol_cnt = int(req_rng.integers(5, 9))
            item_ids = [int(x) + 1 for x in req_rng.choice(200, size=ol_cnt, replace=False)]  # distinct unsorted hot items -> realistic row locks/deadlocks
            for iid in item_ids:
                cur.execute("SELECT s_quantity FROM tpcc.stock WHERE s_w_id = %s AND s_i_id = %s FOR UPDATE;", (w_id, iid))
                sq = int(cur.fetchone()[0])
                new_q = sq - 1 if sq > 10 else sq + 90
                cur.execute("UPDATE tpcc.stock SET s_quantity = %s, s_ytd = s_ytd + 1, s_order_cnt = s_order_cnt + 1 WHERE s_w_id = %s AND s_i_id = %s;", (new_q, w_id, iid))
            cur.execute("COMMIT;")
            cur.close()
            return float(ts_val), f"no:{next_o_id}"

        if roll < 0.88:
            # Payment (updates warehouse, district, customer, inserts history)
            amt = float(req_rng.integers(10, 500))
            cur.execute("UPDATE tpcc.warehouse SET w_ytd = w_ytd + %s WHERE w_id = %s RETURNING extract(epoch from statement_timestamp());", (amt, w_id))
            ts_val = float(cur.fetchone()[0])
            cur.execute("UPDATE tpcc.district SET d_ytd = d_ytd + %s WHERE d_w_id = %s AND d_id = %s;", (amt, w_id, d_id))
            cur.execute("UPDATE tpcc.customer SET c_balance = c_balance - %s, c_ytd_payment = c_ytd_payment + %s, c_payment_cnt = c_payment_cnt + 1 WHERE c_w_id = %s AND c_d_id = %s AND c_id = %s;", (amt, amt, w_id, d_id, c_id))
            cur.execute("INSERT INTO tpcc.history (h_c_id, h_c_d_id, h_c_w_id, h_d_id, h_w_id, h_date, h_amount, h_data) VALUES (%s, %s, %s, %s, %s, now(), %s, 'pay');", (c_id, d_id, w_id, d_id, w_id, amt))
            cur.execute("COMMIT;")
            cur.close()
            return ts_val, "pay"

        if roll < 0.96:
            # Order-Status (read-only)
            cur.execute(
                """
                SELECT extract(epoch from statement_timestamp()), count(*)
                FROM tpcc.orders o
                JOIN tpcc.order_line ol ON ol.ol_w_id = o.o_w_id AND ol.ol_d_id = o.o_d_id AND ol.ol_o_id = o.o_id
                WHERE o.o_w_id = %s AND o.o_d_id = %s AND o.o_c_id = %s;
                """,
                (w_id, d_id, c_id),
            )
            row = cur.fetchone()
            cur.execute("COMMIT;")
            cur.close()
            return float(row[0]), str(row[1])

        # Stock-Level (read-only join across last 20 orders)
        cur.execute(
            """
            SELECT extract(epoch from statement_timestamp()), count(DISTINCT s.s_i_id)
            FROM tpcc.order_line ol
            JOIN tpcc.stock s ON s.s_w_id = ol.ol_w_id AND s.s_i_id = ol.ol_i_id
            WHERE ol.ol_w_id = %s AND ol.ol_d_id = %s AND ol.ol_o_id BETWEEN 2980 AND 3000 AND s.s_quantity < 30;
            """,
            (w_id, d_id),
        )
        row = cur.fetchone()
        cur.execute("COMMIT;")
        cur.close()
        return float(row[0]), str(row[1])

    def build_schedule(self) -> Tuple[np.ndarray, np.ndarray]:
        rng = self.sched_rng
        n_ticks = int(self.cfg.duration_s / self.cfg.tick_s)
        dt = self.cfg.tick_s
        if self.cfg.kind == "periodic":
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

    def handle_m1(self, req_id: int, key: int, sched_ts: float):
        self.log_event(0, sched_ts, key, req_id)
        with self.lags_lock:
            self.lags.append((time.time() - sched_ts) * 1000.0)
        self.log_event(1, time.time(), key, req_id)
        prefix = f"b:{self.cfg.bench}:"
        cached = self.r.get(f"{prefix}{key}")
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
                if self.cfg.bench == "imdb":
                    stmt_ts, payload = self._exec_imdb(key, is_heavy=True, timeout_ms=None)
                else:
                    stmt_ts, payload = self._exec_tpcc_m1_read(key)
                t_done = time.time()
                self.log_event(3, stmt_ts, key, req_id)
                ttl = self._compute_m1_ttl(key, t_done, rng)
                self.r.set(f"{prefix}{key}", f"{t_done + ttl}|{payload}", px=max(100, int(ttl * 1000)))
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
                if self.cfg.bench == "imdb":
                    stmt_ts, _ = self._exec_imdb(key, is_heavy=is_heavy, timeout_ms=self.cfg.timeout_ms)
                else:
                    stmt_ts, _ = self._exec_tpcc_m2_txn(rng, timeout_ms=self.cfg.timeout_ms)
                t_done_mono = time.monotonic()
                self.log_event(3, stmt_ts, key, req_id, attempt)
                if (t_done_mono - t_disp_mono) * 1000.0 > float(self.cfg.timeout_ms):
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
                if any(tok in err_name for tok in ("QueryCanceled", "Deadlock", "LockNotAvailable")):
                    timed_out = True
                    with self.stats_lock:
                        self.timeouts_count += 1
                        self.wasted_count += 1
                        if "Deadlock" in err_name:
                            self.deadlocks_count += 1
                        if "LockNotAvailable" in err_name:
                            self.lock_waits_count += 1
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
            "deadlocks": int(self.deadlocks_count),
            "lock_waits": int(self.lock_waits_count),
            "other_errors": self.other_errors,
        }
        (self.out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary
