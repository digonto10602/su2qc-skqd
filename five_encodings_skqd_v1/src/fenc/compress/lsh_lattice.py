"""Lattice runs of the two LSH tasks (plan 004 section 3.3; plan 003 section 4.3).

`lsh-transcoder` (task-level: the program supplies the corner and the interior site map, the lattice is assembled from both):
  (i)  the lattice transcoder T assembled from the program's site maps (`fenc.terms.lsh.transcoder_from_site_maps`: every site map, then the
       link-copy CX), applied to EVERY LSH code word of both sectors 2B = 0, 2 at 2x2, 2x3 (trial) and 2x2, 2x3, 2x4 (full); the expected output is
       the spin-network code word of the same label with spin-network qubit q on the register wire `spin_wire[q]` of the production plan and 0
       elsewhere, up to ONE global phase (the error measure of METHODS section 8);
  (ii) every hopping and plaquette term of variant "compressed" rebuilt with those site maps (`fenc.terms.lsh.build_term(..., site_maps=...)`) at
       theta = the task's first angle, g^2 = 4, m = 0.75, through `fenc.verify.term_error` on `fenc.verify.pattern_cover`.
`lsh-diag`: the program's circuit of the lattice as the diagonal term, `fenc.verify.term_error` on `verify.pattern_cover(..., "diag", ...)` = every
code word of both sectors, at the first angle's (g^2, m) (this is `evaluate._lattice_rows`, shared with the other per-case tasks).
"""
from __future__ import annotations

import types

import numpy as np

from .. import sim, verify
from ..codecs import get_codec
from . import tasks as T


def _sector_indices(Lx):
    from .. import ks

    M = ks.model(Lx)
    return [int(k) for t in (0, 2) for k in M.basis.sector(t)]


def transcoder_error(Lx, site_maps, tc=None):
    """(n_columns, error): the lattice transcoder of the program's site maps on every LSH code word of both sectors against the spin-network code
    word on the wires of the production plan (one global phase, `fenc.verify.column_errors`)."""
    from ..terms import lsh

    codec, spin = get_codec("lsh", Lx), get_codec("spinnet", Lx)
    tc = lsh.transcoder_from_site_maps(Lx, site_maps) if tc is None else tc
    spin_wire = lsh._plan(Lx, None, True)["spin"]
    idx = _sector_indices(Lx)
    ins = np.array([int(codec.encode(k)[0][0]) for k in idx], dtype=np.int64)
    outs = np.zeros(len(idx), dtype=np.int64)
    for c, k in enumerate(idx):
        sk = int(spin.encode(k)[0][0])
        for q in range(spin.n_qubits):
            if (sk >> q) & 1:
                outs[c] |= 1 << spin_wire[q]
    n = len(idx)
    K, C, A, slack = sim.apply(types.SimpleNamespace(circuit=tc.circuit, qubits=list(tc.qubits), n_anc=tc.n_anc, meta={}), ins,
                               np.arange(n, dtype=np.int64), np.ones(n, dtype=complex), n)
    err, _phi = verify.column_errors((K, C, A), (outs, np.arange(n, dtype=np.int64), np.ones(n, dtype=complex)), n, slack)
    return n, float(err)


def site_maps_of(circuits):
    """{"corner": qc, "interior": qc} from the evaluator's {case key: circuit} of the two cases."""
    return {"corner": circuits["corner"], "interior": circuits["interior"]}


def transcoder_terms(circuits, theta, mode, g2=T.G2, m=T.MASS):
    """The embedded lattice terms of `lsh-transcoder` built from the program's circuits: [{case, encoding, Lx, kind, index, theta, g2, m, tc}] with
    kind "transcoder" (the lattice transcoder; index 0), then "hop" and "plaq" terms of variant "compressed", per lattice."""
    from ..terms import lsh

    maps = site_maps_of(circuits)
    out = []
    for Lx in T.transcoder_lattices(mode):
        codec = get_codec("lsh", Lx)
        out.append(dict(case="all", encoding="lsh", Lx=Lx, kind="transcoder", index=0, theta=theta, g2=g2, m=m,
                        tc=lsh.transcoder_from_site_maps(Lx, maps)))
        for kind, n in (("hop", codec.n_links), ("plaq", len(codec.lat.plaquettes))):
            for i in range(n):
                out.append(dict(case="all", encoding="lsh", Lx=Lx, kind=kind, index=i, theta=theta, g2=g2, m=m,
                                tc=lsh.build_term(Lx, kind, i, theta, g2, m, "compressed", maps)))
    return out


def check_term(t):
    """The lattice record of one embedded term of `transcoder_terms` (cover "pattern")."""
    Lx, kind, i, tc = t["Lx"], t["kind"], t["index"], t["tc"]
    codec = get_codec("lsh", Lx)
    if kind == "transcoder":
        n, err = transcoder_error(Lx, None, tc)
        return dict(case=t["case"], encoding="lsh", Lx=Lx, term="transcoder", theta=t["theta"], cover="pattern", n_columns=n, n_label_cover=n,
                    error=err)
    cols = verify.pattern_cover(codec, tc, Lx, kind, i, (0, 2))
    err = verify.term_error(codec, tc, Lx, kind, i, t["theta"], t["g2"], t["m"], cols)
    return dict(case=t["case"], encoding="lsh", Lx=Lx, term=f"{kind}{i}", theta=t["theta"], cover="pattern", n_columns=len(cols),
                n_label_cover=len(verify.local_cover(Lx, kind, i, (0, 2))), error=float(err))
