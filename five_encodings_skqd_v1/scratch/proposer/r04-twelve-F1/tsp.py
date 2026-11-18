import numpy as np
def tsp(masks, closed=True):
    """exact min Hamming tour from 0 visiting masks (0 excluded); closed returns to 0. returns (cost, path)"""
    nodes = [0] + [m for m in masks if m]
    n = len(nodes)
    D = np.array([[bin(a ^ b).count('1') for b in nodes] for a in nodes], dtype=np.int32)
    N = 1 << (n - 1)
    INF = 10**6
    dp = np.full((N, n), INF, dtype=np.int32)
    for j in range(1, n):
        dp[1 << (j-1), j] = D[0, j]
    for S in range(1, N):
        row = dp[S]
        if row.min() >= INF: continue
        for j in range(1, n):
            if not (S >> (j-1)) & 1 or row[j] >= INF: continue
            # extend
            for k in range(1, n):
                if (S >> (k-1)) & 1: continue
                T = S | (1 << (k-1)); v = row[j] + D[j, k]
                if v < dp[T, k]: dp[T, k] = v
    full = N - 1
    if closed:
        tot = dp[full] + D[:, 0]; tot[0] = INF
    else:
        tot = dp[full].copy(); tot[0] = INF
    j = int(np.argmin(tot)); best = int(tot[j])
    # reconstruct
    path = [j]; S = full
    while S != (1 << (j-1)) or len(path) == 0:
        prevS = S & ~(1 << (j-1))
        if prevS == 0: break
        for i in range(1, n):
            if (prevS >> (i-1)) & 1 and dp[prevS, i] + D[i, j] == dp[S, j]:
                path.append(i); S = prevS; j = i; break
    path = [nodes[i] for i in reversed(path)]
    return best, path
