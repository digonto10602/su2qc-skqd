import sys, time
sys.path.insert(0,'scratch/proposer/r03-spinnet-F1')
from eng3 import *
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
keys=sys.argv[1:]
for c in t.cases("full"):
    if keys and c.key not in keys: continue
    ctx=c.context(0.37)
    opt=HINTS[c.key][0]
    ops,nanc=gen_ops(ctx,opt)
    info=frame_info(ctx,ops,nanc)
    funcs=wire_functions(info['S'],ops,info['ntot'])
    pairs,sb=sign_space(info,funcs)
    rest=info['rest']
    # identify as characters
    for s in sb:
        found=None
        for m in range(1,1<<len(rest)):
            ch=[sum(k[j] for j in range(len(rest)) if (m>>j)&1)%2 for k,_,_ in pairs]
            if list(ch)==list(s): found=[rest[j] for j in range(len(rest)) if (m>>j)&1]; break
        print(c.key, s, found)
