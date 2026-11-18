import numpy as np
def v2(x):
    x%=8
    if x==0: return 3
    v=0
    while x%2==0: x//=2; v+=1
    return v
def solve_mod8(A, r):
    """one solution of A k = r (mod 8) or None. Smith-type elimination with column ops tracked."""
    A=np.array(A,dtype=np.int64)%8; r=np.array(r,dtype=np.int64)%8
    m,n=A.shape
    M=np.concatenate([A,r[:,None]],1)
    C=np.eye(n,dtype=np.int64)
    row=0
    while row<min(m,n):
        sub=M[row:,row:n]
        if not sub.any(): break
        vals=np.vectorize(v2)(sub)
        i,j=np.unravel_index(np.argmin(vals),vals.shape); i+=row; j+=row
        M[[row,i]]=M[[i,row]]; M[:,[row,j]]=M[:,[j,row]]; C[:,[row,j]]=C[:,[j,row]]
        a=int(M[row,row]); va=v2(a); ui=pow(a>>va,-1,8)
        # row elimination: rows below/above have entries divisible by 2^va (min valuation)
        f=((M[:,row]>>va)*ui)%8; f[row]=0
        M=(M-np.outer(f,M[row]))%8
        g=((M[row,:n]>>va)*ui)%8; g[:row+1]=0
        M[:,:n]=(M[:,:n]-np.outer(M[:,row],g))%8
        C=(C-np.outer(C[:,row],g))%8
        row+=1
    y=np.zeros(n,dtype=np.int64)
    for i in range(m):
        rhs=int(M[i,n])
        if i<row:
            d=int(M[i,i]); vd=v2(d)
            if v2(rhs)<vd: return None
            y[i]=((rhs>>vd)*pow(d>>vd,-1,8))%8 if rhs else 0
        elif rhs: return None
    k=(C@y)%8
    if ((A@k-r)%8).any(): return None
    return k
def gf2_solve(A,b):
    A=np.array(A,dtype=np.uint8)%2; b=np.array(b,dtype=np.uint8)%2
    m,n=A.shape
    M=np.concatenate([A,b[:,None]],1)
    piv=[]; r=0
    for c in range(n):
        p=None
        for i in range(r,m):
            if M[i,c]: p=i;break
        if p is None: continue
        M[[r,p]]=M[[p,r]]
        for i in range(m):
            if i!=r and M[i,c]: M[i]^=M[r]
        piv.append(c); r+=1
        if r==m: break
    for i in range(r,m):
        if M[i,-1]: return None
    x=np.zeros(n,np.uint8)
    for i,c in enumerate(piv): x[c]=M[i,-1]
    return x
if __name__=='__main__':
    rng=np.random.default_rng(1)
    for t in range(200):
        A=rng.integers(0,8,(6,5)); k=rng.integers(0,8,5); r=(A@k)%8
        s=solve_mod8(A,r); assert s is not None and not ((A@s-r)%8).any()
    print('ok')
