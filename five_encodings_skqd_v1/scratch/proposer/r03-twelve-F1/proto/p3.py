import sys; sys.path.insert(0,'.')
from lib import *
from p1helpers import *
from scipy.optimize import linprog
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
def target_on(G,V,wires):
    nz=np.argwhere(np.abs(G)>1e-9)
    assert all(a^c==64 for a,c in nz)
    occ=np.nonzero(np.abs(V).sum(axis=1)>1e-9)[0]
    tgt={}
    for a in occ:
        s=a&~64; pat=sum(((s>>w)&1)<<i for i,w in enumerate(wires))
        val=G[s,s|64].real
        if pat in tgt and abs(tgt[pat]-val)>1e-9: return None
        tgt[pat]=val
    return tgt
def Gfor(ops,kk,names,fl):
    g=frame_gates(ops,kk,names)
    qc=QuantumCircuit(10); emit(qc,g,{AN:7})
    if fl>=1: qc.rccx(0,1,5)
    if fl>=2: qc.x(4);qc.x(5);qc.rccx(4,5,8);qc.x(4);qc.x(5)
    if fl>=3: qc.rccx(8,7,9)
    V=Operator(qc).data[:,S]; return V@H@V.conj().T, V
if __name__=='__main__':
    kinds=sys.argv[1].split(','); sw=[int(x) for x in sys.argv[2]]
    ops=P_ops(kinds,sw)
    A,r,names=phase_system(ops,S,comps,cent,tail,even=True)
    nv=len(names); nc=len(comps); A0=A[:,:nv]; Sg=A[:,nv:]
    feas=[]
    for sv in itertools.product([0,1],repeat=nc):
        k=solve_mod8(A0,(r-Sg@np.array(sv))%8)
        if k is not None: feas.append((sv,k))
    out=[]
    flcost={0:0,1:6,2:12,3:18}
    for sv,k in feas:
        kk=(2*k)%8
        for fl in range(4):
            G,V=Gfor(ops,kk,names,fl)
            avail=[0,1,2,3,4,5,7]+([8] if fl>=2 else [])+([9] if fl>=3 else [])
            for nb in range(2,7):
                for W in itertools.combinations(avail,nb):
                    if fl>=2 and 8 not in W and not (fl==3 and 9 in W): continue
                    if fl==3 and 9 not in W: continue
                    tgt=target_on(G,V,W)
                    if tgt is None: continue
                    sup,c=sparse_fit(tgt,nb)
                    tc=tour_cost([m for m in sup if m])
                    out.append((tc+flcost[fl],tc,fl,W,sv,len(sup)))
    out.sort()
    for o in out[:15]: print(o)
