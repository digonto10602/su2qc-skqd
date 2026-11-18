from feat import *
ctx = ctxs()[0]; hint = PAR.HINTS[0]
S, h1, comps, cent = prep(ctx)
ops = PAR.P_ops(hint['kinds'], hint['sw'], hint['extra'])
phases = PAR.solve_phases(ops, S, comps, cent, hint['sign'])
gP = frame_gates_hook(ops, phases, {})[:-7]
fb = ctx.new_builder(); an_q = fb.alloc(1)[0]
emit2(fb, gP, {PAR.AN: an_q})
UP = Operator(fb.circuit()).data[:, S]       # 256 x 80, an = 0
fin = np.array([int(np.argmax(np.abs(UP[:, i]))) for i in range(len(S))])
assert all(f < 128 for f in fin)
an_fin = ((1 - (fin >> 1) & 1) & (1 - (fin >> 3) & 1))
H2 = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
def ch_mat(c, t, n=8):
    N = 1 << n; M = np.zeros((N, N))
    for a in range(N):
        if (a >> c) & 1:
            b0 = a & ~(1 << t); bt = (a >> t) & 1
            M[b0, a] += H2[0, bt]; M[b0 | (1 << t), a] += H2[1, bt]
        else:
            M[a, a] = 1
    return M
CH64 = ch_mat(6, 4); CHA0 = ch_mat(7, 0)
def frame_V(g):
    """g: 0/1 per code (len 80)"""
    V0 = np.zeros((256, len(S)), complex)
    for i in range(len(S)):
        V0[fin[i] | (int(g[i]) << 7), i] = UP[fin[i], i]
    return CHA0 @ CH64 @ V0
def pivot_table(V):
    G = V @ h1 @ V.conj().T
    pb = 64
    nz = np.argwhere(np.abs(G) > 1e-9)
    if any(int(a) ^ int(c) != pb for a, c in nz): return None
    if len(nz) and np.abs(G[nz[:, 0], nz[:, 1]].imag).max() > 1e-9: return None
    tgt = {}
    for a in np.nonzero(np.abs(V).sum(axis=1) > 1e-9)[0]:
        s = int(a) & ~pb
        pat = (s & 63) | ((s >> 7) << 6)
        val = 2 * G[s, s | pb].real
        if pat in tgt and abs(tgt[pat] - val) > 1e-10: return None
        tgt[pat] = val
    return tgt
