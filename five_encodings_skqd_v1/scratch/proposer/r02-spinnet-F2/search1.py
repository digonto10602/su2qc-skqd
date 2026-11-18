import sys, time, math, itertools, json
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T

def prefix2(ctx, swap, orient, flagset):
    """flagset: set of vertex wires that get a flag; orient: dict v->0/1 parity orientation."""
    n=ctx.n_data; L,vx,vy,ox,oy=P.roles(ctx)
    ends=[(vx,ox),(vy,oy)]
    inter=[]
    for v,o in ends:
        if len(o)==2:
            beta=P.bright_beta(ctx,v,o[0],o[1],L)
            rot=beta is not None and abs(beta)>1e-9
            if rot or v in flagset: inter.append((v,o,beta if rot else 0.0))
    ops=[]; flags={}
    for i,(v,o,beta) in enumerate(inter):
        f=n+i; ops+=P.marg(o[0],o[1],f); flags[v]=(f,beta)
    for v,(f,beta) in flags.items():
        if beta!=0.0: ops+=P.c2ry(f,L,v,-2*beta)
    q={}
    for v,o in ends:
        if len(o)==2:
            a,b=(o[0],o[1]) if orient.get(v,0)==0 else (o[1],o[0])
            ops.append(('cx',a,b)); q[v]=b
        else: q[v]=o[0]
    qx,qy=q[vx],q[vy]
    if swap: qx,qy=qy,qx
    ops+=[('cx',qx,L),('cx',qx,qy)]
    return ops,len(inter),qx,qy,flags

def fitD(D,others,k,cache):
    Dr={}
    for kk,val in D.items(): Dr[sum(((kk>>w)&1)<<i for i,w in enumerate(others))]=val
    key=tuple(sorted((a,round(b,9)) for a,b in Dr.items()))
    if key in cache: return cache[key]
    (wc,nt),sup,order=P.sparse_walsh(Dr,k)
    extras,sup2=P.basis_opt(sup,k)
    wc2,order2=P.walk(list(sup2))
    r=(wc2+2*len(extras),len(sup2),sup2,order2,extras)
    cache[key]=r
    return r

def search(ctx, fast=False):
    n=ctx.n_data; L,vx,vy,ox,oy=P.roles(ctx)
    st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
    three=[v for v,o in ((vx,ox),(vy,oy)) if len(o)==2]
    results=[]
    cache={}
    for swap in (0,1):
      for ors in itertools.product((0,1),repeat=len(three)):
        orient=dict(zip(three,ors))
        for fl in itertools.product((0,1),repeat=len(three)):
          flagset={v for v,b in zip(three,fl) if b}
          pre,nanc,qx,qy,flags=prefix2(ctx,swap,orient,flagset)
          N=n+nanc; idx=np.arange(2**N)
          Vp=P.simulate(st,N,pre)
          others=[w for w in range(N) if w!=L]
          vs=P.core_variants(ctx,qy)
          prefcx=P.cx_cost(pre)
          for vi,core in enumerate(vs):
            V=P._continue(Vp.copy(),idx,core)
            r=P.pivot_D(V,h,L)
            if r is None: continue
            typ,D=r
            # free shifts: M wire (qy) always; f at rotating ends
            shiftw=[qy]+[f for v,(f,b) in flags.items() if b!=0.0]
            for sh in itertools.product((0,1),repeat=len(shiftw)):
                u=[w for w,s in zip(shiftw,sh) if s]
                D2={k:val*(-1)**sum((k>>w)&1 for w in u) for k,val in D.items()}
                wc,ns,sup2,order2,extras=fitD(D2,others,N-1,cache)
                W=pre+core+[('cx',others[a],others[b]) for a,b in extras]
                total=2*P.cx_cost(pre+core)+wc
                results.append((total,ns,dict(swap=swap,orient=orient,flagset=sorted(flagset),vi=vi,shift=u,typ=typ)))
    results.sort(key=lambda x:(x[0],x[1]))
    return results

if __name__=='__main__':
    t=T.get('spinnet-hop')
    tot=0
    for c in t.cases('full'):
        if sys.argv[1:] and c.key not in sys.argv[1:]: continue
        ctx=c.context(0.37); t0=time.time()
        res=search(ctx)
        print(c.key,res[0][:2],res[0][2],'nvalid',len(res),'%.1fs'%(time.time()-t0),flush=True)
        tot+=res[0][0]
    print('total(est, no peephole)',tot)
