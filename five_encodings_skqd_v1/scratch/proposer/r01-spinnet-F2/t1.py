from tool import *
ctx=ctx_of('2x2-hop1')
for gates in [ [('cx',0,1),('cx',0,2),('cx',4,3),('ch',3,4)],
               [('cx',0,1),('cx',0,2),('cx',3,4),('ch',4,3)] ]:
    r=analyse(ctx,gates)
    print(r['ok'],r['piv'],r['basis'])
    Hf=r['Hf']
    for i,j in np.argwhere(np.abs(Hf)>1e-9):
        if i<j: print(format(int(i),'05b'),format(int(j),'05b'),np.round(Hf[i,j],4))
