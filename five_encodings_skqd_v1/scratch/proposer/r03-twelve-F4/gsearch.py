import sys, itertools, time; sys.path.insert(0,'.')
from comps import *
import importlib.util
spec = importlib.util.spec_from_file_location('par','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F4/002-relay-tau-rccx-weakframe.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
ctx=ctxs()[1]; S=list(ctx.states)
A1,A2,A3=7,8,9
flags = [("x", 1), ("x", 2), ("rccx", 1, 2, A1), ("x", 2), ("x", 3), ("rccx", 1, 3, A2), ("x", 1), ("x", 3)]
sub = lambda ops: [tuple({"A1": A1, "A2": A2, "A3": A3}.get(x, x) if isinstance(x, str) else x for x in o) for o in ops]
WF = sub(P.WFRAME)+[('ch',6,5)]
WIRES=[0,4,5,6]  # x0 mp m qj -> local 0..3
def block_vectors(k):
    W = P.TAU+flags+P._lower(WF[:k])
    M = Sim(10,S).run(W).mat()
    hW = M@ctx.h@M.conj().T
    # block: x1=0,y0=1,y1=0,A1=0,A2=1 (A3 not computed: 0)
    idx=[]
    for l in range(16):
        b=[(l>>j)&1 for j in range(4)]
        full = sum(bb<<w for bb,w in zip(b,WIRES)) | (1<<2) | (1<<A2)
        idx.append(full)
    cols=[k2 for k2 in range(len(S)) if np.linalg.norm(M[idx,k2])>1e-9]
    B=M[idx][:,cols]
    assert np.allclose(np.linalg.norm(B,axis=0),1), 'block leak'
    hb=hW[np.ix_(idx,idx)]
    w,v=np.linalg.eigh(hb)
    ks=[j for j in range(len(w)) if abs(abs(w[j])-1)<1e-9]
    vp,vm=v[:,ks[1]],v[:,ks[0]]
    Pp=np.stack([vp,vm],1)
    # complement within span(B)
    Bq,_=np.linalg.qr(B)
    Qc=Bq - Pp@(Pp.conj().T@Bq)
    u,s,_=np.linalg.svd(Qc); Q=u[:,:8]; assert np.allclose(s[:8],1) and np.allclose(s[8:],0)
    return vp,vm,Q,hb
# 4-qubit gate matrices
I2=np.eye(2); X=np.array([[0,1],[1,0]]); Y=np.array([[0,-1j],[1j,0]]); Z=np.diag([1,-1]); Hm=(X+Z)/np.sqrt(2)
def op1(U,q):
    return np.kron(np.kron(np.eye(2**(3-q)),U),np.eye(2**q))
def ctrl(U,c,t,pol=1):
    Pc = np.diag([1-pol,pol]); Pn=np.eye(2)-Pc
    return op1(Pn,c)+op1(Pc,c)@op1(U,t)
from qiskit.circuit.library import RCCXGate
from qiskit.quantum_info import Operator
RC=Operator(RCCXGate()).data
def rccx4(c1,c2,t,p1,p2):
    M=np.zeros((16,16),complex)
    for i in range(16):
        b=[(i>>j)&1 for j in range(4)]
        a=[b[c1]^p1,b[c2]^p2,b[t]]
        li=a[0]|(a[1]<<1)|(a[2]<<2)
        for lo in range(8):
            amp=RC[lo,li]
            if abs(amp)<1e-12: continue
            nb=list(b); nb[t]=(lo>>2)&1
            # controls unchanged
            M[sum(x<<j for j,x in enumerate(nb)), i]+=amp
    return M
axes={'x':X,'y':Y,'z':Z,'h':Hm,'xy':(X+Y)/np.sqrt(2),'yz':(Y+Z)/np.sqrt(2),'xmz':(X-Z)/np.sqrt(2)}
gates=[]
for c in range(4):
    for t in range(4):
        if c==t: continue
        for pol in (0,1):
            for an,U in axes.items():
                if an=='z' and c>t: continue
                gates.append((1,('c'+an,c,t,pol),ctrl(U,c,t,pol)))
for t in range(4):
    for c1,c2 in itertools.combinations([w for w in range(4) if w!=t],2):
        for p1 in (0,1):
            for p2 in (0,1):
                gates.append((3,('rccx',c1,c2,t,p1,p2),rccx4(c1,c2,t,p1,p2)))
Hb={'Z':I2,'X':Hm,'Y':Hm@np.diag([1,-1j])}
basis_ops={}
for bs in itertools.product('ZXY',repeat=4):
    U=np.eye(16)
    for q,bn in enumerate(bs): U=op1(Hb[bn],q)@U
    basis_ops[bs]=U
def check(G,vp,vm,Q):
    res=[]
    for bs,U in basis_ops.items():
        T=U@G
        a=T@vp; b=T@vm; q=T@Q
        # b0,b1 = combos of a,b; cell condition: find pivot p, controls set C with vals
        # pair subspace span(a,b) must equal span(|s>,|s^p>) for some basis s
        sup=np.abs(a)**2+np.abs(b)**2
        nz=np.nonzero(sup>1e-9)[0]
        if len(nz)!=2: continue
        s0,s1=nz; d=s0^s1
        if d&(d-1): continue
        p=d.bit_length()-1
        if bs[p]!='Z': pass
        qs=np.abs(q)**2 @ np.ones(q.shape[1])
        others=[c for c in range(4) if c!=p]
        for r in (1,2):
            for C in itertools.combinations(others,r):
                ok=True
                for i in np.nonzero(qs>1e-9)[0]:
                    if all(((i>>c)&1)==((s0>>c)&1) for c in C): ok=False;break
                if ok: res.append((r,bs,p,C,[(s0>>c)&1 for c in C]))
    return res
if __name__=="__main__" and len(sys.argv)>1 and sys.argv[1]!="lib":
    maxc=int(sys.argv[1]); ks=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 else range(len(WF)+1)
    for k in ks:
        vp,vm,Q,hb=block_vectors(k)
        best=None; t0=time.time(); sols=[]
        def dfs(G,seq,cost):
            r=check(G,vp,vm,Q)
            if r:
                sols.append((cost,min(x[0] for x in r),seq,r[0])); return
            for gc,g,M in gates:
                if cost+gc>maxc: continue
                if seq and seq[-1]==g: continue
                dfs(M@G,seq+[g],cost+gc)
        dfs(np.eye(16),[],0)
        sols.sort(key=lambda s:(s[0]*2+(4 if s[1]==1 else 8)))
        print(k, WF[k-1] if k else None, len(sols), sols[:3], round(time.time()-t0,1), flush=True)
