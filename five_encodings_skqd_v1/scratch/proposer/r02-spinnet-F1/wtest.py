import sys, pickle, time
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from eng import *
fixed,rest=pickle.load(open(sys.argv[1],'rb'))
t0=time.time(); print(walsh_solve(fixed,rest,2)[0], time.time()-t0)
t0=time.time(); c,terms=walsh_improve(fixed,rest,1,iters=5); print(c,len(terms), time.time()-t0)
