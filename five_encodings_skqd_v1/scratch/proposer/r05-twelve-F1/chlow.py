import numpy as np, itertools
Hm = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
G = {'h': Hm, 's': np.diag([1, 1j]), 'sdg': np.diag([1, -1j]), 't': np.diag([1, np.exp(1j*np.pi/4)]),
     'tdg': np.diag([1, np.exp(-1j*np.pi/4)]), 'z': np.diag([1, -1]), 'x': np.array([[0, 1], [1, 0]])}
X = G['x']
def key(U):
    k = np.argmax(np.abs(U.flatten()) > 1e-6); U = U / (U.flatten()[k] / abs(U.flatten()[k]))
    return tuple(np.round(U.flatten(), 6))
# BFS: words over h, s, t (time order), up to length L; record min T-count and a word
best = {key(np.eye(2)): (0, ())}
frontier = [(np.eye(2), ())]
for L in range(10):
    nf = []
    for U, w in frontier:
        for g in ('h', 's', 't', 'sdg', 'tdg', 'z'):
            V = G[g] @ U; k = key(V); tc = sum(x in ('t', 'tdg') for x in w + (g,))
            if k not in best or best[k][0] > tc or (best[k][0] == tc and len(best[k][1]) > len(w) + 1):
                if k not in best or best[k][0] >= tc:
                    best[k] = (tc, w + (g,)); nf.append((V, w + (g,)))
    frontier = nf
print('elements', len(best), 'by T', np.bincount([v[0] for v in best.values()]))
def wordU(w):
    U = np.eye(2)
    for g in w: U = G[g] @ U
    return U
res = []
for kB, (tB, wB) in best.items():
    B = wordU(wB)
    N = B @ X @ B.conj().T
    nz = N[0, 0].real
    if abs(abs(nz) - 1 / np.sqrt(2)) > 1e-6: continue
    if nz < 0: continue  # n_z<0 case: H replaced by -Z-ish; skip (use n_z>0)
    phi = np.angle(N[1, 0])
    Dphi = np.diag([1, np.exp(1j * phi)])
    A = B.conj().T @ Dphi
    kA = key(A)
    tA = best[kA][0] if kA in best else 99
    for s, lastw in ((1, 't'), (-1, 'tdg')):
        Aeff = A @ Hm @ G[lastw]   # time order: rccx last phase, h, then A
        kE = key(Aeff); tE = best[kE][0] if kE in best else 99
        res.append((tE + tB, tA + tB, lastw, best.get(kE, (99, None))[1], wB, round(phi / (np.pi / 4), 3)))
res.sort()
for r in res[:12]: print(r)
print('--- with free trailing diag on B and free leading diag absorbed?')
Tk = [np.diag([1, np.exp(1j*np.pi*k/4)]) for k in range(8)]
res = []
for kB, (tB, wB) in best.items():
    B = wordU(wB)
    tBe = min(best.get(key(D @ B), (99,))[0] for D in Tk)
    N = B @ X @ B.conj().T
    nz = N[0, 0].real
    if abs(abs(nz) - 1 / np.sqrt(2)) > 1e-6 or nz < 0: continue
    phi = np.angle(N[1, 0]); Dphi = np.diag([1, np.exp(1j * phi)])
    A = B.conj().T @ Dphi
    tA = best.get(key(A), (99,))[0]
    tAin = min(best.get(key(A @ D), (99,))[0] for D in Tk)   # A preceded by a free diag (e.g. solver phase)
    for lastw in ('t', 'tdg'):
        tE = best.get(key(A @ Hm @ G[lastw]), (99,))[0]
        res.append((tE + tBe, tA + tBe, tAin + tBe, lastw, wB))
res.sort()
print(res[:5])
print('plain min', min(r[1] for r in res), 'with free input diag', min(r[2] for r in res))
print('--- ch preceded by odd diag T^k')
for k in (1, 3, 5, 7):
    m = 99; arg = None
    for kB, (tB, wB) in best.items():
        B = wordU(wB)
        tBe = min(best.get(key(D @ B), (99,))[0] for D in Tk)
        N = B @ X @ B.conj().T
        nz = N[0, 0].real
        if abs(abs(nz) - 1 / np.sqrt(2)) > 1e-6 or nz < 0: continue
        phi = np.angle(N[1, 0]); A = B.conj().T @ np.diag([1, np.exp(1j * phi)])
        t = best.get(key(A @ Tk[k]), (99,))[0] + tBe
        if t < m: m = t; arg = (best.get(key(A @ Tk[k]))[1], wB)
    print(k, m, arg)
print('--- rccx end (T^a H) + free diag + ch')
for a in (1, 7):
    m = 99
    for kB, (tB, wB) in best.items():
        B = wordU(wB)
        tBe = min(best.get(key(D @ B), (99,))[0] for D in Tk)
        N = B @ X @ B.conj().T
        nz = N[0, 0].real
        if abs(abs(nz) - 1 / np.sqrt(2)) > 1e-6 or nz < 0: continue
        phi = np.angle(N[1, 0]); A = B.conj().T @ np.diag([1, np.exp(1j * phi)])
        t = min(best.get(key(A @ D @ Hm @ Tk[a]), (99,))[0] for D in Tk) + tBe
        m = min(m, t)
    print(a, m)
print('--- per D')
for a in (1, 7):
    for d in range(8):
        m = 99; arg = None
        for kB, (tB, wB) in best.items():
            B = wordU(wB)
            N = B @ X @ B.conj().T
            nz = N[0, 0].real
            if abs(abs(nz) - 1 / np.sqrt(2)) > 1e-6 or nz < 0: continue
            tBe = min(best.get(key(D @ B), (99,))[0] for D in Tk)
            phi = np.angle(N[1, 0]); A = B.conj().T @ np.diag([1, np.exp(1j * phi)])
            kk = key(A @ Tk[d] @ Hm @ Tk[a])
            t = best.get(kk, (99,))[0] + tBe
            if t < m: m = t; arg = (best.get(kk, (0, None))[1], wB)
        print(a, d, m, arg)
