import sys, importlib.util; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
import tool, numpy as np
spec=importlib.util.spec_from_file_location('cand',sys.argv[1]); C=importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
ctx=tool.load('2x3-hop4')
fam=C._frame_family(ctx)
st=[int(s) for s in ctx.states]; m=len(st); hs=C._Hs(np.asarray(ctx.h,dtype=complex))
for pre,L,q,vx,vy,ph,nanc,tag in fam:
    if tag[0][0][0]!='data' or tag[1]!=(0,0) or tag[2]!='x': continue
    nt=ctx.n_data+nanc
    Cm=np.zeros((2**nt,m),dtype=complex)
    for i,s in enumerate(st): Cm[s,i]=1
    WC0=C._run(pre,nt,Cm)
    for core in C._core_family(L,q,vx,vy,['x','y']):
        out=C._pivot_g(C._run(core+ph,nt,WC0),hs,L,nt)
        if out is None: continue
        rest,idx,g=out
        rng=np.random.default_rng(1)
        for chi in [0]+[1<<b for b in range(len(rest))]:
            v2=g*(1-2*C._par_arr(idx&chi))
            vb=C._vbases(idx,v2,len(rest),rng,ntries=3)
            print(chi, [len(v) for v in vb])
        print(rest, len(idx))
        tab={}
        for i,v in zip(idx.tolist(),g.tolist()):
            bits=tuple((i>>k)&1 for k in range(len(rest)))
            tab[bits]=round(v,3)
        for k in sorted(tab)[:80]: print(k,tab[k])
        break
    break
