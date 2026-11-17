"""Prototype of plan 004: pattern-complete covers (`verify.pattern_cover`) and a trivial variant "m7".  NOT production code."""
from __future__ import annotations

import numpy as np


def data_patterns(codec, qubits, indices):
    """Set of bit patterns shown on `qubits` by the encoded basis states `indices` (bit i = qubit qubits[i])."""
    parts = [np.asarray(codec.encode(int(k))[0], dtype=np.int64) for k in indices]
    if not parts:
        return set()
    keys = np.concatenate(parts)
    out = np.zeros(len(keys), dtype=np.int64)
    for i, q in enumerate(qubits):
        out |= ((keys >> int(q)) & 1) << i
    return set(int(v) for v in np.unique(out))


def pattern_cover(codec, tc, Lx, kind, index, twoBs=(0, 2), limit=None):
    from . import ks, verify

    if kind not in ("diag", "hop", "plaq"):
        raise ValueError(kind)
    base = verify.local_cover(Lx, kind, index, twoBs)
    M = ks.model(Lx)
    if kind == "diag":
        idx = sorted(base)
    elif codec.unit:
        qubits = [int(q) for q in tc.qubits]
        seen = data_patterns(codec, qubits, base)
        extra = []
        for t in twoBs:
            for k in M.basis.sector(t):
                key = int(codec.encode(int(k))[0][0])
                p = 0
                for i, q in enumerate(qubits):
                    p |= ((key >> q) & 1) << i
                if p not in seen:
                    seen.add(p)
                    extra.append(int(k))
        idx = sorted(set(base) | set(extra))
    elif kind == "hop":
        lat = M.lat
        ends = lat.ends()
        x, y, _ = lat.links[index]
        first = {}
        for t in twoBs:
            for k in M.basis.sector(t):
                j2, n, io = M.basis.labels[int(k)]
                key = tuple((tuple(j2[l] for l, _ in ends[s]), n[s], io[s]) for s in (x, y)) + tuple(n[z] for z in range(x + 1, y))
                first.setdefault((t,) + key, int(k))
        idx = sorted(set(base) | set(first.values()))
    else:
        idx = base
    return idx if limit is None else idx[: int(limit)]


def install():
    from . import terms, verify

    verify.pattern_cover = pattern_cover
    verify.data_patterns = data_patterns
    if getattr(terms, "_p4_installed", False):
        return
    bt, bs = terms.build_term, terms.build_step

    def build_term(name, Lx, kind, index, theta, g2, m=None, variant="general"):
        if variant == "m7":
            tc = bt(name, Lx, kind, index, theta, g2, m, "compressed")
            tc.meta["m7"] = None
            return tc
        return bt(name, Lx, kind, index, theta, g2, m, variant)

    def build_step(name, Lx, theta, g2, m=None, variant="general"):
        if variant == "m7":
            step = bs(name, Lx, theta, g2, m, "compressed")
            for tc in step:
                tc.meta["m7"] = None
            return step
        return bs(name, Lx, theta, g2, m, variant)

    terms.build_term, terms.build_step, terms._p4_installed = build_term, build_step, True
