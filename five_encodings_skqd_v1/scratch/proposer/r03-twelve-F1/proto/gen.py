"""generic frame feasibility: P classical ops (cx / tof kinds / cs), R' tail gates, Z8 solve with needed sign patterns."""
import sys; sys.path.insert(0,'.'); sys.path.insert(0,'..')
import numpy as np, itertools
import draft2 as D
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
from z8 import smith_left, v2
S=np.load('../S.npy'); H=np.load('../H.npy')
comps,cent=D.components(H)
bit=D.bit
NQ=8
def unitary(gates,nq=NQ):
    qc=QuantumCircuit(nq)
    for g in gates: getattr(qc,g[0])(*[7 if q==D.AN else q for q in g[1:]])
    return Operator(qc).data
def is_pivot(Gp,tol=1e-9):
    nz=np.argwhere(np.abs(Gp)>tol)
    return all(int(a)^int(c)==64 for a,c in nz) and (len(nz)==0 or np.abs(Gp[nz[:,0],nz[:,1]].imag).max()<tol)
def allowed_patterns(final_codes,Ru):
    """per comp: list of allowed sign vectors (0/1 per state, first state fixed 0)"""
    out=[]
    for c in comps:
        cols=Ru[:,final_codes[c]]
        hc=H[np.ix_(c,c)]
        al=[]
        for e in itertools.product([0,1],repeat=len(c)-1):
            e=(0,)+e; E=np.diag([(-1)**x for x in e])
            Gp=cols@E@hc@E@cols.conj().T
            if is_pivot(Gp): al.append(e)
        out.append(al)
    return out
def affine(al):
    if not al: return None
    base=np.array(al[0]); diffs=set(tuple((np.array(a)^base)) for a in al)
    # span closure check
    vecs=[np.array(d) for d in diffs if any(d)]
    # basis by GF2 elimination
    basis=[]
    for v in vecs:
        w=v.copy()
        for b in basis:
            if w[np.argmax(b)] : w^=b
        if w.any(): basis.append(w)
    # reduce basis to echelon properly
    span=set()
    for coef in itertools.product([0,1],repeat=len(basis)):
        w=np.zeros_like(base)
        for c_,b in zip(coef,basis):
            if c_: w^=b
        span.add(tuple(w))
    if span!=diffs: return 'nonaffine'
    return base,basis
def solve_frame(ops,tail,even=True,want_k=False):
    pos,ph=D.trace(ops,S)
    fin=pos[-1]
    Ru=unitary(tail)
    al=allowed_patterns(fin,Ru)
    names=[(p,w) for p in range(len(pos)) for w in range(7)]
    Ac=np.array([(2 if even else 1)*bit(pos[p],w) for p,w in names]).T
    rows=[];rhs=[];extra=[]
    affs=[]
    for ci,c in enumerate(comps):
        a=affine(al[ci])
        if a is None or a=='nonaffine': return None, ('comp',ci,len(al[ci]))
        affs.append(a)
    nfree=sum(len(a[1]) for a in affs)
    fi=0
    for ci,c in enumerate(comps):
        base,basis=affs[ci]
        s0=c[0]
        for j,s in enumerate(c[1:],1):
            fv=[0]*nfree
            for bi,b in enumerate(basis): fv[fi+bi]=4*int(b[j])
            rows.append(list(Ac[s]-Ac[s0])+fv); rhs.append(4*int(base[j])-(ph[s]-ph[s0]))
        fi+=len(basis)
    A=np.array(rows)%8; r=np.array(rhs)%8
    k=D.solve_mod8(A,r)
    if k is None: return None,'nosolve'
    mult=2 if even else 1
    phases={nm:int(mult*v)%8 for nm,v in zip(names,k[:len(names)]) if (mult*v)%8}
    return phases,None

def gf2_kernel(C):
    """C: n x m over GF2; return basis of {v in GF2^n : v C = 0}"""
    M=(C.T%2).astype(np.int64).copy(); n=M.shape[1]; piv=[]; row=0
    for col in range(n):
        pr=[i for i in range(row,M.shape[0]) if M[i,col]]
        if not pr: continue
        M[[row,pr[0]]]=M[[pr[0],row]]
        for i in range(M.shape[0]):
            if i!=row and M[i,col]: M[i]^=M[row]
        piv.append(col); row+=1
    basis=[]
    for f in [c for c in range(n) if c not in piv]:
        v=np.zeros(n,dtype=np.int64); v[f]=1
        for i,pc in enumerate(piv):
            if M[i,f]: v[pc]=1
        basis.append(v)
    return basis
def solve_frame_all(ops,tail,even=True,limit=256):
    """yield phase dicts for every feasible choice of the free sign variables"""
    pos,ph=D.trace(ops,S)
    fin=pos[-1]
    Ru=unitary(tail)
    al=allowed_patterns(fin,Ru)
    names=[(p,w) for p in range(len(pos)) for w in range(7)]
    Ac=np.array([(2 if even else 1)*bit(pos[p],w) for p,w in names]).T
    affs=[]
    for ci,c in enumerate(comps):
        a=affine(al[ci])
        if a is None or a=='nonaffine': return []
        affs.append(a)
    nfree=sum(len(a[1]) for a in affs)
    rows=[];rhs=[];F=[]
    fi=0
    for ci,c in enumerate(comps):
        base,basis=affs[ci]; s0=c[0]
        for j,s in enumerate(c[1:],1):
            fv=[0]*nfree
            for bi,b in enumerate(basis): fv[fi+bi]=4*int(b[j])
            rows.append(list(Ac[s]-Ac[s0])); F.append(fv); rhs.append(4*int(base[j])-(ph[s]-ph[s0]))
        fi+=len(basis)
    A=np.array(rows)%8; F=np.array(F)%8; r=np.array(rhs)%8
    k=D.solve_mod8(np.concatenate([A,F],axis=1),r)
    if k is None: return []
    f0=k[len(names):]%2
    U,d=smith_left(A)
    mods=[8 if x%8==0 else 2**v2(x) for x in d]
    cls=[]
    for i in range(nfree):
        y=(U@F[:,i])%8
        cls.append([1 if (mods[j]==8 and y[j]%8) else 0 for j in range(len(y))])
    kb=gf2_kernel(np.array(cls)) if nfree else []
    out=[]
    mult=2 if even else 1
    for coef in itertools.product([0,1],repeat=len(kb)):
        f=f0.copy()
        for c_,b in zip(coef,kb):
            if c_: f=(f+b)%2
        kk=D.solve_mod8(A,(r-F@f)%8)
        if kk is None: continue
        out.append(({nm:int(mult*v)%8 for nm,v in zip(names,kk) if (mult*v)%8},tuple(int(x) for x in f)))
        if len(out)>=limit: break
    return out
