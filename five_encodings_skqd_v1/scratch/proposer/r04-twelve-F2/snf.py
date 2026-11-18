import numpy as np
from z8 import v2
def syndrome_map(A):
    """returns (L, mods) with: x in im(A) mod 8  iff  (L x) % mods == 0 elementwise. """
    A=np.array(A,dtype=np.int64)%8
    m,n=A.shape
    L=np.eye(m,dtype=np.int64)
    M=A.copy(); row=0
    vv=np.vectorize(v2)
    while row<min(m,n):
        sub=M[row:,row:]
        if not sub.any(): break
        vals=vv(sub)
        i,j=np.unravel_index(np.argmin(vals),vals.shape); i+=row; j+=row
        M[[row,i]]=M[[i,row]]; L[[row,i]]=L[[i,row]]
        M[:,[row,j]]=M[:,[j,row]]
        a=int(M[row,row]); va=v2(a); u=pow(a>>va,-1,8)
        M[row]=(M[row]*u)%8; L[row]=(L[row]*u)%8   # pivot = 2^va
        f=(M[:,row]>>va)%8; f[row]=0
        M=(M-np.outer(f,M[row]))%8; L=(L-np.outer(f,L[row]))%8
        g=(M[row,:]>>va)%8; g[row]=0
        M=(M-np.outer(M[:,row],g))%8
        row+=1
    mods=np.full(m,8,dtype=np.int64)
    for i in range(row):
        mods[i]=2**v2(int(M[i,i]))
    return L,mods
def syn(L,mods,x):
    return tuple(((L@(np.array(x,dtype=np.int64)%8))%8)%mods)
if __name__=='__main__':
    rng=np.random.default_rng(0)
    from z8 import solve_mod8
    for t in range(300):
        A=rng.integers(0,8,(7,4))*rng.integers(1,3,(7,4)); x=rng.integers(0,8,7)
        if t%2: x=(A@rng.integers(0,8,4))%8
        L,mods=syndrome_map(A)
        a=all(v==0 for v in syn(L,mods,x)); b=solve_mod8(A,x) is not None
        assert a==b,(t,a,b)
    print('ok')
