from cand import *
import itertools
SF=[('h',X0),('cx',M,MP),('sdg',M),('x',M),('ch',QJ,M),('x',M),('rccx',MP,M,QJ)]
A3=9
def mk(pos,basis,sgn,th,trick,fix=[],open_s=False,open_w=False):
    if trick:
        core=mux(M,[X0,'T',QJ], lambda c: sgn*2*th if c==(1,1,0) else 0.0, open_end=open_s)
        core=[('rccx',Y0,A2,M) if (o[0]=='cx' and o[1]=='T') else o for o in core]
        smux=basis+core+inv(basis)+fix
    else:
        smux=[('ccx',Y0,A2,A3)]+basis+mux(M,[X0,A3,QJ], lambda c: sgn*2*th if c==(1,1,0) else 0.0)+inv(basis)+[('ccx',Y0,A2,A3)]
    fwd=WFRAME[:pos]+SF+smux+inv(SF)+WFRAME[pos:]
    rot=[('h',QJ)]+mux(QJ,[M,A2,MP],lambda c: th if c==(0,0,1) else 0.0, open_end=open_w)+[('h',QJ)]
    pre=TAU+FLAGS
    return pre+fwd+[('ch',QJ,M)]+rot+[('ch',QJ,M)]+inv(WFRAME)+inv(pre)
if __name__=='__main__':
    b=[('sdg',M),('h',M)]
    print(check(lambda th: mk(len(WFRAME),b,-1,th,False),n=10,keys=('etap1',),thetas=(0.37,),verbose=False))
    fixes=[[]]+[[('cz',a,c)] for a,c in itertools.combinations([X0,Y0,MP,M,QJ,A2],2)]
    for pos in [len(WFRAME),len(WFRAME)-1]:
     for fix in fixes:
      for sgn in [1,-1]:
       for b in [[('s',M),('h',M)],[('sdg',M),('h',M)]]:
        f=lambda th: mk(pos,b,sgn,th,True,fix)
        e=check(f,n=9,keys=('etap1',),thetas=(0.37,),verbose=False)
        if e<1e-9: print(pos,fix,sgn,b,e,check(f,verbose=False),cxcount(f(.3)))
