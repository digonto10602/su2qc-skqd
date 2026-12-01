"""Workstream A trajectory engine: the existing sparse Pauli-trajectory engine (2x4_compression_using_ai_v1/noise/src/
traj_sparse.py, validated against Aer to 2.7e-12) with two speed-ups that do not change the sampled distribution:

(a) fault-free shots in bulk.  Each shot is fault-free with probability P0 = prod_e (1 - p_e) over the model's error
    locations e (the base engine's events).  The flag "fault-free" is drawn per shot (Bernoulli(P0), i.e. the number
    of fault-free shots is Binomial(N, P0) and their positions are uniform); all fault-free shots are sampled in one
    vectorized draw from the exact clean output distribution (|amp|^2 of the clean final state).  A faulty shot draws
    its fault set from the model conditioned on at least one fault: the first faulty location i with probability
    p_i prod_{j<i}(1 - p_j) / (1 - P0), every later location independently with p_j, the Pauli of each faulty
    location from its channel as the base engine does.  This is the same joint distribution as the base engine's
    "draw every location independently".
(b) restart from the clean trajectory: a faulty shot restarts from the cached clean state at the last checkpoint
    before its first fault (the base engine already does this every 400 gates; here the spacing is chosen from a
    memory budget, and checkpoints are kept as compact (idx, amp) arrays).
Readout: classical bit flips on the data qubits only (bits 0..n_data-1); ancilla wires are not measured.

Per shot it returns the same quantities as noise/scripts/skqd_sample.py (post-readout data string, number of faults,
TV_pre over the sector codewords, sector weight w, pre-readout reference probability) plus anc: whether the pre-readout
string had a non-zero ancilla bit (diagnostic).
"""
from __future__ import annotations

import math

import numpy as np

import noise_models as nm
import traj_sparse as ts


class FastEngine(ts.Engine):

    def __init__(self, gates, n_wires, n_data, device, checkpoint_every=400, ck_budget_bytes=None):
        self.n_data = int(n_data)
        self._ck_every = int(checkpoint_every)
        self._ck_budget = ck_budget_bytes
        super().__init__(gates, n_wires, device, checkpoint_every=self._ck_every)
        if ck_budget_bytes is not None:
            self._thin_checkpoints(ck_budget_bytes)
        lp = np.log1p(-np.clip(self.ev_p, 0, 1 - 1e-300))
        self.logP0 = float(lp.sum())
        self.P0 = math.exp(self.logP0)
        # first-fault distribution q_i = p_i prod_{j<i}(1 - p_j), normalised by 1 - P0 (cumulative, for searchsorted)
        pre = np.concatenate([[0.0], np.cumsum(lp)[:-1]])
        q = self.ev_p * np.exp(pre)
        self.q_cum = np.cumsum(q) / q.sum() if q.sum() > 0 else q
        self.ev_labels = [[lab for lab, _ in e[3]] for e in self.events]
        self.ev_lab_p = [np.array([p for _, p in e[3]]) / sum(p for _, p in e[3]) for e in self.events]
        c = self.clean
        c.to_sparse()
        self.clean_pr = np.abs(c.amp) ** 2

    def checkpoint_bytes(self):
        return int(sum(s.idx.nbytes + s.amp.nbytes for s in self.ck.values()))

    def _thin_checkpoints(self, budget):
        keys = sorted(self.ck)
        step = 1
        while step < len(keys):
            kept = [k for i, k in enumerate(keys) if i % step == 0]
            if sum(self.ck[k].idx.nbytes + self.ck[k].amp.nbytes for k in kept) <= budget:
                break
            step *= 2
        kept = set(k for i, k in enumerate(keys) if i % step == 0)
        self.ck = {k: v for k, v in self.ck.items() if k in kept}

    # ------------------------------------------------------------------ fault sampling (conditional on >= 1 fault)
    def sample_faults_given_one(self, rng):
        i = int(np.searchsorted(self.q_cum, rng.random() * self.q_cum[-1], side="right"))
        i = min(i, len(self.events) - 1)
        while self.ev_p[i] <= 0:           # never: q_i = 0 when p_i = 0 (guard for float edge cases)
            i += 1
        rest = np.nonzero(rng.random(len(self.events) - i - 1) < self.ev_p[i + 1:])[0] + i + 1
        out = []
        for e_i in [i] + list(rest):
            pos, qs, kind, _ = self.events[e_i]
            labs = self.ev_labels[e_i]
            lab = labs[rng.choice(len(labs), p=self.ev_lab_p[e_i])]
            out.append((pos, qs, kind, lab))
        return out
