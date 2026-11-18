import numpy as np, itertools
from sim import *
from v4 import P2, T
# states before T5 : P2 up to before T(2,0,6,1,0)
k=len(P2)-len(T(2,0,6,1,0))-len(T(3,1,4,1,0))
pre=P2[:k]
V=run(pre,7)
X=[int(np.argmax(abs(V[:,i]))) for i in range(80)]
f=[ (((x>>2)&1)^1)&((x>>6)&1) ^ (((x>>3)&1)&((x>>4)&1)) for x in X]
bits=lambda x,m: bin(x&m).count('1')&1
# search f = l1*l2 ^ l3 with l's affine over wires 1..6 (not 0, target)
sols=[]
forms=[(m,c) for m in range(0,128) if not m&1 for c in (0,1)]
for (m1,c1),(m2,c2) in itertools.combinations(forms,2):
    if m1==0 or m2==0: continue
    g=[(bits(x,m1)^c1)&(bits(x,m2)^c2) for x in X]
    r=[a^b for a,b in zip(f,g)]
    # r must be affine in wires 1..6
    for m3 in range(0,128,2):
        for c3 in (0,1):
            if all(bits(x,m3)^c3==ri for x,ri in zip(X,r)):
                sols.append((bin(m1).count('1')+bin(m2).count('1')+bin(m3).count('1'),m1,c1,m2,c2,m3,c3))
sols.sort()
for s in sols[:10]: print(s, [w for w in range(7) if s[1]>>w&1],[w for w in range(7) if s[3]>>w&1],[w for w in range(7) if s[5]>>w&1])
print(len(sols))
