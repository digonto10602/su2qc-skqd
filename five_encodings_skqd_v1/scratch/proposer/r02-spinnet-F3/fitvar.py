import sys, time, importlib.util; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
import tool, numpy as np
spec=importlib.util.spec_from_file_location('cand',sys.argv[1]); C=importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
HINT3=[43,46,67,70,139,142,163,166,235,238,259,262]
HINT2=[10,11,14,15,18,19,22,23,42,43,46,47,50,51,54,55,74,75,78,79,82,83,86,87]
for key in sys.argv[2:]:
    ctx=tool.load(key)
    fam=C._frame_family(ctx)
    st=[int(s) for s in ctx.states]; m=len(st); hs=C._Hs(np.asarray(ctx.h,dtype=complex))
    three=[s for s in ('x','y') if len(C._ends(ctx)[1][s]['o'])==2]
    H=HINT3 if three else HINT2
    for pre,L,q,vx,vy,ph,nanc,tag in fam:
        nt=ctx.n_data+nanc
        Cm=np.zeros((2**nt,m),dtype=complex)
        for i,s in enumerate(st): Cm[s,i]=1
        WC0=C._run(pre,nt,Cm)
        cores=C._core_family(L,q,vx,vy,three)
        res=[]
        for i in H:
            out=C._pivot_g(C._run(cores[i]+ph,nt,WC0),hs,L,nt)
            if out is None: continue
            f=C._walsh2(out[1],out[2],len(out[0]))
            res.append((i, 2*C._cx_cost(pre+cores[i]+ph)+f[0]))
        print(key, tag, res, flush=True)
