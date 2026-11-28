# Phase 3 — Paper-to-Results Consistency

**Goal:** compare every number, table, figure, and claim in `docs/paper/paper_revised.tex` against the actual outputs in `results_v3/`. List mismatches, stale results, and overclaims.
**Method:** regenerated `numbers.tex` + all `generated/*.tex` from the current `results_v3/` into a scratch mirror (no project file touched) and diffed against the committed paper files; ran the static checker `check_paper.py` (read-only); cross-checked count macros against raw data; verified literal (non-macro) prose numbers and qualitative claims against the result JSONs; checked figure provenance.
**Tagging:** VERIFIED / INFERRED / UNVERIFIED.

---

## 1. Headline

**The paper's numeric and tabular content is fully consistent with the current results. Regenerating every macro and table from `results_v3/` reproduces the committed paper files exactly. No stale number, no table mismatch, and no overclaim were found.** The macro-provenance discipline (every number is a `\newcommand` traced to a `results_v3/` file) works as designed. The only blemishes are four hardcoded literal numbers in the Conclusion (currently correct, but not macros) and dataset-size literals that cannot be checked without the live database.

---

## 2. What was verified (VERIFIED)

| Check | Result |
| :--- | :--- |
| Regenerate `numbers.tex` (1299 macros) from current `results_v3/` | **IDENTICAL** to committed `docs/paper/numbers.tex` → **no stale numbers** |
| Regenerate all **14** `generated/*.tex` tables | **All 14 IDENTICAL** to committed → **no stale tables** |
| `experiments/check_paper.py` (static validation of the real paper) | **OK** — 281 macros used all defined; 23 cite keys all in `references.bib`; every `\input`/figure exists; braces balanced; **no banned/overclaim phrases**; provenance (every macro → existing `results_v3/` file) passes |
| Count macros vs raw data | v2: `VTwoRuns=70` = 70 raw `summary.json`; `VTwoValid=60`+`VTwoInvalid=10`=70; `VTwoCells=14`×`VTwoSeeds=5`=70 ✓. v1: `RStotal=53` = 53 raw; `RSvalid=49`+`RSexcluded=4`=53 ✓ |
| Conclusion literal ranges vs macros | "36.5%–55.7%" = min/max of {Tpcc 36.5, Imdb 40.7, Rq 55.7} (over identical) ✓; "22.2%–54.4%" = min/max of {Tpcc 22.2, Imdb 33.8, Rq 54.4} (over jitter) ✓; "roughly three quarters" = 72–78% real-stack ✓ |
| Qualitative M2 claim vs results | BullwhipGuard: IMDb 98.5%, synthetic 95.4% (healthy) vs **TPC-C 32.6%, 0/5 valid** (fails) — matches `bench_results.md` and the narrative exactly |
| Figures | All 3 (`m1_curves`, `realstack_curves`, `realstack_v2_curves`) **byte-identical** to the committed `results_v3/` source figures |
| Abstract ↔ body ↔ conclusion | Reductions (76% id / 72% jit), overload claim ("every non-coalescing run overloads, every coalescing run stable"), phase-assignment "not distinguishable", success-rate ranges — all macro-backed and mutually consistent |

**⇒ Phase-1 flag F4 ("un-checked numbers") is RESOLVED: every number in the paper is current and traceable.**

---

## 3. Mismatches / stale results

**None of substance.** Regeneration is byte-exact for every macro and every table. The macro layer cannot drift from the results without `check_paper.py` failing, and it passes.

The only non-macro numbers in the prose are catalogued in §4 (findings P3-1, P3-2).

---

## 4. Findings

### P3-1 — Four hardcoded literal numbers in the Conclusion — **LOW (consistency / stale-risk)**
- **Where:** `docs/paper/paper_revised.tex:502` — "36.5\%--55.7\% (22.2\%--54.4\% over jitter)". These four values are typed literals, **not macros**, unlike the rest of the paper.
- **Status:** Currently **CORRECT** — they equal the min/max of `\{Rq,Imdb,Tpcc\}MOneCoalId/JitRed`. But they will **not** auto-update if `results_v3/` changes and `paper_numbers.py` is rerun, and they violate the paper's own stated rule ("every number is a macro"). A future result edit could silently make the Conclusion stale while `check_paper.py` still passes (it does not range-check literals).
- **Fix:** Add macros (e.g. `\SqlCoalIdRedMin/Max`, `\SqlCoalJitRedMin/Max`) computed in `paper_numbers.py` as the min/max over the three workloads, and use them in the Conclusion. *(Audit will not edit until approved.)*

### P3-2 — Dataset-size literals cannot be independently verified — **LOW (UNVERIFIED, not a mismatch)**
- **Where:** `:37/:349/:476` — "367{,}955" (rated titles, used consistently 3×), and `:349` "5{,}708{,}132" principals, "1{,}491{,}555" names, TPC-C "400{,}000" stock / "1{,}200{,}000" order lines.
- **Status:** **Internally consistent** (the repeated 367,955 agrees everywhere). But these are counts of the loaded IMDb/TPC-C data; they live in the database, not in any committed `results_v3/` file, so they cannot be checked without the live stack (Docker not available here). Not a detected mismatch — simply unverifiable in this environment.
- **Fix:** none needed for correctness; optionally emit them as macros from a one-row `SELECT count(*)` captured at load time, so they too are provenanced.

### P3-3 — Figure *content* currency inferred, not pixel-verified — **INFO**
- The three figures are byte-identical to the committed `results_v3/` source PNGs (VERIFIED), and the numeric results they derive from are current (numbers.tex regenerated identically). So the figures are as current as the tables (**INFERRED current**). I did **not** regenerate the PNGs from scratch and pixel-compare — PNG diffs are unreliable across font/anti-aliasing/Matplotlib builds, and it adds ~30 min of sim time for little assurance beyond what the numeric check already gives.

### P3-4 — No full LaTeX build performed — **INFO**
- `check_paper.py` is the static substitute (macros, citations, `\input`/figure existence, brace balance, banned phrases) and **passes**. A real `pdflatex`+`bibtex` build was not run (no TeX toolchain in this environment); `paper_revised_overleaf.zip` is provided for compilation. Page-limit/overflow checks are deferred to Phase 6 (and need a compile).

---

## 5. Overclaim scan

**No overclaims found.** The draft is heavily hedged and self-limiting; `check_paper.py` actively bans the earlier preprint's inflated phrases ("eBPF", "10.57", "382", "we prove", unqualified "token bucket"/"pre-registered", "dedicated hardware", "first closed-form") and finds none. Spot audit of the strongest claims:
- FPR "at most X" uses the max over null rows — correct by construction.
- Power claims openly admit low power (detects R̃≈1.10 in only ~21%).
- BullwhipGuard is reported **failing** on TPC-C and losing to baselines under sustained overload — the paper does not oversell its own method.
- The high-utilisation × coalescing interaction is reported as **not estimable**, not spun.

The remaining concerns about these claims are about experimental *design* (few seeds, synthetic popularity, private pre-registration, open-loop sim) — Phase 2 (P2-4) and Phase 5 — not about the paper misreporting its own results.

---

## 6. Secondary artifact note (not the submission)

`README.md` is hand-maintained (not macro-generated). Spot-checks agree with the paper (e.g. v2 coalescing ×0.28 jitter / ×0.24 identical = `VTwoCoalJitL`/`VTwoCoalIdL`; "76% / 72%" reductions). It is a project artifact, not the submission, but if it is ever shipped as an appendix its hand-typed numbers are a drift risk. Low priority.

---

## 7. Phase 3 conclusion

- **Paper ↔ results consistency is essentially perfect:** all 1299 macros and all 14 tables regenerate identically; `check_paper.py` passes; count macros match raw data; qualitative claims match the result files; figures are the committed result figures.
- **No stale numbers, no table mismatches, no overclaims.**
- Minor: **P3-1** (4 hardcoded Conclusion literals — correct now, should be macros), **P3-2** (dataset sizes unverifiable without the DB), plus INFO items on figure-pixel and LaTeX-build verification deferred.
- This is an unusually clean result and reflects the project's macro-provenance discipline.
