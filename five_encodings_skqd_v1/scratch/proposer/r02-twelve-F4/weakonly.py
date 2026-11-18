import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
import beam2
from beam2 import *
def ws(L):
    w=L[:,:36].reshape(-1,12,3); C=w[:,:,0]; L0=w[:,:,1]; L1=w[:,:,2]
    best=None
    for d in [int(sys.argv[3])] if len(sys.argv)>3 else range(6):
        e=1<<d
        s=PC[L0^L1^e].sum(1)+np.minimum(PC[C^Q^L0],PC[C^Q^L1]).sum(1)
        best=s if best is None else np.minimum(best,s)
    return best
beam2.align_score=ws
beam2.core_k=lambda L:(0,0,0)
x0,x1,y0,y1,p,m,q=range(7)
tau=[("cx",x1,x0),("cx",y1,y0),("cx",q,x0),("cx",q,y0),("cx",m,x1),("cx",p,y1),("cx",x1,y1)]
sols=beam2.run(tau,int(sys.argv[1]),int(sys.argv[2]),40,"W")
