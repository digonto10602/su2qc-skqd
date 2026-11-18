import numpy as np, itertools, sys
sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from tool import S, H1, apply, label
D="/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4/"
W=np.load(D+"weak.npy"); ST=np.load(D+"strong.npy")
x0,x1,y0,y1,p,m,q=range(7)
TAU=[("cx",x1,x0),("cx",y1,y0),("cx",q,x0),("cx",q,y0),("cx",m,x1),("cx",p,y1),("cx",x1,y1)]
def expand(gl, rc=False):
    out=[]
    for g in gl:
        if g[0]=="tof":
            c1,v1,c2,v2,t=g[1:]
            neg=[("x",c) for c,v in ((c1,v1),(c2,v2)) if not v]
            out+=neg+[("rccx" if rc else "ccx",c1,c2,t)]+neg
        else: out.append(g)
    return out
def matrix(gates,n=7):
    N=2**n; U=np.zeros((N,N),complex)
    for i in range(N):
        st=np.zeros((2,)*n,complex); st[tuple((i>>(n-1-a))&1 for a in range(n))]=1
        for g in gates: st=apply(st,g,n)
        U[:,i]=st.reshape(-1)
    return U
# note: tool.apply uses axis n-1-w for wire w, so flat index = sum bit_w<<w  (little endian) -- check
def embed():
    E=np.zeros((128,80)); E[S,np.arange(80)]=1; return E
E=embed()
def analyse(gates, d2=None, verbose=False):
    U=matrix(gates)
    V=U@E                       # 128x80
    G=V@H1@V.conj().T
    if d2 is not None:
        Hd=matrix([("h",d2)]); G=Hd@G@Hd.conj().T; V=Hd@V
    occ=np.abs(V).sum(1)>1e-9
    bad=[]; f={}
    for a,b in np.argwhere(np.abs(G)>1e-9):
        if a^b!=64: bad.append((a,b)); continue
        if a<b:
            c=G[a,b]
            if abs(c.imag)>1e-9: bad.append(("cplx",a,b,c)); continue
            f[a]=c.real
    return bad,f,occ,V
if __name__=="__main__":
    sol=eval(sys.argv[1]); d=int(sys.argv[2]); d2=int(sys.argv[3])
    gates=TAU+expand(sol)+[("ch",q,d)]
    bad,f,occ,V=analyse(gates,d2)
    print("bad",len(bad),bad[:5])
    print("pairs",{label(a):round(v,4) for a,v in f.items()})
