import sys, importlib.util, numpy as np, harness
spec = importlib.util.spec_from_file_location('prog', sys.argv[1])
prog = importlib.util.module_from_spec(spec); spec.loader.exec_module(prog)
for ctx in harness.ctxs(0.37, sys.argv[2:] or None):
    p = prog.plan(ctx)
    L = ctx.roles['link']
    rot = prog.rotation_ops(L, p['typ'], p['sup'], p['order'], p['others'], 0.37, p['end'])
    nz = [S for S in p['sup'] if S]
    print(ctx.case, p['cost'][0], 'W', prog.cx_cost(p['W']), 'Winv', prog.cx_cost(p['Winv']), 'tour', prog.cx_cost(rot), 'nonconst terms', len(nz), 'end', bin(p['end']), 'cfg', p['cfg'])
