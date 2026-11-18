import sys
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
t = tasks.get("spinnet-hop")
key=sys.argv[1]; want=eval(sys.argv[2])
c=[c for c in t.cases("full") if c.key==key][0]
ctx=c.context(0.37)
st=[int(s) for s in ctx.states]; hz=hnz(np.asarray(ctx.h)); L=ctx.roles['link']
for opt, ops, nanc in variants(ctx):
    if all(opt[k]==v for k,v in want.items()):
        pf=pivot_fixed(run(start(st),ops),L,ctx.n_data+nanc,hz,len(st))
        if pf is None: continue
        fixed,rest,imag=pf
        print(opt, rest, imag)
        for k in sorted(fixed): print("  ",k, round(fixed[k],4))
        print(walsh_solve(fixed,rest,2))
        break
