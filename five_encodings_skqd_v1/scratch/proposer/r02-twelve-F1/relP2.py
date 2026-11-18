import numpy as np, itertools
from sim import *
import parent as pa
from relP import Pvar
an,z,y=7,8,9
def couplings(W,n=10,piv=6):
    V=run(W,n); K=V@H@V.conj().T
    pb=1<<piv; out={}
    for s in range(2**n):
        if s&pb: continue
        k=K[s|pb,s]
        if abs(k)>1e-9: out[s]=k
    # check pair structure: K restricted
    G=np.zeros_like(K)
    for s,k in out.items(): G[s|pb,s]=k; G[s,s|pb]=np.conj(k)
    err=np.abs(G@V-K@V).max()
    return out,err
res=[]
for choice in itertools.product([0,1,2],repeat=6):
    if sum(1 for c in choice if c)<1: continue
    W=Pvar(choice)+pa.negr(1,3,an)+pa.R+pa.F
    cp,err=couplings(W)
    if err>1e-9 or len(cp)!=13:
        print('broken',choice,err,len(cp)); continue
    ph={s:np.angle(k) for s,k in cp.items()}
    # classify mod pi: real or imaginary
    cls={}
    okc=True
    for s,a in ph.items():
        r=(a/(np.pi/2))%2
        if abs(r-round(r))>1e-6: okc=False;break
        cls[s]=int(round(r))%2
    if not okc: continue
    imag=[s for s,c in cls.items() if c==1]; real=[s for s,c in cls.items() if c==0]
    # find literal predicate on wires 0..9 except 6 distinguishing
    lit=None
    if not imag or not real: lit='const'
    else:
        for w in [0,1,2,3,4,5,7,8,9]:
            for pol in (0,1):
                if all(((s>>w)&1)^pol for s in imag) and not any(((s>>w)&1)^pol for s in real): lit=(w,pol)
        if lit is None:
            for w1,w2 in itertools.combinations([0,1,2,3,4,5,7,8,9],2):
                f=lambda s:((s>>w1)^(s>>w2))&1
                if len({f(s) for s in imag})==1 and len({f(s) for s in real})==1 and f(imag[0])!=f(real[0]): lit=('par',w1,w2)
    nrel=sum(1 for c in choice if c)
    res.append((nrel,choice,len(imag),lit))
res.sort(key=lambda r:(-r[0], r[3] is None))
for r in res[:40]: print(r)
print(len(res))
