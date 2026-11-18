import numpy as np
def v2(x):
    x%=8
    if x==0: return 3
    v=0
    while x%2==0: x//=2; v+=1
    return v
def solve_mod8(A, r):
    """return solution k with A k = r mod 8 or None"""
    A=np.array(A,dtype=np.int64)%8; r=np.array(r,dtype=np.int64)%8
    m,n=A.shape
    M=np.concatenate([A,r[:,None]],axis=1)
    colperm=list(range(n))
    # column ops tracked by matrix C (n x n): A C = reduced
    C=np.eye(n,dtype=np.int64)
    row=0
    piv=[]
    for _ in range(min(m,n)):
        sub=M[row:,row:n]
        if not sub.any(): break
        # find min valuation entry
        vals=np.vectorize(v2)(sub)
        i,j=np.unravel_index(np.argmin(vals),vals.shape)
        i+=row; j+=row
        M[[row,i]]=M[[i,row]]
        M[:,[row,j]]=M[:,[j,row]]; C[:,[row,j]]=C[:,[j,row]]
        a=M[row,row]; va=v2(a); u=a>>va  # odd unit
        uinv=pow(int(u),-1,8)
        # eliminate rows
        for ii in range(m):
            if ii!=row and M[ii,row]%8:
                f=(M[ii,row]>>va)*uinv%8
                M[ii]=(M[ii]-f*M[row])%8
        # eliminate columns (only A part)
        for jj in range(row+1,n):
            if M[row,jj]%8:
                f=(M[row,jj]>>va)*uinv%8
                M[:,jj]=(M[:,jj]-f*M[:,row])%8
                C[:,jj]=(C[:,jj]-f*C[:,row])%8
        piv.append(row); row+=1
    # now M[:, :n] is diagonal in first `row` entries
    y=np.zeros(n,dtype=np.int64)
    for i in range(m):
        d=M[i,i] if i<row else 0
        rhs=M[i,n]%8
        if i<row:
            vd=v2(d); 
            if v2(rhs)<vd: return None
            u=d>>vd; y[i]=((rhs>>vd)*pow(int(u),-1,8))%8 if rhs else 0
        else:
            if rhs: return None
    k=(C@y)%8
    assert ((A@k-r)%8==0).all()
    return k

def smith_left(A):
    """returns (U, d) with U A V = diag(d) (mod 8), U invertible; d list of length m (0 beyond rank)"""
    A=np.array(A,dtype=np.int64)%8
    m,n=A.shape
    M=A.copy(); U=np.eye(m,dtype=np.int64)
    row=0
    while row<min(m,n):
        sub=M[row:,row:]
        if not sub.any(): break
        vals=np.where(sub%8==0,3,np.where(sub%2,0,np.where(sub%4,1,2)))
        i,j=np.unravel_index(np.argmin(vals),vals.shape); i+=row; j+=row
        M[[row,i]]=M[[i,row]]; U[[row,i]]=U[[i,row]]
        M[:,[row,j]]=M[:,[j,row]]
        a=int(M[row,row]); va=v2(a); uinv=pow(a>>va,-1,8)
        col=M[:,row].copy()
        f=((col>>va)*uinv)%8; f[row]=0
        for ii in np.nonzero(f)[0]:
            M[ii]=(M[ii]-f[ii]*M[row])%8; U[ii]=(U[ii]-f[ii]*U[row])%8
        rw=M[row].copy()
        g=((rw>>va)*uinv)%8; g[:row+1]=0
        if g.any():
            M=(M-np.outer(M[:,row],g))%8
        row+=1
    d=[int(M[i,i]) if i<row else 0 for i in range(m)]
    return U,d
def residual_ok(Ur, d):
    for x,di in zip(Ur,d):
        x%=8
        if di%8==0:
            if x: return False
        elif v2(x)<v2(di): return False
    return True
