import math, itertools
import numpy as np
import lib

_CL = {'h': np.array([[1, 1], [1, -1]], complex) / math.sqrt(2), 's': np.diag([1, 1j]), 'sdg': np.diag([1, -1j]),
       'z': np.diag([1, -1]).astype(complex), 'x': np.array([[0, 1], [1, 0]], complex)}

def _key(U):
    k = np.argmax(np.abs(U.ravel()) > 1e-9)
    ph = U.ravel()[k] / abs(U.ravel()[k])
    V = U / ph
    return tuple(np.round(V.ravel().real, 6)) + tuple(np.round(V.ravel().imag, 6))

def _table():
    tab = {_key(np.eye(2, dtype=complex)): ()}
    frontier = [((), np.eye(2, dtype=complex))]
    while frontier:
        nf = []
        for w, U in frontier:
            for g in ('h', 's', 'sdg', 'z', 'x'):
                V = _CL[g] @ U
                k = _key(V)
                if k not in tab:
                    tab[k] = w + (g,)
                    nf.append((w + (g,), V))
        frontier = nf
    return tab

_TAB = _table()

def basic(ops):
    """my op list -> basic gate list; Ry chains in the Y frame V'^dag Ry V' = Rz with V' = H Sdg H"""
    out = []
    frame = set()
    def close(w):
        if w in frame:
            out.extend([('h', w), ('sdg', w), ('h', w)])
            frame.discard(w)
    for o in lib._lower(ops):
        nm = o[0]
        if nm == 'ry':
            t = o[2]
            if t not in frame:
                out.extend([('h', t), ('s', t), ('h', t)])
                frame.add(t)
            out.append(('rz', o[1], t))
            continue
        if nm == 'cx':
            close(o[1])
            out.append(o)       # target may stay in the frame (V'^dag X V' = X)
            continue
        ws = [x for x in o[1:] if isinstance(x, (int, np.integer))] if nm not in ('rz', 'ph') else [o[2]]
        for w in ws:
            close(w)
        out.append(o)
    for w in sorted(frame):
        close(w)
    # normalise single-qubit diagonals: rz with pi/4 multiples, ph
    res = []
    for o in out:
        if o[0] == 'rz':
            k = o[1] / (math.pi / 4)
            if abs(k - round(k)) < 1e-12:
                res += [(g, o[2]) for g in _PH[int(round(k)) % 8]]
            else:
                res.append(o)
        elif o[0] == 'ph':
            res += [(g, o[2]) for g in _PH[o[1] % 8]]
        else:
            res.append(o)
    return peep(res)

_PH = {0: [], 1: ['t'], 2: ['s'], 3: ['s', 't'], 4: ['z'], 5: ['z', 't'], 6: ['sdg'], 7: ['tdg']}

def peep(ops):
    out = []
    pend = {}
    def flush(w):
        seq = pend.pop(w, [])
        if not seq:
            return
        U = np.eye(2, dtype=complex)
        for g in seq:
            U = _CL[g] @ U
        word = _TAB[_key(U)]
        out.extend([(g, w) for g in word])
    for o in ops:
        if o[0] in _CL:
            pend.setdefault(o[1], []).append(o[0])
            continue
        ws = [o[2]] if o[0] == 'rz' else [x for x in o[1:]]
        for w in ws:
            flush(w)
        out.append(o)
    for w in list(pend):
        flush(w)
    return out
