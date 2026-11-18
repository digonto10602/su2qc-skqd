import pickle
import itertools, numpy as np
exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/search8.py').read().split("# y0 chain per block")[0])
# chains with centers at (0,0,y)
CH=[(tau,y,C,P1,P2) for tau,y,C,P1,P2 in weak]
pts=np.array([[y,t[0],t[1],t[2]] for t,y,C,P1,P2 in CH])
allM=np.array(list(itertools.product(range(8),repeat=5)))
AFF=allM[:,0:1].repeat(12,1).copy()
for k in range(4): AFF^=np.outer(allM[:,k+1],np.ones(12,int))*pts[:,k][None,:]
def rank3(cols):
    basis=[]
    for c in cols:
        for b in basis: c=min(c,c^b)
        if c: basis.append(c)
    return len(basis)
RANK=np.array([rank3(list(m[1:])) for m in allM])
res=[]
for n in (1,2,3):
    for seq in itertools.product(T,repeat=n):
        if sum(1 for g in seq if g[0]!=(0,1))>2: continue
        W=None; ok=True; info=[]
        for tau,y,C,P1,P2 in CH:
            c,a,b=C,P1,P2
            for g in seq: c=ap(g,tau,c);a=ap(g,tau,a);b=ap(g,tau,b)
            if W is None: W=a^b
            elif a^b!=W: ok=False;break
            info.append((c^a,c^b))
        if not ok: continue
        # shift after alignment applied to centers: need c^s ^ leaf = U  => s in {c^a^U, c^b^U}
        for U in range(8):
            allowed=np.zeros((12,8),bool)
            for k,(oa,ob) in enumerate(info):
                allowed[k,oa^U]=True; allowed[k,ob^U]=True
            okm=allowed[np.arange(12)[None,:],AFF].all(1)
            if okm.any():
                r=RANK[okm].min()
                idx=np.where(okm&(RANK==r))[0][0]
                res.append((r,sum(gcost(g) for g in seq),seq,W,U,tuple(allM[idx])))
res.sort(key=lambda r:(r[0]*3+r[1]))
print(len(res))
import collections
print(collections.Counter((int(r[0]),r[1]) for r in res))
for r in res[:12]: print(r)
pickle.dump(res,open("s9.pkl","wb"))
