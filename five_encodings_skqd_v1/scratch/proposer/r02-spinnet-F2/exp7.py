import sys, time
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
t=T.get('spinnet-hop')
def strong_walsh(Dr,k,nrest=60,seed=1):
    W=P.walsh_matrix(k); xs=sorted(Dr); M=W[:,xs].T; b=np.array([Dr[x] for x in xs])
    a0=M.T@np.linalg.solve(M@M.T,b) if M.shape[0]<=M.shape[1] else np.linalg.lstsq(M,b,rcond=None)[0]
    rng=np.random.default_rng(seed); cands=[]
    for r in range(nrest):
        p=rng.choice([0.0,0.1,0.3,0.5]); eps=rng.choice([1.0,0.3,0.1])
        a=a0*rng.uniform(0.05,1.0,2**k)
        for it in range(45):
            w=(a*a+eps)**(p/2-1); Dinv=1/w
            G=(M*Dinv)@M.T
            try: y=np.linalg.solve(G,b)
            except np.linalg.LinAlgError: y=np.linalg.lstsq(G,b,rcond=None)[0]
            a=Dinv*(M.T@y)
            if it%5==4: eps=max(eps*0.3,1e-10)
        cands.append(P._refit_prune(M,b,a))
    best=None
    seen=set()
    for c in cands:
        key=tuple(sorted(c))
        if key in seen: continue
        seen.add(key)
        ex,s2=P.basis_opt(c,k); wc,o=P.walk(list(s2)); cost=wc+2*len(ex)
        if best is None or (cost,len(s2))<best[0]: best=((cost,len(s2)),c)
    return best
for c in t.cases('full'):
  if sys.argv[1:] and c.key not in sys.argv[1:]: continue
  ctx=c.context(0.37); n=ctx.n_data
  pre,nanc,best=P.plan(ctx)
  score,W,typ,sup,order,others=best
  L=ctx.roles['link']; N=n+nanc
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  Wbase=W
  # remove extras appended by basis_opt: recompute D on pre+core only: approximate by W itself (extras are linear and fine)
  V=P.simulate(st,N,W); typ,D=P.pivot_D(V,h,L)
  Dr={}
  for k_,val in D.items(): Dr[sum(((k_>>w)&1)<<i for i,w in enumerate(others))]=val
  t0=time.time()
  r=strong_walsh(Dr,N-1, nrest=40 if N<=9 else 15)
  wc0,_=P.walk(list(sup))
  print(c.key,'parent walk',wc0,len(sup),'strong',r[0],'%.1fs'%(time.time()-t0),flush=True)
