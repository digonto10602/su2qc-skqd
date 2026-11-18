import sys, time, importlib.util, numpy as np, harness
path = sys.argv[1]; use_memo = sys.argv[2] == '1'
keys = sys.argv[3:] or None
spec = importlib.util.spec_from_file_location('prog', path)
prog = importlib.util.module_from_spec(spec); spec.loader.exec_module(prog)
prog.USE_MEMO = use_memo
tot = 0
T0 = time.time()
for ctx in harness.ctxs(0.37, keys):
    t = time.time()
    p = prog.plan(ctx)
    st = [int(s) for s in ctx.states]; h = np.asarray(ctx.h)
    ok = all(prog.verify(ctx, p, st, h, th) for th in (0.37, -0.91, 1.7))
    b = prog.build(ctx)
    tot += p['cost'][0]
    print(ctx.case, p['cost'], ok, '%.1fs' % (time.time() - t), flush=True)
print('total CX', tot, 'time %.1f' % (time.time() - T0))
