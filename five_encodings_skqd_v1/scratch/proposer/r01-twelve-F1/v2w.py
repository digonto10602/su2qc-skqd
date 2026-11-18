from common import *
from v2lib import *
c=ctxs()[1]; h1=np.asarray(c.h)
G,nq=G_of(c, lambda b: (emitP(b,0), R2(b)), h1)
bad,t=check(G,nq)
for s,v in sorted(t.items()): print(s, bs(s,6), v.real)
