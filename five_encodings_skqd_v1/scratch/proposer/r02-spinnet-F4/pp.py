from recipe import *
key=sys.argv[1] if len(sys.argv)>1 else '2x3-hop5'
d=D[key]; n,L,vx,vy,xo,yo,btw=roles(d); print(key,d['roles'])
o1,o2=xo; b=yo[0]
nq=n
pre=[('cx',o1,o2),('t',L),('cx',o1,L),('tdg',L),('cx',o2,L),('tdg',L),('cx',o1,L),('t',L),('cx',o2,b)]
info=dict(L=L,M=b,vx=vx,vy=vy)
best=[]
for desc,seq in blocks(info):
    if len(desc[6])>2: continue
    F=pre+seq
    rr=align2(d,F,nq,L,maxs=2,cand=btw+xo+yo)
    if rr: best.append((2*fcost(F)+rr[0],fcost(F),rr[0],rr[1]['nrot'],desc))
best.sort(); print(len(best)); [print(x) for x in best[:5]]
