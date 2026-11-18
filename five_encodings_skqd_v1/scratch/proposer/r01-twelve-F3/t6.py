from sim8 import *
ctx = ctxs()['eta=+1']
core_fr = [('cx',0,3),('cx',1,2),('cch',3,1,2,0,0),('ccx',1,0,3,0,0),('cx',1,0),('cx',1,3)]
PIV=1
G,V = transformed(ctx, frames()+core_fr)
D=G.shape[0]
def lam0(s):
    b=[(s>>w)&1 for w in range(8)]; sL,f,sR,jL=b[0],b[2],b[3],b[6]
    if sL: return 0
    if f: return 0.5*(-1)**(sR+jL+1)
    if sR: return 0.5 if jL else -1.0
    return 0
occ=[int(i) for i in np.nonzero(np.abs(V).sum(1)>1e-9)[0]]
for s in occ:
    b=[(s>>w)&1 for w in range(8)]
    FL = b[5]==1 and b[6]==0; FR = b[4]==1 and b[7]==0
    if FL or FR:
        s2 = s & ~(1<<PIV)
        print('FL' if FL else '  ', 'FR' if FR else '  ', f"sL{b[0]} piv{b[1]} f{b[2]} sR{b[3]} jL{b[6]} jR{b[7]}", 'lam0', lam0(s2), 'flipped', lam0(s2^1))
