# Operator-Schmidt test of the half-link split: x-end (x0,x1,qm,qjL) | y-end (y0,y1,qmp,qjR), qjL=qjR=qj
import numpy as np
from fenc.compress import tasks
np.set_printoptions(linewidth=200, precision=4, suppress=True)
for c in tasks.get('twelve-hop').cases('full'):
    ctx = c.context(0.37); S = np.asarray(ctx.states); H = np.asarray(ctx.h)
    def bit(s,w): return (s>>w)&1
    def xi(s): return bit(s,0)|bit(s,1)<<1|bit(s,5)<<2|bit(s,6)<<3
    def yi(s): return bit(s,2)|bit(s,3)<<1|bit(s,4)<<2|bit(s,6)<<3
    T = np.zeros((16,16,16,16),complex)  # [xo,yo,xi,yi]
    for i,si in enumerate(S):
        for j,sj in enumerate(S):
            T[xi(si),yi(si),xi(sj),yi(sj)] = H[i,j]
    M = T.transpose(0,2,1,3).reshape(256,256)
    sv = np.linalg.svd(M, compute_uv=False)
    print(c.key, 'op-Schmidt sv:', np.round(sv[:6],4))
    U,s,Vh = np.linalg.svd(M)
    for k in range(int((s>1e-9).sum())):
        Kx = (U[:,k]*np.sqrt(s[k])).reshape(16,16)
        print(' Kx%d singular values:'%k, np.round(np.linalg.svd(Kx,compute_uv=False)[:8],4))
