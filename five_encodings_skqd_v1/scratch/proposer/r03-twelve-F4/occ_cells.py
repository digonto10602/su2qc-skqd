import sys; sys.path.insert(0,'.')
from comps import *
import importlib.util, collections
spec = importlib.util.spec_from_file_location('par','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F4/002-relay-tau-rccx-weakframe.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
ctx=ctxs()[1]; S=list(ctx.states)
A1,A2,A3=7,8,9
flags = [("x", 1), ("x", 2), ("rccx", 1, 2, A1), ("x", 2), ("x", 3), ("rccx", 1, 3, A2), ("x", 1), ("x", 3)]
sub = lambda ops: [tuple({"A1": A1, "A2": A2, "A3": A3}.get(x, x) if isinstance(x, str) else x for x in o) for o in ops]
for nm,wk in [('pre-ch',P._lower(sub(P.WFRAME))),('post-ch',P._lower(sub(P.WFRAME))+[('ch',6,5)])]:
    M = Sim(10,S).run(P.TAU+flags+wk).mat()
    sup = np.abs(M)**2 @ np.ones(len(S))
    cnt=collections.Counter()
    for i in np.nonzero(sup>1e-9)[0]:
        cnt[((i>>4)&1,(i>>5)&1,(i>>8)&1,(i>>6)&1)]+=sup[i]
    print(nm, sorted((k,round(v,3)) for k,v in cnt.items()))
