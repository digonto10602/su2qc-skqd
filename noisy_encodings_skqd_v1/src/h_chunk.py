"""Workstream H, steps H5 and H6: the self-contained, qiskit-free CHUNK UNIT of the noisy VQE estimator.

Plan in force: notes/PLAN-H-vqe.md, sections 4 and 5, rows H5 and H6 of section 6 (owner decisions D1-D8 approved).
Owner decision D4: ideal measurement of the hop / plaquette sets, no readout error in the stratified estimator, so every
number produced from these chunks is OPTIMISTIC FOR VQE.

Why this module exists.  src/h_noisy.py builds the circuits with the qiskit / fenc / c2x4 builders (desktop only:
Perlmutter's env has qiskit 1.4.3).  This module splits the work the same way workstream C did for A's sampler:
  * export (desktop, `export_circuit`, lazily imports h_noisy): per (encoding, lattice, sector, variant, L) circuit the
    IR gate list (complex 2x2 'unitary' parameters stored as exact float64 re / im lists), the wires, the term blocks of
    the spin-network circuits, the sector keys (codewords of the sector, ancillas 0) and the sector blocks of H and of
    every commuting set, i.e. everything src/h_noisy.Circuit and h_noisy.Projector hold;
  * chunk (desktop and Perlmutter, `run_chunk`, numpy / scipy + the read-only engines a_engine.FastEngine,
    d_block.BlockEngine): `shots` faulty trajectories conditioned on >= 1 fault, per trajectory
        w_t = <psi_t|Pi|psi_t>,  e_t = <psi_t|Pi H Pi|psi_t>,  a_s = <v|H_s|v>,  b_s = ||H_s v||^2  (v = Pi psi_t),
    exactly the loop of h_noisy.run_faulty + h_noisy.Projector.measure (tests_h/test_h_chunk.py checks equality);
  * shot-based cross-check chunk (`run_shot_chunk`, check N6 of PLAN section 4): every shot one trajectory of the
    unconditioned model; the diagonal set is read from a sampled bit string with the device readout flips and decoded
    (valid sector codeword with ancillas 0 = accepted); every other set is sampled from Pi|psi_t> in the exact
    eigenbasis of the set (dense eigendecomposition, ideal rotation).

SEEDING RULE (deterministic, identical on every machine):
    seed_simulator = zlib.crc32(f"H|{cell}|{device}|{cid}|{tag}|{chunk}".encode()) % 2**31
    seed_readout   = seed_simulator + 1        (N6 shot chunks only: measurement sampling and readout flips)
  cell = "h_vqe_<encoding>_2x<Lx>", cid = "B<B>_<variant>_L<L>", tag = "" for production, "canary" for the canary,
  "n6" for the shot-based cross-check.  The generator is numpy.random.default_rng(seed).
Output tree: OUT/<cell>/<device>[/<tag>]/<cid>/cNNN.npz (+ .json), the layout of A's samples tree, so the Perlmutter
runner (scripts/h_run_chunks.py, run_chunks.py with this unit patched in) and the desktop queue (scripts/h_queue.py)
write the same files.  The .json is written first, the .npz last (both atomically): a chunk is done iff its .npz exists.
The .npz holds only deterministic arrays (no timings), so two runs of one chunk are bit-for-bit comparable.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"          # one thread per worker process

import gzip  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import platform  # noqa: E402
import resource  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import zlib  # noqa: E402

import numpy as np  # noqa: E402
import scipy.sparse as sp  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))           # noisy_encodings_skqd_v1/src
STUDY = os.path.dirname(HERE)                               # noisy_encodings_skqd_v1
ROOT = os.path.dirname(STUDY)                               # repo root
if HERE not in sys.path:
    sys.path.insert(0, HERE)

EXPORT_ROOT = os.path.join(STUDY, "results", "h", "export")
FORMAT = "noisy_encodings_skqd_v1 H VQE export v1"
LABEL = "OPTIMISTIC FOR VQE: ideal measurement of hop/plaquette sets (no basis-rotation circuits, no readout error)"

# Every source file whose code decides the numbers of a chunk (repo-relative).
CODE_FILES = [
    "noisy_encodings_skqd_v1/src/h_chunk.py",
    "noisy_encodings_skqd_v1/src/a_engine.py",
    "noisy_encodings_skqd_v1/src/a_common.py",
    "noisy_encodings_skqd_v1/src/d_block.py",
    "noisy_encodings_skqd_v1/src/d_push.py",
    "2x4_compression_using_ai_v1/noise/src/traj_sparse.py",
    "2x4_compression_using_ai_v1/noise/src/noise_models.py",
    "2x4_compression_using_ai_v1/noise/src/circuits.py",
    "src/skqd/sparse_sim.py",
]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: str) -> str:
    with open(p, "rb") as fh:
        return sha256_bytes(fh.read())


def code_hashes() -> dict:
    return {rel: sha256_file(os.path.join(ROOT, rel)) for rel in CODE_FILES if os.path.exists(os.path.join(ROOT, rel))}


def cell_name(enc, Lx) -> str:
    return f"h_vqe_{enc}_2x{int(Lx)}"


def cid_name(twoB, variant, L) -> str:
    return f"B{int(twoB) // 2}_{variant}_L{int(L)}"


def parse_cell(cell):
    p = cell.split("_")                       # h_vqe_<enc>_2x<Lx>
    if p[:2] != ["h", "vqe"] or len(p) != 4 or not p[3].startswith("2x"):
        raise ValueError(f"not an H cell name: {cell}")
    return p[2], int(p[3][2:])


def parse_cid(cid):
    b, var, l_ = cid.split("_")               # B<B>_<variant>_L<L>
    return 2 * int(b[1:]), var, int(l_[1:])


def chunk_seed(cell, device, cid, tag="", chunk=0) -> int:
    return zlib.crc32(f"H|{cell}|{device}|{cid}|{tag}|{int(chunk)}".encode()) % 2 ** 31


def chunk_file(out_root, cell, device, cid, chunk, tag=""):
    return os.path.join(out_root, cell, device + (f"/{tag}" if tag else ""), cid, f"c{int(chunk):03d}.npz")


def _imports():
    """The engines (read-only).  a_common puts noise/src and ROOT/src on sys.path."""
    import a_common  # noqa: F401
    import noise_models as nm
    from a_engine import FastEngine
    return nm, FastEngine


def peak_rss_mib() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


# ------------------------------------------------------------------------------------------------ IR encoding
def _enc_par(par):
    if par is None:
        return None
    if isinstance(par, np.ndarray):
        if par.dtype != np.complex128:
            raise TypeError(f"matrix parameter of dtype {par.dtype}")
        return {"shape": [int(x) for x in par.shape], "re": [float(x) for x in par.real.ravel()],
                "im": [float(x) for x in par.imag.ravel()]}
    if isinstance(par, (bool, np.bool_)):
        raise TypeError("boolean IR parameter")
    if isinstance(par, (float, int, np.floating, np.integer)):
        return float(par)
    raise TypeError(f"IR parameter of type {type(par).__name__} is not exportable")


def _dec_par(p):
    if isinstance(p, dict):
        m = np.empty(len(p["re"]), dtype=np.complex128)        # re / im set separately: signed zeros exact
        m.real = np.asarray(p["re"], dtype=np.float64)
        m.imag = np.asarray(p["im"], dtype=np.float64)
        return np.ascontiguousarray(m.reshape(p["shape"]))
    return p


def ir_equal(a, b) -> bool:
    """Exact equality of two IR lists (names, wires, parameters bit for bit)."""
    if len(a) != len(b):
        return False
    for (n1, q1, p1), (n2, q2, p2) in zip(a, b):
        if n1 != n2 or list(q1) != list(q2):
            return False
        if isinstance(p1, np.ndarray) or isinstance(p2, np.ndarray):
            if not (isinstance(p1, np.ndarray) and isinstance(p2, np.ndarray)):
                return False
            if p1.shape != p2.shape or p1.tobytes() != np.ascontiguousarray(p2, dtype=p1.dtype).tobytes():
                return False
        elif p1 is None or p2 is None:
            if p1 is not p2:
                return False
        elif float(p1) != float(p2) or np.signbit(float(p1)) != np.signbit(float(p2)):
            return False
    return True


# ------------------------------------------------------------------------------------------------ export (desktop)
def export_dir(cell, cid, root=EXPORT_ROOT):
    return os.path.join(root, cell, cid)


def _csr_arrays(prefix, M):
    M = sp.csr_matrix(M)
    M.sort_indices()
    return {f"{prefix}_data": np.ascontiguousarray(M.data, dtype=np.complex128),
            f"{prefix}_indices": np.ascontiguousarray(M.indices, dtype=np.int64),
            f"{prefix}_indptr": np.ascontiguousarray(M.indptr, dtype=np.int64),
            f"{prefix}_shape": np.asarray(M.shape, dtype=np.int64)}


def _csr_from(z, prefix):
    shp = tuple(int(x) for x in z[f"{prefix}_shape"])
    return sp.csr_matrix((z[f"{prefix}_data"], z[f"{prefix}_indices"], z[f"{prefix}_indptr"]), shape=shp)


def export_circuit(enc, Lx, twoB, variant, L, root=EXPORT_ROOT, engine=None):
    """Build the circuit with src/h_noisy.py (desktop: qiskit / fenc / c2x4 builders) at the H2 noiseless optimum
    (h_noisy.angles_for, no random angles) and write the export.  Returns the export.json record.  Idempotent: an
    existing export whose files match their recorded sha256 is returned unchanged."""
    cell, cid = cell_name(enc, Lx), cid_name(twoB, variant, L)
    d = export_dir(cell, cid, root)
    meta_p = os.path.join(d, "export.json")
    if os.path.exists(meta_p):
        with open(meta_p) as fh:
            rec = json.load(fh)
        if all(sha256_file(os.path.join(d, f)) == s for f, s in rec["files"].items()):
            return rec
        raise RuntimeError(f"{d}: export files differ from export.json (delete the folder to rebuild)")
    t0 = time.time()
    import h_noisy as HN
    import h_circuits as HC
    import a_chunk
    ch = HN.angles_for(int(Lx), int(twoB), variant, int(L))
    if ch is None:
        raise RuntimeError(f"no H2 noiseless optimum for {cell} {cid}")
    c = HN.Circuit(enc, int(Lx), int(twoB), variant, int(L), ch)
    P = HN.Projector(c)
    t_build = time.time() - t0
    eng = engine or ("block" if enc == "spinnet" else "fast")
    if eng == "block" and c.blocks is None:
        raise ValueError("block engine needs term blocks (spin network only)")
    os.makedirs(d, exist_ok=True)
    circ = {"format": FORMAT, "cell": cell, "cid": cid, "encoding": enc, "Lx": int(Lx), "twoB": int(twoB),
            "variant": variant, "mode": "tied", "L": int(L), "n_wires": c.n_wires, "n_data": c.n_data,
            "ir": [[str(n), [int(q) for q in qs], _enc_par(p)] for n, qs, p in c.ir],
            "blocks": None if c.blocks is None else [[int(s), int(e)] for s, e in c.blocks]}
    raw = json.dumps(circ, sort_keys=True, separators=(",", ":")).encode()
    blob = gzip.compress(raw, compresslevel=9, mtime=0)
    arrs = {"keys": np.ascontiguousarray(P.keys, dtype=np.int64)}
    arrs.update(_csr_arrays("H", P.H))
    for k, M in enumerate(P.Hs):
        arrs.update(_csr_arrays(f"S{k}", M))
    tmp = os.path.join(d, f"circuit.json.gz.tmp{os.getpid()}")
    with open(tmp, "wb") as fh:
        fh.write(blob)
    os.replace(tmp, os.path.join(d, "circuit.json.gz"))
    tmp = os.path.join(d, f"sector.tmp{os.getpid()}.npz")
    np.savez_compressed(tmp, **arrs)
    os.replace(tmp, os.path.join(d, "sector.npz"))
    # round trip: the decoded export must equal the in-memory circuit and projector exactly
    X = load_export(cell, cid, root, check=False)
    if not ir_equal(X["ir"], c.ir):
        raise AssertionError(f"{cell} {cid}: decoded IR differs from h_noisy.Circuit.ir")
    if not np.array_equal(X["keys"], P.keys):
        raise AssertionError("decoded keys differ")
    for A_, B_ in [(X["H"], P.H)] + list(zip(X["Hs"], P.Hs)):
        dd = abs(A_ - B_)
        if dd.nnz and dd.max() != 0:
            raise AssertionError("decoded sector matrix differs")
    rec = {"format": FORMAT, "cell": cell, "cid": cid, "encoding": enc, "lattice": f"2x{int(Lx)}", "twoB": int(twoB),
           "sector": f"B={int(twoB) // 2}", "variant": variant, "mode": "tied", "L": int(L),
           "engine": eng, "ck_every": int(a_chunk.CK_EVERY), "ck_mb": int(a_chunk.CK_MB),
           "n_wires": c.n_wires, "n_data": c.n_data, "dim": int(len(P.keys)),
           "sets": [lab for lab, _ in P.sets], "set_terms": [ns for _, ns in P.sets],
           "sum_sets_minus_H_max": P.sum_residual,
           "circuit": c.describe(), "E_ansatz": c.E_ansatz, "angles": ch,
           "E0": (None if ch.get("E_stored") is None else ch["E_stored"] - ch["E_minus_E0_stored"]),
           "ir_sha256_h_circuits": c.info["ir_sha256"], "n_gates": len(c.ir),
           "files": {"circuit.json.gz": sha256_bytes(blob), "sector.npz": sha256_file(os.path.join(d, "sector.npz"))},
           "bytes": {"circuit.json.gz": len(blob), "sector.npz": os.path.getsize(os.path.join(d, "sector.npz"))},
           "build_s": t_build, "export_wall_s": time.time() - t0, "peak_rss_MiB": peak_rss_mib(),
           "round_trip": "decoded IR, keys and every sector matrix identical to h_noisy.Circuit / Projector",
           "written_by": "src/h_chunk.export_circuit", "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    tmp = meta_p + f".tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(rec, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else
                  (o.tolist() if hasattr(o, "tolist") else str(o)))
    os.replace(tmp, meta_p)
    return rec


def load_export(cell, cid, root=EXPORT_ROOT, check=True):
    """The exported circuit and sector tables (sha256 of both files checked against export.json when check)."""
    d = export_dir(cell, cid, root)
    meta = None
    if check:
        with open(os.path.join(d, "export.json")) as fh:
            meta = json.load(fh)
    with open(os.path.join(d, "circuit.json.gz"), "rb") as fh:
        blob = fh.read()
    if check and sha256_bytes(blob) != meta["files"]["circuit.json.gz"]:
        raise RuntimeError(f"{d}/circuit.json.gz: sha256 differs from export.json")
    if check and sha256_file(os.path.join(d, "sector.npz")) != meta["files"]["sector.npz"]:
        raise RuntimeError(f"{d}/sector.npz: sha256 differs from export.json")
    obj = json.loads(gzip.decompress(blob))
    if obj.get("format") != FORMAT:
        raise RuntimeError(f"unknown export format {obj.get('format')!r}")
    ir = [(g[0], list(g[1]), _dec_par(g[2])) for g in obj["ir"]]
    with np.load(os.path.join(d, "sector.npz")) as z:
        keys = np.asarray(z["keys"], dtype=np.int64)
        H = _csr_from(z, "H")
        Hs = []
        k = 0
        while f"S{k}_data" in z.files:
            Hs.append(_csr_from(z, f"S{k}"))
            k += 1
    return {"meta": meta, "cell": obj["cell"], "cid": obj["cid"], "encoding": obj["encoding"], "Lx": obj["Lx"],
            "twoB": obj["twoB"], "variant": obj["variant"], "L": obj["L"], "n_wires": int(obj["n_wires"]),
            "n_data": int(obj["n_data"]), "ir": ir,
            "blocks": None if obj["blocks"] is None else [(int(s), int(e)) for s, e in obj["blocks"]],
            "keys": keys, "H": H, "Hs": Hs}


# ------------------------------------------------------------------------------------------------ projector
class ExportProjector:
    """Pi and the per-trajectory quantities; the arithmetic of h_noisy.Projector.measure, line for line."""

    def __init__(self, X):
        self.keys = X["keys"]
        self.order = np.argsort(self.keys)
        self.skeys = self.keys[self.order]
        self.H = X["H"]
        self.Hs = X["Hs"]

    def vector(self, idx, amp):
        v = np.zeros(len(self.keys), dtype=complex)
        if len(idx) == 0:
            return v
        if len(idx) > 1 and not np.all(idx[1:] > idx[:-1]):
            o = np.argsort(idx, kind="stable")
            idx, amp = idx[o], amp[o]
        pos = np.searchsorted(idx, self.skeys)
        pc = np.minimum(pos, len(idx) - 1)
        hit = (pos < len(idx)) & (idx[pc] == self.skeys)
        v[self.order[hit]] = amp[pc[hit]]
        return v

    def measure(self, idx, amp):
        v = self.vector(idx, amp)
        w = float(np.vdot(v, v).real)
        e = float(np.vdot(v, self.H @ v).real)
        a = np.empty(len(self.Hs))
        b = np.empty(len(self.Hs))
        for k, M in enumerate(self.Hs):
            u = M @ v
            a[k] = np.vdot(v, u).real
            b[k] = np.vdot(u, u).real
        return w, e, a, b


# ------------------------------------------------------------------------------------------------ engines
def make_engine(X, device):
    nm, FastEngine = _imports()
    meta = X["meta"]
    if meta["engine"] == "fast":
        return FastEngine(X["ir"], X["n_wires"], X["n_data"], device, checkpoint_every=int(meta["ck_every"]),
                          ck_budget_bytes=int(meta["ck_mb"]) * 2 ** 20)
    if meta["engine"] == "block":
        import d_block as DB
        return DB.BlockEngine(X["ir"], X["n_wires"], device, X["blocks"])
    raise ValueError(meta["engine"])


def _is_block(E):
    return type(E).__name__ == "BlockEngine"


def engine_P0(E) -> float:
    if _is_block(E):
        E._fault_tables()
    return float(E.P0)


def engine_clean(E):
    if _is_block(E):
        idx, amp = E.clean
        return idx, amp, float(E.clean_bound)
    E.clean.to_sparse()
    return E.clean.idx, E.clean.amp, float(E.clean_prune)


def trajectory(E, faults):
    """(idx, amp, prune bound, n faults); block engine without fault pushing (h_noisy module docstring)."""
    if _is_block(E):
        idx, amp, b, nf, _ = E.trajectory(faults, push=False)
        return idx, amp, b, nf
    return E.trajectory(faults)


def _write(out, arrays, meta):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    jp = out[:-4] + ".json"
    tmp = jp + f".tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(meta, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else
                  (o.tolist() if hasattr(o, "tolist") else str(o)))
    os.replace(tmp, jp)
    tmp = out[:-4] + f".tmp{os.getpid()}.npz"
    np.savez_compressed(tmp, **arrays)
    os.replace(tmp, out)


def _common_meta(X, device, cell, cid, chunk, start, shots, tag, seed):
    nm, _ = _imports()
    return {"cell": cell, "device": device, "cid": cid, "chunk": int(chunk), "start": int(start), "tag": tag,
            "shots_requested": int(shots), "encoding": X["encoding"], "lattice": f"2x{X['Lx']}", "twoB": X["twoB"],
            "variant": X["variant"], "L": X["L"], "engine": X["meta"]["engine"], "seed_simulator": int(seed),
            "seed_rule": 'zlib.crc32(f"H|{cell}|{device}|{cid}|{tag}|{chunk}".encode()) % 2**31',
            "noise_spec_file": os.path.relpath(nm.spec_path(device), ROOT),
            "noise_spec_sha256": nm.spec_sha256(device), "noise_placement": "IR level (traj_sparse.ir_events)",
            "export_files_sha256": X["meta"]["files"], "E_ansatz": X["meta"]["E_ansatz"], "label": LABEL,
            "host": platform.node(), "python": platform.python_version(), "numpy": np.__version__,
            "scipy": __import__("scipy").__version__, "code_sha256": code_hashes(),
            "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def run_chunk(cell, device, cid, chunk, start, shots, out_root, tag="", export_root=EXPORT_ROOT):
    """`shots` faulty trajectories (conditioned on >= 1 fault) of one exported circuit under one device model.
    Arrays (shot order): w, e, a [n, S], b [n, S], nf, support, bound.  Returns the meta dict, or None if the chunk
    file exists already."""
    out = chunk_file(out_root, cell, device, cid, chunk, tag)
    if os.path.exists(out):
        return None
    t0 = time.time()
    X = load_export(cell, cid, export_root)
    P = ExportProjector(X)
    E = make_engine(X, device)
    idx, amp, cbnd = engine_clean(E)
    clean = P.measure(idx, amp)
    P0 = engine_P0(E)
    t_init = time.time() - t0
    seed = chunk_seed(cell, device, cid, tag, chunk)
    rng = np.random.default_rng(seed)
    n, S = int(shots), len(P.Hs)
    w = np.empty(n)
    e = np.empty(n)
    a = np.empty((n, S))
    b = np.empty((n, S))
    nf = np.empty(n, dtype=np.int64)
    sup = np.empty(n, dtype=np.int64)
    bnd = np.empty(n)
    tt = np.empty(n)
    t1 = time.time()
    for s in range(n):
        ts_ = time.time()
        faults = E.sample_faults_given_one(rng)
        i_, a_, b_, k_ = trajectory(E, faults)
        w[s], e[s], a[s], b[s] = P.measure(i_, a_)
        nf[s], sup[s], bnd[s] = k_, len(i_), b_
        tt[s] = time.time() - ts_
    t_sim = time.time() - t1
    meta = _common_meta(X, device, cell, cid, chunk, start, shots, tag, seed)
    meta.update({"kind": "faulty trajectories conditioned on >= 1 fault (stratified estimator, PLAN section 4)",
                 "shots": n, "trajectories": n, "P0": P0, "n_events": int(len(E.ev_p)),
                 "clean": [float(clean[0]), float(clean[1]), [float(x) for x in clean[2]],
                           [float(x) for x in clean[3]]],
                 "clean_prune_bound": cbnd, "clean_support": int(len(idx)),
                 "clean_E": float(clean[1] / clean[0]), "clean_E_minus_E_ansatz": float(clean[1] / clean[0]
                                                                                         - X["meta"]["E_ansatz"]),
                 "prune_bound_max": float(bnd.max()) if n else 0.0, "sets": X["meta"]["sets"],
                 "seed_readout": None,
                 "timing_s": {"init": t_init, "simulate": t_sim, "per_shot": t_sim / max(n, 1),
                              "total": time.time() - t0, "per_trajectory": [float(x) for x in tt]},
                 "peak_rss_MiB": peak_rss_mib(),
                 # fields the Perlmutter runner's telemetry reads (perlmutter/run_chunks._work); H meaning given
                 "clean_state_fidelity": float(clean[0]),
                 "clean_state_max_abs_dpsi": abs(float(clean[1] / clean[0]) - X["meta"]["E_ansatz"]),
                 "runner_field_meaning": {"clean_state_fidelity": "clean weight on the valid sector states",
                                          "clean_state_max_abs_dpsi": "|E_clean - E_ansatz|",
                                          "fault_free_fraction": "0: every trajectory has >= 1 fault"},
                 "fault_free_fraction": 0.0})
    _write(out, {"w": w, "e": e, "a": a, "b": b, "nf": nf, "support": sup, "bound": bnd}, meta)
    return meta


# ------------------------------------------------------------------------------------------------ N6 shot chunks
class SetSampler:
    """Exact eigenbasis of every non-diagonal commuting set in the sector (dense eigh), and the diagonal set's
    diagonal.  Set 0 must be the diagonal group (h_noisy.commuting_sets puts it first)."""

    def __init__(self, X):
        if X["meta"]["sets"][0] != "diag":
            raise ValueError("set 0 is not the diagonal group")
        D = X["Hs"][0]
        off = D - sp.diags(D.diagonal())
        if off.nnz and abs(off).max() > 0:
            raise ValueError("the diagonal set is not diagonal in the sector basis")
        self.diag = np.asarray(D.diagonal().real, dtype=float)
        self.eig = [None]
        self.eig_residual = [0.0]
        for M in X["Hs"][1:]:
            A = M.toarray()
            herm = float(np.abs(A - A.conj().T).max())
            if herm > 1e-12:
                raise ValueError(f"set matrix not Hermitian ({herm})")
            lam, U = np.linalg.eigh(A)
            self.eig.append((lam, U))
            self.eig_residual.append(float(np.abs(A @ U - U * lam).max()))

    def probs(self, k, v):
        lam, U = self.eig[k]
        c = U.conj().T @ v
        return lam, np.abs(c) ** 2


def run_shot_chunk(cell, device, cid, chunk, start, shots, out_root, tag="n6", export_root=EXPORT_ROOT):
    """Check N6: `shots` shots of the unconditioned model, every shot one trajectory, set of shot j (global index
    start + j) = j mod n_sets.  Arrays: set (int64), faulty (bool), nf, kept (bool), value (float64; NaN if not kept),
    w (sector weight of Pi psi before measurement)."""
    out = chunk_file(out_root, cell, device, cid, chunk, tag)
    if os.path.exists(out):
        return None
    nm, _ = _imports()
    t0 = time.time()
    X = load_export(cell, cid, export_root)
    P = ExportProjector(X)
    SS = SetSampler(X)
    E = make_engine(X, device)
    cidx, camp, cbnd = engine_clean(E)
    P0 = engine_P0(E)
    nd = X["n_data"]
    p10, p01 = nm.readout_probs(device)
    kpos = {int(k): j for j, k in enumerate(P.keys)}
    nS = len(P.Hs)
    t_init = time.time() - t0
    seed = chunk_seed(cell, device, cid, tag, chunk)
    rng = np.random.default_rng(seed)               # fault flow
    rm = np.random.default_rng(seed + 1)            # measurement sampling and readout flips
    n = int(shots)
    setk = (int(start) + np.arange(n)) % nS
    faulty = np.zeros(n, dtype=bool)
    nf = np.zeros(n, dtype=np.int64)
    kept = np.zeros(n, dtype=bool)
    val = np.full(n, np.nan)
    wv = np.empty(n)
    t1 = time.time()
    prune = cbnd
    for j in range(n):
        if rng.random() < P0:
            idx, amp = cidx, camp
        else:
            faults = E.sample_faults_given_one(rng)
            idx, amp, bb, k_ = trajectory(E, faults)
            faulty[j], nf[j] = True, k_
            prune = max(prune, bb)
        k = int(setk[j])
        v = P.vector(idx, amp)
        wv[j] = float(np.vdot(v, v).real)
        if k == 0:
            pr = np.abs(amp) ** 2
            c = np.cumsum(pr)
            i = int(np.searchsorted(c, rm.random() * c[-1], side="right"))
            key = int(idx[min(i, len(idx) - 1)])
            dmask = (1 << nd) - 1
            dat = key & dmask
            bits = (dat >> np.arange(nd)) & 1
            u = rm.random(nd)
            flip = np.where(bits == 0, u < p10, u < p01)
            post = int(np.sum((bits ^ flip).astype(np.int64) << np.arange(nd))) | (key & ~dmask)
            jj = kpos.get(post)
            if jj is not None:
                kept[j], val[j] = True, SS.diag[jj]
        else:
            if rm.random() < wv[j]:
                lam, p = SS.probs(k, v)
                c = np.cumsum(p)
                i = int(np.searchsorted(c, rm.random() * c[-1], side="right"))
                kept[j], val[j] = True, float(lam[min(i, len(lam) - 1)])
    t_sim = time.time() - t1
    meta = _common_meta(X, device, cell, cid, chunk, start, shots, tag, seed)
    meta.update({"kind": "N6 shot-based cross-check: unconditioned shots, one trajectory each",
                 "shots": n, "P0": P0, "seed_readout": int(seed + 1), "readout_p10_p01": [p10, p01],
                 "n_sets": nS, "sets": X["meta"]["sets"], "set_rule": "set of shot j = (start + j) mod n_sets",
                 "diag_rule": "bit string from |psi|^2 over all wires, readout flips on the data bits, accepted iff "
                              "the string is a codeword of the sector with ancillas 0 (campaign decoder rule)",
                 "other_sets_rule": "kept with probability ||Pi psi||^2, then an eigenvalue of the set drawn with "
                                    "probability |<phi_lambda|Pi psi>|^2 / ||Pi psi||^2 (ideal rotation)",
                 "eig_residual_max": max(SS.eig_residual), "prune_bound_max": prune,
                 "fault_free_shots": int((~faulty).sum()),
                 "timing_s": {"init": t_init, "simulate": t_sim, "per_shot": t_sim / max(n, 1),
                              "total": time.time() - t0},
                 "peak_rss_MiB": peak_rss_mib()})
    _write(out, {"set": setk.astype(np.int64), "faulty": faulty, "nf": nf, "kept": kept, "value": val, "w": wv},
           meta)
    return meta


def array_hashes(npz_path):
    """sha256 of every array of a chunk file (the bit-for-bit comparison of perlmutter/run_chunks.array_hashes)."""
    with np.load(npz_path) as z:
        return {k: {"dtype": str(z[k].dtype), "len": int(z[k].shape[0]),
                    "sha256": hashlib.sha256(np.ascontiguousarray(z[k]).tobytes()).hexdigest()} for k in sorted(z.files)}
