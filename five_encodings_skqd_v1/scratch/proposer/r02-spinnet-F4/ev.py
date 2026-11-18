import numpy as np, math, pickle, itertools
from lib0 import _Sp, _sim, _expand, walsh_fit, _gray_cost, _tour, _cx_cost, _lower
D=pickle.load(open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-spinnet-F4/cases.pkl","rb"))

def simulate(d, ops, nq):
    st=[int(s) for s in d['states']]; m=len(st)
    psi=_Sp(np.array(st,np.int64), np.arange(m), np.ones(m,complex), m)
    for o in ops:
        if o[0]=='margi':
            for oo in _expand(('marg',)+o[1:], inv=True): _sim(psi,nq,oo)
        elif o[0]=='cz':
            _sim(psi,nq,('h',o[2])); _sim(psi,nq,('cx',o[1],o[2])); _sim(psi,nq,('h',o[2]))
        else: _sim(psi,nq,o)
    return psi

def align(d, ops, nq, pivots=None, verbose=False):
    """returns (best walk cost, info) or None"""
    h=np.asarray(d['h']); m=h.shape[0]
    psi=simulate(d,ops,nq)
    keep=np.abs(psi.v)>1e-12
    rows=psi.r[keep]; cols=psi.c[keep]; vals=psi.v[keep]
    occ=np.unique(rows)
    Po=np.zeros((len(occ),m),complex)
    np.add.at(Po,(np.searchsorted(occ,rows),cols),vals)
    PoH=Po@h
    best=None
    occset={int(o):i for i,o in enumerate(occ)}
    for P in (pivots if pivots is not None else range(nq)):
        bit=1<<P
        w={}  # z (pattern with P bit cleared) -> G[(z,1),(z,0)]
        ok=True
        for q,i in occset.items():
            row=Po[i]; nzk=np.nonzero(np.abs(row)>1e-12)[0]
            partner=q^bit
            pv = PoH[occset[partner]] if partner in occset else np.zeros(m,complex)
            ratios = pv[nzk]/row[nzk]
            v=ratios[0]
            if np.max(np.abs(ratios-v))>1e-9: ok=False;break
            # also partner row must vanish where row vanishes
            zk=np.abs(row)<=1e-12
            if np.any(np.abs(pv[zk])>1e-9): ok=False;break
            z=q&~bit
            g = v if not (q>>P)&1 else np.conj(v)   # G[partner,q]=v ; if q has P=0 then partner=(z,1): G[(z,1),(z,0)]=v
            if z in w and abs(w[z]-g)>1e-9: ok=False;break
            w[z]=g
        if not ok: continue
        # rows not occupied but PoH nonzero?
        for q in occset:
            pass
        # check: for any row r whose partner has no occupancy, PoH[r] must be 0  (covered above via partner rows of occupied? no)
        bad=False
        for q,i in occset.items():
            if (q^bit) not in occset and np.max(np.abs(PoH[i]))>1e-9: bad=True;break
        if bad: continue
        vv=np.array([x for x in w.values() if abs(x)>1e-9])
        if len(vv)==0: continue
        ph=vv[np.argmax(np.abs(vv))]; ph/=abs(ph)
        rr={z:(x/ph) for z,x in w.items()}
        if max(abs(x.imag) for x in rr.values())>1e-9: continue
        rest=[q for q in range(nq) if q!=P]
        pts={tuple((z>>q)&1 for q in rest): float(x.real) for z,x in rr.items()}
        terms=walsh_fit(pts, rest)
        c=_gray_cost([S for S,_ in terms])[0] if len(terms)<=7 else _tour([S for S,_ in terms])[0]
        info=dict(P=P,terms=terms,ph=ph,walk=c,nrot=len(terms))
        if best is None or c<best[0]: best=(c,info)
    return best

def fcost(ops):
    return sum({'cx':1,'cz':1,'ch':1,'ccx':6,'rccx':3,'marg':3,'margi':3}.get(o[0],0) for o in ops)

def dtable(d, ops, nq, P):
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
        v=pv[nzk[0]]/row[nzk[0]]
        z=q&~bit
        w[z]= v if not (q>>P)&1 else np.conj(v)
    return w
