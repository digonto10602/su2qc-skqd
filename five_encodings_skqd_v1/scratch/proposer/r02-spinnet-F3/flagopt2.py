import sys, time, importlib.util; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
import tool, numpy as np
spec=importlib.util.spec_from_file_location('cand',sys.argv[1]); C=importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
for key in sys.argv[2:]:
    ctx=tool.load(key)
    fam=C._frame_family(ctx)
    st=[int(s) for s in ctx.states]; m=len(st); hs=C._Hs(np.asarray(ctx.h,dtype=complex))
    three=[s for s in ('x','y') if len(C._ends(ctx)[1][s]['o'])==2]
    done=set()
    for pre,L,q,vx,vy,ph,nanc,tag in fam:
        if tag[1]!=tuple(0 for _ in three) or tag[2]!='x' or tag[0][0][0]!='anc': continue
        nt=ctx.n_data+nanc
        Cm=np.zeros((2**nt,m),dtype=complex)
        for i,s in enumerate(st): Cm[s,i]=1
        WC0=C._run(pre,nt,Cm)
        cores=C._core_family(L,q,vx,vy,three)
        best=None; nv=0
        for i,core in enumerate(cores):
            out=C._pivot_g(C._run(core+ph,nt,WC0),hs,L,nt)
            if out is None: continue
            nv+=1
            pass
            f=C._walsh2(out[1],out[2],len(out[0]),max_bits=9)
            if f is None: print("nofit"); continue
            c=2*C._cx_cost(pre+core+ph)+f[0]
            print("   core",i,c)
            if best is None or c<best[0]: best=(c,i)
        print(key, tag, best, flush=True)
