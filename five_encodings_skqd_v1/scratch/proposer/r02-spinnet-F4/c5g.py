from ev2 import *
src=open("c5c.py").read().split("act=[")[0].replace("key=sys.argv[1]","key='2x3-hop5'"); exec(src)
base=pre+bell+[('cz',L,vx)]+mar+[('ch',vy,vx)]
for extra in ([],[('cz',g,L)]):
    F=base+extra
    res=align2(d,F,nq,L,maxs=2,cand=[1,g,o1,o2,b]); print(extra, fcost(F), res[0],res[1]['nrot'], 2*fcost(F)+res[0])
