import numpy as np, itertools
H1=np.array([[1,1],[1,-1]])/np.sqrt(2); X1=np.array([[0,1],[1,0]],complex); Z1=np.diag([1,-1]).astype(complex)
S1=np.diag([1,1j]); SDG1=np.diag([1,-1j])
def ry(a): c,s=np.cos(a/2),np.sin(a/2); return np.array([[c,-s],[s,c]],complex)
def rx(a): c,s=np.cos(a/2),np.sin(a/2); return np.array([[c,-1j*s],[-1j*s,c]],complex)
def rz(a): return np.diag([np.exp(-1j*a/2),np.exp(1j*a/2)])
ONE={'h':H1,'x':X1,'z':Z1,'s':S1,'sdg':SDG1}
def apply(state,n,g):
    """state: array shape (2**n, k). g=(name, qubits, param)"""
    name,q=g[0],g[1]
    psi=state.reshape([2]*n+[-1])  # axis i corresponds to qubit n-1-i
    ax=lambda w:n-1-w
    if name in ONE or name in('ry','rx','rz'):
        U=ONE[name] if name in ONE else {'ry':ry,'rx':rx,'rz':rz}[name](g[2])
        psi=np.moveaxis(np.tensordot(U,psi,axes=([1],[ax(q[0])])),0,ax(q[0]))
    elif name in ('cx','ch','cz','cry','crx','crz'):
        c,t=q
        U={'cx':X1,'ch':H1,'cz':Z1}.get(name)
        if U is None: U={'cry':ry,'crx':rx,'crz':rz}[name](g[2])
        idx=[slice(None)]*psi.ndim; idx[ax(c)]=1; idx=tuple(idx)
        sub=psi[idx]
        tax=ax(t)-(1 if ax(t)>ax(c) else 0)
        sub=np.moveaxis(np.tensordot(U,sub,axes=([1],[tax])),0,tax)
        psi=psi.copy(); psi[idx]=sub
    elif name in ('ccx','mcx','mcry','mcrx','mcz'):
        *cs,t=q
        if name=='ccx' or name=='mcx': U=X1
        elif name=='mcz': U=Z1
        else: U={'mcry':ry,'mcrx':rx}[name](g[2])
        idx=[slice(None)]*psi.ndim
        for c in cs: idx[ax(c)]=1
        idx=tuple(idx); sub=psi[idx]
        rem=[a for a in range(psi.ndim) if a not in [ax(c) for c in cs]]
        tax=rem.index(ax(t))
        sub=np.moveaxis(np.tensordot(U,sub,axes=([1],[tax])),0,tax)
        psi=psi.copy(); psi[idx]=sub
    elif name=='swap':
        a,b=q; psi=np.swapaxes(psi,ax(a),ax(b))
    else: raise ValueError(name)
    return psi.reshape(2**n,-1)
def run(circ,n,state):
    for g in circ: state=apply(state,n,g)
    return state
def inv(circ):
    out=[]
    for g in reversed(circ):
        nm=g[0]
        if nm=='s': out.append(('sdg',g[1]))
        elif nm=='sdg': out.append(('s',g[1]))
        elif nm in('ry','rx','rz','cry','crx','crz','mcry','mcrx'): out.append((nm,g[1],-g[2]))
        else: out.append(g)
    return out

# generic k-qubit gate from qiskit-convention matrix (little-endian: qubit list q[0] is bit0 of matrix index)
_CACHE={}
def qmat(name):
    if name in _CACHE: return _CACHE[name]
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Operator
    qc=QuantumCircuit(3)
    getattr(qc,name)(0,1,2)
    M=Operator(qc).data; _CACHE[name]=M; return M
def apply_mat(state,n,M,q):
    k=len(q); psi=state.reshape([2]*n+[-1])
    ax=[n-1-w for w in q]  # axis of qubit q[i]
    # M index bits: bit i <-> q[i]; reshape M to tensor with axes (out q[k-1..0], in q[k-1..0])
    T=M.reshape([2]*(2*k))
    # tensor axes: out bits order: k-1,...,0 ; in bits: k-1..0
    in_axes=[2*k-1-i for i in range(k)]  # in bit i
    out_axes=[k-1-i for i in range(k)]
    psi=np.tensordot(T,psi,axes=(in_axes,ax))
    # result axes: out axes (k-1..0 order as T's first k axes) then remaining psi axes
    # move out bit i (axis k-1-i) to ax[i]
    rem=[a for a in range(n+1) if a not in ax]
    perm_target=[None]*(n+1)
    for i in range(k): perm_target[ax[i]]=k-1-i
    for j,a in enumerate(rem): perm_target[a]=k+j
    psi=np.transpose(psi,perm_target)
    return psi.reshape(2**n,-1)
_old_apply=apply
def apply(state,n,g):
    if g[0] in ('rccx','rccx_dg'):
        M=qmat('rccx')
        if g[0]=='rccx_dg': M=M.conj().T
        return apply_mat(state,n,M,list(g[1]))
    return _old_apply(state,n,g)
def run(circ,n,state):
    for g in circ: state=apply(state,n,g)
    return state
_old_inv=inv
def inv(circ):
    out=[]
    for g in reversed(circ):
        if g[0]=='rccx': out.append(('rccx_dg',g[1]))
        elif g[0]=='rccx_dg': out.append(('rccx',g[1]))
        else: out.extend(_old_inv([g]))
    return out
