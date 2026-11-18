import numpy as np
from sim import *
from look import chains, lab
PHI=[('cx',5,0),('x',0),('cx',5,1),('cx',4,2),('x',2),('cx',4,3)]
PREP=[('cx',0,1),('cx',0,2),('cx',0,3),('cx',2,3)]
MER=[('rcch',6,1,1,0,5,1),('rcch',6,1,3,0,4,1),('rcch',1,1,3,1,0,1)]
W=PHI+PREP+MER
V=run(W,7)
def show(v):
    nz=np.nonzero(abs(v)>1e-9)[0]
    return ' + '.join(f'{np.round(v[k],3)}|{lab(k)}>' for k in nz)
idx={int(s):i for i,s in enumerate(S)}
Hn=V@H@V.conj().T
# for each center, find its partner image: K applied to center image
if __name__=='__main__':
  for c,nb,sg in chains():
    vc=V[:,idx[c]]
    u=Hn@vc
    print('C',lab(c),'->',show(vc),' | h->',show(u))
