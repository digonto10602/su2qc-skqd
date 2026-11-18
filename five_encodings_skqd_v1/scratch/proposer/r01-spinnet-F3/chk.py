import sys; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from common import *; from frame import *
ctx=get('2x2-hop1'); n=ctx.n_data; st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); r=ctx.roles
L,vx,vy,px,py=1,3,4,0,2
q=np.array([(((s>>px)^(s>>py))&1)==1 for s in st],float); hq=h*np.outer(q,q)
for s in st:
    for t in st:
        i,j=st.index(s),st.index(t)
        if abs(hq[i,j])>1e-9 and i<j: print(format(s,'05b'),format(t,'05b'),hq[i,j].real)
for W in ([('cx',(vx,vy)),('ch',(vy,vx))],[('cx',(px,py)),('cx',(vx,vy)),('ch',(vy,vx))]):
    print(W, analyse(n,st,hq,W,L))
