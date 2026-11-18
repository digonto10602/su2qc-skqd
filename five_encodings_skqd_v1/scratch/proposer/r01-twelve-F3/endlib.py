import numpy as np, itertools
P = np.load('KLparts.npy')
D=16; n=4
Hm=np.array([[1,1],[1,-1]])/np.sqrt(2)
def getK(side):
    K = (P[0]+P[1]) if side=='L' else (P[2]+P[3]).T
    return np.where(np.abs(K)>1e-9, K, 0)
def perm_gate(f):
    G=np.zeros((D,D))
    for s in range(D): G[f(s),s]=1
    return G
def ctrlU(ctrls,t,U):
    G=np.zeros((D,D))
    for s in range(D):
        if all(((s>>c)&1)==p for c,p in ctrls):
            b=(s>>t)&1
            for o in range(2): G[(s&~(1<<t))|(o<<t), s]+=U[o,b]
        else: G[s,s]=1
    return G
X=np.array([[0,1],[1,0]])
def g(name,*a):
    if name=='cx': return ctrlU([(a[0],1)],a[1],X)
    if name=='ncx': return ctrlU([(a[0],0)],a[1],X)
    if name=='ccx': return ctrlU([(a[0],a[1]),(a[2],a[3])],a[4],X)
    if name=='ch': return ctrlU([(a[0],1)],a[1],Hm)
    if name=='cch': return ctrlU([(a[0],a[1]),(a[2],a[3])],a[4],Hm)
    if name=='h': return ctrlU([],a[0],Hm)
    if name=='x': return ctrlU([],a[0],X)
    if name=='z': return np.diag([(-1)**((s>>a[0])&1) for s in range(D)]).astype(float)
    if name=='cz': return np.diag([(-1)**(((s>>a[0])&1)&((s>>a[1])&1)) for s in range(D)]).astype(float)
    raise ValueError(name)
def frame(seq):
    F=np.eye(D)
    for it in seq: F=g(*it)@F
    return F
def vec(F, v):
    w=F@v; idx=np.nonzero(np.abs(w)>1e-9)[0]
    return ' + '.join(f"{w[i]:+.3f}|{i&1}{(i>>1)&1}{(i>>2)&1}{(i>>3)&1}>" for i in idx)
def show(side, seq, names='b0b1b2b3'):
    K=getK(side); F=frame(seq); Kp=F@K@F.T
    # chains: follow K
    e=np.eye(D)
    starts=[s for s in range(D) if np.abs(K[:,s]).sum()>1e-9 and np.abs(K[s,:]).sum()<1e-9]
    for s in starts:
        v=e[s]; out=[vec(F,v)]
        while np.abs(K@v).sum()>1e-9:
            v=K@v; nv=np.linalg.norm(v); out.append(f"[{nv:.3f}] "+vec(F,v/nv)); v=v/nv
        print('  chain:', '  ->  '.join(out))
    phys=[s for s in range(16) if not (((s>>3)&1)==0 and ((s>>2)&1)==1)]
    Pphys=np.zeros((D,D))
    for s in phys: Pphys[s,s]=1
    Uc,sc,_=np.linalg.svd(np.hstack([K,K.T])); Cb=Uc[:,sc>1e-9]
    Ps=Pphys-Cb@Cb.T
    w,V=np.linalg.eigh(Ps)
    for k in range(D):
        if w[k]>0.5: print('  singlet:', vec(F,V[:,k]))
    for s in range(16):
        if s not in phys: print('  unphys:', vec(F,e[s]))
