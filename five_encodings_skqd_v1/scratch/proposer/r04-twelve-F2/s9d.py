import sys, time
exec(open('s9.py').read().split("fixes=[()]")[0])
import itertools
def build3(th, sfix, sz, ctrl_order, sopen=True, sb=(('sdg',M),('h',M)), ssgn=-1):
    out,A,a,b,ops,tr=FIXED
    idx={X0:None}
    def fn(c):
        d=dict(zip(ctrl_order,c))
        return ssgn*2*th if (d[X0],d['T'],d[QJ])==(1,1,0) else 0.0
    core=emit_path(M,ctrl_order,walsh(ctrl_order,fn),[i^(i>>1) for i in range(8)], open_end=sopen)
    core=[('rccx',Y0,A2,M) if (o[0]=='cx' and o[1]=='T') else o for o in core]
    smux=list(sb)+core+inv(list(sb))+list(sfix)
    isf=inv(SFl)
    for i,w in sorted(sz,reverse=True): isf.insert(i,('z',w))
    SS=SFl+smux+isf
    ctr=[M,A2,MP,X1]
    coef=walsh(ctr,lambda c: th*(-1)**c[3] if c[:3]==(0,0,1) else 0.0)
    wm=emit_path(QJ,ctr,coef,gray_coset(1<<3,[0,1,2]))
    weak=[('ch',QJ,M),('h',QJ)]+wm+[('h',QJ),('ch',QJ,M)]
    return list(out)+SS+weak+inv(out)
t0=time.time()
nsf=len(inv(SFl))+1
singles=[(i,w) for i in range(nsf) for w in [X0,MP,M,QJ,Y0,A2]]
co=[QJ,'T',X0]
f=lambda th: build3(th,(('cz',2,6),),(),co,sopen=False)
print('closed',check(f,keys=('etap1',),thetas=(0.37,),verbose=False))
for sfix in [eval(sys.argv[1])]:
    for n in [0,1,2]:
        for sz in itertools.combinations(singles,n):
            f=lambda th: build3(th,sfix,sz,co)
            e=check(f,keys=('etap1',),thetas=(0.37,),verbose=False)
            if e<1e-9: print(sfix,sz,cxcount(f(.3)),flush=True)
print('time',time.time()-t0)
