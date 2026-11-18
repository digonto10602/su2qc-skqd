from common import *
import numpy as np
def system(ops, S, comps, cent):
    pos, ph = PAR.trace(ops, S)
    ph = (ph + PAR.landing_phase(pos[-1])) % 8
    names = [(p, w) for p in range(len(pos)) for w in range(7)]
    Ac = np.array([2 * PAR.bit(pos[p], w) for p, w in names]).T
    rows = []; rhs = []; srow = []
    for ci, comp in enumerate(comps):
        s0 = comp[0]
        for s in comp[1:]:
            sv = [0] * len(comps); sv[ci] = 4 * ((s in cent) - (s0 in cent))
            rows.append(Ac[s] - Ac[s0]); srow.append(sv); rhs.append(-(ph[s] - ph[s0]))
    return np.array(rows) % 8, np.array(srow) % 8, np.array(rhs) % 8
def sign_set(A, Sg, r, fixed0=None):
    """all sign vectors s in {0,1}^n (with s[0] = fixed0 if given) with A k = r - Sg s solvable."""
    n = Sg.shape[1]
    out = []
    def rec(pref):
        # feasibility with prefix fixed and rest free
        k = len(pref)
        rr = (r - Sg[:, :k] @ np.array(pref, dtype=np.int64)) % 8 if k else r
        M = np.concatenate([A, Sg[:, k:]], axis=1) if k < n else A
        if PAR.solve_mod8(M, rr) is None: return
        if k == n: out.append(tuple(pref)); return
        for v in (0, 1):
            if k == 0 and fixed0 is not None and v != fixed0: continue
            rec(pref + [v])
    rec([])
    return out

KPH = {'rccx': (2, 4), 'rccxc': (6, 4), 'rel4': (6, 0), 'rel4c': (2, 0), 'ccx': (0, 0)}
KCOST = {'rccx': 3, 'rccxc': 3, 'rel4': 4, 'rel4c': 4, 'ccx': 6}
def trace2(ops, S):
    codes = np.array(S, dtype=np.int64); pos = [codes.copy()]; ph = np.zeros(len(codes), dtype=np.int64)
    bit = PAR.bit
    for op in ops:
        if op[0] == 'cx':
            codes = codes ^ (bit(codes, op[1]) << op[2])
        elif op[0] == 'cs':
            ph = (ph + 2 * op[3] * bit(codes, op[1]) * bit(codes, op[2])) % 8
        elif op[0] == 'cp8':
            ph = (ph + op[3] * bit(codes, op[1]) * bit(codes, op[2])) % 8
        else:
            _, c1, p1, c2, p2, t, kd = op
            a = bit(codes, c1) ^ (1 - p1); b = bit(codes, c2) ^ (1 - p2); tb = bit(codes, t)
            k1, k2 = KPH[kd]
            ph = (ph + k1 * a * b + k2 * a * tb) % 8
            codes = codes ^ ((a & b) << t)
        pos.append(codes.copy())
    return pos, ph
def system2(ops, S, comps, cent, odd=False):
    pos, ph = trace2(ops, S)
    ph = (ph + PAR.landing_phase(pos[-1])) % 8
    names = [(p, w) for p in range(len(pos)) for w in range(7)]
    c = 1 if odd else 2
    Ac = np.array([c * PAR.bit(pos[p], w) for p, w in names]).T
    rows = []; rhs = []; srow = []
    for ci, comp in enumerate(comps):
        s0 = comp[0]
        for s in comp[1:]:
            sv = [0] * len(comps); sv[ci] = 4 * ((s in cent) - (s0 in cent))
            rows.append(Ac[s] - Ac[s0]); srow.append(sv); rhs.append(-(ph[s] - ph[s0]))
    return np.array(rows) % 8, np.array(srow) % 8, np.array(rhs) % 8, names
