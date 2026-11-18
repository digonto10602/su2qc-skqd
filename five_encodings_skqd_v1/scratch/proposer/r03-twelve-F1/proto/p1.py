import sys; sys.path.insert(0,'.')
from lib import *
import cmath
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
            else:
                mid=[('h',t),('tdg',t),('cx',c2,t),('t',t),('cx',c1,t),('tdg',t),('cx',c2,t),('t',t),('h',t)]
            g+=pre+mid+pre
    g+=[('x',1),('x',3),('rccx',1,3,AN),('x',1),('x',3),('ch',6,4),('ch',AN,0)]
    return g
INV={'t':'tdg','tdg':'t','s':'sdg','sdg':'s'}
def emit(qc,gates,amap,inverse=False):
    seq=reversed(gates) if inverse else gates
    for g in seq:
        n=g[0]
        if inverse: n=INV.get(n,n)
        args=[amap.get(q,q) for q in g[1:]]
        getattr(qc,n)(*args)
def flags(qc,an,z,y):
    qc.rccx(0,1,5); qc.x(4);qc.x(5);qc.rccx(4,5,z);qc.x(4);qc.x(5); qc.rccx(z,an,y)
kinds=sys.argv[1].split(','); sw=[int(x) for x in sys.argv[2]]
ops=P_ops(kinds,sw)
A,r,names=phase_system(ops,S,comps,cent,tail,even=True)
k=solve_mod8(A,r)
print('solved',k is not None)
nv=len(names); kk=(2*k[:nv])%8; signs=k[nv:]
print('phase gates',sum(1 for v in kk if v), 'signs',signs)
g=frame_gates(ops,kk,names)
qc=QuantumCircuit(10); amap={AN:7}
emit(qc,g,amap); flags(qc,7,8,9)
U=Operator(qc).data
V=U[:,S]
G=V@H@V.conj().T
nz=np.argwhere(np.abs(G)>1e-9)
bad=[(a,c) for a,c in nz if a^c!=64]
print('non-pivot couplings',len(bad), 'imag', max(abs(G[a,c].imag) for a,c in nz))
occ=np.nonzero(np.abs(V).sum(axis=1)>1e-9)[0]
wires=[8,9,0,1,2]
tgt={}
for a in occ:
    s=a&~64; pat=sum(((s>>w)&1)<<i for i,w in enumerate(wires))
    val=G[s,s|64].real
    if pat in tgt and abs(tgt[pat]-val)>1e-9: print('INCONSISTENT',pat)
    tgt[pat]=val
print('patterns',len(tgt))
W=np.array([[(-1)**bin(p&m).count('1') for m in range(32)] for p in sorted(tgt)])
c=np.linalg.lstsq(W,np.array([tgt[p] for p in sorted(tgt)]),rcond=None)[0]
print('terms',[(m,round(x,4)) for m,x in enumerate(c) if abs(x)>1e-9])
