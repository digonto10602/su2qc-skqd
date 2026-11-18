from common import *
from sched import *
AN = 7
NEGT = {  # (kind, neg c1, neg c2) -> (four phase gates, z position)
    ('rccx', 0, 0): (('t', 'tdg', 't', 'tdg'), None), ('rccx', 0, 1): (('t', 't', 'tdg', 'tdg'), None),
    ('rccx', 1, 0): (('t', 'tdg', 'tdg', 't'), 'post'), ('rccx', 1, 1): (('t', 't', 't', 't'), 'post'),
    ('rccxc', 0, 0): (('tdg', 't', 'tdg', 't'), None), ('rccxc', 0, 1): (('tdg', 'tdg', 't', 't'), None),
    ('rccxc', 1, 0): (('tdg', 't', 't', 'tdg'), 'post'), ('rccxc', 1, 1): (('tdg', 'tdg', 'tdg', 'tdg'), 'post')}
def tof_gates(c1, p1, c2, p2, t, kd):
    ss, z = NEGT[(kd, 1 - p1, 1 - p2)]
    g = [('h', t), (ss[0], t), ('cx', c2, t), (ss[1], t), ('cx', c1, t), (ss[2], t), ('cx', c2, t), (ss[3], t), ('h', t)]
    if z == 'post': g.append(('z', t))
    return g
CHL = {0: ['s', 'h', 't'], 1: ['sdg', 'h', 'tdg']}
def ch_gates(c, t, conj):
    a = CHL[conj]; b = [{'s': 'sdg', 'sdg': 's', 't': 'tdg', 'tdg': 't', 'h': 'h'}[x] for x in reversed(a)]
    return [(x, t) for x in a] + [('cx', c, t)] + [(x, t) for x in b]
def frame(ops, phases, an_after=None, chc=(0, 0)):
    """lowered frame gates; an_after = op index after which the an rccx is emitted (None: at the end)."""
    g = []
    def an_block():
        return tof_gates(1, 0, 3, 0, AN, 'rccx')
    for p in range(len(ops) + 1):
        for w in range(7):
            v = phases.get((p, w), 0)
            g += [(n, w) for n in K2G[v]]
        if p == len(ops): break
        op = ops[p]
        if op[0] == 'cx': g.append(op)
        else:
            _, c1, p1, c2, p2, t, kd = op
            g += tof_gates(c1, p1, c2, p2, t, kd)
        if an_after is not None and p == an_after: g += an_block()
    if an_after is None: g += an_block()
    g += ch_gates(6, 4, chc[0])
    g += ch_gates(AN, 0, chc[1])
    return g
INV = {'t': 'tdg', 'tdg': 't', 's': 'sdg', 'sdg': 's'}
def inverse(gs):
    out = []
    for g in reversed(gs):
        if g[0] in ('rz', 'p'): out.append((g[0], g[1], -g[2]))
        else: out.append((INV.get(g[0], g[0]),) + tuple(g[1:]))
    return out
def mux(path, terms, wl, theta):
    g = [('h', 6)]; cur = 0; done = set()
    for m in path:
        dm = m ^ cur
        for k in range(len(wl)):
            if (dm >> k) & 1: g.append(('cx', wl[k], 6))
        cur = m
        if m in terms and m not in done:
            g.append(('rz', 6, theta * terms[m])); done.add(m)
    g.append(('h', 6))
    return g
def full(fr, mx, phi):
    g = [('p', 0, -phi), ('p', 1, -phi)] + fr + mx + inverse(fr) + [('p', 0, phi), ('p', 1, phi)]
    return g
def simulate(gs, nq=8):
    d = 1 << nq
    U = np.eye(d, dtype=complex)
    for g in gs:
        qs = list(wires(g)); M = op_on(g, qs)
        # apply M on qubits qs to all columns
        U = U.reshape([2] * nq + [d])
        axes = [nq - 1 - q for q in qs]  # numpy axis of qubit q (big endian reshape)
        # move axes
        Ut = np.moveaxis(U, axes[::-1], list(range(len(qs))))
        sh = Ut.shape
        Ut = (M @ Ut.reshape(1 << len(qs), -1)).reshape(sh)
        U = np.moveaxis(Ut, list(range(len(qs))), axes[::-1]).reshape(d, d)
    return U
def check(ctx, gs):
    S = np.asarray(ctx.states, dtype=np.int64)
    U = simulate(gs)
    M = U[np.ix_(S, S)]
    w, v = np.linalg.eigh(np.asarray(ctx.h)); T = (v * np.exp(-1j * ctx.theta * w)) @ v.conj().T
    ph = np.vdot(T.flatten(), M.flatten()); ph /= abs(ph)
    leak = np.abs(U[:, S]).sum() - np.abs(M).sum()
    return np.abs(M - ph * T).max(), np.abs(1 - np.sum(np.abs(U[:, S])**2, axis=0)).max()
