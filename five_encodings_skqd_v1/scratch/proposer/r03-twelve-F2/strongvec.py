import numpy as np
from sim import run
from analyze import new, st, h
def b(x,n): return ''.join(str(x>>i&1) for i in range(n))
idx={new[i]:i for i in range(80)}
# strong block: centers x0 at bits; codes in tau frame
c0=idx[0b0000100]; c1=idx[0b0000101]
def code(x0,mp,m,qj): return x0|1<<2|mp<<4|m<<5|qj<<6
def strong_vecs():
    Cp=np.zeros(80,complex); Cp[idx[code(0,0,0,0)]]=1; Cp[idx[code(1,0,0,0)]]=1; Cp/=np.sqrt(2)
    L=h@Cp; L/=np.linalg.norm(L)
    return Cp,L
def showvec(ops,n,vecs):
    V=run(ops,n,[int(s) for s in st])
    for name,v in vecs.items():
        w=V@v; nz=np.nonzero(abs(w)>1e-9)[0]
        print(name,'->',' + '.join('%s*%s'%(np.round(w[k],3),b(k,n)) for k in nz))
