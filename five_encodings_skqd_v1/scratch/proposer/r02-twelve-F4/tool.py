import numpy as np, math
S=np.load("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4/S.npy")
H1=np.load("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4/H1.npy")
NAMES=["x0","x1","y0","y1","p","m","q"]
def g1(M,q,n):
    return ("1",M,q)
Hm=np.array([[1,1],[1,-1]])/np.sqrt(2)
X=np.array([[0,1],[1,0]]);Z=np.diag([1,-1]);Sg=np.diag([1,1j]);Tg=np.diag([1,np.exp(1j*np.pi/4)])
def apply(state,gate,n):
    """state: array shape (2,)*n ; gate tuple"""
    k=gate[0]
    st=state
    def ctrl_apply(ctrls,t,M):
        idx=[slice(None)]*n
        for c,v in ctrls: idx[n-1-c]=v
        sub=st[tuple(idx)]
        # target axis in sub
        ax=n-1-t
        # adjust axis for removed dims
        removed=sum(1 for c,_ in ctrls if (n-1-c)<ax)
        a2=ax-removed
        sub2=np.moveaxis(np.tensordot(M,np.moveaxis(sub,a2,0),axes=(1,0)),0,a2)
        st[tuple(idx)]=sub2
    st=st.copy()
    if k=="x": ctrl_apply([],gate[1],X)
    elif k=="z": ctrl_apply([],gate[1],Z)
    elif k=="h": ctrl_apply([],gate[1],Hm)
    elif k=="s": ctrl_apply([],gate[1],Sg)
    elif k=="sdg": ctrl_apply([],gate[1],Sg.conj())
    elif k=="t": ctrl_apply([],gate[1],Tg)
    elif k=="tdg": ctrl_apply([],gate[1],Tg.conj())
    elif k=="p": ctrl_apply([],gate[2],np.diag([1,np.exp(1j*gate[1])]))
    elif k=="cx": ctrl_apply([(gate[1],1)],gate[2],X)
    elif k=="cz": ctrl_apply([(gate[1],1)],gate[2],Z)
    elif k=="ch": ctrl_apply([(gate[1],1)],gate[2],Hm)
    elif k=="cp": ctrl_apply([(gate[2],1)],gate[3],np.diag([1,np.exp(1j*gate[1])]))
    elif k=="ccx": ctrl_apply([(gate[1],1),(gate[2],1)],gate[3],X)
    elif k=="ccz": ctrl_apply([(gate[1],1),(gate[2],1)],gate[3],Z)
    elif k=="mcx": ctrl_apply(gate[1],gate[2],X)   # ctrls list of (wire,val)
    elif k=="mch": ctrl_apply(gate[1],gate[2],Hm)
    elif k=="mcz": ctrl_apply(gate[1],gate[2],Z)
    elif k=="rccx":
        # qiskit RCCX: decomposition h(t) t(t) cx(c2,t) tdg(t) cx(c1,t) t(t) cx(c2,t) tdg(t) h(t)
        c1,c2,t=gate[1],gate[2],gate[3]
        for g in [("h",t),("t",t),("cx",c2,t),("tdg",t),("cx",c1,t),("t",t),("cx",c2,t),("tdg",t),("h",t)]:
            st=apply(st,g,n)
    else: raise ValueError(k)
    return st
def run(gates,n=7):
    """returns matrix V (2^n x 80) of images of physical states"""
    cols=[]
    for s in S:
        st=np.zeros((2,)*n,complex); idx=tuple((int(s)>>(n-1-a))&1 for a in range(n)); st[idx]=1
        for g in gates: st=apply(st,g,n)
        cols.append(st.reshape(-1))
    return np.array(cols).T
def label(i,n=7):
    return " ".join(f"{NAMES[w] if w<7 else 'a'+str(w)}{(i>>w)&1}" for w in range(n))
def analyse(gates,n=7,target=6,verbose=True,H=H1):
    V=run(gates,n)
    G=V@H@V.conj().T
    bad=[];slots={}
    nz=np.argwhere(np.abs(G)>1e-9)
    for a,b in nz:
        if a==b: bad.append(("diag",a)); continue
        if a^b!=(1<<target): bad.append((label(a,n),label(b,n),G[a,b]))
    occ=np.abs(V).sum(axis=1)>1e-9
    return V,G,bad,occ
_orig_apply=apply
def ry(th): return np.array([[np.cos(th/2),-np.sin(th/2)],[np.sin(th/2),np.cos(th/2)]])
def apply(state,gate,n):
    if gate[0]=="ry":
        st=state.copy(); ax=n-1-gate[2]
        return np.moveaxis(np.tensordot(ry(gate[1]),np.moveaxis(st,ax,0),axes=(1,0)),0,ax)
    if gate[0]=="mrg":
        c1,c2,t=gate[1:]
        st=state
        for g in [("ry",np.pi/4,t),("cx",c2,t),("ry",np.pi/4,t),("cx",c1,t),("ry",-np.pi/4,t),("cx",c2,t),("ry",-np.pi/4,t)]:
            st=apply(st,g,n)
        return st
    return _orig_apply(state,gate,n)
