import sys, time, importlib.util; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from common import *
path=sys.argv[1]; only=sys.argv[2:]
spec=importlib.util.spec_from_file_location("prog",path); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
tot=0; base=0
for ctx in ctxs():
    if only and ctx.case not in only: continue
    t0=time.time()
    pl=P._plan(ctx)
    dt=time.time()-t0
    if pl is None:
        print(ctx.case,"FALLBACK",round(dt,2)); continue
    ops,nanc=pl
    c=P._cx_cost(ops); r=P._rot_count(ops)
    print(ctx.case,"cx",c,"rot",r,"anc",nanc,"t",round(dt,2),flush=True)
    tot+=c
print("total cx (non-fallback)",tot)
