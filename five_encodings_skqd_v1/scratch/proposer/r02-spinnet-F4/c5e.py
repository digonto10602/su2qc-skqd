from ev import *
src=open("c5c.py").read().split("act=[")[0].replace("key=sys.argv[1]","key='2x3-hop5'"); exec(src)
base=pre+bell+[('cz',L,vx)]+mar+[('ch',vy,vx)]
for extra in ([],[('cz',1,L)],[('cz',g,L)],[('cz',1,L),('cz',g,L)]):
    F=base+extra
    res=align(d,F,nq,pivots=[L]); print(extra, fcost(F), res[0],res[1]['nrot'], 2*fcost(F)+res[0])
    if extra and len(extra)==2:
        for t in res[1]['terms']: print(sorted(t[0]),round(t[1],4))
