import numpy as np, math, itertools, lib
def start(states):
    m=len(states)
    return lib._Sp(np.array(states,np.int64),np.arange(m),np.ones(m,complex),m)
def run(psi,ops):
    p=lib._Sp(psi.r.copy(),psi.c.copy(),psi.v.copy(),psi.m)
    for o in ops: lib._sim(p,o)
    return p
def check(psi,h,P,nq,cand,maxs=1,fit=True):
    m=h.shape[0]
    keep=np.abs(psi.v)>1e-12
    rows,cols,vals=psi.r[keep],psi.c[keep],psi.v[keep]
    occ=np.unique(rows)
    Po=np.zeros((len(occ),m),complex)
    np.add.at(Po,(np.searchsorted(occ,rows),cols),vals)
    PoH=Po@h
    occset={int(o):i for i,o in enumerate(occ)}
    bit=1<<P; w={}
    for q,i in occset.items():
        row=Po[i]; nzk=np.nonzero(np.abs(row)>1e-12)[0]
        partner=q^bit
        pv=PoH[occset[partner]] if partner in occset else np.zeros(m,complex)
        ratios=pv[nzk]/row[nzk]; v=ratios[0]
        if np.max(np.abs(ratios-v))>1e-9: return None
        zk=np.abs(row)<=1e-12
        if np.any(np.abs(pv[zk])>1e-9): return None
        z=q&~bit
        gg=v if not (q>>P)&1 else np.conj(v)
        if z in w and abs(w[z]-gg)>1e-9: return None
        w[z]=gg
    for q,i in occset.items():
        if (q^bit) not in occset and np.max(np.abs(PoH[i]))>1e-9: return None
    vv=np.array([x for x in w.values() if abs(x)>1e-9])
    if len(vv)==0: return None
    ph=vv[np.argmax(np.abs(vv))]; ph/=abs(ph)
    rr={z:(x/ph) for z,x in w.items()}
    if max(abs(x.imag) for x in rr.values())>1e-9: return None
    if not fit: return True
    rest=[q for q in range(nq) if q!=P]
    pts={tuple((z>>q)&1 for q in rest): float(x.real) for z,x in rr.items()}
    c,tt=lib.fit_signs(pts,rest,cand,maxs)
    return c,tt,ph
