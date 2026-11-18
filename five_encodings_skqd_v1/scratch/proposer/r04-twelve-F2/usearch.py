import numpy as np, itertools
H=np.array([[1,1],[1,-1]])/np.sqrt(2); S=np.diag([1,1j]); X=np.array([[0,1],[1,0]]); I=np.eye(2)
# generate single-qubit Clifford group (mod phase) with words
gens={'h':H,'s':S}
cl={(): I}
frontier=[()]
def key(U):
    # canonical up to phase
    idx=np.argmax(abs(U.flatten())>1e-9); ph=U.flatten()[idx]/abs(U.flatten()[idx])
    return tuple(np.round((U/ph).flatten(),6))
seen={key(I):()}
while frontier:
    nf=[]
    for w in frontier:
        U=I
        for g in w: U=gens[g]@U
        for g in gens:
            V=gens[g]@U; k=key(V)
            if k not in seen: seen[k]=w+(g,); nf.append(w+(g,))
    frontier=nf
words=list(seen.values()); print(len(words))
def mat(w):
    U=I
    for g in w: U=gens[g]@U
    return U
Ms=[mat(w) for w in words]
# qubit order: (mp, m) ; state index = 2*mp + m ; kron(Amp, Bm)
CXmp_m=np.array([[1,0,0,0],[0,1,0,0],[0,0,0,1],[0,0,1,0]])  # control mp target m
CXm_mp=np.array([[1,0,0,0],[0,0,0,1],[0,0,1,0],[0,1,0,0]])  # control m target mp
psi=np.array([1j,-1j,1,1])/2   # i|0->+|1+> over (mp,m) = i|00>-i|01>+|10>+|11> /2
e10=np.zeros(4); e10[2]=1
def cls(v):
    a=abs(v); j=np.argmax(a)
    return j if abs(a[j]-1)<1e-9 else None
res=[]
for name,C in [('cx(mp->m)',CXmp_m),('cx(m->mp)',CXm_mp)]:
    for i3,L3 in enumerate(Ms):
        for i4,L4 in enumerate(Ms):
            pre=np.kron(L3,L4)
            v1=C@(pre@psi); v0=C@(pre@e10)
            # after CX, a final local layer can fix to basis only if each is product; check product & find local
            for i1,L1 in enumerate(Ms):
                for i2,L2 in enumerate(Ms):
                    post=np.kron(L1,L2)
                    a=cls(post@v1); b=cls(post@v0)
                    if a is not None and b is not None:
                        res.append((name,words[i3],words[i4],words[i1],words[i2],format(a,'02b'),format(b,'02b')))
print(len(res))
# show a few with b == '10'
for r in res:
    if r[6]=='10': print(r); break
for r in res[:5]: print(r)
