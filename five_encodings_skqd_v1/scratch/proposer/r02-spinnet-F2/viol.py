import sys
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
def violations(V,h,L,N,labels):

    # frame basis: for each code column j, V[:,j]. h' = V h V^dag ; check h' maps basis z to z^Lbit only
    Hf=V@h@V.conj().T
    bad=[]
    pb=1<<L
    nz=np.argwhere(np.abs(Hf)>1e-9)
    for i,j in nz:
        if i^j!=pb: bad.append((i,j,Hf[i,j]))
    return Hf,bad
t=T.get('spinnet-hop')
key=sys.argv[1]; vi=int(sys.argv[2]); drop=sys.argv[3] if len(sys.argv)>3 else ''
for c in t.cases('full'):
  if c.key!=key: continue
  ctx=c.context(0.37)
  n=ctx.n_data; L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  pre,nanc,qx,qy,flags=P.prefix(ctx,True)
  core=P.core_variants(ctx,qy)[vi]
  if drop=='tail':
    core=[o for o in core if o[0]!='cz']
    k=max(i for i,o in enumerate(core) if o[0]=='ch'); core=core[:k]+core[k+1:]
  print('core',[o for o in core if o[0] in ('cx','cz','ch','x','z')][:12])
  N=n+nanc
  V=P.simulate(st,N,pre+core)
  Hf,bad=violations(V,h,L,N,None)
  # which code states occupy each frame basis vector
  occ=np.abs(V)>1e-9
  for i,j,v in bad[:40]:
    print(format(i,'0%db'%N),format(j,'0%db'%N),np.round(v,3))
  print('nbad',len(bad))
  R=ctx.roles
  bit=lambda s,w:(s>>w)&1
  def lab(s):
    sx=bit(s,L)^sum(bit(s,w) for w in ox)%2; sy=bit(s,L)^sum(bit(s,w) for w in oy)%2
    cl=''.join(str(bit(s,w)) for w in ox+oy+[w for w in range(n) if w not in ox+oy+[L,vx,vy]])
    return 'cl%s L%d s%d%d v%d%d'%(cl,bit(s,L),sx,sy,bit(s,vx),bit(s,vy))
  badidx=sorted(set(i for i,j,v in bad))
  for i in badidx[:16]:
    js=np.nonzero(np.abs(V[i])>1e-9)[0]
    print(format(i,'0%db'%N),[ (lab(st[j]),np.round(V[i,j],3)) for j in js])
