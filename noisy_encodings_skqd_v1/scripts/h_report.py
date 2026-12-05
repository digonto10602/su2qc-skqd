#!/usr/bin/env python
"""Workstream H, step H8: generate the VQE report from results/h/compare/vqe_vs_skqd.json (scripts/h_compare.py).

Plan in force: notes/PLAN-H-vqe.md (H8 row of section 6).

Usage:  python scripts/h_report.py <report path, from ~/.claude/bin/next-num noisy_encodings_skqd_v1/reports vqe>

Rules enforced here (the script exits non-zero and writes nothing if one fails):
  1. Every number printed in the report is produced by the formatter of this script from a value that is read from a
     JSON file, and that value is found (exact float equality) among the numeric leaves of the JSON files under
     results/h/ or of results/f/physics_E.json.  After rendering, the report text is scanned: every numeric token must
     be one that the formatter produced.  Excluded from the scan, because they are names and not quantities: code
     spans (file names, keys, quoted plan text), link targets, arXiv identifiers, dates, lattice labels such as 2x3,
     sector labels B=0 / B=1, tokens glued to letters (V4, H8, L1, E_0), heading and list numbering, and references
     of the form "section N" to the plan.
  2. Every noisy VQE number is followed by "(optimistic for VQE)": ideal measurement of the hop and plaquette sets
     (no basis-rotation circuits), no readout error, shot noise only by formula (plan section 4, owner decision D4).
  3. arXiv identifiers of the plan's section 7 are classified from records in this repository (no web access here):
     verified only if an earlier record states that the abstract page was fetched; otherwise "unverified".
"""
from __future__ import annotations

import glob
import json
import math
import os
import re
import subprocess
import sys

STUDY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(STUDY)
CMP = "results/h/compare/vqe_vs_skqd.json"
CHECK_OUT = "results/h/compare/report_check.json"
OPT = "(optimistic for VQE)"
DEV_NAME = {"quantinuum_h2_2": "H2-2", "quantinuum_helios_1": "Helios-1"}
ENC_NAME = {"dupflux": "duplicated flux", "spinnet": "spin network"}


def die(msg):
    raise SystemExit(f"h_report: {msg}")


def load(relpath):
    with open(os.path.join(STUDY, relpath)) as fh:
        return json.load(fh)


# --------------------------------------------------------------------------------------------- allowed values
def json_leaves():
    files = sorted(glob.glob(os.path.join(STUDY, "results/h/**/*.json"), recursive=True))
    files.append(os.path.join(STUDY, "results/f/physics_E.json"))
    vals = set()

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, (int, float)) and not isinstance(o, bool):
            vals.add(float(o))
    for f in files:
        if os.path.basename(f) == os.path.basename(CHECK_OUT):
            continue                                 # this script's own output is not a source
        with open(f) as fh:
            walk(json.load(fh))
    return vals, len(files)


# --------------------------------------------------------------------------------------------- number formatter
class Numbers:
    def __init__(self, leaves):
        self.leaves = leaves
        self.rendered = {}                           # string -> list of (value, source)
        self.noisy_uses = 0

    def _reg(self, s, value, src):
        if value is None or (isinstance(value, float) and not math.isfinite(value)):
            die(f"value for {src!r} is {value!r}")
        if float(value) not in self.leaves:
            die(f"value {value!r} ({src}) is not a numeric leaf of results/h/**/*.json or results/f/physics_E.json")
        self.rendered.setdefault(s, []).append((value, src))
        return s

    def f(self, v, d, src="", noisy=False):
        s = self._reg(f"{v:.{d}f}", v, src)
        return self._lab(s, noisy)

    def e(self, v, sig=3, src="", noisy=False):
        m, ex = f"{v:.{sig - 1}e}".split("e")
        s = self._reg(m if int(ex) == 0 else f"{m}e{int(ex)}", v, src)
        return self._lab(s, noisy)

    def i(self, v, src="", noisy=False):
        if float(v) != round(float(v)):
            die(f"{src}: {v!r} is not an integer")
        s = self._reg(f"{int(round(v))}", v, src)
        return self._lab(s, noisy)

    def r(self, v, src="", noisy=False):
        """A ratio rounded to the nearest integer (the value itself must be a JSON leaf)."""
        s = self._reg(f"{int(round(v))}", v, src)
        return self._lab(s, noisy)

    def pm(self, v, se, d, src="", noisy=False):
        a = self._reg(f"{v:.{d}f}", v, src)
        b = self._reg(f"{se:.{d}f}", se, src + " se")
        return self._lab(f"{a} ± {b}", noisy)

    def _lab(self, s, noisy):
        if noisy:
            self.noisy_uses += 1
            return f"{s} {OPT}"
        return s


# --------------------------------------------------------------------------------------------- text scan
NUM_RE = re.compile(r"(?<![A-Za-z0-9_.^{}\\/:#'])(-?\d+(?:\.\d+)?(?:e-?\d+)?)(?![A-Za-z0-9_]|\.\d)")


def strip_names(text):
    t = re.sub(r"`[^`\n]*`", " ", text)                                  # code spans
    t = re.sub(r"\]\([^)]*\)", "] ", t)                                  # link targets
    t = re.sub(r"arXiv:\d{4}\.\d{4,5}", " ", t)                          # arXiv identifiers
    t = re.sub(r"\b\d{4}-\d{2}-\d{2}(T[0-9:]+Z)?\b", " ", t)             # dates
    t = re.sub(r"\b\d+x\d+\b", " ", t)                                   # lattice labels
    t = re.sub(r"\bB=[01]\b", " ", t)                                    # sector labels
    t = re.sub(r"\b(H2-2|Helios-1)\b", " ", t)                           # device names
    t = re.sub(r"(?m)^(#+\s*)\d+(\.\d+)*\.?", r"\1", t)                  # heading numbering
    t = re.sub(r"(?m)^(\s*)\d+\.\s", r"\1", t)                           # list numbering
    t = re.sub(r"\bsections? \d+(?:\.\d+)?(?:(?:, | and )\d+(?:\.\d+)?)*", " ", t)   # section references
    return t


def scan(text, nums):
    """Every numeric token must be a formatter rendering, and appear no more often than it was rendered."""
    from collections import Counter
    tokens = NUM_RE.findall(strip_names(text))
    seen = Counter(tokens)
    bad = [f"{tok} (x{n}, rendered x{len(nums.rendered.get(tok, []))})" for tok, n in sorted(seen.items())
           if n > len(nums.rendered.get(tok, []))]
    return tokens, bad


# --------------------------------------------------------------------------------------------- literature
EVIDENCE = [
    {"file": "prompts/low_clean_fraction_techniques.md",
     "statement": r"each checked against its arxiv\.org abstract page unless marked \*\(unverified\)\*",
     "rule": "line with the identifier does not carry '(unverified)'", "after": None},
    {"file": "reports/encodings_candidate_list_20261007.md",
     "statement": r"abstract I fetched on 2026-10-07 \(arXiv id given\)",
     "rule": "identifier listed in the report's source list", "after": None},
    {"file": "reports/ibm_decoherence_literature_20261002.md",
     "statement": r"Sources \(all abstract pages fetched 2026-10-02\)",
     "rule": "identifier listed under the 'Sources' heading", "after": r"Sources \(all abstract pages fetched"},
]
MANUAL = "proposal/SU2QC_Project2_rev2_SKQD_Implementation_Manual.md"


def plan_literature():
    txt = open(os.path.join(STUDY, "notes", "PLAN-H-vqe.md")).read()
    sec = txt.split("## 7. Literature", 1)[1].split("\n## 8.", 1)[0]
    entries = []
    for line in re.split(r"\n- ", sec):
        line = " ".join(line.split())
        if "arXiv:" not in line:
            continue
        topic = line.split(":", 1)[0] if not line.startswith("arXiv") else ""
        found = []
        for m in re.finditer(r"arXiv:(\d{4}\.\d{4,5})", line):
            rest, desc = line[m.end():], ""
            if rest.lstrip().startswith("("):                     # balanced parentheses
                k0 = rest.index("(")
                depth = 0
                for k in range(k0, len(rest)):
                    depth += {"(": 1, ")": -1}.get(rest[k], 0)
                    if depth == 0:
                        desc = rest[k0 + 1:k]
                        break
            shared = rest.lstrip().startswith("and arXiv:")
            found.append({"id": m.group(1), "plan_description": desc.strip(), "topic": topic, "shared": shared})
        for k in range(len(found) - 2, -1, -1):                   # 'A and B (desc)': A gets B's description
            if found[k]["shared"] and not found[k]["plan_description"]:
                found[k]["plan_description"] = found[k + 1]["plan_description"]
        entries.extend(found)
    return entries


def classify(aid):
    hits = []
    for ev in EVIDENCE:
        p = os.path.join(ROOT, ev["file"])
        lines = open(p).read().split("\n")
        full = "\n".join(lines)
        if not re.search(ev["statement"], full):
            continue
        start = 0
        if ev["after"]:
            idx = [k for k, l in enumerate(lines) if re.search(ev["after"], l)]
            if not idx:
                continue
            start = idx[0]
        for k, l in enumerate(lines[start:], start=start):
            if aid in l and "(unverified)" not in l:
                hits.append(f"{ev['file']}:{k + 1}")
                break
    manual = [f"{MANUAL}:{k + 1}" for k, l in enumerate(open(os.path.join(ROOT, MANUAL)).read().split("\n"))
              if aid in l]
    if hits:
        return "verified in an earlier session (abstract page fetched)", hits, manual
    return "unverified", hits, manual


# --------------------------------------------------------------------------------------------- report
def git_short():
    return subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], text=True).strip()


def build(c, N):
    out = []
    w = out.append
    nl = c["vqe_noiseless"]
    sk = c["skqd_2x3"]
    lab = c["label"]

    def L(v, src):
        return N.i(v, src)

    Ls_all = sorted(int(k) for k in nl["2x3 B=0"]["E_minus_E0_per_L"])        # layer counts of H2 (JSON keys)
    Lmin, Lmax = Ls_all[0], Ls_all[-1]
    Lst = sorted({nl[k]["L_star"] for k in nl})
    LS = Lst[0] if len(Lst) == 1 else None
    pend_L = sorted({int(cl["cid"].rsplit("_L", 1)[1]) for cl in c["pending_perlmutter"][0]["cells"]})
    part_L = sorted({r["L"] for r in c["vqe_noisy_cells"] if not r["complete"]})
    partner_L = sorted({p["L"] for p in c["partner_state_cells"]})
    partner_lat = sorted({p["lattice"] for p in c["partner_state_cells"]})
    gs_L1 = sorted({x["L"] for x in c["b1_L1_cells_not_partner"]})

    w("# 012: VQE on the 2x3 and 2x4 ladders, without and with device noise, compared with SKQD")
    w("")
    w(f"- Date: {c['provenance']['utc'][:10]}")
    gc, gw = git_short(), c['provenance']['git']['commit']
    w(f"- Git commit: `{gc}` (the H scripts and results are untracked files on top of it"
      + (")" if gc == gw else f"; `{gw}` when `{CMP}` was written)"))
    w("- Plan in force: `notes/PLAN-H-vqe.md` (workstream H; this is step H8, sections 4, 6 and 7); study plan "
      "`notes/PLAN.md`")
    w("- Generated by `scripts/h_report.py` from `results/h/compare/vqe_vs_skqd.json` (written by "
      "`scripts/h_compare.py`); number check record `results/h/compare/report_check.json`")
    w("- Related reports: [`reports/002-noisy-skqd-all-encodings.md`](002-noisy-skqd-all-encodings.md) (the noisy SKQD "
      "campaign whose samples the SKQD numbers below come from), "
      "[`reports/008-dupflux-class-a-b.md`](008-dupflux-class-a-b.md) (duplicated-flux class A circuits), "
      "[`reports/009-skqd-tests-2x3-class-a.md`](009-skqd-tests-2x3-class-a.md), "
      "[`reports/011-lsh-cache-mismatch.md`](011-lsh-cache-mismatch.md) (the in-place assembly issue that H3 avoids)")
    w("")
    w("**Every noisy VQE number in this report carries the label \"optimistic for VQE\".**  The noisy energies assume an ideal "
      "measurement of the hop and plaquette terms (no circuits that rotate them into a measurable basis exist in this "
      "repository, so neither those circuits nor their noise is included), no readout error, and shot noise added "
      "only by formula (plan section 4, owner decision D4).  A hardware VQE would do worse, not better.")
    w("")

    # ------------------------------------------------------------------ 1
    w("## 1. Question")
    w("")
    w("The owner asked for \"a test of solving 2x3 and 2x4 with vqe with and without noise\".  The plan turns this "
      "into: can a VQE reach the ground-state energy of each sector (B=0 and B=1, on the 2x3 and 2x4 ladders) without "
      "noise, how close does it get under the noise models of the two Quantinuum devices H2-2 and Helios-1, and how "
      "does that compare with the sample-based Krylov quantum diagonalisation (SKQD) results of this study on the same "
      "devices?  Per owner decision D7 the 2x4 VQE results are compared with the exact energy only, because there is "
      "no 2x4 SKQD energy in `results/f/`.")
    w("")
    w("Words used below:")
    w("- **VQE** (variational quantum eigensolver): a circuit with free rotation angles prepares a state; its energy "
      "is measured; a classical optimiser changes the angles until the energy stops going down.  The result is an "
      "upper bound on the ground-state energy $E_0$ only if the state stays in the right sector.")
    w("- **Ansatz**: the family of states the circuit can make.  Here: the Hamiltonian variational ansatz (HVA), a "
      "product of exponentials $e^{-i\\theta H_\\gamma}$ of the pieces $H_\\gamma$ of the Hamiltonian (hops, "
      "plaquettes, and the diagonal mass plus electric part), each with a free angle $\\theta$.  One **layer** applies "
      "every piece once; $L$ is the number of layers.")
    w("- **HPD / HD / PKG** (planner's labels): the order of the pieces inside a layer.  HPD = hops, then plaquettes, "
      "then the diagonal part; HD = the same without plaquettes (cheaper); PKG = the order of the SKQD circuits "
      "(diagonal first), kept as a contrast.  **tied** = one angle per kind of term per layer; **per term** = one angle "
      "per term.")
    w("- **Sector**: the gauge-invariant states with baryon number $B$ (B=0 or B=1).")
    w("- **Fidelity** $F_0 = |\\langle\\psi_0|\\psi\\rangle|^2$: overlap of the VQE state with the exact ground "
      "state.  **Partner weight** (planner's label) $|\\langle\\psi_1|\\psi\\rangle|^2$: weight on the exact first "
      "excited state of the sector.  In B=1 that state is a near-degenerate partner of the ground state (the baryon "
      "sits at one end of the ladder or the other).")
    w("- **SKQD**: the method of this study.  Circuits $e^{-ikH\\Delta t}$ applied to reference states are sampled; the "
      "bit strings that decode to valid states form a subspace; $H$ is diagonalised there.  Its lowest eigenvalue "
      "$E_R$ is an upper bound on $E_0$.")
    w("- **Trajectory**: one noisy run of the circuit in the simulator (one random draw of where faults occur).  "
      "$P_0$ = probability that a shot has no fault at all.  **Yield** $Y$ = fraction of shots that decode to a valid "
      "state of the sector and are kept (post-selection, the VQE counterpart of SKQD's \"reject what does not "
      "decode\").  $E_{\\mathrm{PS}}$ = energy of the kept shots.")
    w("- **SPSA** (simultaneous-perturbation stochastic approximation): an optimiser that needs two noisy energy "
      "evaluations per step whatever the number of angles.")
    w("- **Two-qubit gates** ($n_{2q}$): the gate count that sets the noise; one fault anywhere spoils a shot.")
    w(f"- Energies are in the package's units (the hopping coefficient is the unit) at $g^2$ = {N.f(c['params']['g2'], 0, 'g2')} and "
      f"$m$ = {N.f(c['params']['m'], 2, 'm')}.")
    w("")

    # ------------------------------------------------------------------ 2
    w("## 2. What was done")
    w("")
    w("Steps H1-H7 of the plan produced the inputs; this step (H8) only reads them.  Nothing was recomputed and no "
      "missing value was estimated.")
    w("")
    w("| step | what | output | status |")
    w("|---|---|---|---|")
    st = c["input_statuses"]
    w(f"| H1-H2 | sector-basis HVA engine; noiseless optimisation of every case, $L$ = {L(Lmin, 'L')} to {L(Lmax, 'L')}, several random "
      f"starts per case, L-BFGS-B with exact adjoint gradient | `results/h/noiseless/summary.json` | "
      f"{st['H2 noiseless (V3-V7)']} (checks V3-V7) |")
    w(f"| H3 | encoded circuits in duplicated flux (class A) and spin network (m7); every term circuit checked at "
      f"free angles, start states, and check V8 (circuit = sector-basis state) | `results/h/circuits/verify.json`, "
      f"`gate_counts.json` | {st['H3 circuits (term exactness, start state, V8)']} |")
    w(f"| H4 | noisy estimator (stratified: fault-free shots exactly, faulty shots by trajectories; bootstrap errors) "
      f"and its checks N1-N3; timing | `results/h/noisy/validity.json`, `timing.json` | "
      f"{st['H4 estimator (N1-N3, commuting sets)']} |")
    hc = c["h5_counts"]
    w(f"| H5 | desktop noisy cells: every combination of encoding, device, sector and variant at the layer counts "
      f"of the plan's section 4 table | `results/h/noisy/cells/**`, `h5_summary.json` | {st['H5 cells (N4, N5, N7)']}: "
      f"{N.i(hc['cells_complete'], 'cells complete')} cells complete, {N.i(hc['cells_partial'], 'cells partial')} "
      f"partial (moved to Perlmutter); shot-based cross-check N6 {st['H5 N6 shot-based cross-check']} |")
    w("| H6 | Perlmutter package for the 2x4 duplicated-flux cells the desktop cannot run | "
      "`results/h/perlmutter/` | built, **not run** (awaits owner approval) |")
    w(f"| H7 | noise-aware optimisation (SPSA under noise), 2x3 duplicated flux, both devices and sectors | "
      f"`results/h/opt/h7_summary.json` | {st['H7 noise-aware optimisation']} |")
    w(f"| H8 | this comparison | `results/h/compare/vqe_vs_skqd.json` | {c['status']} |")
    w("")
    w("The SKQD numbers are read from `results/f/physics_E.json` (workstream F: noiseless SKQD and noisy SKQD on the "
      "duplicated-flux class A circuits at 2x3).  The SKQD error $E_R - E_0$ is given as the point value and as the "
      "bootstrap mean and standard deviation over resampled shots.")
    w("")

    # ------------------------------------------------------------------ 3
    w("## 3. Results")
    w("")
    w("### 3.1 Headline: VQE against SKQD and the exact energy")
    w("")
    w("Energy error = (method's energy) - (exact $E_0$).  Smaller is better; all are upper bounds without noise.  "
      "\"VQE noisy\" is the best complete cell over both encodings, both variants and $L$; the cell is named.")
    w("")
    w(f"| lattice | sector | device | SKQD noiseless | SKQD noisy (point) | VQE noiseless, $L^*$ (tied HPD) | "
      f"VQE noiseless, $L$ = {L(Lmax, 'L')} | VQE noisy, best cell | VQE noisy / SKQD noisy |")
    w("|---|---|---|---|---|---|---|---|---|")
    for row in c["comparison_2x3"]:
        dev, sec = row["device"], row["sector"]
        n = nl[f"2x3 {sec}"]
        b = row["vqe_best_overall"]
        w(f"| 2x3 | {sec} | {DEV_NAME[dev]} | {N.e(row['skqd_noiseless_E_R_minus_E0'], 3, 'skqd noiseless')} | "
          f"{N.e(row['skqd']['E_R_minus_E0'], 3, 'skqd noisy')} | "
          f"{N.e(n['E_minus_E0_per_L'][str(n['L_star'])], 3, 'vqe L*')} | {N.e(n['E_minus_E0_L6'], 3, 'vqe L6')} | "
          f"{N.pm(b['E_PS_minus_E0'], b['se_E_PS'], 4, 'best', True)}, {ENC_NAME[b['encoding']]} "
          f"{b['variant']} $L$ = {L(b['L'], 'L')}"
          f"{' (partner state, see section 3.5)' if b['holds_partner_state'] else ''} | "
          f"{N.r(row['ratios']['overall']['vqe_over_skqd_point'], 'ratio', True)} |")
    for row in c["comparison_2x4"]:
        dev, sec = row["device"], row["sector"]
        n = nl[f"2x4 {sec}"]
        b = row["vqe_best_overall"]
        w(f"| 2x4 | {sec} | {DEV_NAME[dev]} | none (D7) | none (D7) | "
          f"{N.e(n['E_minus_E0_per_L'][str(n['L_star'])], 3, 'vqe L*')} | {N.e(n['E_minus_E0_L6'], 3, 'vqe L6')} | "
          f"{N.pm(b['E_PS_minus_E0'], b['se_E_PS'], 4, 'best', True)}, {ENC_NAME[b['encoding']]} "
          f"{b['variant']} $L$ = {L(b['L'], 'L')} | no SKQD value |")
    w("")
    w("Sources: SKQD columns `results/f/physics_E.json` `datasets[<device>|<sector>].point.E_R_minus_E0` (the "
      "noiseless column is `datasets[noiseless|<sector>]`, the same for both devices); VQE noiseless "
      "`results/h/noiseless/summary.json` `checks.V4.per_sector` (lowest sign pattern for B=1); VQE noisy "
      "`results/h/noisy/cells/<encoding>/<lattice>/<device>/<sector>_<variant>_L<L>.json`; the ratio is computed in "
      "`results/h/compare/vqe_vs_skqd.json` `comparison_2x3[].ratios.overall`.")
    w("")
    pr = c["prediction_plan_section4"]
    w(f"The plan stated in advance (section 4) that the post-selected VQE error would be more than "
      f"{N.f(pr['factor'], 0, 'factor')} times the SKQD error on both devices and both sectors at 2x3.  The smallest "
      f"ratio over the four rows is {N.r(pr['min_ratio_over_rows'], 'min ratio', True)}: the prediction "
      f"{'holds' if pr['holds'] else 'fails'}.")
    w("")

    # ------------------------------------------------------------------ 3.2 noiseless
    w("### 3.2 Without noise")
    w("")
    w("Acceptance checks of the plan (section 3), all read from `results/h/noiseless/summary.json` and "
      "`results/h/circuits/verify.json`:")
    w("")
    w("| check | meaning | status |")
    w("|---|---|---|")
    ch = c["noiseless_checks"]
    w(f"| V3 | every optimised energy is at or above $E_0$ (smallest $E - E_0$ seen: "
      f"{N.e(c['noiseless_V3_min_E_minus_E0'], 3, 'V3')}) | {ch['V3']} |")
    w(f"| V4 | for each lattice and sector some $L$ up to {L(Lmax, 'L')} (tied HPD) reaches $E - E_0$ at or below half a percent of "
      f"the baryon mass $M_B$ (tolerance in the next table) | {ch['V4']} |")
    w(f"| V5 | at that $L$: $F_0 \\ge$ {N.f(nl['2x3 B=0']['F0_min_V5'], 2, 'F0min')}, and in B=1 partner weight "
      f"$\\le$ {N.e(nl['2x3 B=1']['partner_max_V5'], 1, 'pmax')} | {ch['V5']} |")
    w(f"| V6 | in B=1 the VQE picks by itself the symmetry sign pattern of the exact ground state | {ch['V6']} |")
    w(f"| V7 | a rerun with the same seeds gives identical energies | {ch['V7']} |")
    h3 = c["h3_checks"]
    w(f"| V8 | the encoded circuits (both encodings, both lattices, both sectors) reproduce the sector-basis state "
      f"and energy | {h3['V8']['status']} |")
    w("")
    w("Tied HPD, best sign pattern in B=1 ($L^*$ = the smallest $L$ passing V4):")
    w("")
    w("| lattice | sector | $L^*$ | V4 tolerance | $E - E_0$ at $L^*$ | $F_0$ at $L^*$ | partner weight at $L^*$ | "
      f"$E - E_0$ at $L$ = {L(Lmax, 'L')} | $n_{{2q}}$ at $L^*$, duplicated flux | $n_{{2q}}$ at $L^*$, spin network |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for key in ("2x3 B=0", "2x3 B=1", "2x4 B=0", "2x4 B=1"):
        n = nl[key]
        lat, sec = key.split()
        w(f"| {lat} | {sec} | {L(n['L_star'], 'L*')} | {N.e(n['tolerance_V4'], 3, 'tol')} | "
          f"{N.e(n['E_minus_E0_at_L_star'], 3, 'E')} | {N.f(n['F0_at_L_star'], 5, 'F0')} | "
          f"{N.e(n['partner_weight_at_L_star'], 2, 'pw')} | {N.e(n['E_minus_E0_L6'], 3, 'E6')} | "
          f"{N.i(n['n_2q_at_L_star']['dupflux'], 'n2q')} | {N.i(n['n_2q_at_L_star']['spinnet'], 'n2q')} |")
    w("")
    sk_n = c["skqd_n_2q_per_circuit_2x3"]
    for sec in ("B=0", "B=1"):
        n = nl[f"2x3 {sec}"]
        w(f"- 2x3 {sec}: noiseless SKQD reaches $E_R - E_0$ = {N.e(n['skqd_noiseless_E_R_minus_E0'], 3, 'skqd nl')} "
          f"with {N.i(n['skqd_noiseless_shots'], 'shots')} shots; the noiseless VQE needs $L$ = "
          f"{L(n['smallest_L_VQE_at_or_below_skqd_noiseless'], 'L')} layers to get as low.  At $L^*$ the VQE error is "
          f"{N.f(n['ratio_vqe_L_star_over_skqd_noiseless'], 2, 'ratio')} times the noiseless SKQD error.")
    w(f"- One SKQD circuit of the noisy campaign at 2x3 (duplicated flux class A) has {N.i(sk_n['n_2q'], 'skqd n2q')} "
      f"two-qubit gates (`results/h/circuits/gate_counts.json`, frozen family, the same count at every Krylov "
      f"power).  The VQE circuit at $L^*$ in the same encoding has {N.i(nl['2x3 B=0']['n_2q_at_L_star']['dupflux'], 'n')}"
      f" (B=0).")
    w("")
    w("$E - E_0$ (and $F_0$) against $L$ for the layer variants, lowest over the B=1 sign patterns; from "
      "`results/h/noiseless/summary.json` `reported.E_minus_E0_and_F0_vs_L`.  \"partner\" marks a state whose weight on "
      "the exact first excited state exceeds $F_0$.")
    w("")
    var = c["vqe_noiseless_variants"]
    for key in ("2x3 B=0", "2x3 B=1", "2x4 B=0", "2x4 B=1"):
        cols = [k for k in ("HPD_tied", "HPD_perterm", "HD_tied", "PKG_tied", "HPD_tied_singleref")
                if f"{key} {k}" in var]
        w(f"**{key}**")
        w("")
        w("| $L$ | " + " | ".join(cols) + " |")
        w("|---|" + "---|" * len(cols))
        for Ls in ("1", "2", "3", "4", "5", "6"):
            cells = []
            for k in cols:
                v = var[f"{key} {k}"].get(Ls)
                if v is None:
                    cells.append("not run")
                    continue
                tag = ", partner" if v["weight_E1"] > v["F0"] else ""
                cells.append(f"{N.e(v['E_minus_E0'], 3, 'E')} ({N.f(v['F0'], 4, 'F0')}{tag})")
            w(f"| {L(int(Ls), 'L')} | " + " | ".join(cells) + " |")
        w("")
    v0 = {k: var[f"2x3 B=0 {k}"] for k in ("HPD_tied", "HD_tied", "PKG_tied")}
    a3, a6, a1 = str(LS), str(Lmax), str(Lmin)
    sr = var["2x3 B=1 HPD_tied_singleref"][a6]
    w(f"Read at 2x3 B=0: HD (no plaquettes) improves only from {N.e(v0['HD_tied'][a3]['E_minus_E0'], 3, 'E')} to "
      f"{N.e(v0['HD_tied'][a6]['E_minus_E0'], 3, 'E')} between $L$ = {L(LS, 'L')} and {L(Lmax, 'L')}, while HPD goes "
      f"from {N.e(v0['HPD_tied'][a3]['E_minus_E0'], 3, 'E')} to {N.e(v0['HPD_tied'][a6]['E_minus_E0'], 3, 'E')}.  "
      f"PKG (the order of the SKQD circuits, diagonal first) gains nothing in its first layer: "
      f"{N.e(v0['PKG_tied'][a1]['E_minus_E0'], 3, 'E')} with $F_0$ = {N.f(v0['PKG_tied'][a1]['F0'], 4, 'F0')}, "
      f"the weight of the start state itself.  The single-reference B=1 start (one diquark position, a contrast run) "
      f"ends at $L$ = {L(Lmax, 'L')} with $F_0$ = {N.f(sr['F0'], 4, 'F0')} and partner weight {N.f(sr['weight_E1'], 4, 'w')}: an "
      f"even mix of the ground state and its partner, i.e. a baryon localised at one end.  The symmetric start of the "
      f"plan is needed.")
    w("")
    bm = c["baryon_mass"]
    w(f"Baryon mass $M_B = E_0(B{{=}}1) - E_0(B{{=}}0)$, exact {N.f(bm['M_B_exact'], 6, 'MB exact')} at 2x3.  "
      f"Noiseless VQE at $L$ = {L(LS, 'L')}: "
      f"{N.f(bm['vqe_noiseless_per_L']['2x3']['per_L'][str(LS)]['M_B_VQE'], 6, 'MB vqe')} at "
      f"2x3 and {N.f(bm['vqe_noiseless_per_L']['2x4']['per_L'][str(LS)]['M_B_VQE'], 6, 'MB vqe')} at 2x4 (exact "
      f"{N.f(bm['vqe_noiseless_per_L']['2x4']['M_B_exact'], 6, 'MB exact 2x4')}).  Noisy SKQD at 2x3: "
      + ", ".join(f"{DEV_NAME[d]} {N.f(v['M_B'], 6, 'MB skqd')} (bootstrap sd {N.e(v['bootstrap_sd'], 2, 'sd')})"
                  for d, v in bm["per_device"].items() if d in DEV_NAME)
      + ".")
    w("")

    # ------------------------------------------------------------------ 3.3 noisy 2x3
    w("### 3.3 With noise, 2x3: VQE against noisy SKQD")
    w("")
    w("Per device and sector: the SKQD result, then the best complete VQE cell in each encoding, then the "
      "noise-aware optimisation (H7, duplicated flux).  $\\sigma_{\\mathrm{shot}}$ = shot noise of one VQE energy "
      "evaluation if it used all the shots of the SKQD plan of the same sector and device.")
    w("")
    w("| device | sector | SKQD $E_R - E_0$ point | SKQD bootstrap mean ± sd | SKQD shots (accepted) | SKQD $n_{2q}$ "
      "per circuit |")
    w("|---|---|---|---|---|---|")
    for row in c["comparison_2x3"]:
        s = row["skqd"]
        w(f"| {DEV_NAME[row['device']]} | {row['sector']} | {N.e(s['E_R_minus_E0'], 3, 'skqd')} | "
          f"{N.e(s['bootstrap_mean'], 3, 'bm')} ± {N.e(s['bootstrap_sd'], 2, 'bsd')} | "
          f"{N.i(s['plan_total_shots'], 'shots')} ({N.i(s['accepted'], 'acc')}) | {N.i(row['skqd_n_2q_per_circuit'], 'n2q')} |")
    w("")
    w("| device | sector | encoding | best cell | $E_{\\mathrm{PS}} - E_0$ | $Y$ | $P_0$ | $n_{2q}$ | "
      "$\\sigma_{\\mathrm{shot}}$ at SKQD shots | VQE / SKQD (point) | VQE $\\sigma_{\\mathrm{shot}}$ / SKQD sd |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    for row in c["comparison_2x3"]:
        for enc in ("dupflux", "spinnet"):
            b = row["vqe_best_per_encoding"][enc]
            rr = row["ratios"][enc]
            w(f"| {DEV_NAME[row['device']]} | {row['sector']} | {ENC_NAME[enc]} | {b['variant']} $L$ = "
              f"{L(b['L'], 'L')}{', partner state' if b['holds_partner_state'] else ''} | "
              f"{N.pm(b['E_PS_minus_E0'], b['se_E_PS'], 4, 'E', True)} | {N.f(b['Y'], 3, 'Y', True)} | "
              f"{N.f(b['P0'], 4, 'P0', True)} | {N.i(b['n_2q'], 'n2q')} | "
              f"{N.f(b['sigma_shot_at_skqd_plan_shots'], 4, 'sig', True)} | {N.r(rr['vqe_over_skqd_point'], 'r', True)} | "
              f"{N.r(rr['vqe_sigma_shot_over_skqd_bootstrap_sd'], 'r', True)} |")
    w("")
    w("Excluding the cells that hold the B=1 partner state (section 3.5), the best B=1 cells are:")
    w("")
    for row in c["comparison_2x3"]:
        if row["sector"] != "B=1":
            continue
        g = row["vqe_best_overall_ground_state_only"]
        w(f"- {DEV_NAME[row['device']]} B=1: {ENC_NAME[g['encoding']]} {g['variant']} $L$ = {L(g['L'], 'L')}, "
          f"$E_{{\\mathrm{{PS}}}} - E_0$ = {N.pm(g['E_PS_minus_E0'], g['se_E_PS'], 4, 'E', True)}, $F_0$ of its "
          f"noiseless state {N.f(g['F0_of_angles'], 4, 'F0')}; "
          f"{N.r(row['ratios']['overall_ground_state_only']['vqe_over_skqd_point'], 'r', True)} times the SKQD error.")
    w("")
    w("Every 2x3 cell (both encodings, both variants, every layer count run), from `results/h/noisy/cells/<encoding>/2x3/...`.  "
      "$N_f$ = faulty trajectories simulated; \"noiseless\" = $E - E_0$ of the same angles without noise; flags as "
      "written by H5 (N4: $N_f$ doubled once to bring the standard error under the plan's limit).")
    w("")
    _cell_table(w, N, [r for r in c["vqe_noisy_cells"] if r["lattice"] == "2x3"])
    w("")
    n6 = c["h5_N6"]
    n6c = c["h5_N6_cell"]
    w(f"Shot-based cross-check N6 ({ENC_NAME[n6c['encoding']]}, {DEV_NAME[n6c['device']]}, "
      f"B={n6c['twoB'] // 2}, {n6c['variant']}, $L$ = {L(n6c['L'], 'L')}, {N.i(n6['shots'], 'n6 shots')} shots, "
      f"every shot a trajectory, diagonal set read through the device readout flips and the campaign decoder): "
      f"$E$ = {N.f(n6['E_shot'], 4, 'n6', True)} against the stratified "
      f"{N.f(n6['E_PS_stratified'], 4, 'n6', True)}, difference {N.f(n6['z_sigma_shot'], 2, 'z', True)} "
      f"$\\sigma_{{\\mathrm{{shot}}}}$, inside the plan's N6 limit: {n6['status']}.")
    w("")

    # ------------------------------------------------------------------ 3.4 H7
    h7 = c["vqe_noise_aware_h7"]
    w("### 3.4 Noise-aware optimisation (H7)")
    w("")
    w(f"SPSA on the noisy post-selected energy, started from the noiseless optimum of the best H5 cell, 2x3 "
      f"duplicated flux; the final angles re-evaluated with fresh trajectories.  \"Paired change\" = "
      f"$E_{{\\mathrm{{PS}}}}$(final angles) - $E_{{\\mathrm{{PS}}}}$(start angles) on the same trajectory seeds "
      f"(negative = better).  Source `results/h/opt/h7_summary.json` and `results/h/opt/<device>_<sector>.json`.")
    w("")
    w("| device | sector | cell | start (H5) $E_{\\mathrm{PS}} - E_0$ | final $E_{\\mathrm{PS}} - E_0$ | final - H5 in "
      "combined se | paired change | noiseless $E - E_0$ start / final | $F_0$ start / final | $N_f$ final |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for r in h7["rows"]:
        w(f"| {DEV_NAME[r['device']]} | {r['sector']} | {r['variant']} $L$ = {L(r['L'], 'L')}"
          f"{', partner state' if r['holds_partner_state'] else ''} | "
          f"{N.pm(r['h5_E_PS_minus_E0'], r['h5_se'], 4, 'h5', True)} | "
          f"{N.pm(r['final_E_PS_minus_E0'], r['final_se'], 4, 'fin', True)} | "
          f"{N.f(r['final_minus_h5']['z'], 2, 'z', True)} | "
          f"{N.pm(r['improvement_paired'], r['improvement_paired_se'], 4, 'imp', True)} | "
          f"{N.e(r['start_E_noiseless_minus_E0'], 3, 'nl')} / {N.e(r['final_E_noiseless_minus_E0'], 3, 'nl')} | "
          f"{N.e(r['start_F0'], 3, 'F0')} / {N.e(r['final_F0'], 3, 'F0')} | {N.i(r['final_N_f'], 'Nf')} |")
    w("")
    w(f"Cost {N.f(h7['core_hours_used'], 2, 'h7 ch')} core-hours against the plan's "
      f"{N.f(h7['budget_core_hours_plan'], 0, 'h7 budget')}."
      + ("  In every run the paired change is negative while the noiseless error of the final angles is larger "
         "than at the start: the optimiser trades noiseless accuracy for a small gain under noise.  Against the "
         "independent H5 evaluation the final energies differ by the multiples of the combined standard error in "
         "the table."
         if all(r["improvement_paired"] < 0 and r["final_E_noiseless_minus_E0"] > r["start_E_noiseless_minus_E0"]
                for r in h7["rows"]) else
         "  Against the independent H5 evaluation the final energies differ by the multiples of the combined "
         "standard error in the table."))
    w("")

    # ------------------------------------------------------------------ 3.5 partner
    w("### 3.5 The B=1 cells that hold the partner state")
    w("")
    w(f"For the noisy runs, H5 took the angles of the lowest-energy B=1 sign pattern at each $L$ from H2.  At "
      f"{', '.join(partner_lat)} and $L$ = {', '.join(L(x, 'L') for x in partner_L)} that pattern is the one with the opposite symmetry of the ground state: its state is almost entirely "
      "the near-degenerate partner (exact first excited state of B=1), not the ground state.  The plan's acceptance "
      f"check V5 is made at $L^*$ = {L(LS, 'L')}, where the right pattern wins, so V5 is not affected; but these noisy cells "
      "measure the energy of the partner state, not of the ground state.  Affected cells (from the noiseless state "
      "of the angles each cell used):")
    w("")
    w("| cell | angles from | $F_0$ | partner weight |")
    w("|---|---|---|---|")
    for p in c["partner_state_cells"]:
        w(f"| `{p['file'].split('cells/')[1]}` | `{p['angles_case']}` | {N.e(p['F0_of_angles'], 3, 'F0')} | "
          f"{N.f(p['weight_E1_of_angles'], 4, 'w')} |")
    w("")
    split = c["exact_B1_splitting"]["2x3"]
    w(f"The two states differ in energy by only {N.f(split, 6, 'split')} at 2x3 (`results/f/physics_E.json` "
      f"`exact.B=1.splitting_E1_minus_E0`), far less than the noisy errors of these cells; the "
      f"label matters for the claim \"VQE found the ground state\", which these cells do not support.  The H7 B=1 "
      f"runs start from these angles and stay in the partner state (table of section 3.4).  At 2x4 the $L$ = {', '.join(L(x, 'L') for x in gs_L1)} B=1 cells use "
      f"the right pattern (`2x4_B1smm`): $F_0$ "
      + " and ".join(f"{N.f(x['F0_of_angles'], 4, 'F0')} for {x['variant']}" for x in
                     sorted({x['variant']: x for x in c['b1_L1_cells_not_partner'] if x['lattice'] == '2x4'}.values(),
                            key=lambda x: x['variant']))
      + ".")
    w("")

    # ------------------------------------------------------------------ 3.6 2x4
    w("### 3.6 With noise, 2x4: VQE against the exact energy only (owner decision D7)")
    w("")
    w("| device | sector | exact $E_0$ | best cell | $E_{\\mathrm{PS}} - E_0$ | $Y$ | $P_0$ | $n_{2q}$ |")
    w("|---|---|---|---|---|---|---|---|")
    for row in c["comparison_2x4"]:
        b = row["vqe_best_overall"]
        w(f"| {DEV_NAME[row['device']]} | {row['sector']} | {N.f(row['E0_exact'], 6, 'E0')} | "
          f"{ENC_NAME[b['encoding']]} {b['variant']} $L$ = {L(b['L'], 'L')} | "
          f"{N.pm(b['E_PS_minus_E0'], b['se_E_PS'], 4, 'E', True)} | {N.f(b['Y'], 3, 'Y', True)} | "
          f"{N.f(b['P0'], 4, 'P0', True)} | {N.i(b['n_2q'], 'n2q')} |")
    w("")
    w(f"Every 2x4 cell run on the desktop.  The {N.i(c['h5_counts']['cells_partial'], 'partial')} duplicated-flux HD "
      f"$L$ = {', '.join(L(x, 'L') for x in part_L)} cells are **partial**: the desktop stopped them at the coordinator's per-group cap and the rest of "
      f"their trajectories is in the Perlmutter package; their numbers rest on fewer trajectories than planned and "
      f"are not used for \"best cell\".")
    w("")
    _cell_table(w, N, [r for r in c["vqe_noisy_cells"] if r["lattice"] == "2x4"])
    w("")
    w("**Pending, not run, not estimated** (Perlmutter package of step H6, `enabled: false` until the owner approves; "
      "trajectory counts from the parts files `perlmutter/parts/h_vqe_*.json`):")
    w("")
    w("| request entry | cell | device | trajectories | chunks |")
    w("|---|---|---|---|---|")
    for ent in c["pending_perlmutter"]:
        for cl in ent["cells"]:
            w(f"| `{ent['entry_id']}` | `{cl['cid']}` | {DEV_NAME[cl['device']]} | {N.i(cl['trajectories'], 'traj')} | "
              f"{N.i(cl['chunks'], 'chunks')} |")
    w("")
    w(f"No energy for the 2x4 duplicated-flux HPD $L$ = {' and '.join(L(x, 'L') for x in pend_L)} cells exists; "
      f"they appear in no table above.")
    w("")

    # ------------------------------------------------------------------ 3.7 small angles
    sa = c["small_angle_finding"]
    w("### 3.7 A property of the spin-network term circuits at tiny angles (planner finding, workstream HC)")
    w("")
    hop_terms = ", ".join(sa["terms_with_error_above_tolerance"])
    w1 = sa["windows_2x3"][sa["terms_with_error_above_tolerance"][0]]
    w(f"The planner's probe for workstream HC (`results/hc/probe/p1_zero_2x3.json`, `p1_h2_small_angles.json`; "
      f"`notes/PLAN-HC-vqe-compression.md` amendment A1, its findings on zero angles and on the H2 angles) found that the H3 spin-network term "
      f"circuits switch to a different gate list when a hop angle is below a threshold $\\theta^*$.  For {hop_terms} at "
      f"2x3, $\\theta^*$ lies between {N.e(w1['theta_star_bracket'][0], 3, 'ts')} and "
      f"{N.e(w1['theta_star_bracket'][1], 3, 'ts')}, and inside that window the error of the term circuit equals "
      f"$|\\theta|$ (measured: {N.e(w1['below_star_max_error'], 3, 'err')} at $\\theta$ = "
      f"{N.e(w1['below_star_theta'], 3, 'th')}, and {N.e(w1['star_over_10_max_error'], 3, 'err')} at $\\theta$ = "
      f"{N.e(w1['star_over_10_theta'], 3, 'th')}).  That is inside H3's own term tolerance "
      f"({N.e(sa['term_tolerance_H3'], 1, 'tol')}, so H3 is not contradicted) but above the {N.e(sa['x1_tolerance_HC'], 1, 'tol')} "
      f"that workstream HC requires for \"exact at every angle\".  The other hop circuits have windows near "
      f"{N.e(sa['windows_2x3']['hop0']['theta_star_bracket'][0], 3, 'ts')} and stay at or below "
      f"{N.e(sa['windows_2x3']['hop4']['below_star_max_error'], 3, 'err')}.")
    w("")
    aff = sa["affected_levels"]
    w(f"Which H2 results have a hop angle in that window: the smallest optimised hop angle is "
      f"{N.e(sa['min_abs_hop_angle']['HPD'], 3, 'min')} in HPD and {N.e(sa['min_abs_hop_angle']['HD'], 3, 'min')} in "
      f"HD, so **no HPD or HD result (noiseless, circuit check V8, noisy H5, H7) is affected**.  Only package-order "
      f"(PKG) contrast runs have tiny hop angles, and only "
      + ", ".join(f"`{a['file']}` $L$ = {L(a['L'], 'L')} (hop angle {N.e(a['hop_value'], 4, 'hop')})" for a in aff)
      + " sits where the error exceeds the HC tolerance.  PKG runs are noiseless sector-basis contrasts only; no PKG "
      "circuit was simulated.  At 2x4 the same two hop circuits occur, but their error was not computed.")
    w("")

    # ------------------------------------------------------------------ 4
    w("## 4. What it means")
    w("")
    b23 = {(r["device"], r["sector"]): r for r in c["comparison_2x3"]}
    done = [r for r in c["vqe_noisy_cells"] if r["complete"]]
    key = lambda r: (r["encoding"], r["lattice"], r["sector"], r["variant"], r["L"])
    by_dev = {}
    for r in done:
        by_dev.setdefault(key(r), {})[r["device"]] = r["E_PS_minus_E0"]
    helios_worse = all(d["quantinuum_helios_1"] > d["quantinuum_h2_2"] for d in by_dev.values() if len(d) == 2)
    skqd_helios_better = all(b23[("quantinuum_helios_1", s_)]["skqd"]["E_R_minus_E0"] <
                             b23[("quantinuum_h2_2", s_)]["skqd"]["E_R_minus_E0"] for s_ in ("B=0", "B=1"))
    sig_r = [r["ratios"][e]["vqe_sigma_shot_over_skqd_bootstrap_sd"] for r in c["comparison_2x3"]
             for e in ("dupflux", "spinnet")]
    b24 = {(r["device"], r["sector"]): r["vqe_best_overall"]["E_PS_minus_E0"] for r in c["comparison_2x4"]}
    worse_24 = all(b24[k] > b23[k]["vqe_best_overall"]["E_PS_minus_E0"] for k in b24)
    series = {}
    for r in done:
        series.setdefault((r["encoding"], r["lattice"], r["device"], r["sector"], r["variant"]), []).append(
            (r["L"], r["E_PS_minus_E0"]))
    monotone = all(all(a[1] < b[1] for a, b in zip(sorted(v), sorted(v)[1:])) for v in series.values())
    rr = [r["ratios"]["overall"]["vqe_over_skqd_point"] for r in c["comparison_2x3"]]
    lo = min(c["comparison_2x3"], key=lambda r: r["ratios"]["overall"]["vqe_over_skqd_point"])
    hi = max(c["comparison_2x3"], key=lambda r: r["ratios"]["overall"]["vqe_over_skqd_point"])
    Lst = sorted({nl[k]['L_star'] for k in nl})
    w(f"1. **Without noise the VQE works.**  $L$ = {', '.join(L(x, 'L*') for x in Lst)} layers of the HPD ansatz reach "
      f"the plan's half-percent-of-$M_B$ target in every lattice-sector combination, with $F_0$ between "
      f"{N.f(min(nl[k]['F0_at_L_star'] for k in nl), 5, 'F0')} and {N.f(max(nl[k]['F0_at_L_star'] for k in nl), 5, 'F0')}, "
      f"and the B=1 runs find the right symmetry by themselves.  To match noiseless SKQD at 2x3 it needs "
      f"{L(nl['2x3 B=0']['smallest_L_VQE_at_or_below_skqd_noiseless'], 'L')} (B=0) and "
      f"{L(nl['2x3 B=1']['smallest_L_VQE_at_or_below_skqd_noiseless'], 'L')} (B=1) layers, each layer about as many "
      f"two-qubit gates as one SKQD circuit.")
    w(f"2. **With noise the VQE does not come close to SKQD.**  On the same noise models, the best post-selected VQE "
      f"energy at 2x3 is {N.r(lo['ratios']['overall']['vqe_over_skqd_point'], 'r', True)} "
      f"({DEV_NAME[lo['device']]}, {lo['sector']}) to {N.r(hi['ratios']['overall']['vqe_over_skqd_point'], 'r', True)} "
      f"({DEV_NAME[hi['device']]}, {hi['sector']}) times further from $E_0$ than the SKQD energy, even with the "
      f"optimistic measurement model"
      + (f" (the lowest ratio is a partner-state cell; over ground-state cells only it is "
         f"{N.r(pr['min_ratio_over_rows_ground_state_only'], 'r', True)})" if lo['vqe_best_overall']['holds_partner_state'] else "")
      + ".  Reason (consistent with the plan's prediction): a kept faulty shot shifts the VQE energy directly, while "
        "SKQD uses noisy shots only to propose basis states and then diagonalises exactly.  "
      + ("The SKQD error is smaller on Helios-1 than on H2-2 (its plan also took more shots there), while every "
         "complete VQE cell is worse on Helios-1 than the same cell on H2-2, as Helios-1 has the lower fault-free "
         "probability $P_0$." if helios_worse and skqd_helios_better else ""))
    bests = [r["vqe_best_overall"] for r in c["comparison_2x3"] + c["comparison_2x4"]]
    kinds = sorted({(b["encoding"], b["variant"], b["L"]) for b in bests})
    fewest = all(b["n_2q"] == min(x["n_2q"] for x in c["vqe_noisy_cells"]
                                  if x["complete"] and (x["lattice"], x["device"], x["sector"]) == (lat, r["device"], r["sector"]))
                 for lat, rows in (("2x3", c["comparison_2x3"]), ("2x4", c["comparison_2x4"]))
                 for r, b in ((r, r["vqe_best_overall"]) for r in rows))
    kind_txt = "; ".join(f"{ENC_NAME[e]} {v} $L$ = {L(Lv, 'L')}" for e, v, Lv in kinds)
    gsb = [r["vqe_best_overall_ground_state_only"] for r in c["comparison_2x3"] if r["sector"] == "B=1"]
    gs_txt = "; ".join(sorted({f"{ENC_NAME[g['encoding']]} {g['variant']} $L$ = {L(g['L'], 'L')}" for g in gsb}))
    w(f"3. **Under noise the shortest circuit wins.**  The best cell of every row (both lattices, devices, sectors) is: "
      f"{kind_txt}"
      f"{' -- in every row the complete cell with the fewest two-qubit gates' if fewest else ''}.  "
      f"Leaving out the partner-state cells, the best 2x3 B=1 cell is {gs_txt}.  This holds although the noiseless "
      f"error of one HD layer is "
      f"{N.e(var['2x3 B=0 HD_tied'][str(Lmin)]['E_minus_E0'], 3, 'E')} at 2x3 B=0 against "
      f"{N.e(var['2x3 B=0 HPD_tied'][str(LS)]['E_minus_E0'], 3, 'E')} for {L(LS, 'L')} HPD layers: noise, not expressiveness, "
      f"sets the error.  Noise-aware optimisation (H7) does not change this; its final energies differ from the H5 "
      f"values (same circuit, noiseless-optimised angles, independent seeds) by "
      + ", ".join(N.f(r['final_minus_h5']['z'], 2, 'z', True) for r in h7['rows'])
      + " combined standard errors (negative = lower after the noise-aware optimisation).")
    w(f"4. **Equal shots do not rescue the VQE.**  Even the shot noise alone of one VQE energy evaluation at the SKQD "
      f"plan's total shot count is {N.r(min(sig_r), 'r', True)} to {N.r(max(sig_r), 'r', True)} times SKQD's "
      f"bootstrap standard deviation (last column of the table of section 3.3), and a VQE needs many evaluations, "
      f"SKQD one set of samples.")
    w("5. **At 2x4** "
      + ("the best noisy VQE cell is further from $E_0$ than at 2x3 for every device and sector, with longer circuits; "
         if worse_24 else "")
      + f"there is no SKQD value to compare with (D7), and the 2x4 duplicated-flux HPD cells at $L$ = "
        f"{' and '.join(L(x, 'L') for x in pend_L)} are pending on Perlmutter.  "
      + ("In every completed series (fixed encoding, lattice, device, sector, variant) the noisy error grows with "
         "$L$, so these deeper cells are not expected to become the best cell -- an expectation, not a result; no "
         "number is claimed for them." if monotone else "No number is claimed for them."))
    w("")

    # ------------------------------------------------------------------ 5
    w("## 5. Problems and assumptions")
    w("")
    w("- **Optimistic for VQE throughout.**  Ideal measurement of hop and plaquette sets, no readout error, shot noise "
      "by formula (plan section 4, D4).  The only hardware-like readout is in the N6 cross-check (diagonal set).  "
      "The SKQD numbers include readout errors and real decoding; the comparison is therefore tilted towards VQE.")
    pc = c["partner_state_counts"]
    w(f"- **Partner-state cells** (section 3.5): at 2x3 {N.i(pc['noisy_cells'], 'n')} of the "
      f"{N.i(pc['b1_L1_cells_2x3'], 'n')} B=1 $L$ = {', '.join(L(x, 'L') for x in partner_L)} noisy cells (both encodings, both variants, both devices) and "
      f"{N.i(pc['h7_runs'], 'n')} H7 runs hold the near-degenerate partner state.  The coordinator's brief described "
      f"this as `the B=1 L=1 HD cells`; the data show that at {', '.join(partner_lat)} it also holds for HPD, and "
      f"that at 2x4 it "
      f"does not occur ($L$ = {', '.join(L(x, 'L') for x in gs_L1)} uses the right sign pattern there).")
    pp = c["pending_perlmutter"]
    w(f"- **Partial and pending cells**: {N.i(c['h5_counts']['cells_partial'], 'partial')} 2x4 duplicated-flux HD "
      f"$L$ = {', '.join(L(x, 'L') for x in part_L)} cells are partial (desktop cap; {N.i(pp[1]['trajectories_total'], 'traj')} trajectories left); "
      f"{N.i(pp[0]['n_cells'], 'cells')} 2x4 duplicated-flux HPD $L$ = {' and '.join(L(x, 'L') for x in pend_L)} cells were never run "
      f"({N.i(pp[0]['trajectories_total'], 'traj')} trajectories).  Both Perlmutter request entries are disabled "
      f"until the owner approves them.")
    w("- **SKQD gate count**: \"two-qubit gates of one SKQD circuit\" is the frozen duplicated-flux class A family at "
      "2x3 (`gate_counts.json`), the circuits the SKQD campaign of `results/f/physics_E.json` sampled.  The VQE "
      "duplicated-flux layers are slightly shorter than that family after the finishing pass (one HPD layer: "
      f"{N.i(c['vqe_layer_n_2q']['dupflux 2x3']['HPD']['finished'], 'n2q')} against "
      f"{N.i(sk_n['n_2q'], 'n2q')}; the PKG layer, which is the SKQD coarse step, has "
      f"{N.i(c['vqe_layer_n_2q']['dupflux 2x3']['PKG']['finished'], 'n2q')}).")
    w("- **2x4 SKQD**: not available (D7); 2x4 is compared with the exact energy only.")
    w("- **Small-angle finding** (section 3.7): affects one noiseless PKG contrast level, no reported VQE result.")
    w("- **Literature identifiers** (section 6): this session had no web access.  Identifiers are marked verified only "
      "where an earlier record in this repository says the arXiv abstract page was fetched; they were not re-fetched "
      "here.  All others are listed as unverified and are not cited as fact.")
    w("")

    # ------------------------------------------------------------------ 6 literature
    w("## 6. Literature (plan section 7)")
    w("")
    w("| arXiv identifier | plan's description (quoted) | status | record |")
    w("|---|---|---|---|")
    lit = []
    for e in plan_literature():
        status, hits, manual = classify(e["id"])
        rec = ", ".join(f"`{h}`" for h in hits) if hits else "none"
        if manual:
            rec += "; cited in the project manual " + ", ".join(f"`{m}`" for m in manual)
        desc = e["plan_description"] or e["topic"]
        w(f"| arXiv:{e['id']} | `{desc}` | {status} | {rec} |")
        lit.append({"id": e["id"], "status": status, "records": hits, "manual": manual})
    w("")
    ver = [x["id"] for x in lit if x["status"].startswith("verified")]
    unv = [x["id"] for x in lit if x["status"] == "unverified"]
    w("\"Verified in an earlier session\" means: the file named in the record column states that the arXiv abstract "
      "page of every identifier it lists (unless marked unverified) was fetched; the line given is where it lists this "
      "identifier.  The identifiers were not re-fetched in this session.  Verified this way: "
      + ", ".join(f"arXiv:{x}" for x in ver) + ".  Unverified (listed, not cited as fact): "
      + ", ".join(f"arXiv:{x}" for x in unv) + ".  A mention in the project manual alone is not counted as "
      "verification.")
    w("")
    return "\n".join(out) + "\n", lit


def _cell_table(w, N, rows):
    w("| encoding | device | sector | variant | $L$ | noiseless $E - E_0$ | $E_{\\mathrm{PS}} - E_0$ | $Y$ | $P_0$ | "
      "$n_{2q}$ | $N_f$ | state | status / flags |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    order = {"dupflux": 0, "spinnet": 1}
    for r in sorted(rows, key=lambda r: (order[r["encoding"]], r["device"], r["sector"], r["variant"], r["L"])):
        flags = "; ".join(("N4 doubled" if f.startswith("N4") else "desktop cap, rest on Perlmutter")
                          for f in r["flags"])
        state = "partner" if r["holds_partner_state"] else "ground"
        st = "complete" if r["complete"] else "**partial**"
        w(f"| {ENC_NAME[r['encoding']]} | {DEV_NAME[r['device']]} | {r['sector']} | {r['variant']} | "
          f"{N.i(r['L'], 'L')} | {N.e(r['E_noiseless_minus_E0'], 3, 'nl')} | "
          f"{N.pm(r['E_PS_minus_E0'], r['se_E_PS'], 4, 'E', True)} | {N.f(r['Y'], 3, 'Y', True)} | "
          f"{N.f(r['P0'], 4, 'P0', True)} | {N.i(r['n_2q'], 'n2q')} | {N.i(r['N_f'], 'Nf')} | {state} | "
          f"{st}{'; ' + flags if flags else ''} |")


def main():
    import time
    t0, c0 = time.perf_counter(), time.process_time()
    if len(sys.argv) != 2:
        die("usage: h_report.py <report path>")
    path = os.path.abspath(sys.argv[1])
    c = load(CMP)
    if c.get("status") != "PASS":
        die(f"{CMP} status is {c.get('status')!r}")
    leaves, nfiles = json_leaves()
    N = Numbers(leaves)
    text, lit = build(c, N)
    tokens, bad = scan(text, N)
    n_label = text.count(OPT)
    problems = []
    if bad:
        problems.append(f"numbers not produced from JSON values: {sorted(set(bad))}")
    if n_label != N.noisy_uses:
        problems.append(f"'{OPT}' appears {n_label} times but {N.noisy_uses} noisy numbers were formatted")
    rec = {"what": "H8 report number check (scripts/h_report.py)", "report": os.path.relpath(path, STUDY),
           "json_files_scanned": nfiles, "numeric_leaves": len(leaves), "numeric_tokens_in_report": len(tokens),
           "distinct_rendered_numbers": len(N.rendered), "unregistered_tokens": sorted(set(bad)),
           "optimistic_labels": n_label, "noisy_numbers_formatted": N.noisy_uses, "literature": lit,
           "status": "FAIL" if problems else "PASS", "problems": problems}
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from h_compare import provenance as _prov                  # same provenance block as vqe_vs_skqd.json
    rec["provenance"] = {**_prov(), "seeds": "none: deterministic (formats and checks stored values)",
                         "inputs": {"compare_json": CMP, "compare_json_utc": c["provenance"]["utc"]},
                         "wall_s": time.perf_counter() - t0, "cpu_s": time.process_time() - c0,
                         "timing_note": "measured from the start of main() to just before this file is written "
                                        "(the report file is written right after it)"}
    tmp = os.path.join(STUDY, CHECK_OUT) + f".tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(rec, fh, indent=1)
    os.replace(tmp, os.path.join(STUDY, CHECK_OUT))
    if problems:
        die("; ".join(problems))
    tmp = path + f".tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        fh.write(text)
    os.replace(tmp, path)
    print(f"h_report: wrote {os.path.relpath(path, ROOT)}; {len(tokens)} numeric tokens, all from "
          f"{nfiles} JSON files; {n_label} noisy numbers labelled '{OPT}'")
    return 0


if __name__ == "__main__":
    sys.exit(main())
