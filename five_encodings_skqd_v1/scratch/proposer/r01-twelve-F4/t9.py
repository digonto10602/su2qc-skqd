from wb import *
from t7 import W
import itertools
c = ctx(1)
full = W()
S = np.asarray(c.states); H = np.asarray(c.h)
for L in range(21, len(full.ops)+1):
    C = Circ(7); C.ops = full.ops[:L]
    U = C.U(); V = U[:, S]; Hp = V@H@V.conj().T
    pairs=[]
    for i in range(128):
        for j in range(i+1,128):
            if abs(Hp[i,j])>1e-9: pairs.append((i,j,abs(Hp[i,j])>0.9))
    strong=[p for p in pairs if p[2]][0]; weak=[p for p in pairs if not p[2]]
    ds=set(a^b for a,b,_ in weak)
    if len(ds)!=1: print(L,'weak diffs not uniform'); continue
    d=ds.pop(); a,b,_=strong; T=a^b^d
    Tb=[i for i in range(7) if T>>i&1]
    rest=[i for i in range(7) if not T>>i&1]
    found=None
    for k in range(1,5):
        for lits in itertools.combinations(rest,k):
            for target in (a,b):
                other = b if target==a else a
                val=lambda x: all(((x>>i)&1)==((target>>i)&1) for i in lits)
                if val(other): continue
                if all(val(w1)==val(w2) for w1,w2,_ in weak):
                    found=(k,lits,bs(target)); break
            if found: break
        if found: break
    print(L, full.ops[L-1], 'd',bs(d),'strong',bs(a),bs(b),'T',bs(T),'g',found)
