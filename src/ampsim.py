"""
ampsim.py - small, vectorised simulators used to validate the amplification metric.
Each simulator has a known closed-form answer (see ampmetric.py) or a documented approximation.
"""
from __future__ import annotations

import numpy as np

try:
    from scipy.signal import lfilter
except Exception:  # pragma: no cover
    lfilter = None


# ------------------------------------------------------------------ supply-chain models


def ar1(n: int, rho: float, sigma: float, mean: float, rng: np.random.Generator, burn: int = 2000) -> np.ndarray:
    """Stationary AR(1) series around `mean` with innovation std `sigma`."""
    u = rng.normal(0.0, sigma, n + burn)
    if lfilter is not None:
        x = lfilter([1.0], [1.0, -rho], u)
    else:  # pragma: no cover
        x = np.empty_like(u)
        x[0] = u[0]
        for t in range(1, len(u)):
            x[t] = rho * x[t - 1] + u[t]
    return mean + x[burn:]


def lee_orders(D: np.ndarray, rho: float, v: int) -> np.ndarray:
    """Lee et al. order-up-to orders for AR(1) demand: z_t = a (D_t - D_{t-1}) + D_t."""
    a = rho * (1 - rho ** (v + 1)) / (1 - rho)
    return a * (D[1:] - D[:-1]) + D[1:]


def chen_stage(x: np.ndarray, L: float, p: int) -> np.ndarray:
    """One order-up-to stage with a p-period moving-average forecast and zero safety stock:
    q_t = x_{t-1} + (L/p) (x_{t-1} - x_{t-1-p}), where L = periods covered by the order-up-to level."""
    xm1 = x[p + 1:]
    xmp = x[: -(p + 1)]
    return xm1 + (L / p) * (xm1 - xmp)


def batching_orders(N: int, R: int, m: float, sigma: float, T: int, regime: str, rng: np.random.Generator) -> np.ndarray:
    """Lee et al. Theorem 3 setting. N retailers each order the sum of R periods of i.i.d. demand
    (mean m, std sigma per period) once per cycle of R periods. Returns total orders per tick."""
    z = np.zeros(T)
    t = np.arange(T)
    if regime == "correlated":
        n_t = np.where(t % R == 0, N, 0)
    elif regime == "random":
        n_t = rng.binomial(N, 1.0 / R, size=T)
    elif regime == "balanced":
        q, k = divmod(N, R)
        sizes = np.array([q + 1] * k + [q] * (R - k))
        n_t = sizes[t % R]
    else:
        raise ValueError(regime)
    # sum of n_t independent order sizes ~ N(R m, R sigma^2)  =>  N(n_t R m, n_t R sigma^2)
    z = n_t * R * m + np.sqrt(n_t * R) * sigma * rng.standard_normal(T)
    return np.where(n_t > 0, z, 0.0)


# ------------------------------------------------------------------ database-style mechanisms


def refill_counts(N: int, R: int, T: int, regime: str, rng: np.random.Generator) -> np.ndarray:
    """M1: per-tick cache-refill counts when each of N keys is refilled once per cycle of R ticks.
    correlated = identical TTL (all keys expire together); random = each key picks a fresh uniform tick
    every cycle (randomised jitter); balanced = deterministic evenly staggered phases."""
    cycles = T // R
    if regime == "correlated":
        block = np.zeros(R)
        block[0] = N
        return np.tile(block, cycles)
    if regime == "random":
        return rng.multinomial(N, [1.0 / R] * R, size=cycles).reshape(-1).astype(float)
    if regime == "balanced":
        q, k = divmod(N, R)
        return np.tile(np.array([q + 1] * k + [q] * (R - k), dtype=float), cycles)
    raise ValueError(regime)


def cox_poisson(n: int, lam: float, depth: float, rho: float, rng: np.random.Generator) -> np.ndarray:
    """Upstream request counts per tick with Fano factor > 1: Poisson with an AR(1)-modulated rate."""
    x = ar1(n, rho, np.sqrt(1 - rho**2), 0.0, rng)  # unit variance
    rate = lam * np.maximum(0.0, 1.0 + depth * x)
    return rng.poisson(rate).astype(float)


def fanout(up: np.ndarray, kind: str, rng: np.random.Generator, **kw):
    """Apply independent random per-request fan-out to an upstream count series.
    Returns (downstream counts, cF2 = SCV of the per-request fan-out)."""
    n = up.astype(np.int64)
    if kind == "deterministic":
        f = kw["f"]
        return f * up, 0.0
    if kind == "bernoulli":  # cache-hit thinning: each request goes downstream with prob m
        m = kw["m"]
        return rng.binomial(n, m).astype(float), (1 - m) / m
    if kind == "poisson":  # Poisson(f) sub-requests per request
        f = kw["f"]
        return rng.poisson(f * up).astype(float), 1.0 / f
    if kind == "geometric":  # geometric on {0,1,...} with mean f  => cF2 = 1 + 1/f ... computed below
        f = kw["f"]
        p = 1.0 / (1.0 + f)
        out = np.where(n > 0, rng.negative_binomial(np.maximum(n, 1), p), 0).astype(float)
        return out, 1.0 / (1.0 - p)
    raise ValueError(kind)


# ------------------------------------------------------------------ single-server queue


def _interarrivals(kind: str, n: int, mean: float, rng: np.random.Generator) -> np.ndarray:
    if kind == "M":
        return rng.exponential(mean, n)
    if kind == "D":
        return np.full(n, mean)
    if kind == "E4":
        return rng.gamma(4.0, mean / 4.0, n)
    raise ValueError(kind)


def _service(kind: str, n: int, mean: float, rng: np.random.Generator) -> np.ndarray:
    if kind == "M":
        return rng.exponential(mean, n)
    if kind == "D":
        return np.full(n, mean)
    if kind == "H2":  # balanced-means hyperexponential with SCV 4
        c2 = 4.0
        p1 = 0.5 * (1 + np.sqrt((c2 - 1) / (c2 + 1)))
        pick = rng.random(n) < p1
        return np.where(pick, rng.exponential(mean / (2 * p1), n), rng.exponential(mean / (2 * (1 - p1)), n))
    raise ValueError(kind)


def gg1_departure_times(n: int, arr: str, srv: str, rho: float, rng: np.random.Generator) -> np.ndarray:
    """Departure epochs of a FIFO single-server queue (service mean 1, utilisation rho)."""
    A = np.cumsum(_interarrivals(arr, n, 1.0 / rho, rng))
    S = _service(srv, n, 1.0, rng)
    cumS = np.cumsum(S)
    return cumS + np.maximum.accumulate(A - (cumS - S))  # D_n = max_k (A_k + sum_{j=k..n} S_j)


# ------------------------------------------------------------------ workload generators and retries


def periodic_poisson(n: int, lam: float, depth: float, period: int, rng: np.random.Generator) -> np.ndarray:
    """Periodic workload: Poisson counts per tick with rate lam * (1 + depth * sin(2 pi t / period))."""
    rate = lam * (1 + depth * np.sin(2 * np.pi * np.arange(n) / period))
    return rng.poisson(np.maximum(rate, 0.0)).astype(float)


def nested_retries(n: int, a: int, r: int, f: float, rng: np.random.Generator):
    """M2: n logical requests pass through r layers; every layer retries immediately, up to `a` attempts,
    when the call below it fails; the bottom resource fails each attempt independently with probability f.
    Returns (success flags, number of attempts that reached the bottom resource per request)."""
    if r == 0:
        ok = rng.random(n) >= f
        return ok, np.ones(n, dtype=np.int64)
    ok = np.zeros(n, dtype=bool)
    attempts = np.zeros(n, dtype=np.int64)
    for _ in range(a):
        todo = np.flatnonzero(~ok)
        if todo.size == 0:
            break
        s, k = nested_retries(todo.size, a, r - 1, f, rng)
        ok[todo] = s
        attempts[todo] += k
    return ok, attempts
