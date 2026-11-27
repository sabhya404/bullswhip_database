"""
paper_numbers.py - Write every number quoted in docs/paper/paper_revised.tex into docs/paper/numbers.tex.

Single source of truth for the paper (R3-024 / R3-055): the draft uses only \\newcommand macros defined here,
and every macro is computed from a result file in results_v3/ (or the validation suite output).

    python experiments/paper_numbers.py            # reads results_v3/, writes docs/paper/numbers.tex
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
R3 = ROOT / "results_v3"
OUT = ROOT / "docs" / "paper" / "numbers.tex"

macros: dict = {}
sources: dict = {}


def put(name: str, value, fmt: str, src: str):
    macros[name] = format(value, fmt) if not isinstance(value, str) else value
    sources[name] = src


def load(p: Path):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def roman(i: int) -> str:
    return "ABCDEFGHIJ"[i]


# ------------------------------------------------------------------ validation suite (written into results_v3/ by
# python tests/test_validation_suite.py --out-dir results_v3/simulation; review C-14 / P1.13)
val = {r["id"]: r for r in load(R3 / "simulation" / "validation_results.json")}
src = "results_v3/simulation/validation_results.json (V9)"
put("FPRthinRt", val["V9.bernoulli thinning m=0.3"]["observed"], ".2f", src)
put("FPRthinR", val["V9.bernoulli thinning m=0.3.plainR"]["observed"], ".2f", src)
put("FPRfanRt", val["V9.poisson fan-out f=2"]["observed"], ".2f", src)
put("FPRfanR", val["V9.poisson fan-out f=2.plainR"]["observed"], ".2f", src)
put("NvalidationPass", sum(1 for r in val.values() if r["status"] == "PASS"), "d", src)

# ------------------------------------------------------------------ R~ decision rule: FPR with estimated cF2 and power
# (experiments/run_rt_validation.py; review C-16, C-17)
rv = load(R3 / "simulation" / "rt_validation.json")
src = "results_v3/simulation/rt_validation.json"
_null = [r for r in rv["rows"] if r["task"] == "null"]
put("RtvReps", rv["meta"]["reps"], ",d", src)
put("RtvNullRows", len(_null), "d", src)
for mode, rule, tag in (("resample", "w1", "ResOne"), ("resample", "peak", "ResPeak"), ("plugin", "w1", "PlugOne"),
                        ("plugin", "peak", "PlugPeak"), ("oracle", "w1", "OraOne"), ("oracle", "w1_eps0", "OraOneNoEps")):
    rates = [r[f"{mode}.{rule}"]["rate"] for r in _null]
    worst = max(_null, key=lambda r: r[f"{mode}.{rule}"]["rate"])
    put(f"Rtv{tag}Max", max(rates), ".3f", src)
    put(f"Rtv{tag}MaxHi", worst[f"{mode}.{rule}"]["hi"], ".3f", src)
    put(f"Rtv{tag}Mean", float(np.mean(rates)), ".3f", src)
for r in rv["rows"]:
    if r["task"] == "power" and r["key"][1] > 0:
        up, p2 = r["key"]
        tag = ("Poi" if up == "poisson" else "Cox") + {0.05: "A", 0.1: "B", 0.25: "C", 0.5: "D", 1.0: "E"}[p2]
        put(f"RtvPow{tag}", r["resample.w1"]["rate"], ".2f", src)
        put(f"RtvPow{tag}Pct", 100 * r["resample.w1"]["rate"], ".0f", src)
        put(f"RtvPowPeak{tag}", r["resample.peak"]["rate"], ".2f", src)
        put(f"RtvPowPeak{tag}Pct", 100 * r["resample.peak"]["rate"], ".0f", src)
        put(f"RtvMed{tag}", r["median_rt1"], ".2f", src)
        if "true_rt" in r:
            put(f"RtvTrue{tag}", r["true_rt"], ".2f", src)

# ------------------------------------------------------------------ M1 real stack (valid cells only)
rs = load(R3 / "realstack" / "realstack_results.json")
src = "results_v3/realstack/realstack_results.json"
put("RSexcluded", len(rs.get("_excluded", [])), "d", src)
put("RSvalid", sum(len(v) for k, st in rs.items() if not k.startswith("_") for v in st.values()), "d", src)
cfg = load(ROOT / "config" / "testbed_m1.json")["stages"]


def var_ratio(stage, num, den):
    a = {s["seed"]: s["var_L2_per_tick"] for s in rs[stage].get(num, [])}
    b = {s["seed"]: s["var_L2_per_tick"] for s in rs[stage].get(den, [])}
    r = [a[k] / b[k] for k in a if k in b]
    return float(np.mean(r)), float(min(r)), float(max(r)), len(r)


for stage in ("A", "B", "C", "D"):
    runs = [s for v in rs[stage].values() for s in v]
    lam = cfg[stage]["lam"]
    G = float(np.mean([s["G"] for s in runs]))
    rho = lam * G * cfg[stage]["db_sleep"] / cfg[stage]["pool"]
    put(f"RSrho{stage}", rho, ".2f", src + " + config/testbed_m1.json")
for stage, num, tag in (("B", "coalesce", "CoalB"), ("D", "coalesce", "CoalD"), ("A", "coalesce", "CoalA"),
                        ("D", "slot+coalesce", "SlotCoalD"), ("D", "staggered", "StagD"), ("B", "identical", "IdentB"),
                        ("B", "refresh-ahead", "RefreshB"), ("A", "identical", "IdentA")):
    m, lo, hi, n = var_ratio(stage, num, "jitter")
    put(f"RS{tag}", m, ".2f", src)
    put(f"RS{tag}Lo", lo, ".2f", src)
    put(f"RS{tag}Hi", hi, ".2f", src)
    put(f"RS{tag}N", n, "d", src)
    put(f"RS{tag}Red", 100 * (1 - m), ".0f", src)
for kind, tag in (("periodic", "CoalCper"), ("random", "CoalCrnd")):
    m, lo, hi, n = var_ratio("C", f"coalesce_{kind}", f"jitter_{kind}")
    put(f"RS{tag}", m, ".2f", src)
    put(f"RS{tag}Red", 100 * (1 - m), ".0f", src)
    put(f"RS{tag}N", n, "d", src)
put("RSseedsC", min(len(v) for v in rs["C"].values()), "d", src)
_low_rho_red = [float(macros[k]) for k in ("RSCoalBRed", "RSCoalDRed", "RSCoalCperRed", "RSCoalCrndRed")]
put("RSCoalMinRed", min(_low_rho_red), ".0f", src)
put("RSCoalMaxRed", max(_low_rho_red), ".0f", src)
put("RStotal", int(macros["RSvalid"]) + int(macros["RSexcluded"]), "d", src)
put("RSseedsAmin", min(len(v) for v in rs["A"].values()), "d", src)
put("RSseedsAmax", max(len(v) for v in rs["A"].values()), "d", src)
put("RSvarStagD", float(np.mean([s["var_L2_per_tick"] for s in rs["D"]["staggered"]])), ".2f", src)
put("RSvarJitD", float(np.mean([s["var_L2_per_tick"] for s in rs["D"]["jitter"]])), ".2f", src)
m_, lo_, hi_, n_ = var_ratio("D", "slot", "jitter")
put("RSSlotD", m_, ".2f", src)
put("RSSlotDLo", lo_, ".2f", src)
put("RSSlotDHi", hi_, ".2f", src)
# coalescing at a fixed TTL policy (review C-4, P1.5): same TTL policy with / without coalescing, same-seed runs
_coal = {(c["stage"], c["with"]): c for c in rs["_coalescing_fixed_ttl"]}
for (stage, num), tag in ((("B", "coalesce"), "B"), (("D", "slot+coalesce"), "D"), (("A", "coalesce"), "A"),
                          (("C", "coalesce_random"), "Crnd"), (("C", "coalesce_periodic"), "Cper")):
    c = _coal[(stage, num)]
    rr = [p["ratio"] for p in c["per_seed"]]
    put(f"RSFix{tag}", c["mean"], ".2f", src)
    put(f"RSFix{tag}Lo", min(rr), ".2f", src)
    put(f"RSFix{tag}Hi", max(rr), ".2f", src)
    put(f"RSFix{tag}Red", 100 * (1 - c["mean"]), ".0f", src)
    put(f"RSFix{tag}N", len(rr), "d", src)
_fix_low = [100 * (1 - _coal[k]["mean"]) for k in (("B", "coalesce"), ("D", "slot+coalesce"), ("C", "coalesce_random"), ("C", "coalesce_periodic"))]
put("RSFixMinRed", min(_fix_low), ".0f", src)
put("RSFixMaxRed", max(_fix_low), ".0f", src)
_exc = rs["_excluded"]
put("RSexclMaxLagS", max(e["lag_ms"]["p99"] for e in _exc) / 1000.0, ".0f", src)
# delivered arrival dispersion of the load generator, valid stable-arrival runs (review C-9)
_f0 = [s["fano_L0_scheduled"] for st in ("A", "B", "D") for v in rs[st].values() for s in v]
put("RSFanoLzeroMin", min(_f0), ".2f", src)
put("RSFanoLzeroMax", max(_f0), ".2f", src)

# which same-seed v1 runs share an arrival stream (testbed/check_pairing.py; review C-6, C-13)
pc = load(R3 / "realstack" / "pairing_check.json")
src = "results_v3/realstack/pairing_check.json"
_bd = [r for r in pc if r["stage"] in ("B", "D")]
put("PairBDMinCorr", min(r["corr_L0"] for r in _bd), ".2f", src)
put("PairBDPaired", sum(r["paired"] for r in _bd), "d", src)
put("PairBDN", len(_bd), "d", src)
_acj = [r for r in pc if r["stage"] in ("A", "C") and r["reference"] == "jitter" and r["workload"] != "periodic"]
put("PairACJitMaxAbsCorr", max(abs(r["corr_L0"]) for r in _acj), ".2f", src)
put("PairACJitPaired", sum(r["paired"] for r in pc if r["stage"] in ("A", "C") and r["reference"] == "jitter"), "d", src)
_acc = [r for r in pc if r["stage"] in ("A", "C") and r["reference"] == "identical" and r["policy"] == "coalesce"]
put("PairACCoalPaired", sum(r["paired"] for r in _acc), "d", src)
put("PairACCoalN", len(_acc), "d", src)

# ------------------------------------------------------------------ M1 simulation matrix (5 seeds)
m1 = load(R3 / "simulation" / "m1_results.json")
src = "results_v3/simulation/m1_results.json"


def m1_var(pol, wl="stable", pop="zipf"):
    rs_ = [r for r in m1["partB"] if r["policy"] == pol and r["workload"] == wl and r["popularity"] == pop]
    return float(np.mean([r["curves"]["cache"][0]["F_dn"] * r["mean_L2"] for r in rs_])), \
        float(np.mean([r["backlog_max"] for r in rs_])), \
        float(max(np.mean([[c["Rt"] for c in r["curves"]["cache"]] for r in rs_], axis=0)))


for pol, tag in (("identical", "Ident"), ("jitter", "Jit"), ("staggered", "Stag"), ("identical+coalesce", "Coal"),
                 ("identical+xfetch", "Xfetch")):
    v, bl, pk = m1_var(pol)
    put(f"SimVar{tag}", v, ".1f", src)
    put(f"SimBacklog{tag}", bl, ".0f", src)
    put(f"SimPeakRt{tag}", pk, ".2f", src)
put("SimStagOverJit", macros_val := float(m1_var("staggered")[0] / m1_var("jitter")[0]), ".2f", src)
# ------------------------------------------------------------------ M1 simulation: coalescing at a fixed TTL policy (2 x 2)
c22 = {r["s"]: r for r in load(R3 / "simulation" / "m1_coalesce_2x2.json")["summary"]}
src = "results_v3/simulation/m1_coalesce_2x2.json"
# identical+coalesce against jitter: two factors change at once (review C-5); taken from CRN 2x2 so seed count & CRN match SimFixMixedSOne
put("SimCoalRed", 100 * (1 - c22[1.0]["contrasts"]["identical+coalesce/jitter"]["mean"]), ".0f", src)
for s, st in ((1.0, "One"), (1.5, "OneHalf")):
    for key, tag in (("identical+coalesce/identical", "Ident"), ("jitter+coalesce/jitter", "Jit"), ("identical+coalesce/jitter", "Mixed")):
        c = c22[s]["contrasts"][key]
        put(f"SimFix{tag}S{st}", c["mean"], ".3f", src)
        put(f"SimFix{tag}S{st}Red", 100 * (1 - c["mean"]), ".0f", src)
    put(f"SimVarJitCoalS{st}", c22[s]["policies"]["jitter+coalesce"]["var_L2"], ".1f", src)

# ------------------------------------------------------------------ M1 factorial sweep of the phase assignment (review P1.2)
fac = load(R3 / "simulation" / "m1_phase_factorial.json")
src = "results_v3/simulation/m1_phase_factorial.json"
put("FacCells", fac["counts"]["rank_rr"]["cells"], "d", src)
put("FacNseeds", len(fac["meta"]["seeds"]), "d", src)
put("FacRuns", len(fac["runs"]), ",d", src)
FAC_TAG = {"identical": "Ident", "jitter2": "JitTwo", "jitter8": "JitEight", "rank_rr": "RR", "coprime17": "Cop",
           "golden": "Gold", "random_once": "RandOnce"}
for grp, cnt in [("All", fac["counts"])] + [({"1": "LfOne", "2": "LfTwo", "4": "LfFour"}[k], v) for k, v in fac["counts_by_Lf"].items()]:
    for name, tag in FAC_TAG.items():
        c = cnt[name]
        put(f"Fac{tag}{grp}Cells", c["cells"], "d", src)
        put(f"Fac{tag}{grp}Above", c["ci_above_1"], "d", src)
        put(f"Fac{tag}{grp}Below", c["ci_below_1"], "d", src)
        put(f"Fac{tag}{grp}Min", c["ratio_min"], ".2f", src)
        put(f"Fac{tag}{grp}Max", c["ratio_max"], ".2f", src)
        for rho, rt in (("0.75", "Mid"), ("0.95", "High")):
            put(f"Fac{tag}{grp}PeakBelow{rt}", c["peak_backlog_ci_below_1"][rho], "d", src)
            put(f"Fac{tag}{grp}PeakAbove{rt}", c["peak_backlog_ci_above_1"][rho], "d", src)
            put(f"Fac{tag}{grp}PNNBelow{rt}", c["p99_backlog_ci_below_1"][rho], "d", src)
            put(f"Fac{tag}{grp}PNNAbove{rt}", c["p99_backlog_ci_above_1"][rho], "d", src)
_lf2 = [c for c in fac["cells"] if c["Lf"] >= 2]
put("FacRRLfTwoPlusMin", min(c["regimes"]["rank_rr"]["var_over_ref"]["mean"] for c in _lf2), ".2f", src)
put("FacRRLfTwoPlusMax", max(c["regimes"]["rank_rr"]["var_over_ref"]["mean"] for c in _lf2), ".2f", src)
put("FacRRLfTwoPlusAbove", sum(1 for c in _lf2 if c["regimes"]["rank_rr"]["var_over_ref"]["lo"] > 1), "d", src)
put("FacLfTwoPlusCells", len(_lf2), "d", src)
_paper = next(c for c in fac["cells"] if c["Lf"] == 2 and c["R"] == 40 and c["s"] == 1.0)
for name, tag in (("coprime17", "Cop"), ("golden", "Gold"), ("rank_rr", "RR"), ("random_once", "RandOnce")):
    put(f"FacPaper{tag}", _paper["regimes"][name]["var_over_ref"]["mean"], ".2f", src)
    put(f"FacPaper{tag}PeakHigh", _paper["regimes"][name]["backlog"]["0.95"]["peak_over_ref"][0], ".2f", src)
put("SimNseeds", len({r["seed"] for r in m1["partB"]}), "d", src)
vu, _, _ = m1_var("staggered", pop="uniform")
ju, _, _ = m1_var("jitter", pop="uniform")
put("SimStagOverJitUniform", vu / ju, ".2f", src)

# ------------------------------------------------------------------ Theorem-1 skew sweep
sk = load(R3 / "simulation" / "m1_skew_sweep.json")
src = "results_v3/simulation/m1_skew_sweep.json"
for c in sk["summary"]:
    tag = f"N{c['N']}s{str(c['s']).replace('.', 'p')}"
    sj = c["staggered_over_jitter"]
    put(f"Skew{tag}", sj["mean"], ".2f", src)
    put(f"Skew{tag}Lo", sj["lo"], ".2f", src)
    put(f"Skew{tag}Hi", sj["hi"], ".2f", src)
    put(f"Skew{tag}Bl", c["staggered_over_jitter_backlog"], ".2f", src)
put("SkewNseeds", len(sk["seeds"]), "d", src)
_ratios = [c["staggered_over_jitter"]["mean"] for c in sk["summary"]]
put("SkewRatioMinPct", 100 * (min(_ratios) - 1), ".0f", src)
put("SkewRatioMaxPct", 100 * (max(_ratios) - 1), ".0f", src)
put("SkewCells", len(sk["summary"]), "d", src)
put("SkewCellsAboveOne", sum(1 for c in sk["summary"] if c["staggered_over_jitter"]["lo"] > 1.0), "d", src)
_bl_low = [c["staggered_over_jitter_backlog"] for c in sk["summary"] if c["s"] <= 1.2]
_bl_high = [c["staggered_over_jitter_backlog"] for c in sk["summary"] if c["s"] >= 1.5]
put("SkewBlLowMin", min(_bl_low), ".2f", src)
put("SkewBlLowMax", max(_bl_low), ".2f", src)
put("SkewBlHighMin", min(_bl_high), ".2f", src)
put("SkewBlHighMax", max(_bl_high), ".2f", src)

# ------------------------------------------------------------------ M2 simulation matrix
m2 = load(R3 / "simulation" / "m2_results.json")
src = "results_v3/simulation/m2_results.json"


def m2cell(regime, pol, wl, key):
    xs = [r[key] for r in m2 if r["regime"] == regime and r["policy"] == pol and r["workload"] == wl]
    return float(np.mean(xs))


for regime, rt in (("normal", "Norm"), ("threshold", "Thr"), ("overload", "Over")):
    for pol, pt in (("fail_fast", "FF"), ("immediate", "Imm"), ("exponential_jitter", "Jit"), ("retry_budget", "Bud"), ("fixed", "Fix")):
        put(f"MtwoG{rt}{pt}", m2cell(regime, pol, "stable", "mean_gain"), ".2f", src)
        put(f"MtwoSucc{rt}{pt}", 100 * m2cell(regime, pol, "stable", "success_rate"), ".1f", src)
        put(f"MtwoVar{rt}{pt}", m2cell(regime, pol, "periodic", "var_L1"), ",.0f", src)
        put(f"MtwoRt{rt}{pt}", m2cell(regime, pol, "stable", "peak_rt"), ".2f", src)
put("MtwoNseeds", len({r["seed"] for r in m2}), "d", src)

# ------------------------------------------------------------------ metastability
ms = load(R3 / "simulation" / "m2_metastability.json")["summary"]
src = "results_v3/simulation/m2_metastability.json"
for d in (50, 200):
    for pol, pt in (("fail_fast", "FF"), ("immediate", "Imm"), ("fixed", "Fix"), ("exponential_jitter", "Jit"),
                    ("retry_budget", "Bud"), ("bullwhip_guard", "Guard"), ("load_shedding", "Shed"), ("codel", "Codel"),
                    ("dagor", "Dagor"), ("breakwater", "Bw")):
        s = ms[f"{d}|{pol}"]
        dt = "Short" if d == 50 else "Long"
        put(f"Meta{dt}{pt}Rec", f"{s['recovered']}/{s['n']}", "s", src)
        put(f"Meta{dt}{pt}Tail", s["goodput_tail"], ".2f", src)

# ------------------------------------------------------------------ overload baselines (both regimes)
bl = load(R3 / "baselines" / "overload_baselines.json")
src = "results_v3/baselines/overload_baselines.json"
for wl, wt in (("stable", "St"), ("periodic", "Pe")):
    for pol, pt in (("fail_fast", "FF"), ("immediate", "Imm"), ("fixed", "Fix"), ("exponential_jitter", "Jit"),
                    ("retry_budget", "Bud"), ("load_shedding", "Shed"), ("codel", "Codel"), ("dagor", "Dagor"),
                    ("breakwater", "Bw"), ("bullwhip_guard", "Guard")):
        r = bl[wl][pol]
        put(f"BL{wt}{pt}Var", r["var_L1_mean"], ",.0f", src)
        put(f"BL{wt}{pt}VarSd", r["var_L1_std"], ",.0f", src)
        put(f"BL{wt}{pt}Thr", r["mean_L3_mean"], ".1f", src)
        put(f"BL{wt}{pt}Backlog", r["backlog_mean"], ",.0f", src)
        put(f"BL{wt}{pt}Rt", r["rt_mean"], ".2f", src)
        put(f"BL{wt}{pt}Succ", 100 * r["success_rate_mean"], ".1f", src)

# ------------------------------------------------------------------ sensitivity (lead time)
se = load(R3 / "sensitivity" / "sensitivity_results.json")["lead_time_sweep"]
src = "results_v3/sensitivity/sensitivity_results.json"
put("LeadImmZero", se["0"]["immediate"]["var_L1_mean"], ",.0f", src)
put("LeadImmEight", se["8"]["immediate"]["var_L1_mean"], ",.0f", src)

# ------------------------------------------------------------------ Real-SQL workload (testbed/tb_realquery.py)
rq_path = R3 / "realstack_rq" / "realquery_results.json"
rq = load(rq_path)
src_rq = "results_v3/realstack_rq/realquery_results.json"
m1p24 = rq["m1_pool24"]["policies"]
m1p24c = rq["m1_pool24"]["contrasts"]
m1p8 = rq["m1_pool8"]["policies"]
m2per = rq["m2_periodic"]["policies"]

put("RqMOneNseeds", m1p24["identical"]["n_runs"], "d", src_rq)
put("RqMOneMaxLag", max(v["max_lag_p99"] for v in m1p24.values()), ".1f", src_rq)
for pol, tag in (("identical", "Ident"), ("jitter", "Jit"), ("coalesce", "Coal"), ("jitter+coalesce", "JitCoal"),
                 ("slot", "Slot"), ("slot-x17", "SlotX")):
    put(f"RqMOne{tag}Var", m1p24[pol]["var_L2"]["mean"], ".2f", src_rq)
    put(f"RqMOne{tag}Rt", m1p24[pol]["peak_Rt"], ".2f", src_rq)
for key, tag in (("coalesce/identical", "CoalId"), ("jitter+coalesce/jitter", "CoalJit"),
                 ("slot/jitter", "SlotJit"), ("slot-x17/jitter", "SlotXJit")):
    c = m1p24c[key]
    put(f"RqMOne{tag}Ratio", c["mean"], ".3f", src_rq)
    put(f"RqMOne{tag}Lo", c["lo"], ".3f", src_rq)
    put(f"RqMOne{tag}Hi", c["hi"], ".3f", src_rq)
    put(f"RqMOne{tag}Red", c["reduction_pct"], ".1f", src_rq)

_p8_nocoal_runs = sum(m1p8[p]["n_runs"] for p in ("identical", "jitter", "slot", "slot-x17"))
_p8_nocoal_over = sum(m1p8[p]["n_runs"] - m1p8[p]["n_valid"] for p in ("identical", "jitter", "slot", "slot-x17"))
put("RqMOnePoolEightNoCoalTotal", _p8_nocoal_runs, "d", src_rq)
put("RqMOnePoolEightNoCoalOver", _p8_nocoal_over, "d", src_rq)
put("RqMOnePoolEightCoalLagMax", max(m1p8["coalesce"]["max_lag_p99"], m1p8["jitter+coalesce"]["max_lag_p99"]), ".1f", src_rq)
put("RqMOnePoolEightOverLagMaxS", max(m1p8[p]["max_lag_p99"] for p in ("identical", "jitter", "slot", "slot-x17")) / 1000.0, ".1f", src_rq)

for pol, tag in (("fail_fast", "FF"), ("immediate", "Imm"), ("fixed", "Fix"), ("exponential_jitter", "Jit"),
                 ("retry_budget", "Bud"), ("load_shedding", "Shed"), ("bullwhip_guard", "Guard")):
    r = m2per[pol]
    put(f"RqMTwo{tag}Mean", r["mean_L1"], ".2f", src_rq)
    put(f"RqMTwo{tag}Var", r["var_L1"]["mean"], ".1f", src_rq)
    put(f"RqMTwo{tag}Succ", r["success_rate_pct"]["mean"], ".1f", src_rq)
    put(f"RqMTwo{tag}SuccLo", r["success_rate_pct"]["min"], ".1f", src_rq)
    put(f"RqMTwo{tag}SuccHi", r["success_rate_pct"]["max"], ".1f", src_rq)
    put(f"RqMTwo{tag}Wasted", r["wasted_work_mean"], ",.0f", src_rq)
    put(f"RqMTwo{tag}Lag", r["max_lag_p99"], ".1f", src_rq)
    put(f"RqMTwo{tag}Valid", r["n_valid_open_loop"], "d", src_rq)

# ------------------------------------------------------------------ IMDb and TPC-C benchmarks (testbed/tb_benchmarks.py)
bench = load(R3 / "realstack_bench" / "bench_results.json")
src_b = "results_v3/realstack_bench/bench_results.json"
for bname, btag in (("imdb", "Imdb"), ("tpcc", "Tpcc")):
    bm1c = bench[bname]["m1"]["contrasts"]
    bm1p = bench[bname]["m1"]["policies"]
    for ckey, ctag in (("coalesce/identical", "CoalId"), ("jitter+coalesce/jitter", "CoalJit"),
                       ("slot/jitter", "SlotJit"), ("slot-x17/jitter", "SlotXJit")):
        c = bm1c[ckey]
        put(f"{btag}MOne{ctag}Ratio", c["mean"], ".3f", src_b)
        put(f"{btag}MOne{ctag}Lo", c["lo"], ".3f", src_b)
        put(f"{btag}MOne{ctag}Hi", c["hi"], ".3f", src_b)
        put(f"{btag}MOne{ctag}Red", c["reduction_pct"], ".1f", src_b)
    put(f"{btag}MOneJitCoalN", bm1c["jitter+coalesce/jitter"]["n"], "d", src_b)
    put(f"{btag}MOneCoalVar", bm1p["coalesce"]["var_L2"]["mean"], ".2f", src_b)
    put(f"{btag}MOneIdentVar", bm1p["identical"]["var_L2"]["mean"], ".2f", src_b)

    bm2 = bench[bname]["m2"]["policies"]
    for pol, ptag in (("fail_fast", "FF"), ("immediate", "Imm"), ("fixed", "Fix"), ("exponential_jitter", "Jit"),
                      ("retry_budget", "Bud"), ("load_shedding", "Shed"), ("bullwhip_guard", "Guard")):
        r = bm2[pol]
        put(f"{btag}MTwo{ptag}Succ", r["success_rate_pct"]["mean"], ".1f", src_b)
        put(f"{btag}MTwo{ptag}SuccLo", r["success_rate_pct"]["min"], ".1f", src_b)
        put(f"{btag}MTwo{ptag}SuccHi", r["success_rate_pct"]["max"], ".1f", src_b)
        put(f"{btag}MTwo{ptag}Wasted", r["wasted_work_mean"], ",.0f", src_b)
        put(f"{btag}MTwo{ptag}Var", r["var_L1"]["mean"], ".1f", src_b)
        put(f"{btag}MTwo{ptag}Valid", r["n_valid_open_loop"], "d", src_b)
        put(f"{btag}MTwo{ptag}Lag", r["max_lag_p99"], ".1f", src_b)


# ------------------------------------------------------------------ generated tables (docs/paper/generated/*.tex)
GEN = ROOT / "docs" / "paper" / "generated"
GEN.mkdir(parents=True, exist_ok=True)
POL_TEX = {"fail_fast": "\\texttt{fail\\_fast}", "immediate": "\\texttt{immediate}", "fixed": "\\texttt{fixed}",
           "exponential_jitter": "\\texttt{exp\\_jitter}", "retry_budget": "\\texttt{retry\\_budget}",
           "load_shedding": "\\texttt{load\\_shedding}", "codel": "CoDel-inspired", "dagor": "DAGOR-inspired",
           "breakwater": "Breakwater-inspired", "bullwhip_guard": "\\textsc{BullwhipGuard}"}


def write_gen(name, rows):
    (GEN / name).write_text("% AUTO-GENERATED by experiments/paper_numbers.py -- do not edit by hand.\n" + "\n".join(rows) + "\n", encoding="utf-8")


# Table: M1 real stack (valid cells), every stage
stage_label = {"B": "B: 400 req/s, Zipf 1.5, pool 24", "D": "D: as B + flush every 40 s",
               "C": "C: 400 req/s, random/periodic arrivals", "A": "A: 150 req/s, Zipf 1.0, pool 8"}
POL_RS = {"coalesce": "identical+coalesce", "coalesce_random": "identical+coalesce random", "coalesce_periodic": "identical+coalesce periodic",
          "staggered": "staggered$^{\\ast}$", "slot": "slot (rank RR)"}


def _sessions_differ(a, b):
    ta, tb = a.get("t_start"), b.get("t_start")
    return ta is None or tb is None or abs(float(ta) - float(tb)) > 6 * 3600.0


rows = []
for stage in ("B", "D", "C", "A"):
    st = rs[stage]
    first = True
    for pol in sorted(st):
        sums = st[pol]
        ref = ("jitter_random" if pol.endswith("_random") else "jitter_periodic") if stage == "C" else "jitter"
        js = st.get(ref, [])
        jb = {s["seed"]: s for s in js}
        pairs = [(s, jb[s["seed"]]) for s in sums if s["seed"] in jb]
        ratios = [s["var_L2_per_tick"] / j["var_L2_per_tick"] for s, j in pairs]
        mark = "$^{\\dagger}$" if any(_sessions_differ(s, j) for s, j in pairs) else ""
        vr = (f"{np.mean(ratios):.2f} ({min(ratios):.2f}--{max(ratios):.2f})" if len(ratios) > 1 else f"{np.mean(ratios):.2f}") + mark
        lift = "1.00"
        if pol != ref and pairs:
            # per seed, at the window where that seed's jitter R~ peaks (review C-12)
            lifts = []
            for s, j in pairs:
                jpk = max(j["cache_pair"], key=lambda r: r["Rt"])["delta"]
                jr = next(r for r in j["cache_pair"] if r["delta"] == jpk)
                pr = next(r for r in s["cache_pair"] if r["delta"] == jpk)
                lifts.append(pr["Rt"] / jr["Rt"])
            lift = f"{np.mean(lifts):.2f} ({min(lifts):.2f}--{max(lifts):.2f})" if len(lifts) > 1 else f"{lifts[0]:.2f}"
        g = np.mean([s["G"] for s in sums])
        var = np.mean([s["var_L2_per_tick"] for s in sums])
        label = f"{stage_label[stage]} ($\\rho={macros['RSrho' + stage]}$)" if first else ""
        first = False
        name = POL_RS.get(pol, pol.replace("_", " "))
        rows.append(f"{label} & {name} & {len(sums)} & {g:.3f} & {var:.2f} & {vr} & {lift} & {int(max(s['max_L2_burst'] for s in sums))} \\\\")
    rows.append("\\midrule")
rows[-1] = "\\bottomrule"
write_gen("tab_m1_realstack.tex", rows)

# Table: excluded real-stack runs, reported as outcomes (review C-11, P1.7)
rows = []
for e in rs["_excluded"]:
    stage, cell = e["cell"].split("/")
    pol, _, seed = cell.rpartition("_s")
    pol = pol.replace("_stable", "")
    lag = e["lag_ms"]["p99"]
    lag_s = f"{lag:.0f}~ms" if lag < 1000 else f"{lag / 1000:.1f}~s"
    rows.append(f"{stage} & {pol} & {seed} & {lag_s} & {int(e['backend_lost'])} & {e['backend_per_s']:.1f} & {int(e['lookups_in_window']):,} \\\\")
write_gen("tab_excluded.tex", rows)

# Table: factorial sweep summary, by fetch latency
rows = []
FAC_NAME = {"identical": "identical TTL", "jitter2": "jitter $J = 2$", "jitter8": "jitter $J = 8$", "rank_rr": "rank RR ($k \\bmod R$)",
            "coprime17": "$17k \\bmod R$", "golden": "golden ratio", "random_once": "random once"}
for name, label in FAC_NAME.items():
    cells = []
    for lf in ("1", "2", "4"):
        c = fac["counts_by_Lf"][lf][name]
        cells.append(f"{c['ratio_min']:.2f}--{c['ratio_max']:.2f} & {c['ci_below_1']}/{c['ci_above_1']}")
    a = fac["counts"][name]
    pk = f"{a['peak_backlog_ci_below_1']['0.95']}/{a['peak_backlog_ci_above_1']['0.95']}"
    p9 = f"{a['p99_backlog_ci_below_1']['0.95']}/{a['p99_backlog_ci_above_1']['0.95']}"
    rows.append(f"{label} & " + " & ".join(cells) + f" & {pk} & {p9} \\\\")
write_gen("tab_phase_factorial.tex", rows)

# Table: skew sweep
rows = []
for c in sk["summary"]:
    sj, ij = c["staggered_over_jitter"], c["identical_over_jitter"]
    rows.append(f"{c['N']} & {c['s']:.1f} & {c['var_jitter']:.1f} & {c['var_staggered']:.1f} & {sj['mean']:.2f} [{sj['lo']:.2f}, {sj['hi']:.2f}] & "
                f"{ij['mean']:.2f} [{ij['lo']:.2f}, {ij['hi']:.2f}] & {c['backlog_jitter']:.0f} / {c['backlog_staggered']:.0f} \\\\")
write_gen("tab_skew.tex", rows)

# Table: metastability
rows = []
for pol in ("fail_fast", "load_shedding", "immediate", "fixed", "exponential_jitter", "retry_budget", "bullwhip_guard", "codel", "dagor", "breakwater"):
    cells = []
    for d in (50, 200):
        s = ms[f"{d}|{pol}"]
        rt = f"{s['recovery_ticks_median']:.0f}" if s["recovery_ticks_median"] is not None else "--"
        cells.append(f"{s['goodput_during']:.2f} & {s['goodput_post_500']:.2f} & {s['recovered']}/{s['n']} & {rt}")
    rows.append(f"{POL_TEX[pol]} & " + " & ".join(cells) + " \\\\")
write_gen("tab_metastability.tex", rows)

# Table: overload baselines, both regimes
rows = []
for pol in ("fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget", "load_shedding", "codel", "dagor", "breakwater", "bullwhip_guard"):
    cells = []
    for wl in ("stable", "periodic"):
        r = bl[wl][pol]
        cells.append(f"{r['var_L1_mean']:,.0f} & {r['mean_L3_mean']:.1f} & {r['backlog_mean']:,.0f} & {100 * r['success_rate_mean']:.1f}")
    rows.append(f"{POL_TEX[pol]} & " + " & ".join(cells) + " \\\\")
write_gen("tab_baselines.tex", rows)

# Table: M2 matrix, stable workload
rows = []
for pol in ("fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget"):
    cells = []
    for regime in ("normal", "threshold", "overload"):
        cells.append(f"{m2cell(regime, pol, 'stable', 'mean_gain'):.2f} & {100 * m2cell(regime, pol, 'stable', 'success_rate'):.1f}")
    rows.append(f"{POL_TEX[pol]} & " + " & ".join(cells) + " \\\\")
write_gen("tab_m2_matrix.tex", rows)


# ------------------------------------------------------------------ M1 real stack, second round (v2): analysis fixed in advance in
# testbed/PREREGISTRATION_runs_v2.md and run by testbed/aggregate_v2.py; run settings, clock offsets and the overload onset from
# testbed/v2_overload_onset.py (descriptive, not pre-specified: deviation D-3)
sys.path.insert(0, str(ROOT / "src"))
import ampmetric as am  # noqa: E402

v2 = load(R3 / "realstack_v2" / "realstack_v2_results.json")
v2on = {r["cell"]: r for r in load(R3 / "realstack_v2" / "overload_onset.json")["runs"]}
src = "results_v3/realstack_v2/realstack_v2_results.json"
src_meta = "results_v3/realstack_v2/overload_onset.json"           # run settings and clock offsets copied from meta.json
src_on = "results_v3/realstack_v2/overload_onset.json (descriptive, D-3)"
V2_POL_ORDER = ("identical", "jitter", "coalesce", "jitter+coalesce", "slot", "slot-x17")   # display order only
POL_V2 = {"coalesce": "identical+coalesce", "slot": "slot RR", "slot-x17": "slot $\\times$17"}


def v2_load(r, key):
    return v2on[r["cell"]]["settings"][key]


def v2_stage_label(st):
    s = next(o["settings"] for o in v2on.values() if o["stage"] == st)
    return f"{st}: pool {s['pool']}" + (f", flush {s['flush_every_s']:.0f}~s" if s["flush_every_s"] > 0 else "")


def v2_rho(rs_):
    """Mean pool utilisation by Little's law, rho = lambda G S / pool (same formula as the first round)."""
    r0 = rs_[0]
    return v2_load(r0, "lam") * float(np.mean([r["G"] for r in rs_])) * v2_load(r0, "db_sleep_s") / v2_load(r0, "pool")


def v2_backend_per_s(r):
    return r["backend_requests"] / (v2_load(r, "duration_s") - v2_load(r, "warm_s"))


def v2_peak_class(r):
    pk = max(r["cache_pair"], key=lambda row: row["Rt"])
    return am.classify(pk["Rt_lo"], pk["Rt_hi"], eps=0.05)


def v2_p(p):
    return "$<0.001$" if p < 0.001 else f"{p:.2f}"


v2runs = v2["runs"]
v2valid = [r for r in v2runs if not r["invalid_reasons"]]
v2inval = [r for r in v2runs if r["invalid_reasons"]]
v2cell = {}
for r in v2runs:
    v2cell.setdefault((r["stage"], r["policy_name"]), []).append(r)
put("VTwoRuns", len(v2runs), "d", src)
put("VTwoValid", len(v2valid), "d", src)
put("VTwoInvalid", len(v2inval), "d", src)
put("VTwoSeeds", len({r["seed"] for r in v2runs}), "d", src)
put("VTwoCells", len(v2cell), "d", src)
put("VTwoWorkers", v2_load(v2runs[0], "workers"), "d", src_meta)
put("VTwoDuration", v2_load(v2runs[0], "duration_s"), ".0f", src_meta)
put("VTwoTTL", v2on[v2runs[0]["cell"]]["ttl_s"], ".0f", src_meta)
for st in ("L", "H"):
    put(f"VTwoPool{st}", v2_load(v2cell[(st, "jitter")][0], "pool"), "d", src_meta)

# contrasts (the first six are the primary family P-1..P-6, in the order of the plan)
V2TAG = {("L", "jitter+coalesce", "jitter"): "CoalJitL", ("H", "jitter+coalesce", "jitter"): "CoalJitH",
         ("L", "coalesce", "identical"): "CoalIdL", ("H", "coalesce", "identical"): "CoalIdH",
         ("L", "slot-x17", "slot"): "XSlotL", ("F", "slot-x17", "slot"): "XSlotF",
         ("L", "identical", "jitter"): "IdJitL", ("H", "identical", "jitter"): "IdJitH", ("F", "identical", "jitter"): "IdJitF",
         ("L", "slot", "jitter"): "SlotJitL", ("L", "slot-x17", "jitter"): "XJitL",
         ("F", "slot", "jitter"): "SlotJitF", ("F", "slot-x17", "jitter"): "XJitF"}
V2_PRIMARY = ("CoalJitL", "CoalJitH", "CoalIdL", "CoalIdH", "XSlotL", "XSlotF")
V2_PREDICTION = {"CoalJitL": "lower", "CoalIdL": "lower", "XSlotL": "$\\le 1$", "CoalJitH": "none", "CoalIdH": "none", "XSlotF": "none"}
rows = []
for c, b, s in zip(v2["contrasts"], v2["burst_contrasts"], v2["contrasts_including_invalid"]):
    key = V2TAG[(c["stage"], c["num"], c["den"])]
    tag = "VTwo" + key
    put(tag + "N", c["n"], "d", src)
    if c["n"] >= 2:
        put(tag, c["ratio"], ".2f", src)
        put(tag + "Lo", c["lo"], ".2f", src)
        put(tag + "Hi", c["hi"], ".2f", src)
        put(tag + "SeedMin", min(c["per_seed"]), ".2f", src)
        put(tag + "SeedMax", max(c["per_seed"]), ".2f", src)
        put(tag + "Red", 100 * (1 - c["ratio"]), ".0f", src)
        put(tag + "Burst", b["ratio"], ".2f", src)
        put(tag + "BurstLo", b["lo"], ".2f", src)
        put(tag + "BurstHi", b["hi"], ".2f", src)
        if "p_holm" in c:
            put(tag + "Holm", v2_p(c["p_holm"]), "s", src)
    if s["n"] >= 2:
        put(tag + "Incl", s["ratio"], ".2f", src + " (including invalid runs)")
        put(tag + "InclLo", s["lo"], ".2f", src + " (including invalid runs)")
        put(tag + "InclHi", s["hi"], ".2f", src + " (including invalid runs)")
    label = f"P-{V2_PRIMARY.index(key) + 1}" if key in V2_PRIMARY else ""
    name = f"{POL_V2.get(c['num'], c['num'])} / {POL_V2.get(c['den'], c['den'])}"
    if c["n"] >= 2:
        cells = (f"{c['n']} & {c['ratio']:.2f} [{c['lo']:.2f}, {c['hi']:.2f}] & {min(c['per_seed']):.2f}--{max(c['per_seed']):.2f} & "
                 f"{c['decision']} & {v2_p(c['p_holm']) if 'p_holm' in c else '--'}")
    else:
        cells = f"{c['n']} & -- & -- & no valid pair & --"
    rows.append(f"{label} & {c['stage']} & {name} & {cells} & {V2_PREDICTION.get(key, '--')} \\\\")
    if key == V2_PRIMARY[-1]:
        rows.append("\\midrule")
write_gen("tab_v2_contrasts.tex", rows)
_xs = next(c for c in v2["contrasts"] if V2TAG[(c["stage"], c["num"], c["den"])] == "XSlotL")
_xs_seed = dict(zip(_xs["seeds"], _xs["per_seed"]))
# the P-5 pair that straddles the OS restart (deviation D-2): its two runs started more than an hour apart
_t0 = {(r["policy_name"], r["seed"]): r["t_start"] for r in v2runs if r["stage"] == "L"}
_split = [s for s in _xs["seeds"] if abs(_t0[("slot-x17", s)] - _t0[("slot", s)]) > 3600.0]
assert len(_split) == 1, _split
put("VTwoXSlotLRestartSeed", _split[0], "d", src + " (t_start)")
put("VTwoXSlotLRestart", _xs_seed[_split[0]], ".2f", src)
put("VTwoXSlotLOthersMin", min(v for k, v in _xs_seed.items() if k != _split[0]), ".2f", src)
put("VTwoXSlotLOthersMax", max(v for k, v in _xs_seed.items() if k != _split[0]), ".2f", src)

# per policy (valid runs), with the measured utilisation and the R~ decision at each run's own peak
rows = []
for st in ("L", "H", "F"):
    first = True
    for pol in (p for p in V2_POL_ORDER if (st, p) in v2cell):
        allr = v2cell[(st, pol)]
        rs_ = [r for r in allr if not r["invalid_reasons"]]
        label = v2_stage_label(st) if first else ""
        first = False
        name = POL_V2.get(pol, pol)
        if not rs_:
            rows.append(f"{label} & {name} & 0/{len(allr)} & \\multicolumn{{7}}{{c}}{{all runs invalid (Table~\\ref{{tab:v2_excluded}})}} \\\\")
            continue
        curve = [float(np.mean([row["Rt"] for r in rs_ for row in r["cache_pair"] if row["delta"] == d])) for d in (1, 2, 4, 8, 16)]
        kpk = int(np.argmax(curve))
        cls = [v2_peak_class(r) for r in rs_]
        dec = ", ".join(f"{k} {cls.count(k)}" for k in ("amplifies", "indeterminate", "smooths") if cls.count(k))
        pw = [r["pooler"] for r in rs_]
        rows.append(f"{label} & {name} & {len(rs_)}/{len(allr)} & {np.mean([r['G'] for r in rs_]):.3f} & {v2_rho(rs_):.2f} & "
                    f"{np.mean([r['var_L2_per_tick'] for r in rs_]):.2f} & {int(max(r['max_L2_burst'] for r in rs_))} & "
                    f"{curve[0]:.2f} / {curve[kpk]:.2f} ({(1, 2, 4, 8, 16)[kpk]}) & {dec} & "
                    f"{np.mean([p['cl_waiting_p99'] for p in pw]):.1f} / {max(p['cl_waiting_max'] for p in pw)} \\\\")
    rows.append("\\midrule")
rows[-1] = "\\bottomrule"
write_gen("tab_v2_policies.tex", rows)
_rhoL = [v2_rho([r for r in v2cell[("L", p)] if not r["invalid_reasons"]]) for p in V2_POL_ORDER if ("L", p) in v2cell]
put("VTwoRhoLMin", min(_rhoL), ".2f", src + " + " + src_meta)
put("VTwoRhoLMax", max(_rhoL), ".2f", src + " + " + src_meta)
_hcoal = [r for r in v2valid if r["stage"] == "H" and "coalesce" in r["policy_name"]]
put("VTwoRhoHCoal", v2_rho(_hcoal), ".2f", src + " + " + src_meta)
put("VTwoHCoalN", len(_hcoal), "d", src)
# utilisation the policies without coalescing would have at pool 5 with the G they had at pool 24 (descriptive, D-3)
_lnc = [r for r in v2valid if r["stage"] == "L" and r["policy_name"] in ("identical", "jitter")]
put("VTwoRhoHFromL", v2_load(_lnc[0], "lam") * float(np.mean([r["G"] for r in _lnc])) * v2_load(_lnc[0], "db_sleep_s")
    / v2_load(v2cell[("H", "jitter")][0], "pool"), ".2f", src + " + " + src_meta + " (descriptive, D-3)")
put("VTwoGLNoCoal", float(np.mean([r["G"] for r in _lnc])), ".3f", src)
put("VTwoGHCoal", float(np.mean([r["G"] for r in _hcoal])), ".3f", src)
_nc = [r for r in v2valid if "coalesce" not in r["policy_name"]]
_co = [r for r in v2valid if "coalesce" in r["policy_name"]]
put("VTwoNoCoalRuns", len(_nc), "d", src)
put("VTwoNoCoalAmp", sum(v2_peak_class(r) == "amplifies" for r in _nc), "d", src)
put("VTwoCoalRuns", len(_co), "d", src)
put("VTwoCoalIndet", sum(v2_peak_class(r) == "indeterminate" for r in _co), "d", src)
# range of the seed-averaged R~ curves (windows 1-16) of the coalescing policies, as plotted
_co_rt = [float(np.mean([row["Rt"] for r in rs_ for row in r["cache_pair"] if row["delta"] == d]))
          for (st, pol), allr in v2cell.items() if "coalesce" in pol
          for rs_ in [[r for r in allr if not r["invalid_reasons"]]] if rs_ for d in (1, 2, 4, 8, 16)]
put("VTwoCoalRtMin", min(_co_rt), ".2f", src)
put("VTwoCoalRtMax", max(_co_rt), ".2f", src)
_nc_rt1 = [float(np.mean([row["Rt"] for r in rs_ for row in r["cache_pair"] if row["delta"] == 1]))
           for (st, pol), allr in v2cell.items() if "coalesce" not in pol
           for rs_ in [[r for r in allr if not r["invalid_reasons"]]] if rs_]
put("VTwoNoCoalRtOneMin", min(_nc_rt1), ".2f", src)
put("VTwoNoCoalRtOneMax", max(_nc_rt1), ".2f", src)

# excluded runs, reported as outcomes (per stage and policy, range over seeds)
rows = []
for (st, pol), allr in sorted(v2cell.items(), key=lambda kv: (kv[0][0], V2_POL_ORDER.index(kv[0][1]))):
    bad = [r for r in allr if r["invalid_reasons"]]
    if not bad:
        continue
    kinds = sorted({"dispatch lag" if "dispatch lag" in x else "lost requests" if "lost" in x else "pool" if "PgBouncer pool" in x
                    else "schedule" for r in bad for x in r["invalid_reasons"]})

    def rng(vals, f):
        return f"{format(min(vals), f)}--{format(max(vals), f)}" if format(min(vals), f) != format(max(vals), f) else format(min(vals), f)
    rows.append(f"{st} & {POL_V2.get(pol, pol)} & {len(bad)}/{len(allr)} & {rng([r['n_requests'] for r in bad], ',d')} & "
                f"{rng([int(r['lookups']) for r in bad], ',d')} & {rng([v2_backend_per_s(r) for r in bad], '.1f')} & "
                f"{rng([r['G'] for r in bad], '.2f')} & {rng([r['lag_ms']['p99'] / 1000 for r in bad], '.0f')}~s & "
                f"{max(r['pooler']['cl_waiting_max'] for r in bad)} & {rng([v2on[r['cell']]['run_length_s'] for r in bad], '.0f')}~s & "
                f"{', '.join(kinds)} \\\\")
write_gen("tab_v2_excluded.tex", rows)

# Real-SQL M1 table (pool = 24 paired matrix + pool = 8 overload check)
RQ_M1_NAMES = {
    "identical": "identical",
    "jitter": "jitter",
    "coalesce": "identical+coalesce",
    "jitter+coalesce": "jitter+coalesce",
    "slot": "slot RR",
    "slot-x17": "slot $\\times$17",
}
rows_rq1 = []
for pol in ("identical", "jitter", "coalesce", "jitter+coalesce", "slot", "slot-x17"):
    r24 = m1p24[pol]
    v = r24["var_L2"]
    r8 = m1p8[pol]
    if pol == "jitter":
        rat = "1.00"
    elif pol == "identical":
        c = m1p24c["jitter/identical"]
        rat = f"base ({1.0/c['mean']:.2f}$\\times$)"
    else:
        key = "coalesce/identical" if pol == "coalesce" else f"{pol}/jitter"
        c = m1p24c[key]
        tag_vs = " vs.\\ ident." if pol == "coalesce" else ""
        rat = f"{c['mean']:.2f} [{c['lo']:.2f}, {c['hi']:.2f}]{tag_vs}"
    lag8 = f"{r8['max_lag_p99']:.1f}~ms" if r8["max_lag_p99"] < 1000 else f"{r8['max_lag_p99']/1000:.1f}~s"
    rows_rq1.append(
        f"{RQ_M1_NAMES[pol]} & {r24['n_valid']}/{r24['n_runs']} & {r24['mean_L2']:.2f} & "
        f"{v['mean']:.2f} [{v['lo']:.2f}, {v['hi']:.2f}] & {rat} & {r24['peak_Rt']:.2f} & "
        f"{r8['n_valid']}/{r8['n_runs']} ({lag8}) \\\\"
    )
write_gen("tab_rq_m1.tex", rows_rq1)

# Real-SQL M2 table (periodic overload on live PostgreSQL 18.6 + PgBouncer, pool = 2)
rows_rq2 = []
for pol in ("fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget", "load_shedding", "bullwhip_guard"):
    r = m2per[pol]
    s = r["success_rate_pct"]
    lag_str = f"{r['max_lag_p99']:.1f}~ms" if r["max_lag_p99"] < 1000 else f"{r['max_lag_p99']/1000:.1f}~s"
    rows_rq2.append(
        f"{POL_TEX[pol]} & {r['n_valid_open_loop']}/{r['n_runs']} & {lag_str} & {r['mean_L1']:.2f} & "
        f"{r['var_L1']['mean']:.1f} & {s['mean']:.1f} ({s['min']:.1f}--{s['max']:.1f}) & {r['wasted_work_mean']:,.0f} \\\\"
    )
write_gen("tab_rq_m2.tex", rows_rq2)

# Cross-benchmark M1 summary table: Real IMDb (5-table cast join) vs TPC-C (stock/order-line join) at pool = 24
rows_bm1 = []
for bname, blabel in (("imdb", "IMDb (5-table join)"), ("tpcc", "TPC-C (stock join)")):
    bc = bench[bname]["m1"]["contrasts"]
    ci = bc["coalesce/identical"]
    cj = bc["jitter+coalesce/jitter"]
    sl = bc["slot/jitter"]
    sx = bc["slot-x17/jitter"]
    rows_bm1.append(
        f"{blabel} & {ci['mean']:.3f} [{ci['lo']:.3f}, {ci['hi']:.3f}] ({ci['reduction_pct']:.1f}\\%) & "
        f"{cj['mean']:.3f} [{cj['lo']:.3f}, {cj['hi']:.3f}] ({cj['reduction_pct']:.1f}\\%, $n={cj['n']}$) & "
        f"{sl['mean']:.3f} & {sx['mean']:.3f} \\\\"
    )
write_gen("tab_bench_m1.tex", rows_bm1)

# Cross-benchmark M2 summary table: IMDb (read heavy-tail) vs TPC-C (OLTP R/W row locks)
rows_bm2 = []
for pol in ("fail_fast", "immediate", "fixed", "exponential_jitter", "retry_budget", "load_shedding", "bullwhip_guard"):
    ri = bench["imdb"]["m2"]["policies"][pol]
    rt_ = bench["tpcc"]["m2"]["policies"][pol]
    si = ri["success_rate_pct"]
    st = rt_["success_rate_pct"]
    rows_bm2.append(
        f"{POL_TEX[pol]} & {ri['n_valid_open_loop']}/5 & {si['mean']:.1f} ({si['min']:.1f}--{si['max']:.1f}) & "
        f"{ri['wasted_work_mean']:,.0f} & {rt_['n_valid_open_loop']}/5 & {st['mean']:.1f} ({st['min']:.1f}--{st['max']:.1f}) & "
        f"{rt_['wasted_work_mean']:,.0f} \\\\"
    )
write_gen("tab_bench_m2.tex", rows_bm2)
_hinv = [r for r in v2inval if r["stage"] == "H"]
put("VTwoHInvN", len(_hinv), "d", src)
put("VTwoHInvLagMinS", min(r["lag_ms"]["p99"] for r in _hinv) / 1000, ".0f", src)
put("VTwoHInvLagMaxS", max(r["lag_ms"]["p99"] for r in _hinv) / 1000, ".0f", src)
put("VTwoHInvBackendPerS", float(np.mean([v2_backend_per_s(r) for r in _hinv])), ".1f", src + " + " + src_meta)
put("VTwoHCapacity", v2_load(_hinv[0], "pool") / v2_load(_hinv[0], "db_sleep_s"), ".0f", src_meta)
put("VTwoHInvMeanTick", float(np.mean([r["mean_L2_per_tick"] for r in _hinv])), ".2f", src)
put("VTwoHInvVarMin", min(r["var_L2_per_tick"] for r in _hinv), ".2f", src)
put("VTwoHInvVarMax", max(r["var_L2_per_tick"] for r in _hinv), ".2f", src)
put("VTwoHInvGMin", min(r["G"] for r in _hinv), ".2f", src)
put("VTwoHInvGMax", max(r["G"] for r in _hinv), ".2f", src)
put("VTwoHInvLookupsMin", min(r["lookups"] for r in _hinv), ",.0f", src)
put("VTwoHInvLookupsMax", max(r["lookups"] for r in _hinv), ",.0f", src)
put("VTwoHCoalLookupsMin", min(r["lookups"] for r in _hcoal), ",.0f", src)
put("VTwoHCoalLookupsMax", max(r["lookups"] for r in _hcoal), ",.0f", src)
put("VTwoHInvWaitMax", max(r["pooler"]["cl_waiting_max"] for r in _hinv), "d", src)
put("VTwoHCoalWaitWinMax", max(r["pooler"]["cl_waiting_max"] for r in _hcoal), "d", src)
_on_inv = [v2on[r["cell"]] for r in _hinv]
_on_coal = [v2on[r["cell"]] for r in _hcoal]
put("VTwoHInvOnsetFiftyMin", min(o["first_waiting_ge_50_s"] for o in _on_inv), ".1f", src_on)
put("VTwoHInvOnsetFiftyMax", max(o["first_waiting_ge_50_s"] for o in _on_inv), ".1f", src_on)
put("VTwoHInvWaitMedian", float(np.median([o["waiting_median_after_20s"] for o in _on_inv])), ".0f", src_on)
put("VTwoHInvRunLenMin", min(o["run_length_s"] for o in _on_inv), ".0f", src_on)
put("VTwoHInvRunLenMax", max(o["run_length_s"] for o in _on_inv), ".0f", src_on)
_ten = [o["first_waiting_ge_10_s"] for o in _on_inv + _on_coal if o["first_waiting_ge_10_s"] is not None]
put("VTwoHOnsetTenMin", min(_ten), ".1f", src_on)
put("VTwoHOnsetTenMax", max(_ten), ".1f", src_on)
put("VTwoHCoalOnsetTenN", sum(o["first_waiting_ge_10_s"] is not None for o in _on_coal), "d", src_on)
put("VTwoHCoalPeakWait", max(o["waiting_max"] for o in _on_coal), "d", src_on)
put("VTwoHCoalOnsetFiftyN", sum(o["first_waiting_ge_50_s"] is not None for o in _on_coal), "d", src_on)

# checks
_offs = [o for r in v2runs for o in v2on[r["cell"]]["clock_offset_ms"] if o is not None]
put("VTwoClockOffMin", min(_offs), ".2f", src_meta)
put("VTwoClockOffMax", max(_offs), ".2f", src_meta)
put("VTwoPoolOK", sum(not any("PgBouncer pool" in x for x in r["invalid_reasons"]) for r in v2runs), "d", src)
_sched = {}
for r in v2runs:
    _sched.setdefault(r["seed"], set()).add(r["schedule_sha256"])
put("VTwoSchedOK", sum(len(v) == 1 for v in _sched.values()), "d", src)
put("VTwoValidLagMaxMs", max(r["lag_ms"]["p99"] for r in v2valid), ".1f", src)
put("VTwoFanoMin", min(r["fano_L1_delivered"] for r in v2valid), ".2f", src)
put("VTwoFanoMax", max(r["fano_L1_delivered"] for r in v2valid), ".2f", src)
put("VTwoLostMax", max(abs(r["L2_vs_L3_total_gap"]) for r in v2valid), ".0f", src)


def tex_name(n: str) -> str:
    # LaTeX macro names may contain letters only
    digits = {"0": "Zero", "1": "One", "2": "Two", "3": "Three", "4": "Four", "5": "Five", "6": "Six", "7": "Seven", "8": "Eight", "9": "Nine"}
    return "".join(digits.get(ch, ch) for ch in n)


lines = ["% AUTO-GENERATED by experiments/paper_numbers.py -- do not edit by hand.",
         "% Each macro: value, then the result file it was computed from."]
for k in sorted(macros):
    val_ = str(macros[k]).replace("%", "\\%")
    lines.append(f"\\newcommand{{\\{tex_name(k)}}}{{{val_}}} % {sources[k]}")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"wrote {len(macros)} macros to {OUT}")
