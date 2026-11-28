"""
verified and understand completely.
ampmetric.py - amplification metric suite for layered workloads (Weeks 4-7).

Notation (see the metric-definition document):
  W_i(delta)  count of requests arriving at layer i in a non-overlapping window of `delta` ticks(//mylang:Instead of counting every single millisecond, we count how many people walk through a layer every 5 minutes (one bucket)
  G_i   = mu_i / mu_{i-1}                    mean gain (fan-out, duplicates, retries)(mylang: for every 1 query at last layer how many queries are generated at first layer)
  A_i   = Var(W_i) / Var(W_{i-1})            raw amplification ratio (synopsis 6.2)(myLang: raw bumpiness comparison)
  D_i   = Var(W_i) / mu_i^2                  squared coefficient of variation (synopsis D_i) (myLang: normalized bumpiness- fair bumpiness )
  R_i   = D_i / D_{i-1} = A_i / G_i^2        mean-normalised dispersion ratio
  F_i   = Var(W_i) / mu_i                    Fano factor (index of dispersion for counts)(stampade detector)
  R~_i  = R_i / (1 + cF2 / F_{i-1})          fan-out-adjusted ratio (cF2 = SCV of per-request fan-out)(R~i≈1 → All good! Just normal randomness. R~i>1 → STAMPEDE!)
"""
from __future__ import annotations

import sqlite3
from typing import Callable, Dict, Iterable, List, Optional

import numpy as np

# --------------------------------------------------------------------------- windowing
'''puts counts into bucket and erase nornal daily waves '''

def window_counts(x, delta: int) -> np.ndarray:
    """Aggregate a per-tick count series into non-overlapping windows of `delta` ticks."""
    x = np.asarray(x, dtype=float)
    n = (len(x) // delta) * delta
    if n == 0:
        raise ValueError("series shorter than one window")
    return x[:n].reshape(-1, delta).sum(axis=1)


def deseasonalize(x, period: int) -> np.ndarray:
    """Remove the deterministic periodic mean profile (period in ticks), keeping the overall mean."""
    x = np.asarray(x, dtype=float)
    n = (len(x) // period) * period
    profile = x[:n].reshape(-1, period).mean(axis=0)
    return x - profile[np.arange(len(x)) % period] + x.mean()


# --------------------------------------------------------------------------- point estimates
#calculates all 7 scoreboard numbers above

def pair_stats(u: np.ndarray, d: np.ndarray, cF2: Optional[float] = None, eps: float = 1e-12) -> Dict[str, float]:
    """Metrics for an (upstream, downstream) pair of window-count series."""
    mu_u, mu_d = float(u.mean()), float(d.mean())
    v_u, v_d = float(u.var(ddof=1)), float(d.var(ddof=1))
    mu_u_safe = max(mu_u, eps)
    mu_d_safe = max(mu_d, eps)
    v_u_safe = max(v_u, eps)
    D_u, D_d = v_u / mu_u_safe**2, v_d / mu_d_safe**2
    F_u, F_d = v_u / mu_u_safe, v_d / mu_d_safe
    R = D_d / max(D_u, eps)
    if cF2 is not None:
        denom = 1.0 + cF2 / max(F_u, eps)
        Rt = R / max(denom, eps)
    else:
        Rt = float("nan")
    return {
        "G": mu_d / mu_u_safe,
        "A": v_d / v_u_safe,
        "D_up": D_u,
        "D_dn": D_d,
        "R": R,
        "F_up": F_u,
        "F_dn": F_d,
        "Rt": Rt,
    }


def pair_metrics(up_ticks, dn_ticks, delta: int, cF2: Optional[float] = None, period: Optional[int] = None):
    """Point estimates from per-tick series at window `delta` (optionally deseasonalised first)."""
    up, dn = np.asarray(up_ticks, float), np.asarray(dn_ticks, float)
    if period:
        up, dn = deseasonalize(up, period), deseasonalize(dn, period)
    return pair_stats(window_counts(up, delta), window_counts(dn, delta), cF2)


# --------------------------------------------------------------------------- uncertainty
''' Rewinds and shuffles chunks of the security camera tape 500 times to make sure our score isn't just a fluke. Then it stamps a final label: "amplifies" (stampede!), "smooths" (calmer!), or "indeterminate" (not sure yet).'''

def integrated_autocorr_time(x: np.ndarray, c: float = 5.0) -> float:
    """Integrated autocorrelation time with Sokal's automatic window."""
    x = np.asarray(x, float) - np.mean(x)
    n = len(x)
    if n < 2:
        return 1.0
    f = np.fft.rfft(x, n=2 * n)
    acf = np.fft.irfft(f * np.conj(f))[:n]
    if acf[0] <= 0.0:
        return 1.0
    acf = acf / acf[0]
    tau = 1.0
    for k in range(1, n):
        tau += 2.0 * acf[k]
        if k >= c * tau:
            break
    return max(tau, 1.0)


def auto_block_length(u: np.ndarray, d: np.ndarray) -> int:
    tau = max(integrated_autocorr_time(u), integrated_autocorr_time(d))
    return int(min(max(round(2 * tau), 1), max(len(u) // 10, 1)))


def _vstats(U: np.ndarray, Dn: np.ndarray, cF2: Optional[float], eps: float = 1e-12) -> Dict[str, np.ndarray]:
    """Vectorised metrics over bootstrap rows (axis 1 = windows)."""
    mu_u, mu_d = U.mean(1), Dn.mean(1)
    v_u, v_d = U.var(1, ddof=1), Dn.var(1, ddof=1)
    mu_u_safe = np.maximum(mu_u, eps)
    mu_d_safe = np.maximum(mu_d, eps)
    v_u_safe = np.maximum(v_u, eps)
    D_u = v_u / mu_u_safe**2
    D_d = v_d / mu_d_safe**2
    R = D_d / np.maximum(D_u, eps)
    out = {"G": mu_d / mu_u_safe, "A": v_d / v_u_safe, "R": R, "F_dn": v_d / mu_d_safe}
    if cF2 is not None:
        denom = 1.0 + cF2 / np.maximum(v_u / mu_u_safe, eps)
        out["Rt"] = R / np.maximum(denom, eps)
    return out


def bootstrap_ci(
    u: np.ndarray,
    d: np.ndarray,
    cF2: Optional[float] = None,
    B: int = 500,
    block: Optional[int] = None,
    alpha: float = 0.05,
    rng: Optional[np.random.Generator] = None,
    cF2_fn: Optional[Callable[[np.ndarray, np.ndarray], np.ndarray]] = None,
) -> Dict[str, tuple]:
    """Paired circular moving-block bootstrap CIs for G, A, R, F_dn (and Rt when cF2 or cF2_fn is given).
    The same resampled window indices are used for both layers so cross-layer dependence is kept.
    cF2_fn (review C-17): maps resampled (U, Dn) rows (shape B x n) to one cF2 per row, so a cF2 estimated from the
    data (e.g. thinning_cF2) is re-estimated in every resample instead of being held fixed."""
    rng = rng if rng is not None else np.random.default_rng(0)  # deterministic default (reproducible CIs)
    n = len(u)
    b = block or auto_block_length(u, d)
    nb = int(np.ceil(n / b))
    starts = rng.integers(0, n, size=(B, nb))
    idx = ((starts[:, :, None] + np.arange(b)[None, None, :]) % n).reshape(B, nb * b)[:, :n]
    U, Dn = u[idx], d[idx]
    stats = _vstats(U, Dn, cF2_fn(U, Dn) if cF2_fn is not None else cF2)
    cis = {k: tuple(np.quantile(v, [alpha / 2, 1 - alpha / 2])) for k, v in stats.items()}
    cis["block"] = (b, b)
    return cis


def thinning_cF2(U: np.ndarray, Dn: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    """cF2 = (1 - m) / m of Bernoulli thinning, with the pass ratio m estimated per row (last axis = windows)."""
    m = np.clip(Dn.sum(-1) / np.maximum(U.sum(-1), eps), eps, 1.0)
    return (1.0 - m) / m


def poisson_fanout_cF2(U: np.ndarray, Dn: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    """cF2 = 1 / f of Poisson(f) fan-out, with the mean fan-out f estimated per row (last axis = windows)."""
    return 1.0 / np.maximum(Dn.sum(-1) / np.maximum(U.sum(-1), eps), eps)


def analyze_pair(
    up_ticks,
    dn_ticks,
    deltas: Iterable[int],
    cF2: Optional[float] = None,
    period: Optional[int] = None,
    B: int = 500,
    rng: Optional[np.random.Generator] = None,
) -> List[Dict[str, float]]:
    """Full report for one layer pair: point estimates + 95% block-bootstrap CIs over a window ladder."""
    rng = rng if rng is not None else np.random.default_rng(0)  # deterministic default (reproducible CIs)
    up, dn = np.asarray(up_ticks, float), np.asarray(dn_ticks, float)
    if period:
        up, dn = deseasonalize(up, period), deseasonalize(dn, period)
    rows = []
    for delta in deltas:
        u, d = window_counts(up, delta), window_counts(dn, delta)
        row = {"delta": delta, "n_windows": len(u), **pair_stats(u, d, cF2)}
        ci = bootstrap_ci(u, d, cF2, B=B, rng=rng)
        for k, (lo, hi) in ci.items():
            if k == "block":
                row["block"] = lo
            else:
                row[k + "_lo"], row[k + "_hi"] = lo, hi
        rows.append(row)
    return rows


def classify(lo: float, hi: float, eps: float = 0.0) -> str:
    """Decision rule: amplifies if the CI lies wholly above 1+eps, smooths if wholly below 1-eps."""
    if lo > 1.0 + eps:
        return "amplifies"
    if hi < 1.0 - eps:
        return "smooths"
    return "indeterminate"


# --------------------------------------------------------------------------- closed forms

'''lee thm comparisons'''
def lee_thm1_ratio(rho: float, v: int) -> float:
    """Lee et al. Theorem 1: Var(order)/Var(D) for AR(1) demand, order-up-to, lead time v."""
    excess = 2 * rho * (1 - rho ** (v + 1)) * (1 - rho ** (v + 2)) / ((1 + rho) * (1 - rho) ** 2)
    return 1.0 + excess * (1 - rho**2)  # sigma^2 = 1, Var(D) = 1/(1-rho^2)


def chen_bound(L: float, p: float) -> float:
    """Chen et al. lower bound for one stage (i.i.d. demand, moving average of p, L periods covered)."""
    return 1 + 2 * L / p + 2 * L**2 / p**2


def chen_chain_bound(Ls, ps) -> float:
    return float(np.prod([chen_bound(L, p) for L, p in zip(Ls, ps)]))


def chen_chain_exact(Ls, ps) -> float:
    """Exact Var(q_K)/Var(D) for i.i.d. demand, zero safety stock, K stages each forecasting from the
    previous stage's orders: squared norm of the convolved stage filters
    h_i = (1 + L_i/p_i) at lag 1 and (-L_i/p_i) at lag p_i + 1."""
    h = np.array([1.0])
    for L, p in zip(Ls, ps):
        a = L / p
        f = np.zeros(p + 2)
        f[1], f[p + 1] = 1 + a, -a
        h = np.convolve(h, f)
    return float(np.sum(h**2))


def lee_thm3_var(N: int, R: int, m: float, sigma2: float, regime: str) -> float:
    """Lee et al. Theorem 3: variance of total orders per period under three timing regimes."""
    k = N % R
    if regime == "correlated":
        return N * sigma2 + m**2 * N**2 * (R - 1)
    if regime == "random":
        return N * sigma2 + m**2 * N * (R - 1)
    if regime == "balanced":
        return N * sigma2 + m**2 * k * (R - k)
    raise ValueError(regime)


def refill_known(N: int, R: int, regime: str) -> Dict[str, float]:
    """M1 cache-refill process (one refill per key per cycle R, per-tick counts, window = 1 tick)."""
    k = N % R
    mean = N / R
    var = {"correlated": N**2 * (R - 1) / R**2, "random": N * (R - 1) / R**2, "balanced": k * (R - k) / R**2}[regime]
    return {"mean": mean, "var": var, "D": var / mean**2, "F": var / mean}


def retry_mean_gain(a: int, r: int, f: float) -> float:
    """M2 closed form: expected attempts reaching the bottom resource per logical request when r layers each
    retry immediately up to a times and the bottom fails each attempt with probability f.  The nested caps
    telescope into one cap of a**r attempts, so the mean is a truncated geometric: (1 - f**(a**r)) / (1 - f)."""
    return (1.0 - f ** (a**r)) / (1.0 - f) if f < 1.0 else float(a**r)


def fanout_null_R(cF2: float, F_up: float, eps: float = 1e-12) -> float:
    """R expected from independent random fan-out alone: 1 + cF2 / F_up."""
    return 1.0 + cF2 / max(F_up, eps)


def qna_linking_scv(rho: float, cs2: float, ca2: float) -> float:
    """Whitt/QNA single-server linking approximation for the SCV of INTER-DEPARTURE TIMES:
    c_d^2 = rho^2 c_s^2 + (1 - rho^2) c_a^2.  This is an interval statistic. It is NOT the Fano factor of
    counts per window: for a stable queue, long-window departure counts have the same index of dispersion
    as arrivals (flow conservation), while short and intermediate windows are reshaped by the server."""
    return rho**2 * cs2 + (1 - rho**2) * ca2



# --------------------------------------------------------------------------- scale profile and mechanism lift

#checking stampade happen at different window size
def fano_curve(x_ticks, deltas: Iterable[int]) -> Dict[int, float]:
    """Fano factor of window counts for each window size (the variance-window profile of one layer)."""
    out = {}
    for delta in deltas:
        w = window_counts(x_ticks, delta)
        out[delta] = float(w.var(ddof=1) / w.mean())
    return out


def lift_ci(
    u_on, d_on, u_off, d_off, stat: str = "A", cF2_on=None, cF2_off=None, B: int = 500, alpha: float = 0.05, rng=None
) -> Dict[str, float]:
    """Mechanism lift = metric(mechanism on) / metric(mechanism off), from two independent runs.
    stat in {'A','R','Rt'}; CI from independent paired block bootstraps of each run."""
    rng = rng if rng is not None else np.random.default_rng(0)  # deterministic default (reproducible CIs)

    def draws(u, d, cF2):
        n = len(u)
        b = auto_block_length(u, d)
        nb = int(np.ceil(n / b))
        starts = rng.integers(0, n, size=(B, nb))
        idx = ((starts[:, :, None] + np.arange(b)[None, None, :]) % n).reshape(B, nb * b)[:, :n]
        return _vstats(u[idx], d[idx], cF2)[stat]

    ratio = draws(u_on, d_on, cF2_on) / draws(u_off, d_off, cF2_off)
    point_on = pair_stats(u_on, d_on, cF2_on)[stat]
    point_off = pair_stats(u_off, d_off, cF2_off)[stat]
    lo, hi = np.quantile(ratio, [alpha / 2, 1 - alpha / 2])
    return {"lift": point_on / point_off, "lo": float(lo), "hi": float(hi)}


# --------------------------------------------------------------------------- SQLite path (synopsis 6.3)
#save to database notebook
DDL = """CREATE TABLE IF NOT EXISTS workload(
    run_id TEXT NOT NULL, layer INTEGER NOT NULL, tick INTEGER NOT NULL, cnt REAL NOT NULL,
    PRIMARY KEY (run_id, layer, tick)) WITHOUT ROWID"""

LAYER_STATS_SQL = """
SELECT layer, COUNT(*) AS n, AVG(c) AS mu, AVG(c * c) AS m2
FROM (SELECT layer, tick / :delta AS w, SUM(cnt) AS c
      FROM workload WHERE run_id = :run AND tick < :limit GROUP BY layer, w)
GROUP BY layer ORDER BY layer"""


def sql_init(conn: sqlite3.Connection) -> None:
    conn.execute(DDL)


def sql_store(conn: sqlite3.Connection, run_id: str, series: Dict[int, np.ndarray]) -> None:
    for layer, x in series.items():
        conn.executemany(
            "INSERT OR REPLACE INTO workload VALUES (?,?,?,?)",
            ((run_id, int(layer), int(t), float(c)) for t, c in enumerate(x)),
        )
    conn.commit()


def sql_layer_stats(conn: sqlite3.Connection, run_id: str, delta: int, n_ticks: int) -> Dict[int, Dict[str, float]]:
    """Per-layer window mean / sample variance / SCV / Fano computed entirely with SQL aggregates."""
    limit = (n_ticks // delta) * delta
    out = {}
    for layer, n, mu, m2 in conn.execute(LAYER_STATS_SQL, {"delta": delta, "run": run_id, "limit": limit}):
        var = (m2 - mu * mu) * n / (n - 1)
        out[layer] = {"n": n, "mu": mu, "var": var, "D": var / mu**2, "F": var / mu}
    return out


def sql_chain_metrics(conn: sqlite3.Connection, run_id: str, delta: int, n_ticks: int) -> List[Dict[str, float]]:
    """Layer-to-layer G, A, R from the SQL statistics."""
    s = sql_layer_stats(conn, run_id, delta, n_ticks)
    layers = sorted(s)
    rows = []
    for i in layers[1:]:
        up, dn = s[i - 1], s[i]
        rows.append({"layer": i, "G": dn["mu"] / up["mu"], "A": dn["var"] / up["var"], "R": dn["D"] / up["D"]})
    return rows


# --------------------------------------------------------------------------- online streaming estimator (O(1) Prometheus / eBPF)

'''Instead of waiting until the end of the day to count all the buckets, this keeps a live scoreboard that updates after every single tick!'''
class StreamingDispersionTracker:
    """
    O(1) online streaming dispersion estimator over per-tick counts.

    Maintains exponentially weighted estimates of mean, variance, SCV (D), Fano factor (F),
    and the cross-tier dispersion ratio R_stream using the EWMA mean/variance recurrence of
    Finch (2009). Also tracks the fan-out-adjusted ratio Rt_stream when cF2 is specified or estimated.
    O(1) state (four running moments) and O(1) time per tick. Detection latency is bounded below by
    the tick length and the EWMA time constant 1/alpha ticks. No eBPF or Prometheus integration
    exists in this repository.
    """

    def __init__(
        self,
        alpha: float = 0.05,
        eps: float = 1e-9,
        cF2: Optional[float] = None,
        auto_thinning: bool = False,
    ):
        """
        Args:
            alpha: Exponential decay factor. Effective window size is tau = 1/alpha ticks.
                   Default 0.05 corresponds to tau = 20 ticks.
            eps: Epsilon to prevent zero-division.
            cF2: Known fan-out SCV parameter for adjustment.
            auto_thinning: If True and cF2 is None, automatically estimates cF2 under Bernoulli thinning (G <= 1).
        """
        self.alpha = float(alpha)
        self.eps = float(eps)
        self.cF2 = cF2
        self.auto_thinning = auto_thinning
        self.t = 0
        self.mu_u = 0.0
        self.var_u = 0.0
        self.mu_d = 0.0
        self.var_d = 0.0

    def update(self, u_val: float, d_val: float) -> Dict[str, float]:
        """
        Ingest a single (upstream, downstream) tick observation in O(1) time.

        Returns current instantaneous dictionary of:
            - R_stream: Continuous unadjusted dispersion ratio D_d / D_u
            - Rt_stream: Continuous fan-out-adjusted dispersion ratio
            - G_stream: Continuous mean gain mu_d / mu_u
            - A_stream: Continuous raw variance amplification var_d / var_u
            - D_u, D_d: Upstream & downstream squared coefficients of variation
            - F_u, F_d: Upstream & downstream Fano factors
        """
        self.t += 1
        u = float(u_val)
        d = float(d_val)

        if self.t == 1:
            self.mu_u = u
            self.mu_d = d
            self.var_u = 0.0
            self.var_d = 0.0
        else:
            # Finch (2009) exponentially weighted variance recurrence:
            # var_t = (1 - alpha) * (var_{t-1} + alpha * delta^2) using pre-update delta
            delta_u = u - self.mu_u
            self.mu_u += self.alpha * delta_u
            self.var_u = (1.0 - self.alpha) * (self.var_u + self.alpha * delta_u * delta_u)

            delta_d = d - self.mu_d
            self.mu_d += self.alpha * delta_d
            self.var_d = (1.0 - self.alpha) * (self.var_d + self.alpha * delta_d * delta_d)

        # Dispersion metrics
        D_u = self.var_u / max(self.mu_u**2, self.eps)
        D_d = self.var_d / max(self.mu_d**2, self.eps)
        F_u = self.var_u / max(self.mu_u, self.eps)
        F_d = self.var_d / max(self.mu_d, self.eps)
        R_stream = D_d / max(D_u, self.eps)
        G_stream = self.mu_d / max(self.mu_u, self.eps)
        A_stream = self.var_d / max(self.var_u, self.eps)

        # Fan-out adjusted streaming ratio (Rt_stream)
        if self.cF2 is not None:
            denom_adj = 1.0 + (self.cF2 / max(F_u, self.eps))
            Rt_stream = R_stream / max(denom_adj, self.eps)
        elif self.auto_thinning:
            # Compound generation variance: (1-G)/G for thinning (G <= 1), (G-1)/G for geometric retries (G > 1)
            cF2_est = abs(1.0 - G_stream) / max(G_stream, self.eps)
            denom_adj = 1.0 + (cF2_est / max(F_u, self.eps))
            Rt_stream = R_stream / max(denom_adj, self.eps)
        else:
            Rt_stream = R_stream

        return {
            "R_stream": R_stream,
            "Rt_stream": Rt_stream,
            "G_stream": G_stream,
            "A_stream": A_stream,
            "D_u": D_u,
            "D_d": D_d,
            "F_u": F_u,
            "F_d": F_d,
            "mu_u": self.mu_u,
            "mu_d": self.mu_d,
            "var_u": self.var_u,
            "var_d": self.var_d,
        }


def streaming_dispersion(
    up_ticks: Iterable[float],
    dn_ticks: Iterable[float],
    alpha: float = 0.05,
    cF2: Optional[float] = None,
    auto_thinning: bool = False,
) -> Dict[str, np.ndarray]:
    """
    Run O(1) streaming dispersion tracker over complete series, returning time-series arrays.
    """
    tracker = StreamingDispersionTracker(alpha=alpha, cF2=cF2, auto_thinning=auto_thinning)
    records = []
    for u, d in zip(up_ticks, dn_ticks):
        records.append(tracker.update(u, d))

    out = {}
    for k in records[0].keys():
        out[k] = np.array([r[k] for r in records], dtype=float)
    return out

