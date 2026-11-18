from fsim import *
import numpy as np, itertools
def roles(ctx):
    R=ctx.roles; L=R['link']; vx=R['x']['vertex']; vy=R['y']['vertex']
    ox=[w for w in R['x']['links'] if w!=L]; oy=[w for w in R['y']['links'] if w!=L]
    btw=sorted(set(w for blk in R['between'] for w in blk))
    return L,vx,vy,ox,oy,btw
def bright_beta(ctx,v,o1,o2,L):
    h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]; idx={s:i for i,s in enumerate(st)}
    betas=[]
    for j,s in enumerate(st):
        if (s>>L)&1 or not((s>>o1)&1 and (s>>o2)&1): continue
        col=h[:,j]
        groups={}
        for i in np.nonzero(np.abs(col)>1e-12)[0]:
            t=st[i]; groups.setdefault(t&~(1<<v),{})[(t>>v)&1]=col[i]
        for k,gr in groups.items():
            a0=gr.get(0,0); a1=gr.get(1,0)
            ph=a0 if abs(a0)>1e-12 else a1
            r0=(a0/ph*abs(ph)).real; r1=(a1/ph*abs(ph)).real
            betas.append(np.arctan2(r1,r0))
    if not betas: return None
    b=np.array(betas); b=np.mod(b,np.pi)  # defined mod pi (overall sign)
    if np.ptp(b)>1e-6 and np.ptp(np.mod(b+np.pi/2,np.pi))>1e-6: raise RuntimeError('inconsistent betas %s'%betas)
    return float(b[0]) if b[0]<np.pi/2+1e-9 else float(b[0]-np.pi)
def c2ry(f,L,v,a):
    return [('ry',v,a/4),('cx',f,v),('ry',v,-a/4),('cx',L,v),('ry',v,a/4),('cx',f,v),('ry',v,-a/4),('cx',L,v)]
INTER_OFF=0.0
INTER_CTRL=1
def prefix(ctx):
    """flags+intertwiner+parities+L'+m ; returns gates, nanc, qx, qy(m wire)"""
    n=ctx.n_data
    L,vx,vy,ox,oy,btw=roles(ctx)
    g=[]; nanc=0; inter=[]
    for v,o in ((vx,ox),(vy,oy)):
        if len(o)==2:
            beta=bright_beta(ctx,v,o[0],o[1],L)
            if beta is not None and abs(beta)>1e-9 and abs(abs(beta)-np.pi)>1e-9:
                inter.append((v,o,beta))
    flags=[]
    for (v,o,beta) in inter:
        f=n+nanc; nanc+=1
        g.append(('marg',o[0],o[1],f)); flags.append(f)
    for (v,o,beta),f in zip(inter,flags):
        g+=([('x',L)] if INTER_CTRL==0 else [])+c2ry(f,L,v,-2*beta+INTER_OFF)+([('x',L)] if INTER_CTRL==0 else [])
    q={}
    for v,o in ((vx,ox),(vy,oy)):
        if len(o)==2: g.append(('cx',o[0],o[1])); q[v]=o[1]
        elif len(o)==1: q[v]=o[0]
        else: q[v]=None
    qx,qy=q[vx],q[vy]
    g.append(('cx',qx,L)); g.append(('cx',qx,qy))
    return g,nanc,qx,qy,flags
GV=lambda vx,vy:[[('cx',vy,vx),('ch',vx,vy)],[('cx',vx,vy),('ch',vy,vx)],[('cx',vy,vx),('z',vy),('ch',vx,vy)],[('cx',vx,vy),('z',vx),('ch',vy,vx)]]
def core_variants(ctx,qx,qy,full=True):
    L,vx,vy,ox,oy,btw=roles(ctx)
    out=[]
    czs=[[],[('cz',L,vx)],[('cz',L,vy)]] if full else [[]]
    tails=[[],[('ch',vy,vx)],[('ch',vx,vy)],[('z',vx),('ch',vy,vx)],[('z',vy),('ch',vx,vy)]] if full else [[]]
    for G in GV(vx,vy):
      for cz in czs:
        for t in (vx,vy):
            for pa in (0,1):
                for pb in (0,1):
                    tof=[('x',L)]*pa+[('x',qy)]*pb+[('marg',L,qy,t)]+[('x',L)]*pa+[('x',qy)]*pb
                    for tl in tails:
                        out.append(G+cz+tof+tl)
    return out
def inv(g):
    nm=g[0]
    if nm in ('x','z','h','cx','cz','ch','ccx'): return [g]
    if nm=='s': return [('sdg',g[1])]
    if nm=='sdg': return [('s',g[1])]
    if nm=='t': return [('tdg',g[1])]
    if nm=='tdg': return [('t',g[1])]
    if nm in ('ry','rz'): return [(nm,g[1],-g[2])]
    if nm=='marg':
        a,b,t=g[1],g[2],g[3]; q=np.pi/4
        return [('ry',t,q),('cx',b,t),('ry',t,q),('cx',a,t),('ry',t,-q),('cx',b,t),('ry',t,-q)]
    raise ValueError(nm)
def inverse(gates):
    out=[]
    for g in reversed(gates): out+=inv(g)
    return out
def cxcost(gates):
    c=0
    for g in gates:
        if g[0] in ('cx','cz','ch'): c+=1
        elif g[0]=='marg': c+=3
        elif g[0]=='ccx': c+=6
    return c
def evaluate_frame(ctx,frame,nanc,p,iters=5):
    n=ctx.n_data+nanc; h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]
    V=images(st,n,frame)
    r=pivot_D(V,h,p)
    if r is None: return None
    typ,D=r
    others,Dr=compress_bits(D,n,p)
    sup=sparse_D(Dr,n-1,iters=iters)
    if sup is None: return None
    cost,order=walk_cost(list(sup))
    return dict(typ=typ,sup=sup,order=order,walk=cost,others=others,nrot=len(sup))
def best_for_case(ctx,verbose=False):
    pre,nanc,qx,qy,flags=prefix(ctx)
    L=ctx.roles['link']
    best=None
    for core in core_variants(ctx,qx,qy):
        fr=pre+core
        r=evaluate_frame(ctx,fr,nanc,L)
        if r is None: continue
        tot=2*cxcost(fr)-0+r['walk']
        # flags computed once: margolus flag counted twice in 2*cxcost (compute+uncompute) ok
        key=(tot,r['nrot'])
        if best is None or key<best[0]: best=(key,fr,r,nanc)
    return best
