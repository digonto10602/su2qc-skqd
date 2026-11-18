import sys, time
sys.path.insert(0,'scratch/proposer/r03-spinnet-F1')
from dmod2 import *
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
key=sys.argv[1]; iters=int(sys.argv[2]); seeds=int(sys.argv[3])
c=[c for c in t.cases("full") if c.key==key][0]
ctx=c.context(0.37); st=[int(s) for s in ctx.states]; hz=hnz(np.asarray(ctx.h)); L=ctx.roles['link']
h=HINTS3[key][0]; opt=h['opt']
ops,nanc=gen_ops(ctx,opt); ntot=ctx.n_data+nanc
S=boundary_set(ctx,ops,nanc,st); funcs=wire_functions(S,ops,ntot); H=stray_solver(S,L,funcs)
rest=[q for q in range(ntot) if q!=L]; ends=stray_space(H,S,L,rest)
sgs=sign_options(ctx,ops,nanc,st,hz,funcs)
print(key,"frame",2*cx_cost(ops),"ends",ends,"nsg",len(sgs),flush=True)
t0=time.time()
best=None
for si,aph in enumerate(sgs):
    ops2=frame_with_phases(ops,aph)
    fixed,rest_,imag=pivot_fixed(run(start(st),ops2),L,ntot,hz,len(st))
    for sd in range(seeds):
        wc,terms,order,end=walsh_open(fixed,rest_,ends,1,iters,sd)
        if best is None or wc<best[0]:
            best=(wc,si,len(terms)); print(" new",best,"%.0fs"%(time.time()-t0),flush=True)
print("best",best)
