import sys, time, importlib.util; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
import tool
prog=sys.argv[1]
spec=importlib.util.spec_from_file_location('cand',prog); C=importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
keys=sys.argv[2:] or [k for k in tool._cases if k.startswith('2x4')]
for key in keys:
    ctx=tool.load(key)
    t=time.time()
    best=C._plan_frame(ctx)
    t1=time.time()-t
    if best is None:
        print(key,'frame None',round(t1,1),flush=True); continue
    ops,nanc=C._assemble_frame(ctx,best)
    ok = C._verify(ctx,ops,ctx.n_data+nanc,ctx.theta) if ctx.n_data+nanc<=13 else 'skip'
    t2=time.time()-t
    pl=C._plan(ctx); 
    t3=time.time()-t
    print(key,'frame cx',C._cx_cost(ops),'anc',nanc,'ok',ok,'old',None if pl is None else C._cx_cost(pl[0]),'times',round(t1,1),round(t2,1),round(t3,1),flush=True)
