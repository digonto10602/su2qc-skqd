import numpy as np, itertools
S=np.load('scratch/proposer/r02-twelve-F1/S.npy'); H=np.load('scratch/proposer/r02-twelve-F1/H.npy')
edges=[(int(S[i]),int(S[k])) for i in range(80) for k in range(80) if i<k and abs(H[i,k])>1e-12]
def par(x): return bin(x).count('1')&1
inv=[];piv=[]
for a in range(1,128):
    vals=set(par(a&u)^par(a&v) for u,v in edges)
    if vals=={0}: inv.append(a)
    if vals=={1}: piv.append(a)
fmt=lambda a: '+'.join(['x0','x1','y0','y1','mp','m','j'][w] for w in range(7) if a>>w&1)
print('invariants',[fmt(a) for a in inv])
print('pivots',[fmt(a) for a in piv])
