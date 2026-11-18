import sys, importlib.util
from fenc.compress import tasks
import numpy as np
spec=importlib.util.spec_from_file_location("p","scratch/proposer/r02-spinnet-F1/draft_prog.py"); p=importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
t=tasks.get("spinnet-hop")
for c in t.cases("trial"):
    ctx=c.context(0.37)
    opt=p.HINTS[c.key][0]
    L, vx, vy, xo, yo, btw = p.analyse(ctx)
    st=[int(s) for s in ctx.states]
    # rebuild blocks: find margolus positions by regenerating pieces
    ops,nanc=p.gen_ops(ctx,opt)
    state=p.start(st)
    i=0; rep=[]
    # detect margolus pattern: sequence of 'sdg','h','t'/'tdg','h','s' then cx...
    k=0
    while k < len(ops):
        o=ops[k]
        if o[0]=='sdg' and k+22<=len(ops) and ops[k+5][0]=='cx' and ops[k+11][0]=='cx' and ops[k+17][0]=='cx':
            b_=ops[k+5][1]; a_=ops[k+11][1]; t_=ops[k+5][2]
            idx=state[0]
            pats=set(zip(((idx>>a_)&1).tolist(),((idx>>b_)&1).tolist(),((idx>>t_)&1).tolist()))
            rep.append(("marg a%d b%d t%d"%(a_,b_,t_), sorted(pats)))
            state=p.run(state,ops[k:k+22]); k+=22; continue
        state=p.sp_apply(state,o); k+=1
    print(c.key, rep)
