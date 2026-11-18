# trace strong pair through prefixes of W; find cheapest literal set for a 2-level rotation
from wb import *
from t7 import W
import itertools
c = ctx(1)
full = W()
S = np.asarray(c.states); H = np.asarray(c.h)
for L in range(len(full.ops)+1):
    C = Circ(7); C.ops = full.ops[:L]
    U = C.U(); V = U[:, S]; Hp = V@H@V.conj().T
    img = set(np.where(np.abs(V).sum(1)>1e-9)[0].tolist())
    # strong: entries with |Hp|>0.9
    big = np.argwhere(np.abs(Hp)>0.9)
    if len(big)!=2:
        print(L, full.ops[L-1][0] if L else '-', 'strong not a basis pair', len(big)); continue
    a,b = big[0]
    D = a^b; bits=[i for i in range(7) if D>>i&1]
    best=None
    for t in bits:
        # after CX(t->others in D), pair differs only in t; map all image codes
        def mp(x):
            if x>>t&1:
                for o in bits:
                    if o!=t: x ^= 1<<o
            return x
        imgm = set(mp(x) for x in img)
        a2 = mp(a); rest=[i for i in range(7) if i!=t]
        for k in range(0,7):
            for Ls in itertools.combinations(rest,k):
                ok=True
                for x in imgm:
                    if all(((x>>i)&1)==((a2>>i)&1) for i in Ls) and (x & ~(1<<t)) != (a2 & ~(1<<t)):
                        ok=False;break
                if ok: break
            if ok: break
        cand=(k, t, Ls)
        if best is None or cand[0]<best[0]: best=cand
    print(L, full.ops[L-1] if L else '-', bs(a), bs(b), 'img',len(img), 'best (nlit,pivot,lits)', best, 'pivotCX', len(bits)-1)
