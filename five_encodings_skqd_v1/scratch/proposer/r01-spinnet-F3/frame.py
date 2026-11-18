import numpy as np, itertools, sys
sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from sim import *
def analyse(n,states,h,W,L,tol=1e-9):
    m=len(states); C=np.zeros((2**n,m),complex)
    for i,s in enumerate(states): C[s,i]=1
    WC=run(W,n,C); WCh=WC@h
    rest=[w for w in range(n) if w!=L]
    g={}; ok=True; maxres=0
    for r in range(2**(n-1)):
        # build index with L bit
        base=0
        for k,w in enumerate(rest):
            if (r>>k)&1: base|=1<<w
        i0=base; i1=base|(1<<L)
        a0=WC[i0]; a1=WC[i1]; b0=WCh[i0]; b1=WCh[i1]
        # need g*a1 = b0, g*a0 = b1
        den=np.vdot(a1,a1).real+np.vdot(a0,a0).real
        if den<1e-12:
            if np.linalg.norm(b0)+np.linalg.norm(b1)>tol: return None
            continue
        gv=(np.vdot(a1,b0)+np.vdot(a0,b1))/den
        res=np.linalg.norm(gv*a1-b0)+np.linalg.norm(gv*a0-b1)
        if res>1e-7 or abs(gv.imag)>1e-7: return None
        g[r]=gv.real
    return g,rest
def walsh_cost(g,nb):
    """min over subsets S of bit positions such that g is a function of S bits on defined points; cost 2^|S| (0 if const)"""
    best=None
    keys=list(g)
    for size in range(nb+1):
        for S in itertools.combinations(range(nb),size):
            f={}; good=True
            for r in keys:
                k=tuple((r>>b)&1 for b in S)
                if k in f and abs(f[k]-g[r])>1e-9: good=False;break
                f[k]=g[r]
            if good:
                allzero=all(abs(v)<1e-12 for v in g.values())
                c=0 if (size==0) else 2**size
                return c,S,f
    return None

def tour_cost(terms):
    import itertools
    terms=[frozenset(t) for t in terms if len(t)>0]
    if not terms: return 0
    best=None
    if len(terms)>7:
        # greedy
        cur=frozenset(); rem=list(terms); c=0
        while rem:
            nx=min(rem,key=lambda t:len(cur^t)); c+=len(cur^nx); cur=nx; rem.remove(nx)
        return c+len(cur)
    for perm in itertools.permutations(terms):
        c=0; cur=frozenset()
        for t in perm: c+=len(cur^t); cur=t
        c+=len(cur)
        if best is None or c<best: best=c
    return best
def walsh_cost2(g,nb,maxS=4,maxterms=6):
    import itertools
    keys=list(g); best=(10**9,None,None)
    for size in range(0,min(nb,maxS)+1):
        if 2**size>=best[0] and size>0: break
        for S in itertools.combinations(range(nb),size):
            # check function of S
            f={}; good=True
            for r in keys:
                k=tuple((r>>b)&1 for b in S)
                if k in f and abs(f[k]-g[r])>1e-9: good=False;break
                f[k]=g[r]
            if not good: continue
            pts=list(f); vals=np.array([f[p] for p in pts])
            allT=[T for k in range(1,size+1) for T in itertools.combinations(range(size),k)]
            found=None
            for nt in range(0,min(len(allT),maxterms)+1):
                cands=[]
                for Ts in itertools.combinations(allT,nt):
                    A=np.array([[1.0]+[(-1)**sum(p[i] for i in T) for T in Ts] for p in pts])
                    c,res,rk,sv=np.linalg.lstsq(A,vals,rcond=None)
                    if np.abs(A@c-vals).max()<1e-9:
                        cost=tour_cost([[S[i] for i in T] for T in Ts])
                        cands.append((cost,Ts,c))
                if cands:
                    cmin=min(cands,key=lambda x:x[0])
                    if found is None or cmin[0]<found[0]: found=cmin
                    if nt>=3: break
            if found and found[0]<best[0]:
                best=(found[0],S,[( [S[i] for i in T],cf) for T,cf in zip(found[1],found[2][1:])],found[2][0])
    return best

class Fast:
    def __init__(self,n,states,h,L):
        self.n=n; self.L=L; self.h=h
        rest=[w for w in range(n) if w!=L]; self.rest=rest
        i0=[]
        for r in range(2**(n-1)):
            base=0
            for k,w in enumerate(rest):
                if (r>>k)&1: base|=1<<w
            i0.append(base)
        self.i0=np.array(i0); self.i1=self.i0|(1<<L)
    def g(self,WC,tol=1e-7):
        WCh=WC@self.h
        A0=WC[self.i0]; A1=WC[self.i1]; B0=WCh[self.i0]; B1=WCh[self.i1]
        den=(np.abs(A0)**2).sum(1)+(np.abs(A1)**2).sum(1)
        num=(np.conj(A1)*B0).sum(1)+(np.conj(A0)*B1).sum(1)
        defined=den>1e-12
        gv=np.where(defined,num/np.where(defined,den,1),0)
        res=np.abs(gv[:,None]*A1-B0).sum(1)+np.abs(gv[:,None]*A0-B1).sum(1)
        if res.max()>tol: return None
        if np.abs(gv.imag).max()>tol: return None
        return {int(r):float(gv[r].real) for r in np.nonzero(defined)[0]}
