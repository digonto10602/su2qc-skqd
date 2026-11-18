import sys, importlib.util
spec=importlib.util.spec_from_file_location("p",'scratch/proposer/r03-spinnet-F1/nohint.py'); p=importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
c=[c for c in t.cases("full") if c.key==sys.argv[1]][0]
ctx=c.context(0.37); st=[int(s) for s in ctx.states]; hz=p.hnz(p.np.asarray(ctx.h)); L=ctx.roles['link']
n=0; v=0; vs=[]
for i,opt in enumerate(p._fallback_order(ctx)):
    if i>=600: break
    for o2 in p.p4_variants(ctx,opt):
        n+=1
        ops,nanc=p.gen_ops(ctx,o2)
        if p.pivot_fixed(p.run(p.start(st),ops),L,ctx.n_data+nanc,hz,len(st)) is not None:
            v+=1; vs.append((i,p.cx_cost(ops)))
print(n,v,vs[:10])
for i,opt in enumerate(p._fallback_order(ctx)):
    if i in (0,362,364,370,402):
        print(i, opt)
