import numpy as np
def v2(x):
    x%=8
    if x==0: return 3
    v=0
    while x%2==0: x//=2; v+=1
    return v
INV={1:1,3:3,5:5,7:7}
def solve_mod8(A,b):
    """solve A s = b mod 8; returns s or None"""
    A=np.array(A,dtype=np.int64)%8; b=np.array(b,dtype=np.int64)%8
    m,n=A.shape
    M=np.concatenate([A,b[:,None]],1)
    colperm=list(range(n))
    r=0
    piv=[]
    # column transforms: we do row ops + column swaps only; pivot minimal valuation; then eliminate other entries in pivot column (rows) and pivot row (cols via column ops tracked)
    C=np.eye(n,dtype=np.int64)
    for r in range(min(m,n)):
        sub=M[r:,r:n]
        if not sub.any(): break
        vals=np.vectorize(v2)(sub)
        i,j=np.unravel_index(np.argmin(vals),vals.shape); i+=r; j+=r
        if vals.min()==3: break
        M[[r,i]]=M[[i,r]]
        M[:,[r,j]]=M[:,[j,r]]; C[:,[r,j]]=C[:,[j,r]]
        p=M[r,r]; vp=v2(p); u=INV[(p>>vp)%8]
        # normalize row r so pivot = 2^vp
        M[r]=(M[r]*u)%8
        for k in range(m):
            if k!=r and M[k,r]%8:
                f=(M[k,r]>>vp)
                M[k]=(M[k]-f*M[r])%8
        for k in range(r+1,n):
            if M[r,k]%8:
                f=(M[r,k]>>vp)
                M[:,k]=(M[:,k]-f*M[:,r])%8; C[:,k]=(C[:,k]-f*C[:,r])%8
        piv.append(vp)
    R=len(piv)
    # now M[:, :n] diagonal-ish in first R
    y=np.zeros(n,dtype=np.int64)
    for k in range(R):
        rhs=M[k,n]%8; vp=piv[k]
        if rhs % (1<<vp): return None
        y[k]=(rhs>>vp)%8
    for k in range(R,m):
        if M[k,n]%8: return None
    return (C@y)%8
if __name__=="__main__":
    rng=np.random.default_rng(1)
    for t in range(200):
        A=rng.integers(0,8,(6,5)); s=rng.integers(0,8,5); b=(A@s)%8
        x=solve_mod8(A,b); assert x is not None and ((A@x-b)%8==0).all()
    print("ok")
