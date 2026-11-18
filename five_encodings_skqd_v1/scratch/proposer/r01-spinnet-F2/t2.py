from tool import *
import sys
ctx=ctx_of(sys.argv[1] if len(sys.argv)>1 else '2x2-hop1')
gates=[('cx',0,1),('cx',0,2),('cx',4,3),('ch',3,4),('x',2),('ccx',2,1,3),('x',2)]
r,d,free=fitD(ctx,gates,1)
print('resid',r)
for k,v in d.items(): print(format(k,'05b'),np.round(v,4),'FREE' if k in free else '')
