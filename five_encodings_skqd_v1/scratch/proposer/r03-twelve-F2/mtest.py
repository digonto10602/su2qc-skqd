import numpy as np, itertools
from sim import run
X0,X1,Y0,Y1,MP,M,QJ=range(7)
def cs(a,q): return [("t", a), ("t", q), ("cx", a, q), ("tdg", q), ("cx", a, q)]
tauf=[("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
def flagsA2(A2): return [("x", X1), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
WB = [('sdg', MP), ('s', M), ('z', QJ), ('cz', X1, QJ), ('x', X1), ('cx', M, MP), ('z', MP)] + cs(X1, MP) \
        + [('rccx', MP, X1, M), ('sdg', M), ('cx', M, X0), ('cx', X1, Y1), ('x', Y0), ('rccx', Y0, X1, X0), ('s', X0),
           ('rccx', QJ, X0, M), ('cx', M, X0), ('x', X0), ('cx', MP, M), ('s', M), ('x', X1), ('rccx', M, Y1, MP),
           ('z', MP), ('rccx', QJ, Y0, MP), ('x', Y1), ('x', Y0), ('cx', MP, M)]
def lambdas(V, Vh, n, t, axis='x'):
    """per-row lambda for generator f*X_t (or Y_t): returns array lam (nan=free), ok flag"""
    N=2**n; idx=np.arange(N); part=idx^(1<<t)
    XV=V[part,:]
    if axis=='y':
        sgn=np.where((idx>>t)&1,1j,-1j)  # Y|0>=i|1>, Y|1>=-i|0>: (YV)[r]= i*V[r^t] if bit t of r is 1 else -i*V[r^t]
        XV=XV*sgn[:,None]
    lam=np.full(N,np.nan)
    nx=np.linalg.norm(XV,axis=1); nh=np.linalg.norm(Vh,axis=1)
    for r in range(N):
        if nx[r]<1e-9:
            if nh[r]>1e-9: return None
            continue
        l=np.vdot(XV[r],Vh[r])/nx[r]**2
        if abs(l.imag)>1e-9 or np.linalg.norm(Vh[r]-l*XV[r])>1e-9: return None
        lam[r]=l.real
    return lam
def cells_ok(lam, n, ctrls):
    N=len(lam); d={}
    for r in range(N):
        if np.isnan(lam[r]): continue
        c=tuple((r>>q)&1 for q in ctrls)
        if c in d:
            if abs(d[c]-lam[r])>1e-9: return None
        else: d[c]=lam[r]
    return d
def analyze(ops, n, states, h, maxc=3, verbose=True, targets=None):
    V=run(ops,n,states); Vh=V@h
    res=[]
    for t in (targets if targets is not None else range(n)):
        for axis in ('x','y'):
            lam=lambdas(V,Vh,n,t,axis)
            if lam is None: continue
            others=[q for q in range(n) if q!=t]
            for k in range(0,maxc+1):
                found=False
                for C in itertools.combinations(others,k):
                    d=cells_ok(lam,n,C)
                    if d is not None:
                        res.append((k,t,axis,C,d)); found=True
                if found: break
    return res
