import numpy as np, itertools
from fenc.compress import tasks
T=tasks.get("spinnet-hop")
def ctxs(mode="full"):
    for c in T.cases(mode):
        yield c.context(0.37)
def get(case):
    for c in T.cases("full"):
        ctx=c.context(0.37)
        if ctx.case==case: return ctx
def full_h(ctx):
    n=ctx.n_data; st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
    H=np.zeros((2**n,2**n),complex)
    for i,s in enumerate(st):
        for j,t in enumerate(st): H[s,t]=h[i,j]
    P=np.zeros(2**n); P[st]=1
    return H,P
I2=np.eye(2); X=np.array([[0,1],[1,0]]); Y=np.array([[0,-1j],[1j,0]]); Z=np.diag([1,-1])
def pauli(lbls,n):  # lbls dict wire->'X','Y','Z'
    M=np.array([[1]])
    for w in reversed(range(n)):
        M=np.kron(M,{'I':I2,'X':X,'Y':Y,'Z':Z}[lbls.get(w,'I')])
    return M
def pauli_decomp(H,n,tol=1e-9):
    out={}
    for combo in itertools.product('IXYZ',repeat=n):
        P=pauli({w:combo[w] for w in range(n)},n)
        c=np.trace(P@H)/2**n
        if abs(c)>tol: out[''.join(combo)]=c
    return out
