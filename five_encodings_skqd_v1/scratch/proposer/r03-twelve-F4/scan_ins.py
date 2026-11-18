import sys; sys.path.insert(0,'.')
from comps import *
import importlib.util
spec = importlib.util.spec_from_file_location('par','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F4/002-relay-tau-rccx-weakframe.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
ctx=ctxs()[1]; S=list(ctx.states)
A1,A2,A3=7,8,9
flags = [("x", 1), ("x", 2), ("rccx", 1, 2, A1), ("x", 2), ("x", 3), ("rccx", 1, 3, A2), ("x", 1), ("x", 3)]
sub = lambda ops: [tuple({"A1": A1, "A2": A2, "A3": A3}.get(x, x) if isinstance(x, str) else x for x in o) for o in ops]
WF = sub(P.WFRAME)+[('ch',6,5)]
def fmt(vec):
    nz=np.nonzero(np.abs(vec)>1e-9)[0]
    ref=vec[nz[0]]/abs(vec[nz[0]])
    return ' '.join(f"{bits(i,10)[0]}{bits(i,10)[4:7]}:{np.round(vec[i]/ref,3)}" for i in nz)
for k in range(len(WF)+1):
    W = P.TAU+flags+P._lower(WF[:k])
    M = Sim(10,S).run(W).mat()
    hW = M@ctx.h@M.conj().T
    w,v=np.linalg.eigh(hW)
    ks=[j for j in range(len(w)) if abs(abs(w[j])-1)<1e-9]
    # pair b0 = (v+ + v-)/sqrt2 , b1 = (v+ - v-)/sqrt2 with phase fix
    vp=v[:,ks[1]]; vm=v[:,ks[0]]
    # choose phase so that b0 b1 are the hub/middle split: use h: b1 = hW b0 normalized
    # hub component: pick b0 = projection onto states that are images of hubs
    b0=None
    for ph in np.exp(1j*np.linspace(0,2*np.pi,8,endpoint=False)):
        c=(vp+ph*vm)/np.sqrt(2)
        if np.count_nonzero(np.abs(c)>1e-9) <= np.count_nonzero(np.abs(vp)>1e-9)//2: b0=c;break
    b1=hW@b0
    print(k, WF[k-1] if k else None, '| b0', fmt(b0), '| b1', fmt(b1))
