"""
m1sim.py - layered simulator for mechanism M1 (order batching <-> synchronised cache expiry).

Layers (same map as the metric document):
    0 clients   logical requests per tick (workload generator)
    1 cache     lookups arriving at the cache (= layer 0 in this model)
    2 pooler    backend requests arriving at the pooler (misses, duplicates, refills)
    3 database  statements released by the pooler to the database (capacity-limited)

Two cache modes
    refresh    scheduled background refresh, one refill per key per cycle R. Regimes: identical (all keys
               together), random (fresh uniform tick every cycle), staggered (even phases). This is the
               process of closed form P6, so it is exactly checkable.
    ondemand   a key expires after its TTL and is refetched by the first request that finds it expired;
               the fetch takes `fetch_latency` ticks. Requests arriving meanwhile either each issue their own
               backend request (stampede, mean amplification) or wait on the first one (coalesce=True).
               Regimes: identical TTL, jitter (R +/- J fresh at every refill), staggered (initial phases set by
               CacheCfg.stagger_map: rank_rr, coprime, golden or random_once; then a fixed TTL R).
               xfetch=True adds probabilistic early refresh (Vattani et al. 2015).
               The pooler is applied to the backend trace afterwards (open loop): its backlog does not delay
               refetches.

All randomness comes from numpy Generators seeded by `seed` (one stream, or two with CacheCfg.crn=True), so runs
are reproducible.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass
from typing import Dict, Optional

import numpy as np

import ampmetric as am
import ampsim as sim

LAYER_NAMES = {0: "clients", 1: "cache", 2: "pooler", 3: "database"}


@dataclass
class Workload:
    kind: str = "stable"      # stable | random | periodic
    lam: float = 300.0        # mean requests per tick
    depth: float = 0.5        # modulation depth (random, periodic)
    rho: float = 0.9          # AR(1) persistence of the rate for 'random'
    period: int = 240         # ticks, for 'periodic'

    def rates(self, T: int, rng: np.random.Generator) -> np.ndarray:
        if self.kind == "stable":
            return np.full(T, self.lam)
        if self.kind == "random":
            x = sim.ar1(T, self.rho, np.sqrt(1 - self.rho**2), 0.0, rng)  # unit-variance AR(1)
            return self.lam * np.maximum(0.0, 1.0 + self.depth * x)
        if self.kind == "periodic":
            return self.lam * (1.0 + self.depth * np.sin(2 * np.pi * np.arange(T) / self.period))
        raise ValueError(self.kind)


@dataclass
class CacheCfg:
    n_keys: int = 1000
    zipf_s: float = 1.0       # popularity exponent; 0 = uniform
    ttl: int = 40             # R, ticks
    regime: str = "identical"  # ondemand: identical|jitter|staggered ; refresh: identical|random|staggered
    jitter: int = 4           # J: TTL = R + U{-J..J} for regime 'jitter' (on-demand)
    mode: str = "ondemand"    # ondemand | refresh
    fetch_latency: int = 2    # ticks a refetch takes (>= 1)
    coalesce: bool = False    # single-flight / lease: one backend request per expired key
    xfetch: bool = False      # probabilistic early refresh
    xfetch_beta: float = 1.0
    # Initial phase assignment for regime 'staggered' (key k = popularity rank k+1, phase in 0..R-1):
    #   rank_rr  k mod R (consecutive ranks in consecutive ticks; the original 'staggered')
    #   coprime  (stagger_mult * k) mod R, stagger_mult coprime to R (balanced, consecutive ranks far apart)
    #   golden   floor(frac(k * 0.618...) * R) (golden-ratio sequence)
    #   random_once  one uniform phase per key at start, then fixed TTL R (drawn from the TTL stream)
    stagger_map: str = "rank_rr"
    stagger_mult: int = 17
    # crn=True draws arrivals and keys from their own stream and TTL/xfetch/random-phase draws from a second
    # stream, so every regime with the same seed sees the identical request sequence (common random numbers).
    # crn=False keeps the original single-stream behaviour (m1_results and m1_skew_sweep use it; the phase
    # factorial and the coalescing 2 x 2 in results_v3/simulation use crn=True).
    crn: bool = False


def stagger_phases(cache: "CacheCfg", rng: np.random.Generator) -> np.ndarray:
    """Initial phase (0..R-1) of every key under cache.stagger_map."""
    N, R = cache.n_keys, cache.ttl
    k = np.arange(N)
    m = cache.stagger_map
    if m == "rank_rr":
        return k % R
    if m == "coprime":
        if np.gcd(cache.stagger_mult, R) != 1:
            raise ValueError(f"stagger_mult {cache.stagger_mult} is not coprime to R = {R}")
        return (cache.stagger_mult * k) % R
    if m == "golden":
        return np.floor(((k * 0.6180339887498949) % 1.0) * R).astype(np.int64)
    if m == "random_once":
        return rng.integers(0, R, size=N)
    raise ValueError(m)


@dataclass
class PoolerCfg:
    capacity: Optional[int] = 40   # statements released to the database per tick; None = transparent


def pooler(inflow: np.ndarray, capacity: Optional[int], initial_backlog: int = 0):
    """FIFO queue with a per-tick release cap. Returns (released per tick, final backlog, max backlog)."""
    if capacity is None:
        return inflow.copy(), 0, 0
    out = np.empty_like(inflow)
    backlog, peak = int(initial_backlog), int(initial_backlog)
    cap = int(capacity)
    for t, x in enumerate(inflow):
        backlog += int(x)
        r = cap if backlog > cap else backlog
        out[t] = r
        backlog -= r
        if backlog > peak:
            peak = backlog
    return out, backlog, peak


def _popularity(cfg: CacheCfg):
    p = np.arange(1, cfg.n_keys + 1, dtype=float) ** (-cfg.zipf_s)
    p /= p.sum()
    cdf = np.cumsum(p)
    cdf[-1] = 1.0
    return p, cdf


def _simulate_refresh(wl, cache, pool, T, rng, lam):
    L0 = rng.poisson(lam).astype(np.int64)
    regime = {"identical": "correlated", "random": "random", "staggered": "balanced"}[cache.regime]
    cycles = -(-T // cache.ttl)  # ceil: generate whole cycles, then cut to T ticks
    L2 = sim.refill_counts(cache.n_keys, cache.ttl, cycles * cache.ttl, regime, rng)[:T].astype(np.int64)
    L3, backlog, peak = pooler(L2, pool.capacity)
    return {"L0": L0, "L1": L0.copy(), "L2": L2, "L3": L3.astype(np.int64),
            "miss_req": np.zeros(T, dtype=np.int64), "backlog_end": backlog, "backlog_max": peak}


def _simulate_ondemand(wl, cache, pool, T, rng, lam, rng_ttl=None):
    """rng drives arrivals and key choice; rng_ttl (default: the same generator) drives TTL jitter, xfetch
    and random initial phases."""
    N, R, Lf, J = cache.n_keys, cache.ttl, cache.fetch_latency, cache.jitter
    if Lf < 1:
        raise ValueError("fetch_latency must be >= 1")
    rng_ttl = rng if rng_ttl is None else rng_ttl
    _, cdf = _popularity(cache)

    def draw_ttl(n):
        if cache.regime == "jitter":
            return R + rng_ttl.integers(-J, J + 1, size=n)
        return np.full(n, R)

    if cache.regime == "identical":
        exp = np.full(N, R, dtype=np.int64)
    elif cache.regime == "jitter":
        exp = R + rng_ttl.integers(-J, J + 1, size=N).astype(np.int64)
    elif cache.regime == "staggered":
        exp = (1 + stagger_phases(cache, rng_ttl)).astype(np.int64)  # balanced phases, see CacheCfg.stagger_map
    else:
        raise ValueError(cache.regime)
    ready = np.full(N, -1, dtype=np.int64)

    n_t = rng.poisson(lam)
    L2 = np.zeros(T, dtype=np.int64)
    miss_req = np.zeros(T, dtype=np.int64)
    for t in range(T):
        done = np.flatnonzero(ready == t)
        if done.size:
            exp[done] = t + draw_ttl(done.size)
            ready[done] = -1
        n = int(n_t[t])
        if n == 0:
            continue
        keys = np.searchsorted(cdf, rng.random(n))
        uk, c = np.unique(keys, return_counts=True)
        e, r = exp[uk], ready[uk]
        expired = t >= e
        inflight = r >= 0
        need = expired & ~inflight          # the first request finding the key expired starts a fetch
        wait = expired & inflight           # requests arriving while that fetch is in flight
        if cache.coalesce:
            backend = int(need.sum())
        else:
            backend = int(c[need].sum() + c[wait].sum())
        if cache.xfetch:
            valid = ~expired & ~inflight
            p_one = np.exp(-(e - t) / (Lf * cache.xfetch_beta))        # per request, valid keys
            p_any = 1.0 - (1.0 - p_one) ** c
            early = valid & (rng_ttl.random(uk.size) < p_any)
            backend += int(early.sum())
            need = need | early
        if need.any():
            ready[uk[need]] = t + Lf
        L2[t] = backend
        miss_req[t] = int(c[expired].sum())
    L0 = n_t.astype(np.int64)
    L3, backlog, peak = pooler(L2, pool.capacity)
    return {"L0": L0, "L1": L0.copy(), "L2": L2, "L3": L3.astype(np.int64),
            "miss_req": miss_req, "backlog_end": backlog, "backlog_max": peak}


def simulate(wl: Workload, cache: CacheCfg, pool: PoolerCfg, T: int, seed: int, warmup: int = 400) -> Dict:
    """Run one simulation of T analysed ticks (after `warmup` discarded ticks). Returns per-tick arrays."""
    rng = np.random.default_rng(seed)
    total = T + warmup
    lam = wl.rates(total, rng)
    if cache.mode == "refresh":
        raw = _simulate_refresh(wl, cache, pool, total, rng, lam)
    else:
        rng_ttl = np.random.default_rng([seed, 1]) if cache.crn else None
        raw = _simulate_ondemand(wl, cache, pool, total, rng, lam, rng_ttl=rng_ttl)
    res = {key: (val[warmup:] if isinstance(val, np.ndarray) else val) for key, val in raw.items()}
    # backlog already queued when the analysed span starts (so conservation can be checked on the span)
    b_start = int(raw["L2"][:warmup].sum() - raw["L3"][:warmup].sum())
    res["backlog_start"] = b_start
    if pool.capacity is not None and warmup > 0:
        _, b_end, b_peak = pooler(res["L2"], pool.capacity, initial_backlog=b_start)
        res["backlog_end"] = b_end
        res["backlog_max"] = b_peak
    res["meta"] = {"workload": asdict(wl), "cache": asdict(cache), "pooler": asdict(pool), "T": T, "seed": seed,
                   "warmup": warmup}
    return res


# --------------------------------------------------------------------------- SQLite (synopsis 6.3)

RUNS_DDL = "CREATE TABLE IF NOT EXISTS runs(run_id TEXT PRIMARY KEY, meta TEXT NOT NULL)"


def store_run(conn: sqlite3.Connection, run_id: str, res: Dict) -> None:
    """Write one run: per-tick counts for the four layers into `workload`, metadata into `runs`."""
    am.sql_init(conn)
    conn.execute(RUNS_DDL)
    am.sql_store(conn, run_id, {i: res[f"L{i}"] for i in range(4)})
    conn.execute("INSERT OR REPLACE INTO runs VALUES (?,?)", (run_id, json.dumps(res["meta"])))
    conn.commit()


# --------------------------------------------------------------------------- analysis helpers


def pair_inputs(res: Dict, pair: str):
    """(upstream ticks, downstream ticks, cF2) for a named layer pair of a run.
    cache   = layer 1 -> 2 : each lookup sends 0 or 1 backend request, so independent thinning has cF2 = (1-m)/m
    pooler  = layer 2 -> 3 : pass-through, cF2 = 0
    chain   = layer 1 -> 3 : cumulative"""
    L1, L2, L3 = res["L1"].astype(float), res["L2"].astype(float), res["L3"].astype(float)
    m = L2.mean() / L1.mean()
    cF2_cache = (1.0 - m) / m if 0 < m < 1 else 0.0
    return {"cache": (L1, L2, cF2_cache), "pooler": (L2, L3, 0.0), "chain": (L1, L3, cF2_cache)}[pair]


def analyze_run(res: Dict, deltas, B: int = 150, rng: Optional[np.random.Generator] = None):
    """Metric rows (point estimates plus 95% block-bootstrap intervals) for the three layer pairs.
    Periodic workloads are deseasonalised with the workload period."""
    rng = rng or np.random.default_rng(0)
    wl = res["meta"]["workload"]
    period = wl["period"] if wl["kind"] == "periodic" else None
    out = {}
    for pair in ("cache", "pooler", "chain"):
        up, dn, cF2 = pair_inputs(res, pair)
        out[pair] = am.analyze_pair(up, dn, deltas, cF2=cF2, period=period, B=B, rng=rng)
    return out
