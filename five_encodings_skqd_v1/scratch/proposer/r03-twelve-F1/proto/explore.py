import sys; sys.path.insert(0,'.'); sys.path.insert(0,'..')
import numpy as np, itertools, importlib
import draft2 as D
from z8 import smith_left, v2
from scipy.optimize import linprog
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
S=np.load('../S.npy'); H=np.load('../H.npy')
comps,cent=D.components(H)
bit=D.bit
TAILS={'none':lambda c:0*c,'ccz':lambda c:4*(1-bit(c,1))*bit(c,3)*bit(c,4),'cz':lambda c:4*bit(c,6)*bit(c,0),
       'both':D.landing_phase}
def sign_space(ops,tail):
    pos,ph=D.trace(ops,S); ph=(ph+tail(pos[-1]))%8
    names=[(p,w) for p in range(len(pos)) for w in range(7)]
    Ac=np.array([2*bit(pos[p],w) for p,w in names]).T
    rows=[];rhs=[];srow=[]
    for ci,comp in enumerate(comps):
        s0=comp[0]
        for s in comp[1:]:
            sv=[0]*len(comps); sv[ci]=4*((s in cent)-(s0 in cent))
            rows.append(Ac[s]-Ac[s0]); srow.append(sv); rhs.append(-(ph[s]-ph[s0]))
    A=np.array(rows)%8; Sg=np.array(srow)%8; r=np.array(rhs)%8
    k=D.solve_mod8(np.concatenate([A,Sg],axis=1),r)
    if k is None: return None
    sv0=k[len(names):]%2
    U,d=smith_left(A)
    mods=[8 if x%8==0 else 2**v2(x) for x in d]
    cls=[]
    for i in range(len(comps)):
        e=np.zeros(len(comps),dtype=np.int64); e[i]=1
        y=(U@(Sg@e))%8
        cls.append([1 if (mods[j]==8 and y[j]%8) else 0 for j in range(len(y))])
    C=np.array(cls)%2  # nc x m ; want sv with sv@C = 0 mod 2
    # kernel of C^T over GF2
    M=C.T.copy()%2; ncols=M.shape[1]; piv=[]; row=0
    M=M.astype(np.int64)
    for col in range(ncols):
        pr=[i for i in range(row,M.shape[0]) if M[i,col]]
        if not pr: continue
        M[[row,pr[0]]]=M[[pr[0],row]]
        for i in range(M.shape[0]):
            if i!=row and M[i,col]: M[i]^=M[row]
        piv.append(col); row+=1
    free=[c for c in range(ncols) if c not in piv]
    basis=[]
    for f in free:
        v=np.zeros(ncols,dtype=np.int64); v[f]=1
        for i,pc in enumerate(piv):
            if M[i,f]: v[pc]=1
        basis.append(v)
    out=[]
    for coef in itertools.product([0,1],repeat=len(basis)):
        v=sv0.copy()
        for c_,b in zip(coef,basis):
            if c_: v=(v+b)%2
        out.append(tuple(int(x) for x in v))
    return out
def sparse_fit(tgt,nb):
    n=2**nb
    WAL=np.array([[(-1)**bin(p&m).count('1') for m in range(n)] for p in range(n)],float)
    pats=sorted(tgt); Wm=WAL[pats]; t=np.array([tgt[p] for p in pats])
    res=linprog(np.ones(2*n),A_eq=np.hstack([Wm,-Wm]),b_eq=t,bounds=[(0,None)]*(2*n),method='highs')
    c=res.x[:n]-res.x[n:]
    sup=[m for m in range(n) if abs(c[m])>1e-9]
    changed=True
    while changed:
        changed=False
        for m in sorted(sup,key=lambda m:abs(c[m])):
            s2=[x for x in sup if x!=m]
            cc=np.linalg.lstsq(Wm[:,s2],t,rcond=None)[0]
            if np.abs(Wm[:,s2]@cc-t).max()<1e-9:
                sup=s2; c=np.zeros(n); c[s2]=cc; changed=True; break
    return sup,c
def tour(sup):
    p=D.gray_order(list(sup)+[0]); return sum(bin(p[i]^p[i+1]).count('1') for i in range(len(p)-1))
def frame_with(ops,phases,rtail):
    g=D.frame_gates(ops,phases)
    g=g[:-7]  # strip NEG_AN + ch + ch
    return g+rtail
def evalG(gates,nq=8):
    qc=QuantumCircuit(nq)
    for gg in gates:
        getattr(qc,gg[0])(*[7 if q==D.AN else q for q in gg[1:]])
    V=Operator(qc).data[:,S]
    return V@H@V.conj().T,V
def pivot_ok(G):
    nz=np.argwhere(np.abs(G)>1e-9)
    return all(int(a)^int(c)==64 for a,c in nz) and (len(nz)==0 or np.abs(G[nz[:,0],nz[:,1]].imag).max()<1e-9)
def target(G,V,W):
    tgt={}
    for a in np.nonzero(np.abs(V).sum(axis=1)>1e-9)[0]:
        s=int(a)&~64; pat=sum(((s>>w)&1)<<i for i,w in enumerate(W)); val=G[s,s|64].real
        if pat in tgt and abs(tgt[pat]-val)>1e-9: return None
        tgt[pat]=val
    return tgt
def best_mux(G,V,avail,minw=2,maxw=7):
    best=None
    for nb in range(minw,min(maxw,len(avail))+1):
        for W in itertools.combinations(avail,nb):
            tgt=target(G,V,W)
            if tgt is None: continue
            sup,c=sparse_fit(tgt,nb)
            tc=tour([m for m in sup if m])
            if best is None or tc<best[0]: best=(tc,W,sup)
    return best
