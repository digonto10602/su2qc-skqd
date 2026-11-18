import sys, itertools
from common import *
from harness import load
m=load(sys.argv[1]); case=sys.argv[2]
c=[c for c in TASK.cases('full') if c.key==case][0]; ctx=c.context(0.37)
L,vx,vy,xo,yo=m.analyse(ctx); vl=[v for v,_ in m.vertex_list(ctx)]
for zs, ms, kc, fl in itertools.product(((), (vx,), (vy,), (vx, vy)), (False, True), (False, True), [fs for r in range(len(vl)+1) for fs in itertools.combinations(vl,r)]):
    fops=m.frame_variant(ctx,zs,ms,kc,(),fl); res=m.solve_R(ctx,fops)
    if res is None: print(zs,ms,kc,fl,'invalid'); continue
    terms,imag=res; print(zs,ms,kc,fl,'frame',m.cx_cost(fops),'R',m.pp_cx(terms),'terms',len(terms))
