import sys
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
t = tasks.get("spinnet-hop")
key=sys.argv[1]; want=eval(sys.argv[2]); spec=eval(sys.argv[3])  # spec: dict wire->bit for spectators
c=[c for c in t.cases("full") if c.key==key][0]
ctx=c.context(0.37)
st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); L=ctx.roles['link']
for opt, ops, nanc in variants(ctx):
    if not all(opt[k]==v for k,v in want.items()): continue
    n=ctx.n_data+nanc
    sel=[i for i,s in enumerate(st) if all(((s>>w)&1)==b for w,b in spec.items())]
    idx,col,amp,m=run(start(st),ops)
    for k in sel:
        terms=[(format(int(i),'0%db'%n)[::-1],np.round(a,3)) for i,cc,a in zip(idx,col,amp) if cc==k]
        print(format(st[k],'0%db'%ctx.n_data)[::-1], '->', terms)
    print(np.round(h[np.ix_(sel,sel)],3))
    break
