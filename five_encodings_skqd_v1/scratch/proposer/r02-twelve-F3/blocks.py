import pickle, numpy as np, itertools
d=pickle.load(open('data.pkl','rb'))
eta,S,H=d['eta=+1']; S=[int(s) for s in S]; H=H.real
bit=lambda s,w:(s>>w)&1
X0,X1,Y0,Y1,MP,M,J=range(7)
def coords(s):
    j,m,mp,y1=bit(s,J),bit(s,M),bit(s,MP),bit(s,Y1)
    t1=bit(s,X0)^bit(s,X1)^bit(s,Y0)^bit(s,Y1)
    t2=bit(s,J)^bit(s,X0)^bit(s,X1)
    t3=bit(s,M)^bit(s,MP)^bit(s,X0)^bit(s,Y0)
    return (t1,t2,t3),(j,m,mp,y1)
idx={s:i for i,s in enumerate(S)}
from collections import defaultdict
blk=defaultdict(list)
for s in S: blk[coords(s)[0]].append(s)
for t in sorted(blk):
    print('tau',t)
    for s in blk[t]:
        c=coords(s)[1]
        nb=[(coords(S[k])[1], int(round(H[idx[s],k]*2*np.sqrt(2)))) for k in range(80) if abs(H[idx[s],k])>1e-12]
        if c[0]==0 or nb: print('   ',c, format(s,'07b'), nb)
