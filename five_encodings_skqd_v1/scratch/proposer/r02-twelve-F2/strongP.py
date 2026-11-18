import itertools
# local bits: w=0, mp=1, m=2, qj=3 ; slot int = w + 2mp + 4m + 8qj
def s(w,mp,m,q): return w|(mp<<1)|(m<<2)|(q<<3)
Cp=s(0,0,0,0); Cm=s(1,0,0,0); B=s(0,0,1,1)
others=[Cm,s(0,0,0,1),s(0,1,0,1),s(0,1,1,1)]+[s(1,a,b,1) for a in (0,1) for b in (0,1)]
pts=[Cp,B]+others
def ap(g,x):
    k=g[0]
    if k=="x": return x^(1<<g[1])
    if k=="cx": return x^(1<<g[2]) if (x>>g[1])&1 else x
    if k in ("ccx","rccx"): return x^(1<<g[3]) if (x>>g[1])&1 and (x>>g[2])&1 else x
def check(P):
    imgs=[]
    for x in P: imgs.append(x)
    cp,b=imgs[0],imgs[1]; d=cp^b
    if bin(d).count("1")!=1: return None
    p=d.bit_length()-1
    res=[]
    rest=imgs[2:]
    ctrl=[w for w in range(4) if w!=p]
    for k in (1,2):
        for cs in itertools.combinations(ctrl,k):
            # region: bits cs equal to those of cp
            def inreg(x): return all(((x>>c)&1)==((cp>>c)&1) for c in cs)
            if any(inreg(x) for x in rest): continue
            res.append((k,p,cs))
    return res
gates=[("cx",a,b) for a in range(4) for b in range(4) if a!=b]+[("rccx",a,b,t) for t in range(4) for a in range(4) for b in range(4) if len({a,b,t})==3]
xg=[("x",a) for a in range(4)]
cost={"cx":1,"rccx":3,"x":0}
best={}
from collections import deque
# BFS over cost with X gates allowed before each gate (polarity); state = tuple of images
start=tuple(pts)
frontier={start:(0,[])}
allst={start:(0,[])}
results=[]
r=check(start)
if r: results.append((0,[],r))
for c in range(1,8):
    new={}
    for st,(cc,path) in list(allst.items()):
        for g in gates:
            gc=cost[g[0]]
            if cc+gc!=c: continue
            for xs in [()]+[(xx,) for xx in xg]:
                ns=st
                for xx in xs: ns=tuple(ap(xx,x) for x in ns)
                ns=tuple(ap(g,x) for x in ns)
                if ns in allst or ns in new: continue
                new[ns]=(c,path+list(xs)+[g])
    allst.update(new)
    for st,(cc,path) in new.items():
        # allow free final X
        r=check(st)
        if r: results.append((cc,path,r))
    print("cost",c,"states",len(allst),"hits",[ (x[0],min(k for k,_,_ in x[2])) for x in results][:5],flush=True)
    if any(min(k for k,_,_ in x[2])==1 and x[0]<=4 for x in results): break
for x in sorted(results,key=lambda t:(t[0]+ (4 if min(k for k,_,_ in t[2])==1 else 8)/2)):
    print(x); 
