import sys, math; sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F4')
from pfix import *
X0,X1,Y0,Y1,MP,M,QJ=range(7); A1,A2,A3=7,8,9
def _ry(sign,q): return [("sdg",q),("h",q),("t" if sign>0 else "tdg",q),("h",q),("s",q)]
def mux(target, controls, fn, closing=True):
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
WFRAME=[('s',0),('s',5),('cz',0,2),('cz',1,6),('cx',4,0),('rccx',0,6,5),('s',5),('rccx',1,5,0),('cx',2,0),('x',0),('x',6),('rccx',6,0,4),('x',0),('x',6),('rccx',6,A1,0),('x',3),('rccx',3,5,4),('x',3),('cx',0,4)]
FLAGS=[("x",X1),("x",Y0),("rccx",X1,Y0,A1),("x",Y0),("x",Y1),("rccx",X1,Y1,A2),("x",X1),("x",Y1)]
SFLAG=[("rccx",A2,Y0,A3)]
GSTRONG=[("h",X0),("cx",M,MP),("sdg",M),("x",M),("ch",QJ,M),("x",M),("rccx",MP,M,QJ)]
SCONJ=[("s",M),("h",M)]
def parts(th, o):
    wf=[g for g in WFRAME if not (g[0]=='cz' and o.get('nocz'))]
    sctrl=o.get('sctrl',[X0,QJ,A3])
    def sfn(c):
        d=dict(zip(sctrl,c)); return 2*th if (d[X0],d[QJ],d[A3])==(1,0,1) else 0.0
    smux=SCONJ+mux(M,sctrl,sfn,closing=not o.get('sopen'))+inv(SCONJ)
    strong=GSTRONG+smux+inv(GSTRONG)
    wctrl=o.get('wctrl',[MP,M,A2])
    def wfn(c):
        d=dict(zip(wctrl,c)); return th if (d[MP],d[M],d[A2])==(1,0,0) else 0.0
    rot=[("h",QJ)]+mux(QJ,wctrl,wfn,closing=not o.get('wopen'))+[("h",QJ)]
    pre=TAU+FLAGS+SFLAG
    return pre,wf,strong,rot
def build(ctx,o={}):
    th=float(ctx.theta)
    pre,wf,strong,rot=parts(th,o)
    phi=math.atan2(ctx.eta.imag,ctx.eta.real)
    core=pre+wf+strong+[("ch",QJ,M)]+rot+inv(wf+[("ch",QJ,M)])+inv(pre)
    return [('p',-phi,X0),('p',-phi,X1)]+core+[('p',phi,X0),('p',phi,X1)]
def layout(o={}):
    pre,wf,strong,rot=parts(0.3,o)
    nL=2+len(pre)+len(wf)   # classical prefix length (slots allowed at positions 0..nL)
    tot=2+len(pre)+len(wf)+len(strong)+1+len(rot)+1+len(wf)+len(pre)+2
    nR=tot-(2+len(pre)+len(wf))  # suffix starts at index nR
    return nL,nR,tot
def cxc(ops):
    c={'cx':1,'cz':1,'ch':1,'ccx':6,'ccz':6,'rccx':3,'cs':2,'csdg':2,'cp':2,'crx':2,'swap':3}
    return sum(c.get(g[0],0) for g in ops)
