from ev import *
ctx=ctx_of('2x2-hop1')
base=[('cx',0,1),('cx',0,2)]
for name,g in [('Gtoff',[('cx',4,3),('ch',3,4),('x',2),('ccx',2,1,3),('x',2)]),
               ('Gtoff11',[('cx',4,3),('z',4),('ch',3,4),('x',2),('ccx',2,1,3),('x',2)]),]:
    r=evaluate(ctx,base+g,1)
    print(name, r[:3] if r else None, r[3] if r else None, r[4] if r else None, r[5] if r else None)
