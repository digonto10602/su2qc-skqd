import sys, itertools; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
import numpy as np
from tool import apply
D="/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4/"
S=np.load(D+"S.npy"); H1=np.load(D+"H1.npy"); W=np.load(D+"weak.npy"); ST=np.load(D+"strong.npy")
x0,x1,y0,y1,p,m,q=range(7)
TAU=[("cx",x1,x0),("cx",y1,y0),("cx",q,x0),("cx",q,y0),("cx",m,x1),("cx",p,y1),("cx",x1,y1)]
def expand(gl, rc):
    out=[]
    for i,g in enumerate(gl):
        if g[0]=="tof":
            c1,v1,c2,v2,t=g[1:]
            neg=[("x",c) for c,v in ((c1,v1),(c2,v2)) if not v]
            r=rc[i] if isinstance(rc,(list,tuple)) else rc
            if r==2: c1,c2=c2,c1
            out+=neg+[("rccx" if r else "ccx",c1,c2,t)]+neg
        else: out.append(g)
    return out
def images(gates,n):
    cols=[]
    for s in S:
        st=np.zeros((2,)*n,complex); st[tuple((int(s)>>(n-1-a))&1 for a in range(n))]=1
        for g in gates: st=apply(st,g,n)
        cols.append(st.reshape(-1))
    return np.array(cols).T
def check(gates,n,d,K,verbose=False):
    """after gates (incl CH), weak chains must be qj pairs; returns f-table over K bits or None"""
    V=images(gates,n)
    G=V@H1@V.conj().T
    occ=np.nonzero(np.abs(V).sum(1)>1e-9)[0]
    Q=1<<q
    bad=0; f={}
    wk=set(W.reshape(-1)); stg=set(ST)
    # couplings
    for a,b in np.argwhere(np.abs(G)>1e-9):
        if a>=b: continue
        if a^b!=Q: bad+=1; continue
        c=G[min(a,b),max(a,b)]
        if abs(c.imag)>1e-9: bad+=1; continue
    # build f per slot
    slotval={}
    for i in occ:
        s=i&~Q
        j=s; k=s|Q
        c=G[j,k]
        v=round(2*c.real,6)
        key=tuple((s>>b)&1 for b in K)
        if slotval.setdefault(key,v)!=v: bad+=1000; 
    return bad,slotval
if __name__=="__main__":
    sol=eval(sys.argv[1]); d=int(sys.argv[2]); K=eval(sys.argv[3]); n=int(sys.argv[4])
    pre=eval(sys.argv[5]) if len(sys.argv)>5 else []
    gates=TAU+expand(sol,0)+pre+[("ch",q,d)]
    print(check(gates,n,d,K))
