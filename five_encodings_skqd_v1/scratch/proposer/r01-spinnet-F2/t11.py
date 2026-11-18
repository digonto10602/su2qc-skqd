from tool import *
import gen
from gen import *
import sys
ctx=ctx_of(sys.argv[1])
for off in (0.0,np.pi):
    gen.INTER_OFF=off
    b=best_for_case(ctx)
    print(off, None if b is None else (b[0],cxcost(b[1]),b[2]['walk']))
