from lib import *
st,h=hmat('etap1')
n=9
V=V_of(TAU+FLAGS+WFRAME,n,st)
G=G_of(V,h)
# print images: for each column (code) its support
names='X0 X1 Y0 Y1 mp m qj A1 A2'.split()
for i in range(80):
    nz=np.nonzero(abs(V[:,i])>1e-9)[0]
    assert len(nz)==1
rows=np.nonzero(abs(V).sum(1)>1e-9)[0]
occ={int(r):i for r in rows for i in [int(np.argmax(abs(V[r])))]}
print('A2=1 sector: (Y0 X0 mp m qj | X1 Y1 A1)')
for r in sorted(occ, key=lambda r:(r>>8&1, r>>1&1, r>>3&1, r>>2&1, r>>0&1, r>>4&1, r>>5&1, r>>6&1)):
    if r>>8&1:
        nb=[(bitsn(int(c),9), np.round(G[r,c],3)) for c in np.nonzero(abs(G[r])>1e-9)[0]]
        print('Y0=%d X0=%d mp=%d m=%d qj=%d | X1=%d Y1=%d A1=%d'%(r>>2&1,r&1,r>>4&1,r>>5&1,r>>6&1,r>>1&1,r>>3&1,r>>7&1), 'orig', bitsn(int(st[occ[r]]),7), np.round(V[r,occ[r]],3), nb)
