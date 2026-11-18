import numpy as np, itertools, sys
from jsearch import table
lits=[(w,p) for w in range(7) for p in (0,1)]
TOFF=[]
for (a,pa),(b,pb) in itertools.combinations(lits,2):
    if a==b: continue
    for t in range(7):
        if t in (a,b): continue
        TOFF.append((a,pa,b,pb,t))
def apply(X,g):
    a,pa,b,pb,t=g
    X=X.copy(); X[:,t]^=(X[:,a]^pa)&(X[:,b]^pb); return X
maxd=int(sys.argv[1])
def vrank(D):
    vs=[int(''.join(map(str,D[:,t])),2) for t in range(D.shape[1])]+[(1<<D.shape[0])-1]
    basis=[]
    for x in vs:
        for bb in basis: x=min(x,x^bb)
        if x: basis.append(x)
    return len(basis)-1
results=[]
def rec(C,B,seq):
    D=C^B
    if (D==D[0]).all():
        results.append((len(seq),int(D[0].sum())-1,seq[:],tuple(D[0])))
        return
    if len(seq)==maxd: return
    if vrank(D)>maxd-len(seq): return
    # prune: rank of variable cols must be <= remaining depth
    for g in TOFF:
        rec(apply(C,g),apply(B,g),seq+[g])
for tg in itertools.product([0,1],repeat=3):
    rows=table(tg)
    C=np.array([r[0]+(0,) for r in rows],np.uint8); B=np.array([r[1]+(1,) for r in rows],np.uint8)
    results.clear()
    rec(C,B,[])
    print(tg,len(results))
    for r in sorted(results,key=lambda r:(r[0],r[1]))[:5]: print('  ',r)
