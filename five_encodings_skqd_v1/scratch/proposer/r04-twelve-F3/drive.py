import sys, itertools, time, numpy as np
sys.path.insert(0, '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3')
from fr import *
FOLD_L = [('cx', 0, 1), ('cx', 0, 5), ('ccx', 1, 1, 5, 1, 0), ('cch', 1, 1, 6, 1, 0),
          ('cx', 0, 5), ('cx', 1, 6), ('cx', 6, 0)]
FOLD_R = [('z', 4), ('cx', 3, 2), ('cx', 3, 4), ('ccx', 2, 1, 4, 1, 3), ('cch', 2, 1, 7, 1, 3),
          ('cx', 3, 4), ('cx', 2, 7), ('cx', 7, 3)]
CORE = [('cx', 0, 3), ('cx', 1, 2), ('cch', 3, 1, 2, 0, 0), ('ccx', 1, 0, 3, 0, 0), ('cx', 1, 0), ('cx', 1, 3)]
KILL = [('rccx', 0, 1, 2, 0, 7), ('rccx', 5, 0, 6, 0, 0)]
OPS = [('cx', 6, 7)] + FOLD_L + FOLD_R + CORE + KILL
TOFI = [i for i, o in enumerate(OPS) if o[0] in ('ccx', 'cch', 'rccx')]
OPT = {'ccx': ['ccx', 'rccx', 'rccx2', 'rel4', 'rel4c'], 'cch': ['ccx', 'rel4', 'rel4c'], 'rccx': ['rccx', 'rccx2', 'rel4', 'rel4c', 'ccx']}

def kinds_of(assign):
    k = [None] * len(OPS)
    for i, a in zip(TOFI, assign): k[i] = a
    return k

def analyze(assign, ops=OPS):
    kinds = kinds_of(assign)
    Ve = frame_U(ops, [exact_kind(o) for o in ops])
    tr = track(ops, kinds)
    nv = tr['nv']
    bright, erows, diffs, lam = end_constraints(tr['Phi'], Ve, nv)
    rows = tr['rows'] + erows
    A = np.array([r[:nv] for r in rows]); b = np.array([(-r[nv]) % 8 for r in rows])
    sol = solve_z8(A, b)
    return sol, tr, bright, diffs, lam

if __name__ == '__main__':
    t0 = time.time()
    ex = tuple(OPS[i][0] if OPS[i][0] != 'cch' else 'ccx' for i in TOFI)
    ex = tuple('ccx' if OPS[i][0] != 'rccx' else 'rccx' for i in TOFI)
    sol, tr, bright, diffs, lam = analyze(ex)
    print('exact+kills', sol is not None, len(tr['rows']), time.time() - t0)

def phases_from(x, var):
    ph = {}
    for key, j in var.items():
        if key[0] == 't' and x[j] % 8:
            ph.setdefault(key[1], []).append((key[2], int(x[j] % 8)))
    return ph

def verify(assign, x, var, ops=OPS):
    kinds = kinds_of(assign)
    V = frame_U(ops, [k if k else None for k in kinds], phases_from(x, var))
    lam, bad, occ = pivot(V)
    if bad > 1e-9: return None
    big = max(lam.values(), key=abs); a = cmath.phase(big)
    lam = {s: v * cmath.exp(-1j * a) for s, v in lam.items()}
    if max(abs(v.imag) for v in lam.values()) > 1e-9: return None
    return lam

def frame_cost(assign, ops=OPS):
    kinds = kinds_of(assign)
    return sum(op_cx(o, k) for o, k in zip(ops, kinds))

def run_all(limit_cost=99):
    out = []
    for assign in itertools.product(*[OPT[OPS[i][0]] for i in TOFI]):
        c = frame_cost(assign)
        if c > limit_cost: continue
        sol, tr, bright, diffs, lam = analyze(assign)
        if sol is None: continue
        x0, gens = sol
        # sign space
        sig0 = [int((d[:tr['nv']] @ x0 + d[tr['nv']]) % 8) for d in diffs]
        out.append((c, assign, len(gens)))
    return out
