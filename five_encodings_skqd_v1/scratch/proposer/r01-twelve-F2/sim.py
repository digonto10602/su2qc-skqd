import numpy as np, scipy.linalg as sla
from qiskit.circuit.library import (XGate,ZGate,HGate,SGate,SdgGate,TGate,TdgGate,CXGate,CZGate,CCXGate,RCCXGate,
    CHGate,SwapGate,RZGate,PhaseGate,CRXGate,CRZGate,CPhaseGate as CPGate,CCZGate)
from qiskit.circuit.library import RCCXGate as _R
class RDG:
    def __init__(s): pass
    def to_matrix(s): return _R().to_matrix().conj().T
G={'rccxdg':RDG,'x':XGate,'z':ZGate,'h':HGate,'s':SGate,'sdg':SdgGate,'t':TGate,'tdg':TdgGate,'cx':CXGate,'cz':CZGate,'ccx':CCXGate,
   'rccx':RCCXGate,'ch':CHGate,'swap':SwapGate,'ccz':CCZGate}
GP={'rz':RZGate,'p':PhaseGate,'crx':CRXGate,'crz':CRZGate,'cp':CPGate}
CXC={'rccxdg':3,'cx':1,'cz':1,'ccx':6,'rccx':3,'ch':1,'swap':3,'ccz':6,'crx':2,'crz':2,'cp':2}
def expand(ops):
    out=[]
    for op in ops:
        if op[0]=='cswap':
            _,c,a,b=op; out+= [('cx',b,a),('ccx',c,a,b),('cx',b,a)]
        elif op[0]=='rcswapdg':
            _,c,a,b=op; out+= [('cx',b,a),('rccxdg',c,a,b),('cx',b,a)]
        elif op[0]=='rcswap':
            _,c,a,b=op; out+= [('cx',b,a),('rccx',c,a,b),('cx',b,a)]
        else: out.append(op)
    return out
def mat(op):
    if op[0] in GP: return GP[op[0]](op[1]).to_matrix(), op[2:]
    return G[op[0]]().to_matrix(), op[1:]
def apply(ops, V, n):
    # V: (2^n, k) columns; little endian
    k=V.shape[1]
    for op in expand(ops):
        U,qs=mat(op); m=len(qs)
        T=V.reshape([2]*n+[k])
        axes=[n-1-q for q in qs]  # numpy axis of qubit q (big-endian reshape)
        # qiskit matrix index: bit j of index = qubit qs[j]
        T=np.moveaxis(T,axes[::-1],list(range(m)))  # first axis = most significant = qs[m-1]
        sh=T.shape; T=(U@T.reshape(2**m,-1)).reshape(sh)
        T=np.moveaxis(T,list(range(m)),axes[::-1]); V=T.reshape(2**n,k)
    return V
def cx_count(ops): return sum(CXC.get(o[0],0) for o in expand(ops))
def check(ops, ctx, nanc, verbose=True):
    S=np.asarray(ctx.states); H=np.asarray(ctx.h); n=ctx.n_data+nanc
    V=np.zeros((2**n,len(S)),complex); V[S,np.arange(len(S))]=1
    W=apply(ops,V,n)
    Ut=sla.expm(-1j*ctx.theta*H)
    T=np.zeros_like(W); T[S,:]=Ut
    # global phase
    ov=np.vdot(T.ravel(),W.ravel()); ph=ov/abs(ov) if abs(ov)>1e-12 else 1
    D=W-ph*T
    err=np.abs(D).max()
    if verbose:
        bad=np.where(np.abs(D).max(axis=0)>1e-9)[0]
        return err,bad
    return err
