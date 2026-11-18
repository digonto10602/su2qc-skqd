import numpy as np, itertools, collections
S=np.load('scratch/proposer/r02-twelve-F1/S.npy'); H=np.load('scratch/proposer/r02-twelve-F1/H.npy')
b=lambda s,w:(s>>w)&1
def coords(s):
    x0,x1,y0,y1,mp,m,j=[b(s,w) for w in range(7)]
    t=(x0^x1^j, y0^y1^j, x0^y0^mp^m)
    r=(x0,y0,m)
    return t,r,j
blk=collections.defaultdict(list)
for s in S: blk[coords(int(s))[0]].append(int(s))
idx={int(s):i for i,s in enumerate(S)}
for t in sorted(blk):
    print('tau',t,'n',len(blk[t]))
    occ=collections.defaultdict(list)
    for s in blk[t]:
        _,r,j=coords(s); occ[(r,j)].append(s)
    print('  occupied (r,j):',sorted(occ))
    for s in blk[t]:
        _,r,j=coords(s)
        if j==0:
            nb=[(coords(int(S[k]))[1],int(np.sign(H[idx[s],k].real))) for k in range(80) if abs(H[idx[s],k])>1e-12]
            if nb: print('  center r',r,'->',nb)
