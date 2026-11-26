# 06 — Verification of earlier rounds (Round 3, Phase 7)

- Earlier rounds were read **only now** (Phase 7): `review/` (Round 1), `review_v2/` (Round 2), `fix/` (author fix log).
- A fix counts only if code, raw data or the current paper (`docs/paper/paper_unified_anonymized.tex`) shows it (rule 6).
- Earlier verdicts: Round 1 = unanimous Strong Reject, 0.0% (`review/04_meta_review.md:40`). Round 2 = unanimous Reject, 2.0% (`review_v2/04_meta_review.md:47`).

## 1. Fix claims vs evidence (`fix/00_issue_tracker.md`)
| ID | Fix claimed | Evidence checked (R3) | R3 verdict |
|---|---|---|---|
| ISSUE-01 | Stage C seeds 2 → 1 | Paper `:319` "Identical TTL & 1"; Table II regenerated exactly (03 §1) | **VERIFIED** |
| ISSUE-02 | CI restored to [0.93, 3.53] | Paper `:316`; regenerated value identical (03 §1, E20) | **VERIFIED** |
| ISSUE-03 | Table III fail_fast offered var 13.20 | Paper `:374` shows 13.20 / 9.11. The raw files that would support it no longer exist: current `testbed/runs_m2` regenerates G = 0.57, success 0% (R3-042) | **NOT VERIFIABLE**. The fix is only as good as data that is gone. |
| ISSUE-04 | 154× removed; replaced by 11.8× / 3.97× | No "154" in the tex. "11.8" and "3.97" are **absent**. The abstract `:34` now headlines a stale "10.57×" (CL-02). | **PARTIAL**: removal is real, the replacement claim is false, and a new stale headline appears. |
| ISSUE-07 | Theorem 1 formalised | Proof still labelled "DRAFT – needs human verification" (`:192`); gaps CL-37 | **NOT FIXED** |
| ISSUE-14 | eps guards | `src/ampmetric.py:47–58` | **VERIFIED** |
| ISSUE-15 | "WRONG (reviewer error): histogram outside lock" | True for `events_lock` (`tb_m2.py:239–241`). **But** `get_dynamic_bullwhip_beta()` is called *inside* `budget_lock` (`tb_m2.py:292–293`), so histogram work still serialises every retry decision. | **Reviewer partly right**. Reclassify as MINOR, OPEN. |
| ISSUE-16 | Docstring reconciled | Not re-checked (MINOR) | — |
| ISSUE-17 | requirements + `reproduce.py` | `requirements.txt` exists. `reproduce.py --figures` truncates `m1_results.md` and overwrites Table III (R3-046/047, E20). | **PARTIAL; the fix introduced a new MAJOR defect** |
| ISSUE-18 | Breakwater/DAGOR/SEDA implemented and cited | Code exists, but the implementations are not the published systems (R3-053). The **bib entries added by this fix** (`fix/01_changelog.md` §30) carry wrong authors/venue/title (cho2020, zhou2018; 01 reference table, R3-006). | **The fix introduced a FATAL scholarship defect** |
| ISSUE-20 | Sensitivity sweeps; "Confirmed quadratic scaling with L" | Sweeps exist (`results_v2/sensitivity/`). `sensitivity_results.md:29–35` shows variance **falling** with L (23,234 → 6,630). Mechanism: `m2sim.py:386` adds L to backoff (R3-050). | **Sweeps VERIFIED; the claim they support is CONTRADICTED** |
| R2-01 | Lag 191.8 ms → 191.8 s | Paper `:507` says 191.8 s p99, matching `results_v2/realstack/realstack_results.md:54`. Paper `:297` still says "dedicated hardware", and the invalid Stage A cells remain (03 §4). | **Text VERIFIED; the underlying validity problem remains** |
| R2-02 | abs(1−G) grounded in Wald | `m2sim.py:183–190`, `tb_m2.py:256–259`. σ²_K/G = G−1 holds only for an *untruncated* geometric with *independent* failures. Here retries are capped at 2–3, and the metric gives R̃ = 0.66 for the canonical retry storm (R3-040). | **PARTIAL** |
| R2-03 | Streaming fan-out adjustment for all G | `ampmetric.py:414–418` | **VERIFIED**, but this estimator is not what drives BullwhipGuard (`m2sim.py:174–198`; R3 05). |
| R2-04 | Breakwater/DAGOR drops decoupled from retries | `m2sim.py:262–263, 270–271` | **VERIFIED as described**. It creates inconsistent drop semantics against the other policies (R3-053). |
| R2-05 | Theorem 3 via closed MVA | Paper `:251–256`. The new text claims open "M/M/c/K … predict infinite" queues, which is false (finite K; CL-36). There is still no derivation of the "order of magnitude" claim. | **PARTIAL; new error introduced** |
| R2-06 | Stage C N = 1 | Still N = 1 (`:319`); listed in limitations `:506` | **OPEN** (disclosed) |
| R2-07 | BullwhipGuard on hardware | `testbed/run_m2_matrix.py:26` POLICIES has no bullwhip_guard; no runs. The paper now says simulation only (`:83`, `:508`). | **De-claim VERIFIED; experiment OPEN** |
| R2-08 | Toy DB / pg_sleep | `testbed/init.sql:9` `generate_series(0, 999)`; limitations `:503` | **OPEN** (disclosed) |
| R2-09 | Wait-event percentages removed | `:406–409` are now qualitative; no numbers | **VERIFIED**. A mechanism is still asserted without data (CL-19). |
| R2-10 | CoDel drops terminal | `m2sim.py:316–320` | **VERIFIED** |
| needs_human #2 (write path) | Reframe as simulation and remove unverified hardware numbers (recommended Option B) | `:430` now says "discrete-event simulation", but `:439` still says "abort with real 40P01 … 40001". `:443–445` keep 18.5 → 62.8, +118%, 82%, 58%; the R3 re-run of the source unit test gives 88.6 → 436.5 (CL-24–26). | **NOT FIXED** |

**Tally (21 rows):**
- VERIFIED: 8 (01, 02, 14, R2-03, R2-04, R2-09, R2-10, plus R2-07 as a de-claim)
- PARTIAL or new defect introduced: 7 (04, 17, 18, 20, R2-01, R2-02, R2-05)
- NOT FIXED / OPEN: 5 (07, R2-06, R2-08, write path, 15)
- NOT VERIFIABLE: 1 (03)

## 2. What the earlier rounds missed (first raised in R3)
| R3 issue | Severity | Mentioned in R1/R2? |
|---|---|---|
| Fabricated/wrong reference authors and venues (R3-006) | FATAL | No. "Fabricat*" in earlier rounds refers only to table cells. |
| Template is IEEEtran, not PVLDB; DRAFT tags in theorem proofs (01) | FATAL (desk) | IEEEtran noted as a fact (`review_v2/00_project_map.md:13`), not flagged as non-compliant. DRAFT noted in fix logs but left in. |
| Simulator has no wasted work, so metastability is impossible (R3-045) | FATAL | No |
| Testbed failures are load-independent (heavy 120 ms > 80 ms timeout; `tb_m2.py:315`) | FATAL | No |
| Table III raw data overwritten / lost (R3-042) | FATAL | No (it happened after Round 2: raw files dated 16 Oct 01:36) |
| `reproduce.py` destroys committed results (R3-046/047) | MAJOR | No |
| R̃ = 0.66 for a retry storm (R3-040) | MAJOR | No |
| Little's law: "overload" stage at ρ = 0.155 (03 §5) | MAJOR | No |
| Concurrent arXiv 2608.25403; DB load-control literature (10) | MAJOR | No |
| Theorem 2 variance error Θ vs Θ² (CL-35) | MAJOR | SUSPECTED; not found by keyword search |

## 3. Pattern
- The two fix rounds mostly changed **wording** (de-claims, limitations) and **added infrastructure**. Several of those additions created new defects: wrong citations, a destructive reproduction script, false queueing statements, and unsupported "quadratic L" claims.
- No round added the missing experiments: M2 on a valid testbed, BullwhipGuard on hardware, Stage C seeds, and a real workload.
- Write-path numbers that the fix log itself said should be removed are still in the paper.
- **Net:** Round 3 accepts 8 of 21 claimed fixes as real. The remaining credibility problems (references, lost raw data, invalid M2 design) are more serious than those Round 2 found.
