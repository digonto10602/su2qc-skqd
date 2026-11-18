import numpy as np, pickle, itertools
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
D=pickle.load(open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r01-spinnet-F4/cases.pkl","rb"))
def margolus(qc,a,b,t):
    qc.ry(np.pi/4,t); qc.cx(b,t); qc.ry(np.pi/4,t); qc.cx(a,t); qc.ry(-np.pi/4,t); qc.cx(b,t); qc.ry(-np.pi/4,t)
def frame_gates(d, zfix=False):
    """returns (nq, list of ops, info). ops are callables on qc."""
    r=d['roles']; n=d['n']; L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
    xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
    anc=n; ops=[]; gx=gy=None
    if len(xo)==2: gx=anc; anc+=1; ops.append(('rccx',xo[0],xo[1],gx))
    if len(yo)==2: gy=anc; anc+=1; ops.append(('rccx',yo[0],yo[1],gy))
    return dict(n=n,nq=anc,L=L,vx=vx,vy=vy,xo=xo,yo=yo,gx=gx,gy=gy,flag_ops=ops)
def apply(qc,op,inv=False):
    nm=op[0]
    if nm=='rccx': qc.rccx(*op[1:])
    elif nm=='cx': qc.cx(*op[1:])
    elif nm=='ch': qc.ch(*op[1:])
    elif nm=='z': qc.z(op[1])
    elif nm=='x': qc.x(op[1])
    elif nm=='marg':
        sub=QuantumCircuit(qc.num_qubits); margolus(sub,*op[1:])
        qc.compose(sub.inverse() if inv else sub, inplace=True)
    elif nm=='ucry':  # (ucry, target, controls, angles dict pattern->angle) exact multiplexed Ry
        _,t,cs,ang=op
        for pat,a in ang.items():
            if abs(a)<1e-15: continue
            sub=QuantumCircuit(qc.num_qubits)
            for c,b in zip(cs,pat):
                if not b: sub.x(c)
            sub.mcry(-a if inv else a, list(cs), t)
            for c,b in zip(cs,pat):
                if not b: sub.x(c)
            qc.compose(sub,inplace=True)
    else: raise ValueError(nm)
def build_F(info, core):
    qc=QuantumCircuit(info['nq'])
    for op in info['flag_ops']+core: apply(qc,op)
    return qc
def fullH(d,nq):
    n=d['n']; st=[int(s) for s in d['states']]
    H=np.zeros((2**nq,2**nq),complex)
    for i,s in enumerate(st):
        for j,t in enumerate(st): H[s,t]=d['h'][i,j]
    return H, st
