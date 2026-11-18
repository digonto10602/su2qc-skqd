from solve1 import *
from wmux import *
from cand import inv
from chk import check, cxcount
SF=[('h',X0),('cx',M,MP),('sdg',M),('x',M),('ch',QJ,M),('x',M),('rccx',MP,M,QJ)]
FIXED=solve_frame((0,0,0,0,0),(0,('cz',2,4)),(1,))
def build_ops(th, wz_fwd=(), wz_bwd=(), sbasis=(('sdg',M),('h',M)), ssgn=-1, sfix=(('cz',Y0,QJ),), sopen=False, sz=(),
              wopen=(False,False), wpath=None, ss_where='fwd', Aph=None):
    out,A,a,b,ops,tr=FIXED
    pre_w=out   # TAU'+FLAGS+W' with phases
    # strong sandwich
    core=emit_path(M,[X0,'T',QJ],walsh([X0,'T',QJ],lambda c: ssgn*2*th if c==(1,1,0) else 0.0),
                   [i^(i>>1) for i in range(8)], open_end=sopen)
    core=[('rccx',Y0,A2,M) if (o[0]=='cx' and o[1]=='T') else o for o in core]
    smux=list(sbasis)+core+inv(list(sbasis))+list(sfix)
    SS=SF+smux+list(sz)+inv(SF)
    # weak mux: controls (m, A2, mp, X1); fn = th*(-1)^X1 on cell m=0,A2=0,mp=1
    ctr=[M,A2,MP,X1]
    coef=walsh(ctr,lambda c: th*(-1)**c[3] if c[:3]==(0,0,1) else 0.0)
    path=wpath if wpath else gray_coset(1<<3,[0,1,2])
    wm=emit_path(QJ,ctr,coef,path,open_start=wopen[0],open_end=wopen[1])
    alpha=(A if Aph is None else Aph)
    pa=[('p',alpha*math.pi/4,QJ)] if alpha%8 else []
    weak=[('ch',QJ,M)]+pa+[('h',QJ)]+wm+[('h',QJ)]+inv(pa)+[('ch',QJ,M)]
    fwd=list(pre_w); bwd=inv(pre_w)
    # insert stray Z marks: wz_fwd = list of (index into fwd, wire): z after op index
    for i,w in sorted(wz_fwd,reverse=True): fwd.insert(i,('z',w))
    for i,w in sorted(wz_bwd,reverse=True): bwd.insert(i,('z',w))
    if ss_where=='fwd': return fwd+SS+weak+bwd
    else: return fwd+weak+SS+bwd
if __name__=='__main__':
    import math
    for ssgn in [1,-1]:
      for sb in [(('sdg',M),('h',M)),(('s',M),('h',M))]:
        for Aph in [0,4]:
          f=lambda th: build_ops(th,ssgn=ssgn,sbasis=sb,Aph=Aph)
          e=check(f,keys=('etap1',),thetas=(0.37,),verbose=False)
          print(ssgn,sb,Aph,e,cxcount(f(.3)))
