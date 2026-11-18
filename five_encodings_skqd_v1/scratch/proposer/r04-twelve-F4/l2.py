from tool import *
# L2': cx(x1,m) cx(y1,mp) cx(x0,x1) cx(y0,y1) fan from m: cx(m,x0) cx(m,y0) cx(m,mp); cx(qj,x1) cx(qj,y1)
L2=[('cx',X1,M),('cx',Y1,MP),('cx',X0,X1),('cx',Y0,Y1),('cx',M,X0),('cx',M,Y0),('cx',M,MP),('cx',QJ,X1),('cx',QJ,Y1)]
img=classical(L2)
comp=components(CTX)
names='x0 T1 y0 T2 m mp j'.split()
for c in comp:
    if len(c)==1: continue
    print('chain:')
    for i in c:
        (t,ph),=img[i]
        b=[(t>>w)&1 for w in range(7)]
        print('   T=%d%d j=%d (x0,y0,m,mp)=%d%d%d%d'%(b[1],b[3],b[6],b[0],b[2],b[5],b[4]), ' orig',bstr(S[i],7))
