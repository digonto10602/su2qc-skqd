import numpy as np, cmath
from fenc.compress import tasks
from qiskit.quantum_info import Operator
T = tasks.get('twelve-hop')
def ctxs(theta=0.37, mode='full'):
    return {c.key: c.context(theta) for c in T.cases(mode)}
NAMES = ['A','pL','B','pR','Mp','M','j']
def bs(s, n=7):
    return ''.join(str((s>>w)&1) for w in range(n))
def h1_of(ctx):
    phi = cmath.phase(ctx.eta)
    S = np.asarray(ctx.states, dtype=np.int64); H = np.asarray(ctx.h)
    d = np.exp(1j*phi*(((S>>0)&1)+((S>>1)&1)))
    return S, d.conj()[:,None]*H*d[None,:]
def unitary(b):
    return Operator(b.circuit()).data
def transformed(ctx, fill):
    b = ctx.new_builder(); fill(b)
    U = unitary(b); n = int(round(np.log2(U.shape[0])))
    S, h1 = h1_of(ctx)
    V = U[:, S]           # images of valid states
    G = V @ h1 @ V.conj().T
    return G, V, n
def show(G, n, tol=1e-9, fmt=None):
    D = G.shape[0]
    fmt = fmt or (lambda a: bs(a, n))
    for a in range(D):
        for c in range(a+1, D):
            if abs(G[a,c]) > tol:
                print(f"  {fmt(a)} -- {fmt(c)} : {G[a,c].real:+.4f}{G[a,c].imag:+.4f}j")
