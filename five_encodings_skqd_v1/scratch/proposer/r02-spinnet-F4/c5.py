from ev import *
import sys
key=sys.argv[1]
d=D[key]; r=d['roles']; n=d['n']; print(key,r)
L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
def M(c1,c2,t,n1,n2,o=0):
    ops=[]
    if n1: ops.append(('x',c1))
    if n2: ops.append(('x',c2))
    ops.append(('marg',c1,c2,t) if o==0 else ('marg',c2,c1,t))
    if n1: ops.append(('x',c1))
    if n2: ops.append(('x',c2))
    return ops
F=[]
# parity of x-others into last x-other (px), y-others into last y-other
px=xo[-1]; py=yo[-1]
for w in xo[:-1]: F.append(('cx',w,px))
for w in yo[:-1]: F.append(('cx',w,py))
F+= [('cx',px,L),('cx',px,py)]
F+=[('cx',vx,vy),('ch',vy,vx)]+M(L,py,vy,1,1)
res=align(d,F,n,pivots=[L])
print(fcost(F),res[0] if res else None, res[1]['nrot'] if res else None)
w=dtable(d,F,n,L)
others=[q for q in range(n) if q!=L]
print('wires',others)
for z in sorted(w, key=lambda z:[(z>>q)&1 for q in others]):
    print([(z>>q)&1 for q in others], np.round(w[z].imag if abs(w[z].real)<1e-9 else w[z].real,3))
