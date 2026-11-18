from ev import *
src=open("c5c.py").read().split("act=[")[0]; src=src.replace("key=sys.argv[1]","key='2x3-hop5'"); exec(src)
F=pre+bell+[('cz',L,vx)]+mar+[('ch',vy,vx)]
res=align(d,F,nq,pivots=[L]); print(res[0],res[1]['nrot'])
for t in res[1]['terms']: print(sorted(t[0]),round(t[1],4))
w=dtable(d,F,nq,L)
others=[1,o1,o2,b,g,vx,vy]
print('wires: between o1 p M g vx vy')
for z in sorted(w, key=lambda z:[(z>>q)&1 for q in others]):
    v=w[z]; print([(z>>q)&1 for q in others], np.round(v,3))
