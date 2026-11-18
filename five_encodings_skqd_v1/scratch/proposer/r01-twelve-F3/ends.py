import numpy as np
from common import *
cs = ctxs(); ctx = cs['eta=+1']
S, h1 = h1_of(ctx)
LB = [0,1,5,6]   # x0 x1 qm J   -> local bits 0..3
RB = [2,3,4,6]   # y0 y1 qmp J(copy)
def split(s):
    l = sum(((s>>b)&1)<<i for i,b in enumerate(LB)); r = sum(((s>>b)&1)<<i for i,b in enumerate(RB)); return l, r
nx = lambda s: (s&1)+((s>>1)&1)
T4 = np.zeros((16,16,16,16))  # Lout, Lin, Rout, Rin
for i,a in enumerate(S):
    for k,b in enumerate(S):
        if abs(h1[i,k])>1e-12 and nx(a)==nx(b)+1:
            la,ra = split(a); lb,rb = split(b)
            T4[la,lb,ra,rb] = h1[i,k].real
assert np.abs(h1.imag).max()<1e-12
Mx = T4.reshape(256,256)
U,sv,Vt = np.linalg.svd(Mx)
print('sv', np.round(sv[:6],4))
KA = U[:,0].reshape(16,16)*np.sqrt(sv[0]); KB = U[:,1].reshape(16,16)*np.sqrt(sv[1])
RA = Vt[0].reshape(16,16)*np.sqrt(sv[0]); RB_ = Vt[1].reshape(16,16)*np.sqrt(sv[1])
def lab(l): return f"x{l&1}{(l>>1)&1}q{(l>>2)&1}J{(l>>3)&1}"
for nm,K in (('KA',KA),('KB',KB)):
    print(nm)
    for o in range(16):
        for i in range(16):
            if abs(K[o,i])>1e-9: print('  ',lab(i),'->',lab(o), round(K[o,i],4))
np.save('KLparts.npy', np.array([KA,KB,RA,RB_]))
