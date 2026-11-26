# 01 — Desk-reject and compliance screen (Round 3)

Reviewer: Claude Opus 5.5, 16 Oct 2026. Paper: `docs/paper/paper_unified_anonymized.tex` (D4).
Assumed target (D2, Q1): **VLDB 2027 = PVLDB Vol. 20, Regular Research paper**.

## Venue rules used (fetched 16 Oct 2026)
| Rule | Value | Source |
|---|---|---|
| Deadlines | Rolling monthly: paper due 1st of month 5 PM PT, abstract due the 25th of the previous month. Next: abstract **25 Oct 2026**, paper **1 Nov 2026**. Last deadline for VLDB 2027: 1 Mar 2027 | https://vldb.org/pvldb/volumes/20/submission/ |
| Page limit | Regular research: 12 pages, references excluded; appendices and acknowledgements count | same |
| Blind policy | **Single-blind**: names and affiliations must be on the first page | same |
| Concurrent submission | Not allowed. Overlap > 4 pages with any other work must be cited and explained | same |
| Resubmission embargo | 1 year after a research-track reject | same |
| Caps | Max 2 papers per author per monthly deadline, 12 per volume | same |
| Reviewer nomination | One author with ≥ 2 papers at SIGMOD/VLDB/ICDE/EDBT/CIDR must serve as reviewer. Otherwise name the "best-qualified author", for EiC consideration | same |
| Artifact | Code and data expected in a public archival repository | same |
| Template | Must strictly follow the PVLDB template (ACM-based, on GitHub/Overleaf). A missing PVLDB reference-format block, artifact-availability block or copyright block can lead to desk rejection | https://vldb.org/2027/formatting-guidelines.html |
| AI policy | None on the PVLDB pages. PVLDB uses an ACM-based template; ACM policy requires disclosure of generative-AI use (in the acknowledgements), and AI cannot be an author. The ACM page itself returned 403, so this is known only from secondary sources: **partially verified** | ACM policy page (403); secondary sources |

## Check table
| # | Check | Result | Evidence | Fix |
|---|---|---|---|---|
| C1 | Template | **FAIL** (desk-reject risk) | `paper_unified_anonymized.tex:1` uses `\documentclass[10pt,conference]{IEEEtran}`; `:514` uses `\bibliographystyle{IEEEtran}`. No PVLDB reference-format block or artifact-availability block. | Port to the PVLDB Vol. 20 template, with the `\pvldb...` macros, artifact URL and ACM reference style. Effort ~1 day. |
| C2 | Page limit (12 + refs) | **UNVERIFIED** | No compiled PDF; pdflatex, tectonic and latexmk are not installed (E6). The body has ~7,300 words after stripping macros, plus 8 floats (4 figures, 4 tables). That estimates to ~9–11 pages in a PVLDB two-column layout, so it probably fits. | Compile in the PVLDB template and count the pages. Appendices count towards the 12. |
| C3 | Track and type | UNVERIFIED (Q1) | Content is an empirical and analytical systems paper. It fits Regular Research; EA&B would need a reproducibility package. | Author confirms the track. |
| C4 | Blind rules | **FAIL** for VLDB | `:22–24` "Anonymous Authors / Paper Under Double-Blind Review". VLDB is single-blind and requires names and affiliations, so an anonymous submission can be desk-rejected as an incomplete or non-compliant author block. (For a double-blind backup venue, this version is the right one.) | Use the named version (`paper_unified_m1_m2.tex` author block) in the PVLDB template. Remove the "double-blind" text. |
| C5 | Originality / dual submission | **UNVERIFIED — author must check** (possible FATAL) | CONTEXT_HANDOFF.md says the work was submitted to TMLR on OpenReview on 14 Oct 2026 and that a reject letter arrived around 15 Oct. That timeline is implausible for TMLR, so it is **SUSPECTED**. The OpenReview forum is behind a browser check that I did not bypass. A ResearchGate preprint (CC BY 4.0, DOI 10.13140/RG.2.2.26891.04646) exists; the DOI resolves (E-ref). | (a) If the TMLR submission is still under review, **withdraw it on OpenReview before submitting to VLDB**. Concurrent review is forbidden. (b) Preprints are allowed, but cite or declare the ResearchGate version in the cover letter if the overlap is > 4 pages. |
| C6 | Artifact | PARTIAL | Code, tests and raw counts exist in the repo; 206 tests pass (E4). But the repo is **not git** and has no public archival URL or DOI for the code. M2 real-stack raw data does not support the paper (R3-001). | Make a public GitHub repo plus a Zenodo DOI, add the PVLDB artifact block, and fix R3-001 first. |
| C7 | AI-use disclosure | **FAIL** | No acknowledgements and no AI statement (grep for acknowledg/LLM/generative: none). CONTEXT_HANDOFF documents heavy use of an AI assistant for code, analysis and writing. | Add an acknowledgements disclosure in the ACM style: which tool was used, and for which tasks. |
| C8 | Ethics / human subjects | PASS | No human subjects, no personal data in experiments. | — |
| C9 | Licenses | PARTIAL | The ResearchGate preprint is CC BY 4.0, which is fine for VLDB (preprints allowed). Docker images (redis:7-alpine, postgres:16, edoburu/pgbouncer) are OSS. The repo has no LICENSE review done here (see Phase 6). | Add a LICENSE to the artifact. |
| C10 | Leftovers | **FAIL** | `:192` and `:248`: proof titles contain "**(DRAFT - needs human verification)**". Abstract `:34` says "Token-Bucket Retry Budgets", but `src/m2sim.py` implements a cumulative quota, not a token bucket (R3-0xx, Phase 6). Abstract says "pre-registered hypothesis H4", and no pre-registration exists in the repo (Phase 3). Hardware text `:297` says "dedicated hardware" (R3-004). | Remove the DRAFT tags only after the proofs are actually checked. Fix terms. Remove "pre-registered" unless a dated registration exists. |
| C11 | Abstract complete | PASS (format) | The abstract exists (`:34`). Its numbers are audited in Phase 3/4. | — |
| C12 | COI / caps / reviewer nomination | **UNVERIFIED — author must check** | The author is a student (CONTEXT_HANDOFF). If no co-author has ≥ 2 SIGMOD/VLDB/ICDE/EDBT/CIDR papers, the submission must name a "best-qualified author", and the EiC may decide. | Add an experienced co-author or advisor, or prepare the nomination. |
| C13 | References | **FAIL** (credibility, possibly integrity) | See the reference table below. 3 cited entries have **fabricated author lists**, and 1 has a wrong venue and title. | Replace every entry with publisher or DBLP BibTeX. |
| C14 | Self-plagiarism / overlap with own preprint | UNVERIFIED | The ResearchGate preprint (14 Oct) is likely near-identical. | Declare it in the submission form. |
| C15 | Figures | MINOR | 4 raster PNGs (`:281,329,347,387`). | Use vector PDFs. Check readability in grayscale. |

## Reference audit (19 cited keys; `references.bib` has 31 entries)
Verification: Crossref API via `xref.py` (E-ref1) and web search (E-ref2). DBLP was rate-limited (HTTP 429).
| Key | Cited? | Status | Evidence | Fix |
|---|---|---|---|---|
| lee1997information | yes | OK | Crossref DOI 10.1287/mnsc.43.4.546 | — |
| chen2000quantifying | yes | OK | DOI 10.1287/mnsc.46.3.436 | — |
| forrester1961industrial | yes | OK (book) | Standard | — |
| sterman1989modeling | yes | OK | Crossref | — |
| leland1994self | yes | OK | DOI 10.1109/90.282603 | — |
| welford1962note | yes | OK | Crossref | — |
| reiser1980mean | yes | OK | Crossref | — |
| welsh2001seda | yes | OK | Crossref (SOSP'01) | — |
| nichols2012controlling | yes | OK | CACM 55(7):42–50, Crossref | — |
| jacobson1988congestion | yes | OK | Crossref | — |
| finch2009incremental | yes | OK | Feb 2009 note, University of Cambridge Computing Service ([source](https://fanf2.user.srcf.net/hermes/doc/antiforgery/stats.tex)) | Add a URL. |
| beyer2016site | yes | OK (book), **misused** | The SRE book is cited at `:50` for "exponential backoff with full jitter". "Full jitter" comes from the AWS Architecture Blog (Brooker, 2015) / Builders' Library. | Cite the right source. [VERIFY CITATION] |
| vattani2015optimal | yes | **ERROR** | 3rd author is "Keegan Lowenstein" per Crossref, not "Kunal". Bib DOI 10.14778/2752936.2752945 ≠ Crossref 10.14778/2757807.2757813. | Fix the author and DOI. |
| bronson2021metastable | yes | **ERROR** (pages) | Crossref pages 221–227; bib has 161–167. | Fix. |
| brooker2015timeouts | yes | **ERROR** (year) | The Builders' Library article is undated on the page; the earliest dated third-party reference is Dec 2019 ([Lumigo](https://lumigo.io/blog/amazon-builders-library-in-focus-1-timeouts-retries-and-backoff-with-jitter)). The Builders' Library launched in 2019, so 2015 is wrong for this URL. | Use year 2019 (or "n.d.", accessed date). [VERIFY CITATION] |
| huang2022metastable | yes | **FABRICATED AUTHORS** | Bib: "Seymour Huang, Haoran Ma, Timothy Zhu, Nathan Bronson, Sanjeev Kumar". Real: Lexiang Huang, Matthew Magnusson, Abishek Bangalore Muralikrishna, Salman Estyak, Rebecca Isaacs, Abutalib Aghayev, Timothy Zhu, Aleksey Charapko ([USENIX](https://www.usenix.org/conference/osdi22/presentation/huang-lexiang)). | Replace with the USENIX BibTeX. |
| cho2020breakwater | yes | **WRONG TITLE / VENUE / AUTHORS** | Bib: "Breakwater: Bidirectional Credit-Based Admission Control for Microservices", ATC'20, with "Sangtae Ha" as an author. Real: "Overload Control for µs-scale RPCs with Breakwater", **OSDI '20**, Cho, Saeed, Fried, Park, Alizadeh, Belay ([USENIX](https://www.usenix.org/conference/osdi20/presentation/cho)). | Replace. |
| nishtala2013scaling | yes | **FABRICATED AUTHORS** | Bib lists "Alok Gautam, Igor Kozhukhov, Snehal Saran, Vikas Stribling, Abhishek Vma, Sanjeev Kumar". Real 13 authors: Nishtala, Fugal, Grimm, Kwiatkowski, Lee, Li, McElroy, Paleczny, Peek, Saab, Stafford, Tung, Venkataramani ([USENIX](https://www.usenix.org/node/172909)). | Replace. |
| zhou2018overload (DAGOR) | yes | **FABRICATED AUTHORS** | Bib: "Yan Zhou, Haibin Chen, Zhipeng Tang, …". Crossref: Hao Zhou, Ming Chen, Qian Lin, Yong Wang, Xiaobin She, Sifan Liu, Rui Gu, Beng Chin Ooi, Junfeng Yang. | Replace. |
| kahn1987inventories | no (uncited) | OK | AER 77(4):667–679 ([RePEc](https://ideas.repec.org/a/aea/aecrev/v77y1987i4p667-79.html)) | — |
| lindner (uncited) | no | ERROR | Real first names are Maik, Barry, Fiona; bib has Michael, Stuart, John. | Delete or fix. |
| akkermans (uncited) | no | ERROR | DOI is 10.1108/ijopm-10-2012-0402 (bib …2011-0401); the title also differs. | Delete or fix. |
| bray (uncited) | no | ERROR | DOI is 10.1287/mnsc.1110.1467 (bib …1466). | Delete or fix. |
| hopp2008factory, others uncited | no | not checked further | Uncited entries are not printed. | Delete from the .bib. |

**Pattern:** every recent systems paper (Breakwater, DAGOR, Metastable-in-the-wild, Memcache) has invented co-authors. Invented names such as "Sanjeev Kumar" appear in two different entries. This is the typical signature of LLM-generated BibTeX. A VLDB reviewer who knows these papers (many will) will read it as carelessness at best and as an integrity problem at worst. **Severity: FATAL for credibility until fixed** (effort: 1–2 hours).

## Desk-reject verdict
**Current version would very likely be desk-rejected at VLDB**:
- C1: wrong template (IEEEtran).
- C4: anonymous author block for a single-blind venue.
- C10: "DRAFT – needs human verification" printed in the proof headings.

All three are cheap fixes (≤ 2 days total). C5 (possible concurrent TMLR review) and C12 (reviewer nomination) must be settled by the author before any submission. The fabricated references (C13) are not a formal desk-reject criterion, but they are the single fastest way to lose a reviewer's trust.
