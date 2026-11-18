import sys, math, importlib.util, itertools
from pfix import *
from neg import rccx_low, rc3x_low, negate
X0,X1,Y0,Y1,MP,M,QJ=range(7); A2=7
INVd={"s":"sdg","sdg":"s","t":"tdg","tdg":"t"}
def _inv(ops):
    out=[]
    for o in reversed(ops):
        k=o[0]
        if k in INVd: out.append((INVd[k],)+o[1:])
        elif k in ("rz","p"): out.append((k,-o[1])+o[2:])
        else: out.append(o)
    return out
def _mux(target, controls, fn, closing=True):
    k=len(controls); n=2**k
    phi=[fn(tuple((i>>j)&1 for j in range(k))) for i in range(n)]
    a=[sum(phi[i]*(-1)**bin(i&s).count("1") for i in range(n))/n for s in range(n)]
    ops=[("rz",a[0],target)]; cur=0
    seq=[i^(i>>1) for i in range(1,n)]+([0] if closing else [])
    for s in seq:
        j=(s^cur).bit_length()-1
        ops.append(("cx",controls[j],target)); cur=s
        if s: ops.append(("rz",a[s],target))
    return ops
TAU=[("cx",QJ,X0),("cx",X0,X1),("cx",M,X0),("cx",QJ,Y0),("cx",Y0,Y1),("cx",X0,Y0),("cx",MP,Y0)]
GSTRONG=[("h",X0),("cx",M,MP),("sdg",M),("x",M),("ch",QJ,M),("x",M),("rccx",MP,M,QJ)]
SCONJ=[("s",M),("h",M)]
def nr(c1,c2,t,n1,n2,keepz):
    s=negate(rccx_low(c1,c2,t),[c for c,n in ((c1,n1),(c2,n2)) if n],t)
    if not keepz: s=[g for g in s if g[0]!='z']
    return s
def variant(keepz, order=(1,2,0)):
    q=[(QJ,0),(X1,1),(Y0,1)]; q=[q[i] for i in order]
    rc3=negate(rc3x_low(q[0][0],q[1][0],q[2][0],X0),[w for w,n in q if n],X0)
    if not keepz: rc3=[g for g in rc3 if g[0]!='z']
    flags=nr(X1,Y1,A2,1,1,keepz)
    wf=[("s",0),("s",5),("cz",1,6),("cx",4,0),("rccx",0,6,5),("s",5),("rccx",1,5,0),("cx",2,0)]+nr(6,0,4,1,1,keepz)+rc3+nr(3,5,4,1,0,keepz)+[("cx",0,4)]
    return flags,wf
def raw(ctx, v):
    th=float(ctx.theta); phi=math.atan2(ctx.eta.imag,ctx.eta.real)
    flags,wf=v
    sfn=lambda c: 2*th if c==(1,0,1) else 0.0
    smux=[("rccx",Y0,A2,M) if g==("cx","A3",M) else g for g in _mux(M,[X0,QJ,"A3"],sfn)]
    strong=GSTRONG+[("cz",Y0,QJ)]+SCONJ+smux+_inv(SCONJ)+_inv(GSTRONG)
    wfn=lambda c: th if c==(0,0,1) else 0.0
    rot=[("h",QJ)]+_mux(QJ,[M,A2,MP],wfn,closing=False)+[("h",QJ)]
    pre=TAU+flags
    core=pre+wf+strong+[("ch",QJ,M)]+rot+_inv(wf+[("ch",QJ,M)])+_inv(pre)
    ops=[("p",-phi,X0),("p",-phi,X1)]+core+[("p",phi,X0),("p",phi,X1)]
    nL=2+len(pre)+len(wf); nR=len(ops)-nL
    return ops,nL,nR
PHASE={1:["t"],2:["s"],3:["s","t"],4:["z"],5:["z","t"],6:["sdg"],7:["tdg"]}
def cxc(ops):
    c={"cx":1,"cz":1,"ch":1,"rccx":3}
    return sum(c.get(g[0],0) for g in ops)
def withslots(ops,slots):
    ins={}
    for side,pos,w,k in slots: ins.setdefault(pos,[]).extend((g,w) for g in PHASE[k%8])
    out=[]
    for i,o in enumerate(ops): out+=ins.get(i,[]); out.append(o)
    return out+ins.get(len(ops),[])
if __name__=='__main__':
    cs=ctxs('full',0.37)+ctxs('full',-0.91)
    from qiskit import QuantumCircuit, transpile
    def depth(ops):
        qc=QuantumCircuit(8)
        for o in ops:
            k=o[0]
            if k in ('rz','p'): getattr(qc,k)(o[1],o[2])
            elif k=='rccx': qc.compose(QuantumCircuit.from_instructions([]) if False else qc,inplace=False); qc.append(__import__('qiskit').circuit.library.RCCXGate(),[o[1],o[2],o[3]])
            else: getattr(qc,k)(*o[1:])
        return transpile(qc,basis_gates=['cx','h','s','sdg','t','tdg','x','z','rz'],optimization_level=0).depth()
    for keepz in (True,False):
      for order in [(1,2,0),(2,1,0),(0,2,1),(2,0,1)]:
        v=variant(keepz,order)
        ops,nL,nR=raw(cs[0],v)
        sol=solve(lambda c: raw(c,v)[0], 8, cs, range(0,nL+1), range(nR,len(ops)+1), range(8), verbose=False)
        if sol is None: print(keepz,order,'NO'); continue
        full=withslots(ops,sol)
        print(keepz,order,'depth',depth(full),'cx',cxc(full) if 'cxc' in dir() else '', sol, flush=True)
