import sys,time
sys.path.insert(0,'.')
from common import *
import prog as P
for key in sys.argv[1:]:
    c=[c for c in TASK.cases('full') if c.key==key][0]
    ctx=c.context(0.37); t0=time.time()
    pre,nanc,best=P.plan(ctx)
    print(key,best[0],'%.1fs'%(time.time()-t0),flush=True)
