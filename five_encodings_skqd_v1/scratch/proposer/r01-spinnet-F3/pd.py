import sys; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from common import *
ctx=get(sys.argv[1]); n=ctx.n_data
H,P=full_h(ctx)
d=pauli_decomp(H,n)
print(ctx.roles, len(d))
for k,v in sorted(d.items()): print(k, np.round(v,4))
