from tool import *
from gen import *
import time,sys
keys=sys.argv[1:] or list(CASES)
tot=0
for k in keys:
    t0=time.time(); ctx=ctx_of(k)
    b=best_for_case(ctx)
    if b is None: print(k,'NONE'); continue
    print(k, 'cost',b[0],'frame',cxcost(b[1]),'walk',b[2]['walk'],'nanc',b[3],'typ',b[2]['typ'],'%.1fs'%(time.time()-t0)); tot+=b[0][0]
print('TOTAL',tot)
