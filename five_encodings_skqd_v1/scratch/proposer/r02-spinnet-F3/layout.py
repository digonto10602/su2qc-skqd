import numpy as np, itertools, sys
sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from walsh import tour
nb=4
pts=np.arange(16)
def ch(m): return np.array([1-2*(bin(p&m).count('1')&1) for p in pts],float)
CH={m:ch(m) for m in range(16)}
vals=np.array([0,1/8,-1/8,1/4,-1/4,3/8,-3/8,1/2,-1/2,3/4,-3/4,1,-1])
zneed=int(sys.argv[1]) if len(sys.argv)>1 else 6
res=[]
for k in (3,):
    for S in itertools.combinations(range(1,16),k):
        cost,_=tour(list(S))
        A=np.stack([CH[0]]+[CH[m] for m in S],1)  # 16 x (k+1)
        C=np.array(list(itertools.product(vals,repeat=k+1)))  # n x (k+1)
        C=C[np.all(C[:,1:]!=0,axis=1)]
        V=C@A.T  # n x 16
        z=(np.abs(V)<1e-9).sum(1); o=(np.abs(np.abs(V)-1)<1e-9).sum(1); hf=(np.abs(np.abs(V)-0.5)<1e-9).sum(1)
        ok=(z>=zneed)&(o>=1)&(hf>=7)
        if ok.any():
            i=np.nonzero(ok)[0][0]; [res.append((cost,k,S,C[j].tolist())) for j in np.nonzero(ok)[0][1:4]]
            res.append((cost,k,S,C[i].tolist()))
    print('k',k,'found',len(res), min(res)[:3] if res else None, flush=True)
res.sort()
for r in res[:10]: print(r)
