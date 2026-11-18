import sys, time, math, itertools, json
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T

def prefix4(ctx, pol, orient, lm):
    n=ctx.n_data; L,vx,vy,ox,oy=P.roles(ctx)
    ends=[(vx,ox),(vy,oy)]
    inter=[]
    for v,o in ends:
        if len(o)==2:
            beta=P.bright_beta(ctx,v,o[0],o[1],L)
            rot=beta is not None and abs(beta)>1e-9
            inter.append((v,o,beta if rot else 0.0))
    ops=[]; flags={}
    for i,(v,o,beta) in enumerate(inter):
        f=n+i
        p0,p1=pol.get(v,(0,0)) if beta==0.0 else (0,0)
        xs=[('x',o[0])]*p0+[('x',o[1])]*p1
        ops+=xs+P.marg(o[0],o[1],f)+xs
        flags[v]=(f,beta)
    for v,(f,beta) in flags.items():
        if beta!=0.0: ops+=P.c2ry(f,L,v,-2*beta)
    q={}
    for v,o in ends:
        if len(o)==2:
            a,b=(o[0],o[1]) if orient.get(v,0)==0 else (o[1],o[0])
            ops.append(('cx',a,b)); q[v]=b
        else: q[v]=o[0]
    qx,qy=q[vx],q[vy]
    lsrc,mtgt=lm  # lsrc in 'x','y'; mtgt in 'x','y'
    ls=qx if lsrc=='x' else qy
    mt=qy if mtgt=='y' else qx
    ms=qx if mt==qy else qy
    ops+=[('cx',ls,L),('cx',ms,mt)]
    return ops,len(inter),mt,flags

def fullcost(st,h,N,L,W,shifts):
    V=P.simulate(st,N,W); r=P.pivot_D(V,h,L)
    if r is None: return None
    typ,D=r
    others=[w for w in range(N) if w!=L]
    best=None
    for sh in itertools.product((0,1),repeat=len(shifts)):
        u=[w for w,s in zip(shifts,sh) if s]
        D2={k:val*(-1)**sum((k>>w)&1 for w in u) for k,val in D.items()}
        Dr={}
        for k_,val in D2.items(): Dr[sum(((k_>>w)&1)<<i for i,w in enumerate(others))]=val
        (wc,nt),sup,order=P.sparse_walsh(Dr,N-1)
        ex,s2=P.basis_opt(sup,N-1); wc2,o2=P.walk(list(s2))
        W2=W+[('cx',others[x],others[y]) for x,y in ex]
        ops=P.peephole(W2+P.rotation_ops(L,typ,s2,o2,others,0.37)+P.inverse(W2))
        sc=(P.cx_cost(ops),len(s2))
        if best is None or sc<best[0]: best=(sc,u)
    return best

LMS=(('x','y'),('y','x'))
SHIFT=lambda s:[]
def search(ctx, allv=False):
    n=ctx.n_data; L,vx,vy,ox,oy=P.roles(ctx)
    st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
    three=[v for v,o in ((vx,ox),(vy,oy)) if len(o)==2]
    norot=[v for v,o in ((vx,ox),(vy,oy)) if len(o)==2 and abs(P.bright_beta(ctx,v,o[0],o[1],L) or 0)<1e-9]
    res=[]
    for lm in LMS:
      for ors in itertools.product((0,1),repeat=len(three)):
        orient=dict(zip(three,ors))
        for pols in itertools.product(itertools.product((0,1),repeat=2),repeat=len(norot)):
          pol=dict(zip(norot,pols))
          pre,nanc,mt,flags=prefix4(ctx,pol,orient,lm)
          N=n+nanc
          vs=P.core_variants(ctx,mt)
          pref=P.VARIANTS_3 if three else P.VARIANTS_2
          idxs=range(len(vs)) if allv else pref
          rotf=[f for v,(f,b) in flags.items() if b!=0.0]
          for vi in idxs:
            r=fullcost(st,h,N,L,pre+vs[vi],SHIFT([mt]+rotf))
            if r: res.append((r[0],dict(lm=lm,orient=orient,pol=pol,vi=vi,shift=r[1])))
    res.sort(key=lambda x:x[0])
    return res

if __name__=='__main__':
    t=T.get('spinnet-hop'); tot=0
    allv='--allv' in sys.argv
    keys=[a for a in sys.argv[1:] if not a.startswith('--')]
    for c in t.cases('full'):
        if keys and c.key not in keys: continue
        ctx=c.context(0.37); t0=time.time()
        res=search(ctx,allv)
        print(c.key,res[0][0],res[0][1],'%.0fs'%(time.time()-t0),flush=True)
        tot+=res[0][0][0]
    print('total',tot)
