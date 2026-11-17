"""Tasks of the compression loop (plan 003 sections 3.3, 4.3; plan 004 sections 3.3, 4, 8.3; METHODS section 14).

A *task* is a family of circuits a proposer-written program has to build; a *case* is one circuit of it (one link, one eta, ...).  For a case the
program receives `ctx` (`Case.context(theta)`): the angle, the local basis states and the exact local generator, the wire roles, a builder and the
production circuit (`ctx.baseline`).  Implemented here: `twelve-hop`, `spinnet-hop` (plan 003 step 7.1).  The two LSH tasks raise
NotImplementedError until step 7.2; an unknown id is a ValueError (plan 004 section 8.3).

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
IMPLEMENTED = ("twelve-hop", "spinnet-hop")
THETAS = (0.37, -0.91, 1.7)          # nominal angle and two alternates (skeleton check, validity at three angles)
TOL = 1e-10
EPS_T = 1e-6
MAX_WIRES = 62
MODES = ("trial", "full")
G2, MASS = 4.0, 0.75                 # coupling and mass of the lattice run (the hopping term does not depend on either)
TWELVE_WIRES = {"x0": 0, "x1": 1, "y0": 2, "y1": 3, "qmp": 4, "qm": 5, "qj": 6}


class Case:
    """One circuit a program must build: `key`, `n_data`, the local target (`local()`), the lattice terms of mode "full" (`lattice`)."""

    def __init__(self, task, key, n_data, fields, local, baseline, lattice):
        self.task, self.key, self.n_data = task, key, int(n_data)
        self._fields, self._local, self._baseline, self.lattice = fields, local, baseline, list(lattice)

    def local(self):
        """(states int64[n], h complex[n, n]): the circuit must equal exp(-i theta h) on these local basis states (integer = bit w of wire w)."""
        return self._local()

    def context(self, theta: float):
        """What a program's `build(ctx)` receives."""
        from su2plaq.compress.builder import Builder

        states, h = self.local()
        ctx = types.SimpleNamespace(task=self.task, case=self.key, n_data=self.n_data, theta=float(theta),
                                    states=np.array(states, dtype=np.int64), h=np.array(h, dtype=complex), **self._fields)
        ctx.new_builder = lambda: Builder(n_qubits=self.n_data)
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


# ------------------------------------------------------------------------------------------------ tasks
class Task:
    """.id, .encoding, .tol, .eps, .max_wires, .thetas, .aggregate ("max" | "sum" over the cases), .cases(mode)."""

    def __init__(self, id, encoding, cases, aggregate):
        self.id, self.encoding, self._cases, self.aggregate = id, encoding, cases, aggregate
        self.tol, self.eps, self.max_wires, self.thetas = TOL, EPS_T, MAX_WIRES, THETAS

    def cases(self, mode="trial"):
        """Cases of the mode: "trial" (twelve-hop: eta = i; spinnet-hop: the links of 2x2 and 2x3) or "full" (all eta; the links of 2x2, 2x3, 2x4)."""
        if mode not in MODES:
            raise ValueError(f"unknown mode {mode!r}; modes = {MODES}")
        return self._cases(mode)


def get(task_id: str) -> Task:
    """The task object; ValueError (message names TASKS) for an unknown id; NotImplementedError for the LSH tasks until plan 003 step 7.2."""
    if task_id not in TASKS:
        raise ValueError(f"unknown task id {task_id!r}; fenc.compress.tasks.TASKS = {TASKS}")
    if task_id == "twelve-hop":
        return Task(task_id, "twelve", _twelve_cases, "max")
    if task_id == "spinnet-hop":
        return Task(task_id, "spinnet", _spinnet_cases, "sum")
    raise NotImplementedError(f"fenc.compress.tasks.get({task_id!r}): plan 003 step 7.2")
