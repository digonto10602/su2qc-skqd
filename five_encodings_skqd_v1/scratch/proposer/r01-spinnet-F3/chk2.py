import sys; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from common import *; from frame import *
ctx=get('2x2-hop1'); n=ctx.n_data; st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
L,vx,vy,px,py=1,3,4,0,2
for qv in (0,1):
    q=np.array([(((s>>px)^(s>>py))&1)==qv for s in st],float); hq=h*np.outer(q,q)
    for W in ([('cx',(px,py)),('cx',(vx,vy)),('ch',(vy,vx)),('cx',(L,vy))],[('cx',(px,py)),('cx',(vx,vy)),('x',(vx,)),('ch',(vy,vx))]):
        out=analyse(n,st,hq,W,L)
        if out is None: print(qv,W,'invalid'); continue
        g,rest=out
        print(qv,W)
        for r_,v in sorted(g.items()):
            bits={w:(r_>>k)&1 for k,w in enumerate(rest)}
            print('   px',bits[px],'Q',bits[py],'vx',bits[vx],'vy',bits[vy],' g=',round(v,4))
