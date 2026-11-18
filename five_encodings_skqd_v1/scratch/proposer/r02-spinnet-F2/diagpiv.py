import sys
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
def diag(V,h,L,typ='X'):
    Tm=V@h; N=V.shape[0]; pb=1<<L; z=np.arange(N); zp=z^pb
    nrm=np.einsum('ij,ij->i',V.conj(),V).real; tn=np.einsum('ij,ij->i',Tm.conj(),Tm).real
    has=nrm[zp]>1e-12
    out=[]
    for r in np.nonzero((~has)&(tn>1e-12))[0]: out.append(('nopartner',r))
    fac=np.ones(N,complex) if typ=='X' else np.where(z&pb,1j,-1j)
    S=V[zp]*fac[:,None]
    d=np.einsum('ij,ij->i',S.conj(),Tm); d=np.where(has,d/np.where(has,nrm[zp],1),0)
    res=Tm-d[:,None]*S
    for r in np.nonzero(has & (np.einsum('ij,ij->i',res.conj(),res).real>1e-14))[0]: out.append(('resid',r))
    return out,Tm,S
t=T.get('spinnet-hop')
key=sys.argv[1]; vi=int(sys.argv[2]); typ=sys.argv[3]
for c in t.cases('full'):
  if c.key!=key: continue
  ctx=c.context(0.37)
  n=ctx.n_data; L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  pre,nanc,qx,qy,flags=P.prefix(ctx,True)
  core=P.core_variants(ctx,qy)[vi]
  core=[o for o in core if o[0]!='cz']; k=max(i for i,o in enumerate(core) if o[0]=='ch'); core=core[:k]+core[k+1:]
  N=n+nanc
  V=P.simulate(st,N,pre+core)
  out,Tm,S=diag(V,h,L,typ)
  bit=lambda s,w:(s>>w)&1
  def lab(s):
    sx=bit(s,L)^sum(bit(s,w) for w in ox)%2; sy=bit(s,L)^sum(bit(s,w) for w in oy)%2
    cl=''.join(str(bit(s,w)) for w in ox+oy+[w for w in range(n) if w not in ox+oy+[L,vx,vy]])
    return 'cl%s L%d s%d%d v%d%d'%(cl,bit(s,L),sx,sy,bit(s,vx),bit(s,vy))
  for kind,r in out[:12]:
    js=np.nonzero(np.abs(V[r])>1e-9)[0]; jt=np.nonzero(np.abs(Tm[r])>1e-9)[0]
    print(kind,format(r,'0%db'%N),'occ:',[lab(st[j]) for j in js],'| h-image from:',[(lab(st[j]),np.round(Tm[r,j],3)) for j in jt])
  print(len(out))
