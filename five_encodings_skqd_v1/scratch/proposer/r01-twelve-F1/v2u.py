from common import *
from v2lib import *
c=ctxs()[1]; h1=np.asarray(c.h)
res=[]
for mask in range(64):
    G,nq=G_of(c, lambda b: (emitP(b,mask), R2(b)), h1)
    bad,t=check(G,nq)
    im=max(abs(np.imag(list(t.values())))) if t else 9
    if bad==0 and len(t)==13 and im<1e-9: res.append(mask)
print(res)
