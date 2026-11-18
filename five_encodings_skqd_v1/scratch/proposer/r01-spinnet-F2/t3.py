from tool import *
import sys
ctx=ctx_of('2x2-hop1')
for name,gates in [('b->10',[('cx',0,1),('cx',0,2),('cx',4,3),('ch',3,4),('x',2),('ccx',2,1,3),('x',2)]),
                   ('b->11',[('cx',0,1),('cx',0,2),('cx',4,3),('z',4),('ch',3,4),('x',2),('ccx',2,1,3),('ccx',2,1,4),('x',2)])]:
    r,d,free=fitD(ctx,gates,1)
    print(name,'resid',r)
    # print table over (qx=b0, m=b2, vx=b3, vy=b4)
    for m in (0,1):
      for qx in (0,1):
        row=[]
        for vy in (0,1):
          for vx in (0,1):
            k=qx|(m<<2)|(vx<<3)|(vy<<4)
            row.append(f"x{vx}{vy}:"+(f"{d[k].real:+.2f}" if k in d else ' free'))
        print(' m',m,'qx',qx,' '.join(row))
