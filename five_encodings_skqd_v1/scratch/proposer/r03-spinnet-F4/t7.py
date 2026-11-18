from base import *
import walk
tot0=tot1=0
for k in D:
    c=case(k)
    (desc,sup),r=lib.choose(c)
    cost,F,nq,terms,ph=r
    S=[frozenset(t) for t,_ in terms]
    _,order=lib._gray_cost(S) if len(S)<=7 else lib._tour(S)
    # pts from align
    occ,Po=lib._image(c.states,c.h,F)
    # recompute pts like align
    res=None
    import numpy as np
    m=len(c.states); PoH=Po@c.h; occset={int(o):i for i,o in enumerate(occ)}; bit=1<<c.L; w={}
    for q,i in occset.items():
        row=Po[i]; nzk=np.nonzero(np.abs(row)>1e-12)[0]; partner=q^bit
        pv=PoH[occset[partner]] if partner in occset else np.zeros(m,complex)
        v=(pv[nzk]/row[nzk])[0]; z=q&~bit
        w[z]=v if not (q>>c.L)&1 else np.conj(v)
    rr={z:(x/ph) for z,x in w.items()}
    rest=[q for q in range(nq) if q!=c.L]
    pts={tuple((z>>q)&1 for q in rest): float(x.real) for z,x in rr.items()}
    fit=walk.Fit(pts,rest)
    seq=walk.toggles_from_order(order)
    w0=len(seq)
    best=min((walk.improve(seq,fit,iters=300,seed=s) for s in range(4)),key=len)
    print(k,'walk',w0,'->',len(best),flush=True)
    tot0+=w0; tot1+=len(best)
print(tot0,tot1)
