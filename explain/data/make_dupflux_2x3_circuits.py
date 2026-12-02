#!/usr/bin/env python
"""Data and circuit drawings for explain/dupflux_classA_2x3_circuits.html.

Reads (read-only) the frozen compressed family `compressed_circuit_llm_2x3_classA` (+ `_k5`) through the study's
loader, rebuilds the representative circuit term by term with the study's own builders (family spec
`arch:L3_it1:operator:pp2`), checks that the rebuild equals the frozen gate list bit for bit, runs the study's
finishing pass (peephole -> CX-run resynthesis -> peephole) with every gate tagged by the term it came from, and
writes:

  explain/data/dupflux_2x3_circuits.json        every number the page shows (with provenance)
  explain/data/dupflux_2x3_circuits.js          the same JSON + the page's SVG strings (window.DUPFLUX2X3)
  explain/data/dupflux_2x3_circuits/<seg>.svg   one standalone circuit drawing per term segment (white background)
  explain/data/dupflux_2x3_circuits/skyline.svg the whole circuit as two-qubit layers

Run (repo root):  nice -n 10 taskset -c 15-17 ~/miniforge3/envs/coding/bin/python explain/data/make_dupflux_2x3_circuits.py
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from html import escape

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
STUDY = os.path.join(ROOT, "2x4_compression_using_ai_v1")
sys.path.insert(0, STUDY)
sys.path.insert(0, os.path.join(STUDY, "src"))
sys.path.insert(0, os.path.join(ROOT, "src"))

from families import get_family_ir, family_header, family_path       # noqa: E402
from c2x4.family import family_from_spec, finish, term_builder       # noqa: E402
from c2x4.problem import get_problem                                 # noqa: E402
from c2x4 import peephole as PH                                      # noqa: E402
from skqd.codec import Codec, Reject                                 # noqa: E402

FAM = "compressed_circuit_llm_2x3_classA"
FAM5 = FAM + "_k5"
SPEC = "arch:L3_it1:operator:pp2"
REP = "B0_ref25_k1"
OUT_JSON = os.path.join(HERE, "dupflux_2x3_circuits.json")
OUT_JS = os.path.join(HERE, "dupflux_2x3_circuits.js")
SVG_DIR = os.path.join(HERE, "dupflux_2x3_circuits")
CERT = os.path.join(ROOT, "2x3_compression_using_ai_v1", "data", "c2x3", "cert_L3_it1_operator.json")
EVAL = os.path.join(ROOT, "2x3_compression_using_ai_v1", "data", "c2x3", "eval_arch_L3_it1_operator_pp2_all44_pruned.json")
NATIVE = os.path.join(ROOT, "2x3_compression_using_ai_v1", "data", "c2x3", "native_compressed_circuit_llm_2x3_classA.json")
NATIVE_DIR = os.path.join(ROOT, "2x3_compression_using_ai_v1", "data", "families", "native_2x3", FAM)
ARCHIVE = os.path.join(ROOT, "2x3_compression_using_ai_v1", "data", "c2x3", "archive_L3_it1.json")
R004 = os.path.join(STUDY, "data", "report004_tables.json")
PKG_Q = os.path.join(ROOT, "noisy_encodings_skqd_v1", "packages", "quantinuum")
SPECS_Q = os.path.join(STUDY, "noise", "data", "device_specs_quantinuum.json")
INV = os.path.join(ROOT, "noisy_encodings_skqd_v1", "results", "phase0", "inventory_timing.json")
SAMPLES = os.path.join(ROOT, "noisy_encodings_skqd_v1", "results", "campaign", "samples", "dupflux_classA_2x3")
FROZEN_MAN = os.path.join(ROOT, "data", "quantinuum", "circuits_2x3", REP + ".manifest.json")

TWOQ = {"cx", "cz", "cp", "rzz"}


def rel(p):
    return os.path.relpath(p, ROOT)


def sha256_file(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def git_commit():
    h = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], text=True).strip()
    dirty = subprocess.call(["git", "-C", ROOT, "diff", "--quiet", "--", "2x4_compression_using_ai_v1",
                             "2x3_compression_using_ai_v1", "src"])
    return h + ("+dirty(study folders or src)" if dirty else "")


def is2q(g):
    return len(g[1]) == 2


def qs_int(g):
    return [int(q) for q in g[1]]


def par_eq(a, b, tol=1e-12):
    if a is None or b is None:
        return a is None and b is None
    return bool(np.max(np.abs(np.asarray(a, dtype=complex) - np.asarray(b, dtype=complex))) <= tol)


# ---------------------------------------------------------------- tagged copies of the finishing pass
# Each function mirrors c2x4.peephole line for line and carries a tag list; the caller asserts that the gate
# output equals the library function's output, so the tags describe exactly the frozen pass.
def t_merge_1q(gates, tags):
    out, otag, last, merges = [], [], {}, []
    for (nm, qs, par), tg in zip(gates, tags):
        if nm in ("rz", "ry", "p") and len(qs) == 1:
            q = qs[0]
            k = last.get(q)
            if k is not None and out[k][0] == nm and out[k][1] == qs:
                out[k] = (nm, qs, out[k][2] + par)
                if otag[k] != tg:
                    merges.append((otag[k], tg))
                continue
        out.append((nm, qs, par))
        otag.append(tg)
        for q in qs:
            last[q] = len(out) - 1
    return out, otag, merges


def t_cancel_cx(gates, tags, window=400):
    g = list(gates)
    alive = [True] * len(g)
    pairs = []
    for i, gi in enumerate(g):
        if not alive[i] or gi[0] != "cx":
            continue
        c, t = gi[1]
        steps = 0
        for j in range(i + 1, len(g)):
            if not alive[j]:
                continue
            gj = g[j]
            if gj[0] == "cx" and gj[1] == [c, t]:
                alive[i] = alive[j] = False
                pairs.append((tags[i], tags[j]))
                break
            if not PH.commutes_with_cx(gj, c, t):
                break
            steps += 1
            if steps > window:
                break
    return [x for x, a in zip(g, alive) if a], [x for x, a in zip(tags, alive) if a], pairs


def t_optimise(gates, tags, rounds=6, log=None):
    for _ in range(rounds):
        ref1 = PH.merge_1q(gates)
        gates, tags, merges = t_merge_1q(gates, tags)
        assert [(a[0], a[1]) for a in gates] == [(b[0], b[1]) for b in ref1]
        ref2, r_lib = PH.cancel_cx(gates)
        gates, tags, pairs = t_cancel_cx(gates, tags)
        assert len(pairs) == r_lib and [(a[0], a[1]) for a in gates] == [(b[0], b[1]) for b in ref2]
        if log is not None:
            log["merges"] += merges
            log["pairs"] += pairs
        if r_lib == 0:
            break
    return gates, tags


def t_resynth(gates, tags, log):
    out, saved = PH.resynth_cx_runs(gates)
    otag = []
    i = j = 0
    n, m = len(gates), len(out)
    while i < n:
        if gates[i][0] != "cx":
            assert out[j][0] == gates[i][0] and out[j][1] == gates[i][1]
            otag.append(tags[i])
            i += 1
            j += 1
            continue
        i2 = i
        while i2 < n and gates[i2][0] == "cx":
            i2 += 1
        j2 = j
        while j2 < m and out[j2][0] == "cx":
            j2 += 1
        run_t = tags[i:i2]
        same = (i2 - i == j2 - j) and all(out[j + a][1] == gates[i + a][1] for a in range(i2 - i))
        if same:
            otag += run_t
        else:
            segs = sorted(set(run_t), key=run_t.index)
            log["resynth"].append({"segments": segs, "before": i2 - i, "after": j2 - j})
            otag += [segs[0] if len(segs) == 1 else "+".join(segs)] * (j2 - j)
        i, j = i2, j2
    assert j == m
    return out, otag


# ---------------------------------------------------------------- layering and drawing
def asap_layers_2q(gates):
    """Two-qubit ASAP layer of every two-qubit gate (one-qubit gates free) -> list of (layer, gate index)."""
    level = {}
    res = []
    for i, g in enumerate(gates):
        if is2q(g):
            a, b = qs_int(g)
            L = max(level.get(a, 0), level.get(b, 0)) + 1
            level[a] = level[b] = L
            res.append((L, i))
    return res


def draw_columns(gates, rows):
    """Column for every gate: a gate spans the rows between its qubits (drawing never overlaps)."""
    nxt = {}
    cols = []
    for g in gates:
        r = [rows[q] for q in qs_int(g)]
        lo, hi = min(r), max(r)
        c = max(nxt.get(x, 0) for x in range(lo, hi + 1))
        for x in range(lo, hi + 1):
            nxt[x] = c + 1
        cols.append(c)
    return cols


def fmt_angle(nm, par):
    if par is None:
        return ""
    if nm == "unitary":
        U = np.asarray(par, dtype=complex)
        return "2x2 unitary [[%.3f%+.3fi, %.3f%+.3fi], [%.3f%+.3fi, %.3f%+.3fi]]" % (
            U[0, 0].real, U[0, 0].imag, U[0, 1].real, U[0, 1].imag, U[1, 0].real, U[1, 0].imag, U[1, 1].real, U[1, 1].imag)
    return "angle %.6f rad" % float(par)


LABEL = {"ry": "Ry", "rz": "Rz", "p": "P", "h": "H", "x": "X", "unitary": "U", "rx": "Rx"}
FILE_COL = {"ink": "#1d1f24", "wire": "#9aa0aa", "theta": "#ffd8a8", "theta_s": "#d9480f", "const": "#e9ecef",
            "const_s": "#6a6f7a", "x": "#ffffff", "cx": "#0b7285", "cz": "#7048e8", "bg": "#ffffff", "muted": "#6a6f7a"}


def circuit_svg(gates, thetadep, wire_labels, mode="page", title=""):
    """SVG of a gate list.  mode 'file': literal colours on white; mode 'page': classes (themed by the page CSS)."""
    qs = sorted({q for g in gates for q in qs_int(g)})
    rows = {q: i for i, q in enumerate(qs)}
    cols = draw_columns(gates, rows)
    ncol = (max(cols) + 1) if cols else 1
    PX, PY, LM, TM = 26, 26, 112, 14
    W = LM + ncol * PX + 16
    H = TM + len(qs) * PY + 8
    out = []

    def a(cls, fill=None, stroke=None):
        if mode == "page":
            return f'class="{cls}"'
        s = []
        if fill is not None:
            s.append(f'fill="{fill}"')
        if stroke is not None:
            s.append(f'stroke="{stroke}"')
        return " ".join(s)
    C = FILE_COL
    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
               f'role="img" aria-label="{escape(title)}" font-family="system-ui,sans-serif">')
    if mode == "file":
        out.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="{C["bg"]}"/>')
    for q in qs:
        y = TM + rows[q] * PY + PY / 2
        out.append(f'<line x1="{LM - 6}" y1="{y}" x2="{W - 8}" y2="{y}" stroke-width="1" {a("cw", stroke=C["wire"])}/>')
        out.append(f'<text x="{LM - 10}" y="{y + 4}" text-anchor="end" font-size="11" {a("cl", fill=C["ink"])}>'
                   f'{escape(wire_labels[q])}</text>')
    for (nm, qq, par), c, td in zip(gates, cols, thetadep):
        x = LM + c * PX + PX / 2
        qq = [int(q) for q in qq]
        tip = f"{nm} on q{','.join(map(str, qq))}" + (f"; {fmt_angle(nm, par)}" if par is not None else "") + \
            ("; angle changes with k (theta-dependent)" if td else "")
        out.append(f'<g><title>{escape(tip)}</title>')
        if len(qq) == 2:
            y0, y1 = (TM + rows[q] * PY + PY / 2 for q in qq)
            col = C["cx"] if nm == "cx" else C["cz"]
            cls = "gcx" if nm == "cx" else "gcz"
            out.append(f'<line x1="{x}" y1="{y0}" x2="{x}" y2="{y1}" stroke-width="1.6" {a(cls + "l", stroke=col)}/>')
            out.append(f'<circle cx="{x}" cy="{y0}" r="3.6" {a(cls + "d", fill=col)}/>')
            if nm == "cx":
                out.append(f'<circle cx="{x}" cy="{y1}" r="7" fill="none" stroke-width="1.6" {a("gcxt", stroke=col)}/>')
                out.append(f'<line x1="{x - 7}" y1="{y1}" x2="{x + 7}" y2="{y1}" stroke-width="1.6" {a("gcxl", stroke=col)}/>')
                out.append(f'<line x1="{x}" y1="{y1 - 7}" x2="{x}" y2="{y1 + 7}" stroke-width="1.6" {a("gcxl", stroke=col)}/>')
            else:
                out.append(f'<circle cx="{x}" cy="{y1}" r="3.6" {a(cls + "d", fill=col)}/>')
                if nm in ("cp", "rzz"):
                    lab = "P" if nm == "cp" else "ZZ"
                    out.append(f'<rect x="{x + 3}" y="{(y0 + y1) / 2 - 7}" width="12" height="13" rx="2" '
                               f'{a("gczb", fill=C["bg"], stroke=col)}/>')
                    out.append(f'<text x="{x + 9}" y="{(y0 + y1) / 2 + 3.5}" text-anchor="middle" font-size="9" '
                               f'{a("gczt", fill=C["cz"])}>{lab}</text>')
        else:
            y = TM + rows[qq[0]] * PY + PY / 2
            if td:
                cls, fill, st = "g1t", C["theta"], C["theta_s"]
            elif nm == "x":
                cls, fill, st = "g1x", C["x"], C["ink"]
            else:
                cls, fill, st = "g1c", C["const"], C["const_s"]
            out.append(f'<rect x="{x - 10}" y="{y - 9}" width="20" height="18" rx="3" stroke-width="1.2" '
                       f'{a(cls, fill=fill, stroke=st)}/>')
            out.append(f'<text x="{x}" y="{y + 3.8}" text-anchor="middle" font-size="10" font-weight="600" '
                       f'{a(cls + "t", fill=C["ink"])}>{LABEL.get(nm, nm)}</text>')
        out.append('</g>')
    out.append('</svg>')
    return "\n".join(out), {"width": W, "height": H, "columns": ncol, "wires": qs}


def skyline_svg(layers, gates, tags, seg_order, wire_labels, mode="page"):
    """Whole circuit: one column per two-qubit ASAP layer, one row per qubit; each gate a vertical bar coloured
    by its term segment."""
    nL = max(L for L, _ in layers)
    PX, PY, LM, TM = 2.0, 14, 112, 52
    W = LM + nL * PX + 10
    H = TM + 20 * PY + 26
    pal = {}
    for s in seg_order:
        if s == "diag":
            pal[s] = ("#868e96", "skd")
        elif s.startswith("hop"):
            pal[s] = ("#1971c2" if int(s[3:]) % 2 == 0 else "#74c0fc", "skh%d" % (int(s[3:]) % 2))
        elif s.startswith("plaq"):
            pal[s] = ("#d9480f" if int(s[4:]) % 2 == 0 else "#ffa94d", "skp%d" % (int(s[4:]) % 2))
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H}" width="{W:.0f}" height="{H}" role="img" '
           f'aria-label="All {len(layers)} two-qubit gates of the circuit in their {nL} ASAP layers, coloured by term" '
           f'font-family="system-ui,sans-serif">']
    if mode == "file":
        out.append(f'<rect x="0" y="0" width="{W:.0f}" height="{H}" fill="#ffffff"/>')
    ink = 'class="cl"' if mode == "page" else 'fill="#1d1f24"'
    wire = 'class="cw"' if mode == "page" else 'stroke="#d9d6cf"'
    for q in range(20):
        y = TM + q * PY + PY / 2
        out.append(f'<line x1="{LM}" y1="{y}" x2="{W - 10:.0f}" y2="{y}" stroke-width="0.6" {wire}/>')
        out.append(f'<text x="{LM - 6}" y="{y + 4}" text-anchor="end" font-size="10" {ink}>{escape(wire_labels[q])}</text>')
    span = {}
    for L, i in layers:
        a_, b_ = sorted(qs_int(gates[i]))
        s = tags[i]
        base = s.split("+")[0]
        col, cls = pal.get(base, ("#000000", "skx"))
        x = LM + (L - 1) * PX
        y0 = TM + a_ * PY + PY / 2 - 3
        y1 = TM + b_ * PY + PY / 2 + 3
        attr = f'class="{cls}"' if mode == "page" else f'fill="{col}"'
        out.append(f'<rect x="{x:.1f}" y="{y0}" width="{PX * 0.9:.2f}" height="{y1 - y0}" {attr}/>')
        lo, hi = span.get(base, (L, L))
        span[base] = (min(lo, L), max(hi, L))
    # term spans above the plot
    for idx, s in enumerate(seg_order):
        if s not in span:
            continue
        lo, hi = span[s]
        x0, x1 = LM + (lo - 1) * PX, LM + hi * PX
        y = 10 + (idx % 4) * 11
        out.append(f'<line x1="{x0:.1f}" y1="{y + 3}" x2="{x1:.1f}" y2="{y + 3}" stroke-width="1" {wire}/>')
        out.append(f'<text x="{(x0 + x1) / 2:.1f}" y="{y}" text-anchor="middle" font-size="10" {ink}>{s}</text>')
    yb = TM + 20 * PY + 16
    for Lt in range(0, nL + 1, 100):
        x = LM + Lt * PX
        out.append(f'<text x="{x:.1f}" y="{yb}" text-anchor="middle" font-size="10" {ink}>{Lt}</text>')
    out.append('</svg>')
    return "\n".join(out), span


# ---------------------------------------------------------------- main
def main():
    t0 = time.time()
    os.makedirs(SVG_DIR, exist_ok=True)
    head = family_header(FAM)
    head5 = family_header(FAM5)
    A = get_family_ir(FAM)
    A5 = get_family_ir(FAM5)
    allc = A + A5
    byid = {cid: (g, md) for cid, g, md in allc}
    frozen, md = byid[REP]

    # ---- skeleton and angle checks (claim: same skeleton for every k; only angles change)
    def strip_prep(g, md_):
        npx = bin(int(md_["reference_bits"])).count("1")
        assert all(x[0] == "x" for x in g[:npx])
        return g[npx:]

    def skel(g):
        return tuple((n, tuple(int(q) for q in qs)) for n, qs, p in g)
    groups = {}
    for cid, g, m in allc:
        groups.setdefault((m["twoB"], m["reference"]), []).append((m["k"], g, m))
    skel_rows = []
    all_steps = set()
    for (tb, r), lst in sorted(groups.items()):
        lst.sort(key=lambda t: t[0])
        sk_full = {skel(g) for _, g, _ in lst}
        sk_step = {skel(strip_prep(g, m)) for _, g, m in lst}
        all_steps |= sk_step
        skel_rows.append({"twoB": tb, "reference": r, "k": [k for k, _, _ in lst], "n_prep_x": bin(int(lst[0][2]["reference_bits"])).count("1"),
                          "distinct_skeletons_incl_prep": len(sk_full), "distinct_step_skeletons": len(sk_step),
                          "n_2q": sorted({m["n_2q"] for _, _, m in lst}), "depth_2q": sorted({m["depth_2q"] for _, _, m in lst})})

    # theta-dependence of every gate position of the representative reference (k = 1..5, same skeleton)
    ks = sorted(groups[(md["twoB"], md["reference"])], key=lambda t: t[0])
    thetadep = []
    lin_ok = lin_bad = 0
    for pos, gate in enumerate(frozen):
        pars = [g[pos][2] for _, g, _ in ks]
        dep = not all(par_eq(pars[0], p) for p in pars[1:])
        thetadep.append(dep)
        if dep and gate[0] in ("ry", "rz", "p", "cp", "rx"):
            p1 = float(pars[0])
            if all(abs(float(p) - (i + 1) * p1) < 1e-9 for i, p in enumerate(pars)):
                lin_ok += 1
            else:
                lin_bad += 1
    n_dep_by_name = {}
    for g, d in zip(frozen, thetadep):
        if d:
            n_dep_by_name[g[0]] = n_dep_by_name.get(g[0], 0) + 1
    # are the theta-dependent positions the same for B = 1 (other dt)?
    tb1 = sorted(groups[(2, 57)], key=lambda t: t[0])
    dep_b1 = []
    for pos in range(len(tb1[0][1])):
        pars = [g[pos][2] for _, g, _ in tb1]
        dep_b1.append(not all(par_eq(pars[0], p) for p in pars[1:]))
    off0 = bin(int(md["reference_bits"])).count("1")
    off1 = bin(int(tb1[0][2]["reference_bits"])).count("1")
    same_dep_pattern = thetadep[off0:] == dep_b1[off1:]

    # ---- rebuild term by term
    P = get_problem(3)
    fam = family_from_spec(SPEC, lx=3)
    th = P.theta(md["twoB"], md["k"])
    assert abs(th - md["theta"]) < 1e-15
    seg_order = ["prepare", "diag"] + P.names[1:]
    raw = {"prepare": list(P.factory.prepare(md["reference"])), "diag": list(P.factory.diag_gates(th))}
    for nm in P.names[1:]:
        raw[nm] = list(term_builder(fam, nm)(P, nm, th, {"twoB": md["twoB"], "ref": md["reference"], "k": md["k"]}))
    gates_in, tags_in = [], []
    for s in seg_order:
        for nm, qq, par in raw[s]:
            gates_in.append((nm, [int(q) for q in qq], par))
            tags_in.append(s)
    lib = finish(fam, [g for g in gates_in])
    log = {"merges": [], "pairs": [], "resynth": []}
    g1, t1 = t_optimise(gates_in, tags_in, log=log)
    g2, t2 = t_resynth(g1, t1, log)
    g3, t3 = t_optimise(g2, t2, log=log)
    assert len(g3) == len(lib) == len(frozen)
    for a_, b_, c_ in zip(g3, lib, frozen):
        assert a_[0] == b_[0] == c_[0] and [int(q) for q in a_[1]] == [int(q) for q in b_[1]] == [int(q) for q in c_[1]]
        assert par_eq(a_[2], c_[2], 0.0) if (a_[2] is not None and np.ndim(a_[2]) == 0) else par_eq(a_[2], c_[2], 1e-15)
    rebuild_equal = True
    # contiguity of the tags along the gate list
    order_ix = {s: i for i, s in enumerate(seg_order)}
    seq = [order_ix[t.split("+")[0]] for t in t3]
    monotone = all(a_ <= b_ for a_, b_ in zip(seq, seq[1:]))
    cross_pairs = [p for p in log["pairs"] if p[0] != p[1]]
    cross_merges = [m for m in log["merges"] if m[0] != m[1]]
    multi_resynth = [r for r in log["resynth"] if len(r["segments"]) > 1]

    # ---- qubit layout
    codec = Codec(P.M.basis)
    lat = P.M.basis.lat
    ends = lat.ends()
    layout = []
    for s in range(lat.n_sites):
        o = int(codec.offsets[s])
        for i, (l, role) in enumerate(ends[s]):
            a_, b_, d_ = lat.links[l]
            layout.append({"q": o + i, "site": s, "kind": "flux", "link": l, "end": role, "other_site": b_ if role == "out" else a_,
                           "dir": d_})
        layout.append({"q": o + len(ends[s]), "site": s, "kind": "vertex", "link": None})
    layout.sort(key=lambda r: r["q"])
    wl = {}
    for r in layout:
        wl[r["q"]] = f"q{r['q']} s{r['site']} " + (f"l{r['link']}" if r["kind"] == "flux" else "v")

    # ---- per segment
    try:
        cert = json.load(open(CERT))
    except FileNotFoundError:
        cert = None
    r004 = json.load(open(R004))
    arch = json.load(open(ARCHIVE))
    segs = []
    final_by = {s: [] for s in seg_order}
    gate_range = {}
    for gi, (g, tg, dep) in enumerate(zip(g3, t3, thetadep)):
        b = tg.split("+")[0]
        final_by[b].append((g, dep))
        lo, hi = gate_range.get(b, (gi, gi))
        gate_range[b] = (min(lo, gi), max(hi, gi))
    svg_page = {}
    for s in seg_order:
        gl = [g for g, _ in final_by[s]]
        dl = [d for _, d in final_by[s]]
        rec = {"name": s}
        n2_raw = sum(1 for g in raw[s] if is2q(g))
        n2 = sum(1 for g in gl if is2q(g))
        ops = {}
        for g in gl:
            ops[g[0]] = ops.get(g[0], 0) + 1
        rec.update({"n_gates_built": len(raw[s]), "n_2q_built": n2_raw, "n_gates_final": len(gl), "n_2q_final": n2,
                    "ops_final": ops, "n_theta_dependent": int(sum(dl)),
                    "theta_dependent_ops": {k: sum(1 for g, d in zip(gl, dl) if d and g[0] == k) for k in sorted(set(g[0] for g in gl))}})
        # frame / core / unframe split by the first and last theta-dependent gate (my reading)
        idx = [i for i, d in enumerate(dl) if d]
        if idx:
            f0, f1 = idx[0], idx[-1]
            rec["split_my_reading"] = {"before_first_theta_gate_2q": sum(1 for g in gl[:f0] if is2q(g)),
                                       "between_2q": sum(1 for g in gl[f0:f1 + 1] if is2q(g)),
                                       "after_last_theta_gate_2q": sum(1 for g in gl[f1 + 1:] if is2q(g))}
        if s not in ("prepare", "diag"):
            sup = P.support(s)
            sup_, states, h, pos = P.local(s)
            changed = 0
            H = np.asarray(h)
            for i in range(len(states)):
                for j in range(len(states)):
                    if i != j and abs(H[i, j]) > 1e-12:
                        changed |= states[i] ^ states[j]
            changed_q = [sup[b] for b in range(len(sup)) if (changed >> b) & 1]
            rec.update({"support": sup, "changed_qubits": changed_q, "n_local_codewords": len(states)})
            rec["proposal"] = arch["operator"][s]["best"]["label"]
            pt = r004["per_term_2x3"].get(s, {})
            rec["report004_A"] = pt.get("A")
            rec["report004_B_mean"] = pt.get("B_mean")
            # package's own IR for this term (the frozen family, before qiskit's level-3 transpilation)
            base = P.baseline_term_ir(s, th)
            rec["package_ir_2q"] = sum(1 for g in base if is2q(g))
            if cert:
                rows = [r for r in cert["rows"] if r["term"] == s]
                rec["multiplexors"] = [{k: r[k] for k in ("mux", "n_controls", "support_used", "support_lb", "walk_cnots",
                                                         "walk_lower_bound", "frame_cnots", "flag_cnots", "certified_optimal",
                                                         "walk_optimal", "milp_status", "n_fixed", "n_free", "flip_pattern")}
                                       for r in rows]
        else:
            if s == "diag":
                rec["package_ir_2q"] = n2_raw
            rec["support"] = sorted({q for g in gl for q in qs_int(g)})
        rec["touched_qubits"] = sorted({q for g in gl for q in qs_int(g)})
        rec["gate_range_in_frozen_list"] = list(gate_range.get(s, (None, None)))
        tt = {}
        for g, d in zip(gl, dl):
            if d and len(g[1]) == 1:
                tt[int(g[1][0])] = tt.get(int(g[1][0]), 0) + 1
        rec["theta_rotation_targets"] = tt
        rec["cross_cancellations_with"] = sorted({(b if a_ == s else a_) for a_, b in cross_pairs if s in (a_, b)})
        if gl:
            title = f"{s}: {len(gl)} gates, {n2} two-qubit, circuit {REP} of {FAM}"
            svg_f, dims = circuit_svg(gl, dl, wl, "file", title)
            with open(os.path.join(SVG_DIR, f"dupflux_2x3_{s}.svg"), "w") as fh:
                fh.write(svg_f)
            svg_p, _ = circuit_svg(gl, dl, wl, "page", title)
            svg_page[s] = svg_p
            rec["svg"] = f"data/dupflux_2x3_circuits/dupflux_2x3_{s}.svg"
            rec["svg_dims"] = dims
        segs.append(rec)

    # ---- full-circuit picture
    layers = asap_layers_2q(g3)
    depth2 = max(L for L, _ in layers)
    sky_f, span = skyline_svg(layers, g3, t3, seg_order, wl, "file")
    with open(os.path.join(SVG_DIR, "dupflux_2x3_skyline.svg"), "w") as fh:
        fh.write(sky_f)
    sky_p, _ = skyline_svg(layers, g3, t3, seg_order, wl, "page")
    svg_page["skyline"] = sky_p
    pair_count = {}
    for L, i in layers:
        a_, b_ = sorted(qs_int(g3[i]))
        pair_count[f"{a_}-{b_}"] = pair_count.get(f"{a_}-{b_}", 0) + 1
    per_qubit_2q = [0] * 20
    for L, i in layers:
        for q in qs_int(g3[i]):
            per_qubit_2q[q] += 1

    # ---- reference state
    lab = P.M.basis.labels[md["reference"]]
    ref = {"index": md["reference"], "bits_int": int(md["reference_bits"]),
           "x_qubits": [q for q in range(20) if (int(md["reference_bits"]) >> q) & 1],
           "label": {"j2": list(lab[0]), "n": list(lab[1]), "iota": list(lab[2])},
           "codeword_equal_ref_bits": int(sum(b << k for k, b in enumerate(codec.encode(lab)))) == int(md["reference_bits"])}
    other_refs = []
    for (tb, r) in sorted(groups):
        bi = int(groups[(tb, r)][0][2]["reference_bits"])
        lb = P.M.basis.labels[r]
        other_refs.append({"twoB": tb, "reference": r, "x_qubits": [q for q in range(20) if (bi >> q) & 1],
                           "n": list(lb[1]), "j2": list(lb[0])})

    # ---- native export, measurement
    qasm_path = os.path.join(PKG_Q, "2x3", "dupflux_classA", "B0", REP + ".qasm")
    qasm = open(qasm_path).read()
    lines = [x.strip() for x in qasm.splitlines() if x.strip()]
    meas = []
    measured = set()
    gate_after_measure = 0
    nat_ops = {}
    for ln in lines:
        m = re.match(r"measure q\[(\d+)\] -> c\[(\d+)\];", ln)
        if m:
            meas.append((int(m.group(1)), int(m.group(2))))
            measured.add(int(m.group(1)))
            continue
        m = re.match(r"([A-Za-z0-9_]+)(\(.*\))? (.*);", ln)
        if m and m.group(1) not in ("OPENQASM", "include", "qreg", "creg"):
            nat_ops[m.group(1)] = nat_ops.get(m.group(1), 0) + 1
            for q in re.findall(r"q\[(\d+)\]", m.group(3)):
                if int(q) in measured:
                    gate_after_measure += 1
    first_meas_line = next(i for i, ln in enumerate(lines) if ln.startswith("measure"))
    n_gate_lines_after_first_measure = sum(1 for ln in lines[first_meas_line:] if not ln.startswith("measure"))
    man = json.load(open(os.path.join(PKG_Q, "manifest.json")))
    ment = [c for c in man["circuits"] if c.get("cell") == "dupflux_classA_2x3" and c["circuit_id"] == REP][0]
    nat = json.load(open(NATIVE))
    specs = json.load(open(SPECS_Q))
    inv = json.load(open(INV))["rows"]["dupflux_classA_2x3"]
    frozen_man = json.load(open(FROZEN_MAN))
    measurement = {
        "qasm_file": rel(qasm_path), "qasm_sha256": sha256_file(qasm_path),
        "n_measure": len(meas), "map_identity": all(a_ == b_ for a_, b_ in meas), "measured_qubits": sorted(measured),
        "gates_on_a_qubit_after_its_measure": gate_after_measure,
        "gate_lines_after_first_measure_line": n_gate_lines_after_first_measure,
        "measure_order_in_file": [a_ for a_, _ in meas],
        "native_ops_in_qasm": nat_ops,
        "manifest_measure_map": ment["measure_map"], "manifest_native_counts": ment["native_counts"],
        "manifest_devices": {d: {k: v for k, v in ment["devices"][d].items() if k in ("planned_shots", "N_noiseless", "f_this_native_circuit", "hqc", "jobs")} for d in ment["devices"]},
        "manifest_hqc_per_shot": ment["hqc_per_shot"], "manifest_checks": ment["checks"],
        "manifest_compile": ment["compile"],
        "spam": {d: {k: specs["devices"][d][k] for k in specs["devices"][d] if k.startswith("spam") or "crosstalk" in k}
                 for d in ("H2-2", "Helios-1")},
        "model_inputs": {k: {kk: specs["model_inputs"][k][kk] for kk in ("p1", "p2", "spam0", "spam1", "mem_depth1")}
                         for k in ("quantinuum_h2_2", "quantinuum_helios_1")},
        "spam_sources": {k: specs["sources"][k] for k in ("pv", "helios_paper")},
    }
    native = {"summary": nat["summary"], "file": rel(NATIVE),
              "inventory_quantinuum_l3": inv["native"]["quantinuum_l3"],
              "clean_fraction_campaign": {d: {k: inv["clean_fraction_campaign_compile"][d][k] for k in ("f", "f_gate_1q", "f_gate_2q", "f_memory", "f_readout", "n_2q", "n_1q_native")}
                                          for d in ("quantinuum_h2_2", "quantinuum_helios_1")},
              "inventory_file": rel(INV),
              "frozen_2x3_same_circuit": {"file": rel(FROZEN_MAN), "original_ir_counts": frozen_man["original_ir_counts"],
                                         "level0_counts": frozen_man["levels"]["0"]["counts"]},
              "r004_2x3": r004["2x3"]}

    # ---- worked shots
    sdir = os.path.join(SAMPLES, "quantinuum_h2_2", REP)
    meta = json.load(open(os.path.join(sdir, "c000.json")))
    z = np.load(os.path.join(sdir, "c000.npz"))
    post, nf = z["post"].astype(np.int64), z["nf"].astype(np.int64)
    sector = set(int(i) for i in P.M.basis.sector(md["twoB"]))
    ints = P.ints
    lookup = {int(ints[i]): int(i) for i in sector}

    def decode(key):
        bits = tuple((int(key) >> k) & 1 for k in range(20))
        try:
            i, lb = codec.decode(bits, md["twoB"])
            return {"verdict": "accepted", "index": int(i), "label": {"j2": list(lb[0]), "n": list(lb[1]), "iota": list(lb[2])}}
        except Reject as r:
            out = {"verdict": str(r)}
            if str(r) == "link":
                seen = {}
                for s in range(lat.n_sites):
                    o, w = codec.offsets[s], codec.widths[s]
                    for q, (l, _) in zip(range(o, o + len(ends[s])), ends[s]):
                        seen.setdefault(l, []).append((q, bits[q]))
                out["mismatched_links"] = [{"link": l, "copies": v} for l, v in seen.items() if v[0][1] != v[1][1]]
            if str(r) == "sector":
                ns = []
                for s in range(lat.n_sites):
                    o, w = codec.offsets[s], codec.widths[s]
                    _, n_, _ = codec.decode_vertex(s, bits[o:o + w])
                    ns.append(n_)
                out["n"] = ns
                out["twoB"] = int(sum(ns[s] - lat.n_vac(s) for s in range(lat.n_sites)))
            return out
    verdicts = [decode(k) for k in post]
    stats = {}
    for v in verdicts:
        stats[v["verdict"]] = stats.get(v["verdict"], 0) + 1
    # the campaign decoder is a lookup table on the sector's codewords; check equivalence on this file
    equiv = all((v["verdict"] == "accepted") == (int(k) in lookup) and (v["verdict"] != "accepted" or v["index"] == lookup[int(k)])
                for v, k in zip(verdicts, post))
    # exact target of this circuit (package coarse state, dressed basis) -> ideal probability of each basis state
    psi_t = P.target(md["twoB"], md["reference"], md["k"])
    p_ideal = np.abs(psi_t) ** 2
    refkey = int(md["reference_bits"])
    ndiff = [bin(int(k) ^ refkey).count("1") for k in post]
    rules = {  # first shot (file order) meeting each rule; documented on the page
        "accepted_reference": lambda i, k, v: v["verdict"] == "accepted" and k == refkey,
        "accepted_other": lambda i, k, v: v["verdict"] == "accepted" and k != refkey and nf[i] == 0,
        "link": lambda i, k, v: v["verdict"] == "link" and len(v["mismatched_links"]) == 1,
        "sector": lambda i, k, v: v["verdict"] == "sector",
        "flag": lambda i, k, v: v["verdict"] == "flag" and ndiff[i] <= 2,
    }
    ex = {}
    for i, (k, v) in enumerate(zip(post, verdicts)):
        for name, rule in rules.items():
            if name not in ex and rule(i, int(k), v):
                ex[name] = (i, int(k), v)
    examples = {}
    for name, (i, k, v) in ex.items():
        bits = [(k >> q) & 1 for q in range(20)]
        refbits = [(refkey >> q) & 1 for q in range(20)]
        e = {"shot": i, "key": k, "bits_q0_to_q19": bits, "differs_from_reference": [q for q in range(20) if bits[q] != refbits[q]],
             "qiskit_style_string_q19_left": "".join(str(b) for b in bits[::-1]),
             "n_faults_in_trajectory": int(nf[i]), "decode": v}
        if v["verdict"] == "accepted":
            e["p_ideal"] = float(p_ideal[v["index"]])
        examples[name] = e
    acc_idx = [v["index"] for v in verdicts if v["verdict"] == "accepted"]
    n_unique_acc = len(set(acc_idx))
    acc_in_ideal = sum(1 for i in acc_idx if p_ideal[i] > 1e-12)
    ideal_support = int(np.sum(p_ideal > 1e-12))
    rule_text = {"accepted_reference": "first accepted shot equal to the reference string",
                 "accepted_other": "first accepted shot that differs from the reference and whose trajectory had no fault",
                 "link": "first shot rejected for a link mismatch on exactly one link",
                 "sector": "first shot rejected for the wrong sector",
                 "flag": "first flag-rejected shot within two bit flips of the reference"}
    shots = {"file": rel(os.path.join(sdir, "c000.npz")), "meta_file": rel(os.path.join(sdir, "c000.json")),
             "device": meta["device"], "shots": meta["shots"], "seed_simulator": meta["seed_simulator"],
             "seed_readout": meta["seed_readout"], "readout_p10_p01": meta["readout_p10_p01"],
             "fault_free_fraction": meta["fault_free_fraction"], "f_gate": meta["f_gate"], "p_ref": meta["p_ref"],
             "sector_size": meta["sector_size"], "noise_placement": meta["noise_placement"],
             "verdict_counts": stats, "n_unique_accepted": n_unique_acc,
             "accepted_with_nonzero_ideal_probability": acc_in_ideal, "ideal_support_size": ideal_support,
             "fault_free_shots": int(np.sum(nf == 0)), "example_rules": rule_text,
             "campaign_lookup_decoder_equivalent": equiv, "examples": examples,
             "noise_model_params": meta["noise_model_params"]}

    phys_p = os.path.join(ROOT, "noisy_encodings_skqd_v1", "results", "f", "physics.json")
    phys = json.load(open(phys_p))
    skqd_result = {"file": rel(phys_p), "datasets": {}}
    for key in ("noiseless|B=0", "quantinuum_h2_2|B=0", "quantinuum_helios_1|B=0"):
        dd = phys["datasets"][key]
        pt = dd["point"]
        skqd_result["datasets"][key] = {"source": dd.get("source"), "plan_total_shots": dd.get("plan_total_shots"),
                                        "accepted": dd.get("accepted"), "size": pt["size"], "E_R": pt["E_R"], "E0": pt["E0"],
                                        "E_R_minus_E0": pt["E_R_minus_E0"], "r_H": pt["r_H"], "weinstein": pt["weinstein"],
                                        "kato_temple_ritz_alpha": pt["kato_temple_ritz_alpha"], "E0_inside_weinstein": pt["E0_inside_weinstein"]}
    evald = json.load(open(EVAL))
    data = {
        "produced_by": rel(os.path.abspath(__file__)),
        "command": "nice -n 10 taskset -c 15-17 ~/miniforge3/envs/coding/bin/python explain/data/make_dupflux_2x3_circuits.py",
        "git_commit": git_commit(),
        "written_utc": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "family": {"name": FAM, "addon": FAM5, "version": head["version"], "spec": head["spec"], "class": head["class"],
                   "contract": head["contract"], "valid_use": head["valid_use"], "n_circuits": head["n_circuits"],
                   "n_circuits_addon": head5["n_circuits"], "kmax": head["kmax"], "dt": head["dt"], "g2": head["g2"], "m": head["m"],
                   "n_2q": head["n_2q"], "depth_2q": head["depth_2q"], "file": rel(family_path(FAM)), "file_sha256": sha256_file(family_path(FAM)),
                   "addon_file": rel(family_path(FAM5)), "addon_file_sha256": sha256_file(family_path(FAM5)),
                   "frozen_git_commit": head["git_commit"], "verification_files": head["verification_files"],
                   "eval_summary": {k: evald["summary"][k] for k in evald["summary"] if k in ("n_pass", "n", "max_dev", "skeleton_k_independent", "certified_max_dev", "n_2q", "depth_2q")}},
        "representative": {"circuit_id": REP, "twoB": md["twoB"], "reference": md["reference"], "k": md["k"], "theta": md["theta"],
                           "dt": md["dt"], "n_2q": md["n_2q"], "n_1q": md["n_1q"], "depth_2q": md["depth_2q"], "ops": md["ops"],
                           "n_gates": len(frozen)},
        "skeleton": {"rows": skel_rows, "distinct_step_skeletons_all_55": len(all_steps),
                     "theta_dependent_positions": int(sum(thetadep)), "theta_dependent_by_gate": n_dep_by_name,
                     "angle_linear_in_k": lin_ok, "angle_not_linear_in_k": lin_bad,
                     "same_theta_dependent_positions_B0_ref25_vs_B1_ref57": same_dep_pattern},
        "rebuild": {"equal_to_frozen": rebuild_equal, "tags_contiguous_in_term_order": monotone,
                    "n_gates_before_pass": len(gates_in), "n_2q_before_pass": sum(1 for g in gates_in if is2q(g)),
                    "n_gates_after_pass": len(g3), "n_2q_after_pass": sum(1 for g in g3 if is2q(g)),
                    "cx_pairs_cancelled": len(log["pairs"]), "cx_pairs_cancelled_across_terms": len(cross_pairs),
                    "cross_pairs": [list(p) for p in cross_pairs], "one_qubit_merges_across_terms": [list(m) for m in cross_merges],
                    "resynth_runs_changed": log["resynth"], "resynth_runs_spanning_terms": multi_resynth},
        "layout": layout, "codec_widths": [int(w) for w in codec.widths], "codec_offsets": [int(o) for o in codec.offsets],
        "lattice": {"sites": [{"s": s, "x1": lat.coords(s)[0], "x2": lat.coords(s)[1], "parity": lat.parity(s), "n_vac": lat.n_vac(s)} for s in range(lat.n_sites)],
                    "links": [{"l": l, "a": a_, "b": b_, "dir": d_, "eta": ("i" if d_ == "x" else int(lat.eta(l).real))} for l, (a_, b_, d_) in enumerate(lat.links)],
                    "plaquettes": [dict(p, P=i) for i, p in enumerate(lat.plaquettes)]},
        "term_order": P.names,
        "reference": ref, "references": other_refs,
        "segments": segs,
        "full": {"n_2q": len(layers), "depth_2q_recomputed": depth2, "term_layer_span": {k: list(v) for k, v in span.items()},
                 "per_qubit_2q": per_qubit_2q, "top_pairs": sorted(pair_count.items(), key=lambda kv: -kv[1])[:12],
                 "n_distinct_pairs": len(pair_count), "svg": "data/dupflux_2x3_circuits/dupflux_2x3_skyline.svg"},
        "native": native, "measurement": measurement, "shots": shots, "skqd_result": skqd_result,
        "certificate_summary": cert["summary"] if cert else None, "certificate_file": rel(CERT),
        "sources": {"family_loader": "2x4_compression_using_ai_v1/families.py", "report004_tables": rel(R004), "archive": rel(ARCHIVE),
                    "cert": rel(CERT), "eval": rel(EVAL), "native": rel(NATIVE), "manifest": rel(os.path.join(PKG_Q, 'manifest.json')),
                    "noise_specs": rel(SPECS_Q), "inventory": rel(INV)},
        "wall_s": time.time() - t0,
    }
    with open(OUT_JSON, "w") as fh:
        json.dump(data, fh, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else int(o))
    with open(OUT_JS, "w") as fh:
        fh.write("// generated by explain/data/make_dupflux_2x3_circuits.py -- do not edit\n")
        fh.write("window.DUPFLUX2X3 = " + json.dumps(json.load(open(OUT_JSON))) + ";\n")
        fh.write("window.DUPFLUX2X3_SVG = " + json.dumps(svg_page) + ";\n")
    print("wrote", rel(OUT_JSON), rel(OUT_JS), "in %.1f s" % (time.time() - t0))
    print("rebuild equal:", rebuild_equal, "contiguous:", monotone, "cross pairs:", len(cross_pairs),
          "resynth:", log["resynth"], "depth", depth2)
    for r in segs:
        print(r["name"], r["n_2q_built"], "->", r["n_2q_final"], r.get("proposal"), r.get("report004_A"), r.get("package_ir_2q"),
              r.get("split_my_reading"), r["cross_cancellations_with"])


if __name__ == "__main__":
    main()
