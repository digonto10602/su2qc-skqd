from ev import *
d=D['2x2-hop1']; r=d['roles']; print(r)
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
print(fcost(F), align(d,F,5))
F=[('cx',a,L),('cx',a,b),('cx',x,y),('ch',y,x)]+M(b,L,y,1,1)
print(fcost(F), align(d,F,5))
