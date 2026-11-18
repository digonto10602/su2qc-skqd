import sys; sys.path.insert(0,'.')
from sim import *
import numpy as np
def components(ctx):
    S=list(ctx.states); h=ctx.h; n=len(S)
    par=list(range(n))
    def f(a):
        while par[a]!=a: a=par[a]
        return a
    for i in range(n):
        for j in range(n):
            if abs(h[i,j])>1e-12: par[f(i)]=f(j)
    comp={}
    for i in range(n): comp.setdefault(f(i),[]).append(i)
    return [c for c in comp.values()]
def classical_image(ops, nq, states):
    s=Sim(nq,states).run(ops); M=s.mat(); out=[]
    for k in range(len(states)):
        nz=np.nonzero(np.abs(M[:,k])>1e-9)[0]
        out.append([(int(i), M[i,k]) for i in nz])
    return out
def bits(v,n): return ''.join(str((v>>w)&1) for w in range(n))
