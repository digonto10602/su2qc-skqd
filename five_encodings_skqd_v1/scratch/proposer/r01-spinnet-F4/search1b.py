import numpy as np, itertools, sys, time
# wires: 0=sx 1=vx 2=sy 3=vy ; qutrit n -> (s,v): 0->(0,0) 1->(1,0) 2->(0,1)
enc={0:(0,0),1:(1,0),2:(0,1)}
def idx(nx,ny):
    sx,vx=enc[nx]; sy,vy=enc[ny]; return sx|vx<<1|sy<<2|vy<<3
states=[(a,b) for a in range(3) for b in range(3)]
codes=[idx(*s) for s in states]
X3=int(sys.argv[4]); Y3=int(sys.argv[5])
extra=[i for i in range(16) if ((X3 and (i&1) and (i>>1&1)) or (Y3 and (i>>2&1) and (i>>3&1)))]
codes=codes+extra
SIGN=float(sys.argv[1]) if len(sys.argv)>1 else 1.0  # relative sign of (2,0) vs (0,2) bright
H=np.zeros((16,16))
def add(s,t,v): H[idx(*s),idx(*t)]=v; H[idx(*t),idx(*s)]=v
add((1,0),(0,1),0.5); add((2,1),(1,2),0.37); add((1,1),(2,0),0.7*SIGN); add((1,1),(0,2),0.7)
# gate matrices on 4 qubits
I2=np.eye(2); Hd=np.array([[1,1],[1,-1]])/np.sqrt(2)
def perm_gate(f):
    M=np.zeros((16,16))
    for i in range(16): M[f(i),i]=1
    return M
def cx(c,t): return perm_gate(lambda i: i^(1<<t) if i>>c&1 else i)
def ccx(a,b,t,na,nb): return perm_gate(lambda i: i^(1<<t) if ((i>>a&1)^na) and ((i>>b&1)^nb) else i)
def single(U,q):
    M=np.zeros((16,16))
    for i in range(16):
        b=i>>q&1
        for bb in (0,1): M[i^((b^bb)<<q),i]+=U[bb,b]
    return M
def ctrl(U,c,q,nc):
    M=np.zeros((16,16))
    for i in range(16):
        if ((i>>c&1)^nc)==0: M[i,i]=1; continue
        b=i>>q&1
        for bb in (0,1): M[i^((b^bb)<<q),i]+=U[bb,b]
    return M
gates=[]
for c in range(4):
    for t in range(4):
        if c!=t: gates.append((1,f"cx{c}{t}",cx(c,t)))
for t in range(4):
    for a,b in itertools.combinations([w for w in range(4) if w!=t],2):
        for na in (0,1):
            for nb in (0,1): gates.append((3,f"ccx{'~' if na else ''}{a}{'~' if nb else ''}{b}>{t}",ccx(a,b,t,na,nb)))
rots=[(0,f"h{q}",single(Hd,q)) for q in range(4)]
for c in range(4):
    for q in range(4):
        if c!=q:
            for nc in (0,1): rots.append((1,f"ch{'~' if nc else ''}{c}>{q}",ctrl(Hd,c,q,nc)))
def aligned(F):
    Hp=F@H@F.T
    occ=np.where(np.abs(F[:,codes]).sum(1)>1e-9)[0]
    ms=set()
    for i in occ:
        for j in occ:
            if i<j and abs(Hp[i,j])>1e-9: ms.add(i^j)
    return ms
def key(F): return np.round(F[:,codes],6).tobytes()
# BFS over permutation-only sequences up to cost C1
C1=int(sys.argv[2]) if len(sys.argv)>2 else 6
level={key(np.eye(16)):(0,[],np.eye(16))}
frontier=[(0,[],np.eye(16))]
allp=dict(level)
for it in range(C1):
    nf=[]
    for cost,seq,F in frontier:
        for gc,gn,G in gates:
            if cost+gc>C1: continue
            F2=G@F; k=key(F2)
            if k in allp and allp[k][0]<=cost+gc: continue
            allp[k]=(cost+gc,seq+[gn],F2); nf.append((cost+gc,seq+[gn],F2))
    frontier=nf
    if not nf: break
print("perm configs",len(allp))
res=[]
for k,(cost,seq,F) in allp.items():
    for rc,rn,R in rots:
        F2=R@F
        ms=aligned(F2)
        if len(ms)==1:
            m=ms.pop()
            if m&(m-1)==0: res.append((cost+rc,seq+[rn],m))
res.sort()
for r in res[:30]: print(r)
print(len(res))
