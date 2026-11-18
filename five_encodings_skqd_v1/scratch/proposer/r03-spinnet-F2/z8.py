import numpy as np
def v2(x):
    x = int(x) % 8
    if x == 0: return 99
    v = 0
    while x % 2 == 0: x//=2; v+=1
    return v
def solve_mod8(A, b):
    """solve A c = b mod 8; returns c (ints) or None"""
    A = np.array(A, dtype=np.int64) % 8
    b = np.array(b, dtype=np.int64) % 8
    m, n = A.shape
    # augmented with column ops tracked
    Cop = np.eye(n, dtype=np.int64)
    r = 0
    piv = []
    A = A.copy()
    for r in range(min(m, n)):
        sub = A[r:, r:]
        if not sub.any():
            break
        val = np.vectorize(v2)(sub)
        i, j = np.unravel_index(np.argmin(val), val.shape)
        i += r; j += r
        A[[r, i]] = A[[i, r]]; b[[r, i]] = b[[i, r]]
        A[:, [r, j]] = A[:, [j, r]]; Cop[:, [r, j]] = Cop[:, [j, r]]
        p = int(A[r, r]); v = v2(p); u = p >> v
        uinv = pow(u, -1, 8)
        # row elimination
        for k in range(m):
            if k != r and A[k, r] % 8:
                f = (int(A[k, r]) >> v) * uinv % 8
                A[k] = (A[k] - f * A[r]) % 8
                b[k] = (b[k] - f * b[r]) % 8
        for k in range(n):
            if k != r and A[r, k] % 8:
                f = (int(A[r, k]) >> v) * uinv % 8
                A[:, k] = (A[:, k] - f * A[:, r]) % 8
                Cop[:, k] = (Cop[:, k] - f * Cop[:, r]) % 8
        piv.append(r)
    rk = len(piv)
    y = np.zeros(n, dtype=np.int64)
    for r in range(rk):
        p = int(A[r, r]); v = v2(p); u = p >> v
        if int(b[r]) % (1 << v):
            return None
        y[r] = ((int(b[r]) >> v) * pow(u, -1, 8)) % 8
    if np.any(b[rk:] % 8):
        return None
    return (Cop @ y) % 8
