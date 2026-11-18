from ev import *
d=D['2x2-hop1']
L=1; a=0; b=2; x=3; y=4
def M(c1,c2,t,n1,n2):
    ops=[]
    if n1: ops.append(('x',c1))
    if n2: ops.append(('x',c2))
    ops.append(('marg',c1,c2,t))
    if n1: ops.append(('x',c1))
    if n2: ops.append(('x',c2))
    return ops
F=[('cx',a,L),('cx',a,b),('cx',x,y),('ch',y,x)]+M(L,b,y,1,1)
w=dtable(d,F,5,L)
for z in sorted(w, key=lambda z:[(z>>q)&1 for q in (a,b,x,y)]):
    print('a M x y', [(z>>q)&1 for q in (a,b,x,y)], np.round(w[z],3))
