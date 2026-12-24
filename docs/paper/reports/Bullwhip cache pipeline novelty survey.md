# Two contributions survive a hostile read

**Bottom line up front.** Of the paper's five contributions, only **two are genuinely new** on their own terms — the explicit bullwhip four-cause *mapping* onto a cache→pooler→DB request path (Contribution 1), and the specific **deterministic phase-staggering** result with its popularity-ordering pitfall buried inside the stampede work (part of Contribution 3). The dispersion metric R̃ (C2) and the BullwhipGuard throttle (C5) are **novel only in packaging** — their core math (the QNA thinning formula, the index of dispersion as a control signal) is 30–40 years old, and a sharp reviewer will say so. The retry-storm/metastability results (C4) are the **weakest**: that phenomenon is now actively crowded by concurrent 2025–2026 work (Farahbakhsh/Alvisi/van Renesse's HotNets 2025 flow model and Nyx preprint; Mehan & Saluja's "Retry Amplification" arXiv 2608.25403), and the only thing saving C4 from "already done" is the rationing-game/dispersion lens — which a reviewer can dismiss as relabeled burstiness unless the paper makes that lens *predict or control* something the flow/Nyx/RAF models do not. The single biggest novelty risk is **getting scooped on C4 by concurrent arXiv work the current draft almost certainly does not cite.** Verification tags from the source notes are preserved verbatim below; nothing flagged or web-attested has been upgraded.

---

## Coordinator's verification note (read this first)

The survey below was written from the five researchers' notes alone. After it was drafted, the coordinator **cross-checked every "must-cite" against the paper's actual `references.bib` + `references_final.bib`** and re-verified the load-bearing DOIs/arXiv ids through the OpenAlex/arXiv checker (which responded for the coordinator even though it was rate-limited for the researchers). This corrects two things the report overstates:

**Already cited in your draft — do NOT re-add, and the report's "almost certainly doesn't cite" warnings about these are wrong:** Mehan & Saluja *Retry Amplification* (arXiv:2608.25403, key `mehan2026retry`) · *Formal Analysis of Metastable Failures* (arXiv:2510.03551) · Bronson 2021 · Huang 2022 · DAGOR (key `zhou2018overload`) · Breakwater (`cho2020breakwater`) · Protego (`cho2023protego`) · Vattani XFetch 2015 · Nishtala Memcache 2013 · Whitt QNA 1983 · Lindner 2011 · RQNA (Whitt & You) · MSF-Model 2024. So the Tier-1 "scoop cluster" is **mostly already engaged** — the paper is not unaware of its field.

**Genuinely missing and verified-real (worth adding):**
- **Farahbakhsh et al., "Modeling Metastability," HotNets 2025** — DOI `10.1145/3772356.3772426`, **verified real** (OpenAlex W4416276810, 2025; the report's "confirm at ACM DL" flag is now resolved). The one clear gap; closest *modeling* competitor to M2.
- **Farahbakhsh et al., "Characterizing Metastable Faults and Failures," arXiv:2606.00942** — **verified real** (the "Nyx" model). Secondary (same group).
- *Optional, to defend the dispersion lens:* **SNC-Meister** (EuroSys 2016) and **Aequitas** (SIGCOMM 2022) — confirmed **not** in your `.bib`; cite only if you lean on the "dispersion ≠ relabeled burstiness" argument.

**Breakwater DOI correction — a non-issue for your paper.** The §"Bibliography-correction item" below warns against attaching DOI `10.1145/3484266.3487378` to Breakwater. Your `cho2020breakwater` entry carries **no DOI at all** and correctly cites the USENIX OSDI '20 proceedings — so there is nothing to fix; just never let that ACM DOI get pasted in later. (The DOI→Charon resolution could not be re-confirmed through the checker, which does not index ACM conference DOIs, so treat that specific claim as the researcher reported it, not as settled — but it does not affect your bibliography either way.)

Everything else in the report stands. The strategic verdict — two contributions genuinely new, three defensible only by disciplined framing, and the HotNets 2025 engagement being the cheapest risk-reducer — is sound.

---

## Per-contribution verdict table

| # | Contribution | Verdict | Closest prior art (one cite) | One-line reason |
|---|---|---|---|---|
| 1 | Bullwhip framing: cache TTL expiry ↔ order batching (M1); client retries ↔ rationing game (M2) | **Novel** | Lindner et al. 2011, *Bullwhip Effect and VM Sprawl in the Cloud Supply Chain* (10.1007/978-3-642-22760-8_3) | Only literal "bullwhip-in-computing" paper is about VM provisioning, not a request path; no one maps Lee's four causes onto cache/retry. Mechanism overlaps metastable-failures work but the label + four-cause map is unoccupied. |
| 2 | Thinning-normalized dispersion ratio R̃ | **Partially anticipated** | Whitt 1983, QNA splitting formula c²_split = p·c²_in + (1−p) (10.1002/j.1538-7305.1983.tb03204.x) | R̃'s *denominator* (Fano expected under thinning) is a closed-form corollary of a 40-year-old formula; only the ratio-as-named-index and its cache-tier use are new. |
| 3 | Cache-stampede mitigations: coalescing / jitter / deterministic phase-staggering | **Partially anticipated** (one novel sub-result) | Vattani et al. 2015, *Optimal Probabilistic Cache Stampede Prevention* (10.14778/2757807.2757813) | Coalescing and XFetch are already done with proofs; jitter is folklore; **deterministic phase-staggering + the popularity-ordering pitfall is the one genuinely novel piece**, plus the dispersion framing. |
| 4 | Retry-storm / metastability results | **Partially anticipated** (scoop risk) | Mehan & Saluja 2026, *Retry Amplification in Distributed Systems*, arXiv 2608.25403 | Concurrent 2025–26 work already models retry-storm goodput collapse and compares retry policies; novel only in the rationing-game/dispersion framing, which risks reading as relabeled burstiness. |
| 5 | BullwhipGuard dispersion-based throttle | **Partially anticipated** | TDQM 2002, *Two-Dimensional Queue Management*, GLOBECOM 2002 **[authorship unverified]** | A closed-loop AQM reacting to a measured "burstiness factor" already exists; IDC/Fano as an admission *input* is 1990s MBAC. Novelty is the specific IDC/Fano-as-primary-shed-trigger for a cache pipeline. |

---

## Contribution 1 — The bullwhip four-cause mapping is genuinely unoccupied ground

**Verdict: NOVEL.** This is the paper's strongest claim, and it survives a hostile read. The literal label "bullwhip effect" has been attached to live computing infrastructure essentially **once** — and in a way that does not touch caches, request paths, or databases.

Ranked closest prior art:

1. **Lindner, Robinson, McLarnon, McDonald (2011), "The Bullwhip Effect and VM Sprawl in the Cloud Supply Chain,"** *Towards a Service-Based Internet — ServiceWave 2010 Workshops*, LNCS. DOI [10.1007/978-3-642-22760-8_3](https://doi.org/10.1007/978-3-642-22760-8_3) **[VERIFIED — OpenAlex W37548006, cited_by=3]**. *Closeness:* the only paper that literally ports "bullwhip" into cloud infrastructure, but it targets **VM sprawl / provisioning**, uses ad-hoc "indicators" rather than Lee's four-cause taxonomy, and has near-zero uptake (3 citations in 14 years). *Threat:* low — it occupies the terminology but not the request-path mapping; full text is paywalled, so a library pull is advisable before asserting "first to map the four causes."

2. **Bronson, Aghayev, Charapko, Zhu (2021), "Metastable Failures in Distributed Systems," HotOS '21,** pp. 221–227. DOI [10.1145/3458336.3465286](https://dl.acm.org/doi/10.1145/3458336.3465286) **[MCP-verified — OpenAlex W3169083195]**. *Closeness:* the single closest *mechanistic* neighbor — trigger plus sustaining feedback loop (retries as the canonical amplifier), which is structurally the paper's phenomenon. *Threat:* conceptual-sibling, not naming collision — it never uses "bullwhip," supply-chain variance math, or Lee's causes. This is where reviewers from OSDI/NSDI/SIGMETRICS will push back, so the paper must position against it, not around it.

3. **Lee, Padmanabhan, Whang (1997), "Information Distortion in a Supply Chain: The Bullwhip Effect," *Management Science* 43(4):546–558.** DOI [10.1287/mnsc.43.4.546](https://doi.org/10.1287/mnsc.43.4.546) **[VERIFIED — Crossref]**. The anchor defining the four causes; cite to ground the analogy, not as a competitor.

Exhaustive OpenAlex enumeration of CS-field works with "bullwhip" in the title returned six works, **none about a cache/DB request path** (VM sprawl 2011; blockchain-for-bullwhip 2018; data-quality bullwhip 2017; global-SCM 2008; ergonomics 2006; and a 2026 "AI Infrastructure Land Grab / Bullwhip Economics" hardware-procurement piece whose DOI could not be retrieved — **flagged, title-only inference**) ([OpenAlex polite-pool query](https://api.openalex.org/works?filter=title.search:bullwhip,primary_topic.field.id:fields/17)). Crossref keyword searches for bullwhip + cache / microservices / network traffic returned **only goods-supply-chain papers** ([Crossref](https://api.crossref.org/works?query=bullwhip+effect+cache)). The specific mappings **cache-expiry = order batching** and **retry = rationing game** appear nowhere reachable via OpenAlex, Crossref, Semantic Scholar, or web search. *Honest caveat:* the paper should frame this as "vocabulary + analytic transfer," not mechanism discovery — the amplification phenomenon itself is heavily studied under other names.

## Contribution 2 — R̃'s null is a 1983 formula; only the packaging is new

**Verdict: PARTIALLY ANTICIPATED (leaning novel-in-packaging).** The numerator of R̃ (Fano/IDC of a tier's output) and its Poisson-null-of-1 are **textbook**. The question is whether the *denominator* — the Fano expected under independent thinning or compounding — is new, and it is not: it is a closed-form corollary of the classical QNA splitting formula. A reviewer can legitimately say "you reinvented the splitting formula as a ratio."

Ranked closest prior art:

1. **Whitt (1983), "The Queueing Network Analyzer," *Bell System Technical Journal* 62(9):2779–2815.** DOI [10.1002/j.1538-7305.1983.tb03204.x](https://doi.org/10.1002/j.1538-7305.1983.tb03204.x) **[VERIFIED]**. *Closeness:* **this IS R̃'s null in closed form** — eq. (40) gives c²_split = p·c²_in + (1−p), so a Poisson stream thinned at any rate stays c²=1 and a bursty stream is pulled toward 1 by exactly factor p. *Threat:* high on the "is the null novel?" axis — the paper must cite this explicitly and claim only that R̃ *operationalizes* the known null as a diagnostic, never that it discovers it.

2. **Eckberg (1983), "Generalized Peakedness of Teletraffic Processes," Proc. ITC-10, Montreal.** No DOI (congress proceedings) **[WEB-CONFIRMED via US Patent 5,719,854 citation]**. *Closeness:* the closest *named* normalized variance-to-mean index with a null of 1 (peakedness z). *Threat:* moderate — it normalizes to the **Poisson** null, not a thinning-adjusted one, so a thinned-but-bursty stream has z≠1; it is not R̃, but a reviewer will ask why R̃ is not just peakedness.

3. **Lee et al. 1997 / Disney & Towill — bullwhip & Net-Stock variance-amplification ratios.** BWR = Var(O)/Var(D), null 1 ([variance-ratio definitions](https://www.kellogg.northwestern.edu/faculty/bray/doc/bw/bw_d.pdf)). *Closeness:* the direct conceptual parent of "ratio-to-baseline with null 1." *Threat:* low — normalizes against the *input's* variance, with no thinning/compounding model.

4. **Nazarathy & Weiss / BRAVO & thinned-count IDC in birth–death queues** — [arXiv 2505.20174](https://arxiv.org/pdf/2505.20174). *Closeness:* directly studies how service-thinning reshapes output dispersion. *Threat:* moderate on the output-dispersion side — but frames results as output IDC relative to Poisson, not an observed/expected-under-thinning ratio **[not machine-verified this session]**.

5. **Vanichpun & Makowski (2004/2005), cache output "folk theorems"** — SIGMETRICS/Performance 2004, pp. 295–306 **[WEB-CONFIRMED via DBLP]**. *Closeness:* the "cache thins/smooths the stream" intuition that motivates R̃ is *already a recognized folk theorem*. *Threat:* low on the metric — it measures locality via popularity skewness/majorization, not Fano/IDC. This is the cleanest "known phenomenon, new instrument" positioning.

No source was found that literally writes "R̃ = Fano_out / Fano_expected-under-thinning" or names a thinning-invariant index of dispersion. The genuine open seam: the closed-form null assumes **independent** thinning, while real caches thin **state-dependently** (popularity-correlated hits), so R̃>1 can be claimed to capture correlation-induced excess — a modeling choice the propagation formulas do not settle.

## Contribution 3 — Only deterministic phase-staggering is new; the rest are baselines

**Verdict: PARTIALLY ANTICIPATED, with one genuinely novel sub-result.** This contribution is a bundle, and the honest split is unflattering for most of it but clean for one piece.

- **Request coalescing / single-flight — ALREADY DONE (mechanism).** Facebook memcached **leases** have NSDI 2013 peer-reviewed standing — Nishtala et al., "Scaling Memcache at Facebook," NSDI '13, pp. 385–398 ([PDF](https://pdos.csail.mit.edu/6.824/papers/memcache-fb.pdf)) **[canonical but NOT auto-verified — OpenAlex 429; page range and the "~10s per key" lease rate are to-be-confirmed against the primary PDF]**. Go `singleflight`, Varnish coalescing, and RFC 5861 stale-while-revalidate are documented engineering primitives. The paper cannot claim this mechanism.

- **Probabilistic early recomputation (XFetch) — ALREADY DONE (state of the art).** Vattani, Chierichetti, Lowenstein (2015), "Optimal Probabilistic Cache Stampede Prevention," *PVLDB* 8(8):886–897, DOI [10.14778/2757807.2757813](https://doi.org/10.14778/2757807.2757813) **[DOI-verified]**. Has an optimality proof — must be cited as the primary baseline. Its optimality is confined to *independent per-request randomized* schemes, which is the opening for deterministic cross-key scheduling. *(The exact theorem statement is paraphrased from secondary sources; pull it from the [UCSD PDF](https://cseweb.ucsd.edu/~avattani/papers/cache_stampede.pdf) before quoting "optimal.")*

- **TTL jitter — FOLKLORE ONLY.** Ubiquitous best practice with blog-grade evidence (Upstash: peak simultaneous DB queries 117 → 54 → 22 as jitter rises on a 30 s key, [source](https://upstash.com/kb/redis-ttl-jitter.md)) and a range-randomization patent ([USPTO 8,370,580](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8370580)), but **no peer-reviewed analysis**. A paper can credibly claim the *first rigorous treatment* of expiration randomization; jitter is also the natural baseline to beat.

- **Deterministic phase-assignment staggering — NOVEL / NOT ANTICIPATED.** No prior work (peer-reviewed, patent, or blog) analyzes deterministic phase-staggered TTL assignment versus random jitter, and **nothing anticipates the non-obvious central result** that staggering helps *only* if it keeps popular keys apart and that round-robin-in-popularity-order is *worse* than random jitter. Adjacent work either randomizes (jitter) or schedules refresh for *staleness* ([arXiv 2201.11577](https://arxiv.org/pdf/2201.11577); ChurnBench [arXiv 2609.11515](https://arxiv.org/pdf/2609.11515)), never deterministically phases expirations by popularity for backend-burstiness control. *Caveat:* this rests on absence of evidence — frame as "no prior work analyzes deterministic phase-staggering as a stampede/variance mitigation," not an absolute first, and complete the XFetch forward-citation sweep (`citation_neighbours("10.14778/2757807.2757813")`) to harden it.

- **Variance/dispersion framing of stampede mitigation — NOVEL.** All existing stampede work measures counts/peaks (XFetch: expected recomputations; jitter: peak concurrency; memcache: DB load), **never the variance/dispersion/burstiness of the backend stream.** VA-CDH ([arXiv 2504.20335](https://arxiv.org/html/2504.20335v2)) is the nearest "variance" work but treats *latency* variance under delayed hits, a different problem. Framing mitigation as dispersion control is unoccupied.

## Contribution 4 — The retry-storm result is where the paper risks being scooped

**Verdict: PARTIALLY ANTICIPATED — and this is the single most dangerous contribution.** The *phenomenon* (retry-storm metastable collapse, wasted work, retry-policy comparison, goodput collapse) is **no longer novel**: it is actively crowded by 2025–2026 work. What is novel is only the *framing* — the rationing-game/bullwhip lens and the variance/dispersion-of-load characterization. The contribution stands or falls on whether that framing yields a prediction or control knob the existing models lack.

Ranked closest prior art (the "we were scooped" cluster):

1. **Mehan & Saluja (2026), "Retry Amplification in Distributed Systems: A Systematic Analysis of Retry Policies and Their Role in Cascading Failures," arXiv [2608.25403](https://arxiv.org/abs/2608.25403)** (v1, 26 Aug 2026); related SSRN DOI 10.2139/ssrn.6313332 **[MCP-verified for arXiv; SSRN DOI FLAG — preprint, no peer-reviewed venue]**. *Closeness:* nearly the paper's stated retry-policy-comparison contribution — introduces a **Retry Amplification Factor (RAF)**, surveys 200 microservice projects, simulates naive-retry collapse (success 55.4%→41.5% under correlated failures), proposes **Adaptive Retry Budgeting**. *Threat:* **highest** — concurrent and overlapping in goal; frames overload purely as added request volume (RAF), with no supply-chain/rationing/variance framing. Differentiation via the rationing-game/dispersion lens is the only thing protecting novelty here.

2. **Farahbakhsh, Haeberlen, Lu, Alvisi, van Renesse, Cohen (2025), "Modeling Metastability," HotNets 2025.** DOI 10.1145/3772356.3772426 **[web-attested; DOI FLAG — confirm at ACM DL]** ([PDF](https://conferences.sigcomm.org/hotnets/2025/papers/hotnets25-final415.pdf)). *Closeness:* the closest *modeling* competitor — a flow model (3 queues, 2 subtractors, 2 emitters, 1 multiplier) that predicts presence/absence of metastable states and **uses the retry storm as its running example.** *Threat:* high — a reviewer will expect the paper to say what the rationing-game/dispersion lens adds beyond this flow model.

3. **Farahbakhsh et al. (2026), "Characterizing Metastable Faults and Failures," arXiv [2606.00942](https://arxiv.org/abs/2606.00942)** (v2) **[MCP-verified]**. *Closeness:* the "Nyx" model — unsafe shock makes the backlog grow unbounded and **goodput collapses**, safe shock only disrupts temporarily. *Threat:* high — already derives safe/unsafe-shock goodput-collapse conditions, the paper's exact phenomenon.

4. **"Formal Analysis of Metastable Failures in Software Systems," arXiv [2510.03551](https://arxiv.org/abs/2510.03551)** (v2, Oct 2025) **[MCP-verified]**. *Closeness:* formalizes the degraded low-goodput mode after a rare trigger. *Threat:* moderate — formal-methods neighbor, orthogonal method.

5. **Huang et al. (2022), "Metastable Failures in the Wild," OSDI '22,** pp. 73–90 ([USENIX](https://www.usenix.org/conference/osdi22/presentation/huang-lexiang)) **[web-attested — USENIX not reliably in OpenAlex]**. *Closeness:* empirical grounding for "wasted work" (timed-out-but-still-processing requests waste capacity); two trigger types + two amplification types. *Threat:* low as competitor, **must-cite** as empirical grounding.

6. **MSF-Model (2024), SRDS 2024,** DOI [10.1109/SRDS64841.2024.00013](https://arxiv.org/abs/2309.16181) **[MCP-verified]**. *Closeness:* peer-reviewed queuing model of metastability. *Threat:* moderate on method.

7. **Floyd & Fall (1999), "Promoting the Use of End-to-End Congestion Control in the Internet," IEEE/ACM ToN 7(4)** ([preprint](https://www.icir.org/floyd/papers/collapse.feb98.pdf)) **[web-attested]**. The foundational "wasted work under overload" result (congestion collapse from undelivered packets) — the deep anchor the paper's wasted-work mechanism inherits.

The admission-control baselines (CoDel, DAGOR, Breakwater, Protego) are all real and standard; a reviewer will accept the set. The differentiator the paper must headline: **every one of these controllers reacts to a central-tendency signal (queue delay, CPU, throughput), not to load dispersion.** No source frames retry-storm/metastability in terms of load variance/dispersion, and none uses a rationing-game/bullwhip lens — **that is the defensible kernel**, but the risk is that a reviewer reads "dispersion" as relabeled "burstiness drives the tail" (SNC-Meister, Zhu's CMU thesis). *Honest gap:* no peer-reviewed pre-2021 formal retry-storm model exists, so "first to model retry storms" is **false** post-2025; the paper must claim a *new lens*, not a first.

## Contribution 5 — BullwhipGuard assembles known parts; TDQM is the one real competitor

**Verdict: PARTIALLY ANTICIPATED.** The dispersion signal (IDC/Fano) and variance-fed admission control are established prior art, and there is **one genuine closed-loop competitor** the paper must read and distinguish. The novelty is the *specific wiring*, not the signal.

Ranked closest prior art:

1. **TDQM — "Two-Dimensional Queue Management," GLOBECOM 2002** ([PDF](https://www.eecis.udel.edu/~mills/database/papers/globecom2002_tdqm.pdf)) **[AUTHORSHIP UNVERIFIED — PDF text streams FlateDecode-compressed and did not decode locally; do NOT cite author names without IEEE Xplore confirmation]**. *Closeness:* **the nearest prior art** — an actual closed-loop AQM with a dedicated **burstiness-factor (β) control loop** alongside a utilization loop, marking/dropping on a measured burstiness statistic. *Threat:* potentially high — if β turns out to equal an IDC/Fano factor, much of the novelty evaporates; if β is a different statistic (busy-period/peak-rate), BullwhipGuard retains the wedge. **This is the single most important verification item**: obtain and read TDQM to characterize β precisely.

2. **Measurement-based admission control via effective bandwidth (1990s–2010s)** ([Springer chapter](https://rd.springer.com/content/pdf/10.1007/978-0-387-35355-5_12.pdf)) **[web-confirmed]**. *Closeness:* feeds *measured rate variance* into admission decisions. *Threat:* moderate — variance is an input to an overflow-probability estimate, not a standalone dispersion trigger, and it is connection-level admission, not continuous shedding.

3. **ATM call-admission on "dispersion of traffic speed" (US 5,335,222)** and **IDC-based packet scheduling (EP 1,528,728 A1)** ([US5335222](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/5335222)) **[patents, web]**. *Closeness:* dispersion statistics wired directly into admission/scheduling. *Threat:* low — static per-call/per-packet decisions, not a continuous dispersion-feedback throttle.

4. **Cruz (1991) (σ,ρ) network calculus + token/leaky-bucket shaping** ([UIUC IDEALS](https://ideals.illinois.edu/items/69536)) **[DOIs 10.1109/18.61109, 10.1109/18.61110 web-asserted, not machine-verified]**. *Closeness:* constrains burstiness to an a-priori envelope. *Threat:* low, but **must be pre-empted** — a reviewer who says "token buckets already handle burstiness" conflates open-loop constraint-enforcement with measurement-feedback. This Cruz/Le Boudec distinction is the cleanest defense.

5. **Variability-aware autoscalers (MEAD CCGrid'21; Chiron [arXiv 2501.08090](https://arxiv.org/pdf/2501.08090); BAScaler [arXiv 2402.12962](https://arxiv.org/html/2402.12962v1))** **[web]**. *Closeness:* use SCV/MAP/IDC as a *provisioning* input. *Threat:* low — they *add capacity* on dispersion; BullwhipGuard *sheds* on it (the dual), and that dual does not appear published.

6. **IDC as a descriptor (Gusella 1991, DOI 10.1109/49.68448; Whitt & You ORL 2019)** **[Gusella web-confirmed; Whitt & You web-confirmed]**. Establishes IDC/Fano as a rigorous burstiness measure — for characterization, never as a control trigger.

No published system was found that throttles/sheds using a real-time IDC/Fano of the request rate as the *primary* trigger. Production rate limiters (Uber token buckets) absorb bursts; LLM-serving studies measure CV descriptively. That absence is the cleanest evidence the core trigger is under-explored — but C5 is "novel assembly of known parts," not an unprecedented signal.

## Must-cite papers currently missing — flagged by how damaging the omission is

The reviewer-fatal omissions are the concurrent 2025–2026 retry/metastability modeling cluster. If the current draft does not engage these, it will read as **unaware of its own field's state** and invite a "scooped" rejection.

**Tier 1 — fatal to omit (the scoop cluster):**
- **Mehan & Saluja, arXiv 2608.25403 (2026)** — overlaps C4's retry-policy comparison almost exactly (RAF, Adaptive Retry Budgeting). **[MCP-verified arXiv; SSRN DOI FLAG]** Not citing this is the single biggest risk in the paper.
- **Farahbakhsh et al., "Modeling Metastability," HotNets 2025 (DOI 10.1145/3772356.3772426 — FLAG, confirm at ACM DL)** — closest modeling competitor; retry storm as running example. **[web-attested]**
- **Farahbakhsh et al., "Characterizing Metastable Faults and Failures," arXiv 2606.00942 (2026)** — Nyx model; safe/unsafe-shock goodput collapse. **[MCP-verified]**

**Tier 2 — damaging to omit (foundational + the variance-lens defense):**
- **Bronson et al., HotOS 2021 (10.1145/3458336.3465286)** — the field-defining metastability citation. **[MCP-verified]**
- **Huang et al., OSDI 2022 ("in the Wild")** — empirical "wasted work" grounding. **[web-attested]**
- **"Formal Analysis of Metastable Failures," arXiv 2510.03551 (2025)** — formal-methods neighbor. **[MCP-verified]**
- **SNC-Meister (EuroSys 2016)** and **Google Aequitas (SIGCOMM 2022)** — the tail/variability-driven admission-control cluster. Omitting these lets a reviewer dismiss "dispersion" as relabeled burstiness; the paper must cite them *and show what the rationing-game lens adds.* **[web-attested]**
- **Whitt 1983, QNA (10.1002/j.1538-7305.1983.tb03204.x)** — R̃'s null in closed form; omitting it invites "you reinvented the splitting formula." **[VERIFIED]**
- **Vattani et al., XFetch, PVLDB 2015 (10.14778/2757807.2757813)** and **Nishtala et al., memcached, NSDI 2013** — the stampede baselines C3 must beat. **[XFetch DOI-verified; memcached canonical but not auto-verified]**

**Tier 3 — expected, lower damage:**
- **DAGOR (SoCC 2018, 10.1145/3267809.3267823)**, **Breakwater (OSDI 2020)**, **Protego (NSDI 2023)**, **CoDel (ACM Queue 2012)**, **Floyd & Fall (ToN 1999)**, **AWS Builders' Library / Brooker jitter**, **Google SRE Book ch. 21–22** — the admission-control/retry baselines a reviewer expects named. **[DAGOR MCP-verified; rest web-attested; CoDel DOI FLAG]**
- **TDQM (GLOBECOM 2002)** — for C5, must be read and distinguished. **[AUTHORSHIP UNVERIFIED]**
- **Vanichpun & Makowski (SIGMETRICS 2004)** — for C2, the "cache thins the stream" folk theorem. **[web-confirmed]**

### Bibliography-correction item — surface prominently

**The DOI `10.1145/3484266.3487378` must NOT be attached to Breakwater.** Some web sources attach it to **Breakwater (Cho et al., OSDI 2020)**, but per the source notes it resolves instead to **"Charon: A Framework for Microservice Overload Control" (Xing, Demoulin, Kallas, Lee, HotNets 2021)** — MCP-verified as OpenAlex W3212630819. **Breakwater is USENIX-published and has no ACM DOI.** If the paper cites Breakwater with that DOI, it will cite the wrong paper. *This specific DOI↔paper resolution is being independently re-verified* (the reference-lookup MCP server was unavailable this session — CONNECTION_CLOSED); until that re-verification completes, treat the Breakwater→Charon correction as the source note reports it, not as finally settled. Two additional DOI strings flagged for manual confirmation before submission: the **HotNets 2025 DOI 10.1145/3772356.3772426** and the **CoDel ACM Queue DOI** (both web-sourced, not tool-confirmed).

## Defensible novelty wedge — the claims the paper CAN safely make

Stated narrowly, these survive a hostile read:

1. **"First to map Lee et al.'s four bullwhip causes onto a cache→pooler→database request path, specifically cache-TTL-expiry = order batching and client retries = rationing game."** Safe — unoccupied across OpenAlex/Crossref/Semantic Scholar. Pair with an explicit acknowledgment of Lindner 2011 (prior, unrelated bullwhip label) and the metastable-failures literature (mechanism sibling).
2. **"A thinning/compounding-normalized index of dispersion R̃ that reads ≈1 for a pure cache-thinner and >1 only for genuine excess amplification, applied to cache miss streams."** Safe *only if* framed as operationalizing the known QNA null (Whitt 1983 eq. 40) as a diagnostic — never as deriving the null. The state-dependent-thinning seam (R̃>1 captures popularity-correlation) is the cleanest technical claim.
3. **"First analysis of deterministic phase-staggering of TTLs as a stampede/variance mitigation, including the result that staggering helps only if it keeps popular keys apart and that popularity-ordered round-robin is worse than random jitter."** Safe, and the most interesting non-obvious finding — but hedge as "no prior work analyzes," not "first ever," and finish the XFetch citation sweep.
4. **"First rigorous (non-folklore) treatment of TTL jitter and the first to measure stampede mitigation as backend-request dispersion rather than peak/count."** Safe — jitter has no peer-reviewed analysis and no stampede work uses a dispersion metric.
5. **"A controller that uses the real-time index of dispersion / Fano factor of the request stream as the *primary* shed/throttle trigger for a cache pipeline."** Safe *only after* distinguishing (a) TDQM's burstiness factor β (read it first), (b) measurement-feedback vs (σ,ρ) shaping-to-a-bound, and (c) throttle-on-dispersion vs the autoscaler's scale-on-dispersion dual.

**What the paper must NOT claim:** "first to model retry storms / metastable collapse" (false post-2025), "first to use dispersion as a control input" (MBAC, TDQM), "R̃'s null is new" (Whitt 1983), and inventing coalescing/XFetch/jitter (all prior art).

## Conclusion — two real contributions, three defendable only by framing

The paper's center of gravity should shift toward Contributions 1 and 3's deterministic-staggering result, which are the only pieces that survive without rhetorical help. Everything else is a recombination of known parts whose defensibility depends entirely on disciplined framing: R̃ is a bullwhip-style variance ratio wearing a QNA thinning formula as its denominator; BullwhipGuard is the shedding-dual of a published autoscaling idea with one unread competitor (TDQM) standing between it and "already done"; and the retry-storm results are a late entry into a field that three concurrent 2025–2026 preprints are actively defining. The intellectual contribution is real but it is a **lens**, not a mechanism — the supply-chain variance-ratio vocabulary and the four-cause taxonomy imported into a request path nobody has described this way.

The single action that most reduces rejection risk is also the cheapest: cite and explicitly engage the Mehan & Saluja / Farahbakhsh cluster, and make the rationing-game/dispersion lens *do work* — produce one prediction or one control knob (BullwhipGuard) that the flow, Nyx, and RAF models demonstrably lack. If the paper can show that, "novel-in-framing" becomes a contribution rather than a concession. If it cannot, a reviewer will correctly collapse Contributions 4 and 5 into "already done, relabeled," and the paper's novelty narrows to the bullwhip mapping and one clever staggering result — publishable, but a much smaller paper than the five-contribution framing promises.
