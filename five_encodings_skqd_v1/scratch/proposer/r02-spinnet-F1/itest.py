import sys, pickle, time
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from eng import *
fixed,rest=pickle.load(open(sys.argv[1],'rb'))
t0=time.time(); b=inner_cx_search(fixed,rest,2,0); print(b[0],b[1],b[2], time.time()-t0)
