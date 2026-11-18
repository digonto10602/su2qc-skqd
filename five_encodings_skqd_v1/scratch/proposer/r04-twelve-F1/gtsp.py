import numpy as np, itertools
# variables: bit positions 0..6 (w0,w1,w2,w3,w4,w5,an) ; masks given in that 7-bit space
def coords_weight(F_inv, v):
    # F given as list of 7 contents (ints); F_inv maps v to coordinates; weight = popcount
    return bin(F_inv(v)).count('1')
def make_inv(F):
    # F: list of 7 ints (contents of wires), returns function v -> coord mask with sum_i c_i F[i] = v
    n = len(F); rows = [(F[i], 1 << i) for i in range(n)]
    # gaussian elimination to express v
    basis = []  # (pivot bit, vec, coord)
    for vec, co in rows:
        for pb, bv, bc in basis:
            if (vec >> pb) & 1: vec ^= bv; co ^= bc
        assert vec, 'singular'
        pb = vec.bit_length() - 1
        # reduce others
        nb = []
        for p2, bv, bc in basis:
            if (bv >> pb) & 1: bv ^= vec; bc ^= co
            nb.append((p2, bv, bc))
        basis = nb + [(pb, vec, co)]
    def inv(v):
        c = 0
        for pb, bv, bc in basis:
            if (v >> pb) & 1: v ^= bv; c ^= bc
        assert v == 0
        return c
    return inv
def gtsp(masks, frames, switch, start=0, end=0):
    """frames: list of frames (lists of 7 contents); frame 0 must be identity. switch[f][g] cost.
    returns min cost of walk start(frame0) -> visit all masks (in any frame) -> end (frame0)."""
    n = len(masks); r = len(frames)
    invs = [make_inv(F) for F in frames]
    pts = list(masks)
    W = np.zeros((r, n + 1, n + 1), dtype=np.int32)  # weight in frame f between points (index n = start/end)
    allp = pts + [start]
    for f in range(r):
        for a in range(n + 1):
            for b in range(n + 1):
                W[f, a, b] = bin(invs[f](allp[a] ^ allp[b])).count('1')
    SW = np.array(switch, dtype=np.int32)
    # transition cost from (a,f) to (b,g): min(SW[f,g] + W[g,a,b], W[f,a,b] + SW[f,g])
    C = np.minimum(SW[:, None, None, :] + np.transpose(W, (1, 2, 0))[None, :, :, :],
                   W[:, :, :, None] + SW[:, None, None, :])  # C[f,a,b,g]
    INF = 10**6; N = 1 << n
    dp = np.full((N, n, r), INF, dtype=np.int32)
    for b in range(n):
        for g in range(r):
            dp[1 << b, b, g] = C[0, n, b, g]
    pc = np.array([bin(s).count('1') for s in range(N)])
    for c in range(1, n):
        Ss = np.nonzero(pc == c)[0]
        for a in range(n):
            Sa = Ss[(Ss >> a) & 1 == 1]
            for b in range(n):
                Sb = Sa[(Sa >> b) & 1 == 0]
                if len(Sb) == 0: continue
                # val[s, g] = min_f dp[s,a,f] + C[f,a,b,g]
                val = (dp[Sb, a, :][:, :, None] + C[:, a, b, :][None, :, :]).min(axis=1)
                T = Sb | (1 << b)
                dp[T, b, :] = np.minimum(dp[T, b, :], val)
    full = N - 1
    tot = (dp[full] + C[:, :n, n, 0].T).min()
    return int(tot)
