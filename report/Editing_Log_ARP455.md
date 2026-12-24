# Editing log: Minor_Project_Report_ARP455_Bullwhip

Revised file: `report/Minor_Project_Report_ARP455_Bullwhip_REVISED.docx`. The original DOCX is unchanged.
Before/after wording for every row below: `report/Phase2_Review_FINAL.md`.

## 1. What was done

- 53 paragraphs edited, plus one cell of the Abbreviations table (TPC-C expansion). Two long paragraphs were split for readability: Section 6.3 into two, Section 6.4 into three.
- Edits were made inside the existing text runs, so bold lead-ins, fonts, spacing, numbering, headers and footers are as they were.
- Not touched: Algorithm 1 and 2, all six tables (apart from the one abbreviation cell), all five figures and captions, the reference list, the cover page, the Table of Contents entries.
- Voice: Declaration and Acknowledgement now use "I" (single author). The body stays impersonal.
- Approved claim-level items A–E are applied. Items F–H are still open (Section 4).

## 2. Verification (original vs revised)

| Check | Result |
|---|---|
| Numbers lost | None |
| Numbers added | Citation years (1997 Lee; 2013 Nishtala; 2022 Huang; 1983 Whitt), cross-references (Algorithm 1, Section 5.2, 5.5, 6.4, Table 1, L0–L3), and the corrected list labels Table 2–6 and Figure 2–5 |
| Figures / tables / sections | 5 figures, 7 tables, 3 sections: all present and unchanged; image files byte-identical |
| Untouched paragraphs | 0 changed paragraph properties; styles, numbering, footers, settings identical |
| Pagination (checked in Word) | 30 pages in both; every chapter starts on the same page as before; no blank page |
| Lists | The List of Tables and List of Figures showed "Table 1" / "Figure 1" for every entry (stale fields). Labels corrected to Table 1–6 and Figure 1–5; page numbers were already right |
| Similarity / plagiarism | NOT run. No similarity report exists, so no claim about originality is made (Section 3) |

## 3. Plagiarism and attribution notes

- Run your university's similarity tool on the revised file before submission. These passages are the most likely to match other text, because they define standard terms: the bullwhip definition (1.2), the cache-stampede definition (2.2), and the metastable-failure definition (2.3, now rephrased with the Bronson et al. attribution kept).
- Attribution was added or kept, never removed. Added: Whitt (1983) in Section 5.4; Nishtala et al. (2013) and Huang et al. (2022) in Section 1.3 (you must confirm those two fit).

## 4. Unresolved items (need you, not me)

### 4.1 Open claim-level items from the audit

| # | Where | Issue | What I need |
|---|---|---|---|
| F | Table 3, p99 row | "17.1 ms → 1.0 ms" has no direction label | Confirm it is no coalescing → coalescing, then add the label |
| G | Abstract, 1.4, 6.3, 7.1 | "The throttle protects read surges" has no result in Chapter 6 | A table/figure pointer, or a sentence reporting that result |
| H | Abstract, 6.3, 7.1 | "Unbudgeted retries" is never defined; Table 5 says "Exponential-jitter retries" | A one-line definition at first use |
| — | Tables 3 and 6 | Only the 29.5% cell is marked "(significant)"; the text now says both reductions are significant (the 4.4% interval [1.6%, 7.2%] excludes zero) | Add "(significant)" to the 4.4% cells, or tell me to leave the tables as they are |
| — | Tables 4 and 5 | No explanatory sentence before the Section 6.3 discussion | Optional: one sentence each restating the table |

### 4.2 Citation issues

- **Mehan & Saluja (2026)** is in the reference list but is cited nowhere in the text. Cite it where it belongs (probably Section 2.3, retry amplification) or remove it. I did not guess where.
- **CoDel** (Section 2.3) is named without a citation. Nichols & Jacobson, "Controlling queue delay", CACM 2012, is the usual source; verify it before adding it to Chapter 8.
- **Section 1.3**: confirm that Nishtala et al. (2013) and Huang et al. (2022) support "well-documented causes of large-scale outages", or delete the bracket.
- **Cache-stampede definition (2.2)** has no source attached.
- **Uncited standard methods**: Holm correction, circular block bootstrap, common random numbers, Fano factor / index of dispersion, Zipf popularity, single-flight; also the TPC-C specification, the IMDb dataset terms, and the Redis, PgBouncer and PostgreSQL documentation (all named in the Acknowledgement).
- **Section 2.2 vs 2.5**: 2.2 says the stampede literature does not consider deterministic staggering of expiry phases, while 2.5 lists "TTL staggering" among mitigations "the systems literature already uses". Clarify which kind of staggering each means.
- **Section 2.6** now reads "No work surveyed here..." instead of "No prior work...". Change it back only if you can support the wider claim.
- **Algorithm 1**: the `|1 − G|` term is attributed to the classical splitting relationship, which covers thinning (G < 1). Check how G > 1 is justified. Left unchanged.
- **"Four strands" vs five rows**: Chapter 2 says four strands, Table 1 has five rows (metastable failures and overload control are separate rows). Left as is.

### 4.3 Missing method details (not invented)

- The first real-stack campaign (Figure 4) is never described: seeds, workload, design.
- "Tick" has no stated duration, so the "one tick" validity rule cannot be checked against the 1.2 ms lag in Table 5.
- Section 5.3 is titled "Hardware and Software Used" but gives no CPU, RAM or host OS. Python is listed as "3.x" although Section 4.6 claims pinned versions.
- BullwhipGuard threshold τ and window length are not stated. The ten retry/admission policies (4.3) are not listed; Table 5 shows four.
- Seed counts for Tables 3 and 5 are not stated (Table 4: five seeds).
- Section 5.3 calls item (i) "synthetic indexed range joins" but then says table contents and SQL are real in all three workloads. Say whether "synthetic" refers to the data or to the query.
- False-positive rate and power of the metric (Abstract, 1.4, 5.4) are described but no values are reported.

### 4.4 Front matter and formatting decisions held back

- Supervisor's certificate contains a technical claim about regenerating results from committed code. The supervisor should agree to it, or it should move to the Declaration only.
- Declaration: "independently reproduced" does not say by whom.
- Academic Session "2027" for a Semester 7 student: check the intended session.
- Cover page: a `|` follows "Bachelor of Technology (B.Tech.)" and "Semester: 7" sits on the next line. Possibly intentional; left alone.
- Abbreviations table: CRN is now used (5.2) and RR is now defined (5.5) in the text, but RR has no row, and QPS and ρ are listed but never used.
- Document properties show author "python-docx" and a 2013 creation date. Set the author in File > Info if that matters for submission.
- About 70 empty paragraphs are used for vertical spacing on the front pages. Left alone, since removing them would shift pages.
- If you edit further in Word, refresh fields once with Ctrl+A, then F9, and choose "Update entire table". In my test, that refresh also removed the blank spacer lines between figure-list entries.

## 5. Edit-by-edit list

| Para | Location | Starts with | What changed and why |
|---|---|---|---|
| P0028 | Certificate | This is to certify that the project report entitled “Bu... | Typographic only: stray spaces before ')' and ',' and 'bonafide' -> 'bona fide'. Wording, names, numbers and session unchanged. |
| P0045 | Declaration | We hereby declare that the project report entitled “Bul... | Placeholder [Supervisor Name] replaced with the supervisor named on the cover and certificate. Single author, so 'We/our' -> 'I/my'. |
| P0046 | Declaration | We further declare that, to the best of our knowledge, ... | Single author voice. Original sentence attached 'except where due acknowledgement ... made' to 'fabricated result', which reads oddly; reordered so the exception applies only to other people's material. No claim added or removed. |
| P0051 | Declaration | Enrollment :07419051923... | Label made consistent with the cover page ('Enrollment No'). |
| P0063 | Acknowledgement | We would like to express our sincere gratitude to our s... | Single author voice; less ceremonial opening. Pronouns for the supervisor kept as 'their' (as in the original). |
| P0064 | Acknowledgement | We are thankful to the University School of Automation ... | Single author voice; same content and same list of acknowledged projects. |
| P0065 | Acknowledgement | Finally, we thank our families and friends for their co... | Single author voice. |
| P0182 | Abstract | Data-intensive services answer reads through a three-ti... | Smoother phrasing; Lee et al. given its year (the full reference is already in Chapter 8). Content unchanged. |
| P0183 | Abstract | To measure amplification we introduce a thinning-normal... | 'we introduce' -> impersonal; one long sentence split in two; 'rather than assumed' -> 'not assumed'. Metric definition, 90% example and workloads unchanged. |
| P0184 | Abstract | The results are reported honestly. On real hardware eve... | Items A, B, E applied. A: 'worst staggering strategy' -> highest variance of the policies compared, with the not-distinguishable-from-jitter caveat (Table 4 interval [0.96, 1.53] includes one). B: both coalescing reductions are significant (Table 3 CI for 4.4% is [1.6%, 7.2%]). E: 'On real hardware' -> 'On the real stack'. Also earlier: removed 'The results are reported honestly' and 'honest negative result'. |
| P0188 | 1.1 Background | Modern web and data services are expected to answer mos... | Two sentences merged to remove the 'To achieve this they...' filler; content unchanged. |
| P0189 | 1.1 Background | This layered design is highly effective on average, but... | Less stock phrasing ('subtle failure mode'), shorter sentences merged. Same argument. |
| P0191 | 1.2 The Bullwhip Analogy | The same phenomenon is well known in supply-chain manag... | 'The same phenomenon' -> 'A similar phenomenon' (the section is an analogy). Definitions of the two causes folded into their sentences. Citation and four-cause count retained. |
| P0192 | 1.2 The Bullwhip Analogy | This report takes that analogy seriously and asks wheth... | 'takes that analogy seriously' removed; question kept. |
| P0194 | 1.3 Motivation | Cache stampedes and retry storms are among the most com... | UNSUPPORTED CLAIM: 'among the most common causes of large-scale outages' had no citation. Softened to 'well-documented' and attached two references already in Chapter 8 (Nishtala 2013 for stampedes/thundering herds; Huang 2022 for retry-driven failures). PLEASE CONFIRM these two citations fit; otherwise delete the bracket. Rest is light tightening. |
| P0196 | 1.4 Scope and Contributions | The study is deliberately bounded to a single-host depl... | Light tightening only. |
| P0199 | 1.4 Scope and Contributions | An empirical result on coalescing. On a real stack, req... | Item B applied for consistency (Section 1.4): only the 29.5% was called significant; the 4.4% interval also excludes zero. 'scales with' -> 'grows with' kept from the earlier edit. |
| P0200 | 1.4 Scope and Contributions | A non-obvious result on staggering. Deterministic stagg... | Item A applied to the Section 1.4 bullet: 'is worse than random jitter' -> 'gave higher backend variance than random jitter, although the difference is not statistically distinguishable'. |
| P0201 | 1.4 Scope and Contributions | An honest negative result. A dispersion-based throttle ... | 'honest' dropped from the lead-in (the word appears six times in the report). |
| P0204 | 1.5 Organization of the Report | The remainder of this report is organised as follows. C... | Chapter 2 and 3 descriptions now match what those chapters actually contain (Chapter 2 opens with the four strands; Chapter 3 states three research questions). |
| P0207 | Ch 2 | This chapter reviews the work most relevant to the proj... | Table 1 was never referred to in the text. Added a short pointer inside the existing sentence (a longer added sentence pushed Table 1 to the next page and left Chapter 2 spilling onto a near-empty third page). The text still says 'four strands' while Table 1 has five rows (metastable failures and overload control are separate rows): left as is, listed as an open item. |
| P0209 | 2.1 The Supply-Chain Bullwhip Effect | Lee, Padmanabhan and Whang (1997) formalised the bullwh... | 'in an unusual direction' removed (opinion without support). Framework, four causes and the two used are unchanged. |
| P0211 | 2.2 Cache-Stampede Mitigation | A cache stampede (or “thundering herd”) occurs when a p... | Kept close to the original (Nishtala 2013 and Vattani 2015 attributions and wording untouched). Only the last two clauses are tightened into one sentence. The definition of a cache stampede still has no source: see open items. |
| P0213 | 2.3 Metastable Failures and Overload Control | Bronson et al. (2021) introduced the notion of metastab... | OVERLAP RISK: the first sentence followed the usual one-line definition of a metastable failure. Re-structured in different words, attribution to Bronson et al. kept. 'Crucially' dropped. 'All of these' now scoped to the three named schemes. CoDel still has no citation: see open items. |
| P0215 | 2.4 Measuring Traffic Variability | In queueing theory, the variability of a traffic stream... | Sentence structure only; Whitt (1983), the splitting formula and the 'observed-over-expected' contrast are unchanged. |
| P0218 | 2.5 Positioning of This Work | Taken together, the four strands leave a specific openi... | Cut the repeated restatement of the gap (it is also in 2.3 and 2.6) and the framing sentence 'sits precisely at that intersection', whose content the next sentence already carries. 'never to dispersion' (absolute) -> 'not to dispersion'. 'operationalises' -> 'turns ... into'. Same three strands and same three mitigations (coalescing, TTL staggering, admission control). |
| P0220 | 2.6 Research Gap | No prior work measures where variance is amplified acro... | UNSUPPORTED ABSOLUTE: 'No prior work' cannot be shown by a survey of ten references. Scoped to 'No work surveyed here' (kept short so the section stays within its page). Please confirm you are comfortable with the narrower claim. |
| P0223 | Ch 3 | Layered caching and pooling are designed to reduce the ... | One clause tightened. Argument and the three needs (i)-(iii) unchanged. |
| P0224 | Ch 3 | Formally, the project addresses the following problem: ... | 'honestly' dropped. The three-part problem definition is unchanged. |
| P0225 | Ch 3 | A concrete example makes the difficulty vivid. Suppose ... | 'makes the difficulty vivid' -> 'shows the difficulty'. Added a closing sentence that leads into the three research questions, which previously appeared with no introduction. Example (90% hit rate, shared TTL, batch of refill queries) unchanged. |
| P0231 | Ch 4 | The study is implemented as a small number of focused, ... | Light tightening. Same claim about independent, testable modules. |
| P0233 | 4.1 Dispersion-Metric Module | This module computes the amplification metric R̃ from a... | Added a pointer to Algorithm 1 so the module and the algorithm are linked. Estimators and bootstrap unchanged. |
| P0235 | 4.2 M1 Simulator — Cache Expiry | A tick-based discrete-event simulator of an on-demand c... | The original was a sentence fragment (no subject or verb). Added 'This module is'. Features of the simulator unchanged. |
| P0237 | 4.3 M2 Simulator — Client Retries | A tick-based simulator with Poisson arrivals, a bounded... | Same fragment problem as 4.2. 'the ingredient that makes' -> 'what makes'. The ten policies and the wasted-work mechanism are unchanged. |
| P0239 | 4.4 Real-Stack Load Generator and Driver | A Python load generator issues Poisson-timed, Zipf-dist... | 'single-flight' is used without explanation; added a short gloss that matches how Section 6.1 describes coalescing (concurrent misses for one key collapse into a single refill). Added a pointer to the four layers defined in 5.2. |
| P0243 | 4.6 Automated Test Suite | A separate test suite validates the metric, the simulat... | Slightly shorter; 'rather than being mistaken' -> 'and not mistaken'. Test examples and the reproducibility claim unchanged. |
| P0246 | Ch 5 | The methodology combines three layers of evidence — ana... | 'reported rather than hidden' replaced with a plain statement. Three layers of evidence and the agreement-in-direction rule unchanged. |
| P0248 | 5.1 Objective of the Project | The objective is to measure, explain and reduce varianc... | 'principled' and 'genuinely' removed (filler). Objective unchanged. |
| P0250 | 5.2 Design of Experiment and System Flow | The experimental system mirrors a production read path.... | First two sentences merged for flow. Path, four layers L0-L3 and the pointer to Figure 1 unchanged. |
| P0253 | 5.2 Design of Experiment and System Flow | The second real-stack campaign was pre-registered: the ... | The abbreviation CRN (common random numbers) is listed in the abbreviations table but never used; used it here where the identical-request-stream design is described. Long second sentence split. Validity rule, 1% threshold and pre-registration statement unchanged. |
| P0257 | 5.3 Hardware and Software Used | Three SQL workloads of increasing realism are used: (i)... | 'stated plainly' -> 'stated explicitly'. Three workloads, 367,955 titles and the Zipf caveat unchanged. |
| P0262 | 5.4 Data Flow Diagram and Measurement Metric | Amplification is measured with a thinning-normalized di... | Whitt (1983) attached where the splitting relationship is first used as the null (it is cited in 2.4 but was uncited here). 'documented rather than concealed' replaced with a pointer to Section 6.4, where both blind spots are discussed. Definition of R~ and the FPR/power statement unchanged. |
| P0266 | 5.5 Algorithms Used | The staggering policies compared for cache expiry are: ... | 'RR' is used in Table 4 but never defined; defined it here at first use. Policy list unchanged. |
| P0268 | 5.6 Statistical Analysis | Contrasts between two policies are computed as the geom... | Two long sentences broken at the semicolon. Statistical method, 95% t-interval, Holm correction and bootstrap block length unchanged. |
| P0273 | 6.1 Snapshots of Results Obtained | The simulators establish the mechanisms in a controlled... | Typo: 'M1cache-expiry' -> 'M1 cache-expiry'. Nothing else changed. |
| P0276 | 6.1 Snapshots of Results Obtained | The simulator makes the mechanism unambiguous. Under sy... | 'makes the mechanism unambiguous' and 'exactly as ... predicts' are stronger than a simulation can claim; toned to 'shows the mechanism clearly' and 'as ... predicts'. All dispersion figures (three to four orders of magnitude, order one, below one) unchanged. |
| P0278 | 6.2 Graphs and Tables | On the real stack, the same mechanisms reproduce in dir... | Items C and D applied. C: 'three load stages' -> the three conditions named in the Figure 5 caption (ample pool, tight pool, periodic cache flush). D: 'is worse than random jitter' -> 'tends to be worse than random jitter'. |
| P0288 | 6.3 Comparative Analysis | Comparing the simulator and the real stack is the most ... | 'honest limits' -> 'limits' (see the repeated 'honest' wording). |
| P0290 | 6.3 Comparative Analysis | Two conclusions follow. First, every qualitative claim ... | Items A, B, E applied in Section 6.3. Paragraph split into two kept from the earlier edit; 'honest negative result' and 'rather than estimated with a misleading number' simplified. (Paragraph split in two or three.) |
| P0292 | 6.4 Threats to Validity | Internal validity is protected by the paired, schedule-... | Split into three short paragraphs (internal, external, construct validity). 'far more likely to transfer' softened to 'more likely' (a prediction, not a measured result). 'rather than quietly discarded' -> 'and not discarded'. All three validity arguments kept. (Paragraph split in two or three.) |
| P0296 | 7.1 Conclusion | This project asked whether the supply-chain bullwhip ef... | Items A, B, E applied in the Conclusion. Also earlier: 'scales with' -> 'grows with'; removed 'no result or citation was fabricated' (kept in the Declaration). |
| P0298 | 7.2 Limitations | The study is bounded by a single-host deployment and a ... | 'un-measured' -> 'unmeasured'; one run-on sentence split. Same four limitations. |
| P0301 | 7.3 Future Scope | More seeds and harsher regimes. Additional seeds would ... | LOGIC: 'would turn the directional result into a statistically significant one' assumes the outcome of an experiment that has not been run. Reworded so that more seeds could show whether it is significant. No result changed. |
| Table cell | Abbreviations table | TPC-C | "Transaction Processing Council" → "Transaction Processing Performance Council" (name correction only). |