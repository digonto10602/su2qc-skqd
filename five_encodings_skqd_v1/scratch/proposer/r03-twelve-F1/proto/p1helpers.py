from lib import *
S=np.load('../S.npy'); H=np.load('../H.npy')
comps,cent=components(H)
def tail(c): return 4*(1-bit(c,1))*bit(c,3)*bit(c,4)+4*bit(c,6)*bit(c,0)
PH={2:['s'],4:['z'],6:['sdg'],1:['t'],3:['s','t'],5:['z','t'],7:['tdg']}
def frame_gates(ops,k,names):
    kp={}
    for (p,w),v in zip(names,k):
        if v%8: kp.setdefault(p,[]).append((w,v%8))
    g=[]
    for p in range(len(ops)+1):
        for w,v in kp.get(p,[]): g+= [(n,w) for n in PH[v]]
        if p==len(ops): break
        op=ops[p]
        if op[0]=='cx': g.append(op)
        else:
            _,c1,p1,c2,p2,t,kd=op
            pre=[('x',q) for q,pp in ((c1,p1),(c2,p2)) if not pp]
            if kd=='ccx': mid=[('ccx',c1,c2,t)]
            elif kd=='rccx': mid=[('rccx',c1,c2,t)]
            else: mid=[('h',t),('tdg',t),('cx',c2,t),('t',t),('cx',c1,t),('tdg',t),('cx',c2,t),('t',t),('h',t)]
            g+=pre+mid+pre
    g+=[('x',1),('x',3),('rccx',1,3,AN),('x',1),('x',3),('ch',6,4),('ch',AN,0)]
    return g
INV={'t':'tdg','tdg':'t','s':'sdg','sdg':'s'}
def emit(qc,gates,amap,inverse=False):
    seq=reversed(gates) if inverse else gates
    for g in seq:
        n=g[0]
        if inverse: n=INV.get(n,n)
        getattr(qc,n)(*[amap.get(q,q) for q in g[1:]])
def flags(qc,an,z,y):
    qc.rccx(0,1,5); qc.x(4);qc.x(5);qc.rccx(4,5,z);qc.x(4);qc.x(5); qc.rccx(z,an,y)
def pivotG(ops,kk,names):
    g=frame_gates(ops,kk,names)
    qc=QuantumCircuit(10); emit(qc,g,{AN:7}); flags(qc,7,8,9)
    V=Operator(qc).data[:,S]
    return V@H@V.conj().T, V
def mux_target(G,V,wires=(8,9,0,1,2)):
    nz=np.argwhere(np.abs(G)>1e-9)
    if any(a^c!=64 for a,c in nz) or (len(nz) and max(abs(G[a,c].imag) for a,c in nz)>1e-9): return None,False
    occ=np.nonzero(np.abs(V).sum(axis=1)>1e-9)[0]
    tgt={}
    for a in occ:
        s=a&~64; pat=sum(((s>>w)&1)<<i for i,w in enumerate(wires))
        val=G[s,s|64].real
        if pat in tgt and abs(tgt[pat]-val)>1e-9: return None,False
        tgt[pat]=val
    return tgt,True
def gray_order(nodes):
    rest=[m for m in nodes if m]; path=[0]; left=set(rest)
    while left:
        cur=path[-1]; nxt=min(left,key=lambda m:(bin(m^cur).count('1'),m)); path.append(nxt); left.remove(nxt)
    path.append(0)
    def cost(p): return sum(bin(p[i]^p[i+1]).count('1') for i in range(len(p)-1))
    imp=True
    while imp:
        imp=False
        for i in range(1,len(path)-2):
            for j in range(i+1,len(path)-1):
                q=path[:i]+path[i:j+1][::-1]+path[j+1:]
                if cost(q)<cost(path): path=q; imp=True
    return path
def tour_cost(nodes):
    p=gray_order(nodes); return sum(bin(p[i]^p[i+1]).count('1') for i in range(len(p)-1))
