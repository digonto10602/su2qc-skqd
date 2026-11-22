"""Compressed diagonal terms of the 12-qubit and the spin-network encodings (prompts/006; METHODS section 15).

    build(encoding, Lx, theta, g2, m, regime="a", tselect=True, variant=None) -> TermCircuit

exp(-i theta H_diag), H_diag = m M + g^2/2 E, exact on every code word of the sectors 2B = 0, 2 up to one global phase (checked by `fenc.diag_check`).

Regime "a" (no added CX; the study's key puts CX first):
  twelve   the general circuit's rotations (one phase per mode qubit and per q_j, 0 CX) -- no 0-CX circuit has fewer rotations (METHODS section 15)
  spinnet  the general circuit's CX windows, with the 3-valent vertex written as n_x = b_x + p_x, p_x = b_x XOR (its link bits): 2 rotations per vertex
           instead of 5 (p, p, cp of the package) at the same 6 CX; the 2-valent vertex n_x = f_x + 2 b_x as in the package.
Regime "b" (fewer T at the price of CX): Hamming-weight phasing (Gidney, arXiv:1709.06648; Kivlichan et al., arXiv:1904.01131 section II.C) of the weighted
  sum sum_i w_i x_i: the terms with angles that are integer multiples (powers of two) of one unit theta m are added in binary by a tree of full / half
  adders (carries into fresh ancillas, relative-phase Toffoli `rccx`), one rotation per output bit, then the tree is undone in mirror order.  Output bits
  that are constant on the code words get no rotation; two equal (complementary) bits of one column are merged (dropped) before an adder is spent.
  variants: "tree" (all terms in one tree; spinnet: the parities f_x / p_x copied into ancillas first), "tree-fa" (full adders only), "links"
  (only the electric terms 3 g^2/8 q_l in a tree, the rest as in regime "a").  The default variant of regime "b" is "tree".
tselect: each rotation p(lambda) is emitted as C rz(lambda - k pi/4) with C the Clifford+T word of k pi/4 (k = 0..7) for the k of least
  T(eps = 1e-6) of the study's counting (1 per odd k + pygridsynth count of the remaining angle; ties to the smallest k) -- a counting-level choice that
  needs no relation of the code words and could be applied to any rotation of the study (METHODS section 15).
The entangling skeleton does not depend on theta (only one-qubit gates change).
"""
from __future__ import annotations

import collections
import math

import numpy as np

from .. import ks
from ..codecs import get_codec
from . import TermCircuit

REGIMES = ("a", "b")
VARIANTS_B = ("tree", "tree-fa", "links")
QT = math.pi / 4
_CT = {0: (), 1: ("t",), 2: ("s",), 3: ("s", "t"), 4: ("z",), 5: ("z", "t"), 6: ("sdg",), 7: ("tdg",)}
_EPS = 1e-6


# ------------------------------------------------------------------------------------------------ phase emission
def _tcount(phi: float) -> int:
    from .. import paths

    paths.ensure()
    from su2plaq.metrics.cliffordt import pygridsynth_tcount

    return int(pygridsynth_tcount(float(phi), _EPS))


def _is_ct(phi: float) -> bool:
    q = phi / QT
    return abs(q - round(q)) < 1e-9


def emit_phase(qc, w: int, lam: float, tselect: bool) -> None:
    """p(lam) on wire w, exactly (the global phase of rz is put into qc.global_phase): named Clifford+T gates for a multiple of pi/4, else the cheapest
    C_k rz(lam - k pi/4) (tselect) or rz(lam)."""
    lam = float(lam)
    if _is_ct(lam):                                                  # t, s, z, sdg, tdg are p(k pi/4) exactly: no phase to add
        k = int(round(lam / QT)) % 8
        for g in _CT[k]:
            getattr(qc, g)(w)
        return
    best_k = 0
    if tselect:
        costs = []
        for k in range(8):
            rest = lam - k * QT
            costs.append((len([g for g in _CT[k] if g in ("t", "tdg")]) + _tcount(rest), 0 if k == 0 else 1, k))
        best_k = min(costs)[2]
    for g in _CT[best_k]:
        getattr(qc, g)(w)
    rest = lam - best_k * QT
    qc.global_phase += rest / 2.0                                    # C_k = p(k pi/4) exactly; p(rest) = e^{i rest/2} rz(rest)
    qc.rz(rest, w)


# ------------------------------------------------------------------------------------------------ the classical part (cx, x, rccx) and its values
class _Prog:
    """Ops on wires: ("cx", c, t), ("x", w), ("rccx", a, b, t), ("phase", w, coefficient) with phase = -theta * coefficient * bit.  Tracks the bit value of
    every wire on the code-word patterns (rccx acts as a Toffoli on basis states)."""

    def __init__(self, n_data: int, pats: np.ndarray):
        self.n = n_data
        self.ops = []
        self.val = [((pats >> i) & 1).astype(bool) for i in range(n_data)]
        self.P = len(pats)

    def alloc(self) -> int:
        self.val.append(np.zeros(self.P, dtype=bool))
        return len(self.val) - 1

    def cx(self, c, t):
        self.ops.append(("cx", c, t))
        self.val[t] = self.val[t] ^ self.val[c]

    def x(self, w):
        self.ops.append(("x", w))
        self.val[w] = ~self.val[w]

    def rccx(self, a, b, t):
        self.ops.append(("rccx", a, b, t))
        self.val[t] = self.val[t] ^ (self.val[a] & self.val[b])

    def phase(self, w, coef):
        self.ops.append(("phase", w, float(coef)))

    def mark(self):
        return len(self.ops)

    def undo_from(self, start, end=None):
        """Append the inverse of the classical ops ops[start:end] (phases skipped), in reverse order."""
        for op in reversed(self.ops[start:end]):
            if op[0] == "cx":
                self.cx(op[1], op[2])
            elif op[0] == "x":
                self.x(op[1])
            elif op[0] == "rccx":
                self.rccx(op[1], op[2], op[3])


def _weighted_sum(prog: _Prog, inputs, unit: float, use_ha: bool = True) -> dict:
    """Phase -theta * unit * sum_i w_i x_i (up to a global phase) for inputs [(wire, w_i)], w_i a non-zero integer +-2^k; Hamming-weight phasing.  Returns
    {"n_fa", "n_ha", "n_merged", "n_const", "n_rot_terms"}."""
    start = prog.mark()
    cols = collections.defaultdict(collections.deque)
    used = set()
    for w, wt in inputs:
        wt = int(wt)
        if wt == 0:
            continue
        if w in used:
            raise ValueError(f"wire {w} given twice to the weighted sum")
        used.add(w)
        a = abs(wt)
        k = a.bit_length() - 1
        if a != 1 << k:
            raise ValueError(f"weight {wt} is not +-2^k (Hamming-weight phasing needs power-of-two weights)")
        if wt < 0:
            prog.x(w)                                                # -x = (1 - x) - 1: the constant is a global phase
        cols[k].append(w)
    stats = {"n_fa": 0, "n_ha": 0, "n_merged": 0, "n_const": 0}
    out = []                                                         # (wire, column) that get a rotation
    col = 0
    while cols and col <= max(cols):
        q = cols.get(col, collections.deque())
        while q:
            # drop constant bits; merge equal / complementary pairs
            changed = True
            while changed:
                changed = False
                for i, w in enumerate(list(q)):
                    v = prog.val[w]
                    if v.all() or not v.any():
                        q.remove(w)
                        stats["n_const"] += 1
                        changed = True
                        break
                if changed:
                    continue
                lst = list(q)
                for i in range(len(lst)):
                    for j in range(i + 1, len(lst)):
                        vi, vj = prog.val[lst[i]], prog.val[lst[j]]
                        if np.array_equal(vi, vj):           # x_i + x_j = 2 x_i
                            q.remove(lst[j])
                            q.remove(lst[i])
                            cols[col + 1].append(lst[i])
                            stats["n_merged"] += 1
                            changed = True
                            break
                        if np.array_equal(vi, ~vj):          # x_i + x_j = 1
                            q.remove(lst[j])
                            q.remove(lst[i])
                            stats["n_merged"] += 1
                            changed = True
                            break
                    if changed:
                        break
            if len(q) >= 3:
                a, b, c = q.popleft(), q.popleft(), q.popleft()
                t = prog.alloc()
                prog.cx(c, a)
                prog.cx(c, b)
                prog.rccx(a, b, t)
                prog.cx(c, t)                                        # t = maj(a, b, c)
                prog.cx(a, c)
                prog.cx(b, c)                                        # c = a ^ b ^ c
                q.append(c)
                cols[col + 1].append(t)
                stats["n_fa"] += 1
            elif len(q) == 2 and use_ha:
                a, b = q.popleft(), q.popleft()
                t = prog.alloc()
                prog.rccx(a, b, t)                                   # t = a b
                prog.cx(a, b)                                        # b = a ^ b
                q.append(b)
                cols[col + 1].append(t)
                stats["n_ha"] += 1
            else:
                out += [(w, col) for w in q]
                q.clear()
        col += 1
    for w, c in out:
        prog.phase(w, unit * (1 << c))
    stats["n_rot_terms"] = len(out)
    prog.undo_from(start)
    return stats


def _emit(prog: _Prog, theta: float, tselect: bool):
    from qiskit import QuantumCircuit

    qc = QuantumCircuit(len(prog.val))
    for op in prog.ops:
        if op[0] == "cx":
            qc.cx(op[1], op[2])
        elif op[0] == "x":
            qc.x(op[1])
        elif op[0] == "rccx":
            qc.rccx(op[1], op[2], op[3])
        else:
            emit_phase(qc, op[1], -float(theta) * op[2], tselect)
    return qc


def _check_clean(prog: _Prog):
    for i, v in enumerate(prog.val):
        if i >= prog.n and v.any():
            raise AssertionError(f"ancilla {i} is not returned to |0> on the code words")


def _unit_weights(coefs: dict, unit: float) -> dict:
    """{wire: integer weight} with coefficient = weight * unit; ValueError if a ratio is not an integer (regime "b" needs commensurate angles)."""
    out = {}
    for w, c in coefs.items():
        r = c / unit
        k = int(round(r))
        if abs(r - k) > 1e-9:
            raise ValueError(f"coefficient {c} is not an integer multiple of the unit {unit}: regime 'b' needs 3 g^2/(8 m) to be an integer power of two "
                             "(on the line m = 3 g^2/16 it is 2)")
        out[w] = k
    return out


# ------------------------------------------------------------------------------------------------ twelve
def _twelve(Lx, theta, g2, m, regime, tselect, variant):
    from ..diag_check import patterns

    codec = get_codec("twelve", Lx)
    lat = codec.lat
    qubits, coef = [], []
    for s in range(codec.n_sites):
        sgn = 1.0 if lat.parity(s) == 0 else -1.0
        for i in range(2):
            qubits.append(codec.mode0 + 2 * s + i)
            coef.append(m * sgn)
    for l in range(codec.n_links):
        qubits.append(3 * l + 2)
        coef.append(3.0 * g2 / 8.0)
    pats = patterns("twelve", Lx, qubits)
    prog = _Prog(len(qubits), pats)
    stats = {}
    if regime == "a":
        for w, c in enumerate(coef):
            prog.phase(w, c)
        construction = "phase per mode qubit and q_j (general rotations)" + (", T-select" if tselect else "")
    else:
        unit = abs(m)
        wts = _unit_weights(dict(enumerate(coef)), unit)
        if variant == "links":
            for w, c in enumerate(coef[:2 * codec.n_sites]):
                prog.phase(w, c)
            stats = _weighted_sum(prog, [(w, wts[w]) for w in range(2 * codec.n_sites, len(qubits))], unit)
        else:
            stats = _weighted_sum(prog, [(w, wts[w]) for w in range(len(qubits))], unit, use_ha=(variant != "tree-fa"))
        construction = f"Hamming-weight phasing, variant {variant}" + (", T-select" if tselect else "")
    _check_clean(prog)
    qc = _emit(prog, theta, tselect)
    return TermCircuit(circuit=qc, qubits=qubits, n_anc=qc.num_qubits - len(qubits), meta={"construction": construction, "tree": stats})


# ------------------------------------------------------------------------------------------------ spinnet
def _spinnet(Lx, theta, g2, m, regime, tselect, variant):
    from ..diag_check import patterns

    codec = get_codec("spinnet", Lx)
    lat = ks.model(Lx).lat
    n = codec.n_qubits
    qubits = list(range(n))
    pats = patterns("spinnet", Lx, qubits)
    prog = _Prog(n, pats)
    sites = []
    for x in range(lat.n_sites):
        s = 1.0 if lat.parity(x) == 0 else -1.0
        sites.append((s, [int(q) for q in codec.dedup.link_qubits(x)], int(codec.dedup.vertex_qubit(x))))
    e_coef = 3.0 * g2 / 8.0
    stats = {}

    def site_windows():
        for s, L, b in sites:
            if len(L) == 2:                                          # n = f + 2 b, f = l_a ^ l_b (b = 1 with f = 1 is no code word)
                st = prog.mark()
                prog.cx(L[0], L[1])
                prog.phase(L[1], m * s)
                prog.undo_from(st)
                prog.phase(b, 2.0 * m * s)
            else:                                                    # n = b + p, p = b ^ l_1 ^ l_2 ^ l_3
                st = prog.mark()
                prog.cx(L[0], L[2])
                prog.cx(L[1], L[2])
                prog.cx(b, L[2])
                prog.phase(L[2], m * s)
                prog.undo_from(st)
                prog.phase(b, m * s)

    if regime == "a":
        site_windows()
        for l in range(lat.n_links):
            prog.phase(l, e_coef)
        construction = "site windows (3-valent: n = b + p), phase per link" + (", T-select" if tselect else "")
    else:
        unit = abs(m)
        if variant == "links":
            site_windows()
            w = _unit_weights({l: e_coef for l in range(lat.n_links)}, unit)
            stats = _weighted_sum(prog, [(l, w[l]) for l in range(lat.n_links)], unit)
        else:
            st = prog.mark()
            coefs = {}
            for s, L, b in sites:
                a = prog.alloc()
                if len(L) == 2:
                    for q in L:
                        prog.cx(q, a)                                # a = f
                    coefs[a] = m * s
                    coefs[b] = 2.0 * m * s
                else:
                    for q in L + [b]:
                        prog.cx(q, a)                                # a = p
                    coefs[a] = m * s
                    coefs[b] = m * s
            for l in range(lat.n_links):
                coefs[l] = e_coef
            copies_end = prog.mark()
            w = _unit_weights(coefs, unit)
            stats = _weighted_sum(prog, sorted(w.items()), unit, use_ha=(variant != "tree-fa"))
            prog.undo_from(st, copies_end)
        construction = f"Hamming-weight phasing, variant {variant}" + (", T-select" if tselect else "")
    _check_clean(prog)
    qc = _emit(prog, theta, tselect)
    return TermCircuit(circuit=qc, qubits=qubits, n_anc=qc.num_qubits - n, meta={"construction": construction, "tree": stats})


# ------------------------------------------------------------------------------------------------ entry point
def build(encoding, Lx, theta, g2, m=None, regime="a", tselect=True, variant=None) -> TermCircuit:
    """exp(-i theta (m M + g^2/2 E)) for `encoding` in ("twelve", "spinnet") on the 2 x Lx ladder; see the module docstring for `regime`, `variant`,
    `tselect`.  meta: encoding, kind "diag", theta, g2, m, regime, variant, tselect, construction, tree (adder statistics of regime "b")."""
    if regime not in REGIMES:
        raise ValueError(f"unknown regime {regime!r}; use one of {REGIMES}")
    if regime == "a" and variant is not None:
        raise ValueError("regime 'a' has no variants")
    if regime == "b":
        variant = variant or "tree"
        if variant not in VARIANTS_B:
            raise ValueError(f"unknown variant {variant!r} of regime 'b'; use one of {VARIANTS_B}")
    m = ks._mass(g2, m)
    Lx, theta, g2, m = int(Lx), float(theta), float(g2), float(m)
    if encoding == "twelve":
        tc = _twelve(Lx, theta, g2, m, regime, bool(tselect), variant)
    elif encoding == "spinnet":
        tc = _spinnet(Lx, theta, g2, m, regime, bool(tselect), variant)
    else:
        raise ValueError(f"no compressed diagonal for encoding {encoding!r}; use 'twelve' or 'spinnet' (the LSH diagonal is the loop program lsh-diag)")
    tc.meta.update({"encoding": encoding, "kind": "diag", "index": 0, "theta": theta, "g2": g2, "m": m, "regime": regime, "variant": variant,
                    "tselect": bool(tselect)})
    return tc


__all__ = ["build", "emit_phase", "REGIMES", "VARIANTS_B"]
