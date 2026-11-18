import sys; sys.path.insert(0,'.')
from comps import *
import importlib.util
spec = importlib.util.spec_from_file_location('par','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F4/002-relay-tau-rccx-weakframe.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
ctx=ctxs()[1]  # eta=+1
S=list(ctx.states)
pre = P.TAU
img = classical_image(pre,7,S)
cs = components(ctx)
print('wires x0 x1 y0 y1 mp m qj')
for c in sorted(cs,key=len):
    print(len(c), [bits(img[i][0][0],7) for i in c] if len(c)>1 else '', end=' ')
    if len(c)>1: print([np.round(ctx.h[c[0],j],3) for j in c])
    else: print(bits(img[c[0]][0][0],7))
