"""Shared fixtures and INDEPENDENT reference helpers of the locked acceptance tests (plans prompts/002, prompts/003 and
prompts/004).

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
    occupation parity of the sites strictly between its ends (the Jordan-Wigner sign).  This is the LABEL cover.  The
    OPERATOR H_gamma depends on this label only; a term CIRCUIT, however, reads every qubit of tc.qubits, and for a
    hopping term that jumps over a site some of these are not fixed by the label (the bits of the site in between, the
    transcoded LSH wires).  Exactness on a label cover is therefore exactness on the data patterns it shows, not on the
    whole sector (audit 003 N1; docstring corrected by plan prompts/004, the function is unchanged).  The cover that
    shows every pattern is `pattern_cover` below.  `cap` (int) keeps a seeded random subset of the cover."""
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


# ------------------------------------------------------------------------------------------------ plan 004 helpers
# (added with prompts/004 for the pattern-complete covers, audit 003 N1; above this line only the docstring of
#  `local_cover` and the first line of the module docstring changed)
def _restrict(keys, qubits):
    """Bits of `keys` on `qubits` as integers: bit i of the result = bit qubits[i] of the key."""
    keys = np.asarray(keys, dtype=np.int64)
    out = np.zeros(len(keys), dtype=np.int64)
    for i, q in enumerate(qubits):
        out |= ((keys >> int(q)) & 1) << i
    return out


def data_patterns(codec, qubits, indices):
    """The set of bit patterns that the encoded basis states `indices` show on the data qubits `qubits` (bit i of a
    pattern = qubit qubits[i]).  Unit codecs: one pattern per state; `twelve`: one per bit string of the state.  Brute
    force from `codec.encode` only."""
    parts = [np.asarray(codec.encode(int(k))[0], dtype=np.int64) for k in indices]
    if not parts:
        return set()
    return set(int(v) for v in np.unique(_restrict(np.concatenate(parts), qubits)))


def sector_indices(Lx: int, twoBs=(0, 2)):
    """Basis indices of the sectors `twoBs`, sector after sector, ascending inside a sector."""
    M = skqd_model(Lx)
    return [int(k) for t in twoBs for k in M.basis.sector(t)]


def between_occupation_key(Lx: int, index: int, k: int):
    """Hopping link `index`, basis state k: (flux of every link end, occupation, intertwiner) of the two end vertices
    and the OCCUPATION n_z of every site strictly between them -- the key of `local_cover` with the occupations in
    place of their parity."""
    M = skqd_model(Lx); lat = M.lat; ends = lat.ends()
    x, y, _ = lat.links[index]
    j2, n, io = M.basis.labels[int(k)]
    return tuple((tuple(j2[l] for l, _ in ends[s]), n[s], io[s]) for s in (x, y)) + tuple(n[z] for z in range(x + 1, y))


def pattern_cover(codec, qubits, Lx: int, kind: str, index: int, twoBs=(0, 2)):
    """PATTERN-COMPLETE cover of a term circuit whose data wires are the qubits `qubits` (plan prompts/004, METHODS
    section 8): the label cover `local_cover(Lx, kind, index, twoBs)` (uncapped) plus

      * unit codecs (`spinnet`, `lsh`): the first basis state (sectors in the order of `twoBs`, ascending index inside)
        of every bit pattern of `qubits` that the code words of the sectors show and the states taken so far do not;
      * `twelve`, hopping term: the first basis state of every (sector, `between_occupation_key`).  The mode qubits of a
        site z between the ends carry 00 for n_z = 0, 11 for n_z = 2 and 01 / 10 with weight 1/2 each for n_z = 1 (the
        colour of a single quark in a vertex singlet), so the bit strings of a state on `qubits`, with their weights,
        are fixed by this key; the label key holds only the parity of n_z and so shows 00 or 11, not both;
      * `twelve`, plaquette, and every diagonal term: the label cover itself (it fixes all of `qubits`).

    Every basis state of the sectors then has the same error column as a state of the cover (unit codecs: equal data
    pattern, the rest of the register is a spectator; `twelve`: equal local vectors with equal weights)."""
    base = local_cover(Lx, kind, index, twoBs)
    if kind == "diag":
        return base
    M = skqd_model(Lx)
    if codec.unit:
        seen = data_patterns(codec, qubits, base)
        idx = sector_indices(Lx, twoBs)
        pat = _restrict(np.array([int(codec.encode(k)[0][0]) for k in idx], dtype=np.int64), qubits)
        extra = []
        for k, p in zip(idx, pat.tolist()):
            if p not in seen:
                seen.add(p)
                extra.append(k)
        return sorted(set(base) | set(extra))
    if kind != "hop":
        return base
    first = {}
    for t in twoBs:
        for k in M.basis.sector(t):
            first.setdefault((t,) + between_occupation_key(Lx, index, int(k)), int(k))
    return sorted(set(base) | set(first.values()))


def term_locality(codec, qubits, Lx: int, kind: str, index: int, twoBs=(0, 2)):
    """Unit codecs.  Asserts that the encoded term H_gamma is LOCAL on the data qubits `qubits` within the sectors
    `twoBs`, which is what turns "exact on every data pattern" into "exact on the sector":
      (i)   H_gamma maps the sectors into themselves and never changes a bit outside `qubits`;
      (ii)  its matrix element between two code words depends only on their two patterns on `qubits` (one matrix h on
            the patterns);
      (iii) closure: every basis state has exactly as many non-zero matrix elements in its column as its pattern has in
            h, i.e. whenever h connects the pattern of a code word to another pattern, the string with that pattern and
            the same remaining bits is a code word of the sectors too.
    Then exp(-i theta H_gamma)|enc(b)> = (exp(-i theta h)|pattern(b)>) (x) |other bits of b>, so a circuit on `qubits`
    has the same error on all states with the same pattern.  Returns {"patterns", "elements"} (sizes of h)."""
    import scipy.sparse as sp
    assert codec.unit, "term_locality is for unit codecs"
    qubits = [int(q) for q in qubits]
    idx = np.asarray(sector_indices(Lx, twoBs), dtype=np.int64)
    keys = np.array([int(codec.encode(int(k))[0][0]) for k in idx], dtype=np.int64)
    mask = 0
    for q in qubits:
        mask |= 1 << q
    pat, env = _restrict(keys, qubits), keys & ~np.int64(mask)
    O = sp.csc_matrix(term_operator(Lx, kind, index, *POINTS[0]))
    cols_all = O[:, idx]
    block = sp.csr_matrix(cols_all)[idx].tocoo()
    keep = np.abs(block.data) > 1e-14
    r, c, v = block.row[keep], block.col[keep], block.data[keep]
    assert int((np.abs(cols_all.data) > 1e-14).sum()) == len(v), "the term leaves the sectors"
    assert np.array_equal(env[r], env[c]), "the term changes a bit outside the circuit's data qubits"
    pair = (pat[r] << len(qubits)) | pat[c]
    uniq, first, inv = np.unique(pair, return_index=True, return_inverse=True)
    inv = np.asarray(inv).ravel()
    assert len(v) == 0 or float(np.abs(v - v[first][inv]).max()) <= 1e-12, "matrix elements depend on bits outside the data qubits"
    per_pattern = {}
    for u in (uniq & ((1 << len(qubits)) - 1)).tolist():
        per_pattern[u] = per_pattern.get(u, 0) + 1
    in_column = np.bincount(c, minlength=len(idx))
    want = np.array([per_pattern.get(int(p), 0) for p in pat.tolist()])
    assert np.array_equal(in_column, want), "closure fails: a pattern connected by h is missing for some code word"
    return {"patterns": len(set(pat.tolist())), "elements": int(len(uniq))}


def corrupt_on_pattern(tc, pattern: int):
    """Negative control: a term-circuit object equal to `tc` preceded by a sign flip of exactly ONE pattern of its data
    wires (bit i of `pattern` = wire i = qubit tc.qubits[i]): the circuit is tc o Z^[data = pattern].  It is wrong by a
    factor -1 on the inputs that show this pattern and identical to `tc` on all others.  Built from x, ccx, cz with
    len(tc.qubits) - 2 further ancilla wires (appended after the ancillas of `tc`), which return to |0>."""
    import types
    from qiskit import QuantumCircuit
    k, n0 = len(tc.qubits), tc.circuit.num_qubits
    assert k >= 3 and 0 <= int(pattern) < (1 << k)
    qc = QuantumCircuit(n0 + k - 2)
    anc = list(range(n0, n0 + k - 2))
    zeros = [i for i in range(k) if not (int(pattern) >> i) & 1]
    ladder = [(0, 1, anc[0])] + [(i, anc[i - 2], anc[i - 1]) for i in range(2, k - 1)]
    for i in zeros:
        qc.x(i)
    for a, b, t in ladder:
        qc.ccx(a, b, t)
    qc.cz(anc[k - 3], k - 1)
    for a, b, t in reversed(ladder):
        qc.ccx(a, b, t)
    for i in zeros:
        qc.x(i)
    qc.compose(tc.circuit, qubits=list(range(n0)), inplace=True)
    return types.SimpleNamespace(circuit=qc, qubits=[int(q) for q in tc.qubits], n_anc=(n0 - k) + (k - 2),
                                 meta={"corrupted_pattern": int(pattern)})


def term_error_chunked(codec, tc, Lx, kind, index, theta, g2, m, columns, chunk=None):
    """`term_error` for column sets too large for one dense reference block: the columns are processed `chunk` at a
    time and the phase of every chunk is returned, so that the caller can require ONE global phase for all of them.
    Returns (max error over the chunks, [phi of each chunk]).

    kind "hop" / "plaq": each chunk is `term_error` (default chunk 400).  kind "diag": the operator is diagonal (asserted),
    so exp(-i theta H)|b> = exp(-i theta H_bb)|b> exactly and the reference needs no dense block (default chunk 4000)."""
    columns = [int(k) for k in columns]
    if chunk is None:
        chunk = 4000 if kind == "diag" else 400
    worst, phis = 0.0, []
    if kind != "diag":
        for lo in range(0, len(columns), chunk):
            err, phi = term_error(codec, tc, Lx, kind, index, theta, g2, m, columns[lo:lo + chunk])
            worst = max(worst, err)
            phis.append(phi)
        return worst, phis
    import scipy.sparse as sp
    O = sp.csc_matrix(term_operator(Lx, kind, index, g2, m))
    h = np.asarray(O.diagonal())
    assert (O - sp.diags(h)).count_nonzero() == 0 and float(np.abs(h.imag).max()) == 0.0, "the diagonal term is not diagonal"
    dim = skqd_model(Lx).basis.dim
    for lo in range(0, len(columns), chunk):
        cols = np.asarray(columns[lo:lo + chunk], dtype=np.int64)
        V = sp.csc_matrix((np.exp(-1j * theta * h.real[cols]), (cols, np.arange(len(cols)))), shape=(dim, len(cols)))
        k0, c0, a0 = encode_columns(codec, cols)
        k1, c1, a1, slack = apply_term_circuit(tc, k0, c0, a0, len(cols))
        err, phi = column_errors((k1, c1, a1), encode_superpositions(codec, V), len(cols), slack)
        worst = max(worst, err)
        phis.append(phi)
    return worst, phis


@pytest.fixture(scope="session")
def rng():
    return np.random.default_rng(SEED)
