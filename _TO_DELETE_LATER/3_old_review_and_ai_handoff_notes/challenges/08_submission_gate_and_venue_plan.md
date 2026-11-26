# 08 — Submission gate and venue plan (Round 3, Phase 9)

Date: 16 Oct 2026. Assumed venue: VLDB 2027 (PVLDB Vol. 20), regular research paper (D2 / Q1).

## 1. Gate: **NO-GO** for the next PVLDB deadline (abstract 25 Oct 2026, paper 1 Nov 2026)
| Gate check | Pass? | Evidence |
|---|---|---|
| PVLDB template, ≤ 12 pp + refs | FAIL / UNVERIFIED | IEEEtran; page count unknown (01 C1, C2) |
| No draft text | FAIL | `:192`, `:248` "DRAFT – needs human verification" |
| Single-blind author block | FAIL | Anonymous block (01) |
| References correct | **FAIL** | Fabricated authors in 3 entries; wrong Breakwater entry (R3-006) |
| Every number traceable to raw data | **FAIL** | Table III raw data lost (R3-042); simulation text values match no file (03 §2, 05 §2); write-path numbers from a unit test (CL-24–26) |
| Core M2 claim testable by the design | **FAIL** | No wasted work in the simulator (R3-045); load-independent failures in the testbed (`tb_m2.py:315`) |
| Theorems complete and correct | FAIL | CL-35, CL-36, CL-37 |
| No concurrent submission | UNVERIFIED | TMLR forum status (Q2, M1) |
| AI-use disclosure | FAIL | None (01) |
| Public, licensed artifact | FAIL | No LICENSE, no archive (05) |

**Why NO-GO, not "submit and see":**
- A PVLDB research-track reject brings a **one-year embargo** on the same work (`vldb.org/pvldb/volumes/20/submission/`, checked 16 Oct 2026).
- A desk reject or reject now would burn the strongest asset, the M1 real-stack study, until late 2027.
- Fixing the gate items cannot be done in 16 days, because the missing data needs new testbed runs.

## 2. Venue plan
Deadlines checked 16 Oct 2026. Aggregator dates are marked.

| Option | Deadline | Fit | Recommendation |
|---|---|---|---|
| **PVLDB Vol. 20 (VLDB 2027), narrowed M1 + Thm 1 paper** | Monthly; **1 Feb 2027** (abstract 25 Jan) is the primary target; **1 Mar 2027** is the last Vol. 20 deadline ([PVLDB submission](https://vldb.org/pvldb/volumes/20/submission/)) | Good, if it becomes an experiments-and-analysis paper on cache→pooler→DB variance with a real query workload | **Primary.** Submit only after the minimum set in 11 passes the gate in §1. |
| ICDE 2027 research, round 2 | 11 Nov 2026 (aggregators: [beri.net](https://www.beri.net/events/icde-2027), [PaperPilot](https://www.getpaperpilot.com/deadlines/icde-2027.html)); UNVERIFIED against the official CFP | DB venue, but 26 days is too short for new testbed runs | **Do not use for this version.** |
| EuroSys 2027 | Fall cycle passed (abstract 17 Sep / paper 24 Sep 2026, aggregators [PaperPilot](https://www.getpaperpilot.com/deadlines/eurosys-2027.html), [beri.net](https://www.beri.net/events/eurosys-2027)) | Systems: would need M2 on real overload | Closed. Watch EuroSys 2028 spring. |
| NSDI 2027 | Both rounds passed (spring 23 Apr 2026, fall 17 Sep 2026; [USENIX CFP](https://www.usenix.org/conference/nsdi27/call-for-papers)) | Only for the M2/BullwhipGuard paper on a real overload testbed | Closed. NSDI '28 spring is UNVERIFIED (expect about Apr 2027). |
| SoCC 2027 | No 2027 CFP found. SoCC 2026 deadline was 7 Jul 2026 (aggregator [myhuiban](https://www.myhuiban.com/conference/35?lang=en-us)) | Good for a cache/retry measurement paper with operator focus | **Backup** for the M2 paper once rebuilt (expected about Jul 2027; UNVERIFIED). |
| Workshop (e.g., HotStorage, HotOS, DEEM, or a VLDB workshop) | UNVERIFIED; author must check | The bullwhip framing plus the Zipf-inversion observation is a good fit for a short vision paper | **Optional.** Use it to plant the framing early. Check the workshop's archival status so it does not block the VLDB submission. |

**Split recommendation:**
- **Paper A (VLDB):** M1 forward batching + R̃ + Theorem 1 + real-stack study.
- **Paper B (later, NSDI/SoCC):** M2 retries + BullwhipGuard, after a valid overload testbed exists and the work is positioned against arXiv 2608.25403 and adaptive throttling.

## 3. What must be true before any submission (exit criteria)
1. All BibTeX entries are re-downloaded from DBLP or the publisher. A diff shows no hand-edited author lists (M3).
2. `make paper-numbers` (or equivalent) regenerates every number and figure in the paper from raw files in a public, licensed archive. A clean-checkout run gives an empty diff.
3. PVLDB template; compiled length ≤ 12 pp + refs; no DRAFT text; author block; AI-use statement.
4. Real-stack M1 cells have ≥ 5 seeds. Stage A (with valid lag) and the stable regime are reported. Backlog/latency is reported next to variance.
5. Theorem 1 is either proven with stated assumptions and tested for s ∈ {0.8, 1.0, 1.2, 1.5}, or downgraded to an empirical proposition. Theorems 2 and 3 are corrected or removed.
6. TMLR status is resolved (Q2) and any overlap is cited.
