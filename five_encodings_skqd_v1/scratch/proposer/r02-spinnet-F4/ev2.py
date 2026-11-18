from ev import *
from lib0 import _gray_cost, _tour, _cx_cost, _lower, _Sp, _sim, _expand
import itertools
def tourcost(terms):
    ts=[frozenset(t) for t in terms]
    return _gray_cost(ts)[0] if len(ts)<=7 else _tour(ts)[0]
def fit_signs(pts, rest, maxs=2, cand=None):
    """pts: dict pattern tuple over rest -> value. try sign factors Z_S0."""
    best=None
    cw=list(range(len(rest))) if cand is None else [rest.index(c) for c in cand if c in rest]
    for k in range(0,maxs+1):
        for S0 in itertools.combinations(cw,k):
            p2={z:(v*(-1)**sum(z[i] for i in S0)) for z,v in pts.items()}
            terms=walsh_fit(p2,rest)
            S0w=frozenset(rest[i] for i in S0)
            tt=[(frozenset(S)^S0w,c) for S,c in terms]
            c=tourcost([S for S,_ in tt])
            if best is None or c<best[0]: best=(c,tt)
    return best
def align2(d, ops, nq, P, maxs=2, cand=None):
    h=np.asarray(d['h']); m=h.shape[0]
    psi=simulate(d,ops,nq)
    keep=np.abs(psi.v)>1e-12
    rows=psi.r[keep]; cols=psi.c[keep]; vals=psi.v[keep]
    occ=np.unique(rows)
    Po=np.zeros((len(occ),m),complex)
    np.add.at(Po,(np.searchsorted(occ,rows),cols),vals)
    PoH=Po@h
    occset={int(o):i for i,o in enumerate(occ)}
    bit=1<<P; w={}
    for q,i in occset.items():
        row=Po[i]; nzk=np.nonzero(np.abs(row)>1e-12)[0]
        partner=q^bit
        pv = PoH[occset[partner]] if partner in occset else np.zeros(m,complex)
        ratios=pv[nzk]/row[nzk]; v=ratios[0]
        if np.max(np.abs(ratios-v))>1e-9: return None
        zk=np.abs(row)<=1e-12
        if np.any(np.abs(pv[zk])>1e-9): return None
        z=q&~bit
        gg = v if not (q>>P)&1 else np.conj(v)
        if z in w and abs(w[z]-gg)>1e-9: return None
        w[z]=gg
    for q,i in occset.items():
        if (q^bit) not in occset and np.max(np.abs(PoH[i]))>1e-9: return None
    vv=np.array([x for x in w.values() if abs(x)>1e-9])
    if len(vv)==0: return None
    ph=vv[np.argmax(np.abs(vv))]; ph/=abs(ph)
    rr={z:(x/ph) for z,x in w.items()}
    if max(abs(x.imag) for x in rr.values())>1e-9: return None
    rest=[q for q in range(nq) if q!=P]
    pts={tuple((z>>q)&1 for q in rest): float(x.real) for z,x in rr.items()}
    c,tt=fit_signs(pts,rest,maxs,cand)
    return c,dict(P=P,terms=tt,ph=ph,walk=c,nrot=len(tt))
