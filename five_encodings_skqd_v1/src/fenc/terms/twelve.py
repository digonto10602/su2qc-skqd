"""Term circuits of the 12-qubit encoding (plan 002 section 4.3) -- step 3.2: diagonal term and reference preparation.

Diagonal (METHODS section 4): exp(-i theta (m M + g^2/2 E)) = p(-theta m s_x) on both mode qubits of every site x
(s_x = +1 / -1 for even / odd site parity, `lat.parity`) and p(-3 g^2 theta / 8) on every q_j (E = 3/4 per j = 1/2 link).
Preparation: X on q_j of every flux link and, per vertex, the real vertex tensor T (on the touched qubits: the m-bit of each
j = 1/2 end and the two mode qubits) by a chain of uniformly controlled Ry rotations (Gray code, `skqd.circuits_ir.ucr_gray`);
controls on which the angle table does not depend are dropped.  Hopping and plaquette: steps 3.3, 3.6.
"""
from __future__ import annotations

import functools
import types

import numpy as np

from .. import ks
from ..codecs import get_codec
from . import TermCircuit
from .ir_qiskit import to_qiskit


def _meta(kind, index, theta, g2, m, variant, construction):
    return {"encoding": "twelve", "kind": kind, "index": int(index), "theta": float(theta), "g2": float(g2), "m": float(m),
            "variant": variant, "construction": construction}


HOP_CONSTRUCTION = "structured"          # module default of the hopping core: "structured" (3.6b) or "block" (3.6a)
HOP_CONSTRUCTIONS = {"structured": "structured-singlet-frame", "block": "block-synthesis"}


def build_term(Lx, kind, index, theta, g2, m=None, variant="general", hop_construction=None):
    """Plan 002 section 4.3 builder; `hop_construction` (twelve-only keyword, default `HOP_CONSTRUCTION`) selects the local hopping
    core: "structured" (singlet frame + indicator-controlled pair rotations, `twelve_hop_structured`) or "block" (package block
    synthesis of the 80-code local problem).  `meta["construction"]` names the construction of every term."""
    if variant == "compressed" and kind == "plaq":
        from ..params import ARCHIVE

        return plaquette_archive(Lx, index, theta, g2, m, entry_id=ARCHIVE["twelve"], outer="none")
    if variant == "compressed" and kind in ("diag", "hop"):
        # variant "compressed" changes the plaquette only (plan 003 step 4.5): the general circuit, gate for gate
        tc = build_term(Lx, kind, index, theta, g2, m, "general", hop_construction)
        tc.meta["variant"] = "compressed"
        return tc
    if variant == "m7":
        # plaquette and diagonal as "compressed"; the hopping circuit of the loop program where it is cheaper (fenc.terms.m7)
        from . import m7

        cur = build_term(Lx, kind, index, theta, g2, m, "compressed", hop_construction)
        return m7.twelve_hop(Lx, index, theta, g2, m, cur) if kind == "hop" else m7._tag(cur)
    if variant != "general":
        raise ValueError(f"unknown twelve variant {variant!r}; use 'general', 'compressed' or 'm7'")
    m = ks._mass(g2, m)
    codec = get_codec("twelve", Lx)
    if kind == "diag":
        lat = codec.lat
        qubits, phases = [], []
        for s in range(codec.n_sites):
            sgn = 1.0 if lat.parity(s) == 0 else -1.0
            for i in range(2):
                qubits.append(codec.mode0 + 2 * s + i)
                phases.append(-float(theta) * m * sgn)
        for l in range(codec.n_links):
            qubits.append(3 * l + 2)
            phases.append(-3.0 * float(g2) * float(theta) / 8.0)
        from qiskit import QuantumCircuit

        qc = QuantumCircuit(len(qubits))
        for w, ph in enumerate(phases):
            qc.p(ph, w)
        return TermCircuit(circuit=qc, qubits=qubits, n_anc=0, meta=_meta(kind, index, theta, g2, m, variant, "phase"))
    if kind == "hop":
        return _hopping(codec, index, theta, g2, m, variant, hop_construction or HOP_CONSTRUCTION)
    if kind == "plaq":
        return _plaquette(codec, index, theta, g2, m, variant)
    raise ValueError(kind)


def _plaquette(codec, index, theta, g2, m, variant):
    """exp(-i theta H_plaq_P) = su2plaq.circuits.twelve.build_UB(beta), beta = theta / (2 g^2), inserted gate for gate.
    Vendored data wire 3k + i = qubit 3 l_k + i of link l_k, k = 0..3 for the links (b, r, t, l) of plaquette P (research 001
    section a); the 22 vendored ancillas follow.  The circuit is exact on all 625 four-link codes (outer-blind)."""
    from su2plaq.circuits import twelve as c12

    pl = codec.lat.plaquettes[int(index)]
    qubits = [3 * pl[k] + i for k in "brtl" for i in range(3)]
    qc = c12.build_UB(float(theta) / (2.0 * float(g2)))
    n_anc = qc.num_qubits - len(qubits)
    if n_anc < 0:
        raise AssertionError("vendored build_UB has fewer than 12 wires")
    return TermCircuit(circuit=qc, qubits=qubits, n_anc=n_anc,
                       meta=_meta("plaq", index, theta, g2, m, variant, "vendored-build_UB-general"))


# outer wires of the archive step programs read by r05-F2-005 (METHODS section 4): outer link k has q_j on wire n_data + 2k + 1;
# wires 13, 15 = q_j of the two outer links o0, o1 of corner c00; 21, 23 = o4, o5 of corner c11 (the program only uses their XOR).
GAUSS_READS = {"c00": (13, 15), "c11": (21, 23)}


def gauss_rewiring(codec, index):
    """Gauss-law rewiring of the outer reads (plan 003 section 3.1): (extra, wire_map).  At a corner vertex x the Gauss law gives
    j_a xor j_b = n_{x,0} xor n_{x,1} xor j_third (j_third = q_j of the link of x outside the plaquette, absent at a 2-valent
    corner).  `extra` = the codec qubits read, in order of first use; `wire_map[outer wire]` = the codec qubits whose XOR replaces
    that wire's bit: first wire of a corner -> the first mode qubit; second wire -> the second mode qubit and q_j of the third
    link (if any)."""
    lat = codec.lat
    pl = lat.plaquettes[int(index)]
    links = {pl[k] for k in "brtl"}
    extra, wire_map = [], {}
    for corner, (wa, wb) in GAUSS_READS.items():
        x = pl[corner]
        third = [3 * l + 2 for l, _ in lat.ends()[x] if l not in links]
        srcs = [[codec.mode0 + 2 * x], [codec.mode0 + 2 * x + 1] + third]
        for w, qs in zip((wa, wb), srcs):
            wire_map[w] = list(qs)
            for q in qs:
                if q not in extra:
                    extra.append(q)
    return extra, wire_map


def plaquette_archive(Lx, index, theta, g2, m=None, entry_id="r05-F4-005", outer="none"):
    """exp(-i theta H_plaq_P) from the su2qc-encoding archive program `entry_id`, built at (alpha, beta) = (0, theta / 2 g^2)
    (plan 003 section 3.1, METHODS section 4).  Data wires: the 12 link qubits 3 l + i of the links (b, r, t, l) of plaquette P
    (the program's data wires 0-11); the program's ancillas come last, in order.
    outer "none":  the 16 outer wires are removed; ValueError if the program has any instruction on one;
    outer "zero":  program unchanged, the outer wires are kept (after the 12 data wires) as ancilla wires in |0> (n_anc = 16 + 3);
    outer "gauss": valid only for programs that read the outer wires in the form the rewiring assumes: every instruction on an
                   outer wire is one of an ADJACENT pair cx(13, t), cx(15, t) or cx(21, t), cx(23, t) (either order, same
                   target t, t not an outer wire); each pair is replaced by cx's from the qubits of `gauss_rewiring` (parity of
                   the Gauss law); these qubits follow the 12 link qubits in tc.qubits.  ValueError if any outer-wire instruction
                   is not part of such a pair, and ValueError if the program has no outer read at all (an outer-blind entry such
                   as r05-F4-005: use outer="none"; no unused read qubits are appended)."""
    from qiskit import QuantumCircuit

    from . import archive

    if outer not in ("none", "zero", "gauss"):
        raise ValueError(f"unknown outer mode {outer!r}; use 'none', 'zero' or 'gauss'")
    m = ks._mass(g2, m)
    codec = get_codec("twelve", Lx)
    pl = codec.lat.plaquettes[int(index)]
    qubits = [3 * pl[k] + i for k in "brtl" for i in range(3)]
    e = archive.entry("twelve", entry_id)
    qc, nd, no = archive.program_circuit("twelve", entry_id, 0.0, float(theta) / (2.0 * float(g2)))
    if nd != len(qubits):
        raise AssertionError(f"archive program {entry_id} has {nd} data wires, the plaquette has {len(qubits)} link qubits")
    n_prog_anc = qc.num_qubits - nd - no
    is_outer = lambda i: nd <= i < nd + no
    if outer == "zero":
        out = qc
        extra = []
    else:
        extra, wire_map = gauss_rewiring(codec, index) if outer == "gauss" else ([], {})
        ne = len(extra)
        out = QuantumCircuit(nd + ne + n_prog_anc, global_phase=qc.global_phase)   # the program's phase is kept (audit 003 N4)
        new_anc = lambda i: i if i < nd else nd + ne + (i - nd - no)
        partner = {w: v for pair in GAUSS_READS.values() for w, v in (pair, pair[::-1])}
        data = list(qc.data)
        n_reads, pos = 0, 0
        while pos < len(data):
            inst = data[pos]
            idx = [qc.find_bit(q).index for q in inst.qubits]
            if not any(is_outer(i) for i in idx):
                out.append(inst.operation, [new_anc(i) for i in idx], [])
                pos += 1
                continue
            name = inst.operation.name
            if outer == "gauss" and name == "cx" and idx[0] in partner and not is_outer(idx[1]):
                # the rewiring replaces the XOR q_a ^ q_b of a pair of reads: the two cx must be adjacent instructions of the
                # program, onto the same target, on the two wires of one corner (GAUSS_READS); a lone read would need j_a alone
                nxt = data[pos + 1] if pos + 1 < len(data) else None
                nidx = [qc.find_bit(q).index for q in nxt.qubits] if nxt is not None else []
                if nxt is not None and nxt.operation.name == "cx" and nidx == [partner[idx[0]], idx[1]]:
                    for w in (idx[0], nidx[0]):
                        for q in wire_map[w]:
                            out.cx(nd + extra.index(q), new_anc(idx[1]))
                    n_reads += 1
                    pos += 2
                    continue
            raise ValueError(f"archive program {entry_id} has a {name!r} instruction on outer wires "
                             f"{[i for i in idx if is_outer(i)]}" + ("; use outer='zero' or 'gauss'" if outer == "none" else
                                                                      " that the Gauss-law rewiring does not cover (it needs "
                                                                      "adjacent cx pairs onto one target from wires 13/15 or 21/23)"))
        if outer == "gauss" and n_reads == 0:
            raise ValueError(f"archive program {entry_id} reads no outer wire: outer='gauss' has nothing to rewire "
                             "(use outer='none')")
    meta = _meta("plaq", index, theta, g2, m, "compressed", f"archive-{entry_id}-outer-{outer}")
    meta.update({"archive_id": entry_id, "program_sha256": e["program_sha256"], "outer": outer})
    return TermCircuit(circuit=out, qubits=qubits + extra, n_anc=out.num_qubits - nd - len(extra), meta=meta)


# ------------------------------------------------------------------------------------------------ hopping
@functools.lru_cache(maxsize=None)
def _hop_local_gates(eta: complex, theta: float):
    """IR gates (wires 0..6) of exp(-i theta K) for the local hopping generator K of one link, exact on the 80 valid local
    codes (4 Fock states of x x 4 of y x 5 link codes) by the package's block synthesis `skqd.circuits_ir.structured_term_gates`
    (no `unitary` instruction).  Wires: 0, 1 = modes (x, 0), (x, 1); 2, 3 = modes (y, 0), (y, 1); 4, 5, 6 = link qubits
    (q_m', q_m, q_j).  K = -eta/2 sum_ab psi^dag_{x,a} P_x U~_ab psi_{y,b} + h.c., spectrum {0, +-1/2, +-1}."""
    import scipy.sparse as sp
    from skqd.circuits_ir import structured_term_gates
    from skqd.fermions import PARITY, PSI
    from su2plaq.encodings.twelve import TwelveQubit
    from su2plaq.su2.algebra import PAULO_ORDER, paulo_U

    code3 = [int(TwelveQubit.LINK_CODE[nm]) for nm in PAULO_ORDER]
    U = paulo_U()
    fock_bits = lambda c: (c >> 1) | ((c & 1) << 1)        # Fock index c = 2 n_0 + n_1 -> bit 0 = n_0, bit 1 = n_1
    states = [fock_bits(cx) | (fock_bits(cy) << 2) | (code3[p] << 4) for cx in range(4) for cy in range(4) for p in range(5)]
    T = np.zeros((80, 80), dtype=complex)
    for a in range(2):
        for b in range(2):
            T += np.kron(np.kron(PSI[a].conj().T @ PARITY, PSI[b]), U[a][b])     # index (c_x, c_y, link code), code fastest
    K = -0.5 * complex(eta) * T
    K = K + K.conj().T
    cw = np.array([[(st >> q) & 1 for q in range(7)] for st in states], dtype=np.int8)
    fake_model = types.SimpleNamespace(basis=types.SimpleNamespace(dim=80))
    fake_codec = types.SimpleNamespace(n_qubits=7, all_codewords=lambda: cw)
    return structured_term_gates(fake_model, sp.csr_matrix(K), list(range(7)), float(theta), codec=fake_codec)


def _hopping(codec, index, theta, g2, m, variant, construction="structured"):
    """exp(-i theta P_between K_l) = C exp(-i theta K_l) C with C = prod_q CZ(q, x_0) CZ(q, x_1) over the mode qubits q of
    the sites strictly between x and y in Jordan-Wigner order ((-1)^{n_x} K (-1)^{n_x} = -K, METHODS section 4).  Wires: the 7
    local qubits, the between-site qubits, then the ancillas of the core (clean in and out)."""
    from qiskit import QuantumCircuit

    if construction not in HOP_CONSTRUCTIONS:
        raise ValueError(f"unknown hopping construction {construction!r}; use one of {sorted(HOP_CONSTRUCTIONS)}")
    x, y, _ = codec.lat.links[int(index)]
    eta = complex(codec.lat.eta(int(index)))
    local = [codec.mode0 + 2 * x, codec.mode0 + 2 * x + 1, codec.mode0 + 2 * y, codec.mode0 + 2 * y + 1,
             3 * int(index), 3 * int(index) + 1, 3 * int(index) + 2]
    between = [codec.mode0 + 2 * z + i for z in range(x + 1, y) for i in range(2)]
    qubits = local + between
    nb = len(between)
    if construction == "structured":
        from .twelve_hop_structured import hop_core

        core = hop_core(eta, float(theta))
    else:
        core = to_qiskit(_hop_local_gates(eta, float(theta)), 7)
    n_anc = core.num_qubits - 7
    qc = QuantumCircuit(7 + nb + n_anc)
    for bq in range(7, 7 + nb):
        qc.cz(bq, 0)
        qc.cz(bq, 1)
    qc.compose(core, qubits=list(range(7)) + list(range(7 + nb, 7 + nb + n_anc)), inplace=True)
    for bq in range(7, 7 + nb):
        qc.cz(bq, 0)
        qc.cz(bq, 1)
    meta = _meta("hop", index, theta, g2, m, variant, HOP_CONSTRUCTIONS[construction])
    return TermCircuit(circuit=qc, qubits=qubits, n_anc=n_anc, meta=meta)


# ------------------------------------------------------------------------------------------------ preparation
def _prune(table: np.ndarray, k: int):
    """table[c] (NaN = unconstrained) over k controls; drop every control the valid entries do not depend on.
    Returns (table', kept control positions)."""
    keep = list(range(k))
    t = table.copy()
    changed = True
    while changed and keep:
        changed = False
        for pos in range(len(keep)):
            n = len(keep)
            bit = 1 << pos
            new = np.full(1 << (n - 1), np.nan)
            ok = True
            for c in range(1 << n):
                if c & bit:
                    continue
                a, b = t[c], t[c | bit]
                if not np.isnan(a) and not np.isnan(b) and abs(a - b) > 1e-12:
                    ok = False
                    break
                lo = c & (bit - 1)
                hi = c >> (pos + 1)
                new[lo | (hi << pos)] = b if np.isnan(a) else a
            if ok:
                t, keep, changed = new, keep[:pos] + keep[pos + 1:], True
                break
    return t, keep


def _vertex_prep_gates(local_amp: np.ndarray, m: int):
    """IR gates (wires 0..m-1 = local bits 0..m-1) mapping |0> to sum_loc local_amp[loc] |loc> (real amplitudes, unit norm)."""
    from skqd.circuits_ir import ucr_gray

    gates = []
    A = local_amp.reshape([2] * m)                       # axis a = local bit (m - 1 - a)
    for i in range(m - 1, -1, -1):                       # target bit i, controlled by bits above it
        nc = m - 1 - i
        table = np.full(1 << nc, np.nan)
        for c in range(1 << nc):                         # c = sum_j b_{i+1+j} 2^j
            idx = [slice(None)] * m
            for j in range(nc):
                idx[m - 1 - (i + 1 + j)] = (c >> j) & 1
            sub = A[tuple(idx)]                          # axes of bits i..0
            s0, s1 = sub[0], sub[1]                      # bit i = 0 / 1 (axis 0 is bit i)
            if i == 0:
                a, b = float(s0), float(s1)
                if abs(a) < 1e-15 and abs(b) < 1e-15:
                    continue
                table[c] = 2.0 * np.arctan2(b, a)
            else:
                n0, n1 = float(np.linalg.norm(s0)), float(np.linalg.norm(s1))
                if n0 < 1e-15 and n1 < 1e-15:
                    continue
                table[c] = 2.0 * np.arctan2(n1, n0)
        t, keep = _prune(table, nc)
        t = np.where(np.isnan(t), 0.0, t)
        if np.all(np.abs(t) < 1e-14):
            continue
        controls = [i + 1 + j for j in keep]
        gates += ucr_gray(list(t), controls, i, axis="y")
    return gates


def build_prepare(Lx, basis_index):
    codec = get_codec("twelve", Lx)
    label = codec.basis.labels[int(basis_index)]
    j2 = label[0]
    qubits, gates = [], []
    for l in range(codec.n_links):
        if j2[l]:
            gates.append(("x", [len(qubits)], None))
            qubits.append(3 * l + 2)
    for s in range(codec.n_sites):
        loc = codec._builder.local_label(label, s)
        keys, amps = codec._vertex_vector(s, loc)
        vq = [(3 * l + 1 if role == "out" else 3 * l) for (l, role), f in zip(codec.ends[s], loc[0]) if f]
        vq += [codec.mode0 + 2 * s, codec.mode0 + 2 * s + 1]
        local = np.zeros(1 << len(vq))
        for key, a in zip(keys.tolist(), amps.tolist()):
            li = sum(((key >> q) & 1) << i for i, q in enumerate(vq))
            local[li] += a
        if abs(np.linalg.norm(local) - 1.0) > 1e-12:
            raise AssertionError("vertex tensor is not normalised")
        base = len(qubits)
        for g, qs, par in _vertex_prep_gates(local, len(vq)):
            gates.append((g, [base + q for q in qs], par))
        qubits += vq
    qc = to_qiskit(gates, len(qubits))
    return TermCircuit(circuit=qc, qubits=qubits, n_anc=0,
                       meta={"encoding": "twelve", "kind": "prepare", "basis_index": int(basis_index),
                             "construction": "X on q_j; per vertex a chain of uniformly controlled Ry (Gray code)"})


def build_step(Lx, theta, g2, m=None, variant="general"):
    """Coarse step = the term circuits in the order of `fenc.ks.group_names` (diag, hop_*, plaq_*), first group first."""
    from . import _plain_step

    tcs = _plain_step("twelve", Lx, theta, g2, m, variant)
    for tc in tcs:
        tc.meta["step_construction"] = "terms in group order, no frame change"
    return tcs
