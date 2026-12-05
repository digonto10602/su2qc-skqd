"""Workstream H, step H3: encoded circuits of the Hamiltonian variational ansatz (HVA).

Plan in force: notes/PLAN-H-vqe.md, sections 1, 2, 4 and the H3 row of section 6 (owner decisions D1-D8 as recommended).

Encodings (PLAN section 1):
  dupflux  -- the package's duplicated-flux codec (skqd.codec), class A (operator-exact) term circuits of the frozen
              compressed families compressed_circuit_llm_2x3_classA (2x3) and compressed_circuit_llm_2x4_classA_v2 (2x4).
              The per-term builder is the family's OWN archive builder, read from the frozen header's `spec`
              ("arch:<label>:operator:<peephole>"): for every hop / plaquette the archive's best operator-class proposal
              (2x4_compression_using_ai_v1/src/c2x4/proposals.PROPOSALS[label]["fn"]) is called at the free angle; the
              diagonal group is the package's CircuitFactory.diag_gates; the assembled circuit is finished with the
              family's own peephole pass (c2x4.family.finish, "pp2"), which merges rotations and cancels CX pairs
              structurally and never removes a gate because of an angle value.
  spinnet  -- the spin-network encoding (fenc.codecs spinnet = skqd.codec_dedup.DedupCodec), variant "m7"
              (five_encodings_skqd_v1: fenc.terms.build_term(..., variant="m7")), assembled with
              m3_counts.assemble on a DEEP COPY of the term (assemble changes its input in place,
              reports/011-lsh-cache-mismatch.md) and translated instruction by instruction with a_common.ir_inorder.

Everything outside noisy_encodings_skqd_v1/ is imported read-only.  The c2x4 code caches built circuits and MILP
tables on disk inside its own study folder; here (i) the builders are called without their caching wrappers, (ii) the
c2x4 cache directory is redirected to a private temporary directory, and (iii) the MILP table reader is replaced by one
that READS the study's existing theta-free table cache and only on a miss solves and writes into the private directory.
Hits and misses are counted (`c2x4_cache_report`).

Register: IR qubit k = bit k of the basis integer (little-endian, skqd.reference_sim).  dupflux: n_wires = n_data =
codec qubits (the class A circuits use no extra wire).  spinnet: wires 0..n_data-1 = codec register, wires
n_data..n_wires-1 = shared ancillas (|0> before and after every term).  Valid states of sector B = the codewords of
the sector's basis states with every ancilla 0.

Ansatz layer orders and parameter maps are those of src/h_ansatz.py (HPD / HD / PKG, tied / perterm); this module only
turns an h_ansatz.Ansatz and an angle vector into an IR gate list.

Start states (PLAN section 2): B=0 and single-reference = X gates on the codeword; B=1 fixed-symmetry start
cos(a) u1 + sin(a) u = a real superposition of 3 (2x3) or 4 (2x4) codewords, prepared by `sparse_prep_ir`: the
gate STRUCTURE (which CX, which controls) is a function of the codeword bit strings only; only the ry angles depend on
the amplitudes, so one circuit skeleton serves every angle a and every sign pattern of the same reference set.
"""
from __future__ import annotations

import atexit
import copy
import hashlib
import itertools
import json
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)                                     # noisy_encodings_skqd_v1
ROOT = os.path.dirname(STUDY)
C2X4 = os.path.join(ROOT, "2x4_compression_using_ai_v1")
FENC = os.path.join(ROOT, "five_encodings_skqd_v1")
for _p in (os.path.join(ROOT, "src"), HERE, os.path.join(STUDY, "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import h_ansatz as HA                                              # noqa: E402

DUPFLUX_FAMILY = {3: "compressed_circuit_llm_2x3_classA", 4: "compressed_circuit_llm_2x4_classA_v2"}
ENCODINGS = ("dupflux", "spinnet")
TWO_Q_NAMES = ("cx", "cz", "cp", "rzz", "swap", "ecr")


# ------------------------------------------------------------------------------------------------ IR utilities
def n2q(ir) -> int:
    """Number of two-qubit gates of an IR list.  A gate on more than two qubits is refused (it has no 2q count)."""
    c = 0
    for nm, qs, _ in ir:
        if len(qs) > 2:
            raise ValueError(f"IR gate {nm} on {len(qs)} qubits: not a costed two-qubit circuit")
        if len(qs) == 2:
            c += 1
    return c


def gate_hist(ir) -> dict:
    h = {}
    for nm, _, _ in ir:
        h[nm] = h.get(nm, 0) + 1
    return dict(sorted(h.items()))


def touched(ir) -> list:
    return sorted({int(q) for _, qs, _ in ir for q in qs})


def skeleton_sha256(ir) -> str:
    """sha256 of the gate names and qubits (angles left out): equal skeletons = same circuit structure."""
    s = json.dumps([[nm, [int(q) for q in qs]] for nm, qs, _ in ir], separators=(",", ":"))
    return hashlib.sha256(s.encode()).hexdigest()


def ir_sha256(ir) -> str:
    def par(p):
        if p is None:
            return None
        a = np.asarray(p)
        if a.ndim == 0:
            return float(np.real(a))
        return [[float(np.real(v)), float(np.imag(v))] for v in a.ravel()]
    s = json.dumps([[nm, [int(q) for q in qs], par(p)] for nm, qs, p in ir], separators=(",", ":"))
    return hashlib.sha256(s.encode()).hexdigest()


def simulate(ir, n_wires, init_int=0):
    """Exact sparse statevector (skqd.sparse_sim, no truncation) of an IR list from |init_int>: (idx, amp)."""
    from skqd.sparse_sim import SparseState, apply_ir
    st = SparseState(int(n_wires), init_int=int(init_int))
    apply_ir(st, ir)
    st.to_sparse()
    return st.idx.copy(), st.amp.copy()


def simulate_pruned(ir, n_wires, tau, every=32, init_int=0):
    """Sparse statevector with the campaign's certified pruning (2x4_compression_using_ai_v1/noise/src/traj_sparse):
    every `every` gates the amplitudes with |a| < tau are removed and the removed norm is added up.  With v the
    returned and u the exact state, ||v - u||_2 <= bound (triangle inequality over the pruning events; every gate is
    unitary).  Returns (idx, amp, bound, max_support, n_events)."""
    from skqd.sparse_sim import SparseState, apply_ir
    st = SparseState(int(n_wires), init_int=int(init_int))
    bound, maxsup, events = 0.0, 1, 0
    for k in range(0, len(ir), int(every)):
        apply_ir(st, ir[k:k + int(every)])
        st.to_sparse()
        maxsup = max(maxsup, int(st.idx.size), int(st.max_support))
        small = np.abs(st.amp) < tau
        if small.any():
            bound += float(np.sqrt(np.sum(np.abs(st.amp[small]) ** 2)))
            st.idx, st.amp = st.idx[~small], st.amp[~small]
            events += 1
    return st.idx.copy(), st.amp.copy(), bound, maxsup, events


def amplitudes_on(idx, amp, keys):
    """Amplitudes of the sparse state (idx sorted) on the integers `keys` (0 where absent)."""
    keys = np.asarray(keys, dtype=np.int64)
    pos = np.searchsorted(idx, keys)
    pos_c = np.minimum(pos, max(len(idx) - 1, 0))
    hit = (pos < len(idx)) & (idx[pos_c] == keys) if len(idx) else np.zeros(len(keys), bool)
    out = np.zeros(len(keys), dtype=complex)
    out[hit] = amp[pos_c[hit]]
    return out


def sparse_diff(idx_a, amp_a, idx_b, amp_b) -> float:
    """max_x |a_x - b_x| over the union of the two supports (int64 keys, any order)."""
    u = np.union1d(idx_a, idx_b)
    va = np.zeros(len(u), complex)
    vb = np.zeros(len(u), complex)
    va[np.searchsorted(u, idx_a)] += amp_a
    vb[np.searchsorted(u, idx_b)] += amp_b
    return float(np.max(np.abs(va - vb))) if len(u) else 0.0


# ------------------------------------------------------------------------------------------------ c2x4 (dupflux) plumbing
_C2X4 = {}


def _remove_if_empty(d):
    """Remove the private c2x4 cache directory at exit if nothing was written into it (the usual case)."""
    if os.path.isdir(d) and not any(fs for _, _, fs in os.walk(d)):
        for dp, dn, _ in sorted(os.walk(d), key=lambda t: -len(t[0])):
            os.rmdir(dp)


def _c2x4():
    """Import c2x4 read-only and redirect every disk write of it (see module docstring)."""
    if _C2X4:
        return _C2X4
    for p in (C2X4, os.path.join(C2X4, "src")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import families as F
    from c2x4 import certify, env, family, problem, proposals
    orig_cache = env.CACHE
    private = tempfile.mkdtemp(prefix="h_c2x4_cache_")
    atexit.register(_remove_if_empty, private)
    env.CACHE = problem.CACHE = family.CACHE = private
    stats = {"milp_hits_study_cache": 0, "milp_misses_solved_privately": 0}
    orig_fn = certify.cached_min_walsh_support

    def reader(m, fidx, fval, time_limit=60.0, M_theta=certify.M_THETA):
        fidx = np.asarray(fidx, dtype=np.int64)
        fval = np.asarray(fval, dtype=np.float64)
        key = hashlib.sha256(np.int64(m).tobytes() + fidx.tobytes() + fval.tobytes() +
                             np.float64(time_limit).tobytes() + np.float64(M_theta).tobytes()).hexdigest()
        p = os.path.join(orig_cache, "milp", key + ".json")
        if os.path.exists(p):
            stats["milp_hits_study_cache"] += 1
            with open(p) as fh:
                r = json.load(fh)
            r["a"] = None if r["a"] is None else np.array(r["a"])
            return r
        stats["milp_misses_solved_privately"] += 1
        return orig_fn(m, fidx, fval, time_limit, M_theta)

    certify.cached_min_walsh_support = reader
    _C2X4.update({"F": F, "env": env, "problem": problem, "family": family, "proposals": proposals,
                  "certify": certify, "orig_cache": orig_cache, "private_cache": private, "stats": stats})
    return _C2X4


def c2x4_cache_report() -> dict:
    if not _C2X4:
        return {"imported": False}
    priv = _C2X4["private_cache"]
    files = []
    for dp, _, fs in os.walk(priv):
        files += [os.path.relpath(os.path.join(dp, f), priv) for f in fs]
    return {"imported": True, "study_cache_read_only": _C2X4["orig_cache"], "private_cache": priv,
            "private_cache_files": sorted(files), **_C2X4["stats"]}


# ------------------------------------------------------------------------------------------------ builders
class DupfluxBuilder:
    encoding = "dupflux"

    def __init__(self, Lx: int):
        c = _c2x4()
        self.Lx = int(Lx)
        self.family_name = DUPFLUX_FAMILY[self.Lx]
        self.header = c["F"].family_header(self.family_name)
        spec = self.header["spec"].split(":")
        if spec[0] != "arch" or spec[2] != "operator":
            raise ValueError(f"{self.family_name}: spec {self.header['spec']!r} is not an operator-class archive family")
        self.archive_label, self.peephole = spec[1], (spec[3] if len(spec) > 3 else False)
        with open(c["env"].archive_path(self.archive_label)) as fh:
            arch = json.load(fh)
        self.P = c["problem"].get_problem(self.Lx)
        if abs(self.P.g2 - HA.G2) > 0 or abs(self.P.m - HA.M) > 0:
            raise ValueError("c2x4 Problem (g2, m) differs from h_ansatz (G2, M)")
        self.best = {nm: arch["operator"][nm]["best"]["label"] for nm in self.P.names[1:]}
        self.n_data = int(self.P.n)
        self.n_wires = self.n_data
        self.codes = np.asarray(self.P.ints, dtype=np.int64)
        self._check_model()

    def _check_model(self):
        """The c2x4 Problem and h_ansatz must describe the same basis and the same term matrices."""
        from skqd.reference_sim import CodewordEmbedding
        Mo = HA.model(self.Lx)
        ints = CodewordEmbedding(Mo).ints
        if not np.array_equal(np.asarray(ints, np.int64), self.codes):
            raise ValueError("dupflux codewords of c2x4.Problem differ from CodewordEmbedding(h_ansatz model)")
        g = Mo.terms.groups(HA.G2, HA.M)
        if list(g) != list(self.P.names):
            raise ValueError(f"term names differ: {list(g)} vs {self.P.names}")
        for nm, mat in zip(self.P.names, self.P.mats):
            d = abs(mat - g[nm]).max() if mat.nnz else 0.0
            if d > 0:
                raise ValueError(f"term {nm}: c2x4 matrix differs from h_ansatz's by {d}")

    def describe(self) -> dict:
        return {"encoding": "dupflux", "class": "A", "lattice": f"2x{self.Lx}", "family": self.family_name,
                "family_spec": self.header["spec"], "archive_label": self.archive_label, "finish": self.peephole,
                "proposal_per_term": self.best, "diag_builder": "skqd.circuits_ir.CircuitFactory.diag_gates (package)",
                "n_data": self.n_data, "n_wires": self.n_wires,
                "frozen_family_n_2q_per_coarse_step": self.header.get("n_2q")}

    def term_ir(self, name: str, theta: float) -> list:
        theta = float(theta)
        if name == "diag":
            return [tuple(g) for g in self.P.factory.diag_gates(theta)]
        fn = _c2x4()["proposals"].PROPOSALS[self.best[name]]["fn"]
        return [tuple(g) for g in fn(self.P, name, theta, None, None)]

    def term_info(self, name, theta) -> dict:
        return {"builder": "diag_gates" if name == "diag" else f"proposal {self.best[name]}"}

    def finish(self, ir: list) -> list:
        """The family's own finishing pass (c2x4.family.finish with peephole = the spec's, 'pp2')."""
        if not self.peephole:
            return list(ir)
        return [tuple(g) for g in _c2x4()["family"].finish({"peephole": self.peephole}, [tuple(g) for g in ir])]


class SpinnetBuilder:
    encoding = "spinnet"

    def __init__(self, Lx: int):
        import p0_common as P0
        P0.add_paths()
        import fenc  # noqa: F401
        from fenc import terms
        from fenc.codecs import get_codec
        import a_common
        import m3_counts
        self.Lx = int(Lx)
        self._terms, self._a_common, self._m3 = terms, a_common, m3_counts
        self.codec = get_codec("spinnet", self.Lx)
        self.n_data = int(self.codec.n_qubits)
        Mo = HA.model(self.Lx)
        if len(self.codec.basis.labels) != Mo.basis.dim:
            raise ValueError("spinnet codec basis differs from h_ansatz model")
        self.codes = np.array([int(self.codec.encode(k)[0][0]) for k in range(Mo.basis.dim)], dtype=np.int64)
        self.names = list(Mo.terms.groups(HA.G2, HA.M))
        seq = [("diag" if k == "diag" else f"{k}{i}") for k, i in terms.term_sequence(self.Lx)]
        if seq != self.names:
            raise ValueError(f"fenc term sequence {seq} differs from the package groups {self.names}")
        # shared ancilla wires: the largest n_anc of any term (structure checked at every build, see term_ir)
        self.n_anc = max(self._tc(nm, 0.1).n_anc for nm in self.names)
        self.n_wires = self.n_data + self.n_anc
        self._meta = {}

    @staticmethod
    def _kind_index(name):
        if name == "diag":
            return "diag", 0
        if name.startswith("hop"):
            return "hop", int(name[3:])
        return "plaq", int(name[4:])

    def _tc(self, name, theta):
        kind, idx = self._kind_index(name)
        return self._terms.build_term("spinnet", self.Lx, kind, idx, float(theta), HA.G2, HA.M, variant="m7")

    def describe(self) -> dict:
        return {"encoding": "spinnet", "variant": "m7", "lattice": f"2x{self.Lx}",
                "builder": "fenc.terms.build_term(..., variant='m7') + m3_counts.assemble (deep copy) + a_common.ir_inorder",
                "n_data": self.n_data, "n_ancilla": self.n_anc, "n_wires": self.n_wires}

    def term_ir(self, name: str, theta: float) -> list:
        tc = copy.deepcopy(self._tc(name, theta))
        if tc.n_anc > self.n_anc:
            raise ValueError(f"{name} at theta={theta}: {tc.n_anc} ancillas > the {self.n_anc} shared wires")
        md = tc.meta
        self._meta[(name, float(theta))] = {
            "m7_entry": (md.get("m7") or {}).get("entry"), "m7_adopted": (md.get("m7_detail") or {}).get("adopted"),
            "m7_fallback": md.get("m7_fallback") is not None, "n_anc": int(tc.n_anc)}
        qc = self._m3.assemble([tc], self.n_data)                   # tc is a private deep copy
        return [tuple(g) for g in self._a_common.ir_inorder(qc)]

    def term_info(self, name, theta) -> dict:
        return dict(self._meta.get((name, float(theta)), {}))

    def finish(self, ir: list) -> list:
        """m7 circuits are the assembled term circuits, no whole-circuit pass (as the SKQD m7 circuits)."""
        return list(ir)


_BUILDERS = {}


def get_builder(encoding: str, Lx: int):
    key = (encoding, int(Lx))
    if key not in _BUILDERS:
        if encoding == "dupflux":
            _BUILDERS[key] = DupfluxBuilder(Lx)
        elif encoding == "spinnet":
            _BUILDERS[key] = SpinnetBuilder(Lx)
        else:
            raise ValueError(f"encoding {encoding!r} not in {ENCODINGS}")
    return _BUILDERS[key]


# ------------------------------------------------------------------------------------------------ start states
def x_prep_ir(code: int) -> list:
    return [("x", [q], None) for q in range(int(code).bit_length()) if (int(code) >> q) & 1]


def _cry(ctrls, t, phi):
    """ry(phi) on t controlled on ctrls = [(qubit, value)], 0, 1 or 2 controls, exact.
    1 control: ry(phi/2) cx ry(-phi/2) cx (X ry(b) X = ry(-b)).  2 controls: V = ry(phi/2),
    cV(c2) CX(c1,c2) cV^dag(c2) CX(c1,c2) cV(c1) (Barenco et al. 1995, lemma 6.1; ry rotations commute)."""
    flips = [("x", [q], None) for q, v in ctrls if v == 0]
    if len(ctrls) == 0:
        body = [("ry", [t], phi)]
    elif len(ctrls) == 1:
        c = ctrls[0][0]
        body = [("ry", [t], phi / 2), ("cx", [c, t], None), ("ry", [t], -phi / 2), ("cx", [c, t], None)]
    elif len(ctrls) == 2:
        c1, c2 = ctrls[0][0], ctrls[1][0]
        body = (_cry([(c2, 1)], t, phi / 2) + [("cx", [c1, c2], None)] + _cry([(c2, 1)], t, -phi / 2) +
                [("cx", [c1, c2], None)] + _cry([(c1, 1)], t, phi / 2))
    else:
        raise ValueError(f"{len(ctrls)} controls: not needed for <= 4 components")
    return flips + body + flips


def _bits(x):
    return {q for q in range(int(x).bit_length()) if (int(x) >> q) & 1}


def _min_controls(x0, others, d, n_bits):
    """Smallest set of (qubit, value of x0) that separates x0 (and x0 ^ 2^d) from every string in `others`;
    qubit d is never a control.  Deterministic: size first, then lexicographic qubits."""
    cand = [q for q in range(n_bits) if q != d]
    for k in range(0, 3):
        for C in itertools.combinations(cand, k):
            if all(any(((z >> q) & 1) != ((x0 >> q) & 1) for q in C) for z in others):
                return [(q, (x0 >> q) & 1) for q in C]
    raise ValueError("no separating control set with <= 2 qubits")


def sparse_prep_ir(keys, amps, n_bits):
    """IR preparing sum_k amps[k] |keys[k]> (real amplitudes, unit norm) from |0...0>, exactly.

    Construction (reverse reduction): repeatedly pick two strings x0, x1, make them differ in one qubit d by CX(d -> q)
    for the other differing qubits, merge them with a ry on d controlled by a minimal set of qubits that separates them
    from the remaining strings (amplitude (b0, b1) -> (sqrt(b0^2+b1^2), 0), angle 2 atan2(b1, b0)), until one string
    is left; X gates take it to |0>.  The preparation is the inverse of that list.  Every structural choice (pairs,
    d, CX, controls) depends on the strings only; amplitudes set the ry angles only.  Returns (ir, info)."""
    keys = [int(k) for k in keys]
    amps = [float(a) for a in amps]
    if len(set(keys)) != len(keys):
        raise ValueError("repeated basis string")
    if abs(sum(a * a for a in amps) - 1.0) > 1e-12:
        raise ValueError("amplitudes are not normalised")
    comp = list(zip(keys, amps))
    red = []                                                    # the reduction circuit, in application order
    structure = []
    while len(comp) > 1:
        best = None
        for (i, (xa, _)), (j, (xb, _)) in itertools.combinations(enumerate(comp), 2):
            diff = sorted(_bits(xa ^ xb))
            for d in diff:
                for lo, hi in ((i, j), (j, i)):
                    x_lo = comp[lo][0]
                    if (x_lo >> d) & 1:
                        continue                                # lo = the string with bit d = 0
                    # CX(d -> q) for q in diff \ {d}: strings with bit d set get q flipped
                    def tr(z, d=d, diff=diff):
                        if (z >> d) & 1:
                            for q in diff:
                                if q != d:
                                    z ^= (1 << q)
                        return z
                    x0 = tr(x_lo)
                    others = [tr(z) for k, (z, _) in enumerate(comp) if k not in (i, j)]
                    ctrls = _min_controls(x0, others, d, n_bits)
                    cost = (len(diff) - 1) + {0: 0, 1: 2, 2: 8}[len(ctrls)]
                    key = (cost, len(ctrls), i, j, d, lo)
                    if best is None or key < best[0]:
                        best = (key, lo, hi, d, diff, ctrls)
        _, lo, hi, d, diff, ctrls = best
        for q in diff:
            if q != d:
                red.append(("cx", [d, q], None))
        new = []
        for z, a in comp:
            if (z >> d) & 1:
                for q in diff:
                    if q != d:
                        z ^= (1 << q)
            new.append((z, a))
        x0, b0 = new[lo]
        x1, b1 = new[hi]
        if x1 != x0 | (1 << d):
            raise AssertionError("reduction step: strings do not differ in qubit d only")
        phi = 2.0 * np.arctan2(b1, b0)
        red += _cry(ctrls, d, -phi)
        rho = float(np.hypot(b0, b1))
        comp = [c for k, c in enumerate(new) if k not in (lo, hi)] + [(x0, rho)]
        structure.append({"merge": [int(x0), int(x1)], "qubit": int(d), "cx": len(diff) - 1,
                          "controls": [[int(q), int(v)] for q, v in ctrls]})
    last, a_last = comp[0]
    if len(keys) == 1:                                          # sign of a single component: always one (free) gphase,
        red.append(("gphase", [], np.pi if a_last < 0 else 0.0))   # so the skeleton does not depend on the sign
    elif a_last < 0:
        raise AssertionError("merged amplitude is negative")
    inv = []
    for nm, qs, p in reversed(red):
        if nm in ("x", "cx"):
            inv.append((nm, list(qs), None))
        elif nm == "ry":
            inv.append(("ry", list(qs), -p))
        elif nm == "gphase":
            inv.append(("gphase", [], -p))
        else:
            raise AssertionError(nm)
    ir = x_prep_ir(last) + inv
    return ir, {"n_components": len(keys), "final_string": int(last), "steps": structure,
                "skeleton_sha256": skeleton_sha256(ir), "n_2q": n2q(ir)}


def start_ir(builder, sec, start, extra):
    """IR (on builder.n_data) of an h_ansatz start of sector `sec`: StartBasis -> X gates on the codeword; StartSym ->
    sparse_prep_ir over the codewords of every reference of its orbits (structure fixed by the reference set,
    amplitudes from start.vec(extra))."""
    if isinstance(start, HA.StartBasis):
        return x_prep_ir(builder.codes[start.r]), {"kind": "basis", "reference": int(start.r)}
    if isinstance(start, HA.StartSym):
        refs = [int(r) for orb in start.orbits for r in orb]
        vec, _ = start.vec(np.asarray(extra, float), sec.dim)
        sup = np.flatnonzero(np.abs(start.u1) + np.abs(start.u2))
        if sorted(sup.tolist()) != sorted(sec.pos[r] for r in refs):
            raise ValueError("start vectors are not supported exactly on the orbit references")
        if np.abs(vec.imag).max() > 0:
            raise ValueError("start amplitudes are not real")
        amps = [float(vec[sec.pos[r]].real) for r in refs]
        ir, info = sparse_prep_ir([builder.codes[r] for r in refs], amps, builder.n_data)
        info.update({"kind": "fixed_symmetry", "references": refs, "amplitudes": amps})
        return ir, info
    raise TypeError(type(start))


def ansatz_ir(builder, ans, x, finish=True):
    """IR of start + L layers for an h_ansatz.Ansatz `ans` at the parameter vector x.  Gate k of ans.gates gets the
    angle x[:n_angles][pm][k]; the gate lists are never pruned by angle value.  Returns (ir, info)."""
    x = np.asarray(x, dtype=float)
    th = x[:ans.n_angles][ans.pm]
    ir, sinfo = start_ir(builder, ans.sec, ans.start, x[ans.n_angles:])
    n_start_2q = n2q(ir)
    per_layer = []
    ng = len(ans.layer_names)
    for li in range(ans.L):
        lay = []
        for k in range(li * ng, (li + 1) * ng):
            lay += builder.term_ir(ans.gates[k].name, th[k])
        per_layer.append(n2q(lay))
        ir += lay
    raw_2q = n2q(ir)
    if finish:
        ir = builder.finish(ir)
    return ir, {"start": sinfo, "start_n_2q": n_start_2q, "layer_n_2q_raw": per_layer, "total_n_2q_raw": raw_2q,
                "finished": bool(finish), "total_n_2q": n2q(ir), "n_gates": len(ir), "gate_hist": gate_hist(ir),
                "skeleton_sha256": skeleton_sha256(ir), "ir_sha256": ir_sha256(ir)}


# ------------------------------------------------------------------------------------------------ projections
def sector_projection(builder, sec, idx, amp):
    """(sector-basis amplitudes, weight on the valid states of the sector) of a sparse register state."""
    keys = builder.codes[sec.idx]
    v = amplitudes_on(idx, amp, keys)
    return v, float(np.sum(np.abs(v) ** 2))
