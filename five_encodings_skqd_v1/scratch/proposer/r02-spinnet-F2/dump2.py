import sys
import fenc.compress.tasks as T, numpy as np
t=T.get('spinnet-hop')
want=sys.argv[1]
for c in t.cases('full'):
  if c.key!=want: continue
  ctx=c.context(0.37)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); n=ctx.n_data
  R=ctx.roles; L=R['link']; vx=R['x']['vertex']; vy=R['y']['vertex']
  ox=[w for w in R['x']['links'] if w!=L]; oy=[w for w in R['y']['links'] if w!=L]
  btw=[w for b in R['between'] for w in b if w not in (L,)]
  ctrl=ox+oy+[w for w in range(n) if w not in ox+oy+[L,vx,vy]]
  print(R, 'ctrl', ctrl, 'diag max', np.abs(np.diag(h)).max())
  bit=lambda s,w:(s>>w)&1
  def lab(s):
    sx=bit(s,L)^sum(bit(s,w) for w in ox)%2; sy=bit(s,L)^sum(bit(s,w) for w in oy)%2
    return 'L%d s%d%d v%d%d'%(bit(s,L),sx,sy,bit(s,vx),bit(s,vy))
  groups={}
  for s in st:
    cl=tuple(bit(s,w) for w in ctrl); groups.setdefault(cl,[]).append(s)
  for cl in sorted(groups):
    ss=groups[cl]; idx=[st.index(s) for s in ss]
    print('class',cl,'states:',' '.join(lab(s) for s in ss))
    for a in idx:
      for b in idx:
        if a<b and abs(h[a,b])>1e-12: print('    ',lab(st[a]),'<->',lab(st[b]),np.round(h[a,b],4))
