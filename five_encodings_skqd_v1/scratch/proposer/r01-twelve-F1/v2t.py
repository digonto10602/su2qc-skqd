from common import *
from v2lib import *
c=ctxs()[1]; h1=np.asarray(c.h)
for opts in [{'cz14','cz64'},{'cz14','cz64','cz60'}]:
    G,nq=G_of(c, lambda b: (emitP(b,0), R(b,opts)), h1)
    for a,cc in np.argwhere(abs(G)>1e-9):
        if a<cc and a^cc!=64: print(opts, bs(a,nq),bs(cc,nq),G[a,cc])
