from search import *
import collections, pickle
def mux_r(path, terms, wl, theta, rng):
    g = [('h', 6)]; cur = 0; done = set()
    for m in path:
        dm = m ^ cur; bits = [k for k in range(len(wl)) if (dm >> k) & 1]
        rng.shuffle(bits)
        for k in bits: g.append(('cx', wl[k], 6))
        cur = m
        if m in terms and m not in done:
            g.append(('rz', 6, theta * terms[m])); done.add(m)
    g.append(('h', 6)); return g
def solve_odd_sparse(A, rr, names, rng, odd_pos=((4, 4), (8, 3)), force=None):
    idx = [names.index(op) for op in odd_pos]
    for vals in itertools.product((1, 3, 5, 7), repeat=len(idx)):
        u = np.zeros(A.shape[1], dtype=np.int64)
        for i, v in zip(idx, vals): u[i] = v
        rem = (rr - A @ u) % 8
        base_keep = list(range(A.shape[1]))
        if force is not None:
            fc, fv = names.index(force[0]), force[1]
            u[fc] = fv; rem = (rr - A @ u) % 8; base_keep = [i for i in base_keep if i != fc]
        if (rem % 2).any(): continue
        k2 = P4.solve_mod8((2 * A[:, base_keep]) % 8, rem)
        if k2 is not None:
            kk = np.zeros(A.shape[1], dtype=np.int64); kk[base_keep] = k2; k2 = kk
        if k2 is None: continue
        keep = list(base_keep); order = list(base_keep); rng.shuffle(order)
        cur = (u + 2 * k2) % 8
        for c in order:
            if cur[c] % 2 or cur[c] == 0: continue
            trial = [x for x in keep if x != c]
            sub = P4.solve_mod8((2 * A[:, trial]) % 8, rem)
            if sub is not None:
                keep = trial; k = np.zeros(A.shape[1], dtype=np.int64); k[trial] = sub; cur = (u + 2 * k) % 8
        return {nm: int(v) for nm, v in zip(names, cur) if int(v) % 8}
    return None
res = P4.try_config(ctx, h1, S, comps, cent, hint['kinds'], hint['sw'], hint['sign'], hint['mwires'], hint['support'], (), hint['odd'])
_, terms, mw = res
wl = [AN if w == 'an' else w for w in mw]
tab = hk_table(list(terms))

def rw(op):
    if op[0] == 'cx': return {op[1]}, {op[2]}
    return {op[1], op[3]}, {op[5]}
def dag(ops):
    n = len(ops); pred = [set() for _ in range(n)]
    for i in range(n):
        ri, wi = rw(ops[i])
        for j in range(i):
            rj, wj = rw(ops[j])
            if (wj & ri) or (wi & rj): pred[i].add(j)
    return pred
def rand_topo(ops, pred, rng):
    n = len(ops); done = []; left = set(range(n))
    while left:
        ready = [i for i in left if pred[i] <= set(done)]
        i = rng.choice(ready); done.append(i); left.remove(i)
    return [ops[i] for i in done]

def sysr(ops):
    pos, ph = P4.trace(ops, S)
    ph = (ph + P4.landing_phase(pos[-1])) % 8
    names = [(p, w) for p in range(len(pos)) for w in range(7)]
    Ac = np.array([P4.bit(pos[p], w) for p, w in names]).T
    rows = []; rhs = []; srow = []
    for ci, comp in enumerate(comps):
        s0 = comp[0]
        for s in comp[1:]:
            sv = [0] * len(comps); sv[ci] = 4 * ((s in cent) - (s0 in cent))
            rows.append(Ac[s] - Ac[s0]); srow.append(sv); rhs.append(-(ph[s] - ph[s0]))
    return np.array(rows) % 8, np.array(srow) % 8, np.array(rhs) % 8, names
