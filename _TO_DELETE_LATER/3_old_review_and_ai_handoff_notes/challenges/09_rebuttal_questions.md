# 09 — Top 10 hard questions for the authors (Round 3)

These are the questions a PC is most likely to ask. For each one the author should prepare a short answer that rests on an artifact (file + command). Today, the honest answer to most of them is "we cannot", so each entry says what has to exist before submission.

| # | Question | Source | What the answer must point to |
|---|---|---|---|
| 1 | "Several references list authors who did not write those papers (Metastable Failures in the Wild, Scaling Memcache, DAGOR), and the Breakwater entry has the wrong title and venue. How were the references produced?" | 01 ref table, R3-006 | A regenerated .bib from DBLP and an honest one-line explanation. There is no rebuttal for this after submission; fix it before. |
| 2 | "Where are the raw logs behind Table III? Re-running `aggregate_m2.py` on your artifact gives G = 0.57 and 0% success." | 03 §1, R3-042 | New `runs_m2/` from a documented testbed run; one command regenerates the table. |
| 3 | "In your testbed a heavy query (120 ms) always exceeds the 80 ms timeout, and retries are redrawn as heavy w.p. 0.15. How can retries cause *more* failures in this design?" | `tb_m2.py:315`, 03 §5 | A load-dependent workload (real CPU/IO, same statement on retry) with failure rate rising with offered load. |
| 4 | "Your simulator removes timed-out requests before the server works on them. How can it exhibit metastability or goodput collapse?" | `m2sim.py:283–306`, R3-045 | Wasted-work model plus a trigger-then-removal experiment showing a sustained bad state. |
| 5 | "BullwhipGuard is bolded as best in Table IV but has higher backlog than DAGOR/CoDel and loses to a static budget in the stable regime you omit. What is the evidence it is better than Envoy-style budgets or SRE adaptive throttling?" | CL-22, CL-27, 10 N3 | Full-regime table with those baselines. Otherwise remove the claim. |
| 6 | "Theorem 1 requires s > 1, but every staggered experiment uses s = 1.0 (or 0), and the proof is marked DRAFT. Does the inversion hold in the theorem's own regime?" | CL-04, CL-37, `:192` | Proof, plus a sweep over s with seeds and CIs. |
| 7 | "Your lead-time sweep shows variance *falling* from 23,234 to 6,630 as L grows, yet the paper claims quadratic amplification (Chen et al.)." | CL-21, `m2sim.py:386` | A correct lead-time model (information delay), or drop the claim. |
| 8 | "The write-path numbers (18.5 → 62.8, +118%, 82%, 58%) come from a unit test; re-running it gives 88.6 → 436.5. And the text says 'real 40P01/40001 exceptions' from a simulator. Which is it?" | CL-24–26, `:439–445` | Either real write runs on PostgreSQL with raw logs, or remove the section. |
| 9 | "Stage B is labelled 'overload' but Little's law gives ρ ≈ 0.16; Stage A is labelled 'low-load' at ρ ≈ 0.80 and is omitted, and that is where coalescing is not significant and H4 fails. Why was it left out?" | 03 §3, §5 | All stages reported, with ρ for each, and Stage A re-run with valid lag. |
| 10 | "How does this differ from arXiv 2608.25403 (Retry Amplification, Adaptive Retry Budgeting), Vattani et al. (XFetch), and the VLDB load-control work of Heiss & Wagner / Mönkeberg & Weikum? R̃ looks like a thinning-normalised Fano factor." | 10 N3–N5 | A related-work paragraph and a one-sentence delta for each; the novelty claim narrowed to the framing plus Theorem 1. |

**Reserve questions** (likely from a DB reviewer):
- Why `pg_sleep` on 1,000 rows?
- Is PgBouncer 1.22 or 1.26 (`aggregate_m2.py:63`; image unpinned)?
- Why does `reproduce.py --figures` empty `m1_results.md`?
- Is the TMLR version still under review?
