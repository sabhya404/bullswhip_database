# 11 — Upgrade scope (Round 3, Phase 9)

- **Goal:** turn the one solid asset (the M1 real-stack study and the R̃ normalisation) into a VLDB-grade paper ("Paper A").
- **M2 moves to "Paper B"** for later.
- Efforts assume one author with the existing Docker testbed. The dates are a plan, not a promise.

## 1. Upgrade levers
| Lever | What | Fixes | Effort | Expected effect |
|---|---|---|---|---|
| **U1 Integrity reset** | Re-download every BibTeX entry from DBLP or the publisher. Remove uncited and wrong entries. Add an AI-use statement. Remove "DRAFT" text, "prove", "Supremacy", "violently". | R3-006, R3-009, 01 | 1–2 days | Removes desk-reject and ethics risk. **Mandatory.** |
| **U2 One-command provenance** | Tag the code. Fix `run_m1_matrix.py:281` and `reproduce.py --figures`. Add a script that writes every paper number into a `numbers.tex` macro file. Publish GitHub + Zenodo with a LICENSE. | R3-041/046/047/055, 05 | 2–3 days | Reproducibility 2 → 4. Needed for the PVLDB artifact requirement. |
| **U3 Narrow the paper (split)** | Paper A = M1 + R̃ + Theorem 1 + real stack. Remove M2, BullwhipGuard, the write path and Theorem 3 (they go to Paper B). Rewrite the contributions to 3–4 claims. | CL-15–26, R3-045, 04 R11 | 3–4 days of writing | Removes most FATAL/MAJOR issues in one step. |
| **U4 Real-stack rigour** | ≥ 5 seeds for every Stage A–D cell. Fix the Stage A lag (asyncio or multi-process load generator). Report ρ, p50/p99 latency and backlog next to variance. Pin PgBouncer/Redis/PG versions and record them in run meta. | CL-03, CL-05, 03 §3–§5 | 1–1.5 weeks (about 90 min per M1 matrix pass) | Experimental rigour 1 → 3. Pre-empts R4. |
| **U5 Theorem 1 done properly** | State the assumptions (on-demand renewal, Zipf s, L_f, phase diffusion). Prove the sign of the cross-spectrum, or downgrade it to a proposition with a simulation sweep over s ∈ {0.8, 1.0, 1.2, 1.5, 2.0} and key counts. Fix Theorem 2 (Var = Θ) or merge it into a remark citing Vattani. | CL-04, CL-35, CL-37 | 1–2 weeks (proof risk) | Gives the paper its one technical result. |
| **U6 Real DB workload** | Replace `pg_sleep` with real queries: a YCSB/TPC-C-like read path on ≥ 1M rows with cache-miss queries doing real index/heap I/O. Repeat the M1 matrix. | R2-08, R1, CL-40 | 1–2 weeks | Significance 2 → 3 for a DB audience. |
| **U7 Positioning** | Related work: Heiss & Wagner '91, Mönkeberg & Weikum '92, Bouncer SIGMOD'24, Vattani '15, Nishtala '13 leases, Lindner '10, arXiv 2608.25403, metastability models. Say R̃ is a thinning-normalised Fano factor and claim it as a *tool*, not a theorem. | 10 N3–N5 | 2 days | Removes "missing prior art" rejects. |
| **U8 Paper B (M2), later** | Build a valid overload testbed: load-dependent latency, server keeps working on cancelled work, same statement on retry, transient trigger then removal. Add Envoy-style budgets, SRE adaptive throttling and real Breakwater/Protego as baselines. Run BullwhipGuard on hardware. | R3-045, R3-053, CL-22–28 | 6–10 weeks | Makes M2 publishable at NSDI/SoCC. |

## 2. Minimum set vs stretch set
- **Minimum set (needed for any submission of Paper A):** U1 + U2 + U3 + U4 + U7, plus the Theorem 2 fix from U5.
  - Theorem 1 is stated as an empirically supported proposition with the s-sweep.
  - About 4–5 weeks of work.
  - Expected VLDB acceptance: about **8–12%**.
- **Stretch set:** minimum + full U5 proof + U6 real workload.
  - About 7–9 weeks.
  - Expected VLDB acceptance: about **15–20%** (near the base rate). The ceiling is set by modest technical novelty (10 N5).

## 3. Timeline against real deadlines
PVLDB Vol. 20 deadlines (checked 16 Oct 2026): monthly on the 1st, abstract on the 25th of the previous month, last one 1 Mar 2027.

| Week (from 19 Oct 2026) | Work | Checkpoint |
|---|---|---|
| W1 (19–25 Oct) | U1 integrity reset; U2 harness fixes; answer Q1–Q7 | **Skip** the 25 Oct / 1 Nov PVLDB deadline (NO-GO, 08) |
| W2–W3 (26 Oct–8 Nov) | U3 split and rewrite; U7 related work; PVLDB template | ICDE 11 Nov: **skip** |
| W4–W5 (9–22 Nov) | U4 real-stack re-runs (≥ 5 seeds, Stage A fixed) | Skip 1 Dec PVLDB |
| W6–W7 (23 Nov–6 Dec) | U5 Theorem 1 sweep (and proof attempt); Theorem 2 fix | Decide minimum vs stretch by 6 Dec |
| W8–W10 (7–27 Dec) | U6 real workload (stretch) or polishing (minimum) | Skip 1 Jan PVLDB unless the minimum set is complete and verified |
| W11–W14 (28 Dec–24 Jan) | Internal review against 08 §3 exit criteria; clean-checkout reproduction | **Abstract 25 Jan 2027 → paper 1 Feb 2027 (PVLDB)** |
| Fallback | Any exit criterion fails | **1 Mar 2027** (last Vol. 20 deadline). Otherwise target VLDB 2028 (Vol. 21, UNVERIFIED dates). |
| Paper B | U8 from Feb 2027 | SoCC 2027 (CFP not yet published; UNVERIFIED) or NSDI '28 |

## 4. Do NOT do
- **Do not submit the current version anywhere** that triggers an embargo or a public record (PVLDB one-year embargo).
- Do not "fix" references by hand-editing author lists. Regenerate them from DBLP.
- Do not reuse Table III or any number without a raw file in the artifact. Do not reconstruct lost `runs_m2` data from the prose reports.
- Do not keep BullwhipGuard as a contribution unless it beats Envoy-style budgets and adaptive throttling on hardware.
- Do not call simulated results "real", "hardware" or "40P01/40001".
- Do not tune the analysis after seeing results and call it "pre-registered". Disclose amendments (CL-08).
- Do not add more policies, theorems or contributions. The paper needs fewer, verified claims.
- Do not omit regimes or stages where the hypothesis fails (Stage A, stable regime). Report them.
- Do not rely on the fix logs (`fix/`) as evidence. Every fix must be re-checked against code and raw data (06 §3).
- Do not submit to ICDE 11 Nov 2026 as a "quick backup". The same defects apply.
