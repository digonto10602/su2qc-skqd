import itertools, numpy as np
from common import *
c=ctxs()[1]
def mkW(zm=False, zmp=False):
    def W(b):
        b.cx(0,1); b.cx(3,2); b.cx(5,0); b.cx(0,3); b.cx(4,3)
        if zm: b.z(5)
        if zmp: b.z(4)
        a=b.alloc(1)[0]
        b.rccx(1,6,a); b.ch(a,5); b.rccx(1,6,a)
        b.rccx(2,6,a); b.ch(a,4); b.rccx(2,6,a)
        b.x(1); b.x(2); b.rccx(1,2,a); b.ch(a,0); b.rccx(1,2,a); b.x(1); b.x(2)
        b.free([a])
    return W
def solve_affine(X, Y):
    # find A,k with Y = X A + k over GF2 ; X: (N,nx) Y:(N,ny)
    N=X.shape[0]; Xa=np.concatenate([X,np.ones((N,1),int)],1)
    sols=[]
    for col in range(Y.shape[1]):
        # gaussian elimination
        M=np.concatenate([Xa,Y[:,col:col+1]],1)%2
        r=0; piv=[]
        for cc in range(Xa.shape[1]):
            p=[i for i in range(r,N) if M[i,cc]]
            if not p: continue
            M[[r,p[0]]]=M[[p[0],r]]
            for i in range(N):
                if i!=r and M[i,cc]: M[i]^=M[r]
            piv.append(cc); r+=1
        if any(M[i,-1] and not M[i,:-1].any() for i in range(N)): return None
        x=np.zeros(Xa.shape[1],int)
        for i,cc in enumerate(piv): x[cc]=M[i,-1]
        sols.append(x)
    return np.array(sols).T
for zm in (False,True):
  for zmp in (False,True):
    G,U,n=frame(c,mkW(zm,zmp),show_it=False)
    pairs=[(a,b_) for a in range(2**n) for b_ in range(a+1,2**n) if abs(G[a,b_])>1e-9]
    P=[(a,b_) if not (a>>6)&1 else (b_,a) for a,b_ in pairs]  # (center j0, bright j1)
    bits=lambda v:[(v>>w)&1 for w in range(7)]
    X=np.array([bits(b_)[:6] for a,b_ in P]); Y=np.array([[x^y for x,y in zip(bits(a)[:6],bits(b_)[:6])] for a,b_ in P])
    A=solve_affine(X,Y)
    print(zm,zmp,'affine solvable' if A is not None else 'no')
    if A is not None: print(A)
