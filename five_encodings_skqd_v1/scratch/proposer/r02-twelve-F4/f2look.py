import sys, math; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from tool import *
X0, X1, Y0, Y1, MP, M, QJ = range(7); A1,A2,A3=7,8,9
n=10
tauf = [("cx", M, X0), ("cx", M, X1), ("cx", Y0, Y1), ("cx", QJ, Y1), ("cx", MP, Y0), ("cx", QJ, X0),
        ("cx", QJ, Y0), ("cx", X0, X1), ("cx", X0, Y0)]
flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
def cswap(c,a,b): return [("cx",b,a),("ccx",c,a,b),("cx",b,a)]
W = [("cx", A1, X0),
     ("cx", M, MP), ("x", X1), ("ccx", X1, MP, M), ("x", X1),
     ("cx", M, X0), ("ccx", QJ, X0, M), ("cx", M, X0),
     ("cx", X1, Y1), ("x", Y1)]+cswap(Y1, M, MP)+[("x", Y1), ("cx", X1, Y1),
     ("x", Y0), ("rccx", QJ, Y0, M), ("x", Y0)]
Dg = [("s", QJ), ("z", MP), ("cz", QJ, X0), ("cz", QJ, X1), ("cp", math.pi / 2, QJ, Y0), ("cz", MP, X1)]
gates=tauf+flags+W+Dg+[("ch",QJ,MP)]
cols=[]
for s in S:
    st=np.zeros((2,)*n,complex); st[tuple((int(s)>>(n-1-a))&1 for a in range(n))]=1
    for g in gates: st=apply(st,g,n)
    cols.append(st.reshape(-1))
V=np.array(cols).T
NM=["x0","x1","y0","y1","mp","m","qj","A1","A2","A3"]
def lab(i): return " ".join(f"{NM[w]}{(i>>w)&1}" for w in range(n))
G=V@H1@V.conj().T
ST=np.load("strong.npy")
for k in ST:
    v=V[:,k]; nz=np.nonzero(abs(v)>1e-9)[0]
    print([ (lab(i), np.round(v[i],3)) for i in nz])
print("strong-block couplings:")
nz=np.argwhere(abs(G)>1e-9)
sb=set()
for k in ST: sb|=set(np.nonzero(abs(V[:,k])>1e-9)[0])
for a,b in nz:
    if a in sb and a<b: print(lab(a),"<->",lab(b),np.round(G[a,b],3))
