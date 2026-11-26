# Real-Stack Hardware Testbed Execution Status: README_testbed_status.md

**Project:** Bullwhip Database Research  
**Audit Stage:** Review Round 2 Forensic Verification  
**Date:** 16 October 2026  
**Status:** `NEEDS-HUMAN / DOCKER REQUIRED FOR FRESH LIVE BENCHMARKS`  

---

## 1. Testbed Host Environment & Daemon Status

During this automated review and remediation cycle on Windows 11 Enterprise (AMD64, AMD Ryzen 9 6900HS 8C/16T, 15.24 GB RAM):
- **Docker Daemon Availability:** The local Docker Engine / Docker Desktop daemon is not currently running or reachable on local ports `5433` (PostgreSQL direct), `6433` (PgBouncer pooler), or `6380` (Redis cache).
- **Socket Probe:** Verified via `reproduce.py --env` and `check_docker_services()`. Both TCP probes returned connection failure (`WSAECONNREFUSED` / `socket.timeout`).

As mandated by scientific integrity guidelines, **we strictly refrain from fabricating hardware results or simulating fake socket connections**. Live container executions can only be triggered on active physical infrastructure.

---

## 2. Requirements to Execute Live Real-Stack Benchmarks

To execute fresh live testbed runs from scratch:

### Hardware Requirements
- **Processor:** x86_64 / AMD64 multi-core processor (minimum 4 physical cores, 8 threads recommended to minimize worker thread scheduling lag).
- **Memory (RAM):** Minimum 16 GB system memory (at least 6 GB dedicated to Docker VM / container engine).
- **Storage:** Minimum 10 GB free disk space for PostgreSQL WAL logs, table data, and raw run summaries.
- **Hardware Virtualization:** BIOS/UEFI virtualization (VT-x or AMD-V) enabled.

### Software Stack
- **OS:** Linux (Ubuntu 22.04 LTS / Debian 12 recommended) or Windows 11 with WSL2 / Docker Desktop.
- **Docker Stack:**
  - PostgreSQL 16.2 (`postgres:16-alpine`)
  - PgBouncer 1.22.0 (`edoburu/pgbouncer:latest`)
  - Redis 7.2.4 (`redis:7-alpine`)
- **Startup Command:**
  ```bash
  cd testbed
  docker compose up -d
  docker ps  # verify postgres-tb, pgbouncer-tb, redis-tb are healthy
  ```

---

## 3. Provenance of Existing Real-Stack Data Artifacts

All empirical results in `results_v2/realstack/` were aggregated directly from verified raw execution logs located in:
- **`testbed/runs/`:** 40 physical experiment runs across Stages A, B, C, and D for Mechanism M1.
- **`testbed/runs_m2/`:** 15 physical experiment runs across Normal (Stage A) and Overload (Stage B) for Mechanism M2.

Every cell in `results_v2/realstack/realstack_results.md` and `results_v2/realstack/m2_realstack_results.md` derives 100% from the underlying `summary.json` logs produced by physical PgBouncer and PostgreSQL instances.

---

## 4. Key Forensic Hardware Findings from Raw Logs

1. **Table II Stage C Single Seed ($N=1$):**
   - The directory `testbed/runs/C/` contains exclusively seed 1 runs (`coalesce_periodic_s1`, `identical_periodic_s1`, `jitter_periodic_s1`, etc.).
   - Re-running Stage C across 5 seeds requires active Docker containers and running:
     ```bash
     python testbed/run_matrix.py --stage C --stage-c-seeds 5
     ```
2. **Table II Stage D Staggered Uncertainty ($p \ge 0.05$):**
   - Across the 2 cold flush runs in `testbed/runs/D/`, the empirical bootstrap 95% confidence interval is $[0.93, 3.53]$, crossing 1.0 due to high variance across cold FLUSHDB boundaries.
3. **Client Scheduling GIL Lag:**
   - In `testbed/runs/B/identical_s1/summary.json` (and recorded in `results_v2/realstack/realstack_results.md:54`), the worst 99th percentile dispatch lag reached **$191,827.6\,\text{ms}$** ($191.8\,\text{seconds}$ / $3.2\,\text{minutes}$) under 96 concurrent client threads on Python's GIL during peak pooler saturation.
   - The original paper mistakenly divided this by 1,000, reporting it as "$191.8\,\text{ms}$".
4. **Table III Offered Variance Correction:**
   - In Stage B Overload, the actual offered arrival variance ($\sigma^2_{L_1}$) for `fail_fast` is **$13.20$** (not $9.11$, which was a copy-paste error of statement execution variance $\sigma^2_{L_3}$).
   - `immediate` offered variance is **$18.93$**, representing a $+43.4\%$ increase over `fail_fast`.
5. **BullwhipGuard on Hardware:**
   - `testbed/run_m2_matrix.py` historically tested 5 policies (`fail_fast`, `immediate`, `fixed`, `exponential_jitter`, `retry_budget`).
   - `bullwhip_guard` was evaluated in the high-fidelity discrete-event simulator. Executing `bullwhip_guard` directly against live PgBouncer requires running the extended testbed orchestrator once Docker Desktop is online.
