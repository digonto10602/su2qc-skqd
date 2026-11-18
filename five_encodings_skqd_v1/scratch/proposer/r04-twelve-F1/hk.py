import numpy as np
def held_karp(nodes):
    """exact min Hamming cycle 0 -> all nodes -> 0; returns (cost, ordered list of nodes)"""
    nodes = [m for m in nodes if m]
    n = len(nodes)
    pts = nodes + [0]
    D = np.array([[bin(a ^ b).count('1') for b in pts] for a in pts], dtype=np.int64)
    N = 1 << n; INF = 1 << 40
    dp = np.full((N, n), INF, dtype=np.int64)
    for b in range(n):
        dp[1 << b, b] = D[n, b]
    pc = np.array([bin(s).count('1') for s in range(N)])
    for c in range(1, n):
        Ss = np.nonzero(pc == c)[0]
        for a in range(n):
            Sa = Ss[((Ss >> a) & 1) == 1]
            va = dp[Sa, a]
            for b in range(n):
                m = ((Sa >> b) & 1) == 0
                T = Sa[m] | (1 << b)
                dp[T, b] = np.minimum(dp[T, b], va[m] + D[a, b])
    full = N - 1
    tot = dp[full] + D[:n, n]
    j = int(np.argmin(tot)); best = int(tot[j])
    order = [j]; S = full
    while S != (1 << j):
        P = S & ~(1 << j)
        for i in range(n):
            if (P >> i) & 1 and dp[P, i] + D[i, j] == dp[S, j]:
                order.append(i); S = P; j = i; break
    return best, [nodes[i] for i in reversed(order)]
if __name__ == '__main__':
    import time; t = time.time()
    print(held_karp([2, 6, 7, 18, 22, 23, 32, 38, 39, 48, 54, 55, 67, 83, 97, 113]), time.time() - t)
