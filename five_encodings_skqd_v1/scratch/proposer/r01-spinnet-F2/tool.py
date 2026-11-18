from common import *
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
CASES={c.key:c for c in TASK.cases('full')}
def ctx_of(key,th=0.37): return CASES[key].context(th)
def apply(qc,g):
    nm=g[0]; a=g[1:]
    getattr(qc,nm)(*a)
def frame_unitary(n,gates):
    qc=QuantumCircuit(n)
    for g in gates: apply(qc,g)
    return Operator(qc).data
def analyse(ctx,gates,nanc=0,pivot=None,verbose=True):
    n=ctx.n_data+nanc
    U=frame_unitary(n,gates)
    st=[int(s) for s in ctx.states]
    V=U[:,st]
    h=np.asarray(ctx.h)
    Hf=V@h@V.conj().T
    # image support
    img=set()
    for j in range(len(st)):
        nz=np.nonzero(np.abs(V[:,j])>1e-9)[0]
        img|=set(int(i) for i in nz)
    nzs=np.argwhere(np.abs(Hf)>1e-9)
    ok=True; piv=set()
    for i,j in nzs:
        d=int(i)^int(j)
        if d==0 or d&(d-1): ok=False
        else: piv.add(d)
    # image must be basis states? check each code maps to basis state
    basis=all(np.sum(np.abs(V[:,j])>1e-9)==1 for j in range(len(st)))
    return dict(ok=ok,piv=piv,basis=basis,Hf=Hf,img=img,V=V)
def dtable(ctx,res,p):
    Hf=res['Hf']; img=res['img']; tab={}
    for i in sorted(img):
        if (i>>p)&1: continue
        j=i|(1<<p)
        tab[i]=Hf[j,i]
    for i in sorted(img):
        if (i>>p)&1:
            j=i&~(1<<p)
            if j not in tab: tab[j]=Hf[i,j]
    return tab
def fitD(ctx,gates,p,nanc=0):
    """find real/complex d_k with P (X_p D) P = Hf; returns (resid, dict k->d, free set)"""
    n=ctx.n_data+nanc
    U=frame_unitary(n,gates)
    st=[int(s) for s in ctx.states]
    V=U[:,st]; h=np.asarray(ctx.h)
    Hf=V@h@V.conj().T
    P=V@V.conj().T
    sup=sorted(set(int(i) for i in np.nonzero(np.abs(V).sum(1)>1e-9)[0]))
    ks=sorted(set(i&~(1<<p) for i in sup))
    cols=[]
    for k in ks:
        A=np.zeros((2**n,2**n),complex); A[k|(1<<p),k]=1; A[k,k|(1<<p)]=1
        Q=np.eye(2**n)-P
        cols.append(np.concatenate([(P@A@P)[np.ix_(sup,sup)].ravel(),(Q@A@P).ravel()]))
    M=np.array(cols).T; y=np.concatenate([Hf[np.ix_(sup,sup)].ravel(),np.zeros(4**n)])
    # hermitian: allow complex d with A = d|k+p><k| + conj... use real d first
    d,res,rk,sv=np.linalg.lstsq(M,y,rcond=None)
    resid=np.linalg.norm(M@d-y)
    # null space
    u,s,vh=np.linalg.svd(M,full_matrices=True)
    null=vh[np.sum(s>1e-9):]
    free=[ks[i] for i in range(len(ks)) if np.linalg.norm(null[:,i])>1e-6] if len(null) else []
    return resid, dict(zip(ks,d)), free
