import sys, importlib.util; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
import tool
spec=importlib.util.spec_from_file_location('cand','scratch/proposer/r02-spinnet-F3/cand.py'); C=importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
for key in sys.argv[1:]:
    ctx=tool.load(key)
    best=C._plan_frame(ctx)
    tot,W,rest,fit,nanc,L=best
    print(key,'tot',tot,'frame',C._cx_cost(W),'walk',fit[0],'nterms',len(fit[2]),'rest',rest)
    print('  W:',[o for o in W if o[0] not in ('ry',)])
    print('  terms:',[([rest[i] for i in range(len(rest)) if (m>>i)&1],round(c,4)) for m,c in fit[2]], 'const',round(fit[1],4))
    ops,_=C._assemble_frame(ctx,best)
    print('  assembled cx', C._cx_cost(ops))
