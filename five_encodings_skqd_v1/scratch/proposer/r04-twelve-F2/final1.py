from solve1 import *
from wmux import *
from cand import inv
from chk import check, cxcount
from z8 import solve_mod8
SF=[('h',X0),('cx',M,MP),('sdg',M),('x',M),('ch',QJ,M),('x',M),('rccx',MP,M,QJ)]
import sys
EXTRA=eval(sys.argv[1]) if len(sys.argv)>1 else [(0,('cz',0,1)),(0,('cz',2,4))]
def solve2(sw, extras, ell=()):
    W=variant(('rccx',)*5,sw); ops=base+W
    for pos,g in sorted(extras,key=lambda e:-e[0]): ops=ops[:pos]+[g]+ops[pos:]
    tr,ph=run_classical(ops,st)
    vpp=[(t,w) for t in range(len(ops)+1) for w in range(9)]
    Fv=np.zeros((80,len(vpp)),dtype=np.int64)
    for j,(t,w) in enumerate(vpp): Fv[:,j]=2*((tr[t]>>w)&1)
    Amat=np.concatenate([(R[:30]@Fv)%8, acol[:30]],1)%8
    k=solve_mod8(Amat,(-(R[:30]@ph+const[:30]))%8)
    if k is None: return None
    phases={vpp[j]:(2*k[j])%8 for j in range(len(vpp)) if (2*k[j])%8}
    out=[]
    for t in range(len(ops)+1):
        for w in range(9): out+=[(n,w) for n in PHN.get(phases.get((t,w),0),[])]
        if t<len(ops): out.append(ops[t])
    return out,[int(x)%8 for x in k[len(vpp):]]
res=solve2((0,0,0,0,0),EXTRA)
out,(A,a,b)=res
print('A a b',A,a,b,'phase gates',[o for o in out if o[0] in PHN.get(2)+['sdg','z','t','tdg']])
# absorb weak open-end stray qj*mp in inverse frame
tr,_=run_classical(out,st); fin=tr[-1]
bit=lambda x,w:(x>>w)&1
def absorb(f,mul=4):
    vpp=[(t,w) for t in range(len(out)+1) for w in range(9)]
    Am=np.array([[mul*bit(tr[t][i],w) for (t,w) in vpp]+[1] for i in range(80)])%8
    k=solve_mod8(Am,(4*np.array(f))%8)
    return None if k is None else [(vpp[j],int(mul*k[j])%8) for j in range(len(vpp)) if (mul*k[j])%8]
zs=absorb(bit(fin,QJ)*bit(fin,MP))
print('absorb qj*mp',zs)
def build_final(th, zs=zs, sopen=False):
    core=emit_path(M,[X0,'T',QJ],walsh([X0,'T',QJ],lambda c: -2*th if c==(1,1,0) else 0.0),[i^(i>>1) for i in range(8)])
    core=[('rccx',Y0,A2,M) if (o[0]=='cx' and o[1]=='T') else o for o in core]
    SS=SF+[('sdg',M),('h',M)]+core+[('h',M),('s',M),('cz',Y0,QJ)]+inv(SF)
    ctr=[M,A2,MP]
    coef=walsh(ctr,lambda c: th if c==(0,0,1) else 0.0)
    wm=emit_path(QJ,ctr,coef,[i^(i>>1) for i in range(8)],open_end=True)
    assert wm[-1]==('cx',MP,QJ) or wm[-1][0]=='rz'
    weak=[('ch',QJ,M)]+([('p',A*math.pi/4,QJ)] if A else [])+[('h',QJ)]+wm+[('h',QJ)]+([('p',-A*math.pi/4,QJ)] if A else [])+[('ch',QJ,M)]
    # inverse frame with Z marks: mark at time t on wire w => z inserted at time t in forward timeline
    marked=[]
    zt={}
    for (t,w),v in zs: zt.setdefault(t,[]).append(w)
    for t in range(len(out)+1):
        for w in zt.get(t,[]): marked.append(('zmark',w))
        if t<len(out): marked.append(out[t])
    bwd=[('z',o[1]) if o[0]=='zmark' else o for o in inv(marked)]
    return list(out)+SS+weak+bwd
f=lambda th: build_final(th)
print('cx',cxcount(f(.3)))
print(check(f,verbose=True))
