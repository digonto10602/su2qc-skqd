import sys, importlib.util, itertools; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
import tool, numpy as np
spec=importlib.util.spec_from_file_location('cand',sys.argv[1]); C=importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
key=sys.argv[2]
ctx=tool.load(key)
L,ends,pure=C._ends(ctx)
n=ctx.n_data; vx,vy=ends['x']['v'],ends['y']['v']
st=[int(s) for s in ctx.states]; m=len(st); hs=C._Hs(np.asarray(ctx.h,dtype=complex))
ph=[('s',L)] if np.abs(np.asarray(ctx.h).imag).max()>np.abs(np.asarray(ctx.h).real).max() else []
three=[s for s in ('x','y') if len(ends[s]['o'])==2]
last=[s for s in three if ends[s]['sq'] is None]
sq=[s for s in three if ends[s]['sq'] is not None]
s0=last[0]; oth='y' if s0=='x' else 'x'
o1,o2=ends[s0]['o']
res=[]
for tgtw in pure+ends[oth]['o']+[vx,vy,L]:
  for p1,p2 in itertools.product((0,1),(0,1)):
    pre=[]; a=n; flags={}
    for s in sq:
        flags[s]=a; pre.append(('rccx',*ends[s]['o'],a)); a+=1
        pre+=C._ccry(a-1,L,ends[s]['v'],-2*ends[s]['sq'])
    pre+=C._mg(o1,o2,tgtw,p1,p2,0)
    nt=a
    Cm=np.zeros((2**nt,m),dtype=complex)
    for i,s in enumerate(st): Cm[s,i]=1
    for porient in itertools.product((0,1),repeat=len(three)):
      pw={}; stp=[]
      for s in ('x','y'):
        o=ends[s]['o']
        if len(o)==1: pw[s]=o[0]
        else:
            po=porient[three.index(s)]; src,dst=(o[0],o[1]) if po==0 else (o[1],o[0]); stp.append(('cx',src,dst)); pw[s]=dst
      for Ls in ('x','y'):
        ot='y' if Ls=='x' else 'x'; q=pw[ot]
        P=pre+stp+[('cx',pw[Ls],L),('cx',pw[Ls],q)]
        WC0=C._run(P,nt,Cm)
        nv=0
        for core in C._core_family(L,q,vx,vy,three):
            out=C._pivot_g(C._run(core+ph,nt,WC0),hs,L,nt)
            if out is None: continue
            nv+=1
            if nv>2: break
            f=C._walsh2(out[1],out[2],len(out[0]))
            if f is None: continue
            res.append((2*C._cx_cost(P+core+ph)+f[0], tgtw,p1,p2,porient,Ls))
        print(tgtw,p1,p2,porient,Ls,'valid' if nv else '-', flush=True)
res.sort(); print(res[:5])
