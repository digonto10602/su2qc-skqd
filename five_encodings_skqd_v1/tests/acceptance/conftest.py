"""Shared fixtures and INDEPENDENT reference helpers of the locked acceptance tests (plans prompts/002 and prompts/003).

Paths: the study code `src/fenc` (this folder), the package `../src/skqd` (read-only) and the vendored su2qc-encoding
at commit 0eb4b72 (`vendor/su2qc-encoding-0eb4b72/src/su2plaq`, read-only).  Nothing here depends on the working
directory.  `FENC_SRC` (environment) replaces `src/` by another folder; it exists only so that the planner could run
these tests against its prototype -- testers and the milestone gate MUST run with it unset (the header line printed by
`pytest_report_header` shows which folder is used).

Conventions fixed here (they restate docs/METHODS.md, they do not define anything new):
  * qubit k = bit k of the basis integer (little-endian), as skqd.reference_sim;
  * a sparse multi-column state is the triple (keys int64, cols int64, amps complex128);
  * a term circuit object has `.circuit` (qiskit QuantumCircuit), `.qubits` (the global data qubits carried by wires
    0..len(qubits)-1) and ancilla wires after them, which start and must end in |0>.
The circuit simulator used by the tests is the vendored batched sparse simulator `su2plaq.evaluate.sparse_sim.run_batch`
(exact up to its certified pruning bound, which is added to every error below).
"""
from __future__ import annotations

import functools
import importlib
import json
import os
import pathlib
import sys

import numpy as np
import pytest

STUDY = pathlib.Path(__file__).resolve().parents[2]
REPO = STUDY.parent
VENDOR = STUDY / "vendor" / "su2qc-encoding-0eb4b72"
FENC_SRC = pathlib.Path(os.environ["FENC_SRC"]).resolve() if os.environ.get("FENC_SRC") else STUDY / "src"
for _p in (VENDOR / "src", REPO / "src", FENC_SRC):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

SEED = 20261116
LATTICES = (2, 3, 4)
ENCODINGS = ("twelve", "spinnet", "lsh")
# (g^2, m): the package's parameter line m = 3 g^2 / 16 (skqd.exact.mass_default), the only one with stored references
POINTS = ((4.0, 0.75), (2.0, 0.375))
N_QUBITS = {"twelve": {2: 20, 3: 33, 4: 46}, "spinnet": {2: 8, 3: 13, 4: 18}, "lsh": {2: 12, 3: 24, 4: 36}}
TOL_EXACT = 1e-10      # exact-angle circuits and exact references (justification: plan 002 section 7)


def pytest_report_header(config):
    return [f"fenc source: {FENC_SRC}" + ("   (FENC_SRC override -- NOT a valid gate run)" if os.environ.get("FENC_SRC") else ""),
            f"skqd source: {REPO / 'src'}", f"su2plaq (vendored) source: {VENDOR / 'src'}"]


def fenc(module: str):
    """Import `fenc.<module>` at call time, so that collection never fails on a missing or stubbed module."""
    return importlib.import_module("fenc." + module if module else "fenc")


# ------------------------------------------------------------------------------------------------ package objects
@functools.lru_cache(maxsize=None)
def skqd_model(Lx: int):
    from skqd.exact import Model
    return Model(Lx)


@functools.lru_cache(maxsize=None)
def stored_references() -> dict:
    with open(REPO / "data" / "references.json") as fh:
        return json.load(fh)


@functools.lru_cache(maxsize=None)
def exact_reference(Lx: int, g2: float, twoB: int):
    """skqd.exact.SectorReference at the mass of POINTS (dense for dim <= 4000, Lanczos above)."""
    return skqd_model(Lx).reference(g2, twoB, m=dict(POINTS)[g2])


def term_operator(Lx: int, kind: str, index: int, g2: float, m: float):
    """H_gamma of krylov.term_groups as a sparse matrix in the label basis: the generator of exp(-i theta H_gamma)."""
    M = skqd_model(Lx)
    if kind == "diag":
        return (m * M.terms.mass + 0.5 * g2 * M.terms.electric).tocsc()
    if kind == "hop":
        return M.terms.hop[index].tocsc()
    if kind == "plaq":
        return (-M.terms.plaq[index] / (2.0 * g2)).tocsc()
    raise ValueError(kind)


def term_list(Lx: int):
    M = skqd_model(Lx)
    return [("diag", 0)] + [("hop", l) for l in range(M.lat.n_links)] + [("plaq", p) for p in range(len(M.lat.plaquettes))]


# ------------------------------------------------------------------------------------------------ sparse states
def coalesce(keys, cols, amps):
    """Sum amplitudes of equal (col, key); returns sorted arrays."""
    keys = np.asarray(keys, dtype=np.int64); cols = np.asarray(cols, dtype=np.int64); amps = np.asarray(amps, dtype=np.complex128)
    if len(keys) == 0:
        return keys, cols, amps
    order = np.lexsort((keys, cols))
    keys, cols, amps = keys[order], cols[order], amps[order]
    new = np.ones(len(keys), dtype=bool)
    new[1:] = (keys[1:] != keys[:-1]) | (cols[1:] != cols[:-1])
    start = np.nonzero(new)[0]
    return keys[start], cols[start], np.add.reduceat(amps, start)


def encode_columns(codec, indices):
    """Encoded physical basis states `indices` as one sparse multi-column state (column c = state indices[c])."""
    K, C, A = [], [], []
    for c, k in enumerate(indices):
        keys, amps = codec.encode(int(k))
        keys = np.asarray(keys, dtype=np.int64)
        K.append(keys); C.append(np.full(len(keys), c, dtype=np.int64)); A.append(np.asarray(amps, dtype=np.complex128))
    return coalesce(np.concatenate(K), np.concatenate(C), np.concatenate(A))


def encode_superpositions(codec, V):
    """Columns of the dense or sparse matrix V (label basis) as encoded states: column c = sum_b V[b, c] |enc(b)>."""
    import scipy.sparse as sp
    V = sp.csc_matrix(V)
    K, C, A = [], [], []
    cache = {}
    for c in range(V.shape[1]):
        lo, hi = V.indptr[c], V.indptr[c + 1]
        for b, v in zip(V.indices[lo:hi], V.data[lo:hi]):
            if abs(v) < 1e-15:
                continue
            if b not in cache:
                keys, amps = codec.encode(int(b))
                cache[b] = (np.asarray(keys, dtype=np.int64), np.asarray(amps, dtype=np.complex128))
            keys, amps = cache[b]
            K.append(keys); C.append(np.full(len(keys), c, dtype=np.int64)); A.append(v * amps)
    if not K:
        z = np.zeros(0, dtype=np.int64)
        return z, z, np.zeros(0, dtype=np.complex128)
    return coalesce(np.concatenate(K), np.concatenate(C), np.concatenate(A))


def _dirty_norms(col, env, loc, amp, n_cols):
    """Per column: the 2-norm of the sparse vector with entries `amp` at (col, env, loc), where entries with equal
    (col, env, loc) are the SAME basis state and are added before the squares are taken."""
    if len(col) == 0:
        return np.zeros(n_cols)
    order = np.lexsort((loc, env, col))
    col, env, loc, amp = col[order], env[order], loc[order], amp[order]
    first = np.ones(len(col), dtype=bool)
    first[1:] = (col[1:] != col[:-1]) | (env[1:] != env[:-1]) | (loc[1:] != loc[:-1])
    start = np.nonzero(first)[0]
    merged = np.add.reduceat(amp, start)
    return np.sqrt(np.bincount(col[start], weights=np.abs(merged) ** 2, minlength=n_cols).astype(float))


def apply_term_circuit(tc, keys, cols, amps, n_cols):
    """Apply the term circuit `tc` to a sparse multi-column state on the data register.

    The local circuit (wires 0..k-1 = data qubits tc.qubits, ancilla wires after, ancillas |0>) is simulated once per
    distinct local input by the vendored `run_batch`; the bits outside tc.qubits are spectators.  Returns
    (keys, cols, amps, slack): the part of the output with all ancillas back in |0>, and per column the rigorous bound
        slack[c] = || part of column c with a dirty ancilla ||_2 + (certified pruning error of the simulator)
    on the norm of everything that was removed from the state.  `column_errors` adds it to the distance (triangle
    inequality), so a dirty ancilla or a leak is an error, never a silent loss.

    The dirty norm is EXACT (plan prompts/003 section 6, change C1): output entries of different inputs that land on the
    same (column, spectator bits, local output incl. ancillas) are summed BEFORE squaring, so interference between the
    keys of one encoded state is counted.  (Until fenc-acceptance-v1 the squares were summed entry by entry, which
    under-reported a coherent leak by up to sqrt(#keys) and over-reported a leak that cancels in superposition:
    reports/tests/009 item 3.)"""
    from su2plaq.evaluate.sparse_sim import run_batch
    qc = tc.circuit
    qubits = [int(q) for q in tc.qubits]
    k = len(qubits)
    assert len(set(qubits)) == k and qc.num_qubits >= k, "tc.qubits must be distinct data qubits, one per leading wire"
    assert qc.num_qubits <= 62, "local circuits must fit the 62-qubit sparse simulator"
    keys = np.asarray(keys, dtype=np.int64); cols = np.asarray(cols, dtype=np.int64); amps = np.asarray(amps, dtype=np.complex128)
    loc = np.zeros(len(keys), dtype=np.int64)
    mask = np.int64(0)
    for i, q in enumerate(qubits):
        loc |= ((keys >> q) & 1) << i
        mask |= np.int64(1) << q
    env = keys & ~mask
    uniq, inv = np.unique(loc, return_inverse=True)
    inv = np.asarray(inv).ravel()
    batch = run_batch(qc, uniq)
    order = np.argsort(batch.cols, kind="stable")
    bk, bc, ba = batch.keys[order], batch.cols[order].astype(np.int64), batch.amps[order]
    start = np.searchsorted(bc, np.arange(len(uniq)), side="left")
    cnt_u = np.searchsorted(bc, np.arange(len(uniq)), side="right") - start
    cnt = cnt_u[inv]
    rep = np.repeat(np.arange(len(keys)), cnt)
    offs = np.arange(int(cnt.sum())) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    src = start[inv][rep] + offs
    out_loc, out_amp, out_col = bk[src], amps[rep] * ba[src], cols[rep]
    dirty = (out_loc >> k) != 0
    slack = _dirty_norms(out_col[dirty], env[rep][dirty], out_loc[dirty], out_amp[dirty], n_cols)
    # certified pruning error: per local input u the simulator's output is within dropped_l2[u] of the exact one
    slack = slack + np.bincount(cols, weights=np.abs(amps) * np.asarray(batch.dropped_l2, dtype=float)[inv], minlength=n_cols)
    out_loc, out_amp, out_col, out_env = out_loc[~dirty], out_amp[~dirty], out_col[~dirty], env[rep][~dirty]
    new = out_env.copy()
    for i, q in enumerate(qubits):
        new |= ((out_loc >> i) & 1) << q
    K, C, A = coalesce(new, out_col, out_amp)
    return K, C, A, slack


def column_errors(out, ref, n_cols, slack=None):
    """max over columns c of  || out_c - e^{i phi} ref_c ||_2 + slack[c]  with ONE global phase
    phi = arg sum_c <ref_c|out_c>.  Returns (error, phi)."""
    ko, co, ao = out
    kr, cr, ar = ref
    kk = np.concatenate([ko, kr]); cc = np.concatenate([co, cr])
    K, C, A = coalesce(kk, cc, np.concatenate([ao, np.zeros(len(ar), dtype=np.complex128)]))
    _, _, B = coalesce(kk, cc, np.concatenate([np.zeros(len(ao), dtype=np.complex128), ar]))
    ov = np.vdot(B, A)
    phi = float(np.angle(ov)) if abs(ov) > 1e-300 else 0.0
    d = np.sqrt(np.bincount(C, weights=np.abs(A - np.exp(1j * phi) * B) ** 2, minlength=n_cols))
    if slack is not None:
        d = d + np.asarray(slack, dtype=float)
    return float(d.max()), phi


def local_cover(Lx: int, kind: str, index: int, twoBs=(0, 2), cap=None, seed=SEED):
    """Basis indices (in the sectors `twoBs`) that cover every LOCAL label of the term at least once: one state per
    distinct (flux of every link end, occupation, intertwiner) of the touched vertices and, for a hopping term,
    occupation parity of the sites strictly between its ends (the Jordan-Wigner sign).  A term acts on its local label
    only (every other tensor factor is a spectator), so exactness on a cover is exactness on the whole sector.
    `cap` (int) keeps a seeded random subset of the cover."""
    M = skqd_model(Lx); lat = M.lat; ends = lat.ends()
    if kind == "diag":
        idx = np.concatenate([M.basis.sector(t) for t in twoBs])
        if cap is not None and len(idx) > cap:
            idx = np.sort(np.random.default_rng(seed).choice(idx, cap, replace=False))
        return [int(k) for k in idx]
    if kind == "hop":
        x, y, _ = lat.links[index]
        sites, between = [x, y], list(range(x + 1, y))
    else:
        pl = lat.plaquettes[index]
        sites, between = [pl["c00"], pl["c10"], pl["c11"], pl["c01"]], []
    seen = {}
    for t in twoBs:
        for k in M.basis.sector(t):
            j2, n, io = M.basis.labels[int(k)]
            key = tuple((tuple(j2[l] for l, _ in ends[s]), n[s], io[s]) for s in sites) + (sum(n[z] for z in between) % 2,)
            seen.setdefault((t,) + key, int(k))
    idx = sorted(seen.values())
    if cap is not None and len(idx) > cap:
        idx = sorted(int(k) for k in np.random.default_rng(seed).choice(idx, cap, replace=False))
    return idx


def term_error(codec, tc, Lx, kind, index, theta, g2, m, columns):
    """|| U_circuit |enc(b)> - e^{i phi} sum_b' [exp(-i theta H_gamma)]_{b'b} |enc(b')> ||_2, maximised over `columns`."""
    import scipy.sparse.linalg as spl
    M = skqd_model(Lx)
    O = term_operator(Lx, kind, index, g2, m)
    E = np.zeros((M.basis.dim, len(columns)), dtype=np.complex128)
    E[np.asarray(columns), np.arange(len(columns))] = 1.0
    V = spl.expm_multiply(-1j * theta * O, E)
    V[np.abs(V) < 1e-15] = 0.0
    ref = encode_superpositions(codec, V)
    k0, c0, a0 = encode_columns(codec, columns)
    k1, c1, a1, slack = apply_term_circuit(tc, k0, c0, a0, len(columns))
    return column_errors((k1, c1, a1), ref, len(columns), slack)


# ------------------------------------------------------------------------------------------------ plan 003 helpers
# (added with prompts/003 for tests/acceptance/m4, m5, m7; nothing above this line changed except `_dirty_norms`)
def hamiltonian(Lx: int, g2: float, m: float):
    """H = sum of the term operators of `term_list` (assembled here from the package's raw term matrices, not by
    Model.H / krylov.term_groups), csr."""
    import scipy.sparse as sp
    H = None
    for kind, index in term_list(Lx):
        O = sp.csr_matrix(term_operator(Lx, kind, index, g2, m))
        H = O if H is None else H + O
    return sp.csr_matrix(H)


@functools.lru_cache(maxsize=None)
def sector_spectrum(Lx: int, g2: float, twoB: int):
    """(sector indices, all eigenvalues ascending, eigenvectors) by dense eigh of `hamiltonian` -- 2x2 and 2x3 only."""
    assert Lx <= 3, "dense sector spectrum is for 2x2 and 2x3 only"
    idx = np.asarray(skqd_model(Lx).basis.sector(twoB))
    h = hamiltonian(Lx, g2, dict(POINTS)[g2])[idx][:, idx].toarray()
    w, v = np.linalg.eigh((h + h.conj().T) / 2)
    return idx, w, v


def string_probabilities(codec, psi):
    """{bit string: |<s|psi>|^2} of the encoded state sum_b psi_b |enc(b)> (exact, from codec.encode only)."""
    psi = np.asarray(psi, dtype=np.complex128).reshape(-1, 1)
    keys, _, amps = encode_superpositions(codec, psi)
    return {int(k): float(abs(a) ** 2) for k, a in zip(keys, amps)}


def circuit_ops(qc, drop_identity=True):
    """[(gate name, qubit indices, parameters)] of a circuit in program order (barriers dropped).  With drop_identity,
    one-qubit `p` / `rz` gates of angle 0 are dropped (the archive step programs called with alpha = 0 emit them)."""
    out = []
    for inst in qc.data:
        op = inst.operation
        if op.name == "barrier":
            continue
        params = tuple(float(x) for x in op.params)
        if drop_identity and op.name in ("p", "rz") and abs(params[0]) < 1e-15:
            continue
        out.append((op.name, tuple(qc.find_bit(q).index for q in inst.qubits), params))
    return out


def same_ops(a, b, tol=1e-12):
    """True iff two `circuit_ops` lists are equal gate for gate (names, qubits; parameters to `tol`)."""
    if len(a) != len(b):
        return False
    for (n1, q1, p1), (n2, q2, p2) in zip(a, b):
        if n1 != n2 or q1 != q2 or len(p1) != len(p2) or any(abs(x - y) > tol for x, y in zip(p1, p2)):
            return False
    return True


@functools.lru_cache(maxsize=None)
def archive_entry(encoding: str, entry_id: str) -> dict:
    """The su2qc-encoding archive entry (vendored, read-only) with the absolute program path under key 'path'; asserts
    that the program file has the sha256 recorded in the entry."""
    import hashlib
    f = VENDOR / "compress" / "archive" / encoding / "entries" / f"{entry_id}.json"
    e = json.loads(f.read_text())
    path = VENDOR / e["program_path"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == e["program_sha256"], f"vendored program {path} was modified"
    assert e["valid"] is True and e["id"] == entry_id
    return dict(e, path=str(path))


def archive_circuit(encoding: str, entry_id: str, alpha: float, beta: float):
    """(circuit, n_data, n_outer) of the archive STEP program built at (alpha, beta) by the vendored compression API:
    wires 0..n_data-1 data, then n_outer outer wires, then the program's ancillas."""
    import importlib.util
    from su2plaq.compress.spec import default_spec, get_encoding
    e = archive_entry(encoding, entry_id)
    spec = importlib.util.spec_from_file_location("fenc_acc_prog_" + entry_id.replace("-", "_"), e["path"])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    enc = get_encoding(encoding)
    qc = mod.build(default_spec(encoding, "step").with_angles(float(alpha), float(beta))).circuit()
    return qc, int(enc.n_data), int(enc.n_outer)


def step_error(name: str, Lx: int, twoB: int, refs, ks, g2: float, m: float, variant: str = "general"):
    """Max over the coarse steps k in `ks` of the error of fenc.terms.build_step(name, Lx, k dt, g2, variant=variant)
    applied to the encoded references `refs`, against skqd.krylov.apply_groups (dt of the sector)."""
    from skqd.krylov import apply_groups, basis_vector, term_groups
    M = skqd_model(Lx); codec = fenc("codecs").get_codec(name, Lx)
    dt = float(exact_reference(Lx, g2, twoB).dt)
    groups = term_groups(M.terms, g2, m)
    worst = 0.0
    for k in ks:
        theta = k * dt
        step = fenc("terms").build_step(name, Lx, theta, g2, variant=variant)
        K, C, A = encode_columns(codec, refs)
        slack = np.zeros(len(refs))
        for tc in step:
            K, C, A, s = apply_term_circuit(tc, K, C, A, len(refs))
            slack += s
        V = np.stack([apply_groups(groups, basis_vector(M.basis.dim, int(r)), theta) for r in refs], axis=1)
        V[np.abs(V) < 1e-15] = 0.0
        err, _ = column_errors((K, C, A), encode_superpositions(codec, V), len(refs), slack)
        worst = max(worst, err)
    return worst


@pytest.fixture(scope="session")
def rng():
    return np.random.default_rng(SEED)
