from common import *
c=ctxs()[1]; print(c.eta)
S=np.asarray(c.states); H=np.asarray(c.h)
for i,a in enumerate(S):
    for k,b in enumerate(S):
        if k>i and abs(H[i,k])>1e-9: print(label(a),' -- ',label(b), np.round(H[i,k].real,4))
