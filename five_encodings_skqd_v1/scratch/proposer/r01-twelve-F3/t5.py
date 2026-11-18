from sim8 import *
from muxlp import sparse_walsh
ctx = ctxs()['eta=+1']
core_fr = [('cx',0,3),('cx',1,2),('cch',3,1,2,0,0),('ccx',1,0,3,0,0),('cx',1,0),('cx',1,3)]
PIV=1
G,V = transformed(ctx, frames()+core_fr)
D=G.shape[0]; lam={}
for a in range(D):
    for c in range(a+1,D):
        if abs(G[a,c])>1e-9: lam[a & ~(1<<PIV)] = G[a,c].real
occ = sorted(set(int(i) & ~(1<<PIV) for i in np.nonzero(np.abs(V).sum(1)>1e-9)[0]))
sv={s:lam.get(s,0.0) for s in occ}
out,err=sparse_walsh(sv,[0,2,3,4,5,6,7])
print(len(out), err)
for k,v in sorted(out.items(), key=lambda z: len(z[0])): print(k, round(v,4))
