from tool import *
from gen import *
import sys
ctx=ctx_of(sys.argv[1]); n=ctx.n_data
pre,nanc,qx,qy,flags=prefix(ctx)
print(roles(ctx),'qx',qx,'qy',qy,'nanc',nanc)
print(pre)
L,vx,vy,ox,oy,btw=roles(ctx)
for v,o in ((vx,ox),(vy,oy)):
    if len(o)==2: print('beta',v,bright_beta(ctx,v,o[0],o[1],L))
# check after only intertwiner part: transformed h classes
h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]
N=n+nanc
k=[i for i,g in enumerate(pre) if g[0]=='cx' and g[2]==L][0]
V=images(st,N,pre[:k])
T=V@h
Hf=T@V.conj().T
for i,j in np.argwhere(np.abs(Hf)>1e-9):
    if i<j: print(format(int(i),f'0{N}b'),format(int(j),f'0{N}b'),np.round(Hf[i,j],4))
