"""HC10 / P6 -- tester's own independent check of the frozen hc_v1 circuits (plan section 4, row P6).

Independence (what is NOT reused from workstream HC / H):
  * simulator: qiskit-aer 0.17.2 AerSimulator(method='statevector', precision='double'), not skqd.sparse_sim;
  * IR -> qiskit converter: written here (`to_qiskit`), refuses anything but the gate names listed below;
  * target: written here (`Target`): sector blocks of the package's term groups (skqd Terms.groups, the package's own
    matrices) exponentiated with scipy.sparse.linalg.expm_multiply -- not the projector form of h_ansatz.Gate and not
    hc_evaluate / hc_verify_frozen;
  * layer orders, tied-angle labels, start states are re-derived here from PLAN-H-vqe.md section 2 and PLAN-HC section 2.
What IS reused (read only): the package model (skqd.exact.Model, skqd.krylov.dirac_sea / references, skqd codecs) and the
frozen circuit files / header (the object under test); fresh-angle circuits come from hc_circuits.frozen_ir with its
cache redirected to results/hc/tester/cache (manual 5.3: 'circuits from the proposer's builders, proposer's cache
bypassed').
"""
from __future__ import annotations

import gzip
import json
import os
import platform
import subprocess
import sys
import time

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.abspath(os.path.join(HERE, "..", "..", ".."))          # noisy_encodings_skqd_v1
ROOT = os.path.dirname(STUDY)
FROZEN = os.path.join(STUDY, "compress_h", "frozen", "hc_v1")
for p in (os.path.join(ROOT, "src"), os.path.join(ROOT, "five_encodings_skqd_v1", "src"), os.path.join(STUDY, "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

G2 = 4.0
M = 0.75                                    # m = 3 g^2 / 16, checked against skqd.exact.mass_default in Target.__init__


# ------------------------------------------------------------------------------------------------ provenance
def provenance(**extra):
    def sh(*a):
        return subprocess.check_output(a, text=True, cwd=ROOT).strip()
    d = {"git_commit": sh("git", "rev-parse", "--short", "HEAD"),
         "git_dirty_in_study_src_scripts": bool(sh("git", "status", "--porcelain", "--",
                                                   "noisy_encodings_skqd_v1/src", "noisy_encodings_skqd_v1/scripts",
                                                   "noisy_encodings_skqd_v1/compress_h/frozen")),
         "command": " ".join([sys.executable] + sys.argv),
         "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
         "machine": {"node": platform.node(), "python": platform.python_version(), "numpy": np.__version__,
                     "scipy": __import__("scipy").__version__,
                     "cpu_model": [l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo")
                                   if l.startswith("model name")][0]},
         "cores": sorted(os.sched_getaffinity(0)),
         "threads": {v: os.environ.get(v) for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}}
    try:
        import qiskit, qiskit_aer
        d["machine"].update({"qiskit": qiskit.__version__, "qiskit_aer": qiskit_aer.__version__})
    except ImportError:
        pass
    d.update(extra)
    return d


def dump(obj, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + f".tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else
                  (o.tolist() if hasattr(o, "tolist") else str(o)))
    os.replace(tmp, path)


# ------------------------------------------------------------------------------------------------ IR -> qiskit
ALLOWED = {"x", "h", "rx", "ry", "rz", "p", "cp", "cx", "cz", "rzz", "unitary", "gphase"}


def parse_ir(raw):
    """Frozen file content (list of [name, qubits, parameter]) -> list of (name, [q], parameter); 'unitary' parameters
    {'re','im'} -> complex 2x2 ndarray.  Refuses unknown names and any 'unitary' that is not on exactly one qubit."""
    out = []
    for name, qs, par in raw:
        if name not in ALLOWED:
            raise ValueError(f"gate {name!r} not in the converter's list {sorted(ALLOWED)}")
        if name == "unitary":
            if len(qs) != 1:
                raise ValueError("multi-qubit unitary refused")
            if isinstance(par, dict):
                par = np.asarray(par["re"], float) + 1j * np.asarray(par["im"], float)
            else:
                par = np.asarray(par, complex)
            dev = np.abs(par.conj().T @ par - np.eye(2)).max()
            if dev > 1e-12:
                raise ValueError(f"stored 1q unitary is {dev:.2e} away from unitary")
        out.append((name, [int(q) for q in qs], par))
    return out


def to_qiskit(ir, n, prefix=None):
    """IR gate list on n wires -> QuantumCircuit (qubit k = wire k; basis integer bit k = qubit k).  Conventions
    (skqd.circuits_ir docstring / sparse_sim): rx,ry,rz,rzz = exp(-i theta P/2); p = diag(1,e^{i theta});
    cp = diag(1,1,1,e^{i theta}); gphase adds to the circuit's global phase."""
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import UnitaryGate
    qc = QuantumCircuit(n)
    for name, qs, par in (prefix or []):
        _emit(qc, name, qs, par, UnitaryGate)
    for name, qs, par in ir:
        _emit(qc, name, qs, par, UnitaryGate)
    return qc


def _emit(qc, name, qs, par, UnitaryGate):
    if name == "x":
        qc.x(qs[0])
    elif name == "h":
        qc.h(qs[0])
    elif name == "rx":
        qc.rx(float(par), qs[0])
    elif name == "ry":
        qc.ry(float(par), qs[0])
    elif name == "rz":
        qc.rz(float(par), qs[0])
    elif name == "p":
        qc.p(float(par), qs[0])
    elif name == "cp":
        qc.cp(float(par), qs[0], qs[1])
    elif name == "cx":
        qc.cx(qs[0], qs[1])
    elif name == "cz":
        qc.cz(qs[0], qs[1])
    elif name == "rzz":
        qc.rzz(float(par), qs[0], qs[1])
    elif name == "unitary":
        qc.append(UnitaryGate(par, check_input=False), [qs[0]])
    elif name == "gphase":
        qc.global_phase += float(par)
    else:
        raise ValueError(name)


def run_aer(qc, threads, max_mem_mb=None):
    """Double-precision Aer statevector of qc from |0...0>; returns (psi, seconds)."""
    from qiskit_aer import AerSimulator
    qc = qc.copy()
    qc.save_statevector()
    opts = dict(method="statevector", precision="double", max_parallel_threads=int(threads),
                max_parallel_experiments=1, max_parallel_shots=1)
    if max_mem_mb:
        opts["max_memory_mb"] = int(max_mem_mb)
    sim = AerSimulator(**opts)
    t0 = time.time()
    res = sim.run(qc, shots=1).result()
    if not res.success:
        raise RuntimeError(f"Aer failed: {res.status}")
    sv = res.data(0)["statevector"]
    psi = np.asarray(sv.data if hasattr(sv, "data") else sv)
    return psi, time.time() - t0


# ------------------------------------------------------------------------------------------------ target
class Target:
    """Exact ansatz state in the sector basis, built from the package's term groups by expm_multiply."""

    def __init__(self, enc, Lx):
        from skqd.exact import Model, mass_default
        from skqd.krylov import references, dirac_sea
        assert abs(mass_default(G2) - M) < 1e-15, "mass_default differs from m = 0.75"
        self.enc, self.Lx = enc, int(Lx)
        self.Mo = Mo = Model(self.Lx)
        self.basis, self.lat = Mo.basis, Mo.lat
        self.groups = {k: sp.csr_matrix(v) for k, v in Mo.terms.groups(G2, M).items()}
        self.names = list(self.groups)
        self.hops = [n for n in self.names if n.startswith("hop")]
        self.plqs = [n for n in self.names if n.startswith("plaq")]
        assert self.hops == [f"hop{i}" for i in range(len(self.hops))]
        assert self.plqs == [f"plaq{i}" for i in range(len(self.plqs))]
        self.sec = {}
        for twoB in (0, 2):
            idx = np.asarray(Mo.basis.sector(twoB), dtype=int)
            blocks, leak = {}, 0.0
            for n, g in self.groups.items():
                rows = g[idx].tocsr()
                blk = rows[:, idx].tocsr().astype(complex)
                leak = max(leak, float(abs(rows).sum() - abs(blk).sum()))
                blocks[n] = blk
            self.sec[twoB] = {"idx": idx, "pos": {int(i): k for k, i in enumerate(idx)}, "blocks": blocks,
                              "leak_out_of_sector": leak, "refs": [int(r) for r in references(Mo.basis, twoB)]}
        self.vac = int(dirac_sea(Mo.basis))
        self.codes = self._codes()                                # integer codeword of every full-basis index

    def _codes(self):
        if self.enc == "dupflux":
            from skqd.reference_sim import CodewordEmbedding
            return np.asarray(CodewordEmbedding(self.Mo).ints, dtype=np.int64)
        if self.enc == "spinnet":
            from fenc.codecs import get_codec
            codec = get_codec("spinnet", self.Lx)
            self.n_data = int(codec.n_qubits)
            return np.array([int(codec.encode(k)[0][0]) for k in range(self.basis.dim)], dtype=np.int64)
        raise ValueError(self.enc)

    # -------- layers and starts (PLAN-H section 2 / h_ansatz layer orders, re-derived)
    def layer_names(self, variant):
        return {"HPD": self.hops + self.plqs + ["diag"], "HD": self.hops + ["diag"]}[variant]

    @staticmethod
    def label(layer, name):
        kind = "diag" if name == "diag" else ("hop" if name.startswith("hop") else "plaq")
        return f"L{layer}:{kind}"

    def start_vector(self, start, signs, a):
        s = self.sec[0 if start == "B0" else 2]
        v = np.zeros(len(s["idx"]), complex)
        if start == "B0":
            v[s["pos"][self.vac]] = 1.0
            return v
        r = s["refs"]
        if self.Lx == 3:
            assert r == [57, 29, 27], r
            u1, u2 = {57: 1.0, 27: signs[0]}, {29: np.sqrt(2.0)}
        else:
            assert r == [230, 118, 110, 103], r
            u1, u2 = {230: 1.0, 103: signs[0]}, {118: 1.0, 110: signs[1]}
        # |u1> = (|r1> + s|r2>)/sqrt2 ; |u> = |r_mid>  (2x3)  or (|r3> + s'|r4>)/sqrt2  (2x4)
        for ref, amp in u1.items():
            v[s["pos"][ref]] += np.cos(a) * amp / np.sqrt(2.0)
        for ref, amp in u2.items():
            v[s["pos"][ref]] += np.sin(a) * amp / np.sqrt(2.0)
        return v

    def apply_term(self, twoB, name, theta, psi):
        G = self.sec[twoB]["blocks"][name]
        if name == "diag":
            d = G.diagonal()
            assert abs(G - sp.diags(d)).max() == 0.0 and np.abs(d.imag).max() < 1e-13
            return np.exp(-1j * theta * d.real) * psi
        return spl.expm_multiply(-1j * float(theta) * G, psi)

    def ansatz_state(self, start, signs, variant, L, angles):
        """psi = U_layer(L) ... U_layer(1) |start(a)>, factors applied in layer order (first listed acts first)."""
        twoB = 0 if start == "B0" else 2
        psi = self.start_vector(start, signs, angles.get("a", 0.0))
        for l in range(1, L + 1):
            for n in self.layer_names(variant):
                psi = self.apply_term(twoB, n, angles[self.label(l, n)], psi)
        return psi

    def unit_state(self, twoB, variant, L, angles, psi):
        """Same layers applied to an arbitrary sector vector (U1: L = 1; U2: L = 2)."""
        for l in range(1, L + 1):
            for n in self.layer_names(variant):
                psi = self.apply_term(twoB, n, angles[self.label(l, n)], psi)
        return psi

    # -------- comparison with a register state
    def compare(self, psi_reg, twoB, target_sec, phase_ref=None):
        """Distance of the Aer register state to the embedded target after removing ONE global phase.
        Returns dict: phase, l2_distance (full register, leakage included), max_abs_codeword, L_nc, L_sec, norm.
        phase_ref: reuse this phase (several columns share one phase) instead of fitting it from this state."""
        codes_sec = self.codes[self.sec[twoB]["idx"]]
        v = psi_reg[codes_sec]
        ov = np.vdot(target_sec, v)
        phase = np.angle(ov) if phase_ref is None else phase_ref
        ph = np.exp(-1j * phase)
        d_cw = v * ph - target_sec
        # weights outside the sector's codewords, summed directly (never 1 - sum), in chunks
        L_sec = float(np.sum(np.abs(psi_reg[np.setdiff1d(self.codes, codes_sec)]) ** 2))
        tot = 0.0
        step = 1 << 22
        allc = np.sort(self.codes)
        for lo in range(0, len(psi_reg), step):
            blk = np.abs(psi_reg[lo:lo + step]) ** 2
            a, b = np.searchsorted(allc, [lo, lo + step])
            blk[allc[a:b] - lo] = 0.0
            tot += float(blk.sum())
        L_nc = tot
        l2 = float(np.sqrt(np.sum(np.abs(d_cw) ** 2) + L_nc + L_sec))
        return {"phase": float(phase), "l2_distance": l2, "max_abs_codeword": float(np.abs(d_cw).max()),
                "L_nc": L_nc, "L_sec": L_sec, "norm_reg": float(np.sqrt(np.sum(np.abs(v) ** 2) + L_nc + L_sec))}


# ------------------------------------------------------------------------------------------------ frozen files
def read_header(enc, Lx):
    return json.load(open(os.path.join(FROZEN, f"{enc}_2x{Lx}", "header.json")))


def read_ir_file(enc, Lx, relpath):
    with gzip.open(os.path.join(FROZEN, f"{enc}_2x{Lx}", relpath)) as fh:
        return parse_ir(json.load(fh))


# ------------------------------------------------------------------------------------------------ fresh circuits
def build_job(job):
    """Worker: frozen circuit at fresh angles through hc_circuits.frozen_ir (cache: HC_FROZEN_CACHE = tester cache)."""
    import hc_circuits as HCC
    ir, rec = HCC.frozen_ir(job["enc"], job["Lx"], job["uid"], job["signs"], job["angles"], use_cache=True)
    return {"key": job["key"], "n_gates": len(ir), "cached": rec["cached"], "cache_key": rec["cache_key"]}


def build_many(jobs, workers):
    from concurrent.futures import ProcessPoolExecutor
    out = {}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(build_job, jobs):
            out[r["key"]] = r
    return out


def load_fresh(job):
    import hc_circuits as HCC
    ir, rec = HCC.frozen_ir(job["enc"], job["Lx"], job["uid"], job["signs"], job["angles"], use_cache=True)
    return parse_ir(ir), rec


def fresh_angles(seed, labels):
    rng = np.random.default_rng(int(seed))
    return {k: float(rng.uniform(-np.pi, np.pi)) for k in labels}


def sign_tag(signs):
    return "".join("p" if s == 1 else "m" for s in signs) or "none"


# ------------------------------------------------------------------------------------------------ U1 columns
def two_state_prefix(ca, cb, alpha, beta_mag, chi, n):
    """Gates preparing  cos(phi)|ca> + e^{i chi} sin(phi)|cb>  (phi = alpha) from |0...0> on n wires."""
    assert ca != cb
    diff = ca ^ cb
    q = (diff & -diff).bit_length() - 1
    a, b = (ca, cb) if not (ca >> q) & 1 else (cb, ca)         # a has bit q = 0
    g = [("x", [k], None) for k in range(n) if (a >> k) & 1]
    # amplitude of |a> is cos(phi) when a == ca; swap roles otherwise
    phi = alpha if a == ca else np.pi / 2 - alpha
    ch = chi if a == ca else -chi                              # relative phase of |b> w.r.t. |a>
    g += [("ry", [q], 2 * phi), ("p", [q], ch)]
    g += [("cx", [q, k], None) for k in range(n) if k != q and ((diff >> k) & 1)]
    return g, (a, b, phi, ch)


def column_vector(T, twoB, ca, cb, info):
    a, b, phi, ch = info
    pos = {int(T.codes[i]): k for k, i in enumerate(T.sec[twoB]["idx"])}
    v = np.zeros(len(T.sec[twoB]["idx"]), complex)
    v[pos[a]] = np.cos(phi)
    v[pos[b]] = np.exp(1j * ch) * np.sin(phi)
    return v
