from cand import *
from lib import hmat, bitsn
from sim import run
import numpy as np
st,h=hmat('etap1')
SF=[('h',X0),('cx',M,MP),('sdg',M),('x',M),('ch',QJ,M),('x',M),('rccx',MP,M,QJ)]
for k in range(len(SF)+1):
    V=run(TAU+FLAGS+WFRAME+SF[:k],9,st); G=V@h@V.conj().T
    # strong rows: A2=1, Y0=1
    print('after',SF[:k][-1:] )
    idx=np.argwhere(abs(G)>1e-9)
    seen=set()
    for r,c in idx:
        if (r>>8&1) and (r>>2&1) and r<c:
            print('   ',bitsn(r,9),bitsn(c,9),np.round(G[r,c],3))
