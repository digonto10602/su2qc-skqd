"""Tasks of the compression loop (plan 003 sections 3.3, 4.3; plan 004 sections 3.3, 4, 8.3; METHODS section 14).

A *task* is a family of circuits a proposer-written program has to build; a *case* is one circuit of it (one link, one eta, ...).  For a case the
program receives `ctx` (`Case.context(theta)`): the angle, the local basis states and the exact local generator, the wire roles, a builder and the
production circuit (`ctx.baseline`).  Implemented: `twelve-hop`, `spinnet-hop` (plan 003 step 7.1), `lsh-transcoder`, `lsh-diag` (step 7.2);
an unknown id is a ValueError (plan 004 section 8.3).

Two kinds of case.  kind "h": the circuit must equal exp(-i theta h) on the local basis states (`case.local() -> (states, h)`).  kind "target":
the circuit must map each input basis state to amps[c] times an output basis state (`case.target(theta) -> (inputs, outputs, V)` with V = the
monomial amplitudes complex[n]; the same error measure with V in place of exp(-i theta h)) -- the site maps of the LSH transcoder (V = 1: a
permutation of the valid codes) and the LSH diagonal (outputs = inputs, V = exp(-i theta H_bb)).  A task whose lattice run needs the circuits of
ALL its cases together (`lsh-transcoder`: the lattice transcoder is assembled from the corner and the interior map) has `task_level_lattice`.

Pattern completeness (plan 004 section 3.3): `case.local()` returns basis states that show every bit pattern a physical state of the sectors
2B = 0, 2 shows on the case's wires -- spinnet-hop: `skqd.circuits_ir.localize` (every pattern of the support shown by a code word of the whole
basis); twelve-hop: the 80 valid local codes.  `case.lattice` lists the lattice terms (Lx, link) that mode "full" runs on `verify.pattern_cover`.
"""
from __future__ import annotations

import functools
import types

import numpy as np

from .. import ks
from ..codecs import get_codec

TASKS = ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")
IMPLEMENTED = ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")
THETAS = (0.37, -0.91, 1.7)          # nominal angle and two alternates (skeleton check, validity at three angles)
TOL = 1e-10
EPS_T = 1e-6
MAX_WIRES = 62
MODES = ("trial", "full")
G2, MASS = 4.0, 0.75                 # coupling and mass of the lattice run (the hopping term does not depend on either)
# lsh-diag: the three "angles" (theta, g^2, m) of plan 003 section 4.3; the angle theta selects its coupling and mass
DIAG_POINTS = {THETAS[0]: (4.0, 0.75), THETAS[1]: (2.0, 0.375), THETAS[2]: (4.0, 0.75)}
TWELVE_WIRES = {"x0": 0, "x1": 1, "y0": 2, "y1": 3, "qmp": 4, "qm": 5, "qj": 6}


class Case:
    """One circuit a program must build: `key`, `n_data`, the local target (`local()`), the lattice terms of mode "full" (`lattice`)."""

    def __init__(self, task, key, n_data, fields, local, baseline, lattice, target=None, fields_of=None, baseline_ctx=False):
        self.task, self.key, self.n_data = task, key, int(n_data)
        self._fields, self._local, self._baseline, self.lattice = fields, local, baseline, list(lattice)
        self._target, self._fields_of, self._baseline_ctx = target, fields_of, baseline_ctx
        self.kind = "target" if target is not None else "h"

    def local(self):
        """kind "h": (states int64[n], h complex[n, n]): the circuit must equal exp(-i theta h) on these local basis states (integer = bit w of wire w)."""
        if self._local is None:
            raise TypeError(f"case {self.key} of {self.task} is a target case: use .target(theta)")
        return self._local()

    def target(self, theta: float):
        """kind "target": (inputs int64[n], outputs int64[n], V complex[n]): the circuit must map |inputs[c]> to V[c] |outputs[c]> up to one global phase."""
        if self._target is None:
            raise TypeError(f"case {self.key} of {self.task} is a local-generator case: use .local()")
        inputs, outputs, amps = self._target(float(theta))
        return np.asarray(inputs, dtype=np.int64), np.asarray(outputs, dtype=np.int64), np.asarray(amps, dtype=complex)

    def context(self, theta: float):
        """What a program's `build(ctx)` receives."""
        from su2plaq.compress.builder import Builder

        theta = float(theta)
        fields = dict(self._fields)
        if self._fields_of is not None:
            fields.update(self._fields_of(theta))
        if self.kind == "h":
            states, h = self.local()
            fields.update(states=np.array(states, dtype=np.int64), h=np.array(h, dtype=complex))
        else:
            inputs, outputs, amps = self.target(theta)
            fields.update(states=inputs, outputs=outputs, amps=amps)
        ctx = types.SimpleNamespace(task=self.task, case=self.key, n_data=self.n_data, theta=theta, **fields)
        ctx.new_builder = lambda: Builder(n_qubits=self.n_data)
        if self._baseline_ctx:                                   # the baseline depends on fields of the context (lsh-diag: g2, m)
            ctx.baseline = lambda theta=None: self._baseline(float(ctx.theta if theta is None else theta), ctx)
        else:
            ctx.baseline = lambda theta=None: self._baseline(float(ctx.theta if theta is None else theta))
        return ctx


def _lower(qc):
    from su2plaq.metrics.logical import lower

    return lower(qc)


# ------------------------------------------------------------------------------------------------ twelve-hop
@functools.lru_cache(maxsize=None)
def _twelve_local(eta):
    from ..terms.twelve_hop_structured import _local_problem

    states, T = _local_problem()
    K = -0.5 * complex(eta) * T
    return states, K + K.conj().T


def _twelve_cases(mode):
    from ..terms.twelve_hop_structured import hop_core

    etas = (("eta=i", 1j),) if mode == "trial" else (("eta=i", 1j), ("eta=+1", 1.0 + 0j), ("eta=-1", -1.0 + 0j))
    out = []
    for key, eta in etas:
        lattice = []
        for Lx in (2, 3):
            lat = ks.model(Lx).lat
            lattice += [(Lx, l) for l in range(lat.n_links) if abs(complex(lat.eta(l)) - eta) < 1e-12]
        out.append(Case("twelve-hop", key, 7, dict(eta=eta, wires=dict(TWELVE_WIRES)), functools.partial(_twelve_local, eta),
                        lambda th, eta=eta: _lower(hop_core(eta, th)), lattice))
    return out


# ------------------------------------------------------------------------------------------------ spinnet-hop
@functools.lru_cache(maxsize=None)
def _spinnet_local(Lx, l):
    from skqd.circuits_ir import localize

    codec = get_codec("spinnet", Lx)
    M = ks.model(Lx)
    sup = sorted(int(q) for q in codec.dedup.support("hop", l))
    states, h, _pos = localize(M, M.terms.hop[l], sup, codec=codec.dedup)
    return sup, np.array([int(s) for s in states], dtype=np.int64), np.array(h, dtype=complex)


def _spinnet_cases(mode):
    from ..terms import build_term

    out = []
    for Lx in ((2, 3) if mode == "trial" else (2, 3, 4)):
        M = ks.model(Lx)
        codec = get_codec("spinnet", Lx)
        for l in range(M.lat.n_links):
            sup = _spinnet_local(Lx, l)[0]
            x, y, d = M.lat.links[l]
            wire = {q: i for i, q in enumerate(sup)}
            roles = dict(link=wire[l], direction=d,
                         x=dict(vertex=wire[codec.dedup.vertex_qubit(x)], links=[wire[q] for q in codec.dedup.link_qubits(x)]),
                         y=dict(vertex=wire[codec.dedup.vertex_qubit(y)], links=[wire[q] for q in codec.dedup.link_qubits(y)]),
                         between=[[wire[q] for q in codec.dedup.link_qubits(z)] for z in range(x + 1, y)])
            out.append(Case("spinnet-hop", f"2x{Lx}-hop{l}", len(sup), dict(Lx=Lx, link=l, support=list(sup), roles=roles),
                            lambda Lx=Lx, l=l: _spinnet_local(Lx, l)[1:],
                            lambda th, Lx=Lx, l=l: _lower(build_term("spinnet", Lx, "hop", l, th, G2).circuit), [(Lx, l)]))
    return out


# ------------------------------------------------------------------------------------------------ lsh-transcoder
@functools.lru_cache(maxsize=None)
def _transcoder_targets(kind):
    from ..terms import lsh

    codes = lsh.site_map_targets(kind)
    return (np.array([c for c, _ in codes], dtype=np.int64), np.array([w for _, w in codes], dtype=np.int64), [(int(c), int(w)) for c, w in codes])


def _transcoder_cases(mode):
    from ..terms import lsh

    out = []
    for kind in ("corner", "interior"):
        ins, outs, codes = _transcoder_targets(kind)
        out.append(Case("lsh-transcoder", kind, lsh.SITE_WIRES[kind], dict(kind=kind, codes=list(codes)), None,
                        lambda th, kind=kind: _lower(lsh.site_map_circuit(kind)), [],
                        target=lambda th, ins=ins, outs=outs: (ins, outs, np.ones(len(ins), dtype=complex))))
    return out


def transcoder_lattices(mode):
    """Lattices of the lattice runs of `lsh-transcoder`: "trial" 2x2, 2x3; "full" 2x2, 2x3, 2x4."""
    return (2, 3) if mode == "trial" else (2, 3, 4)


# ------------------------------------------------------------------------------------------------ lsh-diag
@functools.lru_cache(maxsize=None)
def _diag_inputs(Lx):
    """(sector basis indices of 2B = 0 then 2, their LSH code words as int64): every code word of the sectors of the lattice."""
    M = ks.model(Lx)
    codec = get_codec("lsh", Lx)
    idx = [int(k) for t in (0, 2) for k in M.basis.sector(t)]
    return idx, np.array([int(codec.encode(k)[0][0]) for k in idx], dtype=np.int64)


def diag_point(theta):
    """(g2, m) of the angle theta of `lsh-diag`; the study's first point for any other theta."""
    return DIAG_POINTS.get(float(theta), (G2, MASS))


def diag_target(Lx, theta, g2, m):
    """(inputs, outputs, V) of the LSH diagonal term: |code(b)> -> exp(-i theta H_bb) |code(b)> on every code word of the sectors 2B = 0, 2, with
    H_bb the diagonal of the `diag` group of `fenc.ks.groups(Lx, g2, m)` (m M + g^2/2 E, METHODS section 5)."""
    idx, ins = _diag_inputs(Lx)
    H = ks.groups(Lx, g2, m)[ks.group_names(Lx).index("diag")]
    d = np.asarray(H.diagonal()).real[np.asarray(idx)]
    return ins, ins, np.exp(-1j * float(theta) * d)


def _diag_cases(mode):
    from ..terms import build_term

    out = []
    for Lx in ((2, 3) if mode == "trial" else (2, 3, 4)):
        codec = get_codec("lsh", Lx)

        def fields_of(theta, Lx=Lx, codec=codec):
            g2, m = diag_point(theta)
            return dict(Lx=Lx, g2=g2, m=m, layout=codec.layout())

        out.append(Case("lsh-diag", f"2x{Lx}", codec.n_qubits, {}, None,
                        lambda th, ctx, Lx=Lx: _lower(build_term("lsh", Lx, "diag", 0, th, ctx.g2, ctx.m).circuit),
                        [(Lx, 0)], target=lambda th, Lx=Lx: diag_target(Lx, th, *diag_point(th)), fields_of=fields_of, baseline_ctx=True))
    return out


# ------------------------------------------------------------------------------------------------ tasks
class Task:
    """.id, .encoding, .tol, .eps, .max_wires, .thetas, .aggregate ("max" | "sum" over the cases), .cases(mode), .task_level_lattice."""

    def __init__(self, id, encoding, cases, aggregate, task_level_lattice=False):
        self.id, self.encoding, self._cases, self.aggregate = id, encoding, cases, aggregate
        self.tol, self.eps, self.max_wires, self.thetas = TOL, EPS_T, MAX_WIRES, THETAS
        self.task_level_lattice = task_level_lattice

    def cases(self, mode="trial"):
        """Cases of the mode: "trial" (twelve-hop: eta = i; spinnet-hop: the links of 2x2 and 2x3; lsh-transcoder: corner, interior; lsh-diag: 2x2,
        2x3) or "full" (all eta; the links of 2x2, 2x3, 2x4; ...; lsh-diag also 2x4)."""
        if mode not in MODES:
            raise ValueError(f"unknown mode {mode!r}; modes = {MODES}")
        return self._cases(mode)


def get(task_id: str) -> Task:
    """The task object; ValueError (message names TASKS) for an unknown id."""
    if task_id not in TASKS:
        raise ValueError(f"unknown task id {task_id!r}; fenc.compress.tasks.TASKS = {TASKS}")
    if task_id == "twelve-hop":
        return Task(task_id, "twelve", _twelve_cases, "max")
    if task_id == "spinnet-hop":
        return Task(task_id, "spinnet", _spinnet_cases, "sum")
    if task_id == "lsh-transcoder":
        return Task(task_id, "lsh", _transcoder_cases, "sum", task_level_lattice=True)
    return Task(task_id, "lsh", _diag_cases, "sum")
