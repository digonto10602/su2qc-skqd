from cand import *
from lib import hmat, bitsn
from sim import run
import numpy as np, collections
st,h=hmat('etap1')
SF=[('h',X0),('cx',M,MP),('sdg',M),('x',M),('ch',QJ,M),('x',M),('rccx',MP,M,QJ)]
V=run(TAU+FLAGS+WFRAME+SF,9,st)
occ=np.nonzero(abs(V).sum(1)>1e-9)[0]
cells=collections.defaultdict(list)
for r in occ:
    if (r>>8&1) and (r>>2&1):
        cells[(r&1, r>>6&1)].append('mp%d m%d'%(r>>4&1,r>>5&1))
for k in sorted(cells): print('X0,qj',k,cells[k])
