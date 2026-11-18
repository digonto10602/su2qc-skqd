import itertools, numpy as np, sys
from common import *
from chains import get_chains
from v2lib import emitP
from qiskit.quantum_info import Operator
c = ctxs()[1]; weak, strong = get_chains(c)
chains = [[w[0], w[1], w[2]] for w in weak] + [list(strong[0]) + list(strong[1])]
codes = sorted({x for ch in chains for x in ch})


def phases(fill):
    b = c.new_builder(); fill(b); U = Operator(b.circuit()).data
    out = {}
    for s in codes:
        col = U[:, s]; k = int(np.argmax(abs(col))); out[s] = (k & 127, int(round(np.angle(col[k]) / (np.pi / 2))) % 4)
    return out


def ref_fill(b):
    emitP(b, 0)
    an = b.alloc(1)[0]
    b.x(1); b.x(3); b.rccx(1, 3, an); b.x(1); b.x(3)
    b.cz(1, 4); b.cz(6, 4); b.ccz(an, 6, 4)
    b.x(1); b.x(3); b.rccx(1, 3, an); b.x(1); b.x(3)
    b.free([an])


ref = phases(lambda b: emitP(b, 0))
edges = [(ch[0], s) for ch in chains for s in ch[1:]]
X = {s: np.array([(ref[s][0] >> w) & 1 for w in range(7)]) for s in codes}
DX = np.array([X[s] - X[s0] for s0, s in edges])
lin = np.array(list(itertools.product(range(4), repeat=7)))
LD = (lin @ DX.T) % 4
linset = {}
for i, row in enumerate(map(tuple, LD.tolist())): linset.setdefault(row, i)
pairs = list(itertools.combinations(range(7), 2))
ci = {s: i for i, s in enumerate(codes)}
QD = np.array([[X[s][i] * X[s][j] - X[s0][i] * X[s0][j] for (i, j) in pairs] for s0, s in edges])
MAXP = int(sys.argv[1]) if len(sys.argv) > 1 else 3


def solve(dvec):
    best = None
    for npairs in range(0, MAXP + 1):
        if best and best[0] <= npairs: break
        for sel in itertools.combinations(range(len(pairs)), npairs):
            for coefs in itertools.product((2, 1, 3), repeat=npairs):
                cost = sum(1 if q == 2 else 2 for q in coefs)
                if best and cost >= best[0]: continue
                e = np.zeros(len(edges), int)
                for k, q in zip(sel, coefs): e = e + q * QD[:, k]
                need = tuple(((dvec - e) % 4).tolist())
                if need in linset:
                    best = (cost, [(pairs[k], q) for k, q in zip(sel, coefs)], lin[linset[need]].tolist())
    return best


for mask in range(64):
    ph = phases(lambda b: emitP(b, mask))
    assert all(ph[s][0] == ref[s][0] for s in codes)
    dvec = np.array([((ref[s][1] - ref[s0][1]) - (ph[s][1] - ph[s0][1])) % 4 for s0, s in edges])
    r = solve(dvec)
    nt = bin(mask).count('1')
    if r: print(mask, nt, 'save/side', 3 * nt - r[0], r, flush=True)
    else: print(mask, nt, 'none', flush=True)
