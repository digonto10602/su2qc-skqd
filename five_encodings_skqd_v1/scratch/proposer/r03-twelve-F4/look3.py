import sys; sys.path.insert(0,'.')
from comps import *
import importlib.util
spec = importlib.util.spec_from_file_location('par','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F4/002-relay-tau-rccx-weakframe.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
ctx=ctxs()[1]; S=list(ctx.states)
A1,A2,A3=7,8,9
flags = [("x", 1), ("x", 2), ("rccx", 1, 2, A1), ("x", 2), ("x", 3), ("rccx", 1, 3, A2), ("x", 1), ("x", 3)]
sub = lambda ops: [tuple({"A1": A1, "A2": A2, "A3": A3}.get(x, x) if isinstance(x, str) else x for x in o) for o in ops]
wk = P._lower(sub(P.WFRAME))
img0 = classical_image(P.TAU+flags,10,S)
img = classical_image(P.TAU+flags+wk,10,S)
cs = components(ctx)
print('wires x0 x1 y0 y1 mp m qj A1 A2 A3')
for c in sorted(cs,key=len):
    for i in c:
        print(len(c), bits(img0[i][0][0],10), bits(img[i][0][0],10), np.round(img[i][0][1],3), '|', ' '.join(f'{ctx.h[i,j].real:+.3f}' for j in c if abs(ctx.h[i,j])>1e-9))
    print()
