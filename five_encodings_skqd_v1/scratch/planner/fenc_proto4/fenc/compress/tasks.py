"""Prototype of `fenc.compress.tasks` (plan 003 section 4.3, plan 004).  Only twelve-hop and spinnet-hop are prototyped.
Plan 004: a case knows its lattice terms in both modes (`case.lattice`); the evaluator runs them in mode "full" only."""
from __future__ import annotations

import functools
import types

import numpy as np

from .. import ks
from ..codecs import get_codec

TASKS = ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")
THETAS = (0.37, -0.91, 1.7)          # nominal angle and two alternates (skeleton check)
TOL = 1e-10
EPS_T = 1e-6
MAX_WIRES = 62


class Case:
    """One circuit a program must build: key, n_data, the local target and (full mode) the lattice term it is checked on."""

    def __init__(self, task, key, n_data, fields, local, baseline, lattice=None):
        self.task, self.key, self.n_data = task, key, int(n_data)
        self._fields, self._local, self._baseline, self.lattice = fields, local, baseline, lattice

    def local(self):
        """(states int64[n], h complex[n, n]): the circuit must equal exp(-i theta h) on these local basis states."""
        return self._local()

    def context(self, theta: float):
        from su2plaq.compress.builder import Builder

        states, h = self.local()
        ctx = types.SimpleNamespace(task=self.task, case=self.key, n_data=self.n_data, theta=float(theta),
                                    states=np.array(states, dtype=np.int64), h=np.array(h, dtype=complex), **self._fields)
        ctx.new_builder = lambda: Builder(n_qubits=self.n_data)
        ctx.baseline = lambda theta=None: self._baseline(float(ctx.theta if theta is None else theta))
        return ctx


@functools.lru_cache(maxsize=None)
def _twelve_local(eta):
    from ..terms.twelve_hop_structured import _local_problem

    states, T = _local_problem()
    K = -0.5 * complex(eta) * T
    return states, K + K.conj().T


def _lower(qc):
    from su2plaq.metrics.logical import lower

    return lower(qc)


def _twelve_cases(mode):
    from ..terms.twelve_hop_structured import hop_core

    out = []
    etas = (("eta=i", 1j),) if mode == "trial" else (("eta=i", 1j), ("eta=+1", 1.0 + 0j), ("eta=-1", -1.0 + 0j))
    for key, eta in etas:
        lattice = []
        for Lx in (2, 3):
            lat = ks.model(Lx).lat
            lattice += [(Lx, l) for l in range(lat.n_links) if abs(complex(lat.eta(l)) - eta) < 1e-12]
        out.append(Case("twelve-hop", key, 7, dict(eta=eta, wires=dict(x0=0, x1=1, y0=2, y1=3, qmp=4, qm=5, qj=6)),
                        functools.partial(_twelve_local, eta), lambda th, eta=eta: _lower(hop_core(eta, th)), lattice))
    return out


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
            sup, _s, _h = _spinnet_local(Lx, l)
            x, y, d = M.lat.links[l]
            wire = {q: i for i, q in enumerate(sup)}
            roles = dict(link=wire[l], direction=d,
                         x=dict(vertex=wire[codec.dedup.vertex_qubit(x)], links=[wire[q] for q in codec.dedup.link_qubits(x)]),
                         y=dict(vertex=wire[codec.dedup.vertex_qubit(y)], links=[wire[q] for q in codec.dedup.link_qubits(y)]),
                         between=[[wire[q] for q in codec.dedup.link_qubits(z)] for z in range(x + 1, y)])
            out.append(Case("spinnet-hop", f"2x{Lx}-hop{l}", len(sup), dict(Lx=Lx, link=l, support=list(sup), roles=roles),
                            lambda Lx=Lx, l=l: _spinnet_local(Lx, l)[1:],
                            lambda th, Lx=Lx, l=l: _lower(build_term("spinnet", Lx, "hop", l, th, 4.0).circuit),
                            [(Lx, l)]))
    return out


class Task:
    def __init__(self, id, encoding, cases, aggregate):
        self.id, self.encoding, self._cases, self.aggregate = id, encoding, cases, aggregate
        self.tol, self.eps, self.max_wires, self.thetas = TOL, EPS_T, MAX_WIRES, THETAS

    def cases(self, mode="trial"):
        if mode not in ("trial", "full"):
            raise ValueError(mode)
        return self._cases(mode)


def get(task_id: str) -> Task:
    if task_id == "twelve-hop":
        return Task(task_id, "twelve", _twelve_cases, "max")
    if task_id == "spinnet-hop":
        return Task(task_id, "spinnet", _spinnet_cases, "sum")
    if task_id in TASKS:
        raise NotImplementedError(f"task {task_id}: not prototyped")
    raise ValueError(f"unknown task {task_id!r}; known: {TASKS}")
