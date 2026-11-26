# Human Decision & External Resource Requirements: 03_needs_human.md
**Project:** Bullwhip Database Research  
**Phase:** Setup & Verification (Step 0 & Step 1)  
**Status:** AWAITING USER INPUT / HARDWARE DECISIONS

---

## Items Requiring Human Input or Dedicated Hardware

### 1. Decision on BullwhipGuard Hardware Claims (ISSUE-09)
- **Problem:** The paper claims BullwhipGuard was evaluated on PostgreSQL 16 hardware, slashing variance by 70%--88%. However, `testbed/run_m2_matrix.py` only ran the 5 baseline policies, and `testbed/runs_m2/` contains zero BullwhipGuard runs.
- **Decision Needed from Author:**
  - **Option A (Execute on Testbed):** Add `bullwhip_guard` to `testbed/run_m2_matrix.py` and run it on the local Docker containers. Requires running new benchmarks.
  - **Option B (Transparent De-claiming):** Modify the Abstract, Introduction (§1.4), and Evaluation (§5.8) to state honestly that BullwhipGuard was evaluated in discrete-event simulation, while hardware experiments evaluated the 5 standard retry baselines.
- **Recommendation:** Option B for immediate accuracy and ethics compliance; Option A for future conference submission.

---

### 2. Decision on ACID Write Contention Artifacts (ISSUE-10)
- **Problem:** Section V-G claims real PostgreSQL hardware experiments on ACID write transactions (`SELECT FOR UPDATE`), reporting exact numbers (offered variance 62.8, +118% timeouts, 82% lock wait, 58% variance reduction). No execution logs or run folders exist for `write_oltp`.
- **Decision Needed from Author:**
  - **Option A (Execute Real Writes):** Update `run_m2_matrix.py` to run `txn_mode="write_oltp"` across multiple seeds on Docker.
  - **Option B (Reflect Simulation Scope):** Reframe Section V-G around the Python simulation results (`test_transactional_write_lock_contention` in `tests/test_m2_selfcheck.py`), removing the unverified hardware numbers.
- **Recommendation:** Option B for paper accuracy; Option A if Docker PostgreSQL can be run locally for 15 minutes.

---

### 3. Git Availability on Host Machine
- **Problem:** The host Windows environment does not have `git.exe` in the system `PATH`, and the workspace directory does not contain a `.git` metadata folder (it is an unversioned directory snapshot).
- **Decision Needed from Author:**
  - Can Git be installed via installer/winget, or should we track changes via file backups and `fix/01_changelog.md`?

---

### 4. Database Scale & Multi-Node Distributed Cluster (ISSUE-13, ISSUE-19)
- **Problem:** Reviewers R1 and R2 demanded testing on a multi-gigabyte TPC-C workload across replicated nodes (Patroni/Raft).
- **Reality:** Running a 50 GB TPC-C benchmark across 3 distributed database nodes requires dedicated multi-core server hardware with NVMe storage.
- **Action:** Document this honestly in the Limitations section of the paper as future systems engineering work.

---

### 5. Running Full T=12,288 M2 Simulation Grid Overnight
- **Status:** Phase 3 successfully executed the 5-seed grid at $T=4,096$ ticks (`results_v2/simulation/m2_results.md`).
- **If Author Desires Overnight $T=12,288$ Run (approx. 20–30 minutes):**
  ```bash
  python experiments/run_m2_matrix.py --seeds 101 102 103 104 105 --out-dir results_v2/simulation --fig-dir results_v2/figures
  ```

---

### 6. Executing Physical Hardware Testbed on Docker (PostgreSQL 16 + PgBouncer)
- **Status:** Docker daemon was unreachable during Phase 3. Real-stack results in `results_v2/realstack/` were aggregated directly from verified raw logs in `testbed/runs/` and `testbed/runs_m2/`.
- **To Execute Fresh Physical Benchmarks:**
  1. Start Docker Desktop on Windows.
  2. Launch containers: `cd testbed && docker compose up -d`
  3. Run M1 matrix: `python reproduce.py --testbed-m1`
  4. Run M2 matrix: `python reproduce.py --testbed-m2`
  5. Re-aggregate tables: `python reproduce.py --tables`

