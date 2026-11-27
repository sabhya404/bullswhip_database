"""
m2sim.py - Layered discrete-event simulator for Mechanism M2
(Rationing Games, Client Retry Cascades, and Metastable Overload).

Maps classical supply-chain rationing games (Lee et al. 1997, Theorem 2)
and retry amplification (Brooker 2015, Huang et al. OSDI '22) to multi-tier databases.

Pipeline Layers:
    Layer 0 (Clients): Fresh logical user arrivals per tick (Workload generator).
    Layer 1 (Offered): Total requests issued per tick (Fresh arrivals + Active retries).
    Layer 2 (Admitted): Requests entering the server queue (after admission / capacity checks).
    Layer 3 (Completed): Successfully executed statements released by the database engine.

Policies Evaluated:
    - fail_fast:           0 retries allowed. Failures dropped immediately (No variance amplification).
    - immediate:           Retry re-issued at the next tick (delay = 1 tick, the smallest delay the
                           tick model can express).
    - fixed:               Retries re-issued after fixed delay D ticks (Synchronized batch resonance).
    - exponential_jitter:  Exponential backoff with full jitter, integer delay in [1, min(D_max, D_0 * 2^(attempt-1))].
    - retry_budget:        Cumulative retry-ratio quota: retries issued so far <= beta * fresh requests seen
                           so far. This is NOT a token bucket (no refill rate, no bucket depth): quota unused
                           in quiet periods stays available and can be spent in one later burst.
    - load_shedding:       Static queue-threshold admission cutoff: rejects incoming offered attempts
                           (fresh and retries, terminally) whenever queue length >= load_shed_queue_limit.
    - bullwhip_guard:      Dispersion-damped leaky token-bucket retry budget: accrues dynamic_beta * fresh
                           tokens per tick (capped at capacity * guard_beta_max) where dynamic_beta is
                           lowered when a rolling windowed dispersion ratio R~ exceeds guard_target_rt.
    - breakwater / dagor / codel: simplified controllers *inspired by* those systems (credit AIMD on queue
                           length, probabilistic admission, sojourn head-drop). They are not the published
                           systems, and requests they reject are dropped terminally (no retry).

Timeout model: an attempt times out once, when the current tick reaches its deadline while it is still
queued. The client then gives up on that attempt (and may schedule a retry), but the attempt stays in the
server queue and is still served later; its completion is counted as wasted work, not as a success.
`lead_time_ticks` adds a fixed extra delay before every retry; it is not an information delay between tiers.
"""
from __future__ import annotations

import json
from collections import deque
from dataclasses import asdict, dataclass
from typing import Deque, Dict, List, Optional, Tuple

import numpy as np

import ampmetric as am
import ampsim as sim


LAYER_NAMES = {0: "clients", 1: "offered", 2: "admitted", 3: "completed"}


@dataclass
class Workload:
    kind: str = "stable"       # stable | random | periodic | trigger
    lam: float = 100.0         # mean requests per tick
    depth: float = 0.5         # modulation depth (random, periodic)
    rho: float = 0.9           # AR(1) persistence for 'random'
    period: int = 120          # ticks for 'periodic'
    write_ratio: float = 0.0   # fraction of requests that are exclusive writes (0.0 = read-only, >0 = mixed OLTP)
    n_keys: int = 50           # key footprint for row lock contention
    zipf_theta: float = 1.2    # Zipf access skew parameter for write keys (> 1.0 for numpy.random.zipf)
    # 'trigger' workload: rate lam, raised to trigger_lam during [trigger_start, trigger_end), then lam again
    trigger_start: int = 0
    trigger_end: int = 0
    trigger_lam: float = 0.0

    def rates(self, T: int, rng: np.random.Generator) -> np.ndarray:
        if self.kind == "stable":
            return np.full(T, self.lam)
        if self.kind == "trigger":
            r = np.full(T, self.lam)
            r[max(0, self.trigger_start):max(0, min(T, self.trigger_end))] = self.trigger_lam
            return r
        if self.kind == "random":
            x = sim.ar1(T, self.rho, np.sqrt(1 - self.rho**2), 0.0, rng)
            return self.lam * np.maximum(0.0, 1.0 + self.depth * x)
        if self.kind == "periodic":
            return self.lam * (1.0 + self.depth * np.sin(2 * np.pi * np.arange(T) / self.period))
        raise ValueError(f"Unknown workload kind: {self.kind}")


@dataclass
class RetryCfg:
    policy: str = "exponential_jitter"  # fail_fast | immediate | fixed | exponential_jitter | retry_budget | load_shedding | bullwhip_guard | breakwater | dagor | codel
    max_retries: int = 3                # max additional attempts (total attempts <= max_retries + 1)
    timeout_ticks: int = 4              # request times out if in queue/processing longer than this
    fixed_delay: int = 4                # ticks delay for 'fixed' policy
    backoff_base: int = 2               # D_0 for exponential backoff
    backoff_max: int = 20               # D_max for exponential backoff
    retry_budget_ratio: float = 0.10    # beta: max retries as fraction of fresh arrivals (retry_budget)
    load_shed_queue_limit: int = 150    # queue threshold for load_shedding policy (CoDel/early drop)
    lead_time_ticks: int = 0            # network transmission lead time L between tiers
    # BullwhipGuard Closed-Loop Controller parameters
    guard_window: int = 30              # rolling window of ticks for R~ estimation
    guard_beta_max: float = 0.25        # maximum retry budget under calm/low dispersion
    guard_beta_min: float = 0.02        # minimum emergency budget under severe resonance
    guard_kp: float = 0.60              # proportional damping gain
    guard_target_rt: float = 1.05       # setpoint target for dispersion ratio R~
    # Breakwater-inspired credit AIMD admission (Breakwater: Cho et al., OSDI '20)
    bw_target_sojourn: float = 1.0      # target queuing delay in ticks
    bw_credits_initial: int = 100       # initial credit pool limit
    # DAGOR Adaptive Load Shedding (SoCC '18)
    dagor_target_sojourn: float = 1.0   # target queuing delay threshold in ticks
    dagor_p_initial: float = 1.0        # initial admission probability
    # CoDel AQM Sojourn-Time Controller (CACM '12 / SEDA SOSP '01)
    codel_target_sojourn: int = 1       # sojourn target before head-of-line drop


@dataclass
class ServerCfg:
    capacity: int = 100                 # max requests processed per tick (C)
    base_latency: int = 1               # minimum ticks in service (>= 1)
    queue_limit: Optional[int] = None   # max queue size before drop; None = infinite FIFO


@dataclass
class RequestState:
    req_id: int
    attempt: int                        # 0 = initial, 1 = first retry, etc.
    arrival_tick: int                   # when this specific attempt entered offered stream
    original_tick: int                  # when the logical request first arrived
    timeout_deadline: int               # tick at which this attempt times out
    is_write: bool = False              # whether request holds an exclusive row lock
    key: int = 0                        # target key id for row lock contention


def simulate_m2(
    wl: Workload,
    retry: RetryCfg,
    server: ServerCfg,
    T: int,
    seed: int = 42,
) -> Dict[str, np.ndarray]:
    """
    Executes a high-fidelity discrete-event simulation of Mechanism M2 over T ticks.
    Returns per-tick layer counts, backlog, timeouts, and success metrics.
    """
    rng = np.random.default_rng(seed)
    rates = wl.rates(T, rng)
    fresh_arrivals = rng.poisson(rates).astype(np.int64)

    # Output arrays
    L0 = fresh_arrivals.copy()
    L1 = np.zeros(T, dtype=np.int64)      # Offered (fresh + retries)
    L2 = np.zeros(T, dtype=np.int64)      # Admitted to queue
    L3 = np.zeros(T, dtype=np.int64)      # Completed by server
    retries_issued = np.zeros(T, dtype=np.int64)
    timeouts_observed = np.zeros(T, dtype=np.int64)
    dropped_requests = np.zeros(T, dtype=np.int64)   # every drop/reject event, including queue-full rejects that are retried
    terminal_drops = np.zeros(T, dtype=np.int64)     # attempts after which the logical request is abandoned
    wasted_series = np.zeros(T, dtype=np.int64)      # completions of attempts whose client had already timed out
    backlog_series = np.zeros(T, dtype=np.int64)

    # In-flight queues
    # server_queue: FIFO of (req_id, attempt, arrival_tick, deadline, remaining_service, is_write, key),
    # always in admission order
    server_queue: Deque[Tuple[int, int, int, int, int, bool, int]] = deque()

    # scheduled_retries: dict mapping scheduled_tick -> List[RequestState]
    scheduled_retries: Dict[int, List[RequestState]] = {}

    req_id_counter = 0
    unique_requests_total = 0
    unique_requests_succeeded = set()
    # (req_id, attempt) of queued attempts whose client has already timed out; an attempt times out once
    timed_out_attempts: set = set()
    in_queue: set = set()                        # (req_id, attempt) currently in server_queue
    expiry: Dict[int, List[tuple]] = {}          # deadline tick -> attempts admitted with that deadline

    def admit(item: Tuple[int, int, int, int, int, bool, int]) -> None:
        # Every attempt admitted at tick t has deadline t + timeout_ticks and the queue stays in
        # admission order, so the attempts expiring at a tick are exactly that tick's bucket.
        server_queue.append(item)
        expiry.setdefault(max(item[3], t), []).append(item)
        in_queue.add((item[0], item[1]))

    # Retry budget tracking (cumulative quota for retry_budget; leaky token bucket for bullwhip_guard)
    total_fresh_seen = 0
    total_retries_allowed = 0
    retries_used = 0
    guard_bucket_cap = max(1.0, float(server.capacity) * retry.guard_beta_max)
    guard_tokens = guard_bucket_cap

    # Baseline Overload Controller States
    bw_credit_limit = retry.bw_credits_initial
    dagor_p = retry.dagor_p_initial

    for t in range(T):
        # 1. Gather fresh logical requests for this tick
        n_fresh = int(L0[t])
        total_fresh_seen += n_fresh
        offered_this_tick: List[RequestState] = []

        for _ in range(n_fresh):
            req_id_counter += 1
            unique_requests_total += 1
            is_w = bool(rng.random() < wl.write_ratio) if wl.write_ratio > 0.0 else False
            target_k = int((rng.zipf(wl.zipf_theta) - 1) % max(1, wl.n_keys)) if is_w else 0
            offered_this_tick.append(
                RequestState(
                    req_id=req_id_counter,
                    attempt=0,
                    arrival_tick=t,
                    original_tick=t,
                    timeout_deadline=t + retry.timeout_ticks,
                    is_write=is_w,
                    key=target_k,
                )
            )

        # 2. Gather scheduled retries arriving at tick t
        # Calculate dynamic BullwhipGuard adaptation if active
        dynamic_beta = retry.retry_budget_ratio
        if retry.policy == "bullwhip_guard":
            if t >= retry.guard_window:
                w0 = L0[t - retry.guard_window : t]
                w1 = L1[t - retry.guard_window : t]
                m0, v0 = float(np.mean(w0)), float(np.var(w0))
                m1, v1 = float(np.mean(w1)), float(np.var(w1))
                f0 = v0 / max(1e-6, m0)
                f1 = v1 / max(1e-6, m1)
                G_w = m1 / max(1e-6, m0)
                # Compound generation variance under Wald's identity:
                # F_null = G * F_up + sigma_K^2 / G
                # Thinning (G <= 1): sigma_K^2 = G(1 - G) ==> sigma_K^2 / G = 1 - G
                # Geometric retries (G > 1): sigma_K^2 = G(G - 1) ==> sigma_K^2 / G = G - 1
                # Unified closed form: sigma_K^2 / G = abs(1.0 - G_w)
                sigma2_K_over_G = abs(1.0 - G_w)
                denom = G_w * f0 + sigma2_K_over_G
                rt_obs = f1 / max(1e-6, denom) if denom > 1e-6 else 1.0

                if rt_obs > retry.guard_target_rt:
                    excess = rt_obs - retry.guard_target_rt
                    dynamic_beta = max(retry.guard_beta_min, retry.guard_beta_max - retry.guard_kp * excess)
                else:
                    dynamic_beta = retry.guard_beta_max
            else:
                dynamic_beta = retry.guard_beta_max
            guard_tokens = min(guard_bucket_cap, guard_tokens + n_fresh * dynamic_beta)

        # Update Breakwater (USENIX OSDI '20) credit limit via AIMD gradient
        if retry.policy == "breakwater":
            cur_sojourn = float(len(server_queue)) / max(1.0, float(server.capacity))
            if cur_sojourn <= retry.bw_target_sojourn:
                bw_credit_limit = min(int(server.capacity * 1.5), bw_credit_limit + max(1, int(server.capacity * 0.05)))
            else:
                gradient = min(1.0, (cur_sojourn - retry.bw_target_sojourn) / max(1e-3, cur_sojourn))
                bw_credit_limit = max(max(1, int(server.capacity * 0.1)), int(bw_credit_limit * (1.0 - 0.5 * gradient)))
        bw_credits_remaining = bw_credit_limit

        # Update DAGOR (SoCC '18) dynamic admission probability
        if retry.policy == "dagor":
            cur_sojourn = float(len(server_queue)) / max(1.0, float(server.capacity))
            if cur_sojourn > retry.dagor_target_sojourn:
                excess_ratio = min(2.0, (cur_sojourn - retry.dagor_target_sojourn) / max(1e-3, retry.dagor_target_sojourn))
                dagor_p = max(0.05, dagor_p - 0.05 * excess_ratio)
            else:
                dagor_p = min(1.0, dagor_p + 0.02)

        due_retries = scheduled_retries.pop(t, [])
        for ret in due_retries:
            # Check retry budget constraint if active
            if retry.policy == "retry_budget":
                allowed_quota = int(total_fresh_seen * retry.retry_budget_ratio)
                if retries_used < allowed_quota:
                    retries_used += 1
                    offered_this_tick.append(ret)
                    retries_issued[t] += 1
                else:
                    # Budget exhausted: drop retry
                    dropped_requests[t] += 1
                    terminal_drops[t] += 1
            elif retry.policy == "bullwhip_guard":
                # Adaptive leaky token-bucket retry budget; beta set from a 30-tick windowed dispersion estimate
                if guard_tokens >= 1.0:
                    guard_tokens -= 1.0
                    offered_this_tick.append(ret)
                    retries_issued[t] += 1
                else:
                    dropped_requests[t] += 1
                    terminal_drops[t] += 1
            else:
                offered_this_tick.append(ret)
                retries_issued[t] += 1

        L1[t] = len(offered_this_tick)

        # 3. Admission to Server Queue
        for req in offered_this_tick:
            if retry.policy == "load_shedding":
                # Static queue-threshold admission cutoff: terminal drop when backlog reaches threshold
                if len(server_queue) < retry.load_shed_queue_limit:
                    admit((req.req_id, req.attempt, req.arrival_tick, req.timeout_deadline, server.base_latency, req.is_write, req.key))
                    L2[t] += 1
                else:
                    dropped_requests[t] += 1
                    terminal_drops[t] += 1
            elif retry.policy == "breakwater":
                # Breakwater-inspired credit admission (cf. Cho et al., OSDI '20)
                if bw_credits_remaining > 0:
                    bw_credits_remaining -= 1
                    admit((req.req_id, req.attempt, req.arrival_tick, req.timeout_deadline, server.base_latency, req.is_write, req.key))
                    L2[t] += 1
                else:
                    # Excess load shed due to credit exhaustion; terminal (no retry is scheduled)
                    dropped_requests[t] += 1
                    terminal_drops[t] += 1
            elif retry.policy == "dagor":
                # DAGOR-inspired probabilistic admission (cf. Zhou et al., SoCC '18)
                if rng.random() < dagor_p:
                    admit((req.req_id, req.attempt, req.arrival_tick, req.timeout_deadline, server.base_latency, req.is_write, req.key))
                    L2[t] += 1
                else:
                    # Rejected by the admission gate; terminal (no retry is scheduled)
                    dropped_requests[t] += 1
                    terminal_drops[t] += 1
            elif server.queue_limit is not None and len(server_queue) >= server.queue_limit:
                # Queue full: dropped at boundary
                dropped_requests[t] += 1
                # If retry allowed, schedule retry
                if req.attempt < retry.max_retries and retry.policy != "fail_fast":
                    _schedule_next_retry(req, retry, t, scheduled_retries, rng)
                else:
                    terminal_drops[t] += 1
            else:
                # Admitted to server queue: (req_id, attempt, arrival_tick, deadline, rem_svc, is_write, key)
                admit((req.req_id, req.attempt, req.arrival_tick, req.timeout_deadline, server.base_latency, req.is_write, req.key))
                L2[t] += 1

        # 4. Check for Timeouts in Server Queue
        # Timed-out attempts are flagged but NOT removed from the server queue: the server
        # keeps working on them (wasted work), the mechanism behind metastable failures
        # (Bronson et al., HotOS '21; Huang et al., OSDI '22). Each attempt times out exactly
        # once; the flag persists until the attempt leaves the queue.
        for item in expiry.pop(t, []):
            rid, att, arr_t, deadline, rem_svc, is_w, k = item
            if (rid, att) in in_queue and (rid, att) not in timed_out_attempts:
                # Timed out from the client's perspective
                timeouts_observed[t] += 1
                timed_out_attempts.add((rid, att))
                if att < retry.max_retries and retry.policy != "fail_fast":
                    req_state = RequestState(
                        req_id=rid,
                        attempt=att,
                        arrival_tick=arr_t,
                        original_tick=arr_t,
                        timeout_deadline=deadline,
                        is_write=is_w,
                        key=k,
                    )
                    _schedule_next_retry(req_state, retry, t, scheduled_retries, rng)
                else:
                    dropped_requests[t] += 1
                    terminal_drops[t] += 1

        # 5. Server Processing (FIFO with Row Lock Contention, up to capacity C)
        completed_this_tick = 0
        wasted_this_tick = 0  # completions of already-timed-out requests
        rem_cap = server.capacity
        kept: List[Tuple[int, int, int, int, int, bool, int]] = []  # head items that stay queued, in order
        locked_keys_this_tick = set()
        # CoDel test uses the queue length at the start of service. Arrival ticks are non-decreasing
        # along the queue, so the items it drops form a prefix of the queue.
        codel_active = retry.policy == "codel" and len(server_queue) > server.capacity

        while server_queue:
            rid, att, arr_t, deadline, rem_svc, is_w, k = server_queue[0]
            # CoDel AQM: Drop head-of-line packet if sojourn exceeds target under queue congestion (Nichols & Jacobson, CACM '12)
            if codel_active:
                if (t - arr_t) > retry.codel_target_sojourn:
                    server_queue.popleft()
                    dropped_requests[t] += 1
                    in_queue.discard((rid, att))
                    if (rid, att) in timed_out_attempts:
                        # the client already gave up on this attempt (counted when it timed out)
                        timed_out_attempts.discard((rid, att))
                    else:
                        # AQM early drop sheds excess sojourn delay; terminal (no retry injection)
                        terminal_drops[t] += 1
                    continue
                codel_active = False

            if rem_cap <= 0:
                # Capacity used up: the rest of the queue waits unchanged.
                break

            item = server_queue.popleft()
            # If request is a write and the key is already locked by an active write this tick, it is blocked
            if is_w and k in locked_keys_this_tick:
                kept.append(item)
                continue

            if is_w:
                locked_keys_this_tick.add(k)
            rem_svc -= 1
            rem_cap -= 1
            if rem_svc <= 0:
                # Completed execution
                in_queue.discard((rid, att))
                if (rid, att) in timed_out_attempts:
                    # Client already timed out on this attempt: WASTED WORK.
                    # Server capacity was consumed but no client benefits.
                    timed_out_attempts.discard((rid, att))
                    wasted_this_tick += 1
                else:
                    completed_this_tick += 1
                    unique_requests_succeeded.add(rid)
            else:
                kept.append((rid, att, arr_t, deadline, rem_svc, is_w, k))

        server_queue.extendleft(reversed(kept))
        L3[t] = completed_this_tick  # only successful (non-wasted) completions
        wasted_series[t] = wasted_this_tick
        backlog_series[t] = len(server_queue)

    success_rate = len(unique_requests_succeeded) / max(1, unique_requests_total)
    mean_attempts = float(np.sum(L1)) / max(1, np.sum(L0))

    return {
        "L0": L0,
        "L1": L1,
        "L2": L2,
        "L3": L3,
        "retries": retries_issued,
        "timeouts": timeouts_observed,
        "dropped": dropped_requests,
        "terminal_drops": terminal_drops,
        "wasted": wasted_series,
        "backlog": backlog_series,
        "success_rate": np.array([success_rate]),
        "mean_attempts": np.array([mean_attempts]),
        "total_unique": np.array([unique_requests_total]),
        "total_succeeded": np.array([len(unique_requests_succeeded)]),
    }


def _schedule_next_retry(
    req: RequestState,
    retry: RetryCfg,
    current_tick: int,
    scheduled_retries: Dict[int, List[RequestState]],
    rng: np.random.Generator,
):
    """Calculates backoff delay and schedules the retry into the future."""
    next_attempt = req.attempt + 1
    if retry.policy == "immediate":
        delay = 1
    elif retry.policy == "fixed":
        delay = max(1, retry.fixed_delay)
    elif retry.policy in ("exponential_jitter", "retry_budget", "load_shedding", "bullwhip_guard", "breakwater", "dagor", "codel"):
        # Full jitter: Uniform(0, min(D_max, D_0 * 2^(k-1)))
        max_backoff = min(retry.backoff_max, retry.backoff_base * (2 ** (next_attempt - 1)))
        delay = int(rng.integers(1, max(2, max_backoff + 1)))
    else:
        # Unknown or fail-fast
        return


    retry_tick = current_tick + delay + retry.lead_time_ticks
    new_req = RequestState(
        req_id=req.req_id,
        attempt=next_attempt,
        arrival_tick=retry_tick,
        original_tick=req.original_tick,
        timeout_deadline=retry_tick + retry.timeout_ticks,
        is_write=req.is_write,
        key=req.key,
    )
    scheduled_retries.setdefault(retry_tick, []).append(new_req)


def theoretical_retry_multiplier(failure_prob: float, max_retries: int) -> float:
    """
    Closed-form geometric retry multiplier:
    Sum_{k=0}^{max_retries} p^k = (1 - p^(a+1)) / (1 - p)
    where a = max_retries, and total attempts = a + 1.
    """
    p = failure_prob
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return float(max_retries + 1)
    a = max_retries + 1
    return (1.0 - p**a) / (1.0 - p)
