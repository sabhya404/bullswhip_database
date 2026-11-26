# 07 — Meta-review (Round 3, Phase 8)

Paper: `docs/paper/paper_unified_anonymized.tex`. Assumed venue: VLDB 2027 / PVLDB Vol. 20, regular research paper (D2, Q1).

## 1. Acceptance estimate
| Step | Value | Evidence |
|---|---|---|
| Base rate (VLDB research track) | 15–25% | Prompt rule 8 |
| Desk-reject risk, submitted as is | **~60–80%** | IEEEtran, not the PVLDB template; "DRAFT – needs human verification" at `:192`, `:248`; anonymous block for a single-blind venue (01 C1–C15) |
| P(accept), assuming it reaches review | **≤ 2%** | 5 FATAL issues (§2); the simulated panel has no reviewer above Major Revision (04) |
| **Overall, current version** | **0–1%** | — |
| After the "minimum set" in 11 (narrowed M1 + theory paper, references and data fixed) | 8–15% at VLDB; 15–25% at a systems venue that takes measurement papers (SoCC) | Assumes U1–U4 in 11 are delivered with evidence |

Round history: Round 1 0.0%, Round 2 2.0%, Round 3 0–1%. Round 3 found new FATAL issues that the earlier rounds missed (06 §2).

## 2. Top 5 reasons for rejection
1. **Fabricated or wrong references.** Author lists for huang2022, nishtala2013 and zhou2018 are invented. cho2020 (Breakwater) has the wrong title, venue and authors. vattani has the wrong author and DOI (01, R3-006). PC members know these papers, so the integrity question comes up at once.
2. **The M2 evidence cannot support M2 claims.**
   - Table III has no surviving raw data. Regenerating from today's `runs_m2` gives G = 0.57 and 0% success (R3-042).
   - Testbed failures are load-independent (`tb_m2.py:315`, R3 05).
   - The simulator discards timed-out work, so metastable collapse cannot occur (`m2sim.py:283–306`, R3-045).
   - The "pooler" layer is never measured (`tb_m2.py:305–312`).
3. **Headline claims contradicted by the repo's own data.**
   - BullwhipGuard is not best on variance or backlog and is worse in the stable regime (CL-22, CL-27).
   - Variance *falls* with lead time, against the "quadratic" claim (CL-21).
   - Write-path numbers come from a unit test and do not reproduce: 88.6 → 436.5 vs 18.5 → 62.8 claimed (CL-24–26).
   - "10.57×" is a stale peak (CL-02).
4. **Theory is unfinished or wrong.** Thm 1 is a draft proof and is never tested in its stated s > 1 regime (CL-04, CL-37). Thm 2's variance is Θ, not Θ² (CL-35). Thm 3 misstates M/M/c/K and does not derive its conclusion (CL-36).
5. **Low technical novelty, selective reporting, and missing prior art.**
   - R̃ is essentially a thinning-normalised Fano factor; R̃_stream is Finch's recurrence; BullwhipGuard is close to an adaptive retry budget.
   - The paper does not cite concurrent arXiv 2608.25403 or the DB load-control literature (10).
   - Stage A, the stable regime and backlog are omitted from the paper (03 §3).

## 3. Scores (1 = poor, 5 = excellent)
| Dimension | Score | One-line reason |
|---|---|---|
| Novelty | 2 | Framing is new; components are known (10 N4) |
| Significance to DB community | 2 | Toy DB workload (`pg_sleep`, 1,000 rows); no DB-internals insight |
| Technical depth / correctness | 1 | Theorem errors; M2 model cannot show the effect |
| Experimental rigour | 1 | Lost raw data, 1–3 seeds, omitted stages |
| Reproducibility | 2 | M1 path exact; M2 path broken; harness destructive |
| Presentation | 2 | Overclaiming ("prove", "Supremacy", "violently"); wrong template |
| Scholarship / integrity | 1 | References, untraceable numbers, no AI disclosure |
| **Overall** | **Reject** | |

## 4. PC discussion (simulated)
- **AC:** Ten of eleven reviewers are at Reject or Weak Reject. R9 (OR) is at Major Revision. R9, do you want to argue for it?
- **R9:** The Lee-closed-form match in Part A is neat, and the bullwhip lens is educational. But I can't defend the M2 half, and Table I's theorem numbering for Lee et al. is unverified.
- **R10:** The references alone would trigger an integrity check at my institution. The paper has three invented author lists.
- **R2:** Even with clean references, the M2 claims can't be tested in this simulator: timed-out work is free. BullwhipGuard also loses to the static budget in the stable regime the paper omits.
- **R5:** The M1 real-stack path is the one part I could regenerate byte-for-byte, Figure 3 included. That's a real asset.
- **R3:** If they cut to M1 plus a correct Theorem 1, there's a paper. Right now Theorem 1 is a draft that was never tested at s > 1.
- **AC decision:** Reject. Recommend narrowing and resubmitting; do not submit this version (one-year PVLDB embargo, 01).

## 5. Acceptance Champion paragraph
*(The strongest honest case a champion could make. It does not hold for the current version, but it does hold for a narrowed one.)*

"Caches, poolers and databases are wired in series everywhere, yet the community lacks a vocabulary for *where variance amplifies* along such a chain. This paper imports Lee et al.'s batching analysis and gets three solid things right:
- a fan-out-normalised dispersion ratio that does not false-alarm under independent thinning (validation FPR 0.05 vs 1.0 for raw R; `validation_results.md:150–153`);
- a carefully instrumented, byte-reproducible Redis→PgBouncer→PostgreSQL measurement in which coalescing cuts backend variance by about 68% (Stage B, ratio 0.32) and slot+coalesce by about 76% (Stage D, ratio 0.24) vs jitter (Table II, regenerated exactly);
- a counter-intuitive observation that deterministic staggering, the textbook fix, can do worse than random jitter under on-demand refill.

If the authors prove (or carefully state) the staggering result, test it across Zipf skews, use a real query workload, and drop the M2 superstructure, this would be a useful VLDB experiments-and-analysis paper."

## 6. Conditions a resubmission must meet
- All references re-downloaded from DBLP or the publisher (M3).
- Every number in the paper produced by one tagged command from raw files in the artifact.
- PVLDB template, no DRAFT text, AI-use statement, ≤ 12 pages.
- M2 either removed or rebuilt on a valid testbed (load-dependent latency, wasted work, transient trigger).
- Stage A and all regimes reported; ≥ 5 seeds per real-stack cell.
