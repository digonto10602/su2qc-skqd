# derive x-end chain structure from h via the y-end decomposition
from common import *
c=ctxs()[1]
S=np.asarray(c.states); H=np.asarray(c.h)
def xi(s): return (s&1)|((s>>1)&1)<<1|((s>>5)&1)<<2|((s>>6)&1)<<3   # x0,x1,m,j
def yi(s): return ((s>>2)&1)|((s>>3)&1)<<1|((s>>4)&1)<<2|((s>>6)&1)<<3 # y0,y1,mp,j
T=np.zeros((16,16,16,16))
for i,si in enumerate(S):
    for k,sk in enumerate(S):
        T[xi(si),yi(si),xi(sk),yi(sk)]=H[i,k].real
M=T.transpose(0,2,1,3).reshape(256,256)
U,s,Vh=np.linalg.svd(M)
print(np.round(s[:5],4))
for k in range(4):
    Kx=(U[:,k]*np.sqrt(s[k])).reshape(16,16)
    print('term',k); 
    for a in range(16):
        for b in range(16):
            if abs(Kx[a,b])>1e-9: print('   ',format(a,'04b')[::-1],'<-',format(b,'04b')[::-1], round(Kx[a,b],4))
