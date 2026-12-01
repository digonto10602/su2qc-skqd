"""Workstream A (noisy SKQD statistics) of noisy_encodings_skqd_v1: cells, circuits, decoders, exact targets.

A *cell* is one (encoding, variant, lattice) of notes/PLAN.md:
  dupflux_classA_2x3     families compressed_circuit_llm_2x3_classA (+ _k5)   (2x4_compression_using_ai_v1/families.py)
  dupflux_classA_v2_2x4  family   compressed_circuit_llm_2x4_classA_v2 (k 1..5 in one family)
  {spinnet,lsh,twelve}_m7_{2x3,2x4}   fenc m7: terms.build_prepare(ref) + terms.build_step(k dt, variant 'm7'),
                                      assembled as five_encodings_skqd_v1/scripts/m3_counts.assemble (same as
                                      scripts/p0_common.m7_circuit); k = 1..5 (k = 5 only for the CV3 control).
Circuit ids: "B{b}_ref{r}_k{k}" with r a package basis index (skqd.krylov.references, the same references for every
encoding).  Qubit q = bit q of the sampled integer (little-endian); the data qubits are 0..n_data-1, the m7 ancillas
are the wires above them (never measured).

Every circuit is cached (pickle of qiskit circuit + IR gate list + sizes) under results/campaign/cache/circuits/.
Everything outside noisy_encodings_skqd_v1/ is imported read-only.
"""
from __future__ import annotations

import functools
import hashlib
import json
import os
import pickle
import platform
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)                                     # noisy_encodings_skqd_v1
ROOT = os.path.dirname(STUDY)
FENC = os.path.join(ROOT, "five_encodings_skqd_v1")
C2X4 = os.path.join(ROOT, "2x4_compression_using_ai_v1")
NOISE = os.path.join(C2X4, "noise")
CAMPAIGN = os.path.join(STUDY, "results", "campaign")
PLAN_DIR = os.path.join(STUDY, "results", "plan")
SHOT_PLAN = os.path.join(PLAN_DIR, "shot_plan.json")
CIRC_CACHE = os.path.join(CAMPAIGN, "cache", "circuits")
G2 = 4.0
KMAX5 = 5

for _p in (os.path.join(ROOT, "src"), os.path.join(ROOT, "scripts"), os.path.join(NOISE, "src"), C2X4,
           os.path.join(FENC, "src"), os.path.join(FENC, "scripts"), os.path.join(STUDY, "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

CELLS = {
    "dupflux_classA_2x3": {"encoding": "dupflux", "variant": "classA", "lattice": "2x3", "Lx": 3,
                           "families": ["compressed_circuit_llm_2x3_classA", "compressed_circuit_llm_2x3_classA_k5"]},
    "dupflux_classA_v2_2x4": {"encoding": "dupflux", "variant": "classA_v2", "lattice": "2x4", "Lx": 4,
                              "families": ["compressed_circuit_llm_2x4_classA_v2"]},
}
for _e in ("spinnet", "lsh", "twelve"):
    for _L in (3, 4):
        CELLS[f"{_e}_m7_2x{_L}"] = {"encoding": _e, "variant": "m7", "lattice": f"2x{_L}", "Lx": _L}

DEVICES = ["quantinuum_h2_2", "quantinuum_helios_1", "ionq_forte", "ionq_tempo", "ibm_heron_r2_fez",
           "ibm_heron_r3_boston"]
VARIANT_DEVICES = ["ionq_forte_noidle", "ionq_tempo_noidle", "quantinuum_h2_2_nomem", "quantinuum_helios_1_nomem"]
KIND = {"quantinuum_h2_2": "quantinuum", "quantinuum_helios_1": "quantinuum", "ionq_forte": "ionq",
        "ionq_tempo": "ionq", "ibm_heron_r2_fez": "ibm", "ibm_heron_r3_boston": "ibm",
        "ionq_forte_noidle": "ionq", "ionq_tempo_noidle": "ionq", "quantinuum_h2_2_nomem": "quantinuum",
        "quantinuum_helios_1_nomem": "quantinuum"}


def tag(twoB, ref, k):
    return f"B{twoB // 2}_ref{int(ref)}_k{int(k)}"


def parse(cid):
    b, r, k = cid.split("_")
    return 2 * int(b[1:]), int(r[3:]), int(k[1:])


# ------------------------------------------------------------------------------------------------ provenance
def set_threads(n=1):
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[v] = str(n)


def git_commit():
    try:
        h = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], text=True).strip()
        st = subprocess.check_output(["git", "-C", ROOT, "status", "--porcelain", "--", os.path.relpath(STUDY, ROOT)],
                                     text=True)
        return {"commit": h, "study_folder_untracked_or_dirty": bool(st.strip())}
    except Exception as exc:                      # recorded, never swallowed silently
        return {"commit": f"unavailable: {exc}"}


def machine():
    d = {"node": platform.node(), "python": platform.python_version(), "executable": sys.executable}
    try:
        d["cpu_model"] = [l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")][0]
        d["affinity"] = sorted(os.sched_getaffinity(0))
    except Exception as exc:
        d["cpuinfo_error"] = str(exc)
    for mod in ("numpy", "scipy", "qiskit"):
        try:
            d[mod] = __import__(mod).__version__
        except Exception as exc:
            d[mod] = f"not importable: {type(exc).__name__}"
    d["threads"] = {v: os.environ.get(v) for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}
    return d


def provenance(**extra):
    p = {"git": git_commit(), "machine": machine(), "command": " ".join([sys.executable] + sys.argv),
         "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    p.update(extra)
    return p


def dump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f".tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else
                  (o.tolist() if hasattr(o, "tolist") else str(o)))
    os.replace(tmp, path)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------ circuits
@functools.lru_cache(maxsize=None)
def references(Lx: int, twoB: int):
    from skqd.exact import Model
    from skqd.krylov import references as refs
    return [int(r) for r in refs(_model(Lx).basis, twoB)]


@functools.lru_cache(maxsize=None)
def _model(Lx):
    from skqd.exact import Model
    return Model(int(Lx))


def circuit_ids(cell: str):
    c = CELLS[cell]
    if c["encoding"] == "dupflux":
        import circuits as NC      # noise/src/circuits.py
        out = []
        for fam in c["families"]:
            out += list(NC.genie_ir(fam).keys())
        return sorted(out, key=lambda s: (parse(s)[0], parse(s)[1], parse(s)[2]))
    out = []
    for tb in (0, 2):
        for r in references(c["Lx"], tb):
            for k in range(1, KMAX5 + 1):
                out.append(tag(tb, r, k))
    return out


def _cpath(cell, cid):
    return os.path.join(CIRC_CACHE, cell, cid + ".pkl")


def build_group(cell: str, twoB: int, k: int):
    """Build (or load) every circuit of (cell, sector, k) and cache it.  Returns {cid: record}."""
    c = CELLS[cell]
    ids = [x for x in circuit_ids(cell) if parse(x)[0] == twoB and parse(x)[2] == k]
    out = {}
    todo = []
    for cid in ids:
        p = _cpath(cell, cid)
        if os.path.exists(p):
            out[cid] = pickle.load(open(p, "rb"))
        else:
            todo.append(cid)
    if not todo:
        return out
    if c["encoding"] == "dupflux":
        import families as F
        for fam in c["families"]:
            ir = {cid: (g, md) for cid, g, md in F.get_family_ir(fam)}
            for cid, qc, md in F.get_family(fam):
                if cid not in todo:
                    continue
                g, mdi = ir[cid]
                rec = {"cell": cell, "cid": cid, "qc": qc, "ir": [tuple(x) for x in g], "n_wires": int(md["n_qubits"]),
                       "n_data": int(md["n_qubits"]), "builder": f"families.get_family('{fam}')",
                       "meta": {k_: md[k_] for k_ in ("twoB", "reference", "k", "theta", "n_2q", "depth_2q", "class")
                                if k_ in md}}
                _save(rec)
                out[cid] = rec
    else:
        import fenc  # noqa: F401
        from fenc import ks, terms
        from fenc.codecs import get_codec
        import m3_counts as m3
        import p0_common as P0
        Lx, enc = c["Lx"], c["encoding"]
        dt = ks.reference(Lx, G2, twoB)["dt"]
        st = terms.build_step(enc, Lx, k * dt, G2, variant="m7")
        codec = get_codec(enc, Lx)
        for cid in todo:
            _, ref, _ = parse(cid)
            prep = terms.build_prepare(enc, Lx, ref)
            qc = m3.assemble([prep] + st, codec.n_qubits)
            rec = {"cell": cell, "cid": cid, "qc": qc, "ir": P0.qiskit_to_ir(qc), "n_wires": int(qc.num_qubits),
                   "n_data": int(codec.n_qubits),
                   "builder": "fenc.terms.build_prepare + build_step(variant='m7') + m3_counts.assemble",
                   "meta": {"twoB": twoB, "reference": ref, "k": k, "theta": k * dt, "dt": dt}}
            _save(rec)
            out[cid] = rec
    return out


def _save(rec):
    p = _cpath(rec["cell"], rec["cid"])
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + f".tmp{os.getpid()}"
    with open(tmp, "wb") as fh:
        pickle.dump(rec, fh)
    os.replace(tmp, p)


def ir_inorder(qc):
    """IR gate list of a qiskit circuit, decomposed INSTRUCTION BY INSTRUCTION in the circuit's own order (each
    instruction translated alone with p0_common.qiskit_to_ir, i.e. qiskit transpile level 0 to the IR basis).

    Same operator as p0_common.qiskit_to_ir(qc) (both are topological orders of the same gate DAG with the same
    per-instruction decompositions); the difference is only the ORDER of gates on disjoint qubits.  qiskit's
    whole-circuit translation interleaves the H-T-CX decompositions of many independent rccx gates, which opens up to
    2^m superpositions at once in the sparse simulator (spinnet 2x4: peak support 1.9e6 strings); in circuit order
    the peak is about 2e4.  Speed-up (c) of workstream A; the clean state is checked against the exact target in
    every sample chunk."""
    import p0_common as P0
    from qiskit import QuantumCircuit
    out = []
    memo = {}
    if abs(float(qc.global_phase)) > 0:
        out.append(("gphase", [], float(qc.global_phase)))
    for ins in qc.data:
        op = ins.operation
        if op.name in ("barrier", "measure"):
            continue
        qs = [qc.find_bit(x).index for x in ins.qubits]
        try:
            key = (op.name, len(qs), tuple(float(x) for x in op.params))
        except (TypeError, ValueError):
            key = None
        sir = memo.get(key) if key is not None else None
        if sir is None:
            sub = QuantumCircuit(len(qs))
            sub.append(op, list(range(len(qs))))
            sir = P0.qiskit_to_ir(sub)
            if key is not None:
                memo[key] = sir
        for nm_, qq, par in sir:
            out.append((nm_, [qs[q] for q in qq], par))
    return out


def load_circuit(cell, cid):
    """Cached record; for the m7 cells the IR used by the trajectory engine is the in-order IR (ir_inorder): the
    record's 'ir' is replaced by it and the whole-circuit translation kept as 'ir_qiskit_order'."""
    p = _cpath(cell, cid)
    if not os.path.exists(p):
        tb, _, k = parse(cid)
        build_group(cell, tb, k)
    rec = pickle.load(open(p, "rb"))
    if CELLS[cell]["encoding"] != "dupflux" and rec.get("ir_order") != "inorder":
        rec["ir_qiskit_order"] = rec["ir"]
        rec["ir"] = ir_inorder(rec["qc"])
        rec["ir_order"] = "inorder"
        _save(rec)
    return rec


# ------------------------------------------------------------------------------------------------ targets / decoders
@functools.lru_cache(maxsize=None)
def _fenc_states(Lx, twoB):
    from fenc import ks
    refs, states = ks.coarse_states(Lx, G2, twoB, kmax=KMAX5)
    return {(int(r), int(k)): v for (r, k), v in states.items()}


def target_label_state(cell, twoB, ref, k):
    """Exact coarse state in the package's basis (complex vector of length dim): what the circuit prepares."""
    c = CELLS[cell]
    if c["encoding"] == "dupflux":
        import targets as T
        return T.target(c["Lx"], twoB, ref, k)
    return _fenc_states(c["Lx"], twoB)[(ref, k)]


def encoded_target(cell, twoB, ref, k):
    """{data-register integer: amplitude} of the exact target, encoded with the cell's codec."""
    c = CELLS[cell]
    psi = target_label_state(cell, twoB, ref, k)
    nz = np.nonzero(np.abs(psi) > 0)[0]
    if c["encoding"] == "dupflux":
        import targets as T
        ints = T.model(c["Lx"])["ints"]
        return {int(ints[i]): complex(psi[i]) for i in nz}
    from fenc.codecs import get_codec
    codec = get_codec(c["encoding"], c["Lx"])
    out = {}
    for b in nz:
        keys, amps = codec.encode(int(b))
        for kk, a in zip(np.atleast_1d(keys), np.atleast_1d(amps)):
            out[int(kk)] = out.get(int(kk), 0) + complex(psi[b] * a)
    return out


class Decoder:
    """Measured data-register integer -> package basis index of the sector (or -1 = rejected).  Unit codecs only
    (dupflux, spinnet, lsh): one label per accepted string."""

    def __init__(self, cell, twoB):
        c = CELLS[cell]
        self.cell, self.twoB, self.enc, self.Lx = cell, twoB, c["encoding"], c["Lx"]
        self._cache = {}
        if self.enc == "dupflux":
            import targets as T
            ints = T.model(self.Lx)["ints"]
            sec = np.asarray(_model(self.Lx).basis.sector(twoB))
            self._map = {int(ints[i]): int(i) for i in sec}
        elif self.enc in ("spinnet", "lsh"):
            from fenc.codecs import get_codec
            self.codec = get_codec(self.enc, self.Lx)
        else:
            raise ValueError("twelve is not a unit codec; not decoded here (infeasible cells)")

    def one(self, key):
        key = int(key)
        if self.enc == "dupflux":
            return self._map.get(key, -1)
        hit = self._cache.get(key)
        if hit is None:
            from fenc.codecs import Reject
            try:
                d = self.codec.decode(key, self.twoB)
                ind = list(d.indices)
                if len(ind) != 1:
                    raise AssertionError(f"unit codec decoded {key} to {len(ind)} labels")
                hit = int(ind[0])
            except Reject:
                hit = -1
            self._cache[key] = hit
        return hit

    def many(self, keys):
        keys = np.asarray(keys, dtype=np.int64)
        if len(keys) == 0:
            return np.zeros(0, dtype=np.int64)
        u, inv = np.unique(keys, return_inverse=True)
        lut = np.array([self.one(x) for x in u], dtype=np.int64)
        return lut[inv]
