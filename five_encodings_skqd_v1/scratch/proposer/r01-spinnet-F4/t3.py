from pipe import *
import sys
def clebsch_angle(d, side):
    # find r vector on L=1 side for vertex 'side' in class k=2: use SVD of A blocks; return angle phi s.t. Ry(phi) maps r->|0>
    r=d['roles']; n=d['n']; L=r['link']; v=r[side]['vertex']; o=[w for w in r[side]['links'] if w!=L]
    st=[int(s) for s in d['states']]; h=d['h']
    vecs=[]
    for i,s in enumerate(st):
        for j,t in enumerate(st):
            if abs(h[i,j])>1e-9 and (s>>L&1)==1 and all(s>>w&1 for w in o):
                # s is L=1 state in k=2 class; collect amplitude by v bit
                vecs.append((s & ~(1<<v), t, s>>v&1, h[i,j]))
    # group by (s without v bit, t): amplitude over v
    g={}
    for base,t,b,a in vecs: g.setdefault((base,t),[0,0]); g[(base,t)][b]=a
    angs=set()
    for k,(a0,a1) in g.items():
        # vector (a0,a1) up to phase
        ph=a0 if abs(a0)>1e-9 else a1; ph=ph/abs(ph)
        x0,x1=(a0/ph).real,(a1/ph).real
        angs.add(round(-2*np.arctan2(x1,x0),9))
    return angs
key=sys.argv[1]
d=D[key]
for side in ('x','y'):
    o=[w for w in d['roles'][side]['links'] if w!=d['roles']['link']]
    if len(o)==2: print(side, clebsch_angle(d,side))
