import sys; sys.path.insert(0,'.')
from comps import *
import importlib.util
spec = importlib.util.spec_from_file_location('par','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F4/002-relay-tau-rccx-weakframe.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
ctx=ctxs()[1]; S=list(ctx.states)
A1,A2,A3=7,8,9
flags = [("x", 1), ("x", 2), ("rccx", 1, 2, A1), ("x", 2), ("x", 3), ("rccx", 1, 3, A2), ("x", 1), ("x", 3)]
sub = lambda ops: [tuple({"A1": A1, "A2": A2, "A3": A3}.get(x, x) if isinstance(x, str) else x for x in o) for o in ops]
wk=P._lower(sub(P.WFRAME))
for extra_name, extra in [('wkf',[]), ('G',[('h',0),('cx',5,4)])]:
  M = Sim(10,S).run(P.TAU+flags+wk+extra).mat()
  for tau in range(8):
    x1,y0,y1=tau>>2&1,tau>>1&1,tau&1
    occ=set()
    for i in range(1024):
        if np.linalg.norm(M[i])>1e-9 and ((i>>1)&1,(i>>2)&1,(i>>3)&1)==(x1,y0,y1):
            occ.add(f"{i&1}{(i>>4)&1}{(i>>5)&1}{(i>>6)&1}|{(i>>7)&1}{(i>>8)&1}")
    print(extra_name,'tau',x1,y0,y1, len(occ), sorted(occ))
