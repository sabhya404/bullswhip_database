"""
tb.py - Real-stack testbed driver and load generator for M1 experiments.
Stack: Redis (cache, port 6380) -> PgBouncer (pooler, port 6433) -> PostgreSQL (database, port 5433).

Instrumentation (what is actually measured):
    Layer 0 (Clients):  scheduled arrival time (client clock)
    Layer 1 (Cache):    client time immediately before the Redis GET (delivered lookups)
    Layer 2 (Backend dispatch): client time immediately before the backend query is sent to PgBouncer
                        (not the time the pooler admits it)
    Layer 3 (Statement start): PostgreSQL statement_timestamp(), i.e. the statement START on the SERVER clock
    Layer 4 (Client completion): client time when the backend query returned (runs from 17 Oct 2026 on)

Randomness (runs from 17 Oct 2026 on, review C-6): the whole arrival schedule (times and keys) is generated
up front from its own stream, so every policy with the same seed gets the identical request sequence
(meta.json: schedule_sha256). Per-request policy draws (TTL jitter, xfetch) use a generator keyed by
(seed, request id), independent of thread timing.

Clocks (runs from 17 Oct 2026 on, review C-8): cache expiry is set and checked on the client clock. L3 is the
only server-clock timestamp; meta.json records the client-server offset before and after each run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import queue
import sqlite3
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
import ampsim as sim
import psycopg2
import psycopg2.pool
import redis

# --------------------------------------------------------------------------- Config & Policies


@dataclass
class Policy:
    regime: str = "identical"  # identical | jitter | staggered | slot
    ttl_s: float = 4.0
    jitter_s: float = 0.4
    slots: int = 40
    slot_mult: int = 1         # slot phase of key k = (slot_mult * k) mod slots; 1 = rank round-robin
    coalesce: bool = False
    xfetch: bool = False
    xfetch_delta_s: float = 0.15
    refresh_ahead_s: float = 0.0


POLICIES: Dict[str, Policy] = {
    "identical": Policy("identical", ttl_s=4.0),
    "jitter": Policy("jitter", ttl_s=4.0, jitter_s=0.4),
    # Legacy (review C-2/C-3): 4 one-second offsets applied to the warm-up expiry only, all inside the
    # discarded warm-up; afterwards plain TTL R. It is NOT a stagger in the analysed window. Kept only so the
    # old Stage D runs stay interpretable; use "slot" / "slot-x17" for staggering.
    "staggered": Policy("staggered", ttl_s=4.0),
    # Persistent per-key phases kept on every refill; key k = popularity rank k+1.
    "slot": Policy("slot", ttl_s=4.0, slots=40, slot_mult=1),          # consecutive ranks in consecutive slots
    "slot-x17": Policy("slot", ttl_s=4.0, slots=40, slot_mult=17),     # same balance, consecutive ranks 17 slots apart
    "coalesce": Policy("identical", ttl_s=4.0, coalesce=True),         # identical TTL + coalescing
    "jitter+coalesce": Policy("jitter", ttl_s=4.0, jitter_s=0.4, coalesce=True),
    "xfetch": Policy("identical", ttl_s=4.0, xfetch=True, xfetch_delta_s=0.15),
    "refresh-ahead": Policy("jitter", ttl_s=4.0, jitter_s=0.4, refresh_ahead_s=0.6),
    "slot+coalesce": Policy("slot", ttl_s=4.0, slots=40, coalesce=True),
}


def slot_phase(policy: Policy, key: int) -> float:
    """Phase offset (seconds, in [0, R)) of a key under a slot policy."""
    return ((policy.slot_mult * key) % policy.slots) * (policy.ttl_s / policy.slots)


@dataclass
class Load:
    kind: str = "stable"  # stable | random | periodic
    lam: float = 150.0  # requests per second
    depth: float = 0.5
    rho: float = 0.9
    period_s: float = 24.0
    tick_s: float = 0.1
    n_keys: int = 400   # keys used (items table has 1,000 rows; keys 0..n_keys-1 are requested)
    zipf_s: float = 1.0
    duration_s: float = 150.0
    db_sleep_s: float = 0.15
    warm_s: float = 16.0
    flush_every_s: float = 0.0
    workers: int = 48
    pool: int = 8


# --------------------------------------------------------------------------- Single Flight Helper


class _Call:
    """One in-flight leader call; followers keep a reference, so a later leader for the same key
    cannot overwrite or delete this call's result (R3-054)."""

    __slots__ = ("event", "result")

    def __init__(self):
        self.event = threading.Event()
        self.result: Tuple[float, str] = (0.0, "")


class SingleFlight:
    """Request coalescing (single-flight / lease) coordinator."""

    def __init__(self):
        self._lock = threading.Lock()
        self._calls: Dict[int, _Call] = {}

    def execute(self, key: int, fn) -> Tuple[bool, float, str]:
        """Returns (is_leader, stmt_ts, payload)."""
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


# --------------------------------------------------------------------------- Testbed Runner


class TestbedRunner:

    def __init__(self, policy: Policy, load: Load, seed: int, out_dir: Path):
        self.policy = policy
        self.load = load
        self.seed = seed
        self.out_dir = out_dir
        # Separate streams (review C-6): arrival schedule, warm-up TTLs; per-request draws use (seed, 1, req_id).
        self.sched_rng = np.random.default_rng([seed, 0])
        self.warm_rng = np.random.default_rng([seed, 2])

        self.r = redis.Redis(host="127.0.0.1", port=6380, decode_responses=True)
        self.pg_dsn = "host=127.0.0.1 port=6433 dbname=tb user=postgres"

        # Popularity law
        k = np.arange(1, load.n_keys + 1, dtype=float)
        p = k ** (-load.zipf_s) if load.zipf_s > 0 else np.ones(load.n_keys)
        p /= p.sum()
        self.cdf = np.cumsum(p)
        self.cdf[-1] = 1.0

        self.single_flight = SingleFlight()
        self.events: List[Tuple[int, float, int, int]] = []  # (layer, ts, key, req_id)
        self.events_lock = threading.Lock()
        self.lags: List[float] = []
        self.lags_lock = threading.Lock()

        # Thread-local storage for PostgreSQL connections
        self.local = threading.local()

    def get_pg_conn(self):
        if not hasattr(self.local, "conn") or self.local.conn.closed:
            conn = psycopg2.connect(self.pg_dsn)
            conn.autocommit = True
            self.local.conn = conn
        return self.local.conn

    def request_rng(self, req_id: int) -> np.random.Generator:
        """Per-request generator for policy draws; independent of which thread runs the request."""
        return np.random.default_rng([self.seed, 1, req_id])

    def compute_ttl(self, key: int, now: float, rng: Optional[np.random.Generator] = None) -> float:
        """TTL for a (re)filled key. Note (R3-052, review C-2/C-3): the legacy "staggered" regime gets the plain
        TTL R here, exactly like "identical"; its offsets apply to the warm-up expiry only. "slot" and "slot-x17"
        keep a per-key phase on every refill: the new expiry is the next occurrence of the key's phase at least
        R/2 after now."""
        R = self.policy.ttl_s
        if self.policy.regime == "jitter":
            return R + rng.uniform(-self.policy.jitter_s, self.policy.jitter_s)
        if self.policy.regime == "slot":
            phase = slot_phase(self.policy, key)
            base = now + R / 2.0
            return (base + ((phase - base) % R)) - now
        return R

    def query_db(self, key: int) -> Tuple[float, str]:
        conn = self.get_pg_conn()
        cur = conn.cursor()
        cur.execute(
            "SELECT extract(epoch from statement_timestamp()), payload, pg_sleep(%s)::text FROM items WHERE id=%s;",
            (self.load.db_sleep_s, key),
        )
        row = cur.fetchone()
        cur.close()
        return float(row[0]), str(row[1])

    def handle_request(self, req_id: int, key: int, sched_ts: float):
        actual_start = time.time()
        lag_ms = (actual_start - sched_ts) * 1000.0
        with self.lags_lock:
            self.lags.append(lag_ms)

        # L0: Scheduled arrival (Fixes Stage-A worker starvation lag bunching)
        with self.events_lock:
            self.events.append((0, sched_ts, key, req_id))

        redis_key = f"item:{key}"

        # L1: Lookup sent to Redis
        t_l1 = time.time()
        with self.events_lock:
            self.events.append((1, t_l1, key, req_id))

        cached = self.r.get(redis_key)
        hit = False
        exp_ts = 0.0
        payload = ""

        if cached:
            try:
                exp_str, payload = cached.split("|", 1)
                exp_ts = float(exp_str)
                now = time.time()
                if exp_ts > now:
                    hit = True
            except ValueError:
                hit = False

        needs_backend = not hit
        is_early_refresh = False
        rng = self.request_rng(req_id) if (self.policy.regime == "jitter" or self.policy.xfetch) else None

        if hit:
            remaining = exp_ts - time.time()
            if self.policy.xfetch:
                p_refresh = math.exp(-remaining / max(0.001, self.policy.xfetch_delta_s))
                if rng.random() < p_refresh:
                    is_early_refresh = True
            elif self.policy.refresh_ahead_s > 0:
                if remaining <= self.policy.refresh_ahead_s:
                    is_early_refresh = True

        if needs_backend or is_early_refresh:

            def fetch():
                t_l2 = time.time()
                with self.events_lock:
                    self.events.append((2, t_l2, key, req_id))
                stmt_ts, res_payload = self.query_db(key)
                t_done = time.time()
                with self.events_lock:
                    self.events.append((3, stmt_ts, key, req_id))
                    self.events.append((4, t_done, key, req_id))
                # Expiry on the client clock, the clock it is compared against (review C-8; runs from 17 Oct 2026 on).
                # Earlier runs used stmt_ts (server clock) here.
                new_ttl = self.compute_ttl(key, t_done, rng)
                new_exp = t_done + new_ttl
                self.r.set(redis_key, f"{new_exp}|{res_payload}", px=int(new_ttl * 1000))
                return stmt_ts, res_payload

            if self.policy.coalesce:
                is_leader, stmt_ts, payload = self.single_flight.execute(key, fetch)
            else:
                stmt_ts, payload = fetch()

    def run(self):
        # 1. Warm-up cache
        print(f"[{time.strftime('%H:%M:%S')}] Warming up cache ({self.load.n_keys} keys)...")
        self.r.flushdb()
        t_now = time.time()
        R = self.policy.ttl_s
        for k in range(self.load.n_keys):
            if self.policy.regime == "identical":
                exp = t_now + R
            elif self.policy.regime == "jitter":
                exp = t_now + R + self.warm_rng.uniform(-self.policy.jitter_s, self.policy.jitter_s)
            elif self.policy.regime == "staggered":
                exp = t_now + (1.0 + (k % int(R)))
            elif self.policy.regime == "slot":
                exp = t_now + slot_phase(self.policy, k)
            else:
                exp = t_now + R
            ttl_ms = max(100, int((exp - t_now) * 1000))
            self.r.set(f"item:{k}", f"{exp}|warmup_payload_{k}", px=ttl_ms)

        # 2. Full arrival schedule (times relative to t_start, keys), generated before dispatch (review C-6)
        offsets_rel, keys_all = self.build_schedule()
        schedule_sha256 = hashlib.sha256(np.round(offsets_rel, 6).tobytes() + keys_all.astype(np.int64).tobytes()).hexdigest()
        pre = self.stack_snapshot()

        # 3. Flusher thread if flush_every_s > 0
        flush_times = []
        stop_flusher = threading.Event()

        def flusher_loop():
            if self.load.flush_every_s <= 0:
                return
            while not stop_flusher.wait(self.load.flush_every_s):
                self.r.flushdb()
                flush_times.append(time.time())

        flusher = threading.Thread(target=flusher_loop, daemon=True)
        flusher.start()

        # PgBouncer pool state every tick (clients waiting for a server connection, servers in use)
        pool_samples: List[Tuple[float, int, int, int, int, float]] = []
        stop_sampler = threading.Event()

        def sampler_loop():
            try:
                adm = psycopg2.connect(host="127.0.0.1", port=6433, dbname="pgbouncer", user="postgres")
                adm.autocommit = True
                cur = adm.cursor()
                while not stop_sampler.wait(self.load.tick_s):
                    cur.execute("SHOW POOLS;")
                    cols = [d[0] for d in cur.description]
                    for row in cur.fetchall():
                        r = dict(zip(cols, row))
                        if r.get("database") == "tb":
                            pool_samples.append((time.time(), int(r["cl_waiting"]), int(r["sv_active"]),
                                                 int(r["sv_idle"]), int(r.get("sv_used", 0)),
                                                 float(r.get("maxwait", 0)) + float(r.get("maxwait_us", 0)) / 1e6))
                adm.close()
            except Exception as e:
                print(f"PgBouncer sampler stopped: {e}")

        sampler = threading.Thread(target=sampler_loop, daemon=True)
        sampler.start()

        # 4. Dispatch load with ThreadPoolExecutor
        print(f"[{time.strftime('%H:%M:%S')}] Dispatching load for {self.load.duration_s}s ({self.load.workers} workers)...")
        t_start = time.time()
        pool = ThreadPoolExecutor(max_workers=self.load.workers)
        req_id = 0

        for offset, key in zip(offsets_rel.tolist(), keys_all.tolist()):
            req_id += 1
            target_time = t_start + offset
            sleep_dur = target_time - time.time()
            if sleep_dur > 0.002:
                time.sleep(sleep_dur)
            pool.submit(self.handle_request, req_id, int(key), target_time)
        end_wait = t_start + self.load.duration_s - time.time()
        if end_wait > 0:
            time.sleep(end_wait)

        pool.shutdown(wait=True)
        stop_flusher.set()
        stop_sampler.set()
        sampler.join(timeout=5)
        post = self.stack_snapshot()

        # 5. Save meta.json
        self.out_dir.mkdir(parents=True, exist_ok=True)
        lags_arr = np.array(self.lags) if self.lags else np.array([0.0])
        ps = np.array(pool_samples, dtype=float).reshape(-1, 6)
        np.savez_compressed(self.out_dir / "pooler.npz", t=ps[:, 0], cl_waiting=ps[:, 1], sv_active=ps[:, 2],
                            sv_idle=ps[:, 3], sv_used=ps[:, 4], maxwait_s=ps[:, 5])
        win = ps[(ps[:, 0] >= t_start + self.load.warm_s) & (ps[:, 0] < t_start + self.load.duration_s)]
        pooler = {"n_samples": int(win.shape[0])}
        if win.shape[0]:
            pooler.update({"cl_waiting_mean": float(win[:, 1].mean()), "cl_waiting_p99": float(np.percentile(win[:, 1], 99)),
                           "cl_waiting_max": int(win[:, 1].max()), "sv_active_max": int(win[:, 2].max()),
                           "sv_total_max": int((win[:, 2] + win[:, 3] + win[:, 4]).max()),
                           "maxwait_s_max": float(win[:, 5].max())})
        meta = {
            "policy": asdict(self.policy),
            "load": asdict(self.load),
            "t_start": t_start,
            "flush_times": flush_times,
            "lag_ms": {
                "mean": float(np.mean(lags_arr)),
                "p99": float(np.percentile(lags_arr, 99)),
                "max": float(np.max(lags_arr)),
            },
            "n_requests": req_id,
            "schedule_sha256": schedule_sha256,
            "schedule_version": 2,
            "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "stack_before": pre,
            "stack_after": post,
            "pooler": pooler,
            "layer_definitions": {"L0": "scheduled arrival (client)", "L1": "before Redis GET (client)",
                                  "L2": "backend query dispatch (client)", "L3": "statement_timestamp() (server, start)",
                                  "L4": "backend query returned (client)"},
        }
        with open(self.out_dir / "meta.json", "w") as fh:
            json.dump(meta, fh, indent=2)

        return t_start

    def build_schedule(self) -> Tuple[np.ndarray, np.ndarray]:
        """Arrival times (seconds after start, sorted) and keys for the whole run, from the schedule stream only."""
        rng = self.sched_rng
        n_ticks = int(self.load.duration_s / self.load.tick_s)
        dt = self.load.tick_s
        if self.load.kind == "random":
            x = sim.ar1(n_ticks, self.load.rho, np.sqrt(1 - self.load.rho**2), 0.0, rng)
            rates = self.load.lam * np.maximum(0.0, 1.0 + self.load.depth * x)
        elif self.load.kind == "periodic":
            t_axis = np.arange(n_ticks) * dt
            rates = self.load.lam * (1.0 + self.load.depth * np.sin(2 * np.pi * t_axis / self.load.period_s))
        else:
            rates = np.full(n_ticks, self.load.lam)
        n = rng.poisson(rates * dt)
        tick_of = np.repeat(np.arange(n_ticks), n)
        offs = tick_of * dt + rng.uniform(0, dt, tick_of.size)
        order = np.argsort(offs, kind="stable")
        keys = np.searchsorted(self.cdf, rng.random(tick_of.size))
        return offs[order], keys[order]

    def stack_snapshot(self) -> Dict:
        """Service versions, applied PgBouncer pool size and client-server clock offset (review C-7, C-8, C-10).
        Offset = server clock_timestamp() - midpoint of the client send/receive times, in ms."""
        snap: Dict = {}
        try:
            snap["redis_version"] = self.r.info("server").get("redis_version")
        except Exception as e:
            snap["redis_version"] = f"error: {e}"
        try:
            conn = self.get_pg_conn()
            cur = conn.cursor()
            offsets = []
            for _ in range(5):
                t0 = time.time()
                cur.execute("SELECT extract(epoch from clock_timestamp());")
                srv = float(cur.fetchone()[0])
                t1 = time.time()
                offsets.append((srv - (t0 + t1) / 2.0, t1 - t0))
            best = min(offsets, key=lambda o: o[1])        # the round trip with the least delay
            snap["clock_offset_ms"] = round(best[0] * 1000.0, 3)
            snap["clock_rtt_ms"] = round(best[1] * 1000.0, 3)
            cur.execute("SHOW server_version;")
            snap["postgres_version"] = cur.fetchone()[0]
            cur.close()
        except Exception as e:
            snap["postgres_error"] = str(e)
        try:
            adm = psycopg2.connect(host="127.0.0.1", port=6433, dbname="pgbouncer", user="postgres")
            adm.autocommit = True
            cur = adm.cursor()
            cur.execute("SHOW CONFIG;")
            cols = [d[0] for d in cur.description]
            cfg = {row[cols.index("key")]: row[cols.index("value")] for row in cur.fetchall()}
            snap["pgbouncer_default_pool_size"] = int(cfg.get("default_pool_size", -1))
            snap["pgbouncer_pool_mode"] = cfg.get("pool_mode")
            cur.execute("SHOW VERSION;")
            snap["pgbouncer_version"] = str(cur.fetchone()[0])
            adm.close()
        except Exception as e:
            snap["pgbouncer_error"] = str(e)
        return snap


# --------------------------------------------------------------------------- Binning & Analysis


def bin_events(events: List[Tuple[int, float, int, int]], t_start: float, load: Load) -> Dict[str, np.ndarray]:
    """Bin events into 0.1s ticks after warm-up duration."""
    warm_dur = load.warm_s if load.duration_s > load.warm_s else 0.0
    warm_cut = t_start + warm_dur
    t_end = t_start + load.duration_s
    n_ticks = max(1, int(round((load.duration_s - warm_dur) / load.tick_s)))

    counts = {f"L{i}": np.zeros(n_ticks, dtype=np.int64) for i in range(5)}
    for layer, ts, key, req_id in events:
        if warm_cut <= ts < t_end:
            tick = int((ts - warm_cut) / load.tick_s)
            if 0 <= tick < n_ticks:
                counts[f"L{layer}"][tick] += 1
    return counts


def analyze_run_data(counts: Dict[str, np.ndarray], meta: Dict, out_dir: Path) -> Dict:
    """Analyze binned counts using ampmetric suite and save summary.json."""
    L1, L2, L3 = counts["L1"].astype(float), counts["L2"].astype(float), counts["L3"].astype(float)
    deltas = (1, 2, 4, 8, 16)
    period = int(round(meta["load"]["period_s"] / meta["load"]["tick_s"])) if meta["load"]["kind"] == "periodic" else None

    # Cache pair (lookups L1 -> backend L2)
    m = L2.mean() / L1.mean() if L1.mean() > 0 else 0.0
    cF2 = (1.0 - m) / m if 0 < m < 1 else 0.0

    cache_pair_rows = am.analyze_pair(L1, L2, deltas, cF2=cF2, period=period, B=200, rng=np.random.default_rng(0))

    def fano(x):
        return float(x.var(ddof=1) / x.mean()) if x.mean() > 0 else 0.0

    summary = {
        "policy": meta["policy"].get("regime", "identical"),
        # Load-generator check (review C-9): L0 is the scheduled arrival, L1 the delivered one (every request does a GET)
        "fano_L0_scheduled": fano(counts["L0"].astype(float)),
        "fano_L1_delivered": fano(L1),
        "lookups": float(L1.sum()),
        "backend_requests": float(L2.sum()),
        "statements": float(L3.sum()),
        "G": float(m),
        "mean_L2_per_tick": float(L2.mean()),
        "var_L2_per_tick": float(L2.var(ddof=1)),
        "max_L2_burst": float(L2.max()),
        "cache_pair": cache_pair_rows,
        "L2_vs_L3_total_gap": float(abs(L2.sum() - L3.sum())),
        "lag_ms": meta["lag_ms"],
        "n_requests": meta["n_requests"],
        "schedule_sha256": meta.get("schedule_sha256"),
        "pooler": meta.get("pooler"),
        "stage": meta.get("stage", "A"),
        "seed": meta.get("seed", 1),
    }

    with open(out_dir / "summary.json", "w") as fh:
        json.dump(summary, fh, indent=2)
    return summary


# --------------------------------------------------------------------------- CLI Driver


def main():
    parser = argparse.ArgumentParser(description="Testbed single-run driver")
    parser.add_argument("--policy", required=True, choices=list(POLICIES.keys()))
    parser.add_argument("--kind", default="stable", choices=["stable", "random", "periodic"])
    parser.add_argument("--lam", type=float, default=150.0)
    parser.add_argument("--zipf", type=float, default=1.0)
    parser.add_argument("--duration", type=float, default=150.0)
    parser.add_argument("--warm", type=float, default=16.0)
    parser.add_argument("--db-sleep", type=float, default=0.15)
    parser.add_argument("--workers", type=int, default=48)
    parser.add_argument("--pool", type=int, default=8)
    parser.add_argument("--flush", type=float, default=0.0)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    pol = POLICIES[args.policy]
    load = Load(
        kind=args.kind,
        lam=args.lam,
        zipf_s=args.zipf,
        duration_s=args.duration,
        warm_s=args.warm,
        db_sleep_s=args.db_sleep,
        workers=args.workers,
        pool=args.pool,
        flush_every_s=args.flush,
    )

    runner = TestbedRunner(pol, load, seed=args.seed, out_dir=args.out)
    t_start = runner.run()

    counts = bin_events(runner.events, t_start, load)
    np.savez_compressed(args.out / "counts.npz", **counts)

    meta = json.loads((args.out / "meta.json").read_text())
    meta["stage"] = args.out.parent.name
    meta["seed"] = args.seed
    (args.out / "meta.json").write_text(json.dumps(meta, indent=2))

    summary = analyze_run_data(counts, meta, args.out)
    print(f"Run completed successfully! G={summary['G']:.4f}, Backend Var={summary['var_L2_per_tick']:.2f}, Saved to {args.out}")


if __name__ == "__main__":
    main()
