import numpy as np
DIAG8 = {'t': 1, 's': 2, 'z': 4, 'sdg': 6, 'tdg': 7}
K2G = {0: [], 1: ['t'], 2: ['s'], 3: ['s', 't'], 4: ['z'], 5: ['z', 't'], 6: ['sdg'], 7: ['tdg']}
H = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
X = np.array([[0, 1], [1, 0]])
def m1(g):
    n = g[0]
    if n in DIAG8: return np.diag([1, np.exp(1j * np.pi * DIAG8[n] / 4)])
    if n == 'h': return H
    if n == 'x': return X
    if n == 'rz': return np.diag([np.exp(-0.5j * g[2]), np.exp(0.5j * g[2])])
    if n == 'p': return np.diag([1, np.exp(1j * g[2])])
    raise KeyError(n)
def isdiag(g):
    return g[0] in DIAG8 or g[0] in ('rz', 'p', 'cz')
def wires(g):
    if g[0] in ('cx', 'cz'): return (g[1], g[2])
    return (g[1],)
def op_on(g, qs):
    """unitary of g on the ordered qubit list qs (little endian index)."""
    n = len(qs); d = 1 << n
    U = np.zeros((d, d), complex)
    idx = {q: i for i, q in enumerate(qs)}
    for b in range(d):
        if g[0] == 'cx':
            c, t = idx[g[1]], idx[g[2]]
            U[b ^ (((b >> c) & 1) << t), b] = 1
        elif g[0] == 'cz':
            a, c = idx[g[1]], idx[g[2]]
            U[b, b] = -1 if ((b >> a) & 1) and ((b >> c) & 1) else 1
        else:
            w = idx[g[1]]; M = m1(g); bw = (b >> w) & 1
            for o in (0, 1):
                U[(b & ~(1 << w)) | (o << w), b] = M[o, bw]
    return U
_cc = {}
def commute(g1, g2):
    w1, w2 = wires(g1), wires(g2)
    if not set(w1) & set(w2): return True
    if isdiag(g1) and isdiag(g2): return True
    qs = sorted(set(w1) | set(w2))
    key = (g1[0], tuple(qs.index(q) for q in w1), g2[0], tuple(qs.index(q) for q in w2))
    if key not in _cc:
        a1 = (g1[0], g1[1], 0.7231) if g1[0] in ('rz', 'p') else g1
        a2 = (g2[0], g2[1], 1.1377) if g2[0] in ('rz', 'p') else g2
        A = op_on(a1, qs); B = op_on(a2, qs)
        _cc[key] = np.allclose(A @ B, B @ A, atol=1e-10)
    return _cc[key]
def merge_diag(gs):
    """merge Z/8 diagonal 1q gates through commuting gates; cancel h-h and x-x adjacent (commutation-aware)."""
    gs = list(gs)
    changed = True
    while changed:
        changed = False
        out = []
        for g in gs:
            placed = False
            if g[0] in DIAG8 or g[0] in ('h', 'x'):
                w = g[1]
                for j in range(len(out) - 1, -1, -1):
                    h = out[j]
                    if h is None or w not in wires(h): continue
                    if g[0] in DIAG8 and h[0] in DIAG8 and h[1] == w:
                        k = (DIAG8[h[0]] + DIAG8[g[0]]) % 8
                        rep = [(n, w) for n in K2G[k]]
                        if len(rep) <= 1:
                            out[j] = rep[0] if rep else None; placed = True; changed = True
                        break
                    if g[0] == h[0] and g[0] in ('h', 'x') and h[1] == w and len(wires(h)) == 1:
                        out[j] = None; placed = True; changed = True; break
                    if commute(h, g): continue
                    break
            if not placed: out.append(g)
        gs = [g for g in out if g is not None]
    return gs
def schedule(gs):
    n = len(gs)
    preds = [[] for _ in range(n)]
    last = {}
    onw = {}
    for i, g in enumerate(gs):
        for w in wires(g):
            for j in onw.get(w, []):
                if j in preds[i]: continue
                if not commute(gs[j], g): preds[i].append(j)
            onw.setdefault(w, []).append(i)
    succ = [[] for _ in range(n)]
    for i in range(n):
        for j in preds[i]: succ[j].append(i)
    prio = [1] * n
    for i in range(n - 1, -1, -1):
        for k in succ[i]: prio[i] = max(prio[i], 1 + prio[k])
    npred = [len(p) for p in preds]
    done_layer = [-1] * n
    ready = [i for i in range(n) if npred[i] == 0]
    layers = []
    remaining = n
    while remaining:
        ready.sort(key=lambda i: (-prio[i], i))
        used = set(); layer = []
        for i in ready:
            ws = wires(gs[i])
            if used & set(ws): continue
            used |= set(ws); layer.append(i)
        L = len(layers); layers.append(layer)
        ready = [i for i in ready if i not in layer]
        for i in layer:
            done_layer[i] = L; remaining -= 1
            for k in succ[i]:
                npred[k] -= 1
                if npred[k] == 0: ready.append(k)
    return [gs[i] for layer in layers for i in layer], len(layers)
def depth(gs, nq):
    d = [0] * nq
    for g in gs:
        ws = wires(g); m = max(d[w] for w in ws) + 1
        for w in ws: d[w] = m
    return max(d)
def critical(gs):
    n = len(gs); preds = [[] for _ in range(n)]; onw = {}
    for i, g in enumerate(gs):
        for w in wires(g):
            for j in onw.get(w, []):
                if j not in preds[i] and not commute(gs[j], g): preds[i].append(j)
            onw.setdefault(w, []).append(i)
    L = [0] * n; arg = [None] * n
    for i in range(n):
        for j in preds[i]:
            if L[j] + 1 > L[i]: L[i] = L[j] + 1; arg[i] = j
    i = int(np.argmax(L)); chain = []
    while i is not None: chain.append(i); i = arg[i]
    return max(L) + 1, chain[::-1]
def schedule_r(gs, rng, noise=0.5, reps=20):
    """randomized list scheduling (priority = longest path + noise), forward and reverse; best of reps."""
    n = len(gs)
    preds = [[] for _ in range(n)]; onw = {}
    for i, g in enumerate(gs):
        for w in wires(g):
            for j in onw.get(w, []):
                if j not in preds[i] and not commute(gs[j], g): preds[i].append(j)
            onw.setdefault(w, []).append(i)
    succ = [[] for _ in range(n)]
    for i in range(n):
        for j in preds[i]: succ[j].append(i)
    def run(P, S, rev):
        prio = [1] * n
        order = range(n - 1, -1, -1) if not rev else range(n)
        for i in order:
            for k in S[i]: prio[i] = max(prio[i], 1 + prio[k])
        best = None
        for r in range(reps):
            pr = [p + (rng.random() * noise if r else 0) for p in prio]
            npred = [len(p) for p in P]
            ready = [i for i in range(n) if npred[i] == 0]
            layers = []; rem = n
            while rem:
                ready.sort(key=lambda i: -pr[i])
                used = set(); layer = []
                for i in ready:
                    ws = wires(gs[i])
                    if used & set(ws): continue
                    used |= set(ws); layer.append(i)
                layers.append(layer)
                ls = set(layer); ready = [i for i in ready if i not in ls]
                for i in layer:
                    rem -= 1
                    for k in S[i]:
                        npred[k] -= 1
                        if npred[k] == 0: ready.append(k)
            if rev: layers = layers[::-1]
            if best is None or len(layers) < len(best): best = layers
        return best
    a = run(preds, succ, False); b = run(succ, preds, True)
    best = a if len(a) <= len(b) else b
    return [gs[i] for layer in best for i in layer], len(best)
