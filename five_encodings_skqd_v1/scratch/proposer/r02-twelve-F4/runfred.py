import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from beam2 import *
x0,x1,y0,y1,p,m,q=range(7)
tau=[("cx",x1,x0),("cx",y1,y0),("cx",q,x0),("cx",q,y0),("cx",m,x1),("cx",p,y1),("cx",x1,y1)]
def fred(c,a,b): return [("cx",b,a),("tof",c,1,a,1,b),("cx",b,a)]
st=tau+fred(y0,x1,p)+fred(x0,p,m)
sols=run(st,int(sys.argv[1]),int(sys.argv[2]),40,"F")
