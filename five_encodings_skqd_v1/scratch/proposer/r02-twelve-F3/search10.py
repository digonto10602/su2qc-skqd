import pickle, itertools, numpy as np
exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/search8.py').read().split("# y0 chain per block")[0])
res=pickle.load(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/s9.pkl','rb'))
seqs=[]
seen=set()
for r in res:
    if r[1]<=17 and r[2] not in seen: seen.add(r[2]); seqs.append((r[1],r[2]))
print(len(seqs))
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
def lin(seq,tau):
    def f(x):
        for g in seq: x=ap(g,tau,x)
        return x
    return f
out=[]
for cost,seq in seqs:
    inv={}
    for tau in taus:
        f=lin(seq,tau); inv[tau]={f(x):x for x in range(8)}
    for Up in range(8):
        allowed=np.zeros((12,8),bool)
        for k,(tau,y,C,P1,P2) in enumerate(CH):
            for P in (P1,P2):
                allowed[k,C^P^inv[tau][Up]]=True
        okm=allowed[np.arange(12)[None,:],AFF].all(1)
        if okm.any():
            r=RANK[okm].min()
            for idx in np.where(okm&(RANK==r))[0][:3]:
                out.append((int(r),cost,seq,Up,tuple(int(v) for v in allM[idx])))
out.sort(key=lambda o:(o[0],o[1]))
print(len(out))
for o in out[:20]: print(o)
