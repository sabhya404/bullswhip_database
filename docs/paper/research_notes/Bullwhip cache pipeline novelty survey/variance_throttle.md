# Variance-Aware / Dispersion-Based Load Shedding, Throttling, and Overload Control (Novelty survey for "BullwhipGuard")

> Scope: Does a feedback controller that MEASURES the dispersion (index-of-dispersion / Fano-factor-style burstiness) of the request stream and THROTTLES / sheds on that dispersion signal — rather than on mean utilization, queue length, or latency — already exist? Emphasis 2010–2026, with foundational pre-2010 work included where it anchors the lineage.
>
> **Verification caveat (read first):** The reference-lookup MCP tools (OpenAlex `search_works`/`verify_reference`/`verify_bibtex`) returned HTTP 429 / "checker is busy" / timeout on *every* attempt during this session, so I could NOT machine-verify any citation against OpenAlex/Crossref. Every reference below was instead cross-checked against multiple independent web sources (author pages, publisher records, NSF-PAR, arXiv, Crossref API landing pages). Items I could not fully pin down are flagged **[AUTHORSHIP UNVERIFIED]** or **[metadata web-confirmed only]**. None are invented; anything I could not source is moved to Gaps.

---

## Q1. Controllers that trigger load shedding / admission / rate limiting on a VARIANCE, burstiness, or dispersion signal (vs. mean load)

### Takeaway
A throttle whose *primary trigger* is a continuously-measured dispersion statistic is rare and unnamed in the systems literature, but it is **partially anticipated**: measurement-based admission control (MBAC) has fed measured *rate variance* into admission decisions since the 1990s (via effective-bandwidth theory), and ATM call-admission patents explicitly used the "dispersion of traffic speed" to accept/reject calls. None of these is a clean "shed-when-Fano-factor-crosses-threshold" loop, but they occupy the same mechanism space.

### Cited Findings
- The **index of dispersion for counts (IDC)** is a long-established, well-understood burstiness descriptor for arrival processes — a scaled variance-time curve, carrying more information than peak-to-mean ratio or the Hurst parameter. Foundational: Gusella, "Characterizing the variability of arrival processes with indexes of dispersion," IEEE JSAC 9(2):203–211, 1991 (classic traffic-characterization use, NOT control) — [IEEE JSAC record / UC Berkeley TR 1991](https://www2.eecs.berkeley.edu/Pubs/TechRpts/1991/6378.html). [metadata web-confirmed only; DOI 10.1109/49.68448 not machine-verified]
- **Measurement-based admission control (MBAC) using measured variance**: an Ericsson-authored chapter describes a family of MBAC algorithms that use measured traffic-rate **variance** (building on effective-bandwidth theory) to improve utilization while bounding overflow — variance is an *input* to the admission threshold. — [Springer chapter PDF](https://rd.springer.com/content/pdf/10.1007/978-0-387-35355-5_12.pdf)
- A 2010 NTNU doctoral thesis treats the **uncertainty of MBAC decisions, including the variance of the flow-rate process**. — [NTNU thesis PDF](https://ntnuopen.ntnu.no/ntnu-xmlui/bitstream/handle/11250/262372/374045_FULLTEXT01.pdf?sequence=1)
- **ATM call admission on dispersion**: a Japanese ATM patent (US 5,335,222) uses the *average and dispersion of traffic speed* to decide whether to accept a new call — i.e., a dispersion statistic directly gating admission. — [USPTO PDF](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/5335222)
- **IDC as a scheduling control signal (patent)**: EP 1,528,728 A1, "Packet scheduling based on quality of service and index of dispersion for counts" — the closest networking artifact I found that wires IDC into a scheduling/control decision rather than pure analysis. — [EPO record](https://data.epo.org/gpi/EP1528728A1)
- Kilkki's ATM dissertation lists both "index of dispersion" and "effective variance" under its connection-admission-control chapter, indicating variance/dispersion descriptors were used inside CAC design. — [dissertation PDF](https://asiakas.kotisivukone.com/files/50ajatelmaa.ajatukset.fi/tiedostot/Others/dissertation.pdf) [metadata web-confirmed only]

### Inferences
- "Dispersion of the request stream" is a *mature, well-understood signal* (Gusella 1991 onward), and feeding *variance* into admission math is old (effective-bandwidth MBAC). What I did NOT find is a named, published systems controller whose single primary trigger is a real-time IDC/Fano-factor measurement that sheds/throttles when dispersion (not mean/queue/latency) crosses a threshold. BullwhipGuard's specific wiring is therefore closer to "novel assembly of known parts" than to "unprecedented signal."

### Gaps
- No published paper names a "dispersion-triggered load shedder." The MBAC/effective-bandwidth line uses variance as a *predictor of overflow probability*, not as a standalone burstiness trigger — a meaningful distinction the paper should draw explicitly.

---

## Q2. Network-calculus / token-bucket shaping: shaping-to-a-bound vs. reacting-to-measured-dispersion

### Takeaway
Leaky/token-bucket shaping and Cruz's (σ,ρ) network calculus **constrain** burstiness to an *a-priori bound*; they are open-loop regulators, not closed-loop controllers that *measure* dispersion and react to it. This is the single most important distinction for BullwhipGuard's novelty claim, and it is clean.

### Cited Findings
- **Cruz network calculus (1991)**: R. L. Cruz, "A calculus for network delay, Part I: Network elements in isolation" and "Part II: Network analysis," IEEE Transactions on Information Theory 37(1), 1991 — origin of network calculus; defines the burstiness constraint and the (σ,ρ) regulator (σ = burst allowance, ρ = sustained rate). The regulator *enforces* a bound; it does not estimate the stream's dispersion and feed it back. — [UIUC IDEALS record](https://ideals.illinois.edu/items/69536); [Part I summary](https://www.bohrium.com/paper-details/a-calculus-for-network-delay-i-network-elements-in-isolation/812462891167907842-2561). [DOIs 10.1109/18.61109, 10.1109/18.61110 web-asserted, not machine-verified]
- A (σ,ρ)-smooth stream is one where data in any interval is bounded by σ + ρt — a *constraint*, enforced by a shaper, independent of the stream's realized variance. — [Cruz background, INFOCOM'02 σ,ρ paper](https://ece.uwaterloo.ca/~mazum/infocom02-sigmarho.pdf)
- Le Boudec & Thiran's network-calculus framework formalizes this as a min-plus system theory: arrival curves bound cumulative arrivals; service curves bound service — all *envelope* reasoning, not feedback on measured dispersion. — [EPFL network calculus report](https://infoscience.epfl.ch/record/52276/files/IC_TECH_REPORT_199816.pdf?version=1)
- **Stochastic extension** (still shaping, not dispersion-feedback): Kordi Boroujeny & Mark, "Design of a Stochastic Traffic Regulator for End-to-End Network Delay Guarantees," extends (σ,ρ) to a stochastic (σ*,ρ) regulator for probabilistic delay bounds. — [arXiv 2008.07721](https://arxiv.org/pdf/2008.07721)

### Inferences
- The correct framing for the paper: shapers/regulators *bound* burstiness to a target envelope (open-loop, no measurement feedback); BullwhipGuard *measures* realized dispersion and *reacts*. A reviewer who says "token buckets already handle burstiness" is conflating constraint-enforcement with measurement-feedback — the paper should pre-empt this explicitly with the Cruz/Le Boudec distinction.

### Gaps
- I did not find a network-calculus variant that closes the loop on a *measured* IDC (as opposed to a *declared* (σ,ρ) envelope). If one exists it would be the single strongest piece of prior art; worth one more targeted check if time allows.

---

## Q3. Control-theoretic autoscaling / overload control using traffic variability or SCV as an input signal

### Takeaway
Several 2009–2026 systems use variability (SCV/CV of inter-arrival times, MAP/IDC descriptors) as a **predictive input for provisioning/capacity decisions**, but they resize resources (scale out/up) rather than *throttle/shed on the dispersion signal*. This is adjacent prior art, not a direct hit.

### Cited Findings
- **MEAD** (Casale group): a model-based vertical autoscaler for Flink that uses **Markovian Arrival Processes** to predict performance under burstiness, meeting response-time targets while saving up to ~50% CPU vs. static allocation. Uses burstiness as a *model input to scaling*, not a throttle trigger. — [CCGrid'21 MEAD PDF](https://www.doc.ic.ac.uk/~gcasale/content/pdfs/ccgrid21mead.pdf)
- **Chiron** (LLM serving, 2025): measures burstiness via **coefficient of variation** of a Gamma arrival process; finds over-provisioning is proportional to arrival burstiness; notes immediate autoscaling causes hysteresis/throughput loss. Uses CV to *inform scaling*, not to shed. — [arXiv 2501.08090](https://arxiv.org/pdf/2501.08090)
- **BAScaler**: a burst-aware autoscaler combining multi-level ML to mitigate SLO violations; plans resources based on whether the workload is bursty (classification-driven provisioning, not a variance-triggered throttle). — [arXiv 2402.12962](https://arxiv.org/html/2402.12962v1)
- **LLM-serving workload study (2026)**: characterizes burstiness by CV of inter-arrival time (CV>1 = uneven traffic) and finds burstiness is often persistent/correlated — descriptive, used for caching/load-balancing, not throttling. — [arXiv 2608.13573](https://arxiv.org/pdf/2608.13573)
- **Serverless autoscaling evaluation (2026)**: evaluates autoscalers under bursty traffic modeled by a 2-phase hyperexponential arrival process (SCV ≈ 2.125); variability is a workload *parameter*, not a control signal. — [arXiv 2610.35564](https://arxiv.org/pdf/2610.35564)
- Casale, Mi, Smirni and collaborators established the IDC/MAP line for **capacity planning under workload burstiness** (model input, not controller). — see Q5 Mi et al. 2008/2009.

### Inferences
- The autoscaling literature strongly validates that *dispersion/SCV is a legitimate, high-value control input* — but uniformly uses it to *add capacity ahead of bursts*, not to *reject/shed requests when dispersion spikes*. BullwhipGuard's "throttle on dispersion" is the dual/complement of "scale on dispersion," and that specific dual does not appear to be published.

### Gaps
- No control-theoretic paper found that uses SCV/IDC as the feedback error signal in a *shedding/rate-limiting* loop (as opposed to a *resizing* loop).

---

## Q4. AQM (RED/CoDel/PIE) and whether any AQM/admission scheme uses IDC or Fano factor as the control signal

### Takeaway
Mainstream AQM reacts to queue delay/length (CoDel, PIE) or average queue length (RED). The **one concrete exception found** is TDQM (GLOBECOM 2002), which runs a dedicated **"burstiness factor" control loop** alongside a utilization loop — the closest thing to a dispersion-reactive AQM in the literature. I could not confirm that its "burstiness factor" is exactly an IDC/Fano factor.

### Cited Findings
- **TDQM — Two-Dimensional Queue Management (GLOBECOM 2002)** is the nearest prior art: it characterizes congestion with *two independent metrics* — a link **utilization factor ρ** and a **burstiness factor β** — each feeding its own control loop and generating congestion-feedback bits; burstiness control "tends to break up long busy periods into smaller ones"; observation window ~ buffer drainage time; described as "similar in spirit to RED." This is a closed-loop controller that reacts to a measured burstiness statistic. — [TDQM PDF (UDel/Mills page)](https://www.eecis.udel.edu/~mills/database/papers/globecom2002_tdqm.pdf) **[AUTHORSHIP UNVERIFIED — the PDF's text streams are FlateDecode-compressed and did not decode locally; no pypdf/poppler available; author list and exact venue pagination could not be confirmed. Internal DVI name "globecom2002_dav.dvi"; hosted on D. L. Mills' page at Univ. of Delaware. DO NOT cite author names without independent confirmation (IEEE Xplore).]**
- Standard AQM control signals are delay/length, NOT dispersion: CoDel and PIE key on sojourn/queueing *delay*; RED on *average queue length*. — [PIE paper (Duke CS copy)](https://courses.cs.duke.edu/fall24/compsci514/readings/pie.pdf); AQM survey framing AQM as a signal-processing problem — [Bohacek et al. AQM review](https://www.eecis.udel.edu/~bohacek/Papers/aqmreview.pdf)
- Analytical AQM-under-burstiness work exists (MMPP/Markov-modulated arrivals to study how burstiness degrades AQM performance), but burstiness is the *workload*, not the *control signal*. — [AQM analytical modeling, CORE copy](https://core.ac.uk/download/136776.pdf)

### Inferences
- TDQM is the strongest single piece of prior art for "AQM that reacts to a burstiness signal." If BullwhipGuard's dispersion signal is specifically the IDC/Fano factor and TDQM's "burstiness factor" is a different (e.g., busy-period or peak-rate) statistic, BullwhipGuard retains a genuine novelty wedge: *the specific choice of IDC/Fano factor as the AQM/throttle control variable.* The paper must obtain and read TDQM to characterize β precisely — this is the citation most likely to be raised by a reviewer.

### Gaps
- Could not confirm whether TDQM's β equals an index of dispersion / Fano factor (PDF undecodable locally). This is the single most important open verification item. No RED/CoDel/PIE variant found that uses an explicit Fano factor.

---

## Q5. 2020–2026 ML/statistical "anomaly-triggered" throttling that effectively keys on variance of request rate

### Takeaway
I found **no published system** that throttles/sheds by computing the variance/CV/IDC of the request rate as the trigger. Production rate limiters (Uber, gateways) absorb bursts with token buckets and buffers; LLM-serving studies *measure* CV but use it descriptively. This is a strong positive signal for BullwhipGuard's novelty.

### Cited Findings
- **Uber's rate limiting**: handles burstiness via token-bucket retention (tokens kept up to 10s, configurable to 20s for burstier services) and unused-token circular buffers; moved to aggregated/probabilistic dropping — none of it computes a variance/dispersion trigger. — [Uber engineering blog](https://www.uber.com/blog/ubers-rate-limiting-system/)
- **Adaptive rate limiting** guidance (gateways) treats burstiness as "traffic in clumps" handled by edge token buckets — again, absorption, not a measured-variance trigger. — [DZone: adaptive rate limiting, Spring Cloud Gateway](https://dzone.com/articles/adaptive-rate-limiting-spring-cloud-gateway)
- A representative **load-shedding manager** (patent, 2022-era) decides rejection using minimum-request-count and **error-rate** thresholds — mean/rate-based, not variance-based. — [USPTO PDF 11,340,944](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11340944)
- **Workload-characterization studies (2016–2026)** confirm real web/LLM traffic has CV ≫ 1 (bursty) and *measure* it, but do not throttle on it: load-generator realism (CV≈1 for Poisson) — [arXiv 1809.10663](https://arxiv.org/pdf/1809.10663); LLM-serving CV-of-IAT characterization — [arXiv 2608.13573](https://arxiv.org/pdf/2608.13573).

### Inferences
- The absence of any "shed-on-variance" production or research system — despite CV/IDC being routinely *measured* — is the cleanest evidence that BullwhipGuard's core trigger is under-explored. Modern overload controllers that *are* state-of-the-art (e.g., datacenter RPC overload control) key on **queueing delay / latency**, not dispersion; this is the contrast the paper should headline.

### Gaps
- I did not exhaustively search closed-source/industry postmortems; a system could exist internally. Also did not separately verify datacenter overload-control baselines (e.g., Breakwater-style queueing-delay admission) in depth — but all evidence points to latency/queue signals, not dispersion.

---

## Ranked prior-art list and novelty verdict

### Ranked by closeness to "a feedback controller that measures dispersion and throttles on it"

1. **TDQM — Two-Dimensional Queue Management, GLOBECOM 2002** *(CLOSEST)* — an actual closed-loop AQM with a dedicated **burstiness-factor control loop** that marks/drops on a measured burstiness statistic. Gap vs. BullwhipGuard: unclear whether β = IDC/Fano factor; it's a router-queue mechanism, not a service/cache-pipeline load shedder. **[AUTHORSHIP UNVERIFIED]** — [PDF](https://www.eecis.udel.edu/~mills/database/papers/globecom2002_tdqm.pdf)
2. **Measurement-based admission control via effective bandwidth (1990s–2010s)** — feeds *measured rate variance* into admission decisions. Gap: variance is an input to an overflow-probability estimate, the trigger is still predicted loss, and it's admission (connection-level), not continuous dispersion-reactive shedding. — [Springer chapter](https://rd.springer.com/content/pdf/10.1007/978-0-387-35355-5_12.pdf), [NTNU thesis](https://ntnuopen.ntnu.no/ntnu-xmlui/bitstream/handle/11250/262372/374045_FULLTEXT01.pdf?sequence=1)
3. **ATM call-admission patents using "dispersion of traffic speed" (US 5,335,222)** and **IDC-based packet scheduling (EP 1,528,728 A1)** — dispersion statistics wired directly into admission/scheduling decisions. Gap: static per-call/per-packet decisions, not a continuous dispersion-feedback throttle. — [US5335222](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/5335222), [EP1528728A1](https://data.epo.org/gpi/EP1528728A1)
4. **Cruz (σ,ρ) network calculus (1991) + token/leaky-bucket shaping** — *constrains* burstiness to an a-priori envelope. Gap: open-loop shaping-to-a-bound, no measurement feedback — the key distinction, not a true competitor. — [UIUC IDEALS](https://ideals.illinois.edu/items/69536)
5. **Variability-aware autoscalers (MEAD, Chiron, BAScaler, 2021–2026)** — use SCV/MAP/IDC as a *provisioning* input. Gap: they *add capacity* on dispersion; they do not *shed/throttle* on it (the dual problem). — [MEAD](https://www.doc.ic.ac.uk/~gcasale/content/pdfs/ccgrid21mead.pdf), [Chiron](https://arxiv.org/pdf/2501.08090)
6. **IDC as a traffic/queueing descriptor (Gusella 1991; Whitt & You, ORL 47:99–104, 2019; RQNA arXiv 2003.11174; Mi/Casale burstiness-injection ICAC 2009)** — establishes IDC/Fano factor as a rigorous, well-understood burstiness measure, but purely for characterization, queueing analysis, or workload injection — never as a control trigger. — [Whitt & You, NSF-PAR](https://par.nsf.gov/servlets/purl/10120242); [Mi et al. ICAC'09, DOI 10.1145/1555228.1555267](https://www.doc.ic.ac.uk/~gcasale/content/pdfs/icac09burstiness.pdf)

### One-line verdict
**PARTIALLY ANTICIPATED.** The dispersion signal itself (IDC/Fano factor) and even variance-fed admission control are established prior art, and TDQM (2002) is a genuine closed-loop AQM that reacts to a measured burstiness factor — so BullwhipGuard is not wholly novel. But I found **no published controller that uses a real-time index-of-dispersion / Fano-factor of the request stream as the *primary* throttle/load-shedding trigger** (vs. mean utilization, queue length, or latency), especially for a service/cache pipeline rather than a router queue. The defensible novelty wedge is the *specific* choice of IDC/Fano factor as the control variable in a shedding loop and the supply-chain "bullwhip" framing; the paper must (a) obtain and precisely characterize TDQM's burstiness factor, and (b) explicitly distinguish measurement-feedback from (σ,ρ) shaping-to-a-bound and from variance-as-input MBAC.

### Confidence & verification status
- Verdict confidence: **medium-high** on the gap (no dispersion-triggered shedder found across systems, networking, AQM, and 2020–26 ML venues), **medium** on completeness (reference-lookup/OpenAlex was down all session; TDQM internals unconfirmed).
- **Machine-verification of citations was unavailable** (OpenAlex/checker 429/timeout on every call). All metadata is web-cross-checked only. Before the paper cites these, re-run `verify_bibtex` on: Cruz 1991 Parts I/II (DOIs 10.1109/18.61109, 10.1109/18.61110), Gusella 1991 JSAC (10.1109/49.68448), Mi et al. ICAC'09 (10.1145/1555228.1555267), Whitt & You ORL 2019 (47:99–104), and resolve TDQM authorship via IEEE Xplore (GLOBECOM 2002).
