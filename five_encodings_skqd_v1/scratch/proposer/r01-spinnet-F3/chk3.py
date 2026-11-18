import sys; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from common import *; from frame import *
ctx=get('2x2-hop1'); n=ctx.n_data; st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
L,vx,vy,px,py=1,3,4,0,2
Ws={'ccx':[('cx',(px,py)),('cx',(vx,vy)),('cx',(py,vx)),('ch',(vy,vx)),('x',(py,)),('ccx',(py,L,vy)),('x',(py,))],
    'rccx':[('cx',(px,py)),('cx',(vx,vy)),('cx',(py,vx)),('ch',(vy,vx)),('x',(py,)),('rccx',(py,L,vy)),('x',(py,))],
}
for k,W in Ws.items():
    out=analyse(n,st,h,W,L)
    if out is None: print(k,'invalid'); continue
    g,rest=out
    for r_,v in sorted(g.items()):
        bits={w:(r_>>kk)&1 for kk,w in enumerate(rest)}
        print('   px',bits[px],'Q',bits[py],'vx',bits[vx],'vy',bits[vy],' g=',round(v,4))
    print(k, walsh_cost2(g,n-1,maxS=4,maxterms=8))
