import numpy as np, math, cmath
D='/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r03-twelve-F2/'
def load(k='etai'):
    z=np.load(D+'ctx_%s.npz'%k); return z['states'], z['h'], complex(z['eta'])
S8=np.exp(1j*np.pi/4)
def apply(psi, op, n):
    """psi: array shape (2**n, m). op tuple."""
    k=op[0]
    psi=psi.reshape([2]*n+[-1])
    def ax(q): return n-1-q
    def one(U,q):
        nonlocal psi
        psi=np.moveaxis(np.tensordot(U,psi,axes=([1],[ax(q)])),0,ax(q))
    if k in('x','z','h','s','sdg','t','tdg','rz','p'):
        U={'x':np.array([[0,1],[1,0]]),'z':np.diag([1,-1]),'h':np.array([[1,1],[1,-1]])/math.sqrt(2),
           's':np.diag([1,1j]),'sdg':np.diag([1,-1j]),'t':np.diag([1,S8]),'tdg':np.diag([1,S8.conjugate()])}
        if k=='rz': U=np.diag([cmath.exp(-0.5j*op[1]),cmath.exp(0.5j*op[1])]); q=op[2]
        elif k=='p': U=np.diag([1,cmath.exp(1j*op[1])]); q=op[2]
        else: U=U[k]; q=op[1]
        one(np.asarray(U,dtype=complex),q)
    else:
        idx=lambda d: tuple(d.get(ax(q),slice(None)) if False else None for q in [])
        def sl(cond):
            s=[slice(None)]*(n+1)
            for q,v in cond.items(): s[ax(q)]=v
            return tuple(s)
        if k=='cx':
            c,t=op[1],op[2]; a=psi[sl({c:1,t:0})].copy(); psi[sl({c:1,t:0})]=psi[sl({c:1,t:1})]; psi[sl({c:1,t:1})]=a
        elif k=='cz':
            c,t=op[1],op[2]; psi[sl({c:1,t:1})]*=-1
        elif k=='ch':
            c,t=op[1],op[2]; a=psi[sl({c:1,t:0})].copy(); b=psi[sl({c:1,t:1})].copy()
            psi[sl({c:1,t:0})]=(a+b)/math.sqrt(2); psi[sl({c:1,t:1})]=(a-b)/math.sqrt(2)
        elif k=='ccx':
            c1,c2,t=op[1:]; a=psi[sl({c1:1,c2:1,t:0})].copy(); psi[sl({c1:1,c2:1,t:0})]=psi[sl({c1:1,c2:1,t:1})]; psi[sl({c1:1,c2:1,t:1})]=a
        elif k=='ccz':
            c1,c2,t=op[1:]; psi[sl({c1:1,c2:1,t:1})]*=-1
        elif k=='rccx':
            # qiskit RCCX = h t cx(c2) tdg cx(c1) t cx(c2) tdg h on target
            for o in [('h',op[3]),('t',op[3]),('cx',op[2],op[3]),('tdg',op[3]),('cx',op[1],op[3]),('t',op[3]),('cx',op[2],op[3]),('tdg',op[3]),('h',op[3])]:
                psi=apply(psi.reshape(2**n,-1),o,n).reshape([2]*n+[-1])
        elif k=='cp':
            l,c,t=op[1:]; psi[sl({c:1,t:1})]*=cmath.exp(1j*l)
        else: raise ValueError(k)
    return psi.reshape(2**n,-1)
def run(ops,n,states):
    psi=np.zeros((2**n,len(states)),complex)
    for i,s in enumerate(states): psi[s,i]=1
    for o in ops: psi=apply(psi,o,n)
    return psi
def err(ops,n,states,h,theta):
    from scipy.linalg import expm
    psi=run(ops,n,states)
    U=psi[states,:]
    T=expm(-1j*theta*h)
    leak=np.linalg.norm(psi)**2-np.linalg.norm(U)**2
    # global phase
    ph=np.vdot(T.flatten(),U.flatten()); ph/=abs(ph)
    return np.linalg.norm(U-ph*T,2), leak
def cxcount(ops):
    c={'cx':1,'cz':1,'ch':1,'rccx':3,'ccx':6,'ccz':6,'cp':2,'swap':3}
    return sum(c.get(o[0],0) for o in ops)
