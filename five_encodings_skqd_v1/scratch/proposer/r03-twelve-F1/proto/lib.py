import numpy as np, itertools
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
AN='an'
def bit(c,w): return (c>>w)&1
def P_ops(kinds, sw):
    k=iter(kinds)
    ops=[('cx',6,0),('cx',0,1),('cx',4,5),('tof',0,1,6,1,4,next(k)),('cx',4,5),('cx',0,5),
         ('cx',4,3),('tof',4,0,6,1,2,next(k)),('cx',2,3),('cx',5,2),
         ('tof',0,1,1,0,5,next(k)),('tof',2,0,6,1,0,next(k)),('tof',3,1,4,1,0,next(k))]
    j=0
    for i,o in enumerate(ops):
        if o[0]=='tof':
            if sw[j]:
                _,c1,p1,c2,p2,t,kd=o; ops[i]=('tof',c2,p2,c1,p1,t,kd)
            j+=1
    return ops
def components(h):
    n=len(h); seen=[-1]*n; comps=[]
    for i in range(n):
        if seen[i]>=0: continue
        st=[i]; seen[i]=len(comps); comp=[]
        while st:
            a=st.pop(); comp.append(a)
            for j in np.nonzero(np.abs(h[a])>1e-12)[0]:
                if seen[j]<0: seen[j]=len(comps); st.append(j)
        comps.append(sorted(comp))
    comps=[c for c in comps if len(c)>1]
    cent=set(s for c in comps for s in c if np.sum(np.abs(h[s,c])>1e-12)==2)
    return comps,cent
def trace(ops,S):
    codes=np.array(S,dtype=np.int64); pos=[codes.copy()]; ph=np.zeros(len(codes),dtype=np.int64)
    for op in ops:
        if op[0]=='cx': codes=codes^(bit(codes,op[1])<<op[2])
        elif op[0]=='tof':
            _,c1,p1,c2,p2,t,kd=op
            a=bit(codes,c1)^(1-p1); b=bit(codes,c2)^(1-p2); tb=bit(codes,t)
            if kd=='rccx': ph=(ph+2*a*b+4*a*tb)%8
            elif kd=='rccxc': ph=(ph+6*a*b+4*a*tb)%8
            codes=codes^((a&b)<<t)
        pos.append(codes.copy())
    return pos,ph
def v2(x):
    x%=8
    if x==0: return 3
    v=0
    while x%2==0: x//=2; v+=1
    return v
def solve_mod8(A,r):
    A=np.array(A,dtype=np.int64)%8; r=np.array(r,dtype=np.int64)%8
    m,n=A.shape; M=np.concatenate([A,r[:,None]],axis=1); C=np.eye(n,dtype=np.int64); row=0
    while row<min(m,n):
        sub=M[row:,row:n]
        if not sub.any(): break
        vals=np.where(sub%8==0,3,np.where(sub%2,0,np.where(sub%4,1,2)))
        i,j=np.unravel_index(np.argmin(vals),vals.shape); i+=row; j+=row
        M[[row,i]]=M[[i,row]]; M[:,[row,j]]=M[:,[j,row]]; C[:,[row,j]]=C[:,[j,row]]
        a=int(M[row,row]); va=v2(a); ui=pow(a>>va,-1,8)
        f=((M[:,row]>>va)*ui)%8; f[row]=0
        M=(M-np.outer(f,M[row]))%8
        g=((M[row,:n]>>va)*ui)%8; g[:row+1]=0
        M[:,:n]=(M[:,:n]-np.outer(M[:,row],g))%8; C=(C-np.outer(C[:,row],g))%8
        row+=1
    y=np.zeros(n,dtype=np.int64)
    for i in range(m):
        rhs=int(M[i,n])
        if i<row:
            d=int(M[i,i]); vd=v2(d)
            if v2(rhs)<vd: return None
            y[i]=((rhs>>vd)*pow(d>>vd,-1,8))%8 if rhs else 0
        elif rhs: return None
    k=(C@y)%8
    assert ((A@k-r)%8==0).all()
    return k
def phase_system(ops,S,comps,cent,tailfun,even=True):
    pos,ph=trace(ops,S)
    ph=(ph+tailfun(pos[-1]))%8
    names=[];cols=[]
    for p,codes in enumerate(pos):
        for w in range(7):
            names.append((p,w)); cols.append(bit(codes,w)*(2 if even else 1))
    Ac=np.array(cols).T
    rows=[];rhs=[]
    for ci,comp in enumerate(comps):
        s0=comp[0]
        for s in comp[1:]:
            sv=[0]*len(comps); sv[ci]=4*((s in cent)-(s0 in cent))
            rows.append(list(Ac[s]-Ac[s0])+sv); rhs.append(-(ph[s]-ph[s0]))
    return np.array(rows)%8,np.array(rhs)%8,names
