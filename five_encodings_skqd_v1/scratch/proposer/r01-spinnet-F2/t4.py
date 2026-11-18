from tool import *
import sys
ctx=ctx_of('2x2-hop1')
def show(gates,p=1):
    r,d,free=fitD(ctx,gates,p)
    print('resid',r)
    for m in (0,1):
      for qx in (0,1):
        row=[]
        for vy in (0,1):
          for vx in (0,1):
            k=qx|(m<<2)|(vx<<3)|(vy<<4)
            row.append(f"x{vx}{vy}:"+(f"{d[k].real:+.2f}" if k in d else ' free'))
        print(' m',m,'qx',qx,' '.join(row))
show([('cx',0,1),('cx',0,2),('cx',3,4),('ch',4,3),('cz',1,3),('cx',1,4),('ch',4,3)])
show([('cx',0,1),('cx',0,2),('cx',3,4),('ch',4,3),('cx',1,4),('ch',4,3)])
