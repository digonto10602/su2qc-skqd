import sys; sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F4')
from comps import *
from collections import defaultdict
X0,X1,Y0,Y1,MP,M,QJ=range(7)
CTX=[c for c in ctxs() if abs(c.eta-1)<1e-9][0]; S=list(CTX.states); H=CTX.h
def bstr(i,n): return ''.join(str((i>>w)&1) for w in range(n))
def frame(ops,n=7):
    return Sim(n,S).run(ops).mat()
def analyze(ops,n,piv,verbose=False,names=None):
    Mf=frame(ops,n); hp=Mf@H@Mf.conj().T
    occ=np.einsum('ik,ik->i',Mf,Mf.conj()).real
    nz=np.argwhere(np.abs(hp)>1e-9)
    bad=[(int(i),int(j)) for i,j in nz if (i^j)!=(1<<piv)]
    cells={}
    pb=1<<piv
    for c0 in range(2**n):
        if c0&pb: continue
        c1=c0|pb
        o0,o1=occ[c0],occ[c1]
        a=hp[c0,c1]
        cells[c0]=(a,o0,o1)
    return bad,cells,Mf,hp
def classical(ops,n=7):
    Mf=frame(ops,n); out=[]
    for k in range(len(S)):
        nzr=np.nonzero(np.abs(Mf[:,k])>1e-9)[0]
        out.append([(int(i),complex(Mf[i,k])) for i in nzr])
    return out
