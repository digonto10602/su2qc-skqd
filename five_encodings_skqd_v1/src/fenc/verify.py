"""Production twin of the verification helpers of tests/acceptance/conftest.py (METHODS section 8) -- step 3.9.

Exactness of a term (or step) circuit on the encoded basis states, with the local sparse simulator `fenc.sim.apply`:
  error = max over columns c of  || U_circ |enc(b_c)> - e^{i phi} sum_b' [exp(-i theta H_gamma)]_{b' b_c} |enc(b')> ||_2 + slack_c,
one global phase phi per circuit (phi = arg sum_c <ref_c|out_c>), slack_c = norm removed by dirty ancillas and the certified pruning bound.
The columns of a term are a PATTERN-COMPLETE COVER (`pattern_cover`; docs/METHODS.md section 8): the label cover (`local_cover`: one basis
state per distinct local label -- flux, n, iota of the touched vertices and, for a hopping term, the occupation parity of the sites strictly
between its ends -- in each requested sector) plus, for unit codecs, one basis state for every bit pattern of `tc.qubits` that occurs in those
sectors and that the label cover does not show, and for `twelve` hopping terms one basis state for every occupation of the sites between the
ends.  The operator depends on the local label only, but the circuit reads all of `tc.qubits`: a label cover proves exactness on the patterns
it shows, not on the sector (audit 003 N1).  Exactness on the pattern-complete cover is exactness on every data-qubit pattern of the term
circuit that occurs in the sector.  Written independently of the locked helpers (same definitions, no shared code).
"""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

from . import ks, sim


def coalesce(keys, cols, amps):
    return sim.coalesce(keys, cols, amps)


def local_cover(Lx: int, kind: str, index: int, twoBs=(0, 2), limit=None):
    """Basis indices (sectors `twoBs`) covering every local label of the term at least once (the FULL cover unless `limit` is given:
    then the first `limit` of them, for dry runs only)."""
    M = ks.model(Lx)
    lat = M.lat
    ends = lat.ends()
    if kind == "diag":
        idx = [int(k) for t in twoBs for k in M.basis.sector(t)]
    else:
        if kind == "hop":
            x, y, _ = lat.links[index]
            sites, between = [x, y], list(range(x + 1, y))
        elif kind == "plaq":
            pl = lat.plaquettes[index]
            sites, between = [pl["c00"], pl["c10"], pl["c11"], pl["c01"]], []
        else:
            raise ValueError(kind)
        seen = {}
        for t in twoBs:
            for k in M.basis.sector(t):
                j2, n, io = M.basis.labels[int(k)]
                key = tuple((tuple(j2[l] for l, _ in ends[s]), n[s], io[s]) for s in sites) + (sum(n[z] for z in between) % 2,)
                seen.setdefault((t,) + key, int(k))
        idx = sorted(seen.values())
    return idx if limit is None else idx[: int(limit)]


def data_patterns(codec, qubits, indices):
    """Set of bit patterns shown on `qubits` by the encoded basis states `indices` (bit i of a pattern = qubit qubits[i]); for `twelve` the
    patterns of every bit string of every state."""
    parts = [np.asarray(codec.encode(int(k))[0], dtype=np.int64) for k in indices]
    if not parts:
        return set()
    return set(int(v) for v in np.unique(_restrict(np.concatenate(parts), qubits)))


def _restrict(keys, qubits):
    """Bits `qubits` of the bit strings `keys`, packed so that bit i of the result = qubit qubits[i]."""
    out = np.zeros(len(keys), dtype=np.int64)
    for i, q in enumerate(qubits):
        out |= ((keys >> int(q)) & 1) << i
    return out


def pattern_cover(codec, tc, Lx: int, kind: str, index: int, twoBs=(0, 2), limit=None):
    """PATTERN-COMPLETE cover of the term `kind`/`index` (docs/METHODS.md section 8): ascending basis indices (python ints) of the sectors
    `twoBs` such that every data pattern of `tc.qubits` that the sectors show is shown by a column.
      diag:                    every basis state of the sectors;
      unit codec, hop / plaq:  `local_cover` plus, for each pattern of `tc.qubits` shown by a code word of the sectors and by none of the states
                               taken so far, the first basis state showing it (sectors in the order of `twoBs`, ascending index inside a sector);
      twelve, hop x -> y:      the first basis state (same scan order) of every key (sector; local labels of x and y; occupation n_z of every
                               site z strictly between them) -- this contains the label cover, whose key has the parity of sum_z n_z only;
      twelve, plaq:            `local_cover`.
    `tc` is used for unit codecs only (its `.qubits`).  `limit` keeps the first `limit` states (dry runs only).  ValueError for another kind."""
    if kind not in ("diag", "hop", "plaq"):
        raise ValueError(kind)
    twoBs = tuple(twoBs)
    M = ks.model(Lx)
    if kind == "diag":
        idx = sorted(int(k) for t in twoBs for k in M.basis.sector(t))
    elif codec.unit:
        base = local_cover(Lx, kind, index, twoBs)
        qubits = [int(q) for q in tc.qubits]
        seen = data_patterns(codec, qubits, base)
        scan = [int(k) for t in twoBs for k in sorted(int(b) for b in M.basis.sector(t))]
        first = np.array([int(codec.encode(k)[0][0]) for k in scan], dtype=np.int64)
        extra = []
        for k, p in zip(scan, _restrict(first, qubits).tolist()):
            if p not in seen:
                seen.add(p)
                extra.append(k)
        idx = sorted(set(base) | set(extra))
    elif kind == "hop":
        lat = M.lat
        ends = lat.ends()
        x, y, _ = lat.links[index]
        first = {}
        for t in twoBs:
            for k in sorted(int(b) for b in M.basis.sector(t)):
                j2, n, io = M.basis.labels[k]
                key = (t,) + tuple((tuple(j2[l] for l, _ in ends[s]), n[s], io[s]) for s in (x, y)) + tuple(n[z] for z in range(x + 1, y))
                first.setdefault(key, k)
        idx = sorted(first.values())
    else:
        idx = local_cover(Lx, kind, index, twoBs)
    return idx if limit is None else idx[: int(limit)]


def encode_columns(codec, indices):
    K, C, A = [], [], []
    for c, k in enumerate(indices):
        keys, amps = codec.encode(int(k))
        keys = np.asarray(keys, dtype=np.int64)
        K.append(keys)
        C.append(np.full(len(keys), c, dtype=np.int64))
        A.append(np.asarray(amps, dtype=np.complex128))
    return coalesce(np.concatenate(K), np.concatenate(C), np.concatenate(A))


def encode_superpositions(codec, V):
    """Columns of V (label basis, dense or sparse) as encoded sparse states."""
    V = sp.csc_matrix(V)
    K, C, A, cache = [], [], [], {}
    for c in range(V.shape[1]):
        lo, hi = V.indptr[c], V.indptr[c + 1]
        for b, v in zip(V.indices[lo:hi], V.data[lo:hi]):
            if abs(v) < 1e-15:
                continue
            if b not in cache:
                keys, amps = codec.encode(int(b))
                cache[b] = (np.asarray(keys, dtype=np.int64), np.asarray(amps, dtype=np.complex128))
            keys, amps = cache[b]
            K.append(keys)
            C.append(np.full(len(keys), c, dtype=np.int64))
            A.append(v * amps)
    if not K:
        z = np.zeros(0, dtype=np.int64)
        return z, z.copy(), np.zeros(0, dtype=np.complex128)
    return coalesce(np.concatenate(K), np.concatenate(C), np.concatenate(A))


def column_distances(out, ref, n_cols, slack=None):
    """(per-column distance ||out_c - e^{i phi} ref_c|| + slack_c, phi) with ONE global phase phi = arg sum_c <ref_c|out_c>."""
    ko, co, ao = out
    kr, cr, ar = ref
    kk = np.concatenate([ko, kr])
    cc = np.concatenate([co, cr])
    K, C, A = coalesce(kk, cc, np.concatenate([ao, np.zeros(len(ar), dtype=np.complex128)]))
    _, _, B = coalesce(kk, cc, np.concatenate([np.zeros(len(ao), dtype=np.complex128), ar]))
    ov = np.vdot(B, A)
    phi = float(np.angle(ov)) if abs(ov) > 1e-300 else 0.0
    d = np.sqrt(np.bincount(C, weights=np.abs(A - np.exp(1j * phi) * B) ** 2, minlength=n_cols))
    if slack is not None:
        d = d + np.asarray(slack, dtype=float)
    return d, phi


def column_errors(out, ref, n_cols, slack=None):
    """(max over columns of the distance, phi); see `column_distances`."""
    d, phi = column_distances(out, ref, n_cols, slack)
    return float(d.max()), phi


def term_error(codec, tc, Lx, kind, index, theta, g2, m, columns, chunk=400):
    """Error of the term circuit `tc` = exp(-i theta H_gamma) on the basis states `columns`: max over columns of
    ||U|enc(b)> - e^{i phi} sum_b' [exp(-i theta H)]_{b'b}|enc(b')>|| + slack with ONE phase phi for all columns.  The columns are processed in
    chunks of `chunk` (the dense reference block is the memory hog); the sparse outputs of all chunks are joined before the single phase is
    taken, so the result does not depend on the chunking."""
    name = "diag" if kind == "diag" else f"{kind}{index}"
    H = ks.groups(Lx, g2, m)[ks.group_names(Lx).index(name)].tocsc()
    dim = ks.model(Lx).basis.dim
    columns = list(columns)
    diagonal = (H - sp.diags(H.diagonal())).nnz == 0
    hdiag = np.asarray(H.diagonal()).real if diagonal else None
    out_parts, ref_parts, slack = [], [], np.zeros(len(columns))
    for lo in range(0, len(columns), chunk):
        cols = columns[lo:lo + chunk]
        if diagonal:           # exp(-i theta H) |b> = e^{-i theta h_b} |b>, exactly (no dense block needed)
            V = sp.csc_matrix((np.exp(-1j * theta * hdiag[np.asarray(cols)]), (np.asarray(cols), np.arange(len(cols)))), shape=(dim, len(cols)))
        else:
            E = np.zeros((dim, len(cols)), dtype=np.complex128)
            E[np.asarray(cols), np.arange(len(cols))] = 1.0
            V = spl.expm_multiply(-1j * theta * H, E)
            del E
            V[np.abs(V) < 1e-15] = 0.0
        k0, c0, a0 = encode_columns(codec, cols)
        k1, c1, a1, sl = sim.apply(tc, k0, c0, a0, len(cols))
        rk, rc, ra = encode_superpositions(codec, V)
        del V
        out_parts.append((k1, c1 + lo, a1))
        ref_parts.append((rk, rc + lo, ra))
        slack[lo:lo + len(cols)] = sl
    cat = lambda parts: tuple(np.concatenate([p[i] for p in parts]) for i in range(3))
    return column_errors(cat(out_parts), cat(ref_parts), len(columns), slack)[0]


def column_summaries(out, ref, n_cols):
    """Per column, with its OWN phase phi_c = arg <B_c|A_c> (A = out, B = ref): ov = <B|A>, phi_c, |D|^2, |B|^2, <B|D> where D = A - e^{i phi_c} B.
    D is tiny for a correct circuit, so the distance to any other global phase phi follows without cancellation:
    |A - e^{i phi} B|^2 = |D + delta B|^2, delta = e^{i phi_c} - e^{i phi}  (see `combine`)."""
    ko, co, ao = out
    kr, cr, ar = ref
    kk = np.concatenate([ko, kr])
    cc = np.concatenate([co, cr])
    K, C, A = coalesce(kk, cc, np.concatenate([ao, np.zeros(len(ar), dtype=np.complex128)]))
    _, _, B = coalesce(kk, cc, np.concatenate([np.zeros(len(ao), dtype=np.complex128), ar]))
    w = np.conj(B) * A
    ov = np.bincount(C, weights=w.real, minlength=n_cols) + 1j * np.bincount(C, weights=w.imag, minlength=n_cols)
    phic = np.where(np.abs(ov) > 1e-300, np.angle(ov), 0.0)
    D = A - np.exp(1j * phic[C]) * B
    d2 = np.bincount(C, weights=np.abs(D) ** 2, minlength=n_cols)
    b2 = np.bincount(C, weights=np.abs(B) ** 2, minlength=n_cols)
    z = np.conj(B) * D
    bd = np.bincount(C, weights=z.real, minlength=n_cols) + 1j * np.bincount(C, weights=z.imag, minlength=n_cols)
    return ov, phic, d2, b2, bd


def combine(parts, slack):
    """(max distance, per-column distances) over the columns of all `parts` (outputs of `column_summaries`) with ONE global phase
    phi = arg sum_c <B_c|A_c> -- identical to `column_distances` on the joined columns, but needs no joined state."""
    ov, phic, d2, b2, bd = (np.concatenate([p[i] for p in parts]) for i in range(5))
    tot = ov.sum()
    phi = float(np.angle(tot)) if abs(tot) > 1e-300 else 0.0
    delta = np.exp(1j * phic) - np.exp(1j * phi)
    n2 = d2 + np.abs(delta) ** 2 * b2 + 2.0 * np.real(delta * np.conj(bd))
    d = np.sqrt(np.maximum(n2, 0.0)) + np.asarray(slack, dtype=float)
    return float(d.max()), [float(x) for x in d]


def step_error(codec, step, Lx, refs, theta, g2, m, chunk=2):
    """Error of the step circuit list (applied in list order) on the encoded reference states `refs` against ks.step: (max error, per-reference
    errors) with one global phase for all references.  References are processed `chunk` at a time (memory: the twelve states are wide)."""
    dim = ks.model(Lx).basis.dim
    refs = list(refs)
    parts, slack = [], []
    for lo in range(0, len(refs), chunk):
        rr = refs[lo:lo + chunk]
        K, C, A = encode_columns(codec, rr)
        sl = np.zeros(len(rr))
        for tc in step:
            K, C, A, s = sim.apply(tc, K, C, A, len(rr))
            sl += s
        V = np.zeros((dim, len(rr)), dtype=np.complex128)
        for c, r in enumerate(rr):
            e = np.zeros(dim)
            e[int(r)] = 1.0
            V[:, c] = ks.step(Lx, g2, e, theta, m)
        V[np.abs(V) < 1e-15] = 0.0
        parts.append(column_summaries((K, C, A), encode_superpositions(codec, V), len(rr)))
        slack.append(sl)
    return combine(parts, np.concatenate(slack))
