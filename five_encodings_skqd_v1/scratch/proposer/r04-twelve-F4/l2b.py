from tool import *
L2=[('cx',X1,M),('cx',Y1,MP),('cx',X0,X1),('cx',Y0,Y1),('cx',M,X0),('cx',M,Y0),('cx',M,MP),('cx',QJ,X1),('cx',QJ,Y1)]
Mf=frame(L2); hp=Mf@H@Mf.conj().T
def lab(t):
    b=[(t>>w)&1 for w in range(7)]
    return 'T=%d%d j=%d (x0,y0,m,mp)=%d%d%d%d'%(b[1],b[3],b[6],b[0],b[2],b[5],b[4])
for c in components(CTX):
    if len(c)==1: continue
    idx=[int(np.argmax(abs(Mf[:,i]))) for i in c]
    print('chain')
    for a in idx:
        for b in idx:
            if a<b and abs(hp[a,b])>1e-9: print('   ',lab(a),' -- ',lab(b), np.round(hp[a,b]*2*np.sqrt(2),3))
