import numpy as np
def popc(x):
    return bin(x).count('1')
def path_cost(start, pts, end):
    """min cost path start -> all pts (any order) -> end, Hamming metric. Held-Karp numpy. returns (cost, order)"""
    pts = list(pts)
    n = len(pts)
    if n == 0:
        return popc(start ^ end), []
    d = np.array([[popc(a ^ b) for b in pts] for a in pts], dtype=np.int32)
    ds = np.array([popc(start ^ p) for p in pts], dtype=np.int32)
    de = np.array([popc(p ^ end) for p in pts], dtype=np.int32)
    INF = 10 ** 6
    N = 1 << n
    dp = np.full((N, n), INF, dtype=np.int32)
    par = np.full((N, n), -1, dtype=np.int8)
    for i in range(n):
        dp[1 << i, i] = ds[i]
    for mask in range(1, N):
        row = dp[mask]
        if row.min() >= INF:
            continue
        # extend
        for j in range(n):
            if mask >> j & 1:
                continue
            cand = row + d[:, j]
            k = int(np.argmin(cand))
            nm = mask | (1 << j)
            if cand[k] < dp[nm, j]:
                dp[nm, j] = cand[k]
                par[nm, j] = k
    full = N - 1
    tot = dp[full] + de
    last = int(np.argmin(tot))
    cost = int(tot[last])
    order = []
    mask, i = full, last
    while i != -1:
        order.append(pts[i])
        pi = int(par[mask, i])
        mask ^= 1 << i
        i = pi
    return cost, order[::-1]
