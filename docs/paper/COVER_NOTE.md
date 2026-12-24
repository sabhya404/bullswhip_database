# Cover Note — Submission Draft

**To:** [Professor's name]
**From:** Sabhya Agarwal
**Re:** *Bullwhip-Style Variance Amplification in Cache–Pooler–Database Pipelines: A Measurement and Simulation Study of Cache Expiry and Client Retries*
**Date:** 28 November 2026
**Attached:** `paper_final.tex` (+ `references_final.bib`), Overleaf bundle `paper_final_overleaf.zip`

---

Dear [Professor's name],

Please find attached the finalized draft of my paper. This note summarizes what it
contributes, how I verified it, where I believe it should be submitted, and what remains to
be decided — so you can judge it quickly.

## What the paper does

It studies two well-known failure patterns in the request path of a data-intensive service —
**cache stampedes** (synchronized cache expiry sending bursts of duplicate reads to the
database) and **retry storms** (client timeouts adding load when the backend is already slow) —
through the lens of the supply-chain **bullwhip effect**. It maps cache expiry to *order
batching* and client retries to the *rationing game*, introduces a thinning-normalized
dispersion ratio ($\tilde{R}$) to measure where variance is amplified, and evaluates mitigations
in both simulation and on a real Redis → PgBouncer → PostgreSQL stack running real SQL
(indexed range joins, 5-table IMDb cast joins, and TPC-C read/write OLTP).

## Main contributions (each tied to committed code and data)

1. **A framing and a metric.** Cache expiry and client retries cast as bullwhip causes, with a
   dispersion ratio that separates real amplification from a cache merely removing traffic, and
   with its false-positive rate and statistical power *measured*, not assumed.
2. **Coalescing cuts backend variance, and the benefit scales with query cost.** On a
   pre-registered real-stack round it removes a large share of backend variance; on real IMDb
   5-table joins the reduction is ~30% (significant), versus a few percent on cheap queries.
3. **A non-obvious result on TTL staggering.** Deterministic staggering helps *only* if it keeps
   popular keys apart; round-robin *in popularity order* is worse than random jitter once the
   refetch spans two or more ticks.
4. **An honest negative result.** Dispersion-based retry throttling protects read-heavy surges
   but **fails under TPC-C write-lock contention** — admission control remains essential.
5. **A reproducible artifact.** Every number in the paper regenerates from committed raw data by
   a single command; the measurement testbed is reusable.

## Verification / integrity

- All automated checks pass; every number in the text regenerates bit-for-bit from the
  committed result files.
- The references were checked against arXiv/OpenAlex; none are fabricated.
- The paper reports its own withdrawn claims and negative results rather than hiding them.
- I independently re-ran the headline experiments on a fresh Docker stack (PostgreSQL 16) and
  the main claims reproduced in direction, with the IMDb coalescing reduction significant at
  three seeds.

## Honest limitations (stated plainly in the paper)

Single host and few seeds; IMDb/TPC-C use real schemas and real SQL but **synthetic Zipf access
popularity** (clearly labeled as such); the central utilization × coalescing interaction could
not be measured because the closed-loop load generator overloads first. These bound the claims
to "a measurement study showing X on a real stack," not a general model.

## Where I propose to submit

The profile — honest, reproducible measurement + simulation with artifact value — fits a
performance/dependability venue rather than a top systems conference. In priority order:
**ACM/SPEC ICPE** (best fit; its artifact-badge culture rewards the reproducibility),
**MASCOTS**, **SRDS** (for the metastability half), or the **HotCloudPerf** workshop for a
faster first publication.

## What I would value your guidance on

1. Venue choice and timing among the options above.
2. Whether to invest in the one experiment that would most strengthen it — a **non-blocking load
   generator** to measure the utilization × coalescing interaction at scale.
3. Anonymization and formatting for the chosen venue (the draft includes a one-line toggle for
   double-blind submission).

Thank you for your time; I am happy to walk through the code, the data pipeline, or any result
in detail.

Sincerely,
Sabhya Agarwal
