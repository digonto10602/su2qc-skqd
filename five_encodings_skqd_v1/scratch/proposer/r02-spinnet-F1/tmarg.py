import sys
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from eng import *
N=8
st=(np.arange(N,dtype=np.int64),np.arange(N,dtype=np.int64),np.ones(N,complex),N)
idx,col,amp,_=run(st,margolus(0,1,2))
U=np.zeros((N,N),complex); U[idx,col]=amp
np.set_printoptions(precision=3,suppress=True,linewidth=200)
print(U.real); print(np.abs(U.imag).max())
