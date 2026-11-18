"""SUMMARY: canon-gadget: per-link transcoder (V3 parity CX, sqrt3 intertwiner fix, Q=Px^Py) to a canonical (L,vx,vy,Px,Q) register, then one Clifford+CH frame per Q-sector with a Walsh-sparse X_L pivot rotation; verified at emission time, seed fallback
"""
import itertools
import math

import numpy as np

FAMILY = "F3"
PARENT = None

# ----------------------------------------------------------------------------------------------
# tiny state-vector simulator on a set of columns (qubit w = bit w of the basis index)
# ----------------------------------------------------------------------------------------------
_H = np.array([[1, 1], [1, -1]], dtype=complex) / math.sqrt(2)
_X = np.array([[0, 1], [1, 0]], dtype=complex)
_Z = np.diag([1, -1]).astype(complex)
_S = np.diag([1, 1j])
_SDG = np.diag([1, -1j])


def _ry(a):
    c, s = math.cos(a / 2), math.sin(a / 2)
    return np.array([[c, -s], [s, c]], dtype=complex)


def _rz(a):
    return np.diag([np.exp(-0.5j * a), np.exp(0.5j * a)])


# relative-phase Toffoli (qiskit RCCXGate), index bits (c1, c2, t) = bits (0, 1, 2)
def _rccx_mat():
    # RCCX = H(t) T(t) CX(c2,t) Tdg(t) CX(c1,t) T(t) CX(c2,t) Tdg(t) H(t)
    seq = [("h", 2), ("t", 2), ("cx", 1, 2), ("tdg", 2), ("cx", 0, 2), ("t", 2), ("cx", 1, 2), ("tdg", 2), ("h", 2)]
    U = np.eye(8, dtype=complex)
    T = np.diag([1, np.exp(0.25j * math.pi)])
    TD = np.diag([1, np.exp(-0.25j * math.pi)])
    for op in seq:
        M = np.zeros((8, 8), dtype=complex)
        for i in range(8):
            if op[0] in ("h", "t", "tdg"):
                q = op[1]
                g = {"h": _H, "t": T, "tdg": TD}[op[0]]
                b = (i >> q) & 1
                for nb in (0, 1):
                    M[(i & ~(1 << q)) | (nb << q), i] += g[nb, b]
            else:
                c, t = op[1], op[2]
                j = i ^ (1 << t) if (i >> c) & 1 else i
                M[j, i] = 1
        U = M @ U
    return U


_RCCX = _rccx_mat()
_CCX = np.eye(8, dtype=complex)
_CCX[[3, 7]] = _CCX[[7, 3]]


def _one(state, n, U, q):
    psi = state.reshape([2] * n + [-1])
    ax = n - 1 - q
    psi = np.moveaxis(np.tensordot(U, psi, axes=([1], [ax])), 0, ax)
    return psi.reshape(2 ** n, -1)


def _ctrl(state, n, U, c, t):
    psi = state.reshape([2] * n + [-1]).copy()
    ac, at = n - 1 - c, n - 1 - t
    idx = [slice(None)] * psi.ndim
    idx[ac] = 1
    idx = tuple(idx)
    sub = psi[idx]
    tax = at - (1 if at > ac else 0)
    sub = np.moveaxis(np.tensordot(U, sub, axes=([1], [tax])), 0, tax)
    psi[idx] = sub
    return psi.reshape(2 ** n, -1)


def _mat3(state, n, M, q):
    k = len(q)
    psi = state.reshape([2] * n + [-1])
    ax = [n - 1 - w for w in q]
    T = M.reshape([2] * (2 * k))
    in_axes = [2 * k - 1 - i for i in range(k)]
    psi = np.tensordot(T, psi, axes=(in_axes, ax))
    rem = [a for a in range(n + 1) if a not in ax]
    perm = [None] * (n + 1)
    for i in range(k):
        perm[ax[i]] = k - 1 - i
    for j, a in enumerate(rem):
        perm[a] = k + j
    psi = np.transpose(psi, perm)
    return psi.reshape(2 ** n, -1)


def _apply(state, n, op):
    nm = op[0]
    if nm == "h":
        return _one(state, n, _H, op[1])
    if nm == "x":
        return _one(state, n, _X, op[1])
    if nm == "z":
        return _one(state, n, _Z, op[1])
    if nm == "s":
        return _one(state, n, _S, op[1])
    if nm == "sdg":
        return _one(state, n, _SDG, op[1])
    if nm == "ry":
        return _one(state, n, _ry(op[2]), op[1])
    if nm == "rz":
        return _one(state, n, _rz(op[2]), op[1])
    if nm == "cx":
        return _ctrl(state, n, _X, op[1], op[2])
    if nm == "cz":
        return _ctrl(state, n, _Z, op[1], op[2])
    if nm == "ch":
        return _ctrl(state, n, _H, op[1], op[2])
    if nm == "rccx":
        return _mat3(state, n, _RCCX, [op[1], op[2], op[3]])
    if nm == "ccx":
        return _mat3(state, n, _CCX, [op[1], op[2], op[3]])
    if nm == "rccxdg":
        return _mat3(state, n, _RCCX.conj().T, [op[1], op[2], op[3]])
    raise ValueError(nm)


def _run(ops, n, state):
    for op in ops:
        state = _apply(state, n, op)
    return state


def _inv(ops):
    out = []
    for op in reversed(ops):
        nm = op[0]
        if nm == "s":
            out.append(("sdg", op[1]))
        elif nm == "sdg":
            out.append(("s", op[1]))
        elif nm in ("ry", "rz"):
            out.append((nm, op[1], -op[2]))
        elif nm == "rccx":
            out.append(("rccxdg",) + tuple(op[1:]))
        elif nm == "rccxdg":
            out.append(("rccx",) + tuple(op[1:]))
        else:
            out.append(op)
    return out


def _qubits(op):
    nm = op[0]
    if nm in ("h", "x", "z", "s", "sdg", "ry", "rz"):
        return (op[1],)
    if nm in ("cx", "cz", "ch"):
        return (op[1], op[2])
    return (op[1], op[2], op[3])


_SELFINV = ("h", "x", "z", "cx", "cz", "ch", "ccx")


def _is_inverse(a, b):
    if a[0] in _SELFINV and a == b:
        return True
    pairs = {("s", "sdg"), ("sdg", "s"), ("rccx", "rccxdg"), ("rccxdg", "rccx")}
    if (a[0], b[0]) in pairs and a[1:] == b[1:]:
        return True
    if a[0] in ("cz",) and b[0] == "cz" and set(a[1:]) == set(b[1:]):
        return True
    return False


def _peephole(ops):
    ops = list(ops)
    changed = True
    while changed:
        changed = False
        i = 0
        while i < len(ops):
            qa = set(_qubits(ops[i]))
            j = i + 1
            while j < len(ops):
                qb = set(_qubits(ops[j]))
                if qb & qa:
                    if _is_inverse(ops[i], ops[j]):
                        del ops[j]
                        del ops[i]
                        changed = True
                    break
                j += 1
            if changed:
                break
            i += 1
    return ops


def _cx_cost(ops):
    c = 0
    for op in ops:
        if op[0] in ("cx", "cz", "ch"):
            c += 1
        elif op[0] in ("rccx", "rccxdg"):
            c += 3
        elif op[0] == "ccx":
            c += 6
    return c


def _rot_count(ops):
    return sum(1 for op in ops if op[0] in ("ry", "rz"))


