from cand import *
from lib import hmat, bitsn
from sim import run
import numpy as np
st,h=hmat('etap1')
SF=[('h',X0),('cx',M,MP),('sdg',M),('x',M),('ch',QJ,M),('x',M),('rccx',MP,M,QJ)]
V=run(TAU+FLAGS+WFRAME+SF,9,st)
occ=np.nonzero(abs(V).sum(1)>1e-9)[0]
for r in occ:
    if (r>>8&1) and (r>>2&1) and (r&1) and not (r>>6&1): print(bitsn(r,9), np.round(V[r][abs(V[r])>1e-9],3))
