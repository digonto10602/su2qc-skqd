#!/usr/bin/env python3
"""Line-by-line Python port of Qiskit Aer 0.15.1's cache-blocking transpiler pass plus the qubit-map bookkeeping of the
chunk executor, used to PREDICT what `save_amplitudes` returns under cache blocking.

Sources ported (qiskit-aer tag 0.15.1, identical in 0.17.2):
  src/transpile/cacheblocking.hpp           optimize_circuit, block_circuit, add_ops, define_blocked_qubits, can_block,
                                            can_reorder, target_qubits, is_blockable_operation, is_diagonal_op,
                                            restore_qubits_order, insert_swap
  src/simulators/parallel_state_executor.hpp
      apply_ops_chunks  (single process: every "swap_chunk" goes to apply_chunk_swap)
      apply_chunk_swap  line 1141: std::swap(qubit_map_[q0], qubit_map_[q1])      <- executor map update
      mapped_index      lines 392-402: bit i of the requested index -> bit qubit_map_[i]
  src/simulators/statevector/statevector_executor.hpp
      apply_save_amplitudes lines 800-845: reads state at mapped_index(int_params[i]); op.qubits is NOT used.

Not ported (not reached by the circuits studied here): split_pauli / split_op (no "pauli" gates, no density-matrix reset),
kraus / initialize branches (none present), MPI multi-chunk swaps (single process: distributed_proc_bits_ = 0, so the
multi-swap branch at parallel_state_executor.hpp:786-799 is never taken).  A NotImplementedError is raised if one of
these ops appears.

An op is a dict {"name": str, "qubits": [int,...], "diag": bool (optional)}; the op type is derived from the name as
Aer names them in the fusion_verbose output ("unitary" -> matrix, "diagonal" -> diagonal_matrix, "measure",
"save_amplitudes", ... everything else -> gate).
"""
import copy

import numpy as np

NONGATE = {"unitary": "matrix", "diagonal": "diagonal_matrix", "multiplexer": "multiplexer", "superop": "superop",
           "measure": "measure", "reset": "reset", "save_amplitudes": "save_amps",
           "save_amplitudes_sq": "save_amps_sq", "save_amplitudes_squared": "save_amps_sq",
           "save_density_matrix": "save_densmat", "bfunc": "bfunc", "kraus": "kraus", "initialize": "initialize",
           "barrier": "barrier", "save_statevector": "save_state", "save_statevector_dict": "save_statevec_dict",
           "begin_blocking": "sim_op", "end_blocking": "sim_op"}
BLOCKABLE = {"gate", "matrix", "diagonal_matrix", "multiplexer", "superop"}
DIAG_GATES = {"u1", "z", "s", "sdg", "t", "tdg"}


def optype(op):
    return NONGATE.get(op["name"], "gate")


def is_blockable(op):                     # cacheblocking.hpp:505-518 (statevector: no density-matrix reset)
    return optype(op) in BLOCKABLE


def is_diagonal(op):                      # cacheblocking.hpp:741-765
    t = optype(op)
    if t == "gate":
        return op["name"] in DIAG_GATES
    if t == "matrix":
        return bool(op.get("diag", False))
    return t == "diagonal_matrix"


def is_cross(op):                         # cacheblocking.hpp:714-739
    if is_diagonal(op):
        return False
    t = optype(op)
    if t == "gate":
        if op["name"] == "swap":
            return True
        if op["name"] == "pauli":
            return False
        if len(op["qubits"]) > 1:
            return True
    elif t in ("matrix", "multiplexer", "superop"):
        if len(op["qubits"]) > 1:
            return True
    return t == "kraus"


def targets(op):                          # cacheblocking.hpp:767-785
    q = op["qubits"]
    if optype(op) == "gate":
        swap = "swap" in op["name"]
        if op["name"][0] == "c" or op["name"].startswith("mc"):
            t = []
            if swap:
                t.append(q[-2])
            t.append(q[-1])
            return t
        return list(q)
    return list(q)


class CacheBlockingModel:
    def __init__(self, n, block_bits, sample_measure=True, restore_qubit_map=False):
        self.n = n
        self.B = block_bits
        self.sample_measure = sample_measure      # True on the measurement-sampling path (parallel_state_executor:424)
        self.restore_map = restore_qubit_map      # only set by the AerState controller (state_controller.hpp:1588)

    # ------------------------------------------------------------------ transpiler
    def optimize(self, ops):
        ops = copy.deepcopy(ops)
        max_params = 1
        for op in ops:
            if is_blockable(op) and is_cross(op):
                max_params = max(max_params, len(targets(op)))
        if self.B < max_params:
            self.B = max_params
        if self.B >= self.n:
            return None
        self.qmap = list(range(self.n))       # qubitMap_: logical -> physical
        self.qsw = list(range(self.n))        # qubitSwapped_: physical -> logical
        return self.block_circuit(ops)

    def block_circuit(self, ops):             # cacheblocking.hpp:385-418
        out, queue, qnext = [], [], []
        cross = False
        self.add_ops(ops, out, queue, True, cross)
        while queue:
            nadd = self.add_ops(queue, out, qnext, False, cross)
            queue, qnext = qnext, []
            if nadd == 0:
                if queue and not cross:
                    cross = True
                    continue
                break
            cross = False
        if queue:
            raise RuntimeError("blocking failed (queue not empty)")
        if self.restore_map:
            self.restore_qubits_order(out)
        return out

    def define_blocked(self, ops, blocked):   # cacheblocking.hpp:298-333 (crossQubitOnly is unused there)
        for op in ops:
            if len(blocked) >= self.B:
                break
            nq = len(blocked)
            add = [t for t in targets(op) if t not in blocked[:nq]]
            if len(add) + nq <= self.B:
                blocked.extend(add)

    def can_block(self, op, blocked):         # cacheblocking.hpp:335-358
        t = targets(op)
        if len(t) > self.B:
            return False
        return all(x in blocked for x in t)

    def can_reorder(self, op, waiting):       # cacheblocking.hpp:360-383
        if not is_blockable(op):
            return False
        for w in waiting:
            if is_blockable(w):
                if set(op["qubits"]) & set(w["qubits"]):
                    return False
            else:
                return False
        return True

    @staticmethod
    def sim_op(name, qubits):
        return {"name": name, "qubits": list(qubits)}

    def add_ops(self, ops, out, queue, first, cross_only):   # cacheblocking.hpp:520-712, doSwap = true
        B, n = self.B, self.n
        qmap, qsw = self.qmap, self.qsw
        blocked = []
        if first:
            blocked = list(range(B))
        else:
            self.define_blocked(ops, blocked)
            if cross_only and len(blocked) < B:
                self.define_blocked(ops, blocked)
        pos_begin = len(out)
        added = 0
        nq = len(blocked)
        swap = [n] * nq
        mapped = [False] * B
        for i in range(nq):
            for j in range(B):
                if blocked[i] == qsw[j]:
                    swap[i] = j
                    mapped[j] = True
                    break
        for i in range(nq):
            if swap[i] == n:
                for j in range(B):
                    if not mapped[j]:
                        swap[i] = j
                        mapped[j] = True
                        break
        for i in range(nq):
            if qsw[swap[i]] != blocked[i]:
                if not first:
                    out.append({"name": "swap_chunk", "qubits": [swap[i], qmap[blocked[i]]]})
                j = qmap[blocked[i]]
                qmap[qsw[swap[i]]] = j
                qmap[blocked[i]] = swap[i]
                qsw[j] = qsw[swap[i]]
                qsw[swap[i]] = blocked[i]
        out.append(self.sim_op("begin_blocking", blocked))
        end_inserted = False
        for op in ops:
            t = optype(op)
            if is_blockable(op):
                if not end_inserted:
                    if is_diagonal(op) or self.can_block(op, blocked):
                        if self.can_reorder(op, queue):
                            op["qubits"] = [qmap[q] for q in op["qubits"]]
                            out.append(op)
                            added += 1
                            continue
                    elif op["name"] == "pauli" or t == "reset":
                        raise NotImplementedError("pauli / reset splitting not ported")
            else:
                if len(queue) == 0:
                    restore = False
                    if t in ("kraus", "initialize"):
                        raise NotImplementedError(t)
                    elif self.sample_measure and t == "measure":
                        restore = True
                    elif t not in ("measure", "reset", "save_amps", "save_amps_sq", "save_densmat", "bfunc"):
                        if op["name"] != "density_matrix":
                            restore = True
                    if added > 0 and not end_inserted:
                        out.append(self.sim_op("end_blocking", blocked))
                    elif not end_inserted:
                        out.pop()
                    if restore:
                        self.restore_qubits_order(out)
                    op["qubits"] = [qmap[q] for q in op["qubits"]]
                    out.append(op)
                    added += 1
                    end_inserted = True
                    continue
            queue.append(op)
        if not end_inserted:
            if added > 0:
                out.append(self.sim_op("end_blocking", blocked))
            else:
                del out[pos_begin:]
        return added

    def restore_qubits_order(self, ops):      # cacheblocking.hpp:420-503
        B, n = self.B, self.n
        qmap, qsw = self.qmap, self.qsw
        n_in = 0
        for i in range(B):
            if qmap[i] != i and qmap[i] < B:
                if n_in == 0:
                    if ops[-1]["name"] == "end_blocking":
                        ops.pop()
                        n_in = 1
                    else:
                        ops.append(self.sim_op("begin_blocking", qmap))
                ops.append({"name": "swap", "qubits": [i, qmap[i]]})
                j = qmap[i]
                qmap[qsw[i]] = j
                qmap[i] = i
                qsw[j] = qsw[i]
                qsw[i] = i
                n_in += 1
        for i in range(B):
            if qmap[i] != i:
                j = qmap[qmap[i]]
                if j != i and j < B:
                    if n_in == 0:
                        if ops[-1]["name"] == "end_blocking":
                            ops.pop()
                            n_in = 1
                        else:
                            ops.append(self.sim_op("begin_blocking", qmap))
                    ops.append({"name": "swap", "qubits": [i, j]})
                    qmap[qsw[i]] = j
                    qmap[qsw[j]] = i
                    qsw[j], qsw[i] = qsw[i], qsw[j]
                    n_in += 1
        if n_in > 0:
            ops.append(self.sim_op("end_blocking", qmap))
        while True:
            count = 0
            for i in range(n):
                if qmap[i] != i:
                    ops.append({"name": "swap_chunk", "qubits": [i, qmap[i]]})
                    j = qmap[i]
                    qmap[qsw[i]] = j
                    qmap[i] = i
                    qsw[j] = qsw[i]
                    qsw[i] = i
                    count += 1
            if count == 0:
                break


def execute_maps(out, n):
    """Walk the blocked op list like ParallelStateExecutor::apply_ops_chunks and return, for every save op, the
    executor's qubit_map_ (updated only by swap_chunk, as apply_chunk_swap does) and the TRUE layout (logical ->
    physical position, updated by every chunk swap and every in-chunk swap gate)."""
    exec_map = list(range(n))
    layout = list(range(n))           # logical -> physical
    inv = list(range(n))              # physical -> logical
    saves = []
    for op in out:
        nm = op["name"]
        if nm in ("swap_chunk", "swap"):
            p, q = op["qubits"]
            if nm == "swap_chunk":
                exec_map[p], exec_map[q] = exec_map[q], exec_map[p]   # parallel_state_executor.hpp:1141
            a, b = inv[p], inv[q]
            layout[a], layout[b] = q, p
            inv[p], inv[q] = b, a
        elif nm.startswith("save_"):
            saves.append({"name": nm, "exec_map": list(exec_map), "layout": list(layout),
                          "op_qubits": list(op["qubits"])})
    return saves


def permute_bits(x, perm):
    """Integer(s) x with bit i moved to bit perm[i]."""
    x = np.asarray(x, dtype=np.int64)
    y = np.zeros_like(x)
    for i, p in enumerate(perm):
        y |= ((x >> i) & 1) << p
    return y


def predict_readback(psi_of, idx, save):
    """What Aer returns for save_amplitudes(idx): the physical state read at mapped_index(idx) (executor map), where
    physical position y holds the logical amplitude psi[layout^{-1}(y)].  psi_of(z) returns logical amplitudes."""
    layout = save["layout"]
    inv = [0] * len(layout)
    for l, p in enumerate(layout):
        inv[p] = l
    y = permute_bits(idx, save["exec_map"])
    z = permute_bits(y, inv)
    return psi_of(z), z


def ops_from_fusion_verbose(output_ops):
    """Aer fusion_verbose output ops -> model ops (diagonal flag for 'unitary' from the exact off-diagonal zeros,
    Utils::is_diagonal(mat, 0.0) as in cacheblocking.hpp:756)."""
    res = []
    for o in output_ops:
        d = {"name": o["name"], "qubits": list(o.get("qubits", []))}
        if o["name"] == "unitary":
            m = np.asarray(o["mats"][0], dtype=float)
            m = m[..., 0] + 1j * m[..., 1]
            d["diag"] = bool(np.all(m[~np.eye(m.shape[0], dtype=bool)] == 0))
        res.append(d)
    return res


def ops_from_qiskit(qc):
    """Unfused op list of a qiskit circuit in Aer naming (only for circuits below the fusion threshold or with
    fusion_enable=False).  Unitaries are checked for exact diagonality like Aer."""
    res = []
    for inst in qc.data:
        nm = inst.operation.name
        q = [qc.find_bit(b).index for b in inst.qubits]
        d = {"name": nm, "qubits": q}
        if nm == "unitary":
            m = np.asarray(inst.operation.to_matrix())
            d["diag"] = bool(np.all(m[~np.eye(m.shape[0], dtype=bool)] == 0))
        res.append(d)
    return res
