import numpy as np, itertools, sys, pickle
from t10 import table
from t13 import variant2 as variant
from wb import bs
cells = np.arange(64)
bits = np.array([[(u>>i)&1 for i in range(6)] for u in cells], dtype=np.int64)  # 64x6
def terms():
    out=[]  # (cost, name, tt)
    for k,cost in ((2,3),(3,6)):
        for idx in itertools.combinations(range(6),k):
            for pol in itertools.product((0,1),repeat=k):
                tt=np.ones(64,dtype=np.int64)
                for i,p in zip(idx,pol): tt &= (bits[:,i]==p)
                name='&'.join(('' if p else '~')+'x0 x1 y0 y1 p m'.split()[i] for i,p in zip(idx,pol))
                out.append((cost,name,tt))
    return out
TERMS=terms()
TT=np.array([t[2] for t in TERMS]); TC=np.array([t[0] for t in TERMS])
def ok_batch(codes, ang):  # codes: N x 64 ints < 64 ; ang 64 ints in 0..3
    N=codes.shape[0]
    M=np.zeros((N,64,4),dtype=bool)
    M[np.arange(N)[:,None], codes, ang[None,:]] = True
    return (M.sum(2)<=1).all(1)
def search(angd, maxcost=40):
    amap={0:0,1:1,-1:2,-2:3}
    ang=np.array([amap[int(round(angd.get(u,0)))] for u in cells])
    res=[]
    nT=len(TERMS)
    datasubs=[s for k in range(0,4) for s in itertools.combinations(range(6),k)]
    # 1 ancilla
    for ds in datasubs:
        k=1+len(ds); mux=2 if k==1 else 2**k
        dcode=sum(bits[:,d]<<(j+1) for j,d in enumerate(ds)) if ds else np.zeros(64,dtype=np.int64)
        codes=TT+dcode[None,:]
        ok=ok_batch(codes,ang)
        for i in np.where(ok)[0]:
            res.append((2*TC[i]+mux, [TERMS[i][1]], [ 'x0 x1 y0 y1 p m'.split()[d] for d in ds]))
    # 2 ancillas
    for ds in [s for s in datasubs if len(s)<=2]:
        k=2+len(ds); mux=2**k
        dcode=sum(bits[:,d]<<(j+2) for j,d in enumerate(ds)) if ds else np.zeros(64,dtype=np.int64)
        for i in range(nT):
            codes=TT[i][None,:]+2*TT[i+1:]+dcode[None,:]
            ok=ok_batch(codes,ang)
            for j in np.where(ok)[0]:
                j2=i+1+j
                res.append((2*(TC[i]+TC[j2])+mux,[TERMS[i][1],TERMS[j2][1]],['x0 x1 y0 y1 p m'.split()[d] for d in ds]))
    # 3 ancillas, no data
    for i in range(nT):
        for j in range(i+1,nT):
            codes=TT[i][None,:]+2*TT[j][None,:]+4*TT[j+1:]
            ok=ok_batch(codes,ang)
            for l in np.where(ok)[0]:
                l2=j+1+l
                res.append((2*(TC[i]+TC[j]+TC[l2])+8,[TERMS[i][1],TERMS[j][1],TERMS[l2][1]],[]))
    res.sort(key=lambda r:r[0])
    return res
if __name__=='__main__':
    for tq in (0,1):
        for tm in (0,1):
            for g in ('b','c'):
                t=table(variant(tq,tm,g))
                r=search(t)
                extra=6*(tq+tm)  # as rccx in core, both sides
                print(tq,tm,g,'n',len(r), [(x[0]+extra,x[1],x[2]) for x in r[:4]], flush=True)
