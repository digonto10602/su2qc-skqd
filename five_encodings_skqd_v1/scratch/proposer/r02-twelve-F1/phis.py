import numpy as np, itertools, sys
from jsearch import table
rows=table((0,0,0))
C=np.array([r[0]+(0,) for r in rows],np.uint8); B=np.array([r[1]+(1,) for r in rows],np.uint8)
D=C^B
print('delta cols'); print(D.T)
def g2rank(M):
    M=[int(''.join(map(str,r)),2) for r in M]; basis=[]
    for x in M:
        for bb in basis: x=min(x,x^bb)
        if x: basis.append(x)
    return len(basis)
cols=[tuple(D[:,t]) for t in range(7)]
one=tuple([1]*13)
print('rank of delta cols + 1:',g2rank([cols[t] for t in range(7)]+[one]))
# linear forms over 7 wires with weight<=maxw, plus constant
maxw=int(sys.argv[1])
forms=[]
for w in range(1,maxw+1):
    for s in itertools.combinations(range(7),w):
        for k in (0,1):
            forms.append((s,k))
def ev(form,X):
    s,k=form; return (X[:,list(s)].sum(1)+k)%2
phis={}
for f1,f2 in itertools.combinations(forms,2):
    if set(f1[0])==set(f2[0]): continue
    phi=tuple((ev(f1,C)*ev(f2,C))^(ev(f1,B)*ev(f2,B)))
    w=len(f1[0])+len(f2[0])
    if phi not in phis or phis[phi][0]>w: phis[phi]=(w,f1,f2)
print(len(phis),'distinct phis')
# target subspace: span of delta cols 0,4,5 modulo const
need=[cols[0],cols[4],cols[5]]
def inspan(vecs,targets):
    return g2rank(vecs+[one])==g2rank(vecs+[one]+targets)
P=list(phis.items())
# rank-3 combos: pick phis that reduce
res=[]
basisrank=g2rank(need+[one])
cand=[(p,i) for p,i in P if g2rank(need+[one]+[list(p)])==basisrank]  # phi in span(need,1)
print('phis inside span:',len(cand))
for (p1,i1),(p2,i2),(p3,i3) in itertools.combinations(cand,3):
    if inspan([list(p1),list(p2),list(p3)],need):
        res.append((i1[0]+i2[0]+i3[0],i1,i2,i3))
res.sort(key=lambda r:r[0])
for r in res[:20]: print(r)
print(len(res))
