import numpy as np, itertools
from t10 import table
from t13 import variant2 as variant
from s12 import TERMS
def tomask(tt): return int(sum(int(b)<<i for i,b in enumerate(tt)))
T=[(c,n,tomask(tt)) for c,n,tt in TERMS]
# literals (cost 0 as XOR component means CX from data -> ancilla: cost 1)
names='x0 x1 y0 y1 p m'.split()
for i in range(6):
    m=sum(1<<u for u in range(64) if (u>>i)&1)
    T.append((1,names[i],m))
F=[(c,n,m) for c,n,m in T]
for a in range(len(T)):
    for b in range(a+1,len(T)):
        F.append((T[a][0]+T[b][0], T[a][1]+' ^ '+T[b][1], T[a][2]^T[b][2]))
FULL=(1<<64)-1
Fm=np.array([m for _,_,m in F],dtype=np.uint64); Fc=np.array([c for c,_,_ in F])
print('functions',len(F),flush=True)
def search(angd, top=5):
    cls={}
    for u in range(64):
        a=int(round(angd.get(u,0))); cls[a]=cls.get(a,0)|(1<<u)
    C=list(cls.values())
    best=[]
    for i,(cf,nf,mf) in enumerate(F):
        if cf*2+4 >= (best[-1][0] if len(best)>=top else 10**9): continue
        regs=[]
        for R in (mf, FULL^mf):
            pres=[c&R for c in C if c&R]
            regs.append(pres)
        if any(len(p)>2 for p in regs): continue
        seps=[p for p in regs if len(p)==2]
        for pols in itertools.product((0,1),repeat=len(seps)):
            M=0;V=0
            for (X,Y),pol in zip(seps,pols):
                M|=X|Y; V|= (X if pol else Y)
            if M==0:
                cand=[(0,'const')]  # f alone suffices -> mux k=1
                tot=2*cf+2; best.append((tot,nf,'-')); continue
            ok=np.where(((Fm^np.uint64(V))&np.uint64(M))==0)[0]
            if len(ok)==0: continue
            j=ok[np.argmin(Fc[ok])]
            best.append((2*(cf+Fc[j])+4, nf, F[j][1]))
            best.sort(key=lambda r:r[0]); best=best[:top]
    return best
if __name__=='__main__':
    for tq in (0,1):
        for tm in (0,1):
            for g in ('b','c'):
                t=table(variant(tq,tm,g))
                r=search(t)
                print(tq,tm,g,[(x[0]+6*(tq+tm),x[1],x[2]) for x in r[:3]],flush=True)
