import sys
exec(open('s2.py').read().split("t0=time.time()")[0])
part=int(sys.argv[1])
V=app(base,WB)
first=[]
for (a,b) in [(QJ,M),(QJ,MP)]:
    for pol in (0,1):
        for ph in ([],[('s',b)],[('sdg',b)],[('z',b)]):
            pre=[('x',a)] if pol else []
            first.append(ph+pre+[('ch',a,b)]+pre)
items=[(pn,mn_) for pn in pfx for mn_ in mpfx]
items=items[part::2]
t0=time.time()
for pn,mn_ in items:
    V1=app(V,pfx[pn]+mpfx[mn_])
    for f in first:
        V2=app(V1,f)
        r=check_s(V2)
        if r: print(pn,mn_,f,'alone',r); sys.stdout.flush()
        for c,g in g1:
            V3=app(V2,g)
            r=check_s(V3)
            if r: print(pn,mn_,f,c,g,r); sys.stdout.flush()
    print('done',pn,mn_,time.time()-t0); sys.stdout.flush()
