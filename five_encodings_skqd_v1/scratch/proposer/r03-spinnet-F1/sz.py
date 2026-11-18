import sys
sys.path.insert(0,'scratch/proposer/r03-spinnet-F1')
from dmod import *
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
for c in t.cases("full"):
    ctx=c.context(0.37); d=space(ctx)
    n=1
    for k,v in d.items(): n*=len(v)
    print(c.key, n, {k:len(v) for k,v in d.items() if len(v)>1})
