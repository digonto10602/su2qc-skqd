import pickle, numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
D=pickle.load(open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r01-spinnet-F4/cases.pkl","rb"))
def case(key):
    d=D[key]; n=d['n']; st=[int(s) for s in d['states']]
    H=np.zeros((2**n,2**n),complex)
    for i,s in enumerate(st):
        for j,t in enumerate(st): H[s,t]=d['h'][i,j]
    return dict(n=n, st=st, H=H, roles=d['roles'], key=key)
def op(qc): return Operator(qc).data
def show(Hp, codes, n, tw, maxc=None):
    """Hp: transformed H; codes: list of basis ints (images); tw: target wires (shown) ; group by rest"""
    cw=[w for w in range(n) if w not in tw]
    grp={}
    for s in codes:
        c=tuple((s>>w)&1 for w in cw); grp.setdefault(c,[]).append(s)
    out=[]
    for c,ss in sorted(grp.items()):
        pats=sorted(sum(((s>>w)&1)<<k for k,w in enumerate(tw)) for s in ss)
        tr=[]
        for s in ss:
            for t in ss:
                v=Hp[s,t]
                if abs(v)>1e-9 and s<t:
                    ps=''.join(str((s>>w)&1) for w in tw); pt=''.join(str((t>>w)&1) for w in tw)
                    tr.append(f"{ps}<-{pt}:{v.real:+.3f}{v.imag:+.3f}j")
        out.append(f"{c} pats={pats} "+' '.join(tr))
    return '\n'.join(out)

def circ(n, gates):
    qc=QuantumCircuit(n)
    for g in gates:
        nm=g[0]; a=g[1:]
        if nm=='ry': qc.ry(a[0],a[1])
        elif nm=='cry': qc.cry(a[0],a[1],a[2])
        elif nm=='mcry': qc.mcry(a[0],list(a[1]),a[2])
        elif nm=='mcx': qc.mcx(list(a[0]),a[1])
        else: getattr(qc,nm)(*a)
    return qc
def transform(cs, gates):
    n=cs['n']; F=op(circ(n,gates)); Hp=F@cs['H']@F.conj().T
    P=np.zeros(2**n); 
    for s in cs['st']:
        v=F[:,s]; P+=np.abs(v)**2
    occ=[i for i in range(2**n) if P[i]>1e-9]
    return Hp, occ, F
def masks(cs, gates, names=None):
    Hp,occ,F=transform(cs,gates); n=cs['n']
    from collections import Counter
    cnt=Counter()
    for i in occ:
        for j in occ:
            if i<j and abs(Hp[i,j])>1e-9: cnt[i^j]+=1
    nm=names or {}
    return {'+'.join(nm.get(w,str(w)) for w in range(n) if m>>w&1):c for m,c in cnt.items()}, len(occ)
