from ev2 import *
from lib0 import _clebsch, mux_ops
import itertools, time, sys

def roles(d):
    r=d['roles']; n=d['n']
    L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
    xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
    btw=sorted(set(w for grp in r['between'] for w in grp))
    return n,L,vx,vy,xo,yo,btw

def marg(c1,c2,t,p1,p2,orient=0):
    X=[('x',c) for c,p in ((c1,p1),(c2,p2)) if not p]
    G=[('marg',c1,c2,t)] if orient==0 else [('marg',c2,c1,t)]
    return X+G+X

def clebsch_ops(L,g,v,ang,variant):
    # UCRy on v: angle ang at (L=1,g=1), 0 elsewhere (variant 'full'), or garbage variants
    if variant=='full':
        terms=[(frozenset(),ang/4),(frozenset([L]),-ang/4),(frozenset([g]),-ang/4),(frozenset([L,g]),ang/4)]
        return mux_ops(v,'y',terms,0.5)
    # walsh angles a_S ; ops: ry(a0) cx(c1) ry(a1) cx(c2) ry(a2) cx(c3) ry(a3) ; parity sequence
    seqs={'gg':[L,g,L], 'gL':[g,L,g], 'gLg':[L,g]}  # parity path ∅->L->Lg->g  (garbage g) etc.
    path=seqs[variant]
    # nodes visited: ∅, then cumulative parities
    nodes=[frozenset()]; cur=frozenset()
    for w in path:
        cur=cur^{w}; nodes.append(cur)
    coef={frozenset():ang/4, frozenset([L]):-ang/4, frozenset([g]):-ang/4, frozenset([L,g]):ang/4}
    if variant=='gLg':
        # only 2 rotations available in nodes {L},{L,g} besides ∅ -> need ∅ term too
        pass
    ops=[]
    for i,nd in enumerate(nodes):
        a=coef.get(nd,0.0)
        if abs(a)>1e-15: ops.append(('ry',a,v))   # ry(2*0.5*a)? mux_ops uses ('ry', 2*scale*coef) with scale .5 -> angle = coef
        if i<len(path): ops.append(('cx',path[i],v))
    return ops

def prefix(d, piv_end='x', clv='full', flagkind='rccx'):
    n,L,vx,vy,xo,yo,btw=roles(d)
    h=np.asarray(d['h']); states=[int(s) for s in d['states']]
    ops=[]; nq=n; flags={}
    q={}
    for E,o,v in (('x',xo,vx),('y',yo,vy)):
        if len(o)==2:
            gq=nq; nq+=1; flags[E]=gq
            ops.append(('rccx',o[0],o[1],gq))
    for E,o,v in (('x',xo,vx),('y',yo,vy)):
        if E in flags:
            ang=_clebsch(states,h,L,v,o)
            if ang is not None and abs(ang)>1e-12:
                ops+=clebsch_ops(L,flags[E],v,ang,clv)
    for E,o,v in (('x',xo,vx),('y',yo,vy)):
        if len(o)==2:
            ops.append(('cx',o[0],o[1])); q[E]=o[1]
        else: q[E]=o[0]
    other='y' if piv_end=='x' else 'x'
    ops.append(('cx',q[piv_end],L)); ops.append(('cx',q[piv_end],q[other]))
    Mw=q[other]
    return ops,nq,dict(L=L,M=Mw,vx=vx,vy=vy,flags=flags,btw=btw,q=q,xo=xo,yo=yo)

def blocks(info, extra_ones=None):
    L,M,vx,vy=info['L'],info['M'],info['vx'],info['vy']
    ones=[[('cz',L,vx)],[('cz',L,vy)],[('ch',vy,vx)],[('ch',vx,vy)]] if extra_ones is None else extra_ones
    for gz in range(4):
        G=([('z',vx)] if gz&1 else [])+([('z',vy)] if gz&2 else [])
        for bell in range(2):
            p,qq=(vx,vy) if bell==0 else (vy,vx)
            B=[('cx',p,qq),('ch',qq,p)]
            for t in (vx,vy):
                for p1 in (0,1):
                    for p2 in (0,1):
                        for o in (0,1):
                            Mg=marg(L,M,t,p1,p2,o)
                            for k in range(0,3):
                                for sub in itertools.permutations(range(len(ones)),k):
                                    items=[ones[i] for i in sub]+[Mg]
                                    for perm in set(itertools.permutations(range(len(items)))):
                                        seq=G+B+sum([items[i] for i in perm],[])
                                        yield (gz,bell,t,p1,p2,o,sub,perm),seq

def evaluate(d, pre, nq, info, seq, cand):
    F=pre+seq
    rr=align2(d,F,nq,info['L'],maxs=2,cand=cand)
    if rr is None: return None
    return 2*fcost(F)+rr[0], fcost(F), rr[0], rr[1]['nrot']

def search_case(key, piv_end='x', clv='full', maxk=2, verbose=True):
    d=D[key]
    pre,nq,info=prefix(d,piv_end,clv)
    cand=list(set(info['btw']+list(info['flags'].values())+info['xo']+info['yo']))
    res=[]; seen=set()
    t0=time.time()
    for desc,seq in blocks(info):
        if len(desc[6])>maxk: continue
        k=tuple(seq)
        if k in seen: continue
        seen.add(k)
        e=evaluate(d,pre,nq,info,seq,cand)
        if e: res.append((e,desc,seq))
    res.sort(key=lambda x:x[0])
    if verbose: print(key,piv_end,clv,'n_eval',len(seen),'found',len(res),'time',round(time.time()-t0,1), res[0][0] if res else None)
    return res,pre,nq,info
if __name__=='__main__':
    key=sys.argv[1]; pe=sys.argv[2]; clv=sys.argv[3] if len(sys.argv)>3 else 'full'
    mk=int(sys.argv[4]) if len(sys.argv)>4 else 2
    res,pre,nq,info=search_case(key,pe,clv,mk)
    for x in res[:6]: print(x[0],x[1],x[2])
