from tk import *
cs=case('2x2-hop1'); r=cs['roles']; print(r)
L=1; vx=3; vy=4; wx=0; wy=2
nm={L:'L',vx:'vx',vy:'vy',wx:'wx',wy:'wy'}
print(masks(cs,[],nm))
g=[('cx',wx,L),('cx',wx,wy)]
print(masks(cs,g,nm))
