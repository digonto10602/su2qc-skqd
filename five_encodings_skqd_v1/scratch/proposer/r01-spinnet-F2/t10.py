from tool import *
from gen import *
import sys
ctx=ctx_of(sys.argv[1]); n=ctx.n_data
pre,nanc,qx,qy,flags=prefix(ctx); N=n+nanc
L=ctx.roles['link']; h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]
def diag(fr,p):
    V=images(st,N,fr); T=V@h; pb=1<<p; bad=[]
    for typ in ('Y',):
        D={}
        for z in range(2**N):
            zp=z^pb; k=z&~pb; src=V[zp]; tg=T[z]; nrm=np.vdot(src,src).real
            if nrm<1e-9:
                if np.vdot(tg,tg).real>1e-9: bad.append(('tgt-no-src',z))
                continue
            fac=(1j if (z&pb) else -1j)
            d=np.vdot(fac*src,tg)/nrm
            if np.linalg.norm(tg-d*fac*src)>1e-7: bad.append(('notprop',z,np.round(d,3)))
    return bad
for core in core_variants(ctx,qx,qy):
    b=diag(pre+core,L)
    print(core[-3:], len(b), [ (x[0],format(x[1],f'0{N}b')) for x in b[:4]])
