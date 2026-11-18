from ev import *
import sys, time, itertools
key=sys.argv[1] if len(sys.argv)>1 else '2x3-hop5'
d=D[key]; r=d['roles']; n=d['n']; print(key,r)
L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
g=n; nq=n+1
o1,o2=xo; b=yo[0]
pre=[('rccx',o1,o2,g),('cx',o1,o2),('cx',o2,L),('cx',o2,b),('z',vx),('cz',g,L),('cz',1,L)]
bell=[('cx',vx,vy),('ch',vy,vx)]
act=[L,b,vx,vy]
ctl=[g,o2]
one=[]
for c in act+ctl:
    for t in act:
        if c==t: continue
        one.append([('ch',c,t)]); one.append([('x',c),('ch',c,t),('x',c)])
        one.append([('cx',c,t)])
        if c<t or c in ctl: one.append([('cz',c,t)])
three=[]
for t in act:
    for c1,c2 in itertools.combinations([w for w in act+ctl if w!=t],2):
        for p1 in (0,1):
            for p2 in (0,1):
                X=[('x',c) for c,p in ((c1,p1),(c2,p2)) if not p]
                for kind in ('marg','margr','rccx'):
                    if kind=='marg': G=[('marg',c1,c2,t)]
                    elif kind=='margr': G=[('marg',c2,c1,t)]
                    else: G=[('rccx',c1,c2,t)]
                    three.append(X+G+X)
print(len(one),len(three))
t0=time.time(); res=[]
for ti,T in enumerate(three):
    for oi in range(-1,len(one)):
        for pos in range(4 if oi>=0 else 1):
            seq=list(bell)
            blk=[T] if oi<0 else ([one[oi],T] if pos==0 else [T,one[oi]])
            if oi>=0 and pos==2: seq=[bell[0]]+one[oi]+[bell[1]]+T
            elif oi>=0 and pos==3: seq=one[oi]+bell+T
            else: seq=bell+sum(blk,[])
            F=pre+seq
            rr=align(d,F,nq,pivots=[L])
            if rr: res.append((2*fcost(F)+rr[0],fcost(F),rr[0],rr[1]['nrot'],seq))
    if ti%100==0: print(ti,time.time()-t0,len(res),flush=True)
res.sort(key=lambda x:x[:4])
for x in res[:20]: print(x)
