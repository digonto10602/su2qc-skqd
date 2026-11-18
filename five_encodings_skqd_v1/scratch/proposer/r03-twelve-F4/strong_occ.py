import sys; sys.path.insert(0,'.')
from comps import *
import importlib.util
spec = importlib.util.spec_from_file_location('par','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F4/002-relay-tau-rccx-weakframe.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
ctx=ctxs()[1]; S=list(ctx.states)
A1,A2,A3=7,8,9
flags = [("x", 1), ("x", 2), ("rccx", 1, 2, A1), ("x", 2), ("x", 3), ("rccx", 1, 3, A2), ("x", 1), ("x", 3)]
X0,X1,Y0,Y1,MP,M,QJ=range(7)
chs=[("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ)]
W=P.TAU+flags+chs
Mt = Sim(10,S).run(W).mat()
hW = Mt@ctx.h@Mt.conj().T
occ=set()
for k in range(len(S)):
    for i in np.nonzero(np.abs(Mt[:,k])>1e-9)[0]:
        if (i>>A2)&1: occ.add(int(i))
print(len(occ), sorted(bits(i,10) for i in occ))
w,v=np.linalg.eigh(hW)
for k in range(len(w)):
    if abs(abs(w[k])-1)<1e-9:
        nz=np.nonzero(np.abs(v[:,k])>1e-9)[0]; print(w[k],[(bits(i,10),np.round(v[i,k],3)) for i in nz])
