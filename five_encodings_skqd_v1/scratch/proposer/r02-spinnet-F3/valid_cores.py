import sys, time, importlib.util; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
import tool, numpy as np
spec=importlib.util.spec_from_file_location('cand',sys.argv[1]); C=importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
from collections import Counter
cnt=Counter()
for key in sys.argv[2:]:
    ctx=tool.load(key)
    fam=C._frame_family(ctx)
    st=[int(s) for s in ctx.states]; m=len(st); hs=C._Hs(np.asarray(ctx.h,dtype=complex))
    three=[s for s in ('x','y') if len(C._ends(ctx)[1][s]['o'])==2]
    seen=set()
    for pre,L,q,vx,vy,ph,nanc,tag in fam:
        ck=(tag[2],tuple(k for k,_ in tag[0]))
        if ck in seen: continue
        seen.add(ck)
        nt=ctx.n_data+nanc
        Cm=np.zeros((2**nt,m),dtype=complex)
        for i,s in enumerate(st): Cm[s,i]=1
        WC0=C._run(pre,nt,Cm)
        cores=C._core_family(L,q,vx,vy,three)
        val=[i for i,core in enumerate(cores) if C._pivot_g(C._run(core+ph,nt,WC0),hs,L,nt) is not None]
        print(key,ck,len(cores),val,flush=True)
        for i in val: cnt[(len(three)>0,i)]+=1
print(sorted(cnt.items()))
