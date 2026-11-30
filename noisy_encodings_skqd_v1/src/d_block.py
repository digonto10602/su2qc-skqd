"""Workstream D: term-block ("register-local") exact sparse trajectory engine.

Why.  The m7 circuits are a sequence of TERMS (prepare, diagonal, hops, plaquettes), each acting on a small register
(<= 16 wires including the shared ancillas).  Gate by gate, a term opens a transient superposition on its own register:
if the global state has R distinct configurations of the other wires ("rest") and the term's register goes through a
transient of T local strings, the gate-by-gate simulator stores about R x T strings (twelve 2x3 plaquette: ~1e6),
although the state before and after the term is small (~1e4).

Exact remedy.  For a term (block) b acting on the wires W_b (w = |W_b|), the global state is
    |psi> = sum_r |r>_rest (x) v_r,     v_r = sum_l a_{r,l} |l>_W,
and the block's unitary U_b acts on the second factor only:
    U_b |psi> = sum_r |r> (x) sum_l a_{r,l} U_b|l>.
So only the COLUMNS U_b|l> for the distinct local inputs l that occur are needed.  They are computed by running the
block's own gates (remapped to local wires 0..w-1) with the package's exact sparse simulator on all those columns at
once (column c is carried as the label bits c << w above the w local bits, so one sparse state holds every column), and
the output is the sparse product S (rest x columns) @ M (columns x 2^w).  The transient of the term is paid once per
distinct local input, never per rest configuration.  The arithmetic is the same linear algebra in a different order;
the only truncation is the engine's own: amplitudes |a| < TAU = 1e-12 are dropped after every block and the dropped
norm is accumulated and reported (as traj_sparse.Engine does every 32 gates).

Faults.  The device model is traj_sparse.ir_events (identical events, probabilities and Pauli labels).  An event at
position p is applied after IR gate floor(p) (the base engine's rule: p = i - 0.5 before gate i, p = i or i + 0.25
after gate i).  A Pauli on wires of the block it falls in is inserted into that block's local gate list (the faulty
block's columns are recomputed with the insertion); a Pauli on wires outside the block commutes with the rest of the
block and is applied to the global state right after the block.

Clean-state checkpoints are kept at every block boundary, so a faulty trajectory starts at the block that contains its
first fault.
"""
from __future__ import annotations

import math
import time

import numpy as np
import scipy.sparse as sp

import traj_sparse as ts
from skqd.sparse_sim import SparseState, apply_ir

TAU = ts.TAU
COL_EVERY = 8
DEP_TABLE_MAX = 20
COL_TAU = 1e-14     # column entries (unit-norm columns) below this are rounding residues; dropped norm is bounded


# ------------------------------------------------------------------------------------------------ blocks
def _match(seg, t):
    if len(seg) != len(t):
        return False
    for (a, qa, pa), (b, qb, pb) in zip(seg, t):
        if a != b or list(qa) != list(qb):
            return False
        if pa is not None or pb is not None:
            if pa is None or pb is None:
                return False
            if not np.allclose(np.asarray(pa, dtype=complex), np.asarray(pb, dtype=complex), atol=1e-13):
                return False
    return True


def blocks_from_terms(ir, term_irs, info=None):
    """(start, stop) ranges of `ir` (the in-order IR of the whole circuit, the list the engine runs) for the given
    per-term IR lists (global wire numbers, gphase entries removed).

    A block partition never changes the result (any split of the gate list into consecutive pieces is exact); it only
    decides the cost.  Rule: at the current offset, a term whose rebuilt IR equals the circuit's gates gate for gate
    takes exactly those gates ("exact"); otherwise ("support") the term takes the longest run of gates whose wires lie
    in the term's wire set (a rebuilt term can differ gate-wise from the cached circuit when a compression program
    returns an equivalent circuit with another gate order).  Every gate is assigned; AssertionError otherwise.
    `info` (a dict) receives the per-term rule used."""
    off = 1 if (ir and ir[0][0] == "gphase") else 0
    out, rules = [], []
    for j, t in enumerate(term_irs):
        L = len(t)
        if _match(ir[off:off + L], t):
            out.append((off, off + L))
            rules.append("exact")
            off += L
            continue
        ws = {q for g in t for q in g[1]}
        e = off
        while e < len(ir) and set(ir[e][1]) <= ws:
            e += 1
        if j == len(term_irs) - 1:
            e = len(ir)
        if e > off:
            out.append((off, e))
        rules.append("support")
        off = e
    if off != len(ir):
        raise AssertionError(f"terms cover {off} of {len(ir)} IR gates")
    if out and ir and ir[0][0] == "gphase":
        out[0] = (0, out[0][1])                     # the global phase rides with the first block
    if info is not None:
        info["rules"] = rules
    return out


def split_blocks(ir, blocks, wmax):
    """Split any block with more than `wmax` wires greedily into consecutive pieces of <= wmax wires."""
    out = []
    for s, e in blocks:
        cur, ws = s, set()
        for i in range(s, e):
            q = set(ir[i][1])
            if len(ws | q) > wmax and i > cur:
                out.append((cur, i))
                cur, ws = i, set()
            ws |= q
        out.append((cur, e))
    return out


# ------------------------------------------------------------------------------------------------ engine
class BlockEngine:
    """Exact trajectories of one IR circuit by term blocks (see module docstring)."""

    def __init__(self, gates, n, device, blocks, events=None, tau=None, col_cache_max=40_000_000, _clone=None):
        self.gates, self.n, self.device = gates, int(n), device
        self.tau = TAU if tau is None else float(tau)
        self.col_cache_max = int(col_cache_max)
        if events is None:
            self.events, self.budget = ts.ir_events(gates, n, device)
        else:
            self.events, self.budget = events
        self.ev_pos = np.array([e[0] for e in self.events])
        self.ev_p = np.array([sum(p for _, p in e[3]) for e in self.events])
        self.blocks = list(blocks)
        self.bw = []          # per block: sorted global wires
        self.bir = []         # per block: IR with local wires
        self.dep = []         # per block: local int -> global bit pattern
        self.gate_block = np.zeros(len(gates), dtype=np.int64)
        for b, (s, e) in enumerate(self.blocks):
            ws = sorted({q for g in gates[s:e] for q in g[1]})
            pos = {q: j for j, q in enumerate(ws)}
            self.bw.append(ws)
            self.bir.append([(nm, [pos[q] for q in qs], par) for nm, qs, par in gates[s:e]])
            w = len(ws)
            if w <= DEP_TABLE_MAX:
                loc = np.arange(1 << w, dtype=np.int64)
                dep = np.zeros(1 << w, dtype=np.int64)
                for j, q in enumerate(ws):
                    dep |= ((loc >> j) & 1) << q
                self.dep.append(dep)
            else:
                self.dep.append(None)
            self.gate_block[s:e] = b
        self.col_cache = [dict() for _ in self.blocks]
        self.col_cache_entries = 0
        self.stats = {"col_sims": 0, "col_sim_s": 0.0, "combine_s": 0.0, "cache_clears": 0}
        if _clone is not None:                       # same circuit and blocks, other device: share clean results
            self.col_cache, self.ck, self.clean = _clone.col_cache, _clone.ck, _clone.clean
            self.clean_bound, self.clean_trace, self.clean_s = _clone.clean_bound, _clone.clean_trace, _clone.clean_s
            self.col_cache_entries = _clone.col_cache_entries
            return
        t0 = time.time()
        idx = np.array([0], dtype=np.int64)
        amp = np.array([1.0 + 0j])
        self.ck = []          # clean state before block b
        self.clean_bound = 0.0
        self.clean_trace = []
        for b in range(len(self.blocks)):
            self.ck.append((idx, amp))
            idx, amp, d, info = self.apply_block(b, idx, amp, [])
            self.clean_bound += d
            self.clean_trace.append(info)
        self.clean = (idx, amp)
        self.clean_s = time.time() - t0

    # -------------------------------------------------------------- one block
    def _columns(self, b, cols, inserts):
        """{l: (local idx, amp)} of U_b|l> for the local inputs `cols`, with Pauli insertions [(slot, ir)] (slot =
        local gate index after which the IR is applied; -1 = before the first gate).  Clean columns are cached."""
        cache = self.col_cache[b] if not inserts else {}
        out = {}
        todo = [int(l) for l in cols if int(l) not in cache]
        if todo:
            t0 = time.time()
            w = len(self.bw[b])
            nb = max(1, int(math.ceil(math.log2(len(todo) + 1))))
            if w + nb > 62:
                raise ValueError("too many columns for one sparse state")
            st = SparseState(w + nb, idx=np.sort(np.array([l | (c << w) for c, l in enumerate(todo)], dtype=np.int64)),
                             amp=np.ones(len(todo), dtype=complex))
            # the sort above keeps (l | c << w) order = column order since c is in the high bits
            ir = self.bir[b]
            ins = sorted(inserts, key=lambda x: x[0])
            j = 0
            while j < len(ins) and ins[j][0] < 0:
                apply_ir(st, ins[j][1]); j += 1
            dnorm = np.zeros(len(todo))                  # per column: sum over prune events of the dropped norm

            def prune():
                st.to_sparse()
                small = np.abs(st.amp) < COL_TAU
                if small.any():
                    dn2 = np.bincount(st.idx[small] >> w, weights=np.abs(st.amp[small]) ** 2, minlength=len(todo))
                    dnorm[:] += np.sqrt(dn2[:len(todo)])
                    st.idx, st.amp = st.idx[~small], st.amp[~small]

            for i, g in enumerate(ir):
                apply_ir(st, [g])
                while j < len(ins) and ins[j][0] == i:
                    apply_ir(st, ins[j][1]); j += 1
                if i % COL_EVERY == COL_EVERY - 1:
                    prune()
            prune()
            ci = st.idx >> w
            keep = np.ones(st.idx.size, dtype=bool)
            li = st.idx[keep] & ((1 << w) - 1)
            am = st.amp[keep]
            o = np.argsort(ci, kind="stable")
            ci, li, am = ci[o], li[o], am[o]
            bounds = np.searchsorted(ci, np.arange(len(todo) + 1))
            if not inserts and self.col_cache_entries + li.size > self.col_cache_max:
                for d in self.col_cache:                 # memory cap: forget every cached column (recomputed on demand)
                    d.clear()
                self.col_cache_entries = 0
                self.stats["cache_clears"] += 1
            for c, l in enumerate(todo):
                cache[l] = (li[bounds[c]:bounds[c + 1]], am[bounds[c]:bounds[c + 1]], float(dnorm[c]) ** 2)
            if not inserts:
                self.col_cache_entries += int(li.size)
            self.stats["col_sims"] += len(todo)
            self.stats["col_sim_s"] += time.time() - t0
        for l in cols:
            out[int(l)] = cache[int(l)]
        return out

    def _deposit(self, b, loc):
        if self.dep[b] is not None:
            return self.dep[b][loc]
        g = np.zeros(loc.size, dtype=np.int64)
        for j, q in enumerate(self.bw[b]):
            g |= ((loc >> j) & 1) << q
        return g

    def apply_block(self, b, idx, amp, inserts):
        """Apply block b (with local insertions) to the sparse global state (sorted idx, amp)."""
        ws = self.bw[b]
        w = len(ws)
        wmask = 0
        for q in ws:
            wmask |= 1 << q
        loc = np.zeros(idx.size, dtype=np.int64)
        for j, q in enumerate(ws):
            loc |= ((idx >> q) & 1) << j
        rest = idx & ~np.int64(wmask)
        ru, rinv = np.unique(rest, return_inverse=True)
        lu, linv = np.unique(loc, return_inverse=True)
        t_blk = time.time() - 0.0
        cols = self._columns(b, lu, inserts)
        t0 = time.time()
        # M: (n_cols x 2^w) CSR from the column vectors
        indptr = np.zeros(len(lu) + 1, dtype=np.int64)
        for c, l in enumerate(lu):
            indptr[c + 1] = indptr[c] + cols[int(l)][0].size
        # error of the dropped column entries: || sum_r |r> sum_l a_rl d_l || <= ||psi|| sqrt(sum_l |d_l|^2)
        col_bound = math.sqrt(sum(cols[int(l)][2] for l in lu))
        if indptr[-1] == 0:
            return np.zeros(0, np.int64), np.zeros(0, complex), math.sqrt(float(np.sum(np.abs(amp) ** 2))), {}
        ind = np.concatenate([cols[int(l)][0] for l in lu])
        dat = np.concatenate([cols[int(l)][1] for l in lu])
        uo, ind_c = np.unique(ind, return_inverse=True)      # compact output-local index (w may be large)
        M = sp.csr_matrix((dat, ind_c.ravel(), indptr), shape=(len(lu), len(uo)))
        S = sp.csr_matrix((amp, (rinv.ravel(), linv.ravel())), shape=(len(ru), len(lu)))
        O = (S @ M).tocoo()
        a = O.data
        keep = np.abs(a) >= self.tau
        dropn = math.sqrt(float(np.sum(np.abs(a[~keep]) ** 2))) + col_bound
        nidx = ru[O.row[keep]] | self._deposit(b, uo[O.col[keep]])
        namp = a[keep]
        o = np.argsort(nidx)
        nidx, namp = nidx[o], namp[o]
        self.stats["combine_s"] += time.time() - t0
        info = {"in": int(idx.size), "rest": int(len(ru)), "cols": int(len(lu)), "out_nnz_raw": int(a.size),
                "out": int(nidx.size), "w": w, "s": round(time.time() - t_blk, 4), "drop": dropn}
        return nidx, namp, dropn, info

    # -------------------------------------------------------------- trajectories
    @staticmethod
    def slot(pos):
        return int(math.floor(pos + 1e-9)) if pos >= 0 else -1

    def trajectory(self, faults, trace=None, push=False):
        """(idx, amp, dropped_norm_bound, n_faults, out_xflip) of the final state for the fault list
        [(pos, qubits, kind, label)] (the format of traj_sparse.Engine.sample_faults).  push=True first moves every
        fault forward through the gates that map it to a Pauli (d_push, exact); faults that pass the end become the
        output bit flip out_xflip (the X part; the Z part is a phase)."""
        xout = 0
        if push and faults:
            import d_push
            faults, xout = d_push.push_faults(self.gates, faults)
        if not faults:
            idx, amp = self.clean
            return idx, amp, self.clean_bound, 0, xout
        fl = sorted(faults, key=lambda f: f[0])
        slots = [self.slot(f[0]) for f in fl]
        fb = [int(self.gate_block[max(s, 0)]) if s >= 0 else 0 for s in slots]
        b0 = min(fb)
        idx, amp = self.ck[b0]
        bound = 0.0
        for b in range(b0, len(self.blocks)):
            s0 = self.blocks[b][0]
            ws = set(self.bw[b])
            local, after = [], []
            for f, s, bb in zip(fl, slots, fb):
                if bb != b:
                    continue
                pos, qs, kind, lab = f
                if set(qs) <= ws:
                    loc = {q: j for j, q in enumerate(self.bw[b])}
                    local.append((s - s0 if s >= 0 else -1, ts._pauli_ir(lab, [loc[q] for q in qs])))
                elif not (set(qs) & ws):
                    after.append(ts._pauli_ir(lab, list(qs)))
                else:
                    raise AssertionError(f"fault on {qs} straddles block {b} wires")
            idx, amp, d, info = self.apply_block(b, idx, amp, local)
            bound += d
            if after:
                st = SparseState(self.n, idx=idx, amp=amp)
                for g in after:
                    apply_ir(st, g)
                st.to_sparse()
                idx, amp = st.idx, st.amp
            if trace is not None:
                trace.append(info)
        # the clean prefix's drops are bounded by the clean run's total (conservative, as the base engine)
        return idx, amp, bound + self.clean_bound, len(fl), xout

    def for_device(self, device):
        """The same circuit under another device model, sharing the clean run and the column cache."""
        return BlockEngine(self.gates, self.n, device, self.blocks, tau=self.tau, col_cache_max=self.col_cache_max,
                           _clone=self)

    # -------------------------------------------------------------- fault sampling (conditional on >= 1 fault)
    def _fault_tables(self):
        if not hasattr(self, "_q_cum"):
            lp = np.log1p(-np.clip(self.ev_p, 0, 1 - 1e-300))
            self.P0 = float(math.exp(lp.sum()))
            pre = np.concatenate([[0.0], np.cumsum(lp)[:-1]])
            q = self.ev_p * np.exp(pre)
            self._q_cum = np.cumsum(q)
        return self._q_cum

    def sample_faults_given_one(self, rng):
        """Fault list conditioned on >= 1 fault (the joint law of independent locations; same as a_engine.FastEngine):
        first faulty location i with prob p_i prod_{j<i}(1-p_j) / (1-P0), later locations independently."""
        qc = self._fault_tables()
        i = int(np.searchsorted(qc, rng.random() * qc[-1], side="right"))
        i = min(i, len(self.events) - 1)
        while self.ev_p[i] <= 0:
            i += 1
        rest = np.nonzero(rng.random(len(self.events) - i - 1) < self.ev_p[i + 1:])[0] + i + 1
        out = []
        for e_i in [i] + list(rest):
            pos, qs, kind, plist = self.events[e_i]
            pr = np.array([p for _, p in plist])
            lab = plist[rng.choice(len(plist), p=pr / pr.sum())][0]
            out.append((pos, qs, kind, lab))
        return out


def sample_string(idx, amp, n_data, rng, p10, p01, xflip=0):
    """One measured data string from the state (idx, amp): Born rule (renormalised after pruning), the output bit
    flip xflip of faults pushed past the end, then readout flips P(1|0) = p10, P(0|1) = p01."""
    pr = np.abs(amp) ** 2
    c = np.cumsum(pr)
    j = int(np.searchsorted(c, rng.random() * c[-1], side="right"))
    s = (int(idx[min(j, idx.size - 1)]) ^ int(xflip)) & ((1 << n_data) - 1)
    bits = (s >> np.arange(n_data)) & 1
    u = rng.random(n_data)
    flip = np.where(bits == 0, u < p10, u < p01)
    return int(np.sum((bits ^ flip).astype(np.int64) << np.arange(n_data)))
