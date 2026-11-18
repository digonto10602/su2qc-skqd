# F4-style strong segment inside WFRAME, A3 replaced by in-mux rccx(Y0,A2->m)
from cand import *
SF=[('h',X0),('cx',M,MP),('sdg',M),('x',M),('ch',QJ,M),('x',M),('x',QJ),('rccx',MP,M,QJ),('x',QJ)]
def mk(pos, sfvar, basis, sgn, fix, th, tail_qjneg):
    sf=list(SF)
    if not tail_qjneg: sf=SF[:6]+[('rccx',MP,M,QJ)]
    core=mux(M,[X0,'T',QJ], lambda c: sgn*2*th if c==(1,1,0) else 0.0)
    core=[('rccx',Y0,A2,M) if (o[0]=='cx' and o[1]=='T') else o for o in core]
    smux=basis+core+inv(basis)+fix
    wk=WFRAME[:pos]+sf+smux+inv(sf)+WFRAME[pos:]
    rot=[('h',QJ)]+mux(QJ,[M,A2,MP],lambda c: th if c==(0,0,1) else 0.0)+[('h',QJ)]
    pre=TAU+FLAGS
    return pre+wk+[('ch',QJ,M)]+rot+[('ch',QJ,M)]+inv(wk)+inv(pre)
fixes=[[]]+[[('cz',a,b)] for a,b in itertools.combinations([X0,Y0,MP,M,QJ,A2],2)]
bases=[[('h',M)],[('s',M),('h',M)],[('sdg',M),('h',M)]]
best=None
for pos in [len(WFRAME), len(WFRAME)-1]:
  for qn in [True,False]:
    for bi,basis in enumerate(bases):
      for sgn in [1,-1]:
        for fix in fixes:
            f=lambda th: mk(pos,None,basis,sgn,fix,th,qn)
            e=check(f,keys=('etap1',),thetas=(0.37,),verbose=False)
            if e<1e-9:
                e2=check(f,verbose=False)
                print(pos,qn,bi,sgn,fix,'err',e,e2,'cx',cxcount(f(0.3)))
