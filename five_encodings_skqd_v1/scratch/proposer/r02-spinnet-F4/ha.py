import numpy as np, itertools
# qubits: a=0,b=1,t=2 ; index = a + 2b + 4t
N=8
def cx(c,t):
    U=np.zeros((N,N))
    for i in range(N):
        j=i^(1<<t) if (i>>c)&1 else i
        U[j,i]=1
    return U
def one(U1,q):
    M=np.array([[1.0]])
    for w in (2,1,0):
        M=np.kron(M,U1 if w==q else np.eye(2))
    return M
H=np.array([[1,1],[1,-1]])/np.sqrt(2)
def ph(k): return np.diag([1,np.exp(1j*np.pi/4*k)])
pairs=[(0,2),(1,2),(0,1),(1,0),(2,0),(2,1)]
CX={p:cx(*p) for p in pairs}
Ht=one(H,2)
P={(q,k):one(ph(k),q) for q in range(3) for k in range(8)}
# target: on inputs t=0: |a,b,0> -> phase * |a, a^b, ab>
ins=[a+2*b for a in (0,1) for b in (0,1)]
outs=[a+2*(a^b)+4*(a&b) for a in (0,1) for b in (0,1)]
def ok(U):
    for i,o in zip(ins,outs):
        col=U[:,i]
        if abs(abs(col[o])-1)>1e-9: return False
    return True
found=0
for cxs in itertools.product(pairs,repeat=3):
    for ks in itertools.product(range(8),repeat=4):
        for hpos in [(0,4),(0,),(4,),()]:
            U=np.eye(N,dtype=complex)
            for s in range(4):
                if s in hpos and s==0: U=Ht@U
                U=P[(2,ks[s])]@U
                if s<3: U=CX[cxs[s]]@U
            if 4 in hpos: U=Ht@U
            if ok(U):
                found+=1
                if found<10: print(cxs,ks,hpos)
print('found',found)
