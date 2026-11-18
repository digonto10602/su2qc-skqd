import pickle, sys, time
import numpy as np
import prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
key=sys.argv[1]
d=D[key]
c=P.Case(d['n'],d['roles'],d['states'],d['h'])
print(key,c.signature())
descs=[eval(s) for s in sys.argv[2:]]
for desc in descs:
    t0=time.time(); r=c.evaluate(desc); 
    if r is None: print(desc,'not aligned'); continue
    (cost,nrot),F,nq,terms,ph=r
    R=P.rotation_ops(c.L,terms,ph,0.37)
    ops=P.full_ops(F,R)
    print(desc,cost,nrot,'cx',P._cx_cost(ops),'err',P.check_exact(c,ops,nq,0.37),'t',round(time.time()-t0,2))
