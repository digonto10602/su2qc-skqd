import numpy as np, itertools, cmath, math
from sim import apply, load
from z8 import solve_mod8, gf2_solve
NW=9
def gate_table(op):
    """classical gate: returns function (bits array Nx NW, ph array) -> updates. computes phase via simulation on the involved qubits"""
    pass
_cache={}
def local_action(kind, nq):
    key=(kind,nq)
    if key in _cache: return _cache[key]
    # simulate gate on nq qubits (args 0..nq-1)
    op=(kind,)+tuple(range(nq))
    tab={}
    for x in range(2**nq):
        psi=np.zeros((2**nq,1),complex); psi[x,0]=1
        psi=apply(psi,op,nq)
        y=int(np.argmax(abs(psi[:,0]))); a=psi[y,0]
        assert abs(abs(a)-1)<1e-9, (kind,x)
        k=int(round(cmath.phase(a)/(math.pi/4)))%8
        assert abs(a-cmath.exp(1j*math.pi/4*k))<1e-9
        tab[x]=(y,k)
    _cache[key]=tab; return tab
PH1={'s':2,'sdg':6,'z':4,'t':1,'tdg':7}
def run_classical(ops, codes):
    """codes: int array. returns list of bit-arrays at each time (len(ops)+1) and the fixed phase (Z/8) per code."""
    cur=np.array(codes,dtype=np.int64).copy(); ph=np.zeros(len(cur),dtype=np.int64)
    traj=[cur.copy()]
    for op in ops:
        k=op[0]
        if k=='x': cur=cur^(1<<op[1])
        elif k in PH1: ph=(ph+PH1[k]*((cur>>op[1])&1))%8
        elif k=='cx': cur=cur^(((cur>>op[1])&1)<<op[2])
        elif k=='cz': ph=(ph+4*((cur>>op[1])&1)*((cur>>op[2])&1))%8
        elif k=='cs': ph=(ph+2*((cur>>op[1])&1)*((cur>>op[2])&1))%8
        elif k=='csdg': ph=(ph+6*((cur>>op[1])&1)*((cur>>op[2])&1))%8
        elif k in ('rccx','ccx','rccxc'):
            tab=local_action2(k)
            q=op[1:4]
            loc=sum(((cur>>q[i])&1)<<i for i in range(3))
            ys=np.array([tab[int(l)][0] for l in loc]); ks=np.array([tab[int(l)][1] for l in loc])
            for i in range(3):
                cur=(cur & ~(1<<q[i])) | (((ys>>i)&1)<<q[i])
            ph=(ph+ks)%8
        elif k=='zmark': pass
        else: raise ValueError(op)
        traj.append(cur.copy())
    return traj, ph
def chains(h, st):
    """components with >1 element; returns list of (center, [leaves], signs) for 3-chains and the strong comp"""
    n=len(st); seen=[-1]*n; comps=[]
    for i in range(n):
        if seen[i]>=0: continue
        stack=[i]; seen[i]=len(comps); comp=[]
        while stack:
            a=stack.pop(); comp.append(a)
            for j in np.nonzero(abs(h[a])>1e-12)[0]:
                if seen[j]<0: seen[j]=len(comps); stack.append(int(j))
        comps.append(sorted(comp))
    return [c for c in comps if len(c)>1]
def expand(op):
    """rccxc(c1,c2,t): complex conjugate of qiskit RCCX, as basic gates"""
    if op[0]=='rccxc':
        c1,c2,t=op[1:]
        return [('h',t),('tdg',t),('cx',c2,t),('t',t),('cx',c1,t),('tdg',t),('cx',c2,t),('t',t),('h',t)]
    return [op]
def local_action2(kind):
    if kind!='rccxc': return local_action(kind,3)
    key=('rccxc',3)
    if key in _cache: return _cache[key]
    tab={}
    for x in range(8):
        psi=np.zeros((8,1),complex); psi[x,0]=1
        for o in expand(('rccxc',0,1,2)): psi=apply(psi,o,3)
        y=int(np.argmax(abs(psi[:,0]))); a=psi[y,0]
        k=int(round(cmath.phase(a)/(math.pi/4)))%8
        assert abs(a-cmath.exp(1j*math.pi/4*k))<1e-9
        tab[x]=(y,k)
    _cache[key]=tab; return tab
for _x in range(8):
    pass
