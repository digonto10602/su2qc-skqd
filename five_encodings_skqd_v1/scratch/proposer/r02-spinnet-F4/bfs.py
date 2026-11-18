import numpy as np, pickle, itertools, sys, time
D=pickle.load(open("cases.pkl","rb"))
key=sys.argv[1] if len(sys.argv)>1 else '2x2-hop1'
maxc=int(sys.argv[2]) if len(sys.argv)>2 else 4
d=D[key]; h=np.asarray(d['h']); st=[int(s) for s in d['states']]; n=d['n']; m=len(st)
N=2**n
r=d['roles']; L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
Po0=np.zeros((N,m),complex)
for k,s in enumerate(st): Po0[s,k]=1
I2=np.eye(2); X=np.array([[0,1],[1,0]]); H=np.array([[1,1],[1,-1]])/np.sqrt(2); Z=np.diag([1,-1])
def op1(U,q):
    M=np.array([[1.0]])
    for w in reversed(range(n)):
        M=np.kron(M, U if w==q else I2)
    return M
def ctrl(U,c,t,pol=1):
    P1=np.diag([0,1]) if pol else np.diag([1,0]); P0=np.eye(2)-P1
    A=np.array([[1.0]]);B=np.array([[1.0]])
    for w in reversed(range(n)):
        A=np.kron(A, P0 if w==c else I2)
        B=np.kron(B, P1 if w==c else (U if w==t else I2))
    return A+B
def marg(c1,c2,t,p1,p2,orient):
    # Margolus: CCX up to -1 on one pattern; build from definition with literal controls
    def ry(a):
        c,s=np.cos(a/2),np.sin(a/2); return np.array([[c,-s],[s,c]])
    a_,b_=(c1,c2) if orient==0 else (c2,c1)
    seq=[op1(ry(np.pi/4),t),ctrl(X,b_,t),op1(ry(np.pi/4),t),ctrl(X,a_,t),op1(ry(-np.pi/4),t),ctrl(X,b_,t),op1(ry(-np.pi/4),t)]
    U=np.eye(N)
    for g in seq: U=g@U
    Xs=np.eye(N)
    if not p1: Xs=op1(X,c1)@Xs
    if not p2: Xs=op1(X,c2)@Xs
    return Xs@U@Xs
wires=list(range(n))
gates=[]
fixed=[w for w in wires]
for c in wires:
    for t in wires:
        if c==t: continue
        gates.append((('cx',c,t),1,ctrl(X,c,t)))
        gates.append((('ch',c,t),1,ctrl(H,c,t)))
        gates.append((('chn',c,t),1,ctrl(H,c,t,0)))
        if c<t: gates.append((('cz',c,t),1,ctrl(Z,c,t)))
if maxc>=3:
  for t in wires:
    for c1,c2 in itertools.combinations([w for w in wires if w!=t],2):
        for p1 in (0,1):
            for p2 in (0,1):
                for o in (0,1):
                    gates.append((('marg',c1,c2,t,p1,p2,o),3,marg(c1,c2,t,p1,p2,o)))
print(len(gates),'gates')
def keyof(Po):
    # normalize column phases
    idx=np.argmax(np.abs(Po)>1e-9,axis=0)
    ph=Po[idx,np.arange(m)]; ph=ph/np.abs(ph)
    Q=Po/ph
    return np.round(Q,6).tobytes()
def aligned(Po):
    PoH=Po@h
    occ=np.abs(Po)>1e-9
    best=None
    for P in wires:
        perm=np.arange(N)^(1<<P)
        A=PoH[perm]  # A[r]=PoH[r^P]
        # need A[r,k]=g(r)Po[r,k]; rows with no occ: A[r]=0
        rowocc=occ.any(1)
        if np.any(np.abs(A[~rowocc])>1e-9): continue
        ok=True; g=np.zeros(N,complex)
        rr=np.nonzero(rowocc)[0]
        k0=np.argmax(occ[rr],axis=1)
        g[rr]=A[rr,k0]/Po[rr,k0]
        if np.max(np.abs(A[rr]-g[rr,None]*Po[rr]))>1e-9: continue
        # G[(z,1),(z,0)] : for r with P=0: g(r)=G[r^P, r] ; for r with P=1: g(r) = G[r^P,r]=conj(G[(z,1),(z,0)])
        bitP=(np.arange(N)>>P)&1
        w=np.where(bitP==0,g,np.conj(g))
        z=np.arange(N)&~(1<<P)
        # consistency of w between r and r^P where both occupied
        both=rowocc&rowocc[perm]
        if np.any(np.abs(w[both]-w[perm][both])>1e-9): continue
        vals=w[rowocc]; nz=vals[np.abs(vals)>1e-9]
        if len(nz)==0: continue
        ph=nz[0]/abs(nz[0])
        if np.max(np.abs((nz/ph).imag))>1e-9: continue
        return P
    return None
t0=time.time()
start=Po0
seen={keyof(start):()}
frontier={0:[(start,())]}
found=[]
for c in range(1,maxc+1):
    frontier[c]=[]
    for g,gc,U in gates:
        if c-gc<0: continue
        for Po,path in frontier[c-gc]:
            Q=U@Po
            k=keyof(Q)
            if k in seen: continue
            seen[k]=path+(g,)
            frontier[c].append((Q,path+(g,)))
            P=aligned(Q)
            if P is not None: found.append((c,path+(g,),P))
    print('cost',c,'nodes',len(frontier[c]),'found',len(found),time.time()-t0,flush=True)
    if found: break
pickle.dump(found,open(f"found_{key}_{maxc}.pkl","wb"))
for f in found[:30]: print(f)
