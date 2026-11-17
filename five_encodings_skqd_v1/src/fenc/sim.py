"""M3 -- local sparse simulation of term circuits (METHODS section 8) -- step 3.1.

A term circuit (`fenc.terms.TermCircuit`) acts on `len(qubits)` data wires (wire i = qubit `qubits[i]` of the codec register,
qubit k = bit k of the key) followed by ancilla wires that start and must end in |0>.  A sparse multi-column state is the
triple (keys int64, cols int64, amps complex128).  The vendored batched sparse simulator `su2plaq.evaluate.sparse_sim.run_batch`
simulates the LOCAL circuit once per distinct local input (the bits of the data qubits); all other bits are spectators.
"""
from __future__ import annotations

import numpy as np

from . import paths

paths.ensure()

from su2plaq.evaluate.sparse_sim import run_batch  # noqa: E402

MAX_LOCAL_WIRES = 62


def coalesce(keys, cols, amps):
    """Sum amplitudes of equal (col, key); returns arrays sorted by (col, key)."""
    keys = np.asarray(keys, dtype=np.int64)
    cols = np.asarray(cols, dtype=np.int64)
    amps = np.asarray(amps, dtype=np.complex128)
    if len(keys) == 0:
        return keys, cols, amps
    order = np.lexsort((keys, cols))
    keys, cols, amps = keys[order], cols[order], amps[order]
    new = np.ones(len(keys), dtype=bool)
    new[1:] = (keys[1:] != keys[:-1]) | (cols[1:] != cols[:-1])
    start = np.nonzero(new)[0]
    return keys[start], cols[start], np.add.reduceat(amps, start)


def apply(tc, keys, cols, amps, n_cols):
    """Apply the term circuit `tc` to a sparse multi-column state.

    Returns (keys, cols, amps, slack): the part of the output with every ancilla back in |0> (coalesced, sorted by column
    then key) and, per column c, the rigorous bound
        slack[c] = || part of column c with a dirty ancilla ||_2 (exact: interference between inputs included)
                   + certified pruning error of the simulator
    on the norm of everything removed.  A dirty ancilla or a leak is therefore an error of the caller's comparison (triangle
    inequality), never a silent loss.  Spectator bits (outside `tc.qubits`) are untouched."""
    qc = tc.circuit
    qubits = [int(q) for q in tc.qubits]
    k = len(qubits)
    if len(set(qubits)) != k or qc.num_qubits < k:
        raise ValueError("tc.qubits must be distinct data qubits, one per leading wire of the circuit")
    if qc.num_qubits > MAX_LOCAL_WIRES:
        raise ValueError(f"local circuits must fit the {MAX_LOCAL_WIRES}-qubit sparse simulator (got {qc.num_qubits})")
    keys = np.asarray(keys, dtype=np.int64)
    cols = np.asarray(cols, dtype=np.int64)
    amps = np.asarray(amps, dtype=np.complex128)
    if not (len(keys) == len(cols) == len(amps)):
        raise ValueError("keys, cols, amps must have equal length")
    if len(keys) == 0:
        z = np.zeros(0, dtype=np.int64)
        return z, z.copy(), np.zeros(0, dtype=np.complex128), np.zeros(n_cols)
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
    out_env = env[rep]
    dirty = (out_loc >> k) != 0
    # exact norm of the dirty part: coalesce equal (column, spectator bits, local output) before squaring, so that
    # interference between different inputs is counted (blocks with different spectator bits are orthogonal)
    dc, de, dl, da = out_col[dirty], out_env[dirty], out_loc[dirty], out_amp[dirty]
    if len(dc):
        order = np.lexsort((dl, de, dc))
        dc, de, dl, da = dc[order], de[order], dl[order], da[order]
        new = np.ones(len(dc), dtype=bool)
        new[1:] = (dc[1:] != dc[:-1]) | (de[1:] != de[:-1]) | (dl[1:] != dl[:-1])
        st = np.nonzero(new)[0]
        dc, da = dc[st], np.add.reduceat(da, st)
    slack = np.sqrt(np.bincount(dc, weights=np.abs(da) ** 2, minlength=n_cols).astype(float))
    dropped = np.zeros(len(uniq)) if batch.dropped_l2 is None else np.asarray(batch.dropped_l2, dtype=float)
    # certified pruning error: for each local input u the simulator's output is within dropped[u] of the exact one
    slack = slack + np.bincount(cols, weights=np.abs(amps) * dropped[inv], minlength=n_cols)
    out_loc, out_amp, out_col, out_env = out_loc[~dirty], out_amp[~dirty], out_col[~dirty], out_env[~dirty]
    new = out_env.copy()
    for i, q in enumerate(qubits):
        new |= ((out_loc >> i) & 1) << q
    K, C, A = coalesce(new, out_col, out_amp)
    return K, C, A, slack
