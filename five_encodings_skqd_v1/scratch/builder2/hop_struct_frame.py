import sys, itertools, numpy as np, scipy.sparse as sp, scipy.sparse.csgraph as csg
sys.path[:0]=["src","../src","vendor/su2qc-encoding-0eb4b72/src"]
from fenc.terms import twelve_hop_structured as S
states,T=S._local_problem(); pos={int(s):i for i,s in enumerate(states)}
def frame_matrix(dx, sel, V):
    F=np.eye(80,dtype=complex)
    done=set()
    for s in map(int,states):
        if not sel(s) or s in done: continue
        t=s^dx
        if t not in pos or not sel(t): continue
        a,b=(s,t) if (s&dx&-(s&dx)) ==0 else (t,s)   # a: lowest set bit of dx is 0
        lb=(dx&-dx)
        a,b=(s,t) if (s&lb)==0 else (t,s)
        done|={a,b}
        ia,ib=pos[a],pos[b]
        F[ia,ia]=V[0,0];F[ia,ib]=V[0,1];F[ib,ia]=V[1,0];F[ib,ib]=V[1,1]
    return F
dX=0b1000011 &0  # placeholder
bit=lambda q:1<<q
dx=bit(0)|bit(1)|bit(5); dy=bit(2)|bit(3)|bit(4)
selx=lambda s: ((s>>0)&1)^((s>>1)&1)==1 and (s>>6)&1==1
sely=lambda s: ((s>>2)&1)^((s>>3)&1)==1 and (s>>6)&1==1
c,sn=np.cos(np.pi/4),np.sin(np.pi/4)
Vs={"ry+":np.array([[c,-sn],[sn,c]]),"ry-":np.array([[c,sn],[-sn,c]]),"H":np.array([[1,1],[1,-1]])/np.sqrt(2)}
for eta in (1j,1.0):
    K=-0.5*eta*T; K=K+K.conj().T
    for nm,V in Vs.items():
        Fx=frame_matrix(dx,selx,V); Fy=frame_matrix(dy,sely,V)
        F=Fy@Fx
        Kp=F@K@F.conj().T
        A=np.abs(Kp)>1e-9; np.fill_diagonal(A,False)
        n,lab=csg.connected_components(sp.csr_matrix(A),directed=False)
        sizes=np.bincount(lab)
        vals=sorted({round(float(abs(Kp[i,j])),4) for i in range(80) for j in range(80) if A[i,j]})
        print(eta,nm,"sizes",{int(k):int((sizes==k).sum()) for k in np.unique(sizes)},"moduli",vals,"herm",np.abs(Kp-Kp.conj().T).max())
print("---- with third frame stage")
d3=bit(0)|bit(1)|bit(2)|bit(3)
sel3=lambda s: (s>>6)&1==1 and ((s>>0)&1)==((s>>1)&1) and ((s>>2)&1)==((s>>3)&1) and ((s>>0)&1)!=((s>>2)&1)
from skqd.circuits_ir import _block_rounds,_real_gauge
for eta in (1j,1.0):
    K=-0.5*eta*T; K=K+K.conj().T
    V=Vs["ry+"]
    F=frame_matrix(d3,sel3,V)@frame_matrix(dy,sely,V)@frame_matrix(dx,selx,V)
    Kp=F@K@F.conj().T
    A=np.abs(Kp)>1e-9; np.fill_diagonal(A,False)
    n,lab=csg.connected_components(sp.csr_matrix(A),directed=False)
    sizes=np.bincount(lab)
    print(eta,"sizes",{int(k):int((sizes==k).sum()) for k in np.unique(sizes)})
    f,Aop=_real_gauge(states,Kp); print("gauge f",f)
    vals=sorted({round(float(abs(Kp[i,j])),4) for i in range(80) for j in range(80) if A[i,j]}); print(vals)
    for c in range(n):
        idx=np.where(lab==c)[0]
        if len(idx)>1:
            print(" comp",[format(int(states[i]),'07b')[::-1] for i in idx],[np.round(Kp[idx[0],j],3) for j in idx[1:]])
