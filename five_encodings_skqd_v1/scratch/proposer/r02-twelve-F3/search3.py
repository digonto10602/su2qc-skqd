import itertools, numpy as np
exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/search1.py').read().split("res=[]")[0])
el=[g for g in gates if bin(g[1]).count('1')==1 and bin(g[2]).count('1')==1 and bin(g[0][0]).count('1')<=2]
uni=[((0,1),f,v) for (f,v) in trans if bin(f).count('1')==1 and bin(v).count('1')==1]
lib=el+uni
weak.sort()
pts=np.array([[y,t[0],t[1],t[2]] for t,y,C,P1,P2 in weak])  # 12x4
# all affine maps: s0 (3 bits) + M columns (4 x 3 bits)
allM=np.array(list(itertools.product(range(8),repeat=5)))  # s0, cy, c1, c2, c3
def evalaff(allM,pts):
    out=np.repeat(allM[:,0:1],len(pts),1).copy()
    for k in range(4):
        out^=np.outer(allM[:,k+1],np.ones(len(pts),int))*pts[:,k][None,:]
    return out
AFF=evalaff(allM,pts)  # Nmaps x 12
def rank3(cols):
    rows=[c for c in cols if c]; r=0; basis=[]
    for c in cols:
        for b in basis:
            c=min(c,c^b)
        if c: basis.append(c); r+=1
    return r
RANK=np.array([rank3(list(m[1:])) for m in allM])
def mat_of(seq,tau):
    # columns: image of basis vectors (linear per block)
    def ap(x):
        for g in seq: x=apply(g,tau,x)
        return x
    return [ap(1<<k) for k in range(3)]
def matinv_apply(cols,x):
    # solve L s = x by brute force
    for s in range(8):
        v=0
        for k in range(3):
            if (s>>k)&1: v^=cols[k]
        if v==x: return s
results=[]
cnt=0
for n in (4,):
    for seq in itertools.product(lib,repeat=n):
        nt=sum(1 for g in seq if g[0]!=(0,1))
        if nt>2: continue
        W=None; ok=True; info=[]
        for tau,y,C,P1,P2 in weak:
            c,p1,p2=C,P1,P2
            for g in seq: c=apply(g,tau,c);p1=apply(g,tau,p1);p2=apply(g,tau,p2)
            if W is None: W=p1^p2
            elif p1^p2!=W: ok=False;break
            info.append((tau,c^p1,c^p2))
        if not ok: continue
        cnt+=1
        cost=sum(cost_ if False else (3+2*(bin(g[0][0]).count('1')-1) if g[0]!=(0,1) else 1) for g in seq for cost_ in [0])
        # after-shift: s_after in {o1^U, o2^U}; before: L^-1 of that
        for U in range(8):
            for mode in ('after','before'):
                allowed=np.zeros((12,8),bool)
                for k,(tau,o1,o2) in enumerate(info):
                    for o in (o1,o2):
                        s=o^U
                        if mode=='before': s=matinv_apply(mat_of(seq,tau),s)
                        allowed[k,s]=True
                okm=allowed[np.arange(12)[None,:],AFF].all(1)
                if okm.any():
                    r=RANK[okm].min()
                    results.append((r,cost,mode,U,seq))
results.sort(key=lambda x:(x[0],x[1]))
print(cnt,len(results))
for r in results[:30]: print(r)
