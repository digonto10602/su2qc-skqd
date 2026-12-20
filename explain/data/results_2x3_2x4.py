"""Collect every number shown on explain/results_2x3_2x4.html and inject it into the page.

Every number on the page comes from a JSON file in the repository, read here and recorded with its path (nothing is
typed into the HTML).  Run from the repository root:

    python explain/data/results_2x3_2x4.py

Writes explain/data/results_2x3_2x4.json (key "shots" = compact copy of explain/data/skqd_shots.json for the page animations) and replaces the <script id="res-data"> block of explain/results_2x3_2x4.html.

Inputs (all read-only):
  2x3 tests   noisy_encodings_skqd_v1/results/f/*.json            (workstream F, report 009; physics_E.json = newest noisy samples)
  2x4 tests   noisy_encodings_skqd_v1/results/f2x4/*.json         (explain/data/f2x4_tests.py; F's code imported, same definitions)
  A1 rare     explain/data/rare_states.json                       (explain/data/rare_states.py; run it first)
  A1 ends     explain/data/rare_ends.json                         (explain/data/rare_ends.py; run it after rare_states.py)
  SKQD cells  explain/data/skqd_shots.json, noisy_encodings_skqd_v1/results/f2x4/other_encodings.json, explain/data/skqd_costs.json
  hardware    validation/K0_2x3_2x4.json, validation/K1_2x3_fpilot.json, <family>/hardware/quantinuum_sc_20261028/*/summary.json
  VQE         noisy_encodings_skqd_v1/results/h/{compare/vqe_vs_skqd.json, noiseless/summary.json, tester/h9.json, ...}
The 2x4 numbers are produced by f2x4_tests.py (run it first; see its docstring).  This script re-reads every value it
shows, checks the acceptance conditions (2x3 against skqd_shots.json and the VQE comparison file, 2x4 against
skqd_shots.json, to 1e-9) and writes the result of every check into the JSON.
"""
import datetime
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PAGE = os.path.join(ROOT, "explain", "results_2x3_2x4.html")
OUT = os.path.join(HERE, "results_2x3_2x4.json")
S = "noisy_encodings_skqd_v1/"
F = S + "results/f/"
F4 = S + "results/f2x4/"
H = S + "results/h/"

_cache = {}
TRACE = []


def J(rel):
    if rel not in _cache:
        with open(os.path.join(ROOT, rel)) as fh:
            _cache[rel] = json.load(fh)
    return _cache[rel]


def g(rel, *path):
    o = J(rel)
    for p in path:
        o = o[p]
    if isinstance(o, (int, float, str, bool)) or o is None:
        TRACE.append((rel, path, o))
    return o


def has(rel):
    return os.path.exists(os.path.join(ROOT, rel))


# ------------------------------------------------------------------------------------------------ formatting
def E(x, d=2):
    m, e = f"{x:.{d}e}".split("e")
    return f"{m}e{int(e)}"


def Fx(x, d=3):
    return f"{x:.{d}f}"


DISP = {"noiseless": "noiseless", "quantinuum_h2_2": "H2-2", "quantinuum_helios_1": "Helios-1"}
NAMES = ("noiseless", "quantinuum_h2_2", "quantinuum_helios_1")
SECS = ("B=0", "B=1")
LATS = ("2x3", "2x4")
FAM = {"dupflux_classA": "duplicated flux, class A", "dupflux_classB": "duplicated flux, class B",
       "spinnet_m7": "spin network m7", "lsh_m7": "LSH m7", "twelve_m7": "twelve m7"}


def col(h, f="s", tip=None):
    d = {"h": h, "f": f}
    if tip:
        d["tip"] = tip
    return d


def cell(v, f=None, sub=None, cls=None):
    d = {"v": v}
    if f:
        d["f"] = f
    if sub:
        d["sub"] = sub
    if cls:
        d["cls"] = cls
    return d


def table(cols, rows, cap=None, src=None, note=None, id=None):
    return {"t": "table", "cols": cols, "rows": rows, "cap": cap, "src": src or [], "note": note, "id": id}


def p(html):
    return {"t": "p", "html": html}


def note(html, kind="note"):
    return {"t": "note", "html": html, "kind": kind}


def h3(text):
    return {"t": "h3", "text": text}


def test(tid, title, asks, status, blocks, notdone=None):
    return {"t": "test", "id": tid, "title": title, "asks": asks, "status": status, "blocks": blocks,
            "notdone": notdone or {}}


def ms(st, d=2, sdd=1):
    """'mean +- sd' string from a stats dict."""
    return f"{E(st['mean'], d)} ± {E(st['sd'], sdd)}"


def rng_(lst, f="e3"):
    return {"rng": lst, "f": f}


def circuits_hint(sec):
    return sec


# ------------------------------------------------------------------------------------------------ sources
P23 = F + "physics_E.json"
P23_OLD = F + "physics.json"
P24 = F4 + "physics_2x4.json"
PH = {"2x3": P23, "2x4": P24}


def ph(lat, name, sec):
    return J(PH[lat])["datasets"][f"{name}|{sec}"]


# ------------------------------------------------------------------------------------------------ A1: one rare state
# explain/data/rare_states.json is written by explain/data/rare_states.py (run it first).  The page shows the states that
# were re-diagonalized directly (every singleton, a sample of counts 2..5, the 10 most frequent).  Display copy: floats
# rounded to RARE_DIGITS significant digits (full values in the JSON).  RARE_FLOOR is a drawing parameter only: a shift
# dE below it (including exact zeros) is drawn on the bottom line of the log axis.
RARE = "explain/data/rare_states.json"
RARE_DIGITS = 6
RARE_FLOOR = 1e-14


RARE_ROLE = {"singleton": "s", "count 2 sample": "2", "count 3 sample": "3", "count 4 sample": "4", "count 5 sample": "5",
             "top-10 frequent": "t"}   # compact role codes for the page; the label "2j=.. n=.. iota=.." becomes "..|..|.."


def _r6(x):
    return None if x is None else float(f"{x:.{RARE_DIGITS}g}")


def rare_key(lat, name, sec):
    return f"{lat}|{name}|{sec}"


def rare_page():
    """Per dataset: the scalars the widget prints (traced) and the plotted states (copied, rounded for display)."""
    out = {"source": RARE, "floor": RARE_FLOOR, "digits": RARE_DIGITS, "datasets": {},
           "sample_per_count": g(RARE, "params", "SAMPLE_PER_COUNT"), "sample_counts": J(RARE)["params"]["SAMPLE_COUNTS"],
           "top_n": g(RARE, "params", "TOP_N")}
    for lat in LATS:
        for name in NAMES:
            for sec in SECS:
                k = rare_key(lat, name, sec)
                d = J(RARE)["datasets"][k]
                st = d["states"]
                sel = [i for i, r in enumerate(st["direct_role"]) if r is not None]
                pt = ph(lat, name, sec)
                TRACE.append((PH[lat], ("datasets", f"{name}|{sec}", "point", "E_R_minus_E0"), pt["point"]["E_R_minus_E0"]))
                out["datasets"][k] = {
                    "lat": lat, "name": name, "sec": sec,
                    "E_R_minus_E0": pt["point"]["E_R_minus_E0"],
                    "ci95": [g(PH[lat], "datasets", f"{name}|{sec}", "bootstrap", "stats", "E_R_minus_E0", "ci95", 0),
                             g(PH[lat], "datasets", f"{name}|{sec}", "bootstrap", "stats", "E_R_minus_E0", "ci95", 1)],
                    "boot_mean": g(PH[lat], "datasets", f"{name}|{sec}", "bootstrap", "stats", "E_R_minus_E0", "mean"),
                    "B": g(PH[lat], "datasets", f"{name}|{sec}", "bootstrap", "B"),
                    "no_single": g(RARE, "datasets", k, "summary", "E_R_minus_E0_no_singletons"),
                    "n_single": g(RARE, "datasets", k, "summary", "n_singletons"),
                    "n_nonref": g(RARE, "datasets", k, "summary", "n_nonref"),
                    "n_refs": g(RARE, "datasets", k, "summary", "n_references"),
                    "size": g(RARE, "datasets", k, "summary", "n_states_S"),
                    "sum_single": g(RARE, "datasets", k, "summary", "sum_dE_singletons"),
                    "rep_missed_single": g(RARE, "datasets", k, "summary", "replica_mean_singletons_missed"),
                    "rep_add": g(RARE, "datasets", k, "summary", "replica_mean_additive_shift"),
                    "solver": g(RARE, "datasets", k, "direct_solver"),
                    "n_circ": len(d["circuits"]),
                    "pts": {"i": [st["index"][i] for i in sel],
                            "lab": [re.sub(r"(2j|n|iota)=", "", st["label"][i]).replace(" ", "|") for i in sel],
                            "n": [st["count"][i] for i in sel], "nc": [st["n_circuits"][i] for i in sel],
                            "we": [_r6(st["w_exact"][i]) for i in sel], "wr": [_r6(st["w_ritz"][i]) for i in sel],
                            "dE": [_r6(st["dE"][i]) for i in sel], "dEd": [_r6(st["dE_direct"][i]) for i in sel],
                            "pm": [_r6(st["P_miss"][i]) for i in sel], "mf": [_r6(st["miss_freq"][i]) for i in sel],
                            "role": [RARE_ROLE[st["direct_role"][i]] for i in sel]}}
    return out


RARE_ENDS = "explain/data/rare_ends.json"
_RE_PAGE = None          # rare_ends_page() result, built once (main and checks share it; TRACE gets each value once)


def rare_ends_page():
    """Per data set: which replicas make the two ends of the A1 range and which states they miss.

    Every value is read with g() (so it is traced and re-read by the checks); floats are then rounded to RARE_DIGITS
    significant digits for the page (display copy; full values in explain/data/rare_ends.json).  Integers are exact.
    """
    global _RE_PAGE
    if _RE_PAGE is not None:
        return _RE_PAGE
    RE = RARE_ENDS
    out = {"source": RE, "digits": RARE_DIGITS, "classes": [g(RE, "params", "CLASSES", i) for i in range(len(J(RE)["params"]["CLASSES"]))],
           "top_missed": g(RE, "params", "TOP_MISSED"), "top_k": g(RE, "params", "TOP_K"),
           "top_rare": g(RE, "params", "TOP_RARE"), "rare_max": g(RE, "params", "RARE_MAX"), "datasets": {}}
    for lat in LATS:
        for name in NAMES:
            for sec in SECS:
                k = rare_key(lat, name, sec)
                d = J(RE)["datasets"][k]
                q = lambda *pth: g(RE, "datasets", k, *pth)
                nb = q("B")
                reps = d["replicas"]
                R = {"E": [], "ts": [], "add": [], "tk": [], "nm": [], "cls": [], "top": [], "wr": [], "we": [], "ntr": [], "rank": []}
                used = set()
                for b in range(nb):
                    r = lambda *pth: q("replicas", b, *pth)
                    R["E"].append(_r6(r("E_R_minus_E0"))); R["ts"].append(_r6(r("true_shift")))
                    R["add"].append(_r6(r("additive"))); R["tk"].append(_r6(r("topk_additive")))
                    R["nm"].append(r("n_missed")); R["rank"].append(r("rank")); R["ntr"].append(r("n_top_rare_missed"))
                    R["wr"].append(_r6(r("sum_w_ritz_missed"))); R["we"].append(_r6(r("sum_w_exact_missed")))
                    R["cls"].append([r("by_class", j) for j in range(len(reps[b]["by_class"]))])
                    tp = [r("top", j) for j in range(len(reps[b]["top"]))]
                    R["top"].append(tp); used.update(tp)
                hi = [q("highlight", j) for j in range(len(d["highlight"]))]
                tke = {str(b): _r6(q("replicas", b, "topk_exact_shift")) for b in hi}
                used = sorted(used)
                st = lambda fld, i: g(RARE, "datasets", k, "states", fld, i)
                ST = {"pos": used, "i": [st("index", i) for i in used],
                      "lab": [re.sub(r"(2j|n|iota)=", "", st("label", i)).replace(" ", "|") for i in used],
                      "n": [st("count", i) for i in used], "nc": [st("n_circuits", i) for i in used],
                      "dE": [_r6(st("dE", i)) for i in used], "wr": [_r6(st("w_ritz", i)) for i in used],
                      "we": [_r6(st("w_exact", i)) for i in used], "pm": [_r6(st("P_miss", i)) for i in used]}
                ends = {}
                for e in ("lower", "upper"):
                    x = lambda *pth: q("ends", e, *pth)
                    ends[e] = {"q": x("q"), "h": x("virtual_index"), "ranks": [x("ranks", 0), x("ranks", 1)],
                               "reps": [x("replicas", 0), x("replicas", 1)], "w": x("weight_on_second"),
                               "nearest": x("nearest"), "value": x("value_np_percentile")}
                pt = ph(lat, name, sec)
                TRACE.append((PH[lat], ("datasets", f"{name}|{sec}", "point", "E_R_minus_E0"), pt["point"]["E_R_minus_E0"]))
                out["datasets"][k] = {
                    "lat": lat, "name": name, "sec": sec, "B": nb, "seed": q("seed"), "solver": q("solver"),
                    "E_pt": pt["point"]["E_R_minus_E0"],
                    "ci95": [g(PH[lat], "datasets", f"{name}|{sec}", "bootstrap", "stats", "E_R_minus_E0", "ci95", 0),
                             g(PH[lat], "datasets", f"{name}|{sec}", "bootstrap", "stats", "E_R_minus_E0", "ci95", 1)],
                    "boot_mean": g(PH[lat], "datasets", f"{name}|{sec}", "bootstrap", "stats", "E_R_minus_E0", "mean"),
                    "nos": q("E_R_minus_E0_no_singletons"), "nos_below": q("no_singletons_n_replicas_below"),
                    "n_single": g(RARE, "datasets", k, "summary", "n_singletons"),
                    "n_nonref": g(RARE, "datasets", k, "summary", "n_nonref"),
                    "ncls": [q("n_states_by_class", j) for j in range(len(d["n_states_by_class"]))],
                    "cls_frac": [_r6(q("class_stats", j, "mean_fraction_missed")) if d["class_stats"][j]["n_states"] else None
                                 for j in range(len(d["class_stats"]))],
                    "cls_pm": [_r6(q("class_stats", j, "mean_P_miss")) if d["class_stats"][j]["n_states"] else None
                               for j in range(len(d["class_stats"]))],
                    "ends": ends, "median": {"rank": q("median", "rank"), "rep": q("median", "replica"), "E": q("median", "energy")},
                    "hi": hi, "tk_exact": tke, "top_rare_n": len(d["top_rare_states"]),
                    "rep": R, "st": ST}
    _RE_PAGE = out
    return out


def rare_ends_note():
    """Plain-English explanation of the 'two ends' panel; every number computed here from rare_ends.json / rare_states.json."""
    RE = RARE_ENDS
    lo_n, up_n, lo_tr, up_tr, lo_mean, up_mean, top5, up_rep2, lo_rep2, ratio = {}, {}, {}, {}, [], [], {}, {}, {}, []
    f1, f2, nos_above, nos_inside, nos_below_lo, weights = [], [], 0, 0, 0, {}
    for lat in LATS:
        lo_n[lat], up_n[lat], lo_tr[lat], up_tr[lat], top5[lat], up_rep2[lat], lo_rep2[lat] = [], [], [], [], [], [], []
        for name in NAMES:
            for sec in SECS:
                k = rare_key(lat, name, sec)
                q = lambda *pth: g(RE, "datasets", k, *pth)
                d = J(RE)["datasets"][k]
                cnt = J(RARE)["datasets"][k]["states"]["count"]
                bl, bu = q("ends", "lower", "nearest"), q("ends", "upper", "nearest")
                rl, ru = d["replicas"][bl], d["replicas"][bu]
                lo_n[lat].append(q("replicas", bl, "n_missed")); up_n[lat].append(q("replicas", bu, "n_missed"))
                lo_tr[lat].append(q("replicas", bl, "n_top_rare_missed")); up_tr[lat].append(q("replicas", bu, "n_top_rare_missed"))
                lo_mean.append(q("replicas", bl, "additive") / q("replicas", bl, "n_missed"))
                up_mean.append(q("replicas", bu, "additive") / q("replicas", bu, "n_missed"))
                lo_rep2[lat].append(sum(1 for i in rl["top"][:g(RE, "params", "TOP_K")] if cnt[i] >= 2))
                up_rep2[lat].append(sum(1 for i in ru["top"][:g(RE, "params", "TOP_K")] if cnt[i] >= 2))
                for b in range(q("B")):
                    ratio.append(q("replicas", b, "additive") / q("replicas", b, "true_shift"))
                for j in range(len(d["highlight"])):      # both replicas of each end and the median replica
                    b = q("highlight", j)
                    top5[lat].append(q("replicas", b, "topk_additive") / q("replicas", b, "true_shift"))
                f1.append(q("class_stats", 0, "mean_fraction_missed")); f2.append(q("class_stats", 1, "mean_fraction_missed"))
                nos, ci = q("E_R_minus_E0_no_singletons"), [g(PH[lat], "datasets", f"{name}|{sec}", "bootstrap", "stats", "E_R_minus_E0", "ci95", i) for i in (0, 1)]
                nos_above += nos > ci[1]; nos_inside += ci[0] <= nos <= ci[1]
                weights[lat] = (q("B"), q("ends", "lower", "ranks", 0), q("ends", "lower", "ranks", 1), q("ends", "lower", "weight_on_second"),
                                q("ends", "upper", "ranks", 0), q("ends", "upper", "ranks", 1), q("ends", "upper", "weight_on_second"))
    mr = lambda a: f"{min(a)} to {max(a)}" if min(a) != max(a) else f"{min(a)}"
    rel = [u / l for u, l in zip(up_mean, lo_mean)]
    reln = [u / l for u, l in zip(up_n["2x3"] + up_n["2x4"], lo_n["2x3"] + lo_n["2x4"])]
    tk, tr, rm = g(RE, "params", "TOP_K"), g(RE, "params", "TOP_RARE"), g(RE, "params", "RARE_MAX")

    def endtxt(lat):
        B, l0, l1, lw, u0, u1, uw = weights[lat]
        return (f"at {lat} ($B$ = {B}) the 2.5 % end is ${1 - lw:.3f}\\,E_{{({l0 + 1})}} + {lw:.3f}\\,E_{{({l1 + 1})}}$ and the 97.5 % end "
                f"${1 - uw:.3f}\\,E_{{({u0 + 1})}} + {uw:.3f}\\,E_{{({u1 + 1})}}$")
    return note(
        "<b>Which states make the two ends of the range.</b> Terms: a <i>replica</i> $b$ is one redraw of the shots (above); its "
        "<i>missed set</i> is $M_b = S \\setminus S_b$, the states of the real sample subspace that the redraw did not pick. Because "
        "$S_b \\subseteq S$, the replica energy is exactly the energy with those states taken out, $E_R(S_b) = E_R(S \\setminus M_b)$. "
        "Sort the $B$ replica values $E_R^{(b)} - E_0$ from low to high and call them $E_{(1)} \\le \\dots \\le E_{(B)}$ (the "
        "<i>rank</i> is the position in this list). numpy.percentile, which A1 uses, takes the $p$-th percentile at position "
        "$h = 1 + (B - 1)\\,p/100$ and interpolates linearly between the two neighbouring sorted values: "
        f"{endtxt('2x3')}; {endtxt('2x4')}. So each end is one or two particular replicas, and the panel below shows what they missed. "
        "The <i>count class</i> of a state is how many accepted shots decoded to it (seen 1, 2, 3, 4-5, more than 5 times). The "
        "<i>additive estimate</i> (my label) is $\\sum_{s \\in M_b} \\Delta E(s)$, the single-state removal shifts of the missed states "
        "added up; the <i>true shift</i> is $E_R(S_b) - E_R(S)$. Over all "
        f"{len(ratio)} replicas of the 12 data sets the additive estimate is {min(ratio):.4f} to {max(ratio):.4f} times the true shift "
        "(close to 1 and mostly slightly above it: removing several states together usually raises $E_R$ a little less than the sum "
        "of their single shifts). "
        f"The <i>large-shift rare states</i> (my label) of a data set are its {tr} states with the largest $\\Delta E$ among those seen "
        f"at most {rm} times. "
        "<br><b>What the two ends are.</b> The replica nearest the 2.5 % end lacks "
        f"{mr(lo_n['2x3'])} states at 2x3 and {mr(lo_n['2x4'])} at 2x4, the replica nearest the 97.5 % end {mr(up_n['2x3'])} and "
        f"{mr(up_n['2x4'])}. The number of missed states differs less between the two ends (upper over lower: {min(reln):.2f} to "
        f"{max(reln):.2f}) than their cost: the mean $\\Delta E$ per missed state is {min(rel):.1f} to {max(rel):.1f} times larger "
        "at the upper end. The lower end missed mostly states that hardly matter; the upper end missed some that matter a lot. "
        f"At 2x3 the lower-end replica missed {mr(lo_tr['2x3'])} of the {tr} large-shift "
        f"rare states (by chance it kept nearly all of them), the upper-end replica {mr(up_tr['2x3'])}; among the {tk} missed states "
        f"with the largest $\\Delta E$, the upper-end replica has {mr(up_rep2['2x3'])} seen two or more times (lower end: "
        f"{mr(lo_rep2['2x3'])}). For the replicas that make the two ends and the median replica, the {tk} largest missed shifts give "
        f"{100 * min(top5['2x3']):.0f} to {100 * max(top5['2x3']):.0f} % of the replica's shift at 2x3 but only "
        f"{100 * min(top5['2x4']):.0f} to {100 * max(top5['2x4']):.0f} % at 2x4, where hundreds of missed states each add a little: "
        f"at 2x4 the lower-end replica missed {mr(lo_tr['2x4'])} and the upper-end one {mr(up_tr['2x4'])} of the large-shift rare "
        f"states, and {mr(lo_rep2['2x4'])} (lower) against {mr(up_rep2['2x4'])} (upper) of their {tk} largest missed states were seen "
        "two or more times, so there the ends are set by many small shifts more than by a few large ones. "
        "<br><b>Where \"remove all singletons\" lands.</b> A replica misses each singleton with probability "
        f"$\\approx e^{{-1}}$ = {math.exp(-1):.3f} and each state seen twice with $\\approx e^{{-2}}$ = {math.exp(-2):.3f}; the "
        f"redrawn replicas missed on average {100 * min(f1):.1f} to {100 * max(f1):.1f} % of the singletons and "
        f"{100 * min(f2):.1f} to {100 * max(f2):.1f} % of the states seen twice: a typical replica loses about a third of the "
        "singletons and a few states seen twice, and lands in the middle of the range. Removing all singletons at once takes away every "
        "singleton (about $e$ times as many as a typical replica) but no repeated state: that value lies above the 97.5 % end in "
        f"{nos_above} of the 12 data sets and inside the range in {nos_inside} "
        "(marked on the strip). "
        "Code: explain/data/rare_ends.py (re-draws every A1 replica with its recorded seed and recomputes its energy; the checks "
        "require every replica energy to equal the stored one to 1e-10 and the percentile ends to equal the stored range to 1e-12).")


def rare_blocks():
    R = J(RARE)
    rows, corr, pmin, pmax, dmax, nfloor, fracs, wmed, top10, small = [], [], [], [], [], 0, [], [], [], []
    for lat in LATS:
        for name in NAMES:
            for sec in SECS:
                k = rare_key(lat, name, sec)
                sm = lambda *p: g(RARE, "datasets", k, "summary", *p)
                pt = ph(lat, name, sec)
                ci = [g(PH[lat], "datasets", f"{name}|{sec}", "bootstrap", "stats", "E_R_minus_E0", "ci95", i) for i in (0, 1)]
                bm = g(PH[lat], "datasets", f"{name}|{sec}", "bootstrap", "stats", "E_R_minus_E0", "mean")
                e = pt["point"]["E_R_minus_E0"]
                rows.append([lat, sec, DISP[name], sm("n_states_S"), sm("n_nonref"), sm("n_singletons"), e,
                             sm("max_dE_singleton"), sm("sum_dE_singletons"), sm("E_R_minus_E0_no_singletons"),
                             rng_(ci, "e2"), ci[1] - ci[0], bm - e, sm("replica_mean_additive_shift"),
                             sm("corr_additive_vs_actual")])
                corr.append(sm("corr_additive_vs_actual"))
                fracs.append(sm("replica_mean_singletons_missed") / sm("n_singletons"))
                st = R["datasets"][k]["states"]
                ps = [p for p, c in zip(st["P_miss"], st["count"]) if c == 1]
                pmin.append(min(ps)); pmax.append(max(ps))
                dmax.append(g(RARE, "datasets", k, "checks", "direct_vs_secular", "max_abs_diff"))
                ds_ = sorted((x for x, c in zip(st["dE"], st["count"]) if c == 1), reverse=True)
                ws_ = sorted(x for x, c in zip(st["w_exact"], st["count"]) if c == 1)
                wmed.append(ws_[len(ws_) // 2] if len(ws_) % 2 else 0.5 * (ws_[len(ws_) // 2 - 1] + ws_[len(ws_) // 2]))
                top10.append(sum(ds_[:math.ceil(0.1 * len(ds_))]) / sum(ds_))
                small.append(sum(1 for x in ds_ if x < 0.01 * (ci[1] - ci[0])) / len(ds_))
                nfloor += sum(1 for x, r in zip(st["dE"], st["direct_role"]) if r is not None and x < RARE_FLOOR)
    cols = [col("lattice"), col("sector"), col("data"), col("|B|", "i"), col("non-reference states", "i"),
            col("singletons (seen once)", "i"), col("E_R - E_0", "e3"), col("largest dE of one singleton", "e2"),
            col("sum of dE over singletons", "e2"), col("E_R - E_0 without every singleton", "e3"),
            col("bootstrap 95 % range of E_R - E_0 (A1)", "rng"), col("width of the range", "e2"),
            col("bootstrap mean minus E_R - E_0", "e2"), col("mean over replicas of the summed dE of the states they missed", "e2"),
            col("correlation of that sum with the replica's E_R", "f4")]
    tab = table(cols, rows, id="a1rare", src=[RARE, P23, P24],
                cap="A1, what rare states do. dE(s) = E_R without state s minus E_R with it, for every non-reference state "
                    "(explain/data/rare_states.py; secular equation on the eigen-decomposition of H on the sample subspace, "
                    "checked against direct re-diagonalization). The bootstrap columns are read from the A1 sources, not recomputed. "
                    "The last two columns redraw the A1 replicas with their recorded seeds: for each replica, the dE of every "
                    "state it missed are added up (an additive, first-order estimate; my label) and compared with the replica's "
                    "own E_R - E_0.")
    nb = "/".join(str(x) for x in sorted({r for r in (g(PH[lat], "datasets", f"{name}|{sec}", "bootstrap", "B") for lat in LATS for name in NAMES for sec in SECS)}))
    txt = (
        "<b>What one rare state does.</b> Terms used here: the <i>count</i> of a basis state $s$ is the number of accepted shots, "
        "over all circuits of the shot plan, that decoded to $s$; a <i>singleton</i> is a state with count 1; the "
        "<i>ground-state weight</i> is $|\\langle s|\\psi_0\\rangle|^2$, the probability of $s$ in the exact ground state, and the "
        "<i>Ritz weight</i> $|\\langle s|\\psi_R\\rangle|^2$ the same in the Ritz vector; the <i>removal shift</i> is "
        "$$\\Delta E(s) = E_R(S\\setminus\\{s\\}) - E_R(S) \\;\\ge\\; 0 ,$$ the rise of the Ritz energy when $s$ alone is taken out "
        "of the sample subspace $S$ (reference states are always kept, so they are not listed). "
        "<br><b>Why the range is one-sided.</b> A replica redraws the $N_c$ shots of circuit $c$ $N_c$ times with replacement. A state "
        "seen $m_c$ times in circuit $c$ escapes every draw of that circuit with probability $(1 - m_c/N_c)^{N_c}$, independently for "
        "each circuit, so $$P_{\\rm miss}(s) = \\prod_c \\Big(1 - \\frac{m_c}{N_c}\\Big)^{N_c}.$$ For a singleton this is "
        "$(1 - 1/N_c)^{N_c}$, which tends to $e^{-1}$ for large $N_c$: on these plans it lies between "
        f"{min(pmin):.4f} and {max(pmax):.4f}. In words: about 37 % of the recorded shots are absent from any one replica, and a state "
        "seen once goes with them. A replica therefore loses, on average, "
        f"{100 * min(fracs):.1f} to {100 * max(fracs):.1f} % of the singletons (redrawn A1 replicas, B = {nb}), while a state seen 5 times in "
        "one circuit survives all but $e^{-5}$, under 1 %, of the replicas. Each lost state can only raise $E_R$, so every replica sits "
        "at or above the point value. "
        "<br><b>Which states matter.</b> For a state of small weight the secular equation below gives "
        "$$\\Delta E(s) \\approx \\frac{|\\langle s|\\psi_R\\rangle|^2}{\\sum_{j\\ge 1} |v_j(s)|^2/(\\lambda_j - \\lambda_0)} ,$$ "
        "so the shift follows the state's weight in the Ritz vector (and, because $\\psi_R$ approximates $\\psi_0$, mostly its "
        "ground-state weight; the colour of the points). The median ground-state weight of a singleton is between "
        f"{E(min(wmed), 1)} and {E(max(wmed), 1)} across the 12 data sets; {100 * min(small):.0f} to {100 * max(small):.0f} % of the "
        "singletons shift $E_R$ by less than 1 % of the width of the bootstrap range, while the 10 % of singletons with the largest "
        f"shifts carry {100 * min(top10):.0f} to {100 * max(top10):.0f} % of the summed shift. Summed over the states each replica "
        "missed, the shifts track the replica's own $E_R - E_0$: the correlation over replicas is at least "
        f"{min(corr):.4f} in all 12 data sets (last column of the table), and the mean of the sums is close to the bootstrap mean "
        "minus the point (two columns before it). Losing rare states is what puts the bootstrap range above the point. "
        "<br><b>How $\\Delta E$ is computed.</b> The A1 point already diagonalizes $H$ on $S$ completely, "
        "$H_S = \\sum_j \\lambda_j v_j v_j^\\dagger$. Deleting row and column $s$ leaves a matrix whose eigenvalues $\\mu$ solve "
        "$$\\sum_j \\frac{|v_j(s)|^2}{\\lambda_j - \\mu} = 0 ,$$ and the lowest root gives $\\Delta E(s) = \\mu_0 - \\lambda_0$ "
        "(found by bracketing, for every non-reference state; it needs no subtraction of two nearly equal energies, so it stays "
        "accurate far below 1e-12). For every singleton, a sample of states seen 2 to 5 times and the 10 most frequent states, $H$ was "
        "also re-diagonalized without the state, with the solver of the A1 replicas (dense at 2x3, Lanczos at 2x4): the largest "
        f"difference is {E(max(dmax), 1)}. Shifts below {E(RARE_FLOOR, 0)} ({nfloor} plotted states, some exactly zero: their "
        "amplitude in the Ritz vector vanishes) are drawn on the bottom line of the chart. "
        "Code: explain/data/rare_states.py (reuses f_common.support_from, ritz_point, bootstrap_supports and explain/data/f2x4_tests.py).")
    return [tab, note(txt)]


def load_all_sources():
    for rel in (P23, P23_OLD, P24, F4 + "other_encodings.json", "explain/data/skqd_shots.json", "explain/data/skqd_costs.json", RARE, RARE_ENDS):
        J(rel)


# ================================================================================================ GLANCE
def skqd_records():
    """Every SKQD plan-point in the repository at 2x3 / 2x4 per (lattice, sector, setting): list of records."""
    rec = {}
    sh = "explain/data/skqd_shots.json"
    for cellname, c in J(sh)["cells"].items():
        lat = cellname[-3:]
        fam = re.sub(r"_v2", "", cellname[:-4])
        for ser, bs in c["series"].items():
            setting = "noiseless" if ser.startswith("noiseless") else ser
            for sec, s in bs.items():
                fm = s["final_metrics"]
                r = {"lat": lat, "sec": sec, "setting": setting, "family": fam, "series": ser, "err": fm["err"],
                     "shots": s["N"], "accepted": s["accepted"][-1], "size": fm["size"], "rH": fm["rH"],
                     "weinstein": fm["weinstein"], "E0_in": fm["E0_in_weinstein"], "recall": fm["recall_S999"],
                     "src": f"{sh}#cells/{cellname}/series/{ser}/{sec}/final_metrics"}
                TRACE.append((sh, ("cells", cellname, "series", ser, sec, "final_metrics", "err"), fm["err"]))
                rec.setdefault((lat, sec, setting), []).append(r)
    oe = F4 + "other_encodings.json"
    for key, v in J(oe)["cells"].items():
        cellname, dev, sec = key.split("|")
        lat = cellname[-3:]
        fam = cellname[:-4]
        w = v.get("weinstein")
        r = {"lat": lat, "sec": sec, "setting": dev, "family": fam, "series": dev, "err": v["E_R_minus_E0"],
             "shots": v["shots"], "accepted": v["accepted"], "size": v["size"], "rH": v.get("rH"), "weinstein": w,
             "E0_in": v.get("E0_in_weinstein"), "recall": v["recall_S999"], "src": f"{oe}#cells/{key}"}
        TRACE.append((oe, ("cells", key, "E_R_minus_E0"), v["E_R_minus_E0"]))
        rec.setdefault((lat, sec, dev), []).append(r)
    return rec


def best(recs):
    return min(recs, key=lambda r: r["err"])


def skqd_cell(r, with_family=True):
    extra = " (campaign 1x noiseless run)" if r["series"] == "noiseless_1x" else ""
    sub = f"{FAM[r['family']]}{extra}; {r['shots']:,} shots ({r['accepted']:,} accepted), |B| = {r['size']}"
    if with_family is False:
        sub = f"{r['shots']:,} shots ({r['accepted']:,} accepted), |B| = {r['size']}"
    return cell(r["err"], "e2", sub)


def vqe_best_noiseless(lat, sec):
    d = J(H + "compare/vqe_vs_skqd.json")["vqe_noiseless_variants"]
    best_ = None
    for k, v in d.items():
        if not k.startswith(f"{lat} {sec} ") or "singleref" in k:
            continue
        e = v["6"]["E_minus_E0"]
        if best_ is None or e < best_[0]:
            best_ = (e, k.split(" ", 2)[2], v["6"]["F0"])
    TRACE.append((H + "compare/vqe_vs_skqd.json", ("vqe_noiseless_variants", f"{lat} {sec} {best_[1]}", "6", "E_minus_E0"), best_[0]))
    return best_


def build_glance():
    if "glance" not in _memo:
        _memo["glance"] = _build_glance()
    return _memo["glance"]


def _build_glance():
    recs = skqd_records()
    vq = J(H + "compare/vqe_vs_skqd.json")
    k1 = J("validation/K1_2x3_fpilot.json")["data"]
    rows, rowsA, rowsC = [], [], []
    for lat in LATS:
        for sec in SECS:
            ex = J(PH[lat])["exact"][sec]
            e0 = ex["E"][0]
            TRACE.append((PH[lat], ("exact", sec, "E", 0), e0))
            cells = [f"{lat} {sec}", cell(e0, "f6", f"dim {ex['dim']}; E1 - E0 = {E(ex['splitting_E1_minus_E0'], 3)}")]
            cellsA = [f"{lat} {sec}"]
            cellsC = [f"{lat} {sec}"]
            for setting in NAMES:
                lst = recs[(lat, sec, setting)]
                b = best(lst)
                cells.append(skqd_cell(b))
                a = [r for r in lst if r["family"] == "dupflux_classA" and (setting != "noiseless" or r["series"] == "noiseless")]
                ra = a[0]
                cellsA.append(skqd_cell(ra, with_family=False))
                for rr, tgt in ((b, cellsC),):
                    w = rr["weinstein"]
                    tgt.append(cell(w, "rng4", f"best-cell interval; E0 inside: {'yes' if rr['E0_in'] else 'no'}; r_H = {Fx(rr['rH'], 3)}") if w else "–")
                wa = ra["weinstein"]
                cellsC.append(cell(wa, "rng4", f"class A; E0 inside: {'yes' if ra['E0_in'] else 'no'}; r_H = {Fx(ra['rH'], 3)}"))
            # hardware
            if lat == "2x3":
                pooled = k1["pooled"]
                hw = cell("no SKQD run", None,
                          f"ibm_kingston K1 pilot: {pooled['reference_hits']} reference hits in {pooled['shots']:,} shots "
                          f"(2 circuits); decision {k1['decision']['decision']}")
            else:
                hw = cell("no run", None, "no 2x4 hardware shot exists")
            cells.append(hw)
            # VQE noiseless
            vb = vqe_best_noiseless(lat, sec)
            cells.append(cell(vb[0], "e2", f"{vb[1]}, L = 6, fidelity {Fx(vb[2], 4)}"))
            for dev in ("quantinuum_h2_2", "quantinuum_helios_1"):
                nb = vq["vqe_noisy_best"][f"{lat}|{dev}|{sec}"]["overall"]
                TRACE.append((H + "compare/vqe_vs_skqd.json", ("vqe_noisy_best", f"{lat}|{dev}|{sec}", "overall", "E_PS_minus_E0"), nb["E_PS_minus_E0"]))
                cells.append(cell(nb["E_PS_minus_E0"], "f3", f"± {Fx(nb['se_E_PS'], 3)}; {nb['encoding']} {nb['variant']} L = {nb['L']}; optimistic for VQE"))
            # VQE noisy on the compressed circuits hc_v1 (same best-cell rule; rows of vqe_hc_data)
            for dev in ("quantinuum_h2_2", "quantinuum_helios_1"):
                hr = [r for r in vqe_hc_data()["rows"] if r["lat"] == lat and r["sec"] == sec and r["dev"] == dev][0]["all"]["hc"]
                cells.append(cell(hr["E"], "f3", f"± {Fx(hr['se'], 3)}; {hr['cell']}, {hr['n_2q']:,} two-qubit gates (original circuit {hr['n_2q_orig_same_cell']:,}); optimistic for VQE"))
            rows.append(cells)
            rowsA.append(cellsA)
            rowsC.append(cellsC)
    cols = [col("lattice, sector"), col("exact E0", "f6"), col("SKQD noiseless: best of all encodings", "e2"),
            col("SKQD noisy simulator, H2-2: best", "e2"), col("SKQD noisy simulator, Helios-1: best", "e2"),
            col("real hardware"), col("VQE noiseless: best variant", "e2"),
            col("VQE noisy, H2-2 (optimistic for VQE)", "f3"), col("VQE noisy, Helios-1 (optimistic for VQE)", "f3"),
            col("VQE noisy compressed, H2-2 (optimistic for VQE)", "f3"), col("VQE noisy compressed, Helios-1 (optimistic for VQE)", "f3")]
    t1 = table(cols, rows, cap="Best result per setting: energy error against the exact ground energy (lattice energy units). SKQD columns: E_R - E_0, the lowest family among all encodings that have a result. VQE columns: E - E_0 (noiseless: best layer variant at L = 6; noisy: best post-selected cell, with its standard error; noisy compressed: the same rule on the rerun with the compressed circuits hc_v1, whose independent circuit check P6 is pending).",
               src=["explain/data/skqd_shots.json", F4 + "other_encodings.json", H + "compare/vqe_vs_skqd.json", HCV_SUM, HCV + "cells/", "validation/K1_2x3_fpilot.json", P23, P24], id="glance_best")
    colsA = [col("lattice, sector"), col("noiseless", "e2"), col("H2-2", "e2"), col("Helios-1", "e2")]
    t2 = table(colsA, rowsA, cap="The same SKQD settings for the duplicated-flux class A circuits only, the family behind the A1-A9 and B1-B14 tests below. For the noiseless column this is the samples of the compressed_noiseless_v1 shot plan (dupflux), not the campaign's 1x run.",
               src=["explain/data/skqd_shots.json"], id="glance_A")
    colsC = [col("lattice, sector"), col("noiseless: best", "rng4"), col("noiseless: class A", "rng4"), col("H2-2: best", "rng4"),
             col("H2-2: class A", "rng4"), col("Helios-1: best", "rng4"), col("Helios-1: class A", "rng4")]
    # reorder certificate cells: [label, nl best, nl A, h2 best, h2 A, he best, he A]
    rowsC2 = [[r[0], r[1], r[2], r[3], r[4], r[5], r[6]] for r in rowsC]
    t3 = table(colsC, rowsC2, cap="Weinstein interval [E_R - r_H, E_R], with r_H = the norm of (H - E_R) applied to the Ritz vector, for the best cell and for class A. It contains E_0 whenever the Ritz level nearest to E_R is the ground state; \"E0 inside\" is the check against the exact E_0 (possible only in simulation). Kato-Temple intervals are in the A1 table.",
               src=["explain/data/skqd_shots.json", F4 + "other_encodings.json"], id="glance_cert")
    return [t1, t2, t3]


# ================================================================================================ A TESTS
def a_blocks():
    out = []
    # ---------------------------------------------------------------------- A1
    rows = []
    for lat in LATS:
        for name in NAMES:
            for sec in SECS:
                r = ph(lat, name, sec)
                pt = r["point"]
                bs = r["bootstrap"]["stats"]["E_R_minus_E0"]
                TRACE.append((PH[lat], ("datasets", f"{name}|{sec}", "point", "E_R_minus_E0"), pt["E_R_minus_E0"]))
                kt = pt.get("kato_temple_exactE1")
                rows.append([lat, sec, DISP[name], r["plan_total_shots"], r["accepted"], pt["size"], pt["E_R_minus_E0"],
                             rng_(bs["ci95"], "e2") if bs else None, rng_(pt["weinstein"], "f4"),
                             pt["E0_inside_weinstein"], rng_(kt, "f4") if kt else None, r["support"]["recall"]])
    old = []
    for name in NAMES[1:]:
        for sec in SECS:
            r = J(P23_OLD)["datasets"][f"{name}|{sec}"]
            pt = r["point"]
            TRACE.append((P23_OLD, ("datasets", f"{name}|{sec}", "point", "E_R_minus_E0"), pt["E_R_minus_E0"]))
            old.append(["2x3", sec, DISP[name] + " (old samples, report 009)", r["plan_total_shots"], r["accepted"], pt["size"],
                        pt["E_R_minus_E0"], rng_(r["bootstrap"]["stats"]["E_R_minus_E0"]["ci95"], "e2"), rng_(pt["weinstein"], "f4"),
                        pt["E0_inside_weinstein"], rng_(pt["kato_temple_exactE1"], "f4") if pt.get("kato_temple_exactE1") else None, r["support"]["recall"]])
    cols = [col("lattice"), col("sector"), col("data"), col("shots", "i"), col("accepted", "i"), col("|B|", "i"), col("E_R - E_0", "e3"),
            col("bootstrap 95 % range of E_R - E_0", "rng"), col("Weinstein interval", "rng"), col("E_0 inside", "b"),
            col("Kato-Temple (exact E_1)", "rng"), col("recall of S99.9", "f3")]
    exact_rows = []
    for lat in LATS:
        for sec in SECS:
            ex = J(PH[lat])["exact"][sec]
            exact_rows.append([lat, sec, ex["E"][0], ex["E"][1], ex["splitting_E1_minus_E0"], ex["dim"]])
    blocks = [table([col("lattice"), col("sector"), col("E_0", "f6"), col("E_1", "f6"), col("E_1 - E_0", "f6"), col("sector dimension", "i")],
                    exact_rows, cap="Exact levels (sparse Lanczos at 2x4, dense at 2x3 in the sources; they agree with explain/data/skqd_shots.json).",
                    src=[P23, P24]),
              table(cols, rows + old, cap="A1. Ritz energy and certified interval at the full shot plan (k <= 4 circuits). 2x3 noisy rows use workstream E's samples (physics_E.json, the newest); the three rows marked old are report 009's numbers from the 2026-10-30 samples of the same circuits and noise model, kept for comparison. Bootstrap: 200 resamples at 2x3, 60 at 2x4 (E_R - E_0 only).",
                    src=[P23, P24, P23_OLD], id="a1")]
    blocks.append(p("Reading: every Weinstein interval contains the exact E_0. The noisy runs end closer to E_0 than the noiseless run at 2x3 because their shot plan is sized as N/f and is 3 to 7 times larger. At 2x4 B = 1 the noiseless plan (compressed_noiseless_v1, plan_f1) is much larger than at B = 0, because the first excited level lies only a few thousandths above the ground level."))
    nb = {lat: sorted({ph(lat, name, sec)["bootstrap"]["B"] for name in NAMES for sec in SECS}) for lat in LATS}
    for lat in LATS:
        for name in NAMES:
            for sec in SECS:
                TRACE.append((PH[lat], ("datasets", f"{name}|{sec}", "bootstrap", "B"), ph(lat, name, sec)["bootstrap"]["B"]))
    nb_txt = ", ".join(f"B = {'/'.join(str(x) for x in nb[lat])} at {lat}" for lat in LATS)
    blocks.append(note(
        "<b>How the bootstrap 95 % range is computed.</b> For each replica $b = 1,\\dots,B$ (" + nb_txt + "), every circuit $c$ "
        "has its $N_c$ recorded shots redrawn $N_c$ times with replacement (a shot can be picked more than once, others not at all); "
        "the sample subspace of the replica is the reference states plus every distinct decoded state picked: "
        "$$S_b = \\mathcal{R}\\;\\cup\\;\\bigcup_c \\{\\,x_{c,i}\\;:\\; i = i^{(b)}_{c,1},\\dots,i^{(b)}_{c,N_c},\\ \\ i^{(b)}_{c,j}\\sim\\mathrm{Unif}\\{1,\\dots,N_c\\}\\,\\}$$ "
        "$$E_R^{(b)} = \\lambda_{\\min}\\!\\big(P_{S_b}\\,H\\,P_{S_b}\\big),\\qquad "
        "\\text{range}_{95} = \\big[\\,q_{2.5\\%}\\{E_R^{(b)} - E_0\\},\\; q_{97.5\\%}\\{E_R^{(b)} - E_0\\}\\,\\big]$$ "
        "Here $x_{c,i}$ is the $i$-th decoded shot of circuit $c$, $\\mathcal{R}$ the reference states, $P_{S_b}$ the projector on the "
        "basis states in $S_b$, and $q_p$ the $p$-th percentile over the replicas. How often a state is picked does not matter, only "
        "whether it is picked: the subspace uses distinct states. Because a replica can only contain states that are in the real data, "
        "$S_b \\subseteq S$ and therefore $E_R^{(b)} \\ge E_R$ (removing states never lowers the lowest eigenvalue): the range lies on "
        "or above the reported $E_R - E_0$ and is not centred on it. It measures the shot-noise spread of the result (states seen only "
        "once or twice are often missed in a redraw), not the bias from device noise. "
        "Code: noisy_encodings_skqd_v1/scripts/f_common.py bootstrap_supports, f_physics.py summarize (2x3); explain/data/f2x4_tests.py (2x4)."))
    blocks.extend(rare_blocks())
    blocks.append(rare_ends_note())
    out.append(test("A1", "Ground-state energy with certified error bars",
                    "Compute the Ritz energy E_R and its Weinstein / Kato-Temple interval on the sample subspace.",
                    {"2x3": "done, noiseless and noisy simulation", "2x4": "done, noiseless and noisy simulation"}, blocks))
    # ---------------------------------------------------------------------- A2
    rows = []
    for lat in LATS:
        for sec in SECS:
            exv = J(PH[lat])["exact"][sec]["observables"]["staggered_occupation"]
            for name in NAMES:
                r = ph(lat, name, sec)
                dO = r["obs_minus_exact"]["staggered_occupation"]
                bsd = r["bootstrap"]["stats"].get("staggered_occupation")
                rows.append([lat, sec, DISP[name], exv, dO, bsd["sd"] if bsd else None])
    out.append(test("A2", "Staggered occupation", "Evaluate the sum over sites of (-1)^(x1+x2) n_x in the Ritz vector and compare with exact diagonalization.",
                    {"2x3": "done, noiseless and noisy simulation", "2x4": "done, noiseless and noisy simulation"},
                    [table([col("lattice"), col("sector"), col("data"), col("exact value", "f6"), col("Ritz minus exact", "e2"), col("bootstrap sd", "e1")],
                           rows, cap="A2. The staggered occupation equals the package's mass operator. Bootstrap standard deviation exists at 2x3 only (the 2x4 bootstrap covers E_R - E_0 only).", src=[P23, P24], id="a2"),
                     p("The error is systematic and negative (the truncated subspace under-weights configurations with extra quark-antiquark pairs) and shrinks as the subspace grows.")]))
    # ---------------------------------------------------------------------- A3
    rows_ex, rows = [], []
    for lat in LATS:
        for sec in SECS:
            pe = J(PH[lat])["exact"][sec]["observables"]["energy_parts"]
            rows_ex.append([lat, sec, pe["mass"], pe["electric"], pe["hop"], pe["plaq"], pe["total"]])
            for name in NAMES:
                d = ph(lat, name, sec)["obs_minus_exact"]["energy_parts"]
                rows.append([lat, sec, DISP[name], d["mass"], d["electric"], d["hop"], d["plaq"]])
    out.append(test("A3", "Energy split into hop, mass, electric and plaquette parts",
                    "Evaluate each part of H separately in the Ritz vector and compare with exact diagonalization (the test list marks this as the author's own suggestion).",
                    {"2x3": "done, noiseless and noisy simulation", "2x4": "done, noiseless and noisy simulation"},
                    [table([col("lattice"), col("sector"), col("mass", "f6"), col("electric", "f6"), col("hopping", "f6"), col("plaquette", "f6"), col("total", "f6")], rows_ex,
                           cap="A3. Exact expectation value of each part of H in the exact ground state.", src=[P23, P24]),
                     table([col("lattice"), col("sector"), col("data"), col("mass error", "e2"), col("electric error", "e2"), col("hopping error", "e2"), col("plaquette error", "e2")], rows,
                           cap="A3. Part minus exact, in the Ritz vector. The hopping part is the least converged; mass and electric errors have the opposite sign, so E_R - E_0 is smaller than the hopping error.", src=[P23, P24], id="a3")]))
    # ---------------------------------------------------------------------- A4
    def prof(l):
        return ", ".join(Fx(x, 4) for x in l)
    rows = []
    for lat in LATS:
        ex = J(PH[lat])["exact"]["B=1"]["observables"]["rung_baryon"]
        rows.append([lat, "exact", prof(ex), None])
        for name in NAMES:
            r = ph(lat, name, "B=1")
            rows.append([lat, DISP[name], prof(r["observables"]["rung_baryon"]), max(abs(x) for x in r["obs_minus_exact"]["rung_baryon"])])
    out.append(test("A4", "Baryon profile per rung at B = 1", "Baryon density on each rung (column of two sites) from the Ritz vector against the exact profile.",
                    {"2x3": "done, noiseless and noisy simulation", "2x4": "done, noiseless and noisy simulation"},
                    [table([col("lattice"), col("data"), col("profile, rung by rung (x1 = 0, 1, ...)"), col("largest deviation from exact", "e2")], rows,
                           cap="A4. Rung-resolved baryon number at B = 1. The ground state of B = 1 is a near-degenerate doublet (the baryon sits on one end of the ladder or the other); an admixture of the partner state produces a left-right asymmetry that shrinks with the subspace size.", src=[P23, P24], id="a4")]))
    # ---------------------------------------------------------------------- A5
    rows = []
    for lat in LATS:
        for sec in SECS:
            for name in NAMES:
                d = ph(lat, name, sec)["obs_minus_exact"]
                rows.append([lat, sec, DISP[name], d["density_corr_maxabs"], d["n_site_maxabs"]])
    out.append(test("A5", "Two-point density correlations", "Connected density correlations C_xy = <n_x n_y> - <n_x><n_y> from the Ritz vector against exact.",
                    {"2x3": "done, noiseless and noisy simulation", "2x4": "done, noiseless and noisy simulation"},
                    [table([col("lattice"), col("sector"), col("data"), col("largest |C_xy difference|", "e2"), col("largest |n_x difference|", "e2")], rows,
                           cap="A5. Correlation matrix over all site pairs (6 x 6 at 2x3, 8 x 8 at 2x4).", src=[P23, P24], id="a5")]))
    # ---------------------------------------------------------------------- A6
    rows = []
    for lat in LATS:
        for sec in SECS:
            for name in NAMES:
                r = ph(lat, name, sec)
                a6 = r["A6"]
                rows.append([lat, sec, DISP[name], a6["splitting_exact"], a6["splitting_R"], a6["E_R1_minus_E1"], a6["r_H1"]])
    out.append(test("A6", "First excited state and the B = 1 tunnelling splitting", "The second Ritz value against the exact first excited level (Cauchy interlacing makes it an upper bound).",
                    {"2x3": "done, noiseless and noisy simulation", "2x4": "done, noiseless and noisy simulation"},
                    [table([col("lattice"), col("sector"), col("data"), col("exact E_1 - E_0", "f6"), col("Ritz E_R1 - E_R", "f6"), col("E_R1 - E_1", "e2"), col("residual r_H1 of the 2nd Ritz vector", "f3")], rows,
                           cap="A6. At B = 1 the first excited level is the tunnelling partner of the ground state; at B = 0 the excited level is not targeted by the reference states (its splitting is large).", src=[P23, P24], id="a6"),
                     p("A Weinstein interval for the second level cannot certify which level it brackets when the residual r_H1 is larger than the gap (the usual case here).")]))
    # ---------------------------------------------------------------------- A7
    rows = []
    for lat in LATS:
        mbx = J(PH[lat])["exact"]["baryon_mass_exact"]
        TRACE.append((PH[lat], ("exact", "baryon_mass_exact"), mbx))
        for name in NAMES:
            a7 = J(PH[lat])["A7"][name]
            rows.append([lat, DISP[name], mbx, a7["M_B"], a7["M_B_minus_exact"], rng_(a7["bootstrap_M_B"]["ci95"], "f4"), rng_(a7["interval_weinstein_both"], "f4"), a7["exact_inside_weinstein_both"]])
    out.append(test("A7", "Baryon mass", "M_B = E_R(B=1) - E_R(B=0) against the exact E_0(B=1) - E_0(B=0).",
                    {"2x3": "done, noiseless and noisy simulation", "2x4": "done, noiseless and noisy simulation"},
                    [table([col("lattice"), col("data"), col("exact M_B", "f6"), col("M_B from E_R", "f6"), col("minus exact", "e2"), col("bootstrap 95 % range", "rng"), col("certified interval (Weinstein, both sectors)", "rng"), col("exact inside", "b")], rows,
                           cap="A7. Baryon mass. The certified interval subtracts the B = 0 Weinstein interval from the B = 1 one. The bootstrap pairs independent B = 0 and B = 1 resamples by index.", src=[P23, P24], id="a7")]))
    # ---------------------------------------------------------------------- A8
    a8 = J(F + "a8_static.json")
    r1, r2 = a8["static"]["r=1"], a8["static"]["r=2"]
    fid = [x["fidelity_vs_static_coarse_state"] for x in r2["classA_check"]["rows"]]
    for k in ("r=1", "r=2"):
        TRACE.append((F + "a8_static.json", ("static", k, "V"), a8["static"][k]["V"]))
    rows = [["2x3", "V(1)", r1["V"], f"static sector dimension {r1['dim_sector']}; static codec needs {r1['n_qubits_static_codec']} qubits, class A has {r1['n_qubits_classA']}: class A cannot act on it",
             E(r1["noiseless_skqd_static_product_formula"]["E_R_minus_E0_mean"], 2) + " ± " + E(r1["noiseless_skqd_static_product_formula"]["E_R_minus_E0_sd"], 1)],
            ["2x3", "V(2)", r2["V"], f"static sector dimension {r2['dim_sector']}; class A step on the static string references: fidelity with the static coarse state {Fx(min(fid), 3)} to {Fx(max(fid), 3)}, so class A is not exact in charged sectors",
             E(r2["noiseless_skqd_static_product_formula"]["E_R_minus_E0_mean"], 2) + " ± " + E(r2["noiseless_skqd_static_product_formula"]["E_R_minus_E0_sd"], 1)],
            ["2x4", "V(1), V(2)", None, "not done at 2x4", None]]
    out.append(test("A8", "Static potential from external charges", "Place two static charges at distance r, find the new Gauss-law sector and references, and compare V(r) with exact diagonalization.",
                    {"2x3": "exact value and applicability check done; no SKQD run possible with class A", "2x4": "not done"},
                    [table([col("lattice"), col("quantity"), col("exact V", "f6"), col("what is known"), col("noiseless SKQD with the static model's own product formula, E_R - E_0 (mean ± sd, 20 seeds)")], rows,
                           cap="A8. Static charges.", src=[F + "a8_static.json", "validation/E3.json"], id="a8"),
                     note("Not done at 2x4. The exact static potential at 2x4 is not stored anywhere in the repository (validation/E3.json has only the zero-charge energy and the baryon mass at 2x4), and a static-charge run needs a new codec (the charged vertex needs a wider register), new reference states and new circuits. The class A circuits were shown not to be exact in the static sectors at 2x3, so they cannot be reused. No new circuit exists, so no sample exists.", "todo")],
                    notdone={"2x4": "needs new circuits: static-charge codec, new Gauss-law sectors and references; exact V(r) at 2x4 not stored"}))
    # ---------------------------------------------------------------------- A9
    G2 = ("1.0", "2.0", "3.0", "4.0", "8.0")
    rows = []
    for lat in LATS:
        for sec in SECS:
            for name in NAMES:
                a9 = ph(lat, name, sec)["A9"]["g2_at_m0.75"]
                r = [lat, sec, DISP[name]]
                for gg in G2:
                    r.append(cell(a9[gg]["E_R_minus_E0"], "e2", f"recall {Fx(a9[gg]['recall_S999'], 2)}"))
                rows.append(r)
    ms_ = ("0.25", "0.5", "0.75", "1.0", "1.5")
    rows_m = []
    for lat in LATS:
        for sec in SECS:
            for name in NAMES:
                a9 = ph(lat, name, sec)["A9"]["m_at_g2_4"]
                r = [lat, sec, DISP[name]]
                for mm in ms_:
                    r.append(cell(a9[mm]["E_R_minus_E0"], "e2", f"recall {Fx(a9[mm]['recall_S999'], 2)}"))
                rows_m.append(r)
    # chart series: E_R - E_0 vs g2, per sector
    charts = []
    allg = [str(x) for x in (1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0)]
    colors = {"noiseless": "var(--s1)", "quantinuum_h2_2": "var(--s2)", "quantinuum_helios_1": "var(--s3)"}
    for sec in SECS:
        ser = []
        for lat in LATS:
            for name in NAMES:
                a9 = ph(lat, name, sec)["A9"]["g2_at_m0.75"]
                ser.append({"name": f"{lat} {DISP[name]}", "color": colors[name], "dash": "6 4" if lat == "2x4" else None,
                            "pts": [[float(gg), a9[gg]["E_R_minus_E0"]] for gg in allg]})
        charts.append({"t": "chart", "id": f"a9_{sec.replace('=', '')}", "title": f"A9, {sec}: E_R - E_0 at other g^2 from the subspace sampled at g^2 = 4 (dashed = 2x4)",
                       "xlabel": "g^2", "ylabel": "E_R - E_0", "series": ser, "logy": True, "logx": True})
    out.append(test("A9", "g^2 and m scan by re-diagonalization only", "Sample once at g^2 = 4, m = 0.75, re-diagonalize H(g^2, m) in the same subspace and compare with exact E_0(g^2, m).",
                    {"2x3": "done, noiseless and noisy simulation", "2x4": "done, noiseless and noisy simulation"},
                    [table([col("lattice"), col("sector"), col("data")] + [col(f"g^2 = {gg[:-2]}", "e2") for gg in G2], rows,
                           cap="A9. E_R - E_0 at m = 0.75 (recall of the exact 99.9 % support at that g^2 underneath).", src=[P23, P24], id="a9g"),
                     table([col("lattice"), col("sector"), col("data")] + [col(f"m = {mm}", "e2") for mm in ms_], rows_m,
                           cap="A9. E_R - E_0 at g^2 = 4 for other masses m.", src=[P23, P24], id="a9m")] + charts +
                    [p("Reading: one sampling at g^2 = 4 serves larger g^2 well; toward g^2 = 1 the ground state spreads over more basis states, the recall of the exact support falls and the error grows. Smaller couplings are harder at 2x4 than at 2x3 at equal sampling effort.")]))
    return out


def b2_noise_reading():
    """Why the poor-reference error is smaller in the noisy 2x3 runs than in the noiseless one (B = 1), from the files."""
    nl = F + "methods_b2.json"
    nz = F + "b2_noisy_summary.json"
    e_nl = {k: g(nl, "B=1", "poor_ref", "E_R_minus_E0", k) for k in ("mean", "sd", "min", "max", "n")}
    sz_nl = {k: g(nl, "B=1", "poor_ref", "size", k) for k in ("mean", "sd")}
    rc_nl = g(nl, "B=1", "poor_ref", "recall_S999", "mean")
    shots_nl = g(nl, "B=1", "plan_total")
    e0_nl = g(nl, "B=0", "poor_ref", "E_R_minus_E0", "mean")
    dv = {}
    for dev in ("quantinuum_h2_2", "quantinuum_helios_1"):
        k = dev + "|B=1"
        dv[dev] = {"E": g(nz, k, "poor", "E_R_minus_E0"), "size": g(nz, k, "poor", "size"), "rec": g(nz, k, "poor", "recall_S999"),
                   "shots": g(nz, k, "shots_each"), "acc": g(nz, k, "poor", "accepted"),
                   "E0": g(nz, dev + "|B=0", "poor", "E_R_minus_E0")}
    h, he = dv["quantinuum_h2_2"], dv["quantinuum_helios_1"]
    return ("<b>Why the poor reference does better with noise at B = 1.</b> Without noise the poor-reference error is "
            f"{E(e_nl['mean'])} ± {E(e_nl['sd'], 1)} (mean ± sd of {e_nl['n']} seeds, {shots_nl:,} shots, every shot valid); "
            f"with noise it is {E(h['E'])} on H2-2 and {E(he['E'])} on Helios-1 (one run each). The reason is that noise widens the subspace: a fault often turns the output into another valid state of the sector, which the decoder keeps, "
            f"so the poor reference's circuits reach states they almost never produce without noise: {h['size']} and {he['size']} distinct states "
            f"against {Fx(sz_nl['mean'], 0)} ± {Fx(sz_nl['sd'], 0)} noiselessly, and recall of the exact 99.9 % support {Fx(h['rec'], 2)} and {Fx(he['rec'], 2)} "
            f"against {Fx(rc_nl, 2)}. Noise acts here as random exploration. Valid shots: the noisy runs kept {h['acc']:,} of {h['shots']:,} (H2-2) "
            f"and {he['acc']:,} of {he['shots']:,} (Helios-1) against {shots_nl:,} noiselessly, " + (
            "so at least the H2-2 gain comes with fewer valid shots, not more. " if h['acc'] < shots_nl else "so part of the gain may come from more valid shots. ") + f"Caveat: the noiseless mean is pulled up by a few failing seeds (its 20 seeds range from "
            f"{E(e_nl['min'])} to {E(e_nl['max'])}), so the mean overstates the gain; still, " + " and ".join(
                f"the {nm} value is " + ("inside that range" if e_nl['min'] <= x['E'] <= e_nl['max'] else ("below even the best noiseless seed" if x['E'] < e_nl['min'] else "above the worst noiseless seed"))
                for nm, x in (("H2-2", h), ("Helios-1", he))) + ". With one noisy run per device the size of the gain is not measured. "
            f"At B = 0 noise does not rescue the poor reference ({E(e0_nl)} without noise, {E(h['E0'])} and "
            f"{E(he['E0'])} with): its random states do not include the vacuum region the ground state lives in.")



# ================================================================================================ B TESTS
def b_blocks():
    out = []
    SD23 = F
    # ---------------------------------------------------------------------- B1
    rows = []
    for lat, pre in (("2x3", F + "methods_b1.json"), ("2x4", F4 + "methods_b1.json")):
        for sec in SECS:
            r = J(pre)[sec]
            rows.append([lat, sec, r["max_abs_outcome_probability_difference"], ms(r["with_diag"]["E_R_minus_E0"]), ms(r["without_diag"]["E_R_minus_E0"]),
                         r["with_diag"]["reps"], r["plan_total"]])
    out.append(test("B1", "Off-diagonal-only time evolution", "Drop the diagonal layer (mass + electric) from each coarse step and see whether the samples change.",
                    {"2x3": "done, noiseless (product formula); noisy identical by construction", "2x4": "done, noiseless (product formula); noisy identical by construction"},
                    [table([col("lattice"), col("sector"), col("largest change of any outcome probability", "e2"), col("SKQD with diagonal layer, E_R - E_0 (mean ± sd)"), col("SKQD without it"), col("replicate seeds", "i"), col("shots", "i")], rows,
                           cap="B1. In a one-step circuit from a basis state the diagonal group acts first and only multiplies the state by a phase, so the outcome distribution is unchanged to rounding (about 1e-15). Same seeds for both variants.", src=[F + "methods_b1.json", F4 + "methods_b1.json"], id="b1"),
                     p("No noisy run was made at either lattice: a circuit without the diagonal layer would need to be rebuilt, and its noiseless output is already known to be identical.")],
                    notdone={"2x3 noisy": "needs a new circuit; noiseless output identical by construction", "2x4 noisy": "needs a new circuit; noiseless output identical by construction"}))
    # ---------------------------------------------------------------------- B2
    b223, b224 = J(F + "methods_b2.json"), J(F4 + "methods_b2.json")
    rows = []
    for sec in SECS:
        r = b223[sec]
        rows.append(["2x3", sec, ms(r["all_refs_plan"]["E_R_minus_E0"]), ms(r["single_ref"]["E_R_minus_E0"]), ms(r["poor_ref"]["E_R_minus_E0"]), E(r["poor_reference"]["gamma0_sq"], 1), r["plan_total"]])
    for sec in SECS:
        r = b224[sec]
        rows.append(["2x4", sec, E(r["from_samples"]["noiseless"]["all_references"]["E_R_minus_E0"], 2) + " (one draw)", ms(r["poor_reference_noiseless"]["first_reference_same_shots"]),
                     ms(r["poor_reference_noiseless"]["E_R_minus_E0"]), E(r["poor_reference_noiseless"]["gamma0_sq"], 1), r["poor_reference_noiseless"]["shots_total"]])
    t1 = table([col("lattice"), col("sector"), col("all references (plan split)"), col("first reference only (equal total shots)"), col("poor reference (anti-vacuum), equal total shots"), col("overlap |gamma_0|^2 of the poor reference with the ground state"), col("total shots", "i")],
               rows, cap="B2a. Noiseless, product formula (what class A outputs): E_R - E_0 (mean ± sd over seeds; 2x3: 20 seeds, 2x4: 8 seeds) when the subspace is built from only one reference (the vacuum at B = 0, the first diquark at B = 1) or only the poor one, with the same total shots split over k = 1..4.",
               src=[F + "methods_b2.json", F4 + "methods_b2.json"], id="b2a")
    rows = []
    for key, v in J(F + "methods_b2.json")["noisy_single_reference_existing_samples"].items():
        dev, sec = key.split("|")
        rows.append(["2x3", sec, DISP[dev], v["shots"], v["size"], v["E_R_minus_E0"]])
    for sec in SECS:
        for name in NAMES:
            v = b224[sec]["from_samples"][name]
            refs = b224[sec]["references"]
            first = v["single_reference"][str(refs[0])]
            bestr = min(v["single_reference"].items(), key=lambda kv: kv[1]["E_R_minus_E0"])
            rows.append(["2x4", sec, DISP[name] + f" (first reference; best single reference is {bestr[0]}: {E(bestr[1]['E_R_minus_E0'], 2)})", first["shots"], first["size"], first["E_R_minus_E0"]])
    t2 = table([col("lattice"), col("sector"), col("data"), col("shots of that reference's circuits", "i"), col("|B|", "i"), col("E_R - E_0", "e2")], rows,
               cap="B2b. From the existing samples: subspace = the first reference plus what its own k = 1..4 circuits produced, at the plan's per-circuit shots. 2x3 has the two noisy devices only (workstream F computed that case for the first reference only); 2x4 has all three data sets and every reference.",
               src=[F + "methods_b2.json", F4 + "methods_b2.json"], id="b2b")
    n = J(F + "b2_noisy_summary.json")
    rows = []
    for key, v in n.items():
        if key == "provenance":
            continue
        dev, sec = key.split("|")
        rows.append(["2x3", sec, DISP[dev], v["shots_each"], v["poor"]["size"], v["poor"]["E_R_minus_E0"], v["poor"]["recall_S999"], v["first_reference"]["size"], v["first_reference"]["E_R_minus_E0"], v["first_reference"]["recall_S999"]])
    t3 = table([col("lattice"), col("sector"), col("device"), col("shots", "i"), col("poor ref: |B|", "i"), col("poor ref: E_R - E_0", "e2"), col("poor ref: recall", "f2"), col("first ref: |B|", "i"), col("first ref: E_R - E_0", "e2"), col("first ref: recall", "f2")], rows,
               cap="B2c. Noisy poor-reference runs at 2x3 (new class A circuits behind a different X-gate preparation, same shots as the first reference).", src=[F + "b2_noisy_summary.json"], id="b2c")
    out.append(test("B2", "Reference-state choice", "Vacuum (or the package references) against a deliberately poor reference state.",
                    {"2x3": "done, noiseless and noisy simulation", "2x4": "noiseless done; noisy poor-reference run not done"},
                    [t1, t2, t3,
                     p("A poor reference fails at B = 0 by more than 3 energy units at 2x3 (noiseless and noisy), unlike the Schwinger-model result the test comes from: four coarse steps from the anti-vacuum do not reach the vacuum region. The same holds at 2x4 in the noiseless run (table B2a)."),
                     p(b2_noise_reading())],
                    notdone={"2x4 noisy": "a poor-reference circuit (class A step behind another X-gate preparation) would have to be simulated with the trajectory noise engine; not run in this round"}))
    # ---------------------------------------------------------------------- B3
    b323, b324 = J(F + "methods_b3.json"), J(F4 + "methods_b3.json")
    tabs = []
    charts = []
    for sec in SECS:
        rows = []
        for d in range(1, 11):
            r = [d]
            nl = b323[sec]["noiseless_product_formula"]["curve"].get(str(d))
            r.append(nl["E_R_minus_E0"]["mean"] if nl else None)
            for dev in ("quantinuum_h2_2", "quantinuum_helios_1"):
                c = b323[sec]["noisy_class_A_samples"][dev]["curve"].get(str(d))
                r.append(c["E_R_minus_E0"] if c else None)
            nl4 = b324[sec]["noiseless_product_formula"]["curve"].get(str(d))
            r.append(nl4["E_R_minus_E0"]["mean"] if nl4 else None)
            for name in NAMES:
                c = b324[sec]["from_samples_plan_shots_per_circuit"][name].get(str(d))
                r.append(c["E_R_minus_E0"] if c else None)
            rows.append(r)
        tabs.append(table([col("d"), col("2x3 noiseless (product formula)", "e2"), col("2x3 H2-2", "e2"), col("2x3 Helios-1", "e2"),
                           col("2x4 noiseless (product formula)", "e2"), col("2x4 noiseless samples", "e2"), col("2x4 H2-2 samples", "e2"), col("2x4 Helios-1 samples", "e2")], rows,
                          cap=f"B3, {sec}. E_R - E_0 against the Krylov dimension d (d - 1 coarse steps per reference plus the reference itself). Product-formula columns: mean of 20 seeds (2x3) or 5 seeds (2x4), equal shots per circuit. Sample columns: the existing samples, circuits k <= d - 1; 2x3 at the plan's per-circuit shots N_eq, 2x4 at each circuit's own plan shots (not equal across k).",
                          src=[F + "methods_b3.json", F4 + "methods_b3.json"], id=f"b3_{sec[-1]}"))
        ser = []
        for lat, bb in (("2x3", b323), ("2x4", b324)):
            curve = bb[sec]["noiseless_product_formula"]["curve"]
            ser.append({"name": f"{lat} noiseless (product formula)", "color": "var(--s1)", "dash": "6 4" if lat == "2x4" else None,
                        "pts": [[int(d), v["E_R_minus_E0"]["mean"]] for d, v in curve.items()]})
        for dev, colr in (("quantinuum_h2_2", "var(--s2)"), ("quantinuum_helios_1", "var(--s3)")):
            ser.append({"name": f"2x3 {DISP[dev]}", "color": colr, "dash": None,
                        "pts": [[int(d), v["E_R_minus_E0"]] for d, v in b323[sec]["noisy_class_A_samples"][dev]["curve"].items() if int(d) > 1]})
            ser.append({"name": f"2x4 {DISP[dev]}", "color": colr, "dash": "6 4",
                        "pts": [[int(d), v["E_R_minus_E0"]] for d, v in b324[sec]["from_samples_plan_shots_per_circuit"][dev].items() if int(d) > 1]})
        charts.append({"t": "chart", "id": f"b3c_{sec[-1]}", "title": f"B3, {sec}: E_R - E_0 against Krylov dimension d (dashed = 2x4)", "xlabel": "d", "ylabel": "E_R - E_0",
                       "series": ser, "logy": True, "logx": False})
    out.append(test("B3", "Krylov-dimension scan", "Vary the number of Krylov states d from 1 to 10 with nested sample sets and track the energy error and the subspace size.",
                    {"2x3": "done: noiseless d <= 10, noisy d <= 6", "2x4": "done: noiseless d <= 8, noisy d <= 5"},
                    tabs + charts + [p("The error falls by a factor of about 2 to 4 per added Krylov state until the subspace approaches the sector size. The noisy curves fall at the same rate as the noiseless ones (no depth penalty for these one-step circuits, see B9) and lie lower only because the noisy plans use more shots.")],
                    notdone={"noisy d beyond the table": "class A circuits exist for k <= 5 only (k = 5 add-on); no samples for k >= 5 at 2x4"}))
    # ---------------------------------------------------------------------- B4
    b423, b424 = J(F + "methods_b4.json"), J(F4 + "methods_b4.json")
    rows = []
    for fct in b423["B=0"]["scan"]:
        r = [float(fct)]
        for sec in SECS:
            r.append(b423[sec]["scan"][fct]["E_R_minus_E0"]["mean"])
            r.append(b424[sec]["scan"][fct]["E_R_minus_E0"]["mean"])
        rows.append(r)
    ser = []
    for lat, bb in (("2x3", b423), ("2x4", b424)):
        for sec, cc in (("B=0", "var(--s1)"), ("B=1", "var(--s2)")):
            ser.append({"name": f"{lat} {sec}", "color": cc, "dash": "6 4" if lat == "2x4" else None,
                        "pts": [[float(f_), v["E_R_minus_E0"]["mean"]] for f_, v in bb[sec]["scan"].items()]})
    out.append(test("B4", "Time-step scan", "Vary the time step Delta t around pi / W_B (W_B = spread of the sector spectrum).",
                    {"2x3": "noiseless done (product formula); noisy not done", "2x4": "noiseless done (product formula); noisy not done"},
                    [table([col("Delta t / (pi / W_B)", "f2"), col("2x3 B=0", "e2"), col("2x4 B=0", "e2"), col("2x3 B=1", "e2"), col("2x4 B=1", "e2")], rows,
                           cap="B4. E_R - E_0 (mean over seeds: 20 at 2x3, 5 at 2x4) at the plan shots, noiseless product formula, for time steps that are multiples of pi / W_B.", src=[F + "methods_b4.json", F4 + "methods_b4.json"], id="b4"),
                     {"t": "chart", "id": "b4c", "title": "B4: E_R - E_0 against the time step (dashed = 2x4)", "xlabel": "Delta t / (pi / W_B)", "ylabel": "E_R - E_0", "series": ser, "logy": True, "logx": True},
                     p("pi / W_B is the anti-aliasing choice of the theory, not the sampling optimum: at fixed shots a longer step (about 1.5 to 2 times) is better at both lattices.")],
                    notdone={"noisy": "needs class A circuits at other angles; only the angle pi / W_B exists as circuits"}))
    # ---------------------------------------------------------------------- B5
    b523, b524 = J(F + "methods_b5.json"), J(F4 + "methods_b5.json")
    rows = []
    for lat, bb in (("2x3", b523), ("2x4", b524)):
        for sec in SECS:
            r = bb[sec]
            rows.append([lat, sec, r["dim"], r["S_shannon_nat"], r["N_eff"], r["S99_size"], r["S999_size"], r["S9999_size"], r["top_weights"][0]])
    t1 = table([col("lattice"), col("sector"), col("sector dimension", "i"), col("Shannon entropy S (nats)", "f3"), col("N_eff = e^S", "f2"), col("|S99|", "i"), col("|S99.9|", "i"), col("|S99.99|", "i"), col("largest weight", "f3")], rows,
               cap="B5. Sparsity of the exact ground state: the smallest number of basis states carrying 99 %, 99.9 % and 99.99 % of the weight.", src=[F + "methods_b5.json", F4 + "methods_b5.json"], id="b5")
    sizes = ("50", "100", "200", "300", "500", "1000", "2000")
    rows = []
    for lat, bb in (("2x3", b523), ("2x4", b524)):
        for sec in SECS:
            c = bb[sec]["probability_ordered_curve"]
            rows.append([lat, sec] + [c[s]["E_R_minus_E0"] if s in c else None for s in sizes])
    t2 = table([col("lattice"), col("sector")] + [col(f"{s} states", "e2") for s in sizes], rows,
               cap="B5. E_R - E_0 when the subspace is the n most probable states of the exact ground state (the paper's ideal ordering). A dash = not computed for that size.", src=[F + "methods_b5.json", F4 + "methods_b5.json"], id="b5b")
    out.append(test("B5", "Sparsity of the exact ground state", "Compute N_eff = e^S, the cumulative weight and |S99.9| from the exact ground state.",
                    {"2x3": "done (exact)", "2x4": "done (exact)"}, [t1, t2,
                    p("The ground state is sparse, but reaching an error of 1e-3 needs many times N_eff states. The estimate k >~ N_eff of the source paper is a necessary condition only; SKQD's sampled subspaces are within a small factor of the ideal ordering at equal size.")]))
    # ---------------------------------------------------------------------- B6
    b623, b624 = J(F + "methods_b6.json"), J(F4 + "methods_b6.json")
    rows = []
    for lat, bb in (("2x3", b623), ("2x4", b624)):
        for sec in SECS:
            r = bb[sec]["noiseless_plan"]
            sk = ph(lat, "noiseless", sec)["point"]["E_R_minus_E0"]
            rows.append([lat, sec, r["shots"], ms(r["E_R_minus_E0"]), r["size"]["mean"], sk, r["E_R_minus_E0"]["mean"] / sk])
    out.append(test("B6", "Ideal-sampling upper bound", "Sample directly from the exact ground state and diagonalize in the sampled subspace.",
                    {"2x3": "done (exact)", "2x4": "done (exact)"},
                    [table([col("lattice"), col("sector"), col("shots", "i"), col("ground-state sampling, E_R - E_0 (mean ± sd)"), col("mean |B|", "f0"), col("noiseless SKQD at the same shots", "e2"), col("ratio (ideal sampling / SKQD)", "f1")], rows,
                           cap="B6. Seeds: 20 at 2x3, 8 at 2x4.", src=[F + "methods_b6.json", F4 + "methods_b6.json", P23, P24], id="b6"),
                     p("Sampling the exact ground state is several times worse than SKQD at equal shots, so it is not an upper bound here: the ground-state distribution is dominated by one or two states, while the time-evolved Krylov states spread probability over the tail that the Ritz vector needs.")]))
    # ---------------------------------------------------------------------- B7
    def pts3(d, key):
        items = list(d.items())
        pick = [items[0], items[len(items) // 2], items[-1]]
        res = []
        for k, v in pick:
            x = v.get("unique", v.get("unique_accepted"))
            x = x["mean"] if isinstance(x, dict) else x
            res.append(f"{int(k):,} shots → {x:.0f}")
        return res
    rows = []
    for lat, pre in (("2x3", F + "methods_b7.json"), ("2x4", F4 + "methods_b7.json")):
        b7 = J(pre)
        for sec in SECS:
            r = b7[sec]
            for nm, key, dd in (("noiseless", "unique", r.get("noiseless_classA", r.get("noiseless"))),
                                ("H2-2", "unique_accepted", r["quantinuum_h2_2"]), ("Helios-1", "unique_accepted", r["quantinuum_helios_1"]),
                                ("ideal ground-state sampling", "unique", r["ideal_ground_state_sampling"])):
                keyx = key
                rows.append([lat, sec, nm] + pts3(dd, keyx) + [r["sector_dim"]])
    out.append(test("B7", "Unique states versus shots", "How many distinct basis states the shots find, as the total number of shots grows.",
                    {"2x3": "done, noiseless and noisy simulation", "2x4": "done, noiseless and noisy simulation"},
                    [table([col("lattice"), col("sector"), col("data"), col("first point"), col("middle point"), col("last point"), col("sector dimension", "i")], rows,
                           cap="B7. Distinct basis states (accepted states for the noisy data; references not counted) against total shots, at three points of each series (the shots grow along the plan by factors of 2).", src=[F + "methods_b7.json", F4 + "methods_b7.json"], id="b7"),
                     p("SKQD circuits explore more distinct states per shot than ground-state sampling; the noisy runs reach about as many distinct accepted states per shot as the noiseless ones, because faulty shots that still decode into the sector add states.")]))
    # ---------------------------------------------------------------------- B8 and B9
    b823, b824 = J(F + "methods_b8b9.json"), J(F4 + "methods_b8b9.json")
    rows = []
    for lat, bb in (("2x3", b823), ("2x4", b824)):
        for sec in SECS:
            r = bb[sec]
            s99, s999 = r["B8_bound_per_krylov_state"]["S99"], r["B8_bound_per_krylov_state"]["S999"]
            rows.append([lat, sec, r["dE1"], r["gamma0_sq_best"], s99["smallest_d_with_finite_bound"] or "never (d < 5000)", (s99.get("min_bound_over_d") or {}).get("M"),
                         s999["smallest_d_with_finite_bound"] or "never (d < 5000)", (s999.get("min_bound_over_d") or {}).get("M")])
    out.append(test("B8", "Theoretical shot bound against our shot plan", "Evaluate the sample bound M >= d^2 log(L / eta) / (|gamma_0|^2 beta) of arXiv:2501.09702 with our numbers (eta = 0.05).",
                    {"2x3": "done (formula)", "2x4": "done (formula)"},
                    [table([col("lattice"), col("sector"), col("gap E_1 - E_0", "e3"), col("|gamma_0|^2 of the best reference", "f3"), col("smallest d with a finite bound (L = |S99|)"), col("smallest bound over d (shots per Krylov state)", "e2"), col("smallest d (L = |S99.9|)"), col("smallest bound over d", "e2")], rows,
                           cap="B8. The theorem needs d to be large enough that its error term is below the weight of the L-th state.", src=[F + "methods_b8b9.json", F4 + "methods_b8b9.json"], id="b8"),
                     p("The worst-case guarantee is vacuous for the d = 5 used here: the bound exists only for far larger d (or never, at B = 1 with its small gap) and then asks for very many shots per state. The theorem is for exact evolution from one reference; our circuits are single coarse steps from several references.")]))
    rows = []
    for lat, bb in (("2x3", b823), ("2x4", b824)):
        for sec in SECS:
            for dev in ("quantinuum_h2_2", "quantinuum_helios_1"):
                v = bb[sec]["B9"][dev]
                ds = v.get("d_star_coarse_circuits_measured")
                cf = v.get("d_star_counterfactual")
                rows.append([lat, sec, DISP[dev], v["lambda_fit_analytic"], v["lambda_fit_measured"], rng_(v["lambda_fit_measured_ci95"], "f3"),
                             ds["d_star"] if ds else "none (lambda >= 1)", cf["d_star"] if cf else None, "reference-hit fraction f_hit" if lat == "2x3" else "fault-free fraction"])
    out.append(test("B9", "Best Krylov depth under noise", "Survival per evolution step lambda from our clean fraction, then the optimal depth d* of arXiv:2609.05957 Eq. 9.",
                    {"2x3": "done (analytic + measured)", "2x4": "done (analytic + measured)"},
                    [table([col("lattice"), col("sector"), col("device"), col("lambda, analytic clean fraction", "f4"), col("lambda, measured", "f4"), col("95 % range", "rng"), col("d* from the measured lambda", "f1"), col("d* if each step repeated (counterfactual)", "f1"), col("measured survival used")], rows,
                           cap="B9. lambda = growth factor of the survival per Krylov index k (the circuits are one coarse step for every k, so it should be 1). The d* columns are formal; every 95 % range contains 1, so the survival does not measurably fall with k.", src=[F + "methods_b8b9.json", F4 + "methods_b8b9.json"], id="b9"),
                     p("There is no measurable exponential depth penalty for these circuits, so Eq. 9 has no finite optimum for them. The 2x3 numbers use the reference-hit fraction (workstream F); the 2x4 numbers use the directly counted fault-free fraction of the trajectory samples, which is the cleaner quantity.")]))
    # ---------------------------------------------------------------------- B10
    rows = []
    for lat, pre in (("2x3", F + "b10_repair.json"), ("2x4", F4 + "methods_b10.json")):
        b = J(pre)
        for dev in ("quantinuum_h2_2", "quantinuum_helios_1"):
            for sec in SECS:
                r = b[f"{dev}|{sec}"]
                c = r["counts"]
                rows.append([lat, sec, DISP[dev], c["rejected"], c["repaired"], r["rejection"]["size"], r["repair"]["size"], r["rejection"]["E_R_minus_E0"], r["repair"]["E_R_minus_E0"],
                             r["rejection"]["E_R_minus_E0"] / r["repair"]["E_R_minus_E0"]])
    out.append(test("B10", "Repairing rejected shots with Gauss's law", "Treat Gauss-law violations as error flags and repair the shot instead of rejecting it.",
                    {"2x3": "done (distance-1 repair, noisy)", "2x4": "done (distance-1 repair, noisy)"},
                    [table([col("lattice"), col("sector"), col("device"), col("rejected shots", "i"), col("repaired shots", "i"), col("|B| with rejection", "i"), col("|B| with repair", "i"), col("E_R - E_0, rejection", "e2"), col("E_R - E_0, repair", "e2"), col("improvement factor", "f2")], rows,
                           cap="B10. Rule (the author's own construction, not the matching + neural decoder of the source): a rejected shot is repaired iff exactly one of its single-bit flips is a codeword of the target sector. Same shots as the plan point.", src=[F + "b10_repair.json", F4 + "methods_b10.json"], id="b10"),
                     p("Repair can only enlarge the subspace, so it lowers E_R at the same shots and never breaks the variational bound; a wrong repair costs only classical work. The neural decoder of the source was not reproduced at either lattice.")],
                    notdone={"neural decoder": "not reproduced (distance-1 rule only)"}))
    # ---------------------------------------------------------------------- B11
    b11 = J(F + "methods_b11.json")
    b11_4 = J(F4 + "methods_b11.json")
    rows = []
    for dev in ("quantinuum_h2_2", "quantinuum_helios_1"):
        v = b11[dev]
        for sec in SECS:
            rows.append(["2x3", DISP[dev], sec, v["classA"]["f_mean_k_le_4"], v["classB"]["f_mean_k_le_4"], v["shot_factor_vs_classA"]["classB"],
                         v["classA"]["noisy_plan_point_from_file"][sec]["E_R_minus_E0"], v["classB"]["noisy_plan_point_from_file"][sec]["E_R_minus_E0"],
                         v["classA"]["equal_shots_as_classA_plan"][sec]["E_R_minus_E0"], v["classB"]["equal_shots_as_classA_plan"][sec]["E_R_minus_E0"]])
        w = b11_4[dev]
        for sec in SECS:
            rows.append(["2x4", DISP[dev], sec, w["mean_f_gate_k_le_4"]["classA"], w["mean_f_gate_k_le_4"]["classB"], w["shots_relative_to_classA"]["classB"],
                         w[sec]["own_plan"]["classA"]["E_R_minus_E0"], w[sec]["own_plan"]["classB"]["E_R_minus_E0"],
                         w[sec]["equal_shots"]["classA"]["E_R_minus_E0"], w[sec]["equal_shots"]["classB"]["E_R_minus_E0"]])
    fro = []
    for dev in ("quantinuum_h2_2", "quantinuum_helios_1"):
        v = b11[dev]
        fro.append(["2x3", DISP[dev], v["frozen"]["n_2q_native_mean"], v["frozen"]["f_mean_k_le_4"], v["shot_factor_vs_classA"]["frozen"]])
    out.append(test("B11", "Does compression pay off in shots?", "Class A against class B (and the uncompressed frozen circuits) with the shot-saving criterion of arXiv:2609.05957.",
                    {"2x3": "done: class A, class B, frozen (noisy simulation)", "2x4": "done: class A against class B; frozen circuits not sampled at 2x4"},
                    [table([col("lattice"), col("device"), col("sector"), col("clean fraction f, class A", "f3"), col("clean fraction f, class B", "f3"), col("shots of B relative to A (f_A / f_B)", "f3"),
                            col("own plan: A, E_R - E_0", "e2"), col("own plan: B", "e2"), col("equal shots: A", "e2"), col("equal shots: B", "e2")], rows,
                           cap="B11. Clean fraction f = probability a shot has no fault (class A / class B circuits, mean over the k <= 4 circuits). Own plan: each family at its own shot plan (the plans target equal expected clean shots, so they are not an equal-cost comparison). Equal shots: the same number of shots per circuit for both families (the smaller plan of the two). 2x3 own-plan values come from the old campaign's noisy_skqd.json.",
                           src=[F + "methods_b11.json", F4 + "methods_b11.json"], id="b11"),
                     table([col("lattice"), col("device"), col("two-qubit gates of the frozen circuit", "f0"), col("clean fraction f of the frozen circuit", "f4"), col("shots relative to class A (f_A / f)", "f2")], fro,
                           cap="B11. The uncompressed frozen 2x3 circuits (analytic clean fraction; no frozen 2x4 samples exist). The frozen 2x4 syntax check was blocked (see the hardware section).", src=[F + "methods_b11.json"]),
                     p("Class B needs fewer shots than class A by exactly the ratio of clean fractions, which is the saving the criterion predicts for gate reductions without loss of exactness. At equal shots the energy gap between the classes is smaller than the shot ratio suggests, because faulty shots that still decode into the sector add states to the subspace.")]))
    # ---------------------------------------------------------------------- B12
    rows = []
    for lat, pre in (("2x3", F + "methods_b12.json"), ("2x4", F4 + "methods_b12.json")):
        b = J(pre)
        for sec in SECS:
            for name in NAMES:
                lit = b[sec][f"{name}|literal_2^20"] if lat == "2x3" else b[sec][f"{name}|literal_2^n_data"]
                var = b[sec][f"{name}|my_variant_sector_size"]
                unf = b[sec][f"{name}|unfiltered"]
                rows.append([lat, sec, DISP[name], unf["E_R_minus_E0"], lit["kept"], lit["E_R_minus_E0"], var["kept"], var["E_R_minus_E0"]])
    out.append(test("B12", "Dropping rarely seen bit strings", "Laplace-corrected frequencies p_i = (s_i + 1) / (n + 2^N); discard strings consistent with zero (arXiv:2510.26951 Eq. 17).",
                    {"2x3": "done, noiseless and noisy simulation", "2x4": "done, noiseless and noisy simulation"},
                    [table([col("lattice"), col("sector"), col("data"), col("no filter: E_R - E_0", "e2"), col("literal 2^N: strings kept", "i"), col("literal: E_R - E_0", "e2"), col("variant (2^N replaced by sector size): strings kept", "i"), col("variant: E_R - E_0", "e2")], rows,
                           cap="B12. Normal-approximation 95 % interval (the author's reading, the paper gives no confidence level), applied per circuit. The literal 2^N keeps almost nothing, so the subspace falls back to the references.", src=[F + "methods_b12.json", F4 + "methods_b12.json"], id="b12"),
                     p("The filter is harmful for SKQD: every extra in-sector state can only lower E_R, and the gauge-law decoder already removes the garbage the filter was meant for.")]))
    # ---------------------------------------------------------------------- B13
    rows = []
    for lat, pre in (("2x3", F + "methods_b13.json"), ("2x4", F4 + "methods_b13.json")):
        b = J(pre)
        for sec in SECS:
            for var, lab in (("single_ref_d5", "single reference, d = 5"), ("all_refs_k0_4", "all references, k = 0..4")):
                v = b[sec][var]
                rows.append([lat, sec, lab, v["d"], v["shots_per_real_number"], v["KQD_noiseless_E_minus_E0"], ms(v["KQD_noisy_E_minus_E0"], 2, 1), v["KQD_below_E0_fraction"], ms(v["SKQD_same_budget"]["E_R_minus_E0"])])
    out.append(test("B13", "SKQD versus KQD at a fixed shot budget", "Krylov quantum diagonalization (projected H and overlap matrix from expectation values) against SKQD with the same total shots.",
                    {"2x3": "done, noiseless states + shot-noise model (author's construction)", "2x4": "done, noiseless states + shot-noise model (author's construction)"},
                    [table([col("lattice"), col("sector"), col("Krylov basis"), col("d", "i"), col("shots per estimated number", "f2"), col("KQD noiseless, E - E_0", "e2"), col("KQD with shot noise (mean ± sd)"), col("fraction below E_0", "f3"), col("SKQD, same budget (mean ± sd)")], rows,
                           cap="B13. Budget = the noiseless SKQD plan total. KQD noise model: Gaussian error 1/sqrt(M) on each real number estimated (optimistic for H, whose elements need a term decomposition); overlap-matrix eigenvalues below 3/sqrt(M) dropped. 200 noise draws; SKQD: 20 seeds (2x3) or 8 seeds (2x4).", src=[F + "methods_b13.json", F4 + "methods_b13.json"], id="b13"),
                     p("Even without shot noise, KQD in the span of a few Krylov states is worse than SKQD's sampled subspace; with shot noise at this budget it is far worse and can fall below E_0 (it is not variational). SKQD is better at fixed shots, at both lattices.")]))
    # ---------------------------------------------------------------------- B14
    rows = []
    for lat, pre in (("2x3", F + "b14_nn.json"), ("2x4", F4 + "methods_b14.json")):
        b = J(pre)
        for obs, lab in (("E_R", "E_R"), ("stagg_R", "staggered occupation")):
            m = b["models"][obs]
            rows.append([lat, lab, m["max_abs_nn_minus_exact"], m["max_abs_spline_minus_exact"], m["max_abs_skqd_minus_exact"], b.get("shots_per_circuit", None)])
    out.append(test("B14", "Learn observables across g^2 with a neural network", "Train a small network on SKQD results at several g^2 and predict held-out g^2 (author's small version, B = 0, noiseless, product formula).",
                    {"2x3": "done, noiseless (product formula)", "2x4": "done, noiseless (product formula)"},
                    [table([col("lattice"), col("observable"), col("network: max |error| on the held-out g^2", "e3"), col("cubic spline: max |error|", "e3"), col("direct SKQD at that g^2: max |error|", "e3"), col("shots per circuit", "i")], rows,
                           cap="B14. Training g^2 = 1, 2, 3, 4, 6, 8; held-out g^2 = 1.5, 2.5, 3.5, 5. Shots per circuit: 267 at 2x3 (stored in the report), the noiseless plan's mean at 2x4. This is not the method of the source (57-115 qubits, measurement data).", src=[F + "b14_nn.json", F4 + "methods_b14.json"], id="b14"),
                     p("At 2x3 the learned curve is no better than running SKQD at the new point. At 2x4 the per-g^2 SKQD run is itself poorly converged at this small shot count, and the network smooths over its noise; interpolating a smooth one-parameter curve does not need a network either way.")],
                    notdone={"noisy": "class A circuits exist at g^2 = 4 only; no noisy run"}))
    return out


# ================================================================================================ OTHER ENCODINGS
def build_other():
    recs = skqd_records()
    rows = []
    srcs = ["explain/data/skqd_shots.json", F4 + "other_encodings.json"]
    order = ["dupflux_classA", "dupflux_classB", "spinnet_m7", "lsh_m7", "twelve_m7"]
    for lat in LATS:
        for fam in order:
            for sec in SECS:
                r = [lat, FAM[fam], sec]
                for setting in NAMES:
                    lst = [x for x in recs.get((lat, sec, setting), []) if x["family"] == fam]
                    if setting == "noiseless":
                        a = [x for x in lst if x["series"] == "noiseless"]
                        lst = a or lst
                    if lst:
                        x = lst[0]
                        r.append(cell(x["err"], "e2", f"{x['shots']:,} shots, |B| {x['size']}"))
                    else:
                        r.append(cell(None, None, "no sample" if setting != "noiseless" else "not computed"))
                rows.append(r)
    t1 = table([col("lattice"), col("encoding / circuit family"), col("sector"), col("noiseless", "e2"), col("H2-2 noisy simulator", "e2"), col("Helios-1 noisy simulator", "e2")], rows,
               cap="E_R - E_0 at each cell's full shot plan (k <= 4 circuits, role 'plan'). Noiseless: dupflux from the compressed_noiseless_v1 plan; spin network and LSH from the campaign's noiseless samples; twelve m7 has no noiseless sample (not a unit codec; its noiseless run was not analysed). twelve m7 and LSH 2x4 are analysed here for the first time from results/d/samples (twelve: the overlap rule of five_encodings, a string decodes to every label with non-zero overlap).", src=srcs, id="other_E")
    # gate counts and clean fractions
    c = J("explain/data/skqd_costs.json")
    cells = [x["id"] for x in c["cells"]]
    rows = []
    for lat in LATS:
        for cid in cells:
            if not cid.endswith(lat):
                continue
            fam = re.sub(r"_v2", "", cid[:-4])
            for sec in SECS:
                cn = c["counts"][cid][sec]
                sh = c["shots"][cid][sec]["devices"]
                rr = [lat, FAM[fam], sec, cn["logical_n_2q"]["mean"], cn["cx"]["mean"]]
                for dev in c["plan_devices"]:
                    d = sh[dev]
                    rr.append(cell(d["min_f"], "e2", f"{d['N_noisy']:.2e} shots" if d["N_noisy"] > 1e9 else f"{d['N_noisy']:,} shots", cls=None if d["usable"] else "bad"))
                rows.append(rr)
    DEVN = {"quantinuum_h2_2": "H2-2", "quantinuum_helios_1": "Helios-1", "ionq_forte": "IonQ Forte", "ionq_tempo": "IonQ Tempo", "ibm_heron_r2_fez": "IBM Heron r2 (fez)", "ibm_heron_r3_boston": "IBM Heron r3 (boston)"}
    t2 = table([col("lattice"), col("encoding / circuit family"), col("sector"), col("logical two-qubit gates per circuit (mean)", "f0"), col("CX after an all-to-all transpile (mean)", "f0")] + [col(DEVN[d] + ": worst clean fraction f", "e2") for d in c["plan_devices"]], rows,
               cap="Gate counts and clean fractions per circuit family and device (analytic, from the device models; worst f over the k <= 4 circuits). Under each f the noisy shot plan N / f. Red = not usable (N / f above the usability limit). Only H2-2 and Helios-1 are simulated with noise; the other devices' clean fractions are too small.",
               src=["explain/data/skqd_costs.json"], id="other_cost")
    return [t1, t2]


# ================================================================================================ HARDWARE
def build_hw():
    k1 = J("validation/K1_2x3_fpilot.json")["data"]
    k0 = J("validation/K0_2x3_2x4.json")["data"]
    out = []
    pooled = k1["pooled"]
    d = k1["decision"]
    TRACE.append(("validation/K1_2x3_fpilot.json", ("data", "pooled", "reference_hits"), pooled["reference_hits"]))
    rows = [
        ["K0_2x3_2x4 (model verdict, no QPU time)", "ibm_kingston (Heron), routed", "2x3", "model", f"{k0['2x3']['committed']['n_cz']:,} CZ on {k0['2x3']['committed']['n_active_qubits']} qubits; two-qubit-only ceiling f <= {E(k0['2x3']['committed']['f_ceiling_2q'], 2)}", "NO-GO (a model verdict, not a measurement)", "validation/K0_2x3_2x4.json; reports/K0_2x3_ibm_heron_nogo.md"],
        ["K0_2x3_2x4 (model verdict, no QPU time)", "ibm_fez (Heron), routed", "2x4", "model", f"{k0['2x4']['committed']['routed_fakefez']['n_cz']:,} CZ; ceiling f <= {E(k0['2x4']['committed']['routed_fakefez']['f_ceiling_2q'], 1)}", "NO-GO (a model verdict, not a measurement)", "validation/K0_2x3_2x4.json"],
        ["K1_2x3_fpilot (hardware)", "ibm_kingston", "2x3", f"2 circuits, {pooled['shots'] // 2:,} shots each, job {k1['live']['job_ids'][0]}", f"{pooled['reference_hits']} reference hits against {Fx(pooled['expected_from_garbage'], 3)} expected from garbage; accepted {k1['circuits']['B0_ref117_k1']['accepted']} and {k1['circuits']['B1_ref29_k1']['accepted']} of {k1['circuits']['B0_ref117_k1']['shots']:,}; QPU use {k1['live']['usage_s']:.0f} s",
         f"{d['decision']}: f_hat_ideal = {E(d['f_hat_ideal'], 2)} (95 % upper end {E(d['f_hat_ideal_95'][1], 2)}); the preregistered GO-B threshold is {E(d['thresholds']['GO-B'], 0)}", "validation/K1_2x3_fpilot.json; reports/K1_2x3_fpilot.md"],
    ]
    out.append(table([col("run"), col("device"), col("lattice"), col("what was run"), col("result"), col("decision"), col("source")], rows,
                     cap="Real-device and device-model verdicts at 2x3 and 2x4 on IBM hardware. The K1 pilot is the only run that put 2x3 circuits on a QPU; it measured the clean-shot fraction, not an SKQD energy.", src=["validation/K0_2x3_2x4.json", "validation/K1_2x3_fpilot.json"], id="hw_ibm"))
    fam = [("2x3", "frozen", "data/hardware/quantinuum_sc_20261028/frozen_2x3"),
           ("2x3", "class A", "2x3_compression_using_ai_v1/hardware/quantinuum_sc_20261028/compressed_circuit_llm_2x3_classA"),
           ("2x3", "class B", "2x3_compression_using_ai_v1/hardware/quantinuum_sc_20261028/compressed_circuit_llm_2x3_classB"),
           ("2x4", "frozen (structured)", "data/hardware/quantinuum_sc_20261028/frozen_2x4"),
           ("2x4", "class A v1", "2x4_compression_using_ai_v1/hardware/quantinuum_sc_20261028/compressed_circuit_llm_2x4_classA"),
           ("2x4", "class B v1", "2x4_compression_using_ai_v1/hardware/quantinuum_sc_20261028/compressed_circuit_llm_2x4_classB"),
           ("2x4", "class A v2", "2x4_compression_using_ai_v1/hardware/quantinuum_sc_20261028/compressed_circuit_llm_2x4_classA_v2"),
           ("2x4", "class B v2", "2x4_compression_using_ai_v1/hardware/quantinuum_sc_20261028/compressed_circuit_llm_2x4_classB_v2")]
    rows = []
    srcs = []
    for lat, nm, path in fam:
        f = path + "/summary.json"
        s = J(f)
        srcs.append(f)
        if s.get("n_completed") in (0, None) and s.get("status") == "NOT RUN":
            rows.append([lat, nm, "H2-2SC", "blocked: circuit upload refused (HTTP 500, twice); 0 jobs", None, None, None])
        else:
            rows.append([lat, nm, s["device_name"], f"{s['n_completed']} of {s['n_jobs']} completed, {s['n_error']} errors, {s['n_all_zero']} all-zero results", s["total_sc_cost_hqc"], s["total_formula_hqc"], s["max_abs_sc_minus_formula"]])
    out.append(table([col("lattice"), col("circuit family"), col("device"), col("jobs"), col("checker cost, all jobs (HQC)", "f2"), col("package formula (HQC)", "f2"), col("largest |checker - formula| (HQC)", "e1")], rows,
                     cap="H2-2SC is Quantinuum's syntax checker: it compiles each circuit as H2-2 would and returns the cost the job would have, but runs nothing; every shot comes back all zeros. Charged: nothing (0 HQC, no hardware shots). 200 shots per job.", src=srcs, id="hw_sc"))
    out.append(note("<b>What does not exist.</b> No 2x4 hardware shot of any kind. No Quantinuum or IonQ hardware shot at 2x3 or 2x4 (the H2-2SC jobs are syntax checks that return zeros). No IBM hardware SKQD sample at 2x3 or 2x4: the one 2x3 QPU job (K1) measured a clean-shot fraction and found none. The 2x2 hardware runs (ibm_fez, ibm_kingston, H2-2SC and Helios-1SC) are on their own page: <a href=\"hw_2x2_runs.html\">hw_2x2_runs.html</a>.", "todo"))
    return out


# ================================================================================================ VQE: Perlmutter runs, HC compression
PMI = H + "perlmutter/import/"
H5S = H + "noisy/h5_summary.json"
HCL = S + "compress_h/levels/"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hc_levels  # noqa: E402  (round discovery only; numbers are read and traced below)
HC_ALL = hc_levels.committed_rounds()      # every committed level record
HC_ROUNDS = (0, hc_levels.latest_round())  # the panel's default comparison: baseline against the newest committed round


def HRF(r):
    return HCL + f"round-{r:02d}.json"
HC_PLAN = S + "notes/PLAN-HC-vqe-compression.md"


_memo = {}


def vqe_perlmutter():
    if "pm" not in _memo:
        _memo["pm"] = _vqe_perlmutter()
    return _memo["pm"]


def _vqe_perlmutter():
    """The Perlmutter runs of step H6 and the N4 doubling, read from the import records, h5_summary.json and the cell files."""
    ver = [J(PMI + "verify.json"), J(PMI + "verify_n4.json")]
    bit = [J(PMI + "bitcheck.json"), J(PMI + "bitcheck_n4.json")]
    h5 = J(H5S)
    pmj = h5["perlmutter"]["jobs"]
    jobs = []
    for v, vf in zip(ver, ("verify.json", "verify_n4.json")):
        for rid, q in v["requests"].items():
            TRACE.append((PMI + vf, ("requests", rid, "node_hours"), q["node_hours"]))
            TRACE.append((H5S, ("perlmutter", "jobs", rid, "trajectories"), pmj[rid]["trajectories"]))
            jobs.append({"request": rid, "job": q["job"], "slurm_state": q["slurm_state"], "exit_code": q["exit_code"], "sha256_ok": q["sha256_ok"],
                         "node_hours": q["node_hours"], "chunks": q["manifest_chunks"], "trajectories": pmj[rid]["trajectories"],
                         "thread_hours": pmj[rid]["thread_hours"], "job_matches_h5_summary": pmj[rid]["job"] == q["job"], "src": PMI + vf})
    TRACE.append((H5S, ("perlmutter", "node_hours_total"), h5["perlmutter"]["node_hours_total"]))
    cells = []
    for rel in h5["perlmutter"]["cells"]:
        rel = S + rel
        c = J(rel)
        n4 = c["checks"]["N4"]
        for key in ("E_PS_minus_E0", "se_E_PS", "Y", "P0", "N_f", "n_2q"):
            TRACE.append((rel, (key,), c[key]))
        cells.append({"device": c["device"], "sector": c["sector"], "variant": c["variant"], "L": c["L"], "n_2q": c["n_2q"], "N_f": c["N_f"],
                      "E_PS_minus_E0": c["E_PS_minus_E0"], "se": c["se_E_PS"], "Y": c["Y"], "P0": c["P0"], "N4": n4["status"], "N4_limit": n4["tolerance"],
                      "N5": c["checks"]["N5"]["status"], "N7": c["checks"]["N7"]["status"], "complete": c["status"] == "COMPLETE", "src": rel})
    return {"jobs": jobs, "node_hours_total": h5["perlmutter"]["node_hours_total"], "merged_date": h5["perlmutter"]["merged_date"],
            "verify_status": [v["status"] for v in ver], "chunks_imported": [v["chunks_imported"] for v in ver], "chunks_planned": [v["chunks_planned"] for v in ver],
            "tiling_ok": all(t["tiles"] for v in ver for t in v["tiling"].values()),
            "desktop_agreement_ok": all(a["P0_identical"] and a["clean_identical"] for v in ver for a in v["agreement_with_desktop_chunks"].values()),
            "bitcheck_rows": [len(b["rows"]) for b in bit], "bitcheck_identical": all(r["all_identical"] for b in bit for r in b["rows"]),
            "cells": cells, "h5_status": h5["status"], "cells_total": h5["cells_total"], "cells_ok": h5["cells_ok"],
            "sources": [PMI + "verify.json", PMI + "verify_n4.json", PMI + "bitcheck.json", PMI + "bitcheck_n4.json", H5S]}


def hc_available_rounds():
    return sorted(int(m.group(1)) for f in os.listdir(os.path.join(ROOT, HCL)) for m in [re.match(r"round-(\d+)\.json$", f)] if m)


def hc_compression():
    """Cost key [two-qubit gates, two-qubit depth, one-qubit gates] of every unit after every committed round; the
    default comparison is round 0 against the newest committed round (HC_ROUNDS)."""
    RL = HC_ROUNDS[1]
    lv = {r: J(HRF(r)) for r in HC_ALL}
    tol = J(H + "compare/vqe_vs_skqd.json")["small_angle_finding"]["x1_tolerance_HC"]
    out = {"rounds": list(HC_ROUNDS), "all_rounds": list(HC_ALL), "available_rounds": hc_available_rounds(), "x1_tolerance": tol,
           "sources": [HRF(0), HRF(RL), HCL + "round-NN.json (every committed round, for the round selector)", H + "compare/vqe_vs_skqd.json (small_angle_finding.x1_tolerance_HC)"],
           "cost_key_labels": ["two-qubit gates", "two-qubit depth", "one-qubit gates"],
           "later_rounds_present": [r for r in hc_available_rounds() if r > max(HC_ROUNDS)],
           "later_rounds_missing": [r for r in range(max(HC_ROUNDS) + 1, 6) if r not in hc_available_rounds()],
           "plan_last_round": 5, "plan_last_round_source": HC_PLAN + " (row HC5: 'rounds 1..5')", "encodings": {}}
    for enc in ("dupflux", "spinnet"):
        units = []
        for name in lv[0]["level"][enc]:
            aa = {r: lv[r]["level"][enc][name]["after"] for r in HC_ALL}
            for r in HC_ALL:
                for i in range(3):
                    TRACE.append((HRF(r), ("level", enc, name, "after", "cost_key", i), aa[r]["cost_key"][i]))
                TRACE.append((HRF(r), ("level", enc, name, "after", "X1_max_error"), aa[r]["X1_max_error"]))
                TRACE.append((HRF(r), ("level", enc, name, "after", "valid"), aa[r]["valid"]))
            a0, aL = aa[0], aa[RL]
            units.append({"unit": name, "kind": name.split()[0], "key0": a0["cost_key"], "keyL": aL["cost_key"],
                          "pct": [100.0 * (b - a) / a for a, b in zip(a0["cost_key"], aL["cost_key"])],
                          "X1_0": a0["X1_max_error"], "X1_L": aL["X1_max_error"], "valid0": a0["valid"], "validL": aL["valid"],
                          "keys": {str(r): aa[r]["cost_key"] for r in HC_ALL}, "X1": {str(r): aa[r]["X1_max_error"] for r in HC_ALL},
                          "valid": {str(r): aa[r]["valid"] for r in HC_ALL}})
        out["encodings"][enc] = units
    return out


# ------------------------------------------------------------------------------------------------ VQE on the compressed circuits
# The H5 noisy VQE rerun on the frozen compressed circuit set hc_v1 (same angles, same noise model, same estimator as the
# original H5 run; only the circuits differ).  Read only.  The best-cell rule is the one recorded in vqe_vs_skqd.json
# (vqe_noisy_best.*.overall.rule: lowest E_PS - E0 among COMPLETE cells); the ground-state-only variant uses the
# file's ground_state_only_rule (cells whose angles hold the partner state excluded; holds_partner_state is taken from
# vqe_vs_skqd.json vqe_noisy_cells for the same encoding / lattice / device / sector / variant / mode / L, i.e. the same
# angles case, because the compressed cells reuse the original angles: checked in checks()).
HCV = H + "noisy_hc_v1/"
HCV_SUM = HCV + "h5_summary.json"
HCV_DEVS = ("quantinuum_h2_2", "quantinuum_helios_1")


def _ckey(c):
    return (c["encoding"], c["lattice"], c["device"], c["sector"], c["variant"], c["mode"], c["L"])


def _best_of(cells, complete_of, partner_of, ground_only):
    """Lowest E_PS - E0 among complete cells (optionally only those whose angles hold the ground state)."""
    cc = [c for c in cells if complete_of(c) and not (ground_only and partner_of(c))]
    return min(cc, key=lambda c: c["E_PS_minus_E0"]) if cc else None


def vqe_hc_data():
    if "hcv" in _memo:
        return _memo["hcv"]
    VQ = H + "compare/vqe_vs_skqd.json"
    vq = J(VQ)
    summ = J(HCV_SUM)
    orig, oidx = {}, {}
    for i, c in enumerate(vq["vqe_noisy_cells"]):
        orig[_ckey(c)] = c
        oidx[_ckey(c)] = i
    files = []
    for dp, _dn, fn in os.walk(os.path.join(ROOT, HCV, "cells")):
        files += [os.path.relpath(os.path.join(dp, f), ROOT) for f in fn if f.endswith(".json")]
    files.sort()
    hc = []
    for rel in files:
        c = dict(J(rel))
        c["_rel"] = rel
        hc.append(c)
    partner = lambda c: orig[_ckey(c)]["holds_partner_state"]
    rows = []
    for lat in LATS:
        for sec in SECS:
            for dev in HCV_DEVS:
                key = f"{lat}|{dev}|{sec}"
                nb = vq["vqe_noisy_best"][key]
                sel = lambda lst: [c for c in lst if c["lattice"] == lat and c["device"] == dev and c["sector"] == sec]
                sk = ph(lat, dev, sec)["point"]["E_R_minus_E0"]
                TRACE.append((PH[lat], ("datasets", f"{dev}|{sec}", "point", "E_R_minus_E0"), sk))
                r = {"lat": lat, "sec": sec, "dev": dev, "skqd": sk, "skqd_src": f"{PH[lat]}#datasets/{dev}|{sec}/point/E_R_minus_E0"}
                for tag, okey in (("all", "overall"), ("gs", "overall_ground_state_only")):
                    o = nb[okey]
                    TRACE.append((VQ, ("vqe_noisy_best", key, okey, "E_PS_minus_E0"), o["E_PS_minus_E0"]))
                    TRACE.append((VQ, ("vqe_noisy_best", key, okey, "se_E_PS"), o["se_E_PS"]))
                    b = _best_of(sel(hc), lambda c: c["status"] == "COMPLETE", partner, tag == "gs")
                    oc = orig[_ckey(b)]
                    for k in ("E_PS_minus_E0", "se_E_PS", "n_2q", "P0", "status", "circuits"):
                        TRACE.append((b["_rel"], (k,), b[k]))
                    for k in ("n_2q", "P0", "holds_partner_state"):
                        TRACE.append((VQ, ("vqe_noisy_cells", oidx[_ckey(b)], k), oc[k]))
                    # the same rule applied to the original cells (must reproduce the file's choice: checked in checks())
                    ob = _best_of(sel(vq["vqe_noisy_cells"]), lambda c: c["complete"], lambda c: c["holds_partner_state"], tag == "gs")
                    r[tag] = {"orig": {"E": o["E_PS_minus_E0"], "se": o["se_E_PS"], "cell": f"{o['encoding']} {o['variant']} L = {o['L']}", "n_2q": o["n_2q"],
                                       "partner": o["holds_partner_state"], "file": o["file"], "rule": o.get("rule"),
                                       "recomputed": {"file": ob["file"], "E": ob["E_PS_minus_E0"]}},
                              "hc": {"E": b["E_PS_minus_E0"], "se": b["se_E_PS"], "cell": f"{b['encoding']} {b['variant']} L = {b['L']}",
                                     "encoding": b["encoding"], "n_2q": b["n_2q"], "n_2q_orig_same_cell": oc["n_2q"], "P0": b["P0"], "P0_orig_same_cell": oc["P0"], "orig_same_cell_file": oc["file"],
                                     "partner": oc["holds_partner_state"], "angles_case": oc["angles_case"], "file": b["_rel"]},
                              "ratio_hc_over_skqd": b["E_PS_minus_E0"] / sk, "ratio_orig_over_hc": o["E_PS_minus_E0"] / b["E_PS_minus_E0"]}
                    TRACE.append((VQ, ("vqe_noisy_best", key, okey, "n_2q"), o["n_2q"]))
                r["n_cells"] = len(sel(hc))
                rows.append(r)
    for k in ("status", "cells_total", "cells_ok", "cells_present", "core_hours_used", "n6_inherited_core_hours", "circuits"):
        TRACE.append((HCV_SUM, (k,), summ[k]))
    TRACE.append((HCV_SUM, ("N6", "status"), summ["N6"]["status"]))
    TRACE.append((HCV_SUM, ("N6_mode",), summ["N6_mode"]))
    d = {"rows": rows, "cells": hc, "by_file": {c["_rel"]: c for c in hc}, "orig": orig, "summary": summ, "files": files, "VQ": VQ,
         "rule": vq["vqe_noisy_best"]["2x3|quantinuum_h2_2|B=0"]["overall"]["rule"],
         "gs_rule": vq["vqe_noisy_best"]["2x3|quantinuum_h2_2|B=0"]["ground_state_only_rule"]}
    _memo["hcv"] = d
    return d


def build_vqe_hc():
    if "vqe_hc_blocks" not in _memo:
        _memo["vqe_hc_blocks"] = _build_vqe_hc()
    return _memo["vqe_hc_blocks"]


def _build_vqe_hc():
    d = vqe_hc_data()
    VQ = d["VQ"]
    sm = d["summary"]
    rows, gsrows = [], []
    for r in d["rows"]:
        a = r["all"]
        o, c = a["orig"], a["hc"]
        rows.append([r["lat"], r["sec"], DISP[r["dev"]], cell(r["skqd"], "e2", cls="nw"),
                     cell(o["E"], "f4", f"± {Fx(o['se'], 4)}; {o['cell']}, {o['n_2q']:,} two-qubit gates"),
                     c["E"], c["se"], cell(c["cell"], cls="nw"), c["n_2q"], c["n_2q_orig_same_cell"],
                     "partner state" if c["partner"] else "ground state", a["ratio_hc_over_skqd"]])
        g = r["gs"]
        if g["hc"]["file"] != c["file"] or g["orig"]["file"] != o["file"]:
            og, cg = g["orig"], g["hc"]
            gsrows.append([r["lat"], r["sec"], DISP[r["dev"]], cell(r["skqd"], "e2", cls="nw"),
                           cell(og["E"], "f4", f"± {Fx(og['se'], 4)}; {og['cell']}, {og['n_2q']:,} two-qubit gates"),
                           cg["E"], cg["se"], cell(cg["cell"], cls="nw"), cg["n_2q"], cg["n_2q_orig_same_cell"], g["ratio_hc_over_skqd"]])
    src = [HCV_SUM, HCV + "cells/<encoding>/<lattice>/<device>/B<b>_<variant>_L<L>.json (" + str(len(d["files"])) + " files)", VQ, P23, P24]
    blocks = [h3("VQE on the compressed circuits (hc_v1)")]
    blocks.append(table([col("lattice"), col("sector"), col("device"), col("SKQD noisy", "e2", "SKQD noisy simulator, E_R - E_0"),
                         col("VQE, original circuits (optimistic for VQE)", "f4", "best noisy VQE cell on the original circuits (vqe_vs_skqd.json vqe_noisy_best overall), with its standard error, cell and two-qubit gates"),
                         col("VQE, compressed hc_v1 (optimistic for VQE)", "f4", "best noisy VQE cell on the compressed circuits hc_v1, same rule"), col("± se", "f4", "bootstrap standard error of E_PS"),
                         col("compressed cell"), col("two-qubit gates", "i", "two-qubit gates of the best compressed cell"), col("same cell, original", "i", "two-qubit gates of the same cell on the original circuits"),
                         col("angles hold", "s", "whether the noiseless angles of this cell hold the ground state or the near-degenerate partner state (vqe_vs_skqd.json vqe_noisy_cells holds_partner_state)"),
                         col("compressed / SKQD (optimistic for VQE)", "f0", "best compressed VQE error divided by the noisy SKQD error")], rows,
                        cap="The noisy VQE of workstream H rerun on the frozen compressed circuits hc_v1: same angles, same noise models, same estimator; only the circuits differ. Energy error E - E_0 in lattice units. Best cell: " + d["rule"] + ", the rule of the original comparison file, applied unchanged to the compressed cells. Every noisy VQE number is optimistic for VQE: the energies assume an ideal measurement of the hopping and plaquette terms (no basis-rotation circuits, no readout error).",
                        src=src, id="vqe_hc"))
    nrow = len(d["rows"])
    if gsrows:
        blocks.append(table([col("lattice"), col("sector"), col("device"), col("SKQD noisy", "e2", "SKQD noisy simulator, E_R - E_0"),
                             col("VQE, original circuits, ground-state angles (optimistic for VQE)", "f4", "best noisy VQE cell on the original circuits among cells whose angles hold the ground state (vqe_noisy_best overall_ground_state_only)"),
                             col("VQE, compressed hc_v1, ground-state angles (optimistic for VQE)", "f4", "best noisy VQE cell on the compressed circuits, same rule"), col("± se", "f4", "bootstrap standard error of E_PS"),
                             col("compressed cell"), col("two-qubit gates", "i", "two-qubit gates of the best compressed cell"), col("same cell, original", "i", "two-qubit gates of the same cell on the original circuits"),
                             col("compressed / SKQD (optimistic for VQE)", "f0", "best compressed VQE error divided by the noisy SKQD error")], gsrows,
                            cap=f"The same comparison with the cells whose angles hold the partner state removed (rule of the comparison file: {d['gs_rule']}). Only the {len(gsrows)} rows where this changes a best cell are listed; in the other {nrow - len(gsrows)} rows the best cells already hold the ground state and the table above applies unchanged.",
                            src=src, id="vqe_hc_gs"))
    # reading, generated from the rows
    hcE = [r["all"]["hc"]["E"] for r in d["rows"]]
    ro = [r["all"]["ratio_orig_over_hc"] for r in d["rows"]]
    rs = [r["all"]["ratio_hc_over_skqd"] for r in d["rows"]]
    encs = sorted({r["all"]["hc"]["cell"] for r in d["rows"]})
    n2 = [r["all"]["hc"]["n_2q"] for r in d["rows"]]
    n2o = [r["all"]["hc"]["n_2q_orig_same_cell"] for r in d["rows"]]
    p0 = [r["all"]["hc"]["P0"] for r in d["rows"]]
    p0o = [r["all"]["hc"]["P0_orig_same_cell"] for r in d["rows"]]
    lo, hi = math.floor(math.log10(min(rs))), math.floor(math.log10(max(rs)))
    WORD = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}
    oom = f"{WORD.get(lo, lo)} order{'s' if lo > 1 else ''} of magnitude" if lo == hi else f"{WORD.get(lo, lo)} to {WORD.get(hi, hi)} orders of magnitude"
    opart = [r for r in d["rows"] if r["all"]["orig"]["partner"] or r["all"]["hc"]["partner"]]
    both = all(r["all"]["orig"]["partner"] and r["all"]["hc"]["partner"] for r in opart)
    txt = (f"<b>Reading.</b> The rerun is the H5 step on the compressed circuits: status {sm['status']}, {sm['cells_ok']} of {sm['cells_total']} cells complete, "
           f"N6 shot cross-check {sm['N6']['status']}" + (" (inherited from the original run)" if sm.get("N6_mode") == "inherit" else "") + f", {sm['core_hours_used']:.2f} core-hours on the desktop"
           + (f" (of which {sm['n6_inherited_core_hours']:.2f} are the inherited N6 check). " if sm.get("n6_inherited_core_hours") else ". ")
           + f"The best compressed cell is {' or '.join(encs)} in every row; compression cut that circuit to {min(n2):,} to {max(n2):,} two-qubit gates (depending on lattice and sector), from {min(n2o):,} to {max(n2o):,} in the original circuits, "
           f"so the fault-free fraction P0 of that cell is {Fx(min(p0), 2)} to {Fx(max(p0), 2)} instead of {Fx(min(p0o), 2)} to {Fx(max(p0o), 2)}, and the noisy VQE error falls to {Fx(min(hcE), 3)} to {Fx(max(hcE), 3)} (optimistic for VQE), "
           f"{min(ro):.1f} to {max(ro):.1f} times smaller than the best VQE on the original circuits. It is still {min(rs):.0f} to {max(rs):.0f} times the noisy SKQD error of the same lattice, sector and device. "
           f"Smaller circuits do not change the picture: VQE measures its energy on the noisy device, and it stays {oom} behind SKQD. ")
    if opart:
        txt += (f"In {len(opart)} rows (" + ", ".join(sorted({r['lat'] + ' ' + r['sec'] for r in opart})) + ") the best cell uses angles that hold the near-degenerate partner state, not the ground state"
                + (", for both circuit sets; " if both else " (in at least one circuit set); ")
                + "the second table repeats those rows with ground-state angles only. ")
    txt += "The independent circuit check of this rerun (P6, step HC10) is still pending, so these compressed-circuit numbers are not yet independently verified."
    blocks.append({"t": "p", "html": txt, "id": "vqe_hc_reading"})
    return blocks


def build_vqe():
    vq = J(H + "compare/vqe_vs_skqd.json")
    VQ = H + "compare/vqe_vs_skqd.json"
    out = []
    rows = []
    for lat in LATS:
        for dev in ("quantinuum_h2_2", "quantinuum_helios_1"):
            for sec in SECS:
                nb = vq["vqe_noisy_best"][f"{lat}|{dev}|{sec}"]["overall"]
                v = vq["vqe_noiseless"][f"{lat} {sec}"]
                sk = ph(lat, dev, sec)["point"]["E_R_minus_E0"]
                sknl = ph(lat, "noiseless", sec)["point"]["E_R_minus_E0"]
                rows.append([lat, sec, DISP[dev], sknl, sk, v["E_minus_E0_at_L_star"], v["L_star"], v["E_minus_E0_L6"], nb["E_PS_minus_E0"], nb["se_E_PS"], f"{nb['encoding']} {nb['variant']} L = {nb['L']}", nb["E_PS_minus_E0"] / sk])
    out.append(table([col("lattice"), col("sector"), col("device"), col("SKQD noiseless", "e2"), col("SKQD noisy simulator", "e2"), col("VQE noiseless at L* (tied HPD)", "e2"), col("L*", "i"), col("VQE noiseless at L = 6", "e2"), col("VQE noisy (optimistic for VQE)", "f4"), col("± standard error", "f4"), col("best noisy cell"), col("VQE noisy / SKQD noisy (optimistic for VQE)", "f0")], rows,
                     cap="VQE against SKQD, energy error E - E_0 (lattice units). Every noisy VQE number is optimistic for VQE: the energies assume an ideal measurement of the hopping and plaquette terms (no basis-rotation circuits, no readout error) and shot noise added by formula. SKQD at 2x4 is from this page's 2x4 analysis; the VQE report (012) had no 2x4 SKQD number.",
                     src=[VQ, P23, P24], id="vqe_head"))
    out += build_vqe_hc()
    # noiseless versus L
    rows = []
    for lat in LATS:
        for sec in SECS:
            v = vq["vqe_noiseless"][f"{lat} {sec}"]
            rows.append([lat, sec] + [v["E_minus_E0_per_L"][str(L)] for L in range(1, 7)] + [v["F0_at_L_star"], v["partner_weight_at_L_star"]])
    out.append(table([col("lattice"), col("sector")] + [col(f"L = {L}", "e2") for L in range(1, 7)] + [col("fidelity F_0 at L*", "f4"), col("partner weight at L*", "e1")], rows,
                     cap="Noiseless VQE (Hamiltonian variational ansatz, hops-plaquettes-diagonal order, tied angles): E - E_0 against the number of layers L. B = 1 uses the best of the symmetry sign patterns.", src=[VQ], id="vqe_L"))
    # gates
    gl = vq["vqe_layer_n_2q"]
    rows = []
    for lat in LATS:
        for enc, lab in (("dupflux", "duplicated flux"), ("spinnet", "spin network")):
            v = gl[f"{enc} {lat}"]
            rows.append([lat, lab, v["HPD"]["finished"], v["HD"]["finished"], v["PKG"]["finished"], v["HPD"]["finished"] * 3])
    out.append(table([col("lattice"), col("encoding"), col("two-qubit gates per layer (hops + plaquettes + diagonal)", "i"), col("per layer without plaquettes", "i"), col("SKQD circuit (one coarse step)", "i"), col("three layers, B = 0", "i")], rows,
                     cap="Two-qubit gates (the quantity that sets the noise) of the VQE layer against one SKQD circuit. A VQE with L = 3 layers has about three times the gates of one SKQD coarse step, and its energy is measured over many term circuits.", src=[VQ], id="vqe_gates"))
    # noisy best per encoding
    rows = []
    shallow_all = True
    for lat in LATS:
        for dev in ("quantinuum_h2_2", "quantinuum_helios_1"):
            for sec in SECS:
                per = vq["vqe_noisy_best"][f"{lat}|{dev}|{sec}"]["per_encoding"]
                for enc in ("dupflux", "spinnet"):
                    if enc not in per:
                        continue
                    c = per[enc]
                    rows.append([lat, sec, DISP[dev], enc, f"{c['variant']} L = {c['L']}", c["E_PS_minus_E0"], c["se_E_PS"], c["Y"], c["P0"], c["n_2q"], c["N_f"], c["E_noiseless_minus_E0"]])
                    shallow_all = shallow_all and c["variant"] == "HD" and c["L"] == 1
    out.append(table([col("lattice"), col("sector"), col("device"), col("encoding"), col("cell"), col("E_PS - E_0 (optimistic for VQE)", "f4"), col("± se", "f4"), col("yield Y", "f3"), col("P0, fault-free", "f3"), col("two-qubit gates", "i"), col("trajectories N_f", "i"), col("noiseless E - E_0 of the same angles", "f4")], rows,
                     cap="Noisy VQE, best complete cell per encoding. E_PS = energy of the post-selected shots (those that decode into the sector); Y = fraction kept; P0 = probability of a fault-free shot. " + ("The best cell is always the shallowest: one layer, without plaquettes." if shallow_all else "The best cell is not always the shallowest one (see the cell column)."), src=[VQ], id="vqe_noisy"))
    # h7
    rows = []
    for r in vq["vqe_noise_aware_h7"]["rows"]:
        rows.append(["2x3", r["sector"], DISP[r["device"]], f"{r['variant']} L = {r['L']}", r["h5_E_PS_minus_E0"], r["final_E_PS_minus_E0"], r["final_se"], r["improvement_paired"], r["improvement_paired_se"], r["spsa_iterations"]])
    out.append(table([col("lattice"), col("sector"), col("device"), col("cell"), col("E_PS - E_0 before (angles from the noiseless optimum)", "f4"), col("E_PS - E_0 after noise-aware optimisation (optimistic for VQE)", "f4"), col("± se", "f4"), col("paired change", "f4"), col("± se of the change", "e1"), col("SPSA iterations", "i")], rows,
                     cap="H7: optimising the angles directly under the noise model (SPSA) at 2x3, duplicated flux. Noise-aware optimisation gains only about 1e-3, small against the error of 0.5 to 0.8.", src=[VQ], id="vqe_h7"))
    h9 = J(H + "tester/h9.json")
    out.append(p(f"Independent check of workstream H (tester H9): status {h9['status']}. {h9['status_reason']}"))
    pm = vqe_perlmutter()
    rows = [[j["request"], j["job"], j["slurm_state"], j["exit_code"], j["node_hours"], j["chunks"], j["trajectories"], j["thread_hours"]] for j in pm["jobs"]]
    out.append(table([col("Perlmutter request"), col("Slurm job"), col("state"), col("exit code", "i"), col("node-hours", "f3"), col("chunks", "i"), col("faulty trajectories", "i"), col("thread-hours", "f1")], rows,
                     cap=f"Perlmutter CPU jobs of the VQE workstream, merged {pm['merged_date']}: {pm['node_hours_total']:.3f} node-hours in all (results/h/noisy/h5_summary.json, perlmutter.node_hours_total). Import checks: {', '.join(pm['verify_status'])}; " + ("every tar file checksum matched, " if all(j["sha256_ok"] for j in pm["jobs"]) else "NOT every tar checksum matched, ") + ("the chunk ranges tile without gaps or overlaps, " if pm["tiling_ok"] else "the chunk ranges do NOT all tile, ") + ("the desktop chunks agree exactly, " if pm["desktop_agreement_ok"] else "the desktop chunks do NOT all agree, ") + f"and {pm['bitcheck_rows'][0]} + {pm['bitcheck_rows'][1]} chunks recomputed on the desktop " + ("are identical array by array." if pm["bitcheck_identical"] else "are NOT all identical."),
                     src=pm["sources"], id="vqe_pm_jobs"))
    rows = []
    for c in sorted(pm["cells"], key=lambda c: (c["variant"], c["L"], c["device"], c["sector"])):
        rows.append([DISP[c["device"]], c["sector"], c["variant"], c["L"], c["n_2q"], c["N_f"], c["E_PS_minus_E0"], c["se"], c["Y"], c["P0"], c["N4"]])
    n_pass = sum(1 for c in pm["cells"] if c["N4"] == "PASS")
    out.append(table([col("device"), col("sector"), col("variant"), col("L", "i"), col("two-qubit gates", "i"), col("trajectories N_f", "i"), col("E_PS - E_0 (optimistic for VQE)", "f4"), col("± se", "f4"), col("yield Y", "f3"), col("P0, fault-free", "f4"), col("N4")], rows,
                     cap=f"The 2x4 duplicated-flux noisy VQE cells completed or doubled on Perlmutter. Rule N4 (plan section 4): standard error of E_PS at most {pm['cells'][0]['N4_limit']} at 2x4, otherwise double the trajectories once and flag. After the doubling {n_pass} of {len(pm['cells'])} cells meet the limit and {len(pm['cells']) - n_pass} are FLAGGED (allowed by the plan; their error bars are wide). HD = hops and diagonal, HPD = hops, plaquettes and diagonal.",
                     src=[c["src"] for c in pm["cells"][:1]] + ["results/h/noisy/cells/dupflux/2x4/<device>/<cell>.json (12 files, listed in " + H5S + ")"], id="vqe_pm_cells"))
    return out



# ================================================================================================ VQE DETAIL (last section)
NOISE_Q = "2x4_compression_using_ai_v1/noise/data/device_specs_quantinuum.json"
PROBE = H + "probe/"
NL = H + "noiseless/"
OPT = H + "opt/"
VQD_DEVS = ("quantinuum_h2_2", "quantinuum_helios_1")


def _labels(case_rel, L):
    lv = J(case_rel)["levels"][str(L)]
    return lv["param_labels"], lv["best_x"]


def _cell_rel(enc, lat, dev, sec, var, L):
    return f"{H}noisy/cells/{enc}/{lat}/{dev}/B{sec[-1]}_{var}_L{L}.json"


def vqe_detail_data():
    """Every number of the last section, read from JSON (with the file it came from)."""
    if "vqd" in _memo:
        return _memo["vqd"]
    vq = J(H + "compare/vqe_vs_skqd.json")
    VQ = H + "compare/vqe_vs_skqd.json"
    summ = J(NL + "summary.json")
    p23, p24 = J(PROBE + "p1_hva_noiseless_2x3.json"), J(PROBE + "p2_hva_orders_2x4.json")
    p3 = J(PROBE + "p3_noisy_timing_dupflux_classA_2x3.json")
    p3b = J(PROBE + "p3_noisy_timing_dupflux_classA_v2_2x4_run1_L1_L2.json")
    nq = J(NOISE_Q)
    d = {"VQ": VQ}
    # start states
    w23_0 = p23["cases"]["B=0"]["ref_weights_in_ground_state"]
    w23_1 = p23["cases"]["B=1"]["ref_weights_in_ground_state"]
    r24_0, w24_0 = p24["cases"]["B=0"]["refs"], p24["cases"]["B=0"]["ref_weights_in_ground_state"]
    r24_1, w24_1 = p24["cases"]["B=1"]["refs"], p24["cases"]["B=1"]["ref_weights_in_ground_state"]
    vac23 = J(NL + "2x3_B0_HPD_tied.json")["start"]["reference"]
    vac24 = J(NL + "2x4_B0_HPD_tied.json")["start"]["reference"]
    TRACE.append((PROBE + "p1_hva_noiseless_2x3.json", ("cases", "B=0", "ref_weights_in_ground_state", str(vac23)), w23_0[str(vac23)]))
    TRACE.append((PROBE + "p2_hva_orders_2x4.json", ("cases", "B=0", "ref_weights_in_ground_state", r24_0.index(vac24)), w24_0[r24_0.index(vac24)]))
    d["vacuum"] = {"2x3": {"ref": vac23, "weight": w23_0[str(vac23)]}, "2x4": {"ref": vac24, "weight": w24_0[r24_0.index(vac24)]}}
    d["vacuum_pkg_F0"] = {lat: vq["vqe_noiseless_variants"][f"{lat} B=0 PKG_tied"]["1"]["F0"] for lat in LATS}
    v6 = summ["checks"]["V6"]["per_lattice"]
    b1 = {}
    for lat, wts, refs in (("2x3", w23_1, [int(k) for k in w23_1]), ("2x4", w24_1, r24_1)):
        v = v6[lat]
        win = v["winner"]
        lbl, x = _labels(NL + win + ".json", v["L"])
        a = x[lbl.index("start_a")]
        st = J(NL + win + ".json")["start"]
        weights = {int(k): float(wv) for k, wv in wts.items()} if isinstance(wts, dict) else {r: wv for r, wv in zip(refs, wts)}
        b1[lat] = {"orbits": st["orbits"], "form": st["form"], "winner": win, "winner_signs": v["winner_signs"], "exact_signs": v["exact_signs"],
                   "L": v["L"], "a": a, "status": v["status"], "patterns": v["pattern_energies_at_L"], "winner_per_L": v["winner_per_L"],
                   "ref_weights": weights, "E0": J(NL + win + ".json")["exact"]["E"][0]}
        TRACE.append((NL + "summary.json", ("checks", "V6", "per_lattice", lat, "status"), v["status"]))
    d["b1"] = b1
    # layers and gates
    d["n2q"] = vq["vqe_layer_n_2q"]
    d["gates_src"] = vq.get("vqe_layer_n_2q_source", VQ)
    lay = {}
    for lat in LATS:
        stem = f"{lat}_B0_HPD_tied"
        lay[lat] = J(NL + stem + ".json")["layer_gates"]
    d["layer_gates"] = lay
    d["opt"] = J(NL + "2x3_B0_HPD_tied.json")["optimizer"]
    d["seed_formula"] = J(NL + "2x3_B0_HPD_tied.json")["seed_formula"]
    d["Lmax"] = J(NL + "2x3_B0_HPD_tied.json")["Lmax"]
    d["variants"] = vq["vqe_noiseless_variants"]
    d["noiseless"] = vq["vqe_noiseless"]
    # depth cost probe (stand-in circuit)
    d["depth_probe"] = [{"lat": "2x3", **{k: r[k] for k in ("L", "n_2q", "P0_quantinuum_h2_2", "P0_quantinuum_helios_1", "mean_sector_weight_faulty", "faulty_trajectories")}} for r in p3["rows"]] + \
                       [{"lat": "2x4", **{k: r.get(k) for k in ("L", "n_2q", "P0_quantinuum_h2_2", "P0_quantinuum_helios_1", "mean_sector_weight_faulty", "faulty_trajectories")}} for r in p3b["rows"]]
    # noise model inputs actually used
    d["noise_inputs"] = {dev: nq["model_inputs"][dev] for dev in VQD_DEVS}
    for dev in VQD_DEVS:
        for k in ("p1", "p2", "spam0", "spam1", "mem_depth1"):
            TRACE.append((NOISE_Q, ("model_inputs", dev, k), nq["model_inputs"][dev][k]))
    import hashlib
    with open(os.path.join(ROOT, NOISE_Q), "rb") as fh:
        d["noise_sha"] = hashlib.sha256(fh.read()).hexdigest()
    # measurement sets, estimator, N6
    sets = {}
    for lat in LATS:
        for enc in ("dupflux", "spinnet"):
            rel = _cell_rel(enc, lat, "quantinuum_h2_2", "B=0", "HD", 1)
            if has(rel):
                c = J(rel)
                sets[f"{enc} {lat}"] = {"sets": c["sets"], "nboot": c["nboot"], "sigma_rule": c["sigma_shot"]["rule"], "noise_sha": c["noise_spec"]["sha256"], "src": rel}
    d["sets"] = sets
    d["N6"] = vq["h5_N6"]
    d["N6_h5"] = J(H5S)["N6"]
    d["N6_cell"] = vq.get("h5_N6_cell")
    d["cells"] = vq["vqe_noisy_cells"]
    d["cells_total"] = J(H5S)["cells_total"]
    # H7 angles
    h7 = []
    for dev in VQD_DEVS:
        for sec in SECS:
            rel = OPT + f"{dev}_B{sec[-1]}.json"
            o = J(rel)
            case = S + o["start"]["source"].split()[0]
            lbl, x0 = _labels(case, 1)
            TRACE.append((rel, ("final", "E_PS_minus_E0"), o["final"]["E_PS_minus_E0"]))
            h7.append({"device": dev, "sector": sec, "variant": o["variant"], "L": o["L"], "labels": lbl, "start": o["start"]["x"], "final": o["final_angles"]["x"],
                       "noiseless_start_case_x": x0, "case": case, "E_final": o["final"]["E_PS_minus_E0"], "se_final": o["final"]["se_E_PS"],
                       "spsa": o["spsa"], "src": rel})
    d["h7"] = h7
    d["h7_rows"] = vq["vqe_noise_aware_h7"]["rows"]
    d["comparison_2x3"] = vq["comparison_2x3"]
    d["noise_access"] = nq["access_date"]
    lim = {}
    for lat in LATS:
        for c in d["cells"]:
            if c["lattice"] == lat:
                lim[lat] = J(c["file"] if c["file"].startswith(S) else S + c["file"])["checks"]["N4"]["tolerance"]
                break
    d["n4_lim"] = lim
    _memo["vqd"] = d
    return d


def build_vqe_detail():
    d = vqe_detail_data()
    VQ = d["VQ"]
    out = []
    out.append(p("This section collects, in one place, how the VQE (variational quantum eigensolver: a circuit with adjustable angles prepares a trial state, its energy is computed, and a classical optimiser changes the angles until the energy stops going down) was set up and evaluated in this study, and what it found. "
                 "The plots and the VQE-against-SKQD tables are in <a href='#vqe'>section 8</a>; a slower, step-by-step introduction is on <a href='vqe_explainer.html'>the VQE explainer page</a>. "
                 "The source documents are noisy_encodings_skqd_v1/notes/PLAN-H-vqe.md (the plan) and noisy_encodings_skqd_v1/reports/012-vqe.md (the report); every number below is read from the JSON files named under each table. "
                 "<b>Every noisy VQE number here is <span class='optim'>optimistic for VQE</span></b> (reason in part 7)."))
    # ---------------------------------------------------------------- 1. layers
    out.append(h3("1. The circuit (ansatz) and what the number of layers L means"))
    out.append(p("The ansatz (the family of states the circuit can make) is the <b>Hamiltonian variational ansatz</b>: a product of exponentials $e^{-i\\theta H_\\gamma}$ of the pieces $H_\\gamma$ of the lattice Hamiltonian itself, each with a free angle $\\theta$. "
                 "One <b>layer</b> applies every piece once; the state after $L$ layers is "
                 "$$|\\psi(\\theta)\\rangle = U_{\\rm layer}(\\theta_L)\\cdots U_{\\rm layer}(\\theta_1)\\,|\\mathrm{start}\\rangle ,\\qquad U_{\\rm layer} = e^{-i\\alpha H_{\\rm diag}}\\prod_P e^{-i\\gamma_P H_{{\\rm plaq},P}}\\prod_l e^{-i\\beta_l H_{{\\rm hop},l}}$$ "
                 "(the rightmost factor acts first: all hops, then all plaquettes, then the diagonal part). $L$ is therefore the circuit depth counted in Hamiltonian sweeps: more layers can represent the ground state better but cost proportionally more gates. "
                 f"Without noise $L$ = 1 to {d['Lmax']} was run; with noise only $L$ = 1, 2, 3 (table below). "
                 "Because every factor is an exponential of a gauge-invariant, baryon-number-conserving term, the state never leaves its sector for any angles, so without noise every shot decodes and the energy is a true upper bound on $E_0$."))
    rows = []
    for lat in LATS:
        lg = d["layer_gates"][lat]
        nh = sum(1 for x in lg if x.startswith("hop")); npq = sum(1 for x in lg if x.startswith("plaq"))
        rows.append([lat, nh, npq, 1, ", ".join(lg)])
    out.append(table([col("lattice"), col("hop terms (one angle each, or one shared)", "i"), col("plaquette terms", "i"), col("diagonal group (mass + electric)", "i"), col("order inside one HPD layer")], rows,
                     cap="The pieces of one layer, in the order they are applied (from the noiseless case files, key layer_gates).", src=[NL + "2x3_B0_HPD_tied.json", NL + "2x4_B0_HPD_tied.json"]))
    out.append(ul([
        "<b>HPD</b> (planner's label): hops, then plaquettes, then the diagonal part. The full Hamiltonian is in the circuit. Used for the noiseless test and under noise.",
        "<b>HD</b> (planner's label): the same layer without the plaquette exponentials. Used only under noise, because it is much shorter (table below).",
        "<b>PKG</b> (planner's label): the order of the SKQD circuits (diagonal first). Kept as a noiseless contrast only: its first layer gains nothing (row PKG, L = 1, in part 8), because a diagonal exponential acting first on a basis state is only a phase.",
        "<b>tied</b> (planner's label): one angle for all hops, one for all plaquettes and one for the diagonal part per layer (3 per layer for HPD, 2 for HD, plus one start angle $a$ at B = 1). <b>per term</b>: one angle per term. The noisy runs and the noise-aware optimisation use tied angles.",
    ]))
    rows = []
    for lat in LATS:
        for enc, lab in (("dupflux", "duplicated flux, class A"), ("spinnet", "spin network m7")):
            v = d["n2q"][f"{enc} {lat}"]
            hpd, hd = v["HPD"]["finished"], v["HD"]["finished"]
            rows.append([lat, lab, hpd, hd, v["PKG"]["finished"], 100.0 * (hpd - hd) / hpd])
    out.append(table([col("lattice"), col("encoding"), col("two-qubit gates per HPD layer", "i"), col("per HD layer (no plaquettes)", "i"), col("one SKQD coarse step (PKG order)", "i"), col("gates saved by HD, %", "f0")], rows,
                     cap="Two-qubit gates per layer (the quantity that sets the noise). Class B circuits cannot be used for a VQE: they are exact only on their own reference input, and after the first layer the input is no longer a basis state.", src=[VQ + " (vqe_layer_n_2q)"]))
    rows = [[r["lat"], r["L"], r["n_2q"], r["P0_quantinuum_h2_2"], r["P0_quantinuum_helios_1"], r["mean_sector_weight_faulty"], r["faulty_trajectories"]] for r in d["depth_probe"]]
    deep = [r for r in d["depth_probe"] if r["lat"] == "2x3" and r["L"] > 3]
    deep_txt = (f"At L = {deep[0]['L']} only {100 * deep[0]['P0_quantinuum_h2_2']:.2f} % (H2-2) and {100 * deep[0]['P0_quantinuum_helios_1']:.2f} % (Helios-1) of shots are fault-free already at 2x3." if deep else "")
    out.append(table([col("lattice"), col("L", "i"), col("two-qubit gates", "i"), col("P0 on H2-2", "f4"), col("P0 on Helios-1", "f4"), col("mean weight a faulty run keeps on valid sector states (H2-2)", "f3"), col("faulty trajectories behind that mean", "i")], rows,
                     cap="Why the noisy runs stop at L = 3: P0 is the probability that a shot has no fault at all (exact for the model). Probe with a stand-in circuit (vacuum preparation plus the class A coarse step repeated L times: the gate count of an L-layer ansatz, not optimised angles). " + deep_txt,
                     src=[PROBE + "p3_noisy_timing_dupflux_classA_2x3.json", PROBE + "p3_noisy_timing_dupflux_classA_v2_2x4_run1_L1_L2.json"]))
    # ---------------------------------------------------------------- 2. which parts of H
    v23 = d["variants"]
    hd6 = v23["2x3 B=0 HD_tied"]["6"]["E_minus_E0"]; hd3 = v23["2x3 B=0 HD_tied"]["3"]["E_minus_E0"]
    hpd3 = v23["2x3 B=0 HPD_tied"]["3"]["E_minus_E0"]; hpd6 = v23["2x3 B=0 HPD_tied"]["6"]["E_minus_E0"]
    s23 = d["sets"].get("dupflux 2x3", {}).get("sets", [])
    sv = [100.0 * (d["n2q"][f"spinnet {lat}"]["HPD"]["finished"] - d["n2q"][f"spinnet {lat}"]["HD"]["finished"]) / d["n2q"][f"spinnet {lat}"]["HPD"]["finished"] for lat in LATS]
    out.append(h3("2. Which parts of the Hamiltonian are in the circuit, which are not, and why"))
    out.append(ul([
        "The Hamiltonian has three kinds of terms: <b>hops</b> (a quark moves along a link and changes the link's flux), <b>plaquettes</b> (the magnetic term, a loop of four links) and the <b>diagonal group</b> (quark mass plus electric energy, $H_{\\rm diag} = m\\,\\mathrm{mass} + (g^2/2)\\,\\mathrm{electric}$), at $g^2$ = 4 and $m$ = 0.75, with $H_{{\\rm plaq},P} = -W_P/(2g^2)$.",
        f"<b>HPD contains all three</b> as exponentials. <b>HD leaves the plaquette exponentials out of the circuit</b> to save {min(sv):.0f} to {max(sv):.0f} % of the two-qubit gates of a spin-network layer (table above). The price is expressiveness: at 2x3 B = 0, HD stalls near {E(hd3)} (L = 3) to {E(hd6)} (L = 6) while HPD reaches {E(hpd3)} and {E(hpd6)}. Under noise the shorter circuit wins anyway (part 8).",
        "<b>The energy is always the full Hamiltonian.</b> Leaving the plaquettes out of the circuit does not leave them out of the measurement: the energy is evaluated over every term group (" + ", ".join(s23) + " at 2x3), so HD energies are honest upper bounds, not energies of a smaller Hamiltonian.",
        "<b>Nothing else is dropped.</b> The term circuits are the exact (class A or spin-network m7) term circuits of the study at free angles; no term is truncated or approximated. lsh and twelve encodings were not used because they have more two-qubit gates per layer than spin network and a far slower noisy simulation.",
    ]))
    # ---------------------------------------------------------------- 3. input state
    out.append(h3("3. The input (start) state, and which one the optimiser picked"))
    vac = d["vacuum"]
    out.append(p(f"<b>B = 0:</b> the Dirac-sea vacuum, a single basis state prepared with X gates (reference {vac['2x3']['ref']} at 2x3, {vac['2x4']['ref']} at 2x4). It is the ground state of the diagonal part alone and already carries {Fx(vac['2x3']['weight'])} (2x3) and {Fx(vac['2x4']['weight'])} (2x4) of the exact ground state's weight. "
                 "<b>B = 1:</b> no single basis state works, because the exact B = 1 ground state is an equal mix of the baryon at the left end and at the right end of the ladder (its partner, the opposite mix, lies only slightly higher). A start with this mirror symmetry built in is used (\"fixed-symmetry start\", planner's label):"
                 " $$|\\mathrm{start}(a)\\rangle = \\cos a\\,\\frac{|r_1\\rangle + s\\,|r_2\\rangle}{\\sqrt2} + \\sin a\\,|u\\rangle ,$$ "
                 "where $r_1, r_2$ are the two end positions of the diquark (two quarks sitting together at one site) exchanged by the symmetry, $u$ the inner reference(s), $a$ one extra angle the optimiser tunes, and $s$ (and $s'$ for the inner pair at 2x4) a sign. "
                 "The signs are not taken from the exact solution: every sign pattern is run as its own VQE and the lowest energy wins (check V6 then compares the winner with the exact amplitudes)."))
    wrong = {lat: [int(L) for L, w in d["b1"][lat]["winner_per_L"].items() if w != d["b1"][lat]["winner"]] for lat in LATS}
    wrong_txt = " ".join(f"At {lat} and L = {', '.join(map(str, Ls))} the lowest-energy pattern is a different one ({d['b1'][lat]['winner_per_L'][str(Ls[0])].split('_')[1]}), so the noisy B = 1 cells at those L hold the near-degenerate partner state, not the ground state (report 012 section 3.5)." for lat, Ls in wrong.items() if Ls) or "At every L the winning pattern is the one of the exact ground state."
    rows = []
    for lat in LATS:
        b = d["b1"][lat]
        pats = "; ".join(f"{k.split('_')[1]}: {E(v - b['E0'])}" for k, v in sorted(b["patterns"].items()))
        rows.append([lat, " + ".join(str(o) for o in b["orbits"]), ", ".join(f"{k}: {Fx(v)}" for k, v in b["ref_weights"].items()), pats, b["winner"].split("_")[1], str(b["winner_signs"]), str(b["exact_signs"]), b["L"], b["a"], b["status"]])
    out.append(table([col("lattice"), col("reference orbits (pairs exchanged by the symmetry, then inner)"), col("weight of each reference in the exact ground state"), col("E - E_0 of every sign pattern at L*"), col("winning pattern"), col("winner's signs"), col("exact signs"), col("L*", "i"), col("start angle a at L* (radians)", "f4"), col("V6")], rows,
                     cap="B = 1 start state. Pattern names: sp/sm = s = +1/-1 (2x3); spp, spm, smp, smm = (s, s') (2x4). " + wrong_txt,
                     src=[NL + "summary.json (checks.V6)", PROBE + "p1_hva_noiseless_2x3.json", PROBE + "p2_hva_orders_2x4.json", NL + "<winning case>.json (levels[L*].best_x, label start_a)"]))
    # ---------------------------------------------------------------- 4. optimiser
    o = d["opt"]
    sp = d["h7"][0]["spsa"]
    out.append(h3("4. How the angles were optimised"))
    out.append(ul([
        f"<b>Without noise</b> (all cases, $L$ = 1 to {d['Lmax']}): scipy L-BFGS-B on the exact energy $E(\\theta)=\\langle\\psi(\\theta)|H|\\psi(\\theta)\\rangle$ in the sector basis, with the exact gradient (adjoint method). Stopping: ftol {o['ftol']}, gtol {o['gtol']}, at most {o['maxiter']} iterations. "
        f"A first batch of {len(o['first_batch'])} starts per case: random angles uniform in [{o['random_range'][0]}, {o['random_range'][1]}], and for $L > 1$ a warm start from the best angles of $L-1$ with the new layer in [{o['warm_new_layer_range'][0]}, {o['warm_new_layer_range'][1]}]; if the two lowest results disagree by more than {o['agreement_tol']}, {len(o['second_batch'])} more starts once. Seeds: {d['seed_formula']}.",
        f"<b>Under noise</b> (step H7, 2x3 duplicated flux only, both devices and sectors, HD $L$ = 1): SPSA (simultaneous-perturbation stochastic approximation, two noisy energy evaluations per step whatever the number of angles), {sp['n_iter']} iterations, {sp['n_traj_per_evaluation']} faulty trajectories per evaluation, gains $a_k$ = {sp['a_k']}, $c_k$ = {sp['c_k']}, started from the noiseless optimum. Not run at 2x4, where one noisy energy evaluation already takes hours.",
    ]))
    rows = []
    chg = [f - s0 for r in d["h7"] for s0, f in zip(r["start"], r["final"])]
    imp = [r["improvement_paired"] for r in d["h7_rows"]]
    zz = [r["final_minus_h5"]["z"] for r in d["h7_rows"]]
    for r in d["h7"]:
        for i, lab in enumerate(r["labels"]):
            rows.append(["2x3", r["sector"], DISP[r["device"]], f"{r['variant']} L = {r['L']}", lab.replace("L1:", "layer 1, ").replace("start_a", "start angle a"), r["start"][i], r["final"][i], r["final"][i] - r["start"][i]])
    out.append(table([col("lattice"), col("sector"), col("device"), col("cell"), col("angle"), col("start = noiseless optimum (radians)", "f4"), col(f"after {sp['n_iter']} SPSA steps under noise", "f4"), col("change", "f4")], rows,
                     cap=f"Angles found by the noise-aware optimisation. The angle names come from each case file (param_labels); the order is diagonal, hop, then the start angle a. The largest change is {max(abs(x) for x in chg):.4f} rad. The paired change of the noisy energy (same trajectory seeds) is {min(imp):.4f} to {max(imp):.4f}, small against the error itself; the independent re-evaluation agrees with the untuned value within {max(abs(z) for z in zz):.2f} combined standard errors (section 8, table H7).",
                     src=[r["src"] for r in d["h7"]] + [NL + "2x3_B0_HD_tied.json", NL + "2x3_B1sm_HD_tied.json"]))
    # ---------------------------------------------------------------- 5. noise
    ni = d["noise_inputs"]
    out.append(h3("5. How the device noise was included"))
    out.append(p("No real device was used. Each noisy run is a <b>trajectory</b>: the circuit is simulated with random Pauli faults (an extra X, Y or Z on a qubit) inserted at the places and with the probabilities of a model built only from the vendor's published numbers. Faults come from four sources:"))
    out.append(ul([
        "<b>Gate errors</b>: after every native gate a depolarizing Pauli channel whose total fault probability is the process infidelity of the published average gate infidelity (3/2 x p1 for one-qubit gates, 5/4 x p2 for two-qubit gates).",
        f"<b>Angle-dependent two-qubit error</b>: the native two-qubit gate RZZ($\\theta$) gets error (a |$\\theta$|/pi + b) x p2 with a = {ni['quantinuum_h2_2']['rzz_angle_scaling']['a']}, b = {ni['quantinuum_h2_2']['rzz_angle_scaling']['b']} (Quantinuum's emulator scaling), so the fault rate changes with the VQE angles.",
        "<b>Memory (idle) error</b>: a Pauli Z on every active qubit with the published memory error per depth-1 layer, charged once per floor(n/2) two-qubit gates.",
        "<b>Readout error</b> (wrong bit when a qubit is measured): <b>not</b> applied to the VQE energies (part 7); used only in the cross-check N6 below.",
    ]))
    rows = [[DISP[dev], ni[dev]["p1"], ni[dev]["p2"], ni[dev]["mem_depth1"], ni[dev]["spam0"], ni[dev]["spam1"]] for dev in VQD_DEVS]
    out.append(table([col("device"), col("one-qubit gate error p1", "e1"), col("two-qubit gate error p2", "e2"), col("memory error per qubit per depth-1 layer", "e2"), col("readout P(1 | 0)", "e2"), col("readout P(0 | 1)", "e2")], rows,
                     cap=f"The noise-model inputs actually used by the VQE and the SKQD simulations (published values accessed {d['noise_access']}; key model_inputs). Helios-1 memory error: {ni['quantinuum_helios_1'].get('mem_depth1_note', '')}. Every noisy cell records this file's sha256, and check N7 confirms it equals the one in the SKQD samples of the same device.",
                     src=[NOISE_Q + " (model_inputs)", "2x4_compression_using_ai_v1/noise/src/noise_models.py (docstring: channels)"]))
    # ---------------------------------------------------------------- 6. measurement
    n6 = d["N6"]
    nb = next(iter(d["sets"].values()))["nboot"]
    def _rng(lat, enc):
        v = sorted({c["N_f"] for c in d["cells"] if c["lattice"] == lat and c["encoding"] == enc})
        return f"{v[0]}" if len(v) == 1 else f"{v[0]} to {v[-1]}"
    nf_txt = "; ".join(f"{lat} {'duplicated flux' if enc == 'dupflux' else 'spin network'} {_rng(lat, enc)}" for lat in LATS for enc in ("dupflux", "spinnet") if any(c["lattice"] == lat and c["encoding"] == enc for c in d["cells"]))
    out.append(h3("6. How the energy was \"measured\""))
    out.append(p("Shots were not drawn one by one. For each trajectory $t$ the simulator returns the final state $|\\psi_t\\rangle$; the energy is computed exactly from it. With $\\Pi$ the projector on the valid states of the sector (the bit strings the SKQD decoder accepts), each trajectory gives its kept weight $w_t=\\langle\\psi_t|\\Pi|\\psi_t\\rangle$ and kept energy $e_t=\\langle\\psi_t|\\Pi H\\Pi|\\psi_t\\rangle$. "
                 "Fault-free shots need no simulation: they occur with the exactly known probability $P_0$ and give the noiseless energy $E_{\\rm clean}$. $N_f$ faulty trajectories are drawn conditioned on at least one fault (stratified sampling), and "
                 "$$Y = P_0 + (1-P_0)\\,\\overline{w},\\qquad E_{\\rm PS} = \\frac{P_0\\,E_{\\rm clean} + (1-P_0)\\,\\overline{e}}{Y}.$$ "
                 "$Y$ (yield) is the fraction of shots a decoder would keep and $E_{\\rm PS}$ the energy of those kept shots (post-selection: the VQE counterpart of SKQD's \"reject what does not decode\"). "
                 f"The standard error of $E_{{\\rm PS}}$ is a bootstrap over the trajectories ({nb} resamples, seed recorded in each cell). Faulty trajectories per cell: {nf_txt} (column N_f in part 8). Rule N4 requires a standard error of at most {d['n4_lim']['2x3']} at 2x3 and {d['n4_lim']['2x4']} at 2x4; otherwise $N_f$ is doubled once and the cell is flagged."))
    out.append(p("<b>Shot noise</b> is added by formula, not by sampling. The terms are split into groups that commute and could be measured together (" + ", ".join(d["sets"].get("dupflux 2x3", {}).get("sets", [])) + " at 2x3: the diagonal group, hops on links that share no site, plaquettes that share no link), each group gets an equal share of the shots, and the reported shot noise of one energy evaluation with N shots is, in plain text: "
                 "<code>sigma_shot(N) = sqrt( sum over groups s of sigma_s^2 / ( (N / n_sets) * Y ) )</code>, where sigma_s^2 = &lt;H_s^2&gt; - &lt;H_s&gt;^2 is the variance of group s in the post-selected state, n_sets the number of groups and N the total shots of the SKQD plan of the same sector and device (so the comparison is at equal shots)."))
    out.append(table([col("check"), col("cell"), col("shots", "i"), col("E from shot-by-shot sampling", "f4"), col("E_PS from the estimator", "f4"), col("difference in units of sigma_shot", "f2"), col("status")],
                     [["N6 shot-based cross-check", (lambda q: f"{'duplicated flux' if q['encoding'] == 'dupflux' else q['encoding']}, 2x{q['Lx']}, {DISP[q['device']]}, B = {q['twoB'] // 2}, {q['variant']}, L = {q['L']}")(d["N6_cell"]), n6["shots"], n6["E_shot"], n6["E_PS_stratified"], n6["z_sigma_shot"], n6["status"]]],
                     cap="The one fully shot-based run: every shot is one trajectory; the diagonal group is read from a sampled bit string with the device readout flips and the SKQD decoder (fully hardware-like); the other groups are sampled in their exact eigenbasis (an ideal rotation). It must agree with E_PS within 3 sigma_shot.",
                     src=[VQ + " (h5_N6)", H5S + " (N6)"]))
    # ---------------------------------------------------------------- 7. optimistic
    out.append(h3("7. Why every noisy number is labelled \"optimistic for VQE\""))
    out.append(ul([
        "<b>No measurement circuits.</b> On hardware, each hop and plaquette group must first be rotated into a basis that can be read out, with extra gates and therefore extra noise. Those circuits do not exist in this repository; the energy is computed as if they were perfect.",
        "<b>No readout error</b> in the energies (only in the N6 cross-check).",
        "<b>Shot noise by formula</b> (part 6), and one energy evaluation only: a real VQE needs many evaluations, each with its own shot noise, while SKQD needs one set of samples.",
        "All three effects can only make a hardware VQE worse, so the true gap to SKQD is at least as large as shown. The SKQD numbers, by contrast, include readout errors and real decoding.",
    ]))
    # ---------------------------------------------------------------- 8. results
    out.append(h3("8. Results"))
    rows = []
    hdl6 = [d["variants"][f"{lat} {sec} HD_tied"]["6"]["E_minus_E0"] for lat in LATS for sec in SECS]
    for lat in LATS:
        for sec in SECS:
            for var in ("HPD_tied", "HPD_perterm", "HD_tied", "PKG_tied"):
                k = f"{lat} {sec} {var}"
                if k not in d["variants"]:
                    continue
                v = d["variants"][k]
                rows.append([lat, sec, var.replace("_", " ")] + [cell(v[str(L)]["E_minus_E0"], "e2", sub=f"F0 {v[str(L)]['F0']:.4f}") if str(L) in v else None for L in range(1, 7)])
    out.append(table([col("lattice"), col("sector"), col("variant")] + [col(f"L = {L}", "e2") for L in range(1, 7)], rows,
                     cap=f"Noiseless VQE: energy error E - E_0 (lattice units) and, below it, the fidelity F_0 = |<psi_0|psi>|^2 with the exact ground state, for every layer variant and L = 1 to 6 (B = 1: best sign pattern). Tied HPD reaches the plan's target (half a percent of the baryon mass, check V4) at L* = {', '.join(sorted(set(str(v['L_star']) for v in d['noiseless'].values())))} in every lattice and sector; HD at L = 6 is still {E(min(hdl6))} to {E(max(hdl6))}; PKG at L = 1 keeps F_0 equal to the start state's weight.",
                     src=[VQ + " (vqe_noiseless_variants)"]))
    ser = {}
    for c in d["cells"]:
        ser.setdefault((c["encoding"], c["lattice"], c["device"], c["sector"], c["variant"]), []).append((c["L"], c["E_PS_minus_E0"], c["E_noiseless_minus_E0"]))
    grows = all(all(a[1] < b[1] for a, b in zip(sorted(v), sorted(v)[1:])) for v in ser.values())
    grow_txt = ("The noisy error grows with L in every series (fixed encoding, lattice, device, sector, variant) although the noiseless error falls: noise, not expressiveness, sets the error." if grows else "The noisy error does not grow with L in every series (see the rows).")
    bestc = {}
    for c in d["cells"]:
        k = (c["lattice"], c["device"], c["sector"])
        if k not in bestc or c["E_PS_minus_E0"] < bestc[k]["E_PS_minus_E0"]:
            bestc[k] = c
    shortest = all(b["encoding"] == "spinnet" and b["variant"] == "HD" and b["L"] == 1 for b in bestc.values())
    best_txt = ("The best cell of every lattice, device and sector is the shortest circuit: spin network, HD, L = 1." if shortest else "The best cell is not always the shortest circuit.")
    pm_txt = ", ".join(sorted({f"{c['variant']} L = {c['L']}" for c in vqe_perlmutter()["cells"]}))
    rows = []
    rat = [r["ratios"]["overall"]["vqe_over_skqd_point"] for r in d["comparison_2x3"]]
    for c in sorted(d["cells"], key=lambda c: (c["lattice"], c["device"], c["sector"], c["encoding"], c["variant"], c["L"])):
        rows.append([c["lattice"], DISP[c["device"]], c["sector"], "duplicated flux" if c["encoding"] == "dupflux" else "spin network", c["variant"], c["L"], c["n_2q"], c["E_noiseless_minus_E0"], c["E_PS_minus_E0"], c["se_E_PS"], c["Y"], c["P0"], c["N_f"],
                     "partner state" if c.get("holds_partner_state") else "ground state", ", ".join(f"{k} {v}" for k, v in c["checks"].items())])
    out.append(table([col("lattice"), col("device"), col("sector"), col("encoding"), col("variant"), col("L", "i"), col("two-qubit gates", "i"), col("noiseless E - E_0 of the same angles", "e2"), col("E_PS - E_0 (optimistic for VQE)", "f4"), col("± se", "f4"), col("yield Y", "f3"), col("P0", "f4"), col("N_f", "i"), col("state held"), col("checks")], rows,
                     cap=f"Every noisy VQE cell ({len(d['cells'])} of {d['cells_total']}): angles from the noiseless optimum, re-evaluated under each device model. " + grow_txt + " " + best_txt + f" The 2x4 duplicated-flux cells {pm_txt} ran on Perlmutter, including the one N4 doubling (section 8). Compare with the SKQD errors in section 8: at 2x3 the best VQE cell is {min(rat):.0f} to {max(rat):.0f} times further from E_0 than noisy SKQD.",
                     src=[VQ + " (vqe_noisy_cells)", H + "noisy/cells/<encoding>/<lattice>/<device>/<cell>.json"]))
    return out

# ================================================================================================ MEANING / CAVEATS
def ul(items):
    return {"t": "ul", "items": items}


def build_meaning():
    recs = skqd_records()
    vq = J(H + "compare/vqe_vs_skqd.json")
    B = lambda lat, sec, st: best(recs[(lat, sec, st)])
    A = lambda lat, sec, st: [r for r in recs[(lat, sec, st)] if r["family"] == "dupflux_classA" and (st != "noiseless" or r["series"] == "noiseless")][0]
    items = []
    parts = []
    for lat in LATS:
        for sec in SECS:
            parts.append(f"{lat} {sec}: noiseless {E(B(lat, sec, 'noiseless')['err'])}, H2-2 {E(B(lat, sec, 'quantinuum_h2_2')['err'])}, Helios-1 {E(B(lat, sec, 'quantinuum_helios_1')['err'])}")
    allin = all(r["E0_in"] for lst in recs.values() for r in lst if r["E0_in"] is not None)
    items.append("<b>SKQD reaches an energy error of 1e-3 or better at both lattices in every simulated setting except the noiseless 2x4 B = 0 run.</b> Best E_R - E_0 (lattice units) over all encodings: " + "; ".join(parts) + ". " + ("Every Weinstein interval of every cell in the repository contains the exact E_0." if allin else "Not every Weinstein interval contains E_0 (see the tables)."))
    a23, a24 = A("2x3", "B=0", "noiseless"), A("2x4", "B=0", "noiseless")
    b23, b24 = A("2x3", "B=1", "noiseless"), A("2x4", "B=1", "noiseless")
    items.append(f"<b>2x4 is harder than 2x3.</b> At the noiseless plan the B = 0 error is {a24['err'] / a23['err']:.1f} times larger ({E(a24['err'])} against {E(a23['err'])}) with {a24['shots'] / a23['shots']:.1f} times the shots; at B = 1 the first excited level is only {E(J(PH['2x4'])['exact']['B=1']['splitting_E1_minus_E0'], 2)} above the ground level (against {E(J(PH['2x3'])['exact']['B=1']['splitting_E1_minus_E0'], 2)} at 2x3), and the noiseless plan needs {b24['shots']:,} shots against {b23['shots']:,}.")
    h24, he24, n24 = A("2x4", "B=0", "quantinuum_h2_2"), A("2x4", "B=0", "quantinuum_helios_1"), A("2x4", "B=0", "noiseless")
    items.append(f"<b>Noisy simulators look better than noiseless only because their plans are bigger.</b> The noisy plan is the noiseless one divided by the clean fraction f; at 2x4 B = 0 that is {h24['shots']:,} shots (H2-2) and {he24['shots']:,} (Helios-1) against {n24['shots']:,} noiseless, of which {h24['accepted'] / h24['shots'] * 100:.0f} % and {he24['accepted'] / he24['shots'] * 100:.0f} % are accepted (decode into the sector). Faulty shots that still decode add states to the subspace, which is why the noise does not hurt the bound.")
    ratios = []
    for r in vq["comparison_2x3"] + vq["comparison_2x4"]:
        pass
    rr = []
    for lat in LATS:
        for dev in ("quantinuum_h2_2", "quantinuum_helios_1"):
            for sec in SECS:
                nb = vq["vqe_noisy_best"][f"{lat}|{dev}|{sec}"]["overall"]["E_PS_minus_E0"]
                rr.append(nb / ph(lat, dev, sec)["point"]["E_R_minus_E0"])
    v6 = [vq["vqe_noiseless"][f"{lat} {sec}"]["E_minus_E0_L6"] for lat in LATS for sec in SECS]
    items.append(f"<b>VQE without noise is competitive; VQE with noise is not (optimistic for VQE).</b> Noiseless VQE at L = 6 layers reaches {E(min(v6))} to {E(max(v6))} depending on lattice and sector, comparable to noiseless SKQD. With the device noise models the best post-selected VQE energies are {Fx(min(vq['vqe_noisy_best'][k]['overall']['E_PS_minus_E0'] for k in vq['vqe_noisy_best']), 2)} to {Fx(max(vq['vqe_noisy_best'][k]['overall']['E_PS_minus_E0'] for k in vq['vqe_noisy_best']), 2)} above E_0, between {min(rr):.0f} and {max(rr):.0f} times the noisy SKQD errors, even though the noisy VQE numbers assume ideal measurement of the hop and plaquette terms. SKQD uses the noisy device only to choose a subspace, which tolerates faults; VQE uses it to measure an energy, which does not.")
    k1 = J("validation/K1_2x3_fpilot.json")["data"]
    items.append(f"<b>No real-hardware SKQD result exists at 2x3 or 2x4.</b> The only 2x3 QPU job (ibm_kingston, {k1['live']['usage_s']:.0f} s) found {k1['pooled']['reference_hits']} reference hits in {k1['pooled']['shots']:,} shots, which is the preregistered {k1['decision']['decision']}; the Quantinuum H2-2SC jobs are syntax checks that return zeros.")
    return [ul(items)]


def vqe_caveat():
    pm = vqe_perlmutter()
    vq = J(H + "compare/vqe_vs_skqd.json")
    n_flag = sum(1 for c in pm["cells"] if c["N4"] != "PASS")
    best = [vq["vqe_noisy_best"][f"{lat}|{dev}|{sec}"]["overall"] for lat in LATS for dev in ("quantinuum_h2_2", "quantinuum_helios_1") for sec in SECS]
    spin1 = all(b["encoding"] == "spinnet" and b["L"] == 1 for b in best)
    jobs = ", ".join(f"{j['job']} ({j['request']}, {j['node_hours']:.3f} node-hours)" for j in pm["jobs"])
    return (f"<b>The VQE numbers include the Perlmutter runs.</b> The {len(pm['cells'])} 2x4 duplicated-flux noisy VQE cells that the desktop could not run or finish ran on Perlmutter (jobs {jobs}; {pm['node_hours_total']:.3f} node-hours in all) and were merged {pm['merged_date']}; "
            f"all {pm['cells_ok']} of {pm['cells_total']} noisy VQE cells are now complete. After the one doubling that rule N4 allows, {len(pm['cells']) - n_flag} of the {len(pm['cells'])} Perlmutter cells meet the standard-error limit and {n_flag} are flagged, so their error bars are wide. "
            + ("The best noisy cell of every row is still the one-layer spin-network cell, at both lattices: the deeper duplicated-flux cells that were pending are worse." if spin1 else "The best noisy cell of a row is not always the one-layer spin-network cell (see the VQE tables).")
            + " The VQE report is 012 (regenerated by scripts/h_report.py).")


def build_caveats():
    pb = J(P24)["params"]["NBOOT"]
    b = J(F4 + "methods_b1.json")["B=0"]["with_diag"]["reps"]
    b3r = J(F4 + "methods_b3.json")["B=0"]["noiseless_product_formula"]["reps"]
    b2r = J(F4 + "methods_b2.json")["B=0"]["poor_reference_noiseless"]["reps"]
    nb23 = J(P23)["datasets"]["noiseless|B=0"]["bootstrap"]["B"]
    items = [
        f"<b>Two sets of 2x3 noisy samples.</b> The A1-A9 tables use the newest noisy samples (workstream E, results/f/physics_E.json); report 009 used the older samples of the same circuits and noise model (results/f/physics.json). The two agree within the shot-to-shot spread; A1 lists both. The B-tests at 2x3 that use noisy samples (B2c, B3, B7, B10, B11, B12) are still workstream F's runs on the old samples. The corrections of report 009 section 8 are in the JSON files this page reads.",
        f"<b>2x4 statistics are thinner.</b> The 2x4 bootstrap has {pb} resamples (2x3: {nb23}) and covers E_R - E_0 only; the 2x4 seed-averaged method tests use {b} to {b2r} seeds (2x3: 20), so their means and spreads are looser. Product-formula 2x4 runs are labelled \"noiseless (product formula)\": the class A circuits are exact on every codeword, so this is what they output noiselessly.",
        "<b>Protocol differences between the lattices.</b> In B3 the 2x4 sample columns use each circuit's own plan shots (unequal across k), while the 2x3 columns use equal shots per circuit. B2b at 2x3 has only the first reference for the noisy devices. B9 at 2x4 uses the fault-free fraction of the trajectory samples, at 2x3 the reference-hit fraction. B10 at 2x4 omits the by-reason breakdown and the inside-ideal-support test.",
        "<b>Not the same as hardware.</b> Every \"noisy\" SKQD number is a trajectory simulation with the published error rates of H2-2 and Helios-1 (a fast engine validated against the unmodified one, reports 002 and 007). Real devices have drift, crosstalk and leakage that these models omit. The 2x3 IBM pilot and the syntax-check jobs are the only device contacts.",
        "<b>Two noiseless sample sets at 2x4.</b> The noiseless column uses the compressed_noiseless_v1 shot plan (what workstream F analysed); explain/data/skqd_shots.json also holds the campaign's own 1x noiseless run, which has fewer shots at B = 1 and a different sample at B = 0. Both are valid draws from the same distribution; the glance table says which one a number comes from.",
        "<b>First-time analyses on this page.</b> The LSH 2x4 and twelve m7 2x3 and 2x4 noisy SKQD energies were computed by this page's driver from results/d/samples (the campaign folder results/campaign/samples/lsh_m7_2x4/<device> is empty, so explain/skqd_shots.html does not show them). Twelve m7 strings decode to every basis state with non-zero overlap (the five_encodings rule); ancilla flags of the chunks are not used, as in skqd_shots.py. Twelve m7 has no noiseless sample.",
        vqe_caveat(),
        "<b>Not done at 2x4, and why.</b> A8 (static charges): new codec, references and circuits needed. Noisy B1, B4: need circuits at other angles or without the diagonal layer. Noisy B2 poor reference: would need a new noisy circuit run. B3 beyond d = 5 noisy: no k >= 5 samples at 2x4. B10 neural decoder: not reproduced at either lattice. B14 noisy: class A exists at g^2 = 4 only. Frozen (uncompressed) 2x4 circuits: not sampled and their syntax check was blocked.",
    ]
    return [ul(items)]


# ================================================================================================ ASSEMBLE
def checks():
    ck = []
    sh = J("explain/data/skqd_shots.json")
    # 2x3: physics_E against skqd_shots (E's samples, same circuits)
    for name in NAMES:
        for sec in SECS:
            mine = J(P23)["datasets"][f"{name}|{sec}"]["point"]["E_R_minus_E0"]
            ref = sh["cells"]["dupflux_classA_2x3"]["series"][name][sec]["final_metrics"]["err"]
            ck.append({"name": f"2x3 {name} {sec}: A1 E_R - E_0, results/f/physics_E.json vs explain/data/skqd_shots.json", "mine": mine, "reference": ref,
                       "abs_diff": abs(mine - ref), "tol": 1e-9, "ok": abs(mine - ref) <= 1e-9})
    # 2x3: against the VQE comparison file (which read physics_E.json independently)
    vq = J(H + "compare/vqe_vs_skqd.json")["skqd_2x3"]
    for k, v in vq.items():
        name, sec = k.split("|")
        mine = J(P23)["datasets"][f"{name}|{sec}"]["point"]["E_R_minus_E0"]
        ck.append({"name": f"2x3 {k}: A1 E_R - E_0 vs results/h/compare/vqe_vs_skqd.json skqd_2x3", "mine": mine, "reference": v["E_R_minus_E0"],
                   "abs_diff": abs(mine - v["E_R_minus_E0"]), "tol": 1e-9, "ok": abs(mine - v["E_R_minus_E0"]) <= 1e-9})
    # 2x4: the driver's own checks (recomputed full plan vs skqd_shots.json) and a re-comparison here
    for name in NAMES:
        for sec in SECS:
            mine = J(P24)["datasets"][f"{name}|{sec}"]["point"]["E_R_minus_E0"]
            ref = sh["cells"]["dupflux_classA_v2_2x4"]["series"][name][sec]["final_metrics"]["err"]
            ck.append({"name": f"2x4 {name} {sec}: A1 E_R - E_0 at the full plan, results/f2x4/physics_2x4.json vs explain/data/skqd_shots.json", "mine": mine, "reference": ref,
                       "abs_diff": abs(mine - ref), "tol": 1e-9, "ok": abs(mine - ref) <= 1e-9})
    # exact E0 agreement (Lanczos 2x4 / dense 2x3 vs gate_CV Sector in skqd_shots)
    for lat, cellname in (("2x3", "dupflux_classA_2x3"), ("2x4", "dupflux_classA_v2_2x4")):
        for sec in SECS:
            mine = J(PH[lat])["exact"][sec]["E"][0]
            ref = sh["cells"][cellname]["sources"]["sector"][sec]["E0"]
            ck.append({"name": f"{lat} {sec}: exact E_0 vs skqd_shots.json sector E0", "mine": mine, "reference": ref, "abs_diff": abs(mine - ref), "tol": 1e-9, "ok": abs(mine - ref) <= 1e-9})
    # 2x4 other encodings, E_R - E_0 Lanczos vs dense
    for key, v in J(F4 + "other_encodings.json")["cells"].items():
        if "E_R_minus_E0_dense" in v:
            ck.append({"name": f"{key}: E_R - E_0 Lanczos vs dense Ritz (other_encodings.json)", "mine": v["E_R_minus_E0"], "reference": v["E_R_minus_E0_dense"],
                       "abs_diff": abs(v["E_R_minus_E0"] - v["E_R_minus_E0_dense"]), "tol": 1e-9, "ok": abs(v["E_R_minus_E0"] - v["E_R_minus_E0_dense"]) <= 1e-9})
    # VQE: Perlmutter runs and the HC compression panel
    def flag(name, ok, mine=None, reference=None):
        ck.append({"name": name, "mine": int(ok) if mine is None else mine, "reference": 1 if reference is None else reference,
                   "abs_diff": 0 if ok else 1, "tol": 0, "ok": bool(ok)})
    pm = vqe_perlmutter()
    flag("VQE Perlmutter: both import verifications (verify.json, verify_n4.json) are PASS", pm["verify_status"] == ["PASS", "PASS"])
    flag("VQE Perlmutter: every job COMPLETED with exit code 0 and a matching tar sha256, job ids equal in h5_summary.json", all(j["slurm_state"] == "COMPLETED" and j["exit_code"] == 0 and j["sha256_ok"] and j["job_matches_h5_summary"] for j in pm["jobs"]))
    flag("VQE Perlmutter: every planned chunk imported", pm["chunks_imported"] == pm["chunks_planned"], sum(pm["chunks_imported"]), sum(pm["chunks_planned"]))
    flag("VQE Perlmutter: chunk ranges tile, desktop chunks agree, recomputed chunks identical", pm["tiling_ok"] and pm["desktop_agreement_ok"] and pm["bitcheck_identical"])
    node_sum = sum(j["node_hours"] for j in pm["jobs"])
    ck.append({"name": "VQE Perlmutter: sum of the three job node-hours vs results/h/noisy/h5_summary.json perlmutter.node_hours_total", "mine": node_sum, "reference": pm["node_hours_total"], "abs_diff": abs(node_sum - pm["node_hours_total"]), "tol": 1e-9, "ok": abs(node_sum - pm["node_hours_total"]) <= 1e-9})
    flag("VQE Perlmutter: all cells COMPLETE, N5 and N7 PASS, h5_summary status PASS with every cell present", all(c["complete"] and c["N5"] == "PASS" and c["N7"] == "PASS" for c in pm["cells"]) and pm["h5_status"] == "PASS" and pm["cells_ok"] == pm["cells_total"])
    flag("VQE Perlmutter: N4 status of every cell agrees with its own rule (PASS exactly when se <= limit)", all((c["N4"] == "PASS") == (c["se"] <= c["N4_limit"]) for c in pm["cells"]))
    vqc = J(H + "compare/vqe_vs_skqd.json")
    mm = 0.0
    for c in pm["cells"]:
        row = [r for r in vqc["vqe_noisy_cells"] if r["lattice"] == "2x4" and r["encoding"] == "dupflux" and r["device"] == c["device"] and r["sector"] == c["sector"] and r["variant"] == c["variant"] and r["L"] == c["L"]]
        mm = max(mm, abs(row[0]["E_PS_minus_E0"] - c["E_PS_minus_E0"]) if len(row) == 1 else 1.0)
    ck.append({"name": "VQE Perlmutter: E_PS - E_0 of the 12 cell files vs results/h/compare/vqe_vs_skqd.json vqe_noisy_cells (max abs diff)", "mine": 12, "reference": len(pm["cells"]), "abs_diff": mm, "tol": 1e-12, "ok": mm <= 1e-12 and len(pm["cells"]) == 12})
    hc = hc_compression()
    for enc, units in hc["encodings"].items():
        RL = hc["rounds"][1]
        r0, rL = J(HRF(0))["level"][enc], J(HRF(RL))["level"][enc]
        flag(f"HC panel, {enc}: the units of every committed round (0..{RL}) are the same set, and the page lists every one of them", all(set(J(HRF(r))["level"][enc]) == {u["unit"] for u in units} for r in hc["all_rounds"]), len(units), len(rL))
        flag(f"HC panel, {enc}: every unit valid in every committed round (0..{RL})", all(all(u["valid"].values()) for u in units))
        worst = max(max(u["X1"].values()) for u in units)
        ck.append({"name": f"HC panel, {enc}: largest X1 error over all units and all committed rounds vs the exactness limit (results/h/compare small_angle_finding.x1_tolerance_HC)", "mine": worst, "reference": hc["x1_tolerance"], "abs_diff": max(0.0, worst - hc["x1_tolerance"]), "tol": 0, "ok": worst <= hc["x1_tolerance"]})
        dd = 0.0
        for u in units:
            for i in range(3):
                a, b = r0[u["unit"]]["after"]["cost_key"][i], rL[u["unit"]]["after"]["cost_key"][i]
                dd = max(dd, abs(u["pct"][i] - 100.0 * (b - a) / a), abs(u["key0"][i] - a), abs(u["keyL"][i] - b))
        ck.append({"name": f"HC panel, {enc}: percentage change and both cost keys (round 0, round {RL}) recomputed from the round files (max abs diff)", "mine": len(units), "reference": len(units), "abs_diff": dd, "tol": 1e-9, "ok": dd <= 1e-9})
        nmono = sum(1 for u in units for a, b in zip(hc["all_rounds"], hc["all_rounds"][1:]) if u["keys"][str(b)] <= u["keys"][str(a)])
        flag(f"HC panel, {enc}: no unit's cost key rises from one committed round to the next (the loop adopts only lower keys)", nmono == len(units) * (len(hc["all_rounds"]) - 1), nmono, len(units) * (len(hc["all_rounds"]) - 1))
    flag(f"HC panel: round files 0 and {hc['rounds'][1]} both exist and the plan's last round is not before round {hc['rounds'][1]}", all(r in hc["available_rounds"] for r in hc["rounds"]) and hc["plan_last_round"] >= hc["rounds"][1])
    # VQE detail section (13)
    vd = vqe_detail_data()
    dd = max(abs(a - b) for r in vd["h7"] for a, b in zip(r["start"], r["noiseless_start_case_x"]))
    ck.append({"name": "VQE detail: H7 start angles (results/h/opt/*.json start.x) vs the noiseless optimum of the same case (levels[1].best_x), max abs diff", "mine": len(vd["h7"]), "reference": 4, "abs_diff": dd, "tol": 1e-12, "ok": dd <= 1e-12 and len(vd["h7"]) == 4})
    n6a, n6b = vd["N6"], vd["N6_h5"]
    dd = max(abs(n6a[k] - n6b[k]) for k in ("E_shot", "E_PS_stratified", "z_sigma_shot", "shots"))
    ck.append({"name": "VQE detail: N6 cross-check in results/h/compare/vqe_vs_skqd.json vs results/h/noisy/h5_summary.json", "mine": n6a["z_sigma_shot"], "reference": n6b["z_sigma_shot"], "abs_diff": dd, "tol": 0, "ok": dd == 0 and n6a["status"] == "PASS" and abs(n6a["z_sigma_shot"]) <= 3})
    shas = {J(c["file"] if c["file"].startswith(S) else S + c["file"])["noise_spec"]["sha256"] for c in vd["cells"]}
    flag("VQE detail: every noisy cell's noise_spec sha256 equals the sha256 of " + NOISE_Q + " as read now", shas == {vd["noise_sha"]}, len(shas), 1)
    plq = all(any(x.startswith("plaq") for x in J(c["file"] if c["file"].startswith(S) else S + c["file"])["sets"]) for c in vd["cells"])
    flag("VQE detail: every noisy cell (HD included) evaluates the energy over plaquette groups too (key sets), so the energy is the full Hamiltonian", plq, sum(1 for c in vd["cells"]), len(vd["cells"]))
    for lat in LATS:
        a, b = vd["vacuum"][lat]["weight"], vd["vacuum_pkg_F0"][lat]
        ck.append({"name": f"VQE detail, {lat}: vacuum weight in the ground state (probe file) vs F_0 of the PKG-order L = 1 optimum (results/h/compare vqe_noiseless_variants), finding 4", "mine": a, "reference": b, "abs_diff": abs(a - b), "tol": 1e-6, "ok": abs(a - b) <= 1e-6})
        bb = vd["b1"][lat]
        flag(f"VQE detail, {lat}: B = 1 winning sign pattern at L* equals the exact signs, V6 PASS", bb["winner_signs"] == bb["exact_signs"] and bb["status"] == "PASS")
    flag("VQE detail: number of noisy cells listed equals h5_summary cells_total", len(vd["cells"]) == vd["cells_total"], len(vd["cells"]), vd["cells_total"])
    # A1 rare-state block (explain/data/rare_states.json, written by explain/data/rare_states.py)
    R = J(RARE)
    for lat in LATS:
        for name in NAMES:
            for sec in SECS:
                k = rare_key(lat, name, sec)
                d = R["datasets"][k]
                mine, ref = d["summary"]["E_R"], J(PH[lat])["datasets"][f"{name}|{sec}"]["point"]["E_R"]
                ck.append({"name": f"{lat} {name} {sec}: A1 rare states, E_R with nothing removed (rare_states.json) vs the A1 point E_R ({PH[lat]})",
                           "mine": mine, "reference": ref, "abs_diff": abs(mine - ref), "tol": 1e-10, "ok": abs(mine - ref) <= 1e-10})
                lo = min(min(d["states"]["dE"]), min(x for x in d["states"]["dE_direct"] if x is not None))
                ck.append({"name": f"{lat} {name} {sec}: A1 rare states, smallest dE (secular, all {len(d['states']['dE'])} states; direct, {sum(1 for x in d['states']['dE_direct'] if x is not None)} states) >= -1e-12",
                           "mine": lo, "reference": -1e-12, "abs_diff": max(0.0, -1e-12 - lo), "tol": 0, "ok": lo >= -1e-12})
                dd = max(abs(a - b) for a, b in zip(d["states"]["dE"], d["states"]["dE_direct"]) if b is not None)
                tl = R["params"]["TOL_DIRECT"]
                ck.append({"name": f"{lat} {name} {sec}: A1 rare states, dE by direct re-diagonalization vs secular equation (max abs diff)",
                           "mine": dd, "reference": 0.0, "abs_diff": dd, "tol": tl, "ok": dd <= tl})
                same = (d["a1"]["bootstrap_ci95"] == J(PH[lat])["datasets"][f"{name}|{sec}"]["bootstrap"]["stats"]["E_R_minus_E0"]["ci95"]
                        and d["a1"]["bootstrap_seed"] == J(PH[lat])["datasets"][f"{name}|{sec}"]["bootstrap"]["seed"]
                        and d["a1"]["source"] == J(PH[lat])["datasets"][f"{name}|{sec}"]["source"])
                flag(f"{lat} {name} {sec}: A1 rare states built from the A1 data set (same sample source, bootstrap seed and range as {PH[lat]})", same)
    flag(f"A1 rare states: all {R['n_checks']} checks inside explain/data/rare_states.json pass (point, replica reproduction, miss probability, solver agreement)",
         R["n_failed"] == 0, R["n_checks"] - R["n_failed"], R["n_checks"])
    # A1 two-ends panel (explain/data/rare_ends.json, written by explain/data/rare_ends.py)
    RE = J(RARE_ENDS)
    rpage = rare_ends_page()
    for lat in LATS:
        for name in NAMES:
            for sec in SECS:
                k = rare_key(lat, name, sec)
                d = RE["datasets"][k]
                src = J(PH[lat])["datasets"][f"{name}|{sec}"]
                c = d["checks"]["all_replicas_reproduced"]
                ck.append({"name": f"{lat} {name} {sec}: A1 ends, all {c['n']} replica energies recomputed with the recorded seed vs the stored ones (max abs diff)",
                           "mine": c["max_abs_diff"], "reference": 0.0, "abs_diff": c["max_abs_diff"], "tol": 1e-10, "ok": c["max_abs_diff"] <= 1e-10})
                for j, e in enumerate(("lower", "upper")):
                    a, b = d["ci95_mine"][j], src["bootstrap"]["stats"]["E_R_minus_E0"]["ci95"][j]
                    ck.append({"name": f"{lat} {name} {sec}: A1 ends, {e} end = numpy.percentile of the recomputed replicas vs the stored ci95 ({PH[lat]})",
                               "mine": a, "reference": b, "abs_diff": abs(a - b), "tol": 1e-12, "ok": abs(a - b) <= 1e-12})
                    v = d["ends"][e]["value_interp"]
                    ck.append({"name": f"{lat} {name} {sec}: A1 ends, {e} end from the two named replicas and the interpolation weight vs the stored ci95",
                               "mine": v, "reference": b, "abs_diff": abs(v - b), "tol": 1e-12, "ok": abs(v - b) <= 1e-12})
                    # independent: sort the STORED replica values here and compare the two neighbours with the named replicas
                    stv = sorted(src["bootstrap"]["E_R_minus_E0_values"] if lat == "2x4" else
                                 [x - src["point"]["E0"] for x in src["bootstrap"]["E_R_values"]])
                    r0, r1 = d["ends"][e]["ranks"]
                    dd = max(abs(stv[r0] - d["ends"][e]["energies"][0]), abs(stv[r1] - d["ends"][e]["energies"][1]))
                    ck.append({"name": f"{lat} {name} {sec}: A1 ends, {e} end: sorted stored replica values at ranks {r0}, {r1} vs the energies of replicas {d['ends'][e]['replicas']}",
                               "mine": dd, "reference": 0.0, "abs_diff": dd, "tol": 1e-10, "ok": dd <= 1e-10})
                flag(f"{lat} {name} {sec}: A1 ends, every replica's missed states by count class add up to its number of missed states, and its listed top states are sorted by dE",
                     all(sum(r["by_class"]) == r["n_missed"] for r in d["replicas"])
                     and all(all(J(RARE)["datasets"][k]["states"]["dE"][x] >= J(RARE)["datasets"][k]["states"]["dE"][y] for x, y in zip(r["top"], r["top"][1:])) for r in d["replicas"]))
                flag(f"{lat} {name} {sec}: A1 ends built from the A1 data set (bootstrap B and seed as {PH[lat]})",
                     d["B"] == src["bootstrap"]["B"] and d["seed"] == src["bootstrap"]["seed"])
                pg = rpage["datasets"][k]["rep"]
                rel = max(abs(pg[f][b] - d["replicas"][b][src_f]) / max(abs(d["replicas"][b][src_f]), 1e-300)
                          for f, src_f in (("E", "E_R_minus_E0"), ("ts", "true_shift"), ("add", "additive"), ("tk", "topk_additive"))
                          for b in range(d["B"]))
                ck.append({"name": f"{lat} {name} {sec}: A1 ends, page display copy (rounded to {RARE_DIGITS} digits) vs rare_ends.json (max relative diff)",
                           "mine": rel, "reference": 0.0, "abs_diff": rel, "tol": 5e-6, "ok": rel <= 5e-6})
    flag(f"A1 ends: all {RE['n_checks']} checks inside explain/data/rare_ends.json pass (S, subsets, replica reproduction, percentiles, interpolation, E_R >= point)",
         RE["n_failed"] == 0, RE["n_checks"] - RE["n_failed"], RE["n_checks"])
    # VQE on the compressed circuits hc_v1
    hd = vqe_hc_data()
    hsm = J(HCV_SUM)
    nfile = len(hd["files"])
    ncomp = sum(1 for c in hd["cells"] if c["status"] == "COMPLETE")
    nhc = sum(1 for c in hd["cells"] if c.get("circuits") == "hc_v1")
    ok = hsm["status"] == "PASS" and hsm["N6"]["status"] == "PASS" and hsm["cells_total"] == hsm["cells_ok"] == hsm["cells_present"] == nfile == ncomp == nhc == len(hsm["rows"])
    ck.append({"name": f"VQE hc_v1: h5_summary.json status PASS, N6 PASS, cells_total = cells_ok = cells_present = number of rows = cell files read = COMPLETE cells = cells with circuits hc_v1 ({hsm['cells_total']}/{hsm['cells_ok']}/{hsm['cells_present']}/{len(hsm['rows'])}/{nfile}/{ncomp}/{nhc})",
               "mine": nfile, "reference": hsm["cells_total"], "abs_diff": abs(nfile - hsm["cells_total"]), "tol": 0, "ok": ok})
    dd, nr = 0.0, 0
    for row in hsm["rows"]:
        with open(os.path.join(ROOT, S + row["cell"])) as fh:
            c = json.load(fh)
        for k in ("E_PS_minus_E0", "se_E_PS", "Y", "P0", "E0"):
            dd = max(dd, abs(row[k] - (c["E0_exact"] if k == "E0" else c[k])))
        dd = max(dd, abs(row["n_2q"] - c["n_2q"]))
        nr += row["status"] == c["status"]
    ck.append({"name": "VQE hc_v1: every h5_summary.json row (E_PS - E_0, se, Y, P0, E_0, n_2q, status) vs its cell file (max abs diff)", "mine": nr, "reference": len(hsm["rows"]), "abs_diff": dd, "tol": 1e-12, "ok": dd <= 1e-12 and nr == len(hsm["rows"])})
    dd, nm = 0.0, 0
    for c in hd["cells"]:
        o = hd["orig"].get(_ckey(c))
        if o is None:
            nm += 1
            continue
        with open(os.path.join(ROOT, S + o["file"])) as fh:
            oc = json.load(fh)
        nm += oc["angles_source"] != c["angles_source"] or oc["E_noiseless_minus_E0"] != c["E_noiseless_minus_E0"] and abs(oc["E_noiseless_minus_E0"] - c["E_noiseless_minus_E0"]) > 1e-12
        dd = max(dd, abs(oc["E0_exact"] - c["E0_exact"]))
    ck.append({"name": "VQE hc_v1: every compressed cell has an original cell of the same encoding/lattice/device/sector/variant/mode/L with the same angles_source and noiseless E - E_0 (1e-12), so holds_partner_state of the original applies; E_0 max abs diff",
               "mine": len(hd["cells"]) - nm, "reference": len(hd["cells"]), "abs_diff": dd, "tol": 1e-12, "ok": nm == 0 and dd <= 1e-12})
    nrep = sum(1 for r in hd["rows"] for t in ("all", "gs") if r[t]["orig"]["recomputed"]["file"] == r[t]["orig"]["file"] and r[t]["orig"]["recomputed"]["E"] == r[t]["orig"]["E"])
    ck.append({"name": "VQE hc_v1: the best-cell rule of this page applied to the original cells reproduces vqe_vs_skqd.json vqe_noisy_best overall and overall_ground_state_only (rows x 2)",
               "mine": nrep, "reference": 2 * len(hd["rows"]), "abs_diff": 2 * len(hd["rows"]) - nrep, "tol": 0, "ok": nrep == 2 * len(hd["rows"])})
    tabs = {b["id"]: b for b in build_vqe_hc() if b.get("t") == "table"}
    gl = build_glance()[0]
    dd, nchk = 0.0, 0
    for r in hd["rows"]:
        for t in ("all", "gs"):
            h = r[t]["hc"]
            with open(os.path.join(ROOT, h["file"])) as fh:
                c = json.load(fh)
            with open(os.path.join(ROOT, S + h["orig_same_cell_file"])) as fh:
                oc = json.load(fh)
            dd = max(dd, abs(h["E"] - c["E_PS_minus_E0"]), abs(h["se"] - c["se_E_PS"]), abs(h["n_2q"] - c["n_2q"]), abs(h["n_2q_orig_same_cell"] - oc["n_2q"]),
                     abs(r[t]["ratio_hc_over_skqd"] - c["E_PS_minus_E0"] / r["skqd"]))
            nchk += 1
        # the displayed cells: main table row, glance cell
        lab = DISP[r["dev"]]
        row = [x for x in tabs["vqe_hc"]["rows"] if x[0] == r["lat"] and x[1] == r["sec"] and x[2] == lab][0]
        h = r["all"]["hc"]
        with open(os.path.join(ROOT, h["file"])) as fh:
            c = json.load(fh)
        dd = max(dd, abs(row[5] - c["E_PS_minus_E0"]), abs(row[6] - c["se_E_PS"]), abs(row[8] - c["n_2q"]), abs(row[3]["v"] - J(PH[r["lat"]])["datasets"][f"{r['dev']}|{r['sec']}"]["point"]["E_R_minus_E0"]))
        dd = max(dd, abs(row[4]["v"] - J(H + "compare/vqe_vs_skqd.json")["vqe_noisy_best"][f"{r['lat']}|{r['dev']}|{r['sec']}"]["overall"]["E_PS_minus_E0"]))
        grow = [x for x in gl["rows"] if x[0] == f"{r['lat']} {r['sec']}"][0]
        dd = max(dd, abs(grow[9 + HCV_DEVS.index(r["dev"])]["v"] - c["E_PS_minus_E0"]))
        nchk += 1
        if "vqe_hc_gs" in tabs:
            for x in tabs["vqe_hc_gs"]["rows"]:
                if x[0] == r["lat"] and x[1] == r["sec"] and x[2] == lab:
                    with open(os.path.join(ROOT, r["gs"]["hc"]["file"])) as fh:
                        cg = json.load(fh)
                    dd = max(dd, abs(x[5] - cg["E_PS_minus_E0"]), abs(x[6] - cg["se_E_PS"]), abs(x[8] - cg["n_2q"]))
                    nchk += 1
    ck.append({"name": f"VQE hc_v1: every displayed compressed value (both tables, glance columns: E_PS - E_0, se, n_2q, original n_2q, ratios, SKQD and original VQE references) vs a fresh read of its source file ({nchk} row checks, max abs diff)",
               "mine": nchk, "reference": nchk, "abs_diff": dd, "tol": 1e-12, "ok": dd <= 1e-12})
    # re-read of every traced value
    bad = 0
    fresh = {}
    for rel, path, val in TRACE:
        if rel not in fresh:
            with open(os.path.join(ROOT, rel)) as fh:
                fresh[rel] = json.load(fh)
        o = fresh[rel]
        for q in path:
            o = o[q]
        if o != val:
            bad += 1
    ck.append({"name": f"re-read of {len(TRACE)} traced scalar values from their source files", "mine": len(TRACE) - bad, "reference": len(TRACE), "abs_diff": bad, "tol": 0, "ok": bad == 0})
    # B2: the reading "noise widens the poor reference's subspace" (text of b2_noise_reading)
    nl, nz = J(F + "methods_b2.json")["B=1"]["poor_ref"], J(F + "b2_noisy_summary.json")
    for dev in ("quantinuum_h2_2", "quantinuum_helios_1"):
        v = nz[dev + "|B=1"]["poor"]
        ok = (v["E_R_minus_E0"] < nl["E_R_minus_E0"]["mean"] and v["size"] > nl["size"]["max"] and v["recall_S999"] > nl["recall_S999"]["max"])
        ck.append({"name": f"B2 {dev} B=1 poor reference: noisy error below the noiseless mean; |B| and recall above every noiseless seed",
                   "mine": v["E_R_minus_E0"], "reference": nl["E_R_minus_E0"]["mean"], "abs_diff": abs(v["E_R_minus_E0"] - nl["E_R_minus_E0"]["mean"]), "tol": None, "ok": bool(ok)})
    return ck


def prov_dates():
    out = {}
    for rel in [F + x for x in ("physics_E.json", "physics.json", "methods_b1.json", "methods_b2.json", "b2_noisy_summary.json", "methods_b3.json", "methods_b4.json", "methods_b5.json", "methods_b6.json", "methods_b7.json", "methods_b8b9.json", "b10_repair.json", "methods_b11.json", "methods_b12.json", "methods_b13.json", "b14_nn.json", "a8_static.json")] + \
               [F4 + x for x in ("physics_2x4.json", "methods_b1.json", "methods_b2.json", "methods_b3.json", "methods_b4.json", "methods_b5.json", "methods_b6.json", "methods_b7.json", "methods_b8b9.json", "methods_b10.json", "methods_b11.json", "methods_b12.json", "methods_b13.json", "methods_b14.json", "other_encodings.json")] + \
               [H + "compare/vqe_vs_skqd.json", H + "noiseless/summary.json", H5S, NOISE_Q, H + "probe/p1_hva_noiseless_2x3.json", HRF(0), HRF(HC_ROUNDS[1]), "explain/data/skqd_shots.json", "explain/data/skqd_costs.json", RARE, RARE_ENDS, "validation/K0_2x3_2x4.json", "validation/K1_2x3_fpilot.json"]:
        d = J(rel)
        pv = d.get("provenance") if isinstance(d, dict) else None
        utc = None
        if isinstance(pv, dict):
            utc = pv.get("utc")
        git = pv.get("git_commit") or pv.get("git") if isinstance(pv, dict) else None
        out[rel] = {"utc": utc, "git": git if isinstance(git, str) else (git.get("commit") if isinstance(git, dict) else None),
                    "file_mtime_utc": datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(ROOT, rel)), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")}
    return out


TERMS = [
    ["SKQD (sample-based Krylov quantum diagonalization)", "Run short circuits that start from a reference basis state and apply one time step of the Hamiltonian (k = 1, 2, 3, 4 steps), measure, and keep the bit strings that decode to valid states of the sector. The Hamiltonian is then diagonalized exactly on a classical computer inside the span of those states (plus the references)."],
    ["Ritz energy E_R", "The lowest eigenvalue of H inside the sampled subspace. It is never below the true ground energy E_0 (variational), so E_R - E_0 >= 0 is the error."],
    ["Weinstein interval", "[E_R - r_H, E_R] with r_H the norm of (H - E_R) applied to the Ritz vector. It contains an exact eigenvalue; it contains E_0 when the level nearest E_R is the ground level."],
    ["Kato-Temple interval", "[E_R - r_H^2 / (a - E_R), E_R], valid when a is a lower bound on the next level above the ground state; narrower than Weinstein when it applies. Here a = the exact E_1 (simulation only)."],
    ["Sector, B = 0 and B = 1", "The gauge-invariant states with baryon number B. B = 0 contains the vacuum; B = 1 has one extra baryon, and its ground level is a near-degenerate doublet (the baryon at one end of the ladder or the other)."],
    ["Reference state", "A basis state the circuit starts from. The package uses several per sector (8 at 2x3 B = 0, 11 at 2x4 B = 0)."],
    ["Recall", "Fraction of the smallest set of basis states carrying 99.9 % of the exact ground-state weight (S99.9) that the sampled subspace contains."],
    ["Shot", "One run of a circuit that ends in one measured bit string."],
    ["Clean fraction f", "Probability that a shot has no fault at all, f = product over error locations of (1 - p), including readout. Noisy SKQD shot plans scale as 1 / f."],
    ["Noisy simulator", "A classical simulation of the circuit with the published error rates of a device (here Quantinuum H2-2 and Helios-1), drawing fault locations per shot (trajectories). No real device is involved."],
    ["Class A / class B", "Compressed circuit families. Class A is exact as an operator on every valid lattice state; class B is exact only on its own reference state (fewer gates)."],
    ["dupflux, spin network (spinnet) m7, LSH m7, twelve m7", "Four ways of storing the gauge-field state in qubits: duplicated flux (each link flux bit stored at both end vertices), spin network, LSH (loop-string-hadron) and a 12-qubit-per-vertex-style encoding. They give different gate counts and different fault exposure for the same physics."],
    ["Product formula", "The exact time evolution written as a product of exponentials of the Hamiltonian's pieces; the noiseless output of a class A circuit equals it to rounding (about 1e-14)."],
    ["VQE (variational quantum eigensolver)", "A circuit with adjustable angles prepares a trial state; the measured energy is minimized by a classical optimiser. The result is an upper bound on E_0 only if the state stays in the right sector."],
    ["Optimistic for VQE", "Label on every noisy VQE number: the energies assume ideal measurement of the hop and plaquette terms (no rotation circuits, no readout error), shot noise added by formula. A real run would do worse."],
    ["Post-selection / yield Y", "Keeping only shots that decode to a valid sector state; Y is the fraction kept. E_PS is the energy of the kept shots."],
    ["HQC", "H-System Quantum Credit, Quantinuum's billing unit; the syntax checker returns the cost a job would have but runs and charges nothing."],
    ["Syntax checker (H2-2SC)", "A Quantinuum service that compiles a circuit as the machine would and returns zeros for every shot. It proves the circuit is accepted and gives its cost; it says nothing about physics."],
    ["Bootstrap", "Resample the shots of each circuit with replacement and recompute; the 2.5-97.5 % range indicates the spread. Because resampling loses distinct states, the bootstrap mean sits above the point value; the range is a spread indicator, not a centred error bar."],
]


def build_shots():
    """Compact copy of explain/data/skqd_shots.json for the shot animations on the page (values copied, nothing recomputed).

    Per cell / series / sector: the checkpoint arrays (T, accepted, acc_frac, distinct_accepted, size, W, E_R_minus_E0), N, sector_dim,
    final_metrics, fault statistics; per cell: the sector facts and the 40-shot strips (bit string, differing qubits,
    accepted / new flags).  Copied verbatim; see explain/data/skqd_shots.json for the definitions.
    """
    sh = J("explain/data/skqd_shots.json")
    keep_ser = ("T", "accepted", "acc_frac", "distinct_accepted", "size", "W", "E_R_minus_E0", "N", "sector_dim", "E0", "n_refs", "final_metrics", "fault", "W_refs_only", "crossings")
    keep_row = ("i", "bits", "diff", "nf", "acc", "new", "is_ref_state", "is_any_ref")
    keep_strip = ("circuit", "reference", "k", "n_data", "f_gate", "p_ref_exact_encoded")
    cells = {}
    for name, c in sh["cells"].items():
        ser = {dev: {sec: {k: d[k] for k in keep_ser if k in d} for sec, d in bs.items()} for dev, bs in c["series"].items()}
        strips = {}
        for dev, st in c.get("strips", {}).items():
            strips[dev] = {k: st[k] for k in keep_strip if k in st}
            strips[dev]["rows"] = [{k: r[k] for k in keep_row if k in r} for r in st["rows"]]
        cells[name] = {"family": c["family"], "lattice": c["lattice"], "sector": c["sources"]["sector"], "series": ser, "strips": strips}
    return {"source": "explain/data/skqd_shots.json", "cells": cells, "cell_labels": sh["cell_labels"], "n_checkpoints": sh["n_checkpoints"],
            "strip_n": sh["strip_n"], "provenance": sh["provenance"]}


def git_short():
    return subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def main():
    load_all_sources()
    sections = []
    sections.append({"id": "glance", "title": "1. At a glance", "lede": "The best result of each kind for each lattice and sector, with the exact ground energy, the certificate where one exists, shots and circuit family. Energy errors are in lattice energy units at coupling g^2 = 4 and mass m = 0.75.", "blocks": build_glance()})
    sections.append({"id": "atests", "title": "2a. Physics observables A1 to A9, at 2x3 and 2x4", "lede": "Each test is shown for both lattices, both sectors and the three SKQD data sets (noiseless, H2-2 and Helios-1 noisy simulation) on the duplicated-flux class A circuits. 2x3 values are the newest (workstream E samples); 2x4 values are computed by this page's driver from the existing 2x4 samples with workstream F's analysis code.", "blocks": a_blocks()})
    sections.append({"id": "btests", "title": "2b. Method tests B1 to B14, at 2x3 and 2x4", "lede": "Same arrangement. Where a test needs circuits or runs that do not exist it is marked \"not done\" with the reason.", "blocks": b_blocks()})
    sections.append({"id": "other", "title": "3. Other encodings", "lede": "SKQD energy error per device for the spin network, LSH, duplicated flux class B and twelve encodings, and the gate counts and clean fractions behind them.", "blocks": build_other()})
    sections.append({"id": "hw", "title": "4. Real-hardware runs", "lede": "Everything that touched a real device or its checker at 2x3 and 2x4.", "blocks": build_hw()})
    sections.append({"id": "vqe", "title": "5. VQE", "lede": "Workstream H (report 012): the variational eigensolver at 2x3 and 2x4, without and with device noise, against SKQD.", "blocks": build_vqe()})
    sections.append({"id": "meaning", "title": "6. What this means", "lede": "Plain-English reading of the tables above; every number is read from the same JSON files.", "blocks": build_meaning()})
    sections.append({"id": "caveats", "title": "7. Caveats and what was not done", "lede": "", "blocks": build_caveats()})
    sections.append({"id": "vqedetail", "title": "13. VQE in detail: how it was measured and what it found", "lede": "Workstream H, step by step: the circuit and its layers, the parts of the Hamiltonian it contains, the start state, the optimiser, the noise model, how the energy was computed, why every noisy number is optimistic for VQE, and the full results.", "blocks": build_vqe_detail()})
    rare = rare_page()
    rare_ends = rare_ends_page()
    ck = checks()
    git = git_short()
    data = {
        "g2": g(P23, "params", "g2"), "m": g(P23, "params", "m"),
        "sections": sections, "terms": TERMS, "checks": ck, "dates": prov_dates(),
        "vqe_perlmutter": vqe_perlmutter(),
        "hc": hc_compression(),
        "n_traced_values": len(TRACE),
        "shots": build_shots(),
        "rare": rare,
        "rare_ends": rare_ends,
        "provenance": {"git": git, "command": "python explain/data/results_2x3_2x4.py", "utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")},
    }
    with open(OUT, "w") as fh:
        json.dump(data, fh, indent=1)
    if os.path.exists(PAGE):
        with open(PAGE) as fh:
            html = fh.read()
        blob = json.dumps(data).replace("<", "\\u003c")
        new, n = re.subn(r'(<script id="res-data" type="application/json">).*?(</script>)', lambda m: m.group(1) + blob + m.group(2), html, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError("data block not found exactly once in results_2x3_2x4.html")
        with open(PAGE, "w") as fh:
            fh.write(new)
        print("injected into", PAGE)
    bad = [c for c in ck if not c["ok"]]
    print("wrote", OUT, "| checks", len(ck), "failed", len(bad), "| traced values", len(TRACE))
    for c in bad:
        print("FAIL", c["name"], c["mine"], c["reference"], c["abs_diff"])
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
