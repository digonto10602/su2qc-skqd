import sys; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from common import *; from frame import *
ctx=get(sys.argv[1] if len(sys.argv)>1 else '2x2-hop1')
n=ctx.n_data; st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); r=ctx.roles
L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']; px=[w for w in r['x']['links'] if w!=L][0]; py=[w for w in r['y']['links'] if w!=L][0]
print("L vx vy px py",L,vx,vy,px,py)
cands={
 'none':[],
 'Lp':[('cx',(px,L))],
 'LpQ':[('cx',(px,L)),('cx',(px,py))],
 'LpQ_bell':[('cx',(px,L)),('cx',(px,py)),('cx',(vx,vy)),('h',(vx,))],
}
for k,W in cands.items():
    out=analyse(n,st,h,W,L)
    if out is None: print(k,"invalid"); continue
    g,rest=out; wc=walsh_cost(g,n-1)
    print(k,"valid; R cost",wc[0],"bits",[rest[b] for b in wc[1]])
