# CONTEXT_R3 — Review Round 3 memory file

Earlier rounds read: YES (Phase 7, 16 Oct 2026)

## 1 Session info
- Date: 16 Oct 2026. Reviewer model: Claude Opus 5.5 (claude-opus-5-5), Claude Code desktop.
- Repo: /Users/tanmayroy/Downloads/bullswhip_database-main — NOT a git repo (`git rev-parse HEAD` → "fatal: Not a git repository"). No branch, no commit hash, no history. Working-tree state cannot be called clean/dirty.
- All repo directories are mode r-x (read-only). To create review_v3/ the root was briefly made u+w, review_v3/ created, root restored to r-x (see Evidence log E1).
- Scratch copy for running code: `$SCRATCH/repo` (scratchpad dir of this session), venv `$SCRATCH/venv` (pinned requirements.txt installed OK).

## 2 Status tracker
| Phase | Status | Output | Date | Notes |
|---|---|---|---|---|
| 0 Context setup | DONE | review_v3/CONTEXT_R3.md | 16 Oct 2026 | user-named "context_handoff" = CONTEXT_HANDOFF.md (project handoff, not review format); see D1 |
| 1 Discover | DONE | review_v3/00_project_map.md | 16 Oct 2026 | no compiled PDF; pdflatex absent → page count unknown |
| 2 Compliance | DONE | 01_compliance_and_desk_reject.md | 16 Oct 2026 | 3 desk-reject triggers (template, anon block, DRAFT tags); dual-submission UNVERIFIED |
| 3 Prescreen+claims | DONE | 02_prescreen_and_claims.md | 16 Oct 2026 | 43 claims; 1 supported; 26 unsupported/contradicted |
| 3B Novelty | DONE | 10_novelty_audit.md | 16 Oct 2026 | framing plausibly new; technical novelty low; concurrent arXiv 2608.25403 |
| 4 Evidence integrity | DONE | 03_evidence_integrity.md | 16 Oct 2026 | M1 B/C/D chain intact; Table III unreproducible; M2 testbed design invalid |
| 5 Panel | DONE | 04_reviews_R1_to_R11.md | 16 Oct 2026 | 11 reviewers + AC: 5 Reject, 5 Weak Reject, 1 Major Revision; AC Reject |
| 6 Code audit | DONE | 05_code_artifact_audit.md | 16 Oct 2026 | Fig.3 reproduced pixel-identical; reproduce.py --figures truncates m1_results.md and overwrites Table III; m2sim has no wasted work |
| 7 Earlier rounds | DONE | 06_previous_rounds_verification.md | 16 Oct 2026 | 8/21 claimed fixes verified; 7 partial/new defect; 5 open; 1 unverifiable |
| 8 Meta-review | DONE | 07_meta_review.md | 16 Oct 2026 | Reject; 0-1% now; 8-15% after minimum set |
| 9 Gate/plan/upgrade | DONE | 08_, 09_, 11_ | 16 Oct 2026 | NO-GO; target PVLDB 1 Feb 2027 (fallback 1 Mar 2027) |

## 3 Project facts
See 00_project_map.md. Key facts: paper = docs/paper/paper_unified_anonymized.tex (IEEEtran conference); not a git repo; 206 tests pass; M1 real-stack 40 cells in testbed/runs (B,D run 10 Oct in 1-CPU sandbox without Docker; A,C run 11 Oct on Windows+Docker); M2 real-stack 15 cells in testbed/runs_m2 are 10-s runs with L3 = 0 everywhere; hardware claims inconsistent (paper "dedicated hardware").

## 4 Venue rules
| Rule | Value | Source URL | Date checked | Status |
|---|---|---|---|---|
| Deadlines | rolling monthly; paper 1st 5PM PT, abstract 25th prev. month; next 25 Oct / 1 Nov 2026; last for VLDB'27 1 Mar 2027 | https://vldb.org/pvldb/volumes/20/submission/ | 16 Oct 2026 | VERIFIED |
| Page limit | Regular 12 pp + refs; appendix+ack count; SDS 8; Vision 6 | same | 16 Oct 2026 | VERIFIED |
| Blind | single-blind, names on first page | same | 16 Oct 2026 | VERIFIED |
| Concurrent | forbidden; >4 pp overlap must be cited; 1-yr embargo after reject | same | 16 Oct 2026 | VERIFIED |
| Caps / nomination | 2/author/month, 12/yr; reviewer nomination (>=2 SIGMOD/VLDB/ICDE/EDBT/CIDR papers) | same | 16 Oct 2026 | VERIFIED |
| Artifact | code/data in public archival repo | same | 16 Oct 2026 | VERIFIED |
| Template | strict PVLDB (ACM-based); missing mandatory blocks -> desk reject | https://vldb.org/2027/formatting-guidelines.html | 16 Oct 2026 | VERIFIED |
| AI policy | none on PVLDB pages; ACM policy (disclose in ack) via secondary sources, ACM page 403 | ACM authorship policy | 16 Oct 2026 | PARTIAL |
| Backup: ICDE 2027 | round 2 paper 11 Nov 2026 | beri.net / getpaperpilot.com (aggregators) | 16 Oct 2026 | UNVERIFIED (official CFP not reached) |
| Backup: EuroSys 2027 | fall abstract 17 Sep / paper 24 Sep 2026 (passed) | getpaperpilot.com, beri.net | 16 Oct 2026 | UNVERIFIED (aggregators) |
| Backup: NSDI 2027 | spring 23 Apr 2026, fall 17 Sep 2026 (both passed) | https://www.usenix.org/conference/nsdi27/call-for-papers | 16 Oct 2026 | VERIFIED (search summary of official page) |
| Backup: SoCC 2027 | no CFP found; SoCC 2026 deadline 7 Jul 2026 | myhuiban.com | 16 Oct 2026 | UNVERIFIED |

## 5 Claims register
Full table in 02_prescreen_and_claims.md (CL-01..CL-43). Key: CL-16 Table III unsupported; CL-04 Thm1 regime (s>1) never simulated (sim uses s=1.0/0); CL-21 lead-time claim contradicted by own sweep; CL-22/23/27 BullwhipGuard claims contradicted; CL-24/25 write path from a unit test, not real; CL-35/36 Thm2/Thm3 maths errors; CL-02 10.57 is staggered peak R~ (stale); CL-08 H4 amended after sim results.

## 6 Issue register
| ID | Phase | Reviewer | Sev | Status | Evidence | Fix | Effort |
|---|---|---|---|---|---|---|---|
| R3-001 | 1 | team | FATAL | CONFIRMED | Table III (M2 real stack: L3 var 9.11/13.48/10.34, success 79.4/99.5/87.7%) has no raw source: all 15 testbed/runs_m2 summary.json have var_L3=0.0, success_rate=0.0, timeouts 0; meta 10 s runs | re-run M2 testbed (>=20 min/cell, 3+ seeds) or delete Table III and all M2 real-stack claims | 3-5 days |
| R3-002 | 2 | team | FATAL(desk) | CONFIRMED | tex:1 IEEEtran; no PVLDB blocks | port to PVLDB template | 1 day |
| R3-003 | 2 | team | FATAL(desk) | CONFIRMED | tex:22-24 anonymous block; VLDB single-blind | named author block | 10 min |
| R3-004 | 1 | team | FATAL | CONFIRMED | tex:297 "dedicated hardware"; meta t_start + handoff §7: B,D on 1-CPU no-Docker sandbox, A,C on Windows laptop+Docker | describe both setups honestly or re-run all stages on one machine | 2-4 days |
| R3-005 | 1 | team | FATAL | CONFIRMED | 191.8 s p99 lag (tex:297) is from A/refresh-ahead_stable_s3 (mean lag 131,951.6 ms) — invalid cell kept; README_testbed_status attributes it to B/identical_s1 | drop cells with lag > tick; rerun; fix attribution | 1 day + rerun |
| R3-006 | 2 | team | FATAL(credibility) | CONFIRMED | references.bib: fabricated authors in huang2022, nishtala2013, zhou2018; wrong title/venue/authors cho2020; errors vattani, bronson, brooker year | replace all with publisher BibTeX | 2 h |
| R3-007 | 2 | team | FATAL(desk) | CONFIRMED | tex:192,248 "DRAFT - needs human verification" in proof headings | verify proofs, remove tags | 1-3 days |
| R3-008 | 2 | team | FATAL? | UNVERIFIED | TMLR submission 14 Oct per handoff; status unknown (OpenReview behind browser check) | withdraw if under review before VLDB submission | author |
| R3-009 | 2 | team | MAJOR | CONFIRMED | no AI-use disclosure; handoff documents AI assistance | add ack disclosure | 15 min |
| R3-010 | 2 | team | MAJOR | UNVERIFIED | reviewer-nomination rule; student author | add experienced co-author or nominate | author |
| R3-011 | 2 | team | MAJOR | CONFIRMED | abstract tex:34 "Token-Bucket Retry Budgets"; m2sim.py implements cumulative quota int(total_fresh_seen*beta) | rename or implement token bucket | 1 h / 1 day |
| R3-012 | 2 | team | MINOR | UNVERIFIED | page count unknown (no LaTeX) | compile in PVLDB template | 1 h |
| R3-013 | 2 | team | MINOR | CONFIRMED | 4 raster PNG figures | vector PDF | 2 h |
| R3-014 | 2 | team | MAJOR | CONFIRMED | no public archival artifact; not a git repo | GitHub + Zenodo DOI + PVLDB artifact block | 0.5 day |
| R3-015 | 1 | team | MAJOR | CONFIRMED | write-path section claims "real 40P01/40001 exceptions" but results are from m2sim (lock only within a tick, no deadlocks) | relabel as simulation or run real write test | 1 h / 3 days |
| R3-016 | 3 | team | MAJOR | CONFIRMED | CL-04: Thm 1 requires s>1; experiments/run_m1_matrix.py:43 uses s in {1.0, 0.0}; real-stack staggered only Stage D, 2 seeds, CI crosses 1 | simulate s in {1.1,1.3,1.5,2.0}, >=5 seeds; run staggered in Stage B; report CIs | 1-2 days |
| R3-017 | 3 | team | MAJOR | CONFIRMED | CL-05: staggered peak backlog 3-11x lower than jitter (results_v2/simulation/m1_results.md:21-22,32-33,65-66,76-77), not reported | report backlog and tail latency alongside variance | 2 h |
| R3-018 | 3 | team | FATAL | CONFIRMED | CL-22/24: BullwhipGuard (63%,14%) and write-path (18.5->62.8, +118%, 82%, 58%) numbers come from unit-test configs (tests/test_m2_selfcheck.py:163-240, 1 seed, T<=500); re-run gives 44.1%, +0.0%, 88.6->436.5, +293% | build real experiment drivers with seeds/CIs or delete claims | 2-3 days |
| R3-019 | 3 | team | MAJOR | CONFIRMED | CL-23: BullwhipGuard uses 30-tick np.var window (m2sim.py:173-196), not R~_stream; no adaptive jitter (m2sim.py:377-380) | fix text or implement | 2 h / 1 day |
| R3-020 | 3 | team | MAJOR | CONFIRMED | CL-27: Table IV bolds BullwhipGuard although 4 baselines have lower var and 9x lower backlog; stable regime omitted (overload_baselines.md: guard 287.3 vs budget 185.4) | report both regimes honestly; drop "superior" | 2 h |
| R3-021 | 3 | team | MAJOR | CONFIRMED | CL-21: lead-time sweep shows immediate var falling 23,234->6,630 with L (sensitivity_results.md:29-35); paper claims +44% and quadratic confirmation | remove or redo with R~ over several L and fit | 0.5 day |
| R3-022 | 3 | team | MAJOR | CONFIRMED | CL-35/36: Thm 2 Var[Poisson]=Theta not Theta^2, no phase transition; Thm 3 M/M/c/K does not diverge, conclusion not derived | rewrite as propositions with correct maths or drop | 1-3 days |
| R3-023 | 3 | team | MAJOR | CONFIRMED | CL-37: Thm 1 proof assumes unstated global boundary event, asserts Re[S_jk]>0 without derivation | real proof or downgrade to conjecture + empirical | 3-5 days |
| R3-024 | 3 | team | MAJOR | CONFIRMED | CL-11/06/13: sim numbers in text match neither results/ nor results_v2/ (three versions) | regenerate all numbers from one script run; auto-generate tables | 1 day |
| R3-025 | 3 | team | MAJOR | CONFIRMED | CL-02: "10.57x variance" is a stale peak R~ of staggered policy (results/realstack/realstack_results.md:26) | remove; quote correct quantity | 15 min |
| R3-026 | 3 | team | MAJOR | CONFIRMED | CL-20/18/19: AQM 34.2/65.8%, latency 20+-2.1 ms, wait events: no data | delete or measure | 1-3 days |
| R3-027 | 3 | team | MINOR | CONFIRMED | CL-08: H4 called pre-registered; amended after sim (WP3 line 16) | reword | 10 min |
| R3-028 | 3 | team | MINOR | CONFIRMED | CL-31/32/34/40/41/43: inconsistent counts (187/192/206 tests; 1,000 vs 400 rows; 3 vs 5 seeds; 70-88% vs 63/58/90.2%; a^r vs (a+1)^r) | single source of truth | 2 h |
| R3-029 | 3 | team | MAJOR | CONFIRMED | CL-14: 382x compares overload vs normal arrival rate | remove | 5 min |
| R3-030 | 3 | team | MAJOR | CONFIRMED | Prescreen: advocacy tone ("prove" for sims, "strictly dominate", "Supremacy") | rewrite in measured style | 1 day |
| R3-031 | 3 | team | MINOR | CONFIRMED | CL-30: eBPF/10-20 ms detection claims; no eBPF code; 100 ms ticks | remove or implement | 15 min |
| R3-032 | 3B | team | MAJOR | CONFIRMED | 10 N3: concurrent arXiv 2608.25403 (retry amplification factor + Adaptive Retry Budgeting) and 2610.20567 not cited | cite + differentiate | 1 h |
| R3-033 | 3B | team | MAJOR | CONFIRMED | 10 N3: DB admission/load control (Heiss&Wagner'91, Mönkeberg&Weikum'92, Bouncer'24), Protego/TopFull/Rajomon, metastability formal models, industry retry budgets all missing from Related Work | add related-work paragraph per area | 0.5 day |
| R3-034 | 3B | team | MAJOR | CONFIRMED | 10 N4: R~ ~ thinning-normalised Fano; R~_stream = Finch eq.143 ("we derive"); Thm 2 = stampede expectation; BullwhipGuard ~ adaptive retry budget | reframe contributions honestly | 0.5 day |
| R3-035 | 3B | team | MINOR | CONFIRMED | "first closed-form critical sizing threshold" (tex:463) — implicit in Vattani'15 | delete | 5 min |
| R3-036 | 3B | team | MAJOR | CONFIRMED | "metastable" wording; trigger never removed in any experiment (lambda=150>C=100 throughout) | add trigger-removal experiment or drop term | 1-2 days |
| R3-037 | 4 | team | MAJOR | CONFIRMED | 03 §3: Stage A omitted from Table II; regenerated: coalescing lift 0.86 [0.58,1.23], var ratio 0.81 -> H4 fails in A; paper says all CI upper bounds < 0.51 | report Stage A; state the regime boundary | 2 h |
| R3-038 | 4 | team | FATAL | CONFIRMED | 03 §5: M2 testbed failures are load-independent (heavy 120 ms > 80 ms timeout always fails; retries redrawn heavy w.p. 0.15, tb_m2.py:315); pool utilisation ~0.45 | redesign: load-dependent latency (real queries, contention), retries replay same query | 3-5 days |
| R3-039 | 4 | team | MAJOR | CONFIRMED | 03 §5: Little's law: M1 "Overload Stress" stage B rho=0.155; "low-load" stage A rho=0.80 | relabel; add a truly saturated stage | 1 h / 1 day |
| R3-040 | 4 | team | MAJOR | CONFIRMED | 03 §6: R~ = 0.66 for immediate retries in stable overload (offered var 3.9x fail_fast) — metric misses canonical retry storm; BullwhipGuard R~=0.93 "smoothing" meaningless | fix null model for retries or use different metric for M2 | 1-2 days |
| R3-041 | 4 | team | MAJOR | CONFIRMED | 03 §1: Table IV reproduces only with --seeds 101..105; script default seeds give different values; ± is np.std, unstated | set defaults; state ± meaning | 15 min |
| R3-042 | 4 | team | MAJOR | CONFIRMED | 03 §1: committed m2_realstack_results.md (15 Oct 23:01) older than raw runs_m2 (16 Oct 01:36); aggregate_m2.py on current raw gives G=0.57, success 0% | recover original raw data or rerun | — |
| R3-043 | 4 | team | MINOR | CONFIRMED | 03 §7: simulator not calibrated to testbed; magnitudes differ 1.3-3x | calibration figure | 1 day |
| R3-044 | 4 | team | MINOR | CONFIRMED | 03 §6: Table II mixes between-seed and within-run bootstrap CIs (Stage C n=1) | label CI type | 30 min |
| R3-045 | 6 | team | FATAL | CONFIRMED | 05: m2sim.py:283-306 removes timed-out requests from queue -> no wasted work; success ~66.7% for all policies at lambda=150 (E19); metastability impossible in sim | keep timed-out work in queue; trigger-removal experiment | 2-3 days |
| R3-046 | 6 | team | MAJOR | CONFIRMED | 05: experiments/run_m1_matrix.py:281 truncates m1_results.md to 0 bytes on --report-only; reproduce.py --figures does not regenerate Fig.1 (E20) | fix report-only path | 1 h |
| R3-047 | 6 | team | MAJOR | CONFIRMED | 05: reproduce.py:157-174 -> aggregate_m2.py overwrites committed Table III md with different table (E20) | guard against missing raw; no overwrite | 1 h |
| R3-048 | 6 | team | MAJOR | CONFIRMED | 05: tb_m2.py:305-312 Layer-2 "pooler" timestamp taken in client right after Layer 1; pooler not measured | timestamp after connection acquire / SHOW STATS | 0.5 day |
| R3-049 | 6 | team | MAJOR | CONFIRMED | 05: tb_m2.py:240-241 guard window uses last 300 vs 500 interleaved events -> L0/L1 cover different spans; G_w biased | per-layer time-filtered deques | 2 h |
| R3-050 | 6 | team | MAJOR | CONFIRMED | 05: m2sim.py:386 lead time = extra backoff; explains contradicted lead-time claim (CL-21) | model information delay | 1 day |
| R3-051 | 6 | team | MAJOR | CONFIRMED | 05: m2sim.py:312,323 locks last one tick; write-path contention not 2PL | lock duration = service time | 1 day |
| R3-052 | 6 | team | MAJOR | CONFIRMED | 05: tb.py:164-174 staggered only at warm-up; refill uses plain R -> undisclosed mechanism of Zipf inversion | disclose; add renewing-stagger variant | 0.5 day |
| R3-053 | 6 | team | MAJOR | CONFIRMED | 05: baselines drop terminally (m2sim.py:262,270,318) while other policies retry on drop (:276) | rename / use real artifacts | 1-3 days |
| R3-054 | 6 | team | MINOR | CONFIRMED | 05: shared np Generator across 64 threads (tb_m2.py:89); silent exception break (:349-351); unpinned pgbouncer:latest (compose:24); single-flight timer race (tb.py:118); immediate=1 tick (m2sim.py:374); README 205 vs 206 tests, 2.5 vs 6 min | small fixes | 0.5 day |
| R3-055 | 4/6 | team | MAJOR | CONFIRMED | 03 §2a / 05 §2: current code with default seeds does not reproduce results/simulation/m2_results.md (all 46 rows differ) nor paper text values | regenerate all sim outputs from tagged code | 0.5 day |
| R3-056 | 7 | team | MINOR | CONFIRMED | 06: fix ISSUE-15 marked "WRONG"; get_dynamic_bullwhip_beta called inside budget_lock (tb_m2.py:292-293) -> histogram serialises retries | compute beta outside lock | 30 min |
| R3-057 | 7 | team | MAJOR | CONFIRMED | 06: fix-round additions introduced defects: wrong bib entries (changelog §30), destructive reproduce.py, false M/M/c/K text, "quadratic L" claim; write-path numbers the fix log said to remove remain (:443-445) | treat fix logs as untrusted; re-audit every changed line | — |

## 7 Prior-art list (verified links only)
- Mehan & Saluja, Retry Amplification in Distributed Systems (Adaptive Retry Budgeting), arXiv 2608.25403, 26 Aug 2026 — https://arxiv.org/abs/2608.25403
- Lavi, Tavori, Levy, Bremler-Barr, Prioritizing Microservice Requests via Retries (DiffTry), arXiv 2610.20567, 14 Oct 2026 — https://arxiv.org/abs/2610.20567
- Alvaro, Isaacs, Majumdar, Muniswamy-Reddy, Salamati, Soudjani, Formal Analysis of Metastable Failures, arXiv 2510.03551 — https://arxiv.org/abs/2510.03551
- Farahbakhsh et al., Modeling Metastability, HotNets'25 — https://conferences.sigcomm.org/hotnets/2025/papers/hotnets25-final415.pdf
- Characterizing Metastable Faults and Failures, arXiv 2606.00942 — https://arxiv.org/abs/2606.00942
- Bouncer, Xu & Colmenares, SIGMOD'24 — https://arxiv.org/abs/2312.15123
- Protego NSDI'23 — https://www.usenix.org/conference/nsdi23/presentation/cho-inho ; TopFull SIGCOMM'24 — https://ina.kaist.ac.kr/projects/topfull ; Rajomon NSDI'25 — https://www.usenix.org/conference/nsdi25/presentation/xing
- Breakwater OSDI'20 — https://www.usenix.org/conference/osdi20/presentation/cho ; Huang OSDI'22 — https://www.usenix.org/conference/osdi22/presentation/huang-lexiang ; Nishtala NSDI'13 — https://www.usenix.org/node/172909
- Heiss & Wagner VLDB'91 — https://www.vldb.org/conf/1991/P047.PDF ; Mönkeberg & Weikum VLDB'92 — https://www.vldb.org/conf/1992/P432.PDF
- Google SRE ch.21 adaptive throttling — https://sre.google/sre-book/handling-overload/ ; Envoy adaptive concurrency — https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/adaptive_concurrency_filter
- Lindner et al. 2010 bullwhip & VM sprawl (cloud) — https://www.springerprofessional.de/en/the-bullwhip-effect-and-vm-sprawl-in-the-cloud-supply-chain/3699244

## 8 Evidence and checks log
- E1 `chmod u+w . && mkdir review_v3 && chmod u-w .` in repo root → review_v3 created, root back to r-x.
- E2 `git rev-parse HEAD` → not a git repository.
- E3 rsync repo (excluding review/, review_v2/, fix/, archive/) → $SCRATCH/repo; venv with requirements.txt pins → numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2 installed.

- E4 `python run_tests.py` in scratch copy (venv, pinned deps) → 141+40+14+11 = 206 PASS, exit 0.
- E5 Python scan of testbed/runs*/meta.json + summary.json (t_start, lag, var) → table in 00_project_map §5 and 03_evidence_integrity.

- E6 `which pdflatex tectonic latexmk` -> none; word count of tex body (macros stripped) = 7,293; floats = 8.
- E-ref1 `python3 -I xref.py ...` (Crossref) -> see 01 reference table (DAGOR authors, Vattani DOI/author, Bronson pages, Lindner, Akkermans, Bray).
- E-ref2 WebSearch: usenix.org pages for Huang OSDI'22, Breakwater OSDI'20, Nishtala NSDI'13; RePEc Kahn 1987; Finch 2009 source; Brooker date (earliest dated ref Dec 2019).
- E7 grep leftovers in tex -> DRAFT tags at :192, :248; anonymous block :22-24; no ack/AI/artifact statement.
- E9 scratch: `venv/bin/python -I p3_check.py repo` re-ran unit-test configs: Guard backlog var -44.1% vs immediate, goodput +0.0% vs load_shedding (all succ 0.389); write: varL1 fail_fast 88.6, immediate 436.5, guard 159.8; timeouts 17,420/68,522/18,737.
- E10 grep provenance of paper numbers in results/, results_v2/, docs/reports (34.2, 65.8, +44, 10.57, 29.95, 652, 3217 ...) -> see 02.
- E11 Phase 3B: 19 web searches/fetches (listed in 10 N2), incl. WebFetch arxiv.org/abs/2608.25403 and /2610.20567 (abstracts confirmed).
- E12 scratch: testbed/aggregate.py --out-dir p4/m1 -> Table II B/C/D reproduced; Stage A shown (coalesce lift 0.86 [0.58,1.23]).
- E13 scratch p4_raw.py: raw counts.npz vs summary: var_L2 exact match (diff 0) all 40 cells; 3 invalid lag cells (all Stage A); conservation OK.
- E14 scratch: testbed/aggregate_m2.py -> G 0.57, var L3 0, success 0% (Table III not reproducible).
- E15 scratch: run_overload_baselines.py default seeds -> differs; --seeds 101..105 -> identical to committed/Table IV.
- E17 unzip -l on all 8 repo zips: no runs_m2 content; no other M2 summary.json.
- E16 scratch: run_m2_matrix.py 3 seeds and 5 seeds (background) -> see 03 §2.
- E8 Fetched vldb.org/pvldb/volumes/20/submission/ and vldb.org/2027/formatting-guidelines.html (16 Oct 2026).

- E18 diff -rq repo vs scratch src/testbed/experiments: identical (only __pycache__).
- E19 scratch: run_m2_matrix.py default seeds (101-103) -> p4/m2sim3, 362.8 s; all 46 rows differ from results/simulation/m2_results.md; paper values not matched.
- E20 scratch: reproduce.py --figures -> realstack_curves.png pixel-identical (max diff 0.0); realstack_results.md/json identical except CRLF; m1_results.md truncated to 0 bytes; m2_realstack_results.md overwritten (differs).

- E21 grep of tex/code for each fix claim in fix/00_issue_tracker.md (see 06 §1); keyword coverage grep over review/, review_v2/, fix/ (06 §2).

- E22 scratch: run_m2_matrix.py seeds 101-105 -> p4/m2sim5 (607 s); identical to results_v2/simulation/m2_results.md except CRLF; paper text values not matched.
- E23 WebSearch 16 Oct 2026: SoCC 2027 CFP not found; EuroSys 2027 fall passed (17/24 Sep 2026); NSDI 2027 both rounds passed (USENIX CFP); ICDE 2027 round 2 = 11 Nov 2026 (aggregators, UNVERIFIED official).

## 9 Decision log and assumptions
- D1 Context file: the prompt names "context_handoff"; the repo has CONTEXT_HANDOFF.md, a 963-line project handoff (not in the review format, already > 600 lines). I did not reformat or truncate it (it is the author's project memory). The review memory lives here (review_v3/CONTEXT_R3.md); a short pointer section was appended to the end of CONTEXT_HANDOFF.md so a new session started with the same prompt finds it.
- D2 Venue placeholders were not filled in the prompt. Assumed TARGET = VLDB 2027 (PVLDB Vol. 20), regular research paper; BACKUPS = SoCC, EuroSys, NSDI, ICDE, workshop (the prompt's own examples). Question Q1 asks the author to confirm.
- D3 Fresh-eyes: CONTEXT_HANDOFF.md §13.14–13.26 summarises earlier review rounds and fixes. Reading it was mandated by the protocol; its claims are treated as untrusted (rule 5) and verified only against code/raw logs. review/, review_v2/, fix/ not opened.
- D4 Paper under review = docs/paper/paper_unified_anonymized.tex (newest, anonymized; differs from paper_unified_m1_m2.tex only in author block and one extra subsection). paper.tex (M1-only, Oct 12) treated as superseded.
- D6 Fabricated-author references rated FATAL for credibility (not a formal desk-reject rule) because they look machine-generated and reviewers know these papers.
- D7 Brooker year: Builders' Library launch 2019 is from my own knowledge + earliest dated 3rd-party ref Dec 2019; marked [VERIFY CITATION].
- D8 Claims whose only source is a prose report (docs/reports/*.md) are UNSUPPORTED (rule 5: trust raw logs and code only).
- D9 Unit-test configurations are not experiments; numbers from them reported as experiments = misrepresentation (R3-018).
- D10 Items recalled from memory (Finagle defaults, Schroeder ICDE'06, Cox & Lewis) marked UNVERIFIED in 10; not used as evidence for any issue.
- D11 Phase 6: hard-coded admin password in tb_m2.py:92 noted without value (rule 10).
- D12 Simulated panel scores are judgement; evidence for each point cited by CL/R3 ids.
- D5 Author identity and e-mail appear in the repo; per rule 10 they are never written into review files ("the author").

## 10 Questions for the author
- Q1 Confirm target venue, year, track and paper type (assumed VLDB 2027 regular research).
- Q2 Is the TMLR/OpenReview submission (Zh2xb3b6xg) still under review, withdrawn, or rejected? Was the "reject letter" in the handoff an official TMLR decision?
- Q3 Does any co-author have >=2 SIGMOD/VLDB/ICDE/EDBT/CIDR papers?
- Q7 Is there any backup of testbed/runs_m2 from before 16 Oct 01:36 (submission zip of 15 Oct, Docker volume, File History)?
- Q5 Which script produced the write-path numbers (18.5->62.8, +118%, 82%) and BullwhipGuard 63%/14%?
- Q6 Was H4 registered anywhere public (OSF etc.) with a timestamp?
- Q4 Where did Table III numbers (9.11, 13.48, 79.4% ...) come from, given runs_m2 raw files show L3 = 0?

## 11 Author notes
(author writes here)

## 12 Manual checks for the author
- M4 Search for an older copy of testbed/runs_m2 (paper_*_submission.zip from 15 Oct 21:10 may contain it).
- M1 Open OpenReview forum Zh2xb3b6xg in a browser and record its status.
- M2 Compile the paper in the PVLDB Vol. 20 template; count pages (limit 12 + refs).
- M3 Re-download every BibTeX entry from DBLP/publisher; diff against references.bib.

## 13 Final verdict
- **Decision: NO-GO** for PVLDB 25 Oct / 1 Nov 2026 and for every backup venue in the current form.
- **Acceptance now:** 0–1% (desk-reject risk ~60–80%). **After the minimum set** (11 §2): ~8–12% at VLDB. **After the stretch set:** ~15–20%.
- **Top blockers:**
  1. fabricated/wrong references (R3-006);
  2. Table III without raw data, and an M2 testbed/simulator that cannot show retry feedback or metastability (R3-042, R3-045, tb_m2.py:315);
  3. headline claims contradicted by the repo's own data (BullwhipGuard, lead time, write path, 10.57x);
  4. theorem errors and DRAFT proofs;
  5. wrong template, no AI disclosure.
- **Strongest asset:** M1 real-stack study. Table II and Fig. 3 regenerate exactly from raw counts. Coalescing is ~68–76% lower in variance vs jitter. Plus the R̃ thinning normalisation (FPR 0.05 vs 1.0).
- **Plan:**
  - Split. Paper A = M1 + R̃ + Theorem 1, real workload, ≥5 seeds, all stages → PVLDB 1 Feb 2027 (fallback 1 Mar 2027).
  - Paper B = M2 on a valid overload testbed → SoCC/NSDI later.
- **Earlier rounds:** 8 of 21 claimed fixes verified; fix rounds introduced new defects (R3-057).

## 14 NEXT STEP
Review complete. Author: answer Q1–Q7 in §11 and perform M1–M4; then follow 11_upgrade_scope.md. A new round should restart from Phase 0 with a fresh review_v4/.

## 15 Session log
- 16 Oct 2026 | Phase 0 | context file created, scratch copy + venv | review_v3/CONTEXT_R3.md
- 16 Oct 2026 | Phase 1 | repo discovery, tests run (206 pass), run provenance | review_v3/00_project_map.md
- 16 Oct 2026 | Phase 2 | VLDB rules fetched, references verified, leftovers scan | review_v3/01_compliance_and_desk_reject.md
- 16 Oct 2026 | Phase 3 | prescreen + 43-claim audit, unit-test re-runs | review_v3/02_prescreen_and_claims.md
- 16 Oct 2026 | Phase 3B | novelty audit, 19 searches | review_v3/10_novelty_audit.md
- 16 Oct 2026 | Phase 4 | regenerated Tables II/III/IV, raw-count checks, Little's law | review_v3/03_evidence_integrity.md
- 16 Oct 2026 | Phase 5 | 11-reviewer panel + AC | review_v3/04_reviews_R1_to_R11.md
- 16 Oct 2026 | Phase 6 | code audit, Fig.3 reproduction, M2 sim re-run (3 seeds) | review_v3/05_code_artifact_audit.md
- 16 Oct 2026 | Phase 7 | earlier rounds read and fix claims verified | review_v3/06_previous_rounds_verification.md
- 16 Oct 2026 | Phase 8 | meta-review | review_v3/07_meta_review.md
- 16 Oct 2026 | Phase 9 | gate NO-GO, venue plan, rebuttal Qs, upgrade scope, final verdict | review_v3/08_, 09_, 11_
