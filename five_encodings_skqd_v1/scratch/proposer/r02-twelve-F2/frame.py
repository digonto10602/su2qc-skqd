"""Phase-aware classical frame simulation + sign-fix solver (weak part)."""
import numpy as np, itertools, cmath, math
from model import S, H, chains, n
X0,X1,Y0,Y1,MP,M,QJ=range(7); A1,A2,A3=7,8,9
NW=10
def apply_gate(g, x, ph):
    k=g[0]
    b=lambda w:(x>>w)&1
    if k=="x": return x^(1<<g[1]), ph
    if k=="cx": return (x^(1<<g[2]) if b(g[1]) else x), ph
    if k=="ccx": return (x^(1<<g[3]) if b(g[1]) and b(g[2]) else x), ph
    if k=="cswap":
        c,p,q=g[1:]
        if b(c) and b(p)!=b(q): x^=(1<<p)|(1<<q)
        return x,ph
    if k=="rccx":
        c1,c2,t=g[1:]
        if b(c1) and b(c2):
            ph+= (1 if b(t)==0 else 3)  # i or -i (units of pi/2)
            return x^(1<<t), ph%4
        if b(c1) and not b(c2) and b(t): ph+=2
        return x, ph%4
    if k=="z": return x, (ph+2*b(g[1]))%4
    if k=="s": return x, (ph+b(g[1]))%4
    if k=="sdg": return x, (ph+3*b(g[1]))%4
    if k=="cz": return x, (ph+2*(b(g[1])&b(g[2])))%4
    if k=="cs": return x, (ph+(b(g[1])&b(g[2])))%4
    if k=="csdg": return x, (ph+3*(b(g[1])&b(g[2])))%4
    raise ValueError(k)
def run(gates, x, ph=0):
    for g in gates: x,ph=apply_gate(g,x,ph)
    return x,ph
tauf=[("cx",M,X0),("cx",M,X1),("cx",Y0,Y1),("cx",QJ,Y1),("cx",MP,Y0),("cx",QJ,X0),("cx",QJ,Y0),("cx",X0,X1),("cx",X0,Y0)]
flags=[("x",X1),("x",Y0),("rccx",X1,Y0,A1),("x",Y0),("x",Y1),("rccx",X1,Y1,A2),("x",X1),("x",Y1)]
PRE=tauf+flags
CXCOST={"cx":1,"ccx":6,"rccx":3,"cswap":8,"cz":1,"cs":2,"csdg":2,"ch":1}
def cxcount(gates): return sum(CXCOST.get(g[0],0) for g in gates)
def analyse(W, q=QJ, f=MP, cube=((M,0),), excl=A2, verbose=False):
    """W applied after PRE. Check structure: for each weak chain center at (s|q=0) with s_f=b, leaves at s^e_q, s^e_q^e_f,
    rotation region: cube literals & excl=0 & f=b(common). Returns (ok, msg, signfix_cost, fix)"""
    pts={}
    for i in range(n): pts[i]=run(PRE+W, int(S[i]))
    bvals=set(); recs=[]
    for (ci,l1,l2,a1,a2) in chains:
        xc,pc=pts[ci]; x1,p1=pts[l1]; x2,p2=pts[l2]
        if (xc>>q)&1: return False,"center q=1",None,None
        bset={xc^(1<<q), xc^(1<<q)^(1<<f)}
        if {x1,x2}!=bset: return False,"leaves not aligned",None,None
        b=(xc>>f)&1; bvals.add(b)
        for w,val in cube:
            if (xc>>w)&1!=val: return False,"center outside cube",None,None
        if (xc>>excl)&1: return False,"chain flagged",None,None
        # leaf at f=b is xc^e_q
        if x1==xc^(1<<q): (xa,pa,aa),(xb,pb,ab)=(x1,p1,a1),(x2,p2,a2)
        else: (xa,pa,aa),(xb,pb,ab)=(x2,p2,a2),(x1,p1,a1)
        # transformed couplings phases (units pi/2): arg(a)+ph_leaf-ph_center
        ka=((0 if aa>0 else 2)+pa-pc)%4; kb=((0 if ab>0 else 2)+pb-pc)%4
        # need: coupling to leaf at f=b  -> 0 ; at f=!b -> 0 if b==0 ... kappa0=c, kappa1=(-1)^b c
        # leaf at f=b: if b==0 it's kappa0 target 0; if b==1 it's kappa1 target (-1)^1 -> 2
        ta=0 if b==0 else 2; tb=2 if b==1 else 0  # leaf at f=!b: if b==0 -> kappa1 target (+)0 ; if b==1 -> kappa0 target 0
        tb=0
        recs.append((xc,b,(ta-ka)%4,(tb-kb)%4))
    if len(bvals)!=1: return False,"bright value not common",None,None
    b0=bvals.pop()
    # isolated: not in region
    chain_idx=set()
    for c in chains: chain_idx|=set(c[:3])
    for i in range(n):
        if i in chain_idx: continue
        x,_=pts[i]
        if (x>>excl)&1: continue
        incube=all(((x>>w)&1)==val for w,val in cube)
        if not incube: continue
        if (x>>q)&1: return False,f"iso in region q=1 {i}",None,None
        if ((x>>f)&1)==b0: return False,f"iso in region q=0 {i}",None,None
    # sign fix: phase d(x) quadratic. leaf_a = xc^e_q ; leaf_b = xc^e_q^e_f
    # need d(xa)-d(xc)=Ra, d(xb)-d(xc)=Rb (mod 4)
    rest=[w for w in range(NW) if w not in (q,f)]
    best=None
    # d = aq*q + af*f + bqf*q*f + q*Lq(rest) + f*Lf(rest) (+ terms in rest only cancel)
    # d(xa)-d(xc) = aq + bqf*b + Lq(r)
    # d(xb)-d(xc) = aq + bqf*b + Lq(r) + (1-2b)*(af + bqf*(1) ... ) compute directly
    def cost_coef(c): return 0 if c==0 else (1 if c==2 else 2)
    def solveL(eqs):
        # eqs: list of (r_bits(dict over rest), const_rhs) ; find min-cost (alpha, L) with alpha + sum L_w r_w = rhs mod 4
        bestc=None
        used=[w for w in rest if len(set((r>>w)&1 for r,_ in eqs))>1]
        for coefs in itertools.product(range(4),repeat=len(used)):
            c=sum(cost_coef(x) for x in coefs)
            if bestc is not None and c>=bestc[0]: continue
            alphas={(rhs-sum(cf*((r>>w)&1) for cf,w in zip(coefs,used)))%4 for r,rhs in eqs}
            # constant-in-chain wires (not in used) contribute constant: absorbed in alpha only if all r share them
            if len(alphas)==1: bestc=(c,dict(zip(used,coefs)),alphas.pop())
        return bestc
    for bqf in range(4):
        eq1=[(xc,(Ra-bqf*b)%4) for xc,b,Ra,Rb in recs]
        s1=solveL(eq1)
        if s1 is None: continue
        # second: d(xb)-d(xa) = Rb-Ra ; xb = xa ^ e_f ; xa has q=1, f=b
        # d(xb)-d(xa) = (1-2b)*(af + bqf*1 + Lf(r))
        eq2=[(xc,((Rb-Ra)*(1 if b==0 else 3)-bqf)%4) for xc,b,Ra,Rb in recs]
        s2=solveL(eq2)
        if s2 is None: continue
        tot=s1[0]+s2[0]+cost_coef(bqf)
        if best is None or tot<best[0]: best=(tot,bqf,s1,s2)
    if best is None: return False,"no sign fix",None,None
    return True,"ok",best[0],best
