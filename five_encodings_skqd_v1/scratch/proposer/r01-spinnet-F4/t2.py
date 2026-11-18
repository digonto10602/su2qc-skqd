from tk import *
import sys
key=sys.argv[1] if len(sys.argv)>1 else '2x2-hop1'
cs=case(key); r=cs['roles']; print(r)
L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
n=cs['n']
g=[]
# sy into last y-link: wy := L xor parity(yo)  ; sx into L: L xor parity(xo)
g+=[('cx',L,yo[-1])]+[('cx',w,yo[-1]) for w in yo[:-1]]
g+=[('cx',w,L) for w in xo]
Hp,occ,F=transform(cs,g)
sxw=L; syw=yo[-1]
def qut(s,v): return {(0,0):0,(1,0):1,(0,1):2,(1,1):'X'}[(s,v)]
rest=[w for w in range(n) if w not in (sxw,syw,vx,vy)]
for i in occ:
    for j in occ:
        if i<j and abs(Hp[i,j])>1e-9:
            bi=lambda s,w:(s>>w)&1
            ni=(qut(bi(i,sxw),bi(i,vx)),qut(bi(i,syw),bi(i,vy))); nj=(qut(bi(j,sxw),bi(j,vx)),qut(bi(j,syw),bi(j,vy)))
            cl=tuple(bi(i,w) for w in rest)
            print('rest',rest,cl, ni,'<->',nj, np.round(Hp[i,j],4))
