from tool import *
from rot import *
from scipy.optimize import linprog
def build_system(ctx,U,p,typ,n):
    st=[int(s) for s in ctx.states]
    V=U[:,st]; h=np.asarray(ctx.h)
    Hf=V@h@V.conj().T; P=V@V.conj().T; Q=np.eye(2**n)-P
    others=[w for w in range(n) if w!=p]
    K=2**(n-1)
    cols=[]
    for kk in range(K):
        k=0
        for i,w in enumerate(others):
            if (kk>>i)&1: k|=1<<w
        A=np.zeros((2**n,2**n),complex)
        if typ=='X': A[k|(1<<p),k]=1; A[k,k|(1<<p)]=1
        else: A[k|(1<<p),k]=1j; A[k,k|(1<<p)]=-1j
        cols.append(np.concatenate([(P@A@P).ravel(),(Q@A@P).ravel()]))
    M=np.array(cols).T; y=np.concatenate([Hf.ravel(),np.zeros(4**n)])
    rows=np.nonzero((np.abs(M).sum(1)>1e-12)|(np.abs(y)>1e-12))[0]
    M=M[rows]; y=y[rows]
    Mr=np.vstack([M.real,M.imag]); yr=np.concatenate([y.real,y.imag])
    return Mr,yr,others
def evaluate(ctx,gates,p,nanc=0,iters=6,verbose=False):
    n=ctx.n_data+nanc
    U=frame_unitary(n,gates)
    best=None
    for typ in ('X','Y'):
        Mr,yr,others=build_system(ctx,U,p,typ,n)
        d,res,rk,sv=np.linalg.lstsq(Mr,yr,rcond=None)
        if np.linalg.norm(Mr@d-yr)>1e-8: continue
        k=n-1; N=2**k; W=walsh_matrix(k)  # d = W^T a  (W symmetric)
        # reduce rows: independent
        A=Mr@W
        u,s,vh=np.linalg.svd(A,full_matrices=False)
        r=np.sum(s>1e-9); A2=(np.diag(s[:r])@vh[:r]); b2=(u[:,:r].T@yr)
        w=np.ones(N); sup=None
        for it in range(iters):
            c=np.concatenate([w,w])
            res=linprog(c,A_eq=np.hstack([A2,-A2]),b_eq=b2,bounds=[(0,None)]*(2*N),method='highs')
            if res.status!=0: break
            a=res.x[:N]-res.x[N:]; a[np.abs(a)<1e-9]=0
            s_={S:a[S] for S in range(N) if abs(a[S])>1e-9}
            if sup is None or len(s_)<len(sup): sup=s_
            w=1/(np.abs(a)+1e-4)
        cost,order=tsp_cost(list(sup.keys()))
        cand=(cost,len(sup),typ,sup,order,others)
        if best is None or cand[:2]<best[:2]: best=cand
    return best
