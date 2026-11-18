import sys, importlib.util, math
sys.path.insert(0,'.')
from sim import *
spec = importlib.util.spec_from_file_location('par','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F4/002-relay-tau-rccx-weakframe.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
for ctx in ctxs():
    phi = math.atan2(ctx.eta.imag, ctx.eta.real)
    ops = [('p',-phi,0),('p',-phi,1)] + P._ops(ctx.theta,7,8,9) + [('p',phi,0),('p',phi,1)]
    print(check(ops,10,ctx), cxcount(ops))
