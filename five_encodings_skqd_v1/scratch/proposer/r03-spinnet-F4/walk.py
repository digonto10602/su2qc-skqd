import numpy as np, itertools, random
def toggles_from_order(order):
    seq=[]; cur=frozenset()
    for S in list(order)+[frozenset()]:
        for w in sorted(cur ^ S): seq.append(w)
        cur=S
    return seq
def visited(seq):
    P=[frozenset()]; cur=set()
    for w in seq[:-1]:
        cur^={w}; P.append(frozenset(cur))
    return P
class Fit:
    def __init__(self, pts, rest):
        self.pos={w:i for i,w in enumerate(rest)}
        self.Z=np.array(list(pts),int).reshape(len(pts),len(rest))
        self.v=np.array([pts[z] for z in pts],float)
        self.cache={}
    def col(self,S):
        if S not in self.cache:
            self.cache[S]=np.prod(1-2*self.Z[:,[self.pos[w] for w in S]],axis=1) if S else np.ones(len(self.v))
        return self.cache[S]
    def ok(self, Ps):
        Ps=list(dict.fromkeys(Ps))
        A=np.stack([self.col(S) for S in Ps],1)
        x,*_=np.linalg.lstsq(A,self.v,rcond=None)
        return np.max(np.abs(A@x-self.v))<1e-9, Ps, x
def improve(seq, fit, iters=3000, seed=0):
    rng=random.Random(seed)
    best=list(seq)
    cur=list(seq)
    assert fit.ok(visited(cur))[0]
    for it in range(iters):
        improved=False
        n=len(cur)
        pairs=[(i,j) for i in range(n) for j in range(i+1,n) if cur[i]==cur[j]]
        rng.shuffle(pairs)
        for i,j in pairs:
            t=cur[:i]+cur[i+1:j]+cur[j+1:]
            if fit.ok(visited(t))[0]:
                cur=t; improved=True; break
        if improved:
            if len(cur)<len(best): best=list(cur)
            continue
        # random swap of adjacent toggles (neutral move) keeping feasibility
        for _ in range(20):
            i=rng.randrange(len(cur)-1)
            t=cur[:]; t[i],t[i+1]=t[i+1],t[i]
            if fit.ok(visited(t))[0]:
                cur=t; break
    return best
