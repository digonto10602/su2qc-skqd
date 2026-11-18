from base import *
import emit2
# compare depth of parent emission vs new for a case; verify exactness
def depth(gl):
    lev={}
    d=0
    for o in gl:
        ws=[o[2]] if o[0]=='rz' else list(o[1:])
        L=max(lev.get(w,0) for w in ws)+1
        for w in ws: lev[w]=L
        d=max(d,L)
    return d
for k in ['2x2-hop1','2x3-hop0','2x4-hop3']:
    c=case(k); (desc,sup),r=lib.choose(c)
    _,F,nq,terms,ph=r
    R=lib.rotation_ops(c.L,terms,ph,0.37)
    ops=lib.full_ops(F,R)
    gl=emit2.basic(ops)
    err=lib.check_exact(c,gl,nq,0.37)
    print(k,'err',err,'cx',sum(1 for o in gl if o[0] in('cx','cz','ch'))+3*sum(1 for o in gl if o[0]=='rccx'),'depth(raw)',depth(gl),len(gl))
