import sys, time
sys.path.insert(0,'scratch/proposer/r03-spinnet-F1')
from eng3 import *
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
keys=sys.argv[1:]
for c in t.cases("full"):
    if keys and c.key not in keys: continue
    ctx=c.context(0.37); t0=time.time()
    opt=HINTS[c.key][0]
    ops,nanc=gen_ops(ctx,opt)
    info=frame_info(ctx,ops,nanc)
    fixed,rest=info['fixed'],info['rest']
    wc,terms=walsh_improve(fixed,rest,1)
    funcs=wire_functions(info['S'],ops,info['ntot'])
    pairs,sb=sign_space(info,funcs)
    E,H=stray_space(info,funcs)
    oc,seq,_=open_walk([m for m,_ in terms],E)
    print(c.key,"frame",cx_cost(ops),"walk",wc,"nterms",len(terms),"S",len(info['S']),"funcs",len(funcs),"pairs",len(pairs),"sdim",len(sb),"E",[bin(e) for e in E][:6],len(E),"open",oc,"%.1fs"%(time.time()-t0),flush=True)
