from base import *
import exp, fast, itertools, sys
k=sys.argv[1]; maxlen=int(sys.argv[2])
c=exp.Case2(int(D[k]['n']), D[k]['roles'], [int(s) for s in D[k]['states']], np.asarray(D[k]['h']))
(desc,sup),r=lib.choose(c)
base=r[0]; print(k,'base',base,desc,flush=True)
desc=tuple(desc)+((0,)*(13-len(desc)))
# prefix: frame with no tail and no margolus: build with sub=() and then strip margolus ops
def prefix_ops(d):
    d2=list(d); d2[10]=(); d2[11]=(0,)
    ops,nq,cand=c.frame(tuple(d2))
    # margolus is last item: remove ('marg',..) and X conj
    tw=c.vx if d[5]=='x' else c.vy
    i=max(j for j,o in enumerate(ops) if o[0] in ('marg','margn'))
    return ops[:i], nq, cand
L=c.L; vx,vy=c.vx,c.vy
res=[]
for gz in range(4):
  for bell in (0,1):
    d=(desc[0],desc[1],desc[2],gz,bell)+desc[5:]
    pre,nq,cand=prefix_ops(d)
    # strip trailing x of conj (p1,p2==0 => x gates before marg) : rebuild cleanly
    while pre and pre[-1][0]=='x': pre=pre[:-1]
    M=[o for o in pre if o[0]=='cx'][-3][2] if False else None
    psi0=fast.run(fast.start(c.states),pre)
    # find M wire: target of the cx after L' (last cx before bell that targets a link wire)
    lk=set(c.xo+c.yo)
    Mw=[o for o in pre if o[0]=='cx' and o[2] in lk][-1][2]
    flags=list(range(c.n,nq))
    wires=[L,Mw,vx,vy]+flags
    V=[]
    for a in wires:
        for b in wires:
            if a==b: continue
            for g in ('cx','cz','ch'):
                if g=='cz' and a>b: continue
                if b in (L,Mw) and g!='cz': continue
                if b in flags and g!='cz': continue
                V.append((g,a,b))
    margs=[]
    for t in (vx,vy):
        for p1 in (0,1):
            for p2 in (0,1):
                for orient in (0,1):
                    for mk in ('marg','margn'):
                        X=[('x',cc) for cc,pol in ((L,p1),(Mw,p2)) if not pol]
                        a_,b_=(L,Mw) if orient==0 else (Mw,L)
                        margs.append(X+[(mk,a_,b_,t)]+X)
    n=0
    for ln in range(0,maxlen+1):
        for seq in itertools.product(V,repeat=ln):
            for mg in margs:
                for pos in range(ln+1):
                    tail=list(seq[:pos])+mg+list(seq[pos:])
                    psi=fast.run(psi0,tail); n+=1
                    ok=fast.check(psi,c.h,L,nq,cand,fit=False)
                    if ok:
                        rr=fast.check(psi,c.h,L,nq,cand,maxs=1)
                        cost=2*lib._cx_cost(pre+tail)+rr[0]
                        res.append((cost,len(rr[1]),gz,bell,tail))
    print('gz',gz,'bell',bell,'evals',n,'found',len(res),'best',min(res,key=lambda x:x[:2])[:2] if res else None,flush=True)
res.sort(key=lambda x:x[:2])
for x in res[:8]: print(x)
