from full1 import *
from phase import expand
import itertools
SFl=SF
def build2(th, rv, sfix, sopen, sz, sbasis=(('sdg',M),('h',M)), ssgn=-1):
    out,A,a,b,ops,tr=FIXED
    core=emit_path(M,[X0,'T',QJ],walsh([X0,'T',QJ],lambda c: ssgn*2*th if c==(1,1,0) else 0.0),
                   [i^(i>>1) for i in range(8)], open_end=sopen)
    j=0; c2=[]
    for o in core:
        if o[0]=='cx' and o[1]=='T':
            kd,sw=rv[j]; j+=1
            cc=(A2,Y0) if sw else (Y0,A2)
            c2+=expand((kd,)+cc+(M,))
        else: c2.append(o)
    smux=list(sbasis)+c2+inv(list(sbasis))+list(sfix)
    SS=SFl+smux
    # sz: list of (index in inv(SF), wire)
    isf=inv(SFl)
    for i,w in sorted(sz,reverse=True): isf.insert(i,('z',w))
    SS=SS+isf
    ctr=[M,A2,MP,X1]
    coef=walsh(ctr,lambda c: th*(-1)**c[3] if c[:3]==(0,0,1) else 0.0)
    wm=emit_path(QJ,ctr,coef,gray_coset(1<<3,[0,1,2]))
    weak=[('ch',QJ,M),('h',QJ)]+wm+[('h',QJ),('ch',QJ,M)]
    return list(out)+SS+weak+inv(out)
fixes=[()]+[(('cz',a_,b_),) for a_,b_ in itertools.combinations([X0,Y0,MP,M,QJ,A2],2)]
RV=list(itertools.product(itertools.product(['rccx','rccxc'],[0,1]),repeat=2))
nsf=len(inv(SFl))+1
szs=[()]+[((i,w),) for i in range(nsf) for w in [X0,MP,M,QJ,Y0,A2]]
found=[]
for sopen in [False,True]:
  for rv in RV:
    for sfix in fixes:
      for sz in (szs if sopen else [()]):
        for ssgn,sb in [(-1,(('sdg',M),('h',M))),(1,(('s',M),('h',M)))]:
          f=lambda th: build2(th,rv,sfix,sopen,sz,sb,ssgn)
          e=check(f,keys=('etap1',),thetas=(0.37,),verbose=False)
          if e<1e-9:
              found.append((sopen,rv,sfix,sz,ssgn)); print(sopen,rv,sfix,sz,ssgn,cxcount(f(.3)))
print(len(found))
