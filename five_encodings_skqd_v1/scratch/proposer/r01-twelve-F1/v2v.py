from common import *
from v2lib import *
c=ctxs()[1]; h1=np.asarray(c.h)
for mask in [0,1,2,4,8,16,32]:
    G,nq=G_of(c, lambda b: (emitP(b,mask), R2(b)), h1)
    bad,t=check(G,nq)
    ph=sorted(set(np.round(np.angle(list(t.values()))/np.pi*4).astype(int)%8))
    print(mask, bad, len(t), ph)
