import numpy as np
from fenc.compress import tasks
from qiskit.quantum_info import Operator
T = tasks.get('twelve-hop')
def ctxs(theta=0.37, mode='full'):
    return [c.context(theta) for c in T.cases(mode)]
def bs(s, n=7):
    names=['x0','x1','y0','y1','mp','m','j']
    return ''.join(str((s>>w)&1) for w in range(n))
def label(s):
    x=(s&1, (s>>1)&1); y=((s>>2)&1,(s>>3)&1); mp=(s>>4)&1; m=(s>>5)&1; j=(s>>6)&1
    return f"x{x[0]}{x[1]} y{y[0]}{y[1]} " + (f"[{m}{mp}]" if j else ("[0]" if (m,mp)==(0,0) else f"j0?{m}{mp}"))
def full_h(ctx, n):
    S=np.asarray(ctx.states); H=np.asarray(ctx.h); D=2**n
    F=np.zeros((D,D),complex)
    for i,a in enumerate(S):
        for k,b in enumerate(S):
            F[a,b]=H[i,k]
    return F
def show(G, n, tol=1e-9, names=None):
    D=2**n
    for a in range(D):
        for b in range(a+1,D):
            if abs(G[a,b])>tol:
                print(f"  {bs(a,n)} -- {bs(b,n)} : {G[a,b]:.4f}")
    d=[a for a in range(D) if abs(G[a,a])>tol]
    if d: print('  diag nonzero at', [bs(a,n) for a in d])

def unitary(b):
    return Operator(b.circuit().reverse_bits()).data if False else Operator(b.circuit()).data

def frame(ctx, fill, nq=7, show_it=True, tol=1e-9):
    """fill(b) emits W on builder b (ancillas allocated inside). Returns G = W H W^dag (full space)."""
    b = ctx.new_builder()
    fill(b)
    U = unitary(b)
    n = int(round(np.log2(U.shape[0])))
    F = full_h(ctx, n)
    G = U @ F @ U.conj().T
    if show_it: show(G, n, tol)
    return G, U, n
