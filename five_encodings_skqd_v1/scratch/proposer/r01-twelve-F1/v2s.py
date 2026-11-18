from common import *
from v2lib import *
c=ctxs()[1]; h1=np.asarray(c.h)
for opts in [set(), {'cz60'}, {'cz14','cz64','cz60'}, {'cz14','cz64'}]:
    G,nq=G_of(c, lambda b: (emitP(b,0), R(b,opts)), h1)
    bad,t=check(G,nq); print(sorted(opts), bad, len(t), max(abs(np.imag(list(t.values())))) if t else None)
