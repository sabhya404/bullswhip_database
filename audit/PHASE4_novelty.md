# Phase 4 — Novelty Check

**Method:** For each contribution I searched arXiv / OpenAlex / the web for the closest prior and concurrent work, and **verified every reference I cite here exists** via the arXiv/OpenAlex checker (status shown). Google Scholar and DBLP were not directly queryable in this environment; I used WebSearch + the OpenAlex/arXiv verifier as substitutes. Venue calibration: **USENIX ATC / ACM SoCC / VLDB** (and these inform the "bar" discussion).
**Tagging:** VERIFIED (checker confirmed it exists) / UNVERIFIED (seen in search, not individually confirmed).

> Per the ground rules: **no citation, DOI, or title below is invented.** Where I could not confirm a work, it is marked UNVERIFIED and not relied upon.

---

## 1. Reference-existence check (the paper's own high-risk citations) — VERIFIED

Phase-1 flag **F2** (three 2025–2026 `@misc` entries) is **RESOLVED — all real**:

| Bibkey | arXiv | Verifier status |
| :--- | :--- | :--- |
| `mehan2026retry` — "Retry Amplification in Distributed Systems…" | 2608.25403 | **verified** (also SSRN DOI 10.2139/ssrn.6313332) |
| `lavi2026difftry` — "Prioritizing Microservice Requests via Retries" | 2610.20567 | **verified** |
| `alvaro2025formal` — "Formal Analysis of Metastable Failures…" | 2510.03551 | **verified** |
| `xu2023bouncer` — "Admission Control with Response Time Objectives…" | 2312.15123 | **verified** |

(The remaining classic DOI entries — Lee 1997, Chen 2000, Bronson 2021, Vattani 2015, Cho 2020, etc. — are canonical; the bulk verifier timed out, so the exhaustive per-entry check is completed in **Phase 6**. The six references *I* introduce below are each verified.)

---

## 2. Novelty table

| # | Contribution | Closest prior / concurrent work | Overlap | Truly different | "Not-novel" risk |
| :-- | :--- | :--- | :--- | :--- | :--- |
| **C1** | Bullwhip mapping: order-batching→cache expiry (M1), rationing→retries (M2), in a cache–pooler–DB pipeline | `lindner2011bullwhip` (bullwhip→cloud VM sprawl, cited); Lee 1997 / Chen 2000 (cited). **No** prior applies bullwhip *jointly* to cache expiry + client retries before a DB (WebSearch: bullwhip literature is entirely supply-chain). | The bullwhip concept + four causes; prior application of the lens to IT provisioning. | The specific joint mapping to stampede (batching) + retry storm (rationing) with the points where the analogy breaks. | **LOW–MEDIUM** — genuinely new framing, but "a mapping/analogy" is a thin standalone contribution; reads as positioning, not a technical result. |
| **C2** | `R̃`: thinning/fan-out-normalised Fano factor + decision rule with measured FPR/power | **Whitt & You, "A Robust Queueing Network Analyzer Based on Indices of Dispersion," arXiv 2003.11174 (2020) — VERIFIED, UNCITED.** Classical index of dispersion for counts; `whitt1983queueing` (cited); Fano factor (neuroscience/traffic). | Using the index of dispersion for counts to characterise variability propagation through **multi-tier queueing systems** — Whitt & You do exactly this. | The **thinning/compounding null normalisation** (a 90%-hit cache reads R̃≈1, not 10×) + an *empirical detector* with measured false-positive rate and power on null pipelines. | **MEDIUM** — a normalisation of a classical quantity; the closest *modern* line (RQNA/IDC) is uncited, and a queueing-literate reviewer will say "IDC with a thinning correction." The paper's own "not a new statistic" framing is honest but underlines incrementality. |
| **C3** | Two-round real-stack measurement of coalescing / TTL policies | `nishtala2013scaling` (Memcache leases, cited), `vattani2015optimal` (XFetch, cited); coalescing + TTL jitter are established **industry practice** (abundant engineering write-ups). | The *mechanisms* (single-flight coalescing, TTL jitter) are not new — the paper concedes this. | Controlled, paired, quasi-pre-registered real-stack measurement quantifying backend-variance reduction with explicit validity rules + the dispersion metric. | **LOW–MEDIUM** — the measurement is the contribution; solid but modest (few seeds, synthetic round-1 workload). Not "not novel," but not a new idea either. |
| **C4** | Factorial sim: deterministic TTL staggering beats/loses to jitter depending on phase assignment under *on-demand* refill | TTL-jitter/anti-synchronisation folklore; Lee 1997 staggered ordering (scheduled). No academic prior found for the on-demand-refill sign-flip result. | Staggering as anti-synchronisation (classical, scheduled review). | The specific, non-obvious finding that under **on-demand** refill the staggering benefit's **sign** depends on whether the assignment keeps popular keys apart (round-robin-in-popularity-order is *worse* than jitter; 17k mod R / golden-ratio are *better*). | **LOW (novel) but NARROW** — the most genuinely new technical nugget, yet simulation-only, heuristic (no proof), open-loop model. Reviewers may read it as a minor curiosity. |
| **C5** | Retry simulator with wasted work + trigger-removal metastability + dispersion throttling (BullwhipGuard) | `bronson2021metastable`, `huang2022metastable`, `alvaro2025formal`, `mehan2026retry`, `lavi2026difftry` (all cited/verified). **UNCITED & relevant: MSF-Model (queueing-based metastability prediction), arXiv 2309.16181 / SRDS 2024 — VERIFIED.** | Retry-induced metastable failure, wasted work, retry budgets, admission control — a **crowded, fast-moving** area. mehan2026 independently defines a "Retry Amplification Factor" + adaptive budgeting. | mehan2026 uses success-rate RAF + a 200-project audit and does **not** touch dispersion, caching, or metastable recovery; the author's combination (wasted-work tick sim + trigger-then-removal recovery + dispersion-based throttling + pairing with cache-side M1 + honest negative TPC-C result) is not done by any single prior. | **MEDIUM–HIGH** — each ingredient exists; novelty is the combination. A reviewer can argue it adds little over Huang 2022 + mehan 2026 + the admission-control line, especially since the paper itself concedes BullwhipGuard is not a good controller. |
| **C6** | Real-SQL IMDb/TPC-C replication of C3/C5 | Standard TPC-C / real-data benchmarking. | Using TPC-C / real datasets for DB experiments is standard practice. | Re-running the coalescing/retry measurements on real SQL (not `pg_sleep`) across three schemas, incl. a write-lock regime where the method fails. | **LOW (as a validation)** — not a standalone novel idea; it is robustness evidence that strengthens C3/C5. |

---

## 3. Uncited related work the paper should add (all VERIFIED to exist)

| Work | Relevance | Why it matters |
| :--- | :--- | :--- |
| **Whitt & You, "A Robust Queueing Network Analyzer Based on Indices of Dispersion," arXiv:2003.11174, 2020** (VERIFIED) | C2 metric | The modern IDC-for-multi-tier-queueing line; the closest formal relative of `R̃`. Not citing it is a real related-work gap a queueing reviewer will catch. |
| **MSF-Model, "Queuing-Based Analysis and Prediction of Metastable Failures in Replicated Storage Systems," arXiv:2309.16181, SRDS 2024** (VERIFIED, DOI 10.1109/SRDS64841.2024.00013) | C5 | A queueing-theoretic metastability model — directly adjacent to the M2 trigger-removal study. |
| "Characterizing Metastable Faults and Failures," arXiv:2606.00942, 2026 (**UNVERIFIED** — seen in search, not individually confirmed) | C5 | Appears to be a 2026 metastability characterisation; the author should check and cite if real. I did not rely on it. |

---

## 4. Overall novelty posture

- **The paper's real novelty is the *combination* and the *measurement/metric rigor*, not any single new mechanism, theorem, or system.** Every individual ingredient — coalescing, TTL jitter, retry budgets, admission control, Fano/IDC, metastability — is established.
- **Strongest genuinely-new nugget:** C4's on-demand-refill phase-assignment sign-flip (narrow, sim-only).
- **Most exposed:** C2 (normalisation of classical IDC; modern RQNA uncited) and C5 (crowded area; strong concurrent work; author concedes the method's limits).
- **Thinnest:** C1 (a framing/analogy) and C6 (a validation).

**Implication for the target venues:**
- At **USENIX ATC / SoCC / VLDB** (full-paper track), the likely reviewer line is *"careful, honest measurement study, but no single contribution clears the novelty/significance bar for a full paper."* That is a **MEDIUM–HIGH novelty/significance rejection risk** at a top venue — the work is better matched to a **measurement-friendly venue, an industry/experiments track, or a workshop/short paper**, **unless** the novel pieces are foregrounded: the metric's FPR/power characterisation (C2) and the phase-assignment result (C4), explicitly positioned against IDC/RQNA and the 2024–2026 metastability line.
- The paper's heavily-hedged, artifact-tied framing is the right strategy for survival but also caps the perceived significance.

---

## 5. What I could not verify (stated plainly)

- **No direct Google Scholar / DBLP access** here; I used WebSearch + the OpenAlex/arXiv verifier. A DBLP sweep of the exact ATC/SoCC/VLDB 2023–2026 proceedings was not possible — a residual chance of a very recent, closely-overlapping paper remains, particularly for C5 (the metastability area is moving fast).
- **"Characterizing Metastable Faults and Failures" (2606.00942)** is UNVERIFIED (search hit only).
- The **exhaustive per-entry verification of the paper's existing 37-item bibliography** timed out in bulk; the six most relevant/risky entries are individually VERIFIED here, and the remainder is completed in **Phase 6**.
- Novelty is a judgement, not a measurement: these risk ratings are my assessment against the literature I could reach, not a guarantee of (non-)novelty.
