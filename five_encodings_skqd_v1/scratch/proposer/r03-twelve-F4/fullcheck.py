import sys, math; sys.path.insert(0,'.')
from sim import *
import importlib.util
spec = importlib.util.spec_from_file_location('c','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F4/003-strong-in-weak-coords.py')
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
for th in (0.37,-0.91,1.7):
    for ctx in ctxs('full',th):
        phi=math.atan2(ctx.eta.imag,ctx.eta.real)
        o=[('p',-phi,0),('p',-phi,1)]+C._ops(ctx.theta,7,8,9)+[('p',phi,0),('p',phi,1)]
        print(th, ctx.eta, check(o,10,ctx), cxcount(o))
