# 05 — Code and artifact audit (Round 3)

Scope:
- Read: `src/m2sim.py`, `src/ampmetric.py`, `testbed/tb.py`, `testbed/tb_m2.py`, `testbed/docker-compose.yml`, `testbed/aggregate_m2.py`, `experiments/run_m1_matrix.py`, `reproduce.py`.
- All executions were run in the scratch copy `scratchpad/repo/`. `diff -rq` confirmed that its `src/`, `testbed/` and `experiments/` are identical to the repo (E18).
- No project file was modified.
- Secrets: `tb_m2.py:92` contains a hard-coded PgBouncer admin DSN with a password literal. The value is **not reproduced here**.

## 1. Findings table
| File:Line | Function | Issue | Severity | Effect on paper | Fix |
|---|---|---|---|---|---|
| `src/m2sim.py:283–306` | `simulate_m2` | Timed-out requests are **removed from the server queue** before service. The server never spends capacity on work whose client has already given up, so there is no wasted work. Throughput is always min(λ_eff, C). | **FATAL** (for M2 claims) | Goodput collapse, and therefore metastability, cannot occur. Success ≈ C/λ = 66.7% for *every* policy at λ = 150 (re-run E19, §2). "Metastable overload" and the BullwhipGuard goodput comparison cannot be tested in this model. | Keep timed-out requests in the queue until served (server-side work continues after client timeout), or add a cancel-latency. Then show a trigger→removal→sustained-collapse experiment. |
| `src/m2sim.py:174–198` | `simulate_m2` (bullwhip_guard) | The guard's input is a 30-tick `np.var` (ddof = 0) window on raw L0/L1. It is **not** the `StreamingDispersion` estimator of §III (`ampmetric.py:331+`) that the paper says drives it. | MAJOR | Paper/code mismatch on the headline mechanism (CL-23). | Use `StreamingDispersion` in the controller, or describe the code accurately. |
| `src/m2sim.py:222–239` | `simulate_m2` | Both "retry_budget" and "bullwhip_guard" use `int(total_fresh_seen*beta)`. This is a **lifetime cumulative quota**, not a token bucket (the comment at :232 says "Adaptive Token Bucket"). Early unused budget banks up and can be spent in a later burst. | MAJOR | "Token bucket" claim is false (CL-15). The guard's adaptive β is applied to a lifetime count, so a β change acts only slowly. | Implement a real token bucket (refill rate β·fresh, capacity cap), as in Envoy/Finagle. |
| `src/m2sim.py:255–271, 316–320` | breakwater / dagor / codel | Baselines drop **terminally**: no retry is scheduled (:262–263, :270–271, :318–320). Queue-full drops in other policies *do* schedule a retry (:276–277). The baselines also share credits between fresh and retry traffic and use a 1-tick "sojourn" proxy = queue/C. | MAJOR | The baselines are not the published systems (Breakwater = per-client credits plus demand speculation; DAGOR = business/user priority). Comparisons are apples-to-oranges (CL-28). | Use the published artifacts, or name them "credit-AIMD", "probabilistic-admit", "sojourn-drop" and drop the system names. |
| `src/m2sim.py:75, 200, 256` | comments | Breakwater is attributed to "USENIX ATC '20". It is OSDI '20. | MINOR | Same error as the .bib (R3-006). | Fix. |
| `src/m2sim.py:16, 373–374` | `_schedule_next_retry` | The docstring says immediate retry has "0 delay"; the code uses `delay = 1` tick (100 ms at the paper's tick). | MINOR | "Immediate" really means a 1-tick-delayed retry. | Fix doc or code. |
| `src/m2sim.py:386` | `_schedule_next_retry` | `lead_time_ticks` is simply added to the retry delay. "Lead time" therefore means extra backoff, which spreads retries out. | MAJOR | Explains why variance *falls* as L rises in `sensitivity_results.md:29–35`. This contradicts the paper's Chen-style "lead time amplifies" claim (CL-21). | Model lead time as information delay in the controller (Chen et al.), not as extra backoff. |
| `src/m2sim.py:272–277` | `simulate_m2` | A queue-full drop increments `dropped_requests` *and* schedules a retry. | MINOR | The "dropped" counter overstates terminal drops. | Count terminal drops separately. |
| `src/m2sim.py:312, 323` | `simulate_m2` | Row locks last only within one tick, and `base_latency = 1`. A write never holds a lock across ticks, so there is no lock-wait chain. | MAJOR | "Row-lock contention / deadlock" results (write path, CL-24–26) are an artifact of the per-tick key set, not of 2PL. | Hold locks for the service duration and model lock queues. |
| `src/m2sim.py:399–411` | `theoretical_retry_multiplier` | The formula is correct (Σ_{k=0}^{a} p^k), but its variable `a = max_retries + 1` conflicts with `ampmetric.retry_mean_gain` (`:229–233`, a = attempts) and with the paper's a^r vs (a+1)^r. | MINOR | CL-43. | One notation. |
| `testbed/tb_m2.py:315` | `handle_request` | Retries are redrawn as heavy with probability 0.15 (first attempt 0.20). A heavy query (120 ms) always exceeds the 80 ms `statement_timeout`. | **FATAL** (for Table III / Fig. 4) | Failure probability is **load-independent**. Retries cannot overload the DB into further failures, so no retry-feedback loop exists. Any "retry storm" is a coin flip, not a cascade (03 §5). | Make latency load-dependent (real CPU/IO work, real contention); keep the same query on retry. |
| `testbed/tb_m2.py:305–312` | `handle_request` | The Layer-1 ("offered") and Layer-2 ("pooler") timestamps are taken back-to-back in the client thread, microseconds apart. Layer 2 does **not** measure PgBouncer. | MAJOR | Any per-tier "pooler" dispersion in M2 is identical to Layer 1 by construction. | Timestamp after `get_pg_conn()` returns a server connection, or read PgBouncer `SHOW STATS`. |
| `testbed/tb_m2.py:240–241` | `get_dynamic_bullwhip_beta` | The 2-s window takes L0 events from the last 300 and L1 events from the last 500 entries of an interleaved 4-layer log. At tens of req/s these tails span **different** time spans. | MAJOR | G_w = m1/m0 and R̃ in the real-stack guard are biased, so the guard's real-stack behaviour is not the intended controller. | Keep per-layer deques with timestamps; filter by time only. |
| `testbed/tb_m2.py:89, 231, 316–317` | runner | One `np.random.Generator` is shared by 64 threads without a lock. Results depend on thread scheduling. | MINOR | "Seeded" real-stack runs are not reproducible even in principle. | Per-thread generators seeded from (seed, req_id). |
| `testbed/tb_m2.py:349–351` | `handle_request` | Any other exception silently `break`s. It is counted as neither a success nor a timeout. | MINOR | Connection errors are hidden in success-rate denominators. | Count and report them. |
| `testbed/tb_m2.py:136–138` + `docker-compose.yml:32` | `get_pg_conn` | A session-level `SET statement_timeout` is issued through PgBouncer in `POOL_MODE: transaction`. The setting attaches to whichever server connection ran it. It works here only because every client sets the same value. | MINOR | Fragile; it would break with mixed timeouts. | Set it per role/database (`ALTER ROLE … SET`) or `SET LOCAL` inside a transaction. |
| `testbed/docker-compose.yml:24` | — | `edoburu/pgbouncer:latest` is unpinned. The paper says PgBouncer 1.22; `aggregate_m2.py:63` hard-codes "1.26" in the report header. | MINOR | Version claim unverifiable (CL-41). | Pin the image digest; record `SHOW VERSION` into the run meta. |
| `testbed/tb.py:164–174` | `compute_ttl` | "staggered" only staggers the **warm-up** expiry (`:262`). On refill it returns the plain R (same as identical), so phases then drift with miss timing. | MAJOR (disclosure) | This is the actual mechanism behind "Zipf inversion". It must be described, otherwise readers assume a maintained stagger schedule (slot does that). | State it explicitly. Add a "staggered-renewing" variant. |
| `testbed/tb.py:113–118` | `SingleFlight.execute` | The cleanup `threading.Timer(0.1, pop key)` can delete the result of a **newer** leader for the same key. A follower then gets `(0.0, "")`. One timer thread is created per miss. | MINOR | No effect on the layer counts (followers do not log L3); payload correctness only. | Store per-call result objects instead of per-key. |
| `testbed/tb.py:224–227` | `handle_request` (XFetch) | p = exp(−remaining/δ) with a fixed δ = 0.15 s (`:51`). This matches Vattani with β = 1, but δ is not the measured recompute time. | MINOR | XFetch is not tuned; the baseline is weaker than it could be. | Set δ = observed DB latency; sweep β. |
| `src/ampmetric.py:129` | `bootstrap_ci` | `rng` defaults to an unseeded generator. Callers in `analyze_pair` pass one (`:159`), but direct callers get irreproducible CIs. | MINOR | — | Require `rng`. |
| `src/ampmetric.py:46` vs `src/m2sim.py:178–179` | — | ddof = 1 in the metric, ddof = 0 in the guard. | MINOR | Small inconsistency. | Unify. |
| `src/ampmetric.py:331–336` | `StreamingDispersion` docstring | Says "eBPF / Prometheus compatible". There is no eBPF or Prometheus code anywhere in the repo. | MAJOR (claim) | CL-30. | Remove, or implement and evaluate. |
| `experiments/run_m1_matrix.py:277–282` | `main --report-only` | `open(md_path,"w").write(open(md_path).read())` **truncates the file before reading it**, so `m1_results.md` becomes empty. The JSON `d` is loaded and never used, and no figure is produced. | **MAJOR** (artifact) | Reproduced: after `reproduce.py --figures`, scratch `results/simulation/m1_results.md` = **0 bytes** (committed: 12,842 bytes) (E20). Figure 1 is **not** regenerated (mtime unchanged). | Regenerate md and figure from the JSON. |
| `reproduce.py:157–174` | `run_figures` | It calls `aggregate_m2.py`, which rewrites `results/realstack/m2_realstack_results.md` from `testbed/runs_m2` (only stages A, B). The committed Table III is replaced by a different table (diff E20). | **MAJOR** (artifact) | An AE reviewer following README §4 destroys the paper's Table III and sees different numbers (03 §1). | Fail loudly if the raw runs are missing; never overwrite committed tables by default. |
| repo root | — | No `LICENSE`. Not a git repo. No DOI or archive. | MAJOR (AE) | PVLDB availability badge needs a public, licensed artifact. | Add a LICENSE; publish to GitHub + Zenodo. |
| `README.md:365` | — | Says "205 automated assertions"; `run_tests.py` gives 206 PASS. README `:367` says `--sim-m2` takes "~2.5 min"; it measured **6 min 04 s** for 3 seeds (E19). | MINOR | Credibility. | Regenerate the README numbers. |
| `results/realstack/*.md` | — | Committed files have CRLF line endings; regenerated files have LF. The content is identical. | INFO | Supports the claim that the real-stack aggregation was run on Windows (CL-09). | — |

## 2. Re-run of the M2 simulation (03 §2a feed)
- `experiments/run_m2_matrix.py`, default seeds 101–103, in scratch `p4/m2sim3` (E19). Run time 362.8 s.
- Result: **does not match** `results/simulation/m2_results.md`. All 46 table rows differ.
  - Example: fail_fast/stable/λ = 60 Var L1 = 59.2 ± 0.9 (re-run) vs 60.8 (committed). The committed file has no ± column, so it was produced by an older code version.
- Selected cells (λ = 150, Var L1):
  - immediate/periodic: **22,972.1 ± 118.9**
  - fail_fast/periodic: 1,942.3 ± 8.7
  - retry_budget/periodic: 2,717.8 ± 5.6
  - retry_budget/stable: 180.1 ± 2.4
  - Paper: 23,045 / 1,956 / 2,738 / 183. **Still no match.**
- Success rate at λ = 150 is 66.2–67.6% for **every** policy. This confirms the no-wasted-work issue above.
- 5-seed re-run (101–105, 607 s): **identical** to `results_v2/simulation/m2_results.md` apart from line endings (E22; 03 §2a).

## 3. Main-figure reproduction (README §4)
| Figure | Command | Result |
|---|---|---|
| **Fig. 3 (realstack_curves.png)** | `python reproduce.py --figures` (scratch) | **Reproduced pixel-identical** to the committed PNG (810×2700×4, max abs diff 0.0). Table II md/JSON are also identical apart from CRLF (E20). |
| Fig. 1 (m1_curves.png) | same | **Not regenerated** (the `--report-only` bug); `m1_results.md` was truncated to 0 bytes. |
| Fig. 4 (m2_realstack_curves.png) | same | Regenerated from `runs_m2` (stages A/B only). This is not the committed Table III data (03 §1). |

## 4. Verdict
- **M1 real-stack pipeline:** sound, reproducible end-to-end from raw counts. This is the artifact's strongest part.
- **M2 simulator and testbed:** they cannot exhibit the phenomenon they claim to study:
  - no wasted work (sim);
  - load-independent failures (testbed);
  - the "pooler" layer is not measured;
  - the guard input in the testbed is biased.
- **Reproduction harness:** destructive (it truncates or overwrites committed results). It would fail Artifact Evaluation as is.
