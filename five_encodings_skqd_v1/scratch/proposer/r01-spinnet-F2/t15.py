import sys,time
sys.path.insert(0,'.')
from common import *
import draft_cfg as P
orig=P.sparse_walsh
log=[]
def wrap(Dr,k):
    r=orig(Dr,k); log.append(P.LASTCFG); return r
P.sparse_walsh=wrap
for c in TASK.cases('full'):
    if c.key not in sys.argv[1:]: continue
    ctx=c.context(0.37); log.clear()
    P.plan(ctx)
    for l in log:
        bst=min(l); print(c.key,[i for i,x in enumerate(l) if x==bst], l)
