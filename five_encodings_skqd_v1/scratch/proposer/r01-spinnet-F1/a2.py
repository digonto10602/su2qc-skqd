from common import *
import sys
np.set_printoptions(linewidth=200, precision=4, suppress=True)
want = sys.argv[1:]
for ctx in ctxs():
    if ctx.case not in want: continue
    r=ctx.roles; L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']; n=ctx.n_data
    st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
    tg=[L,vx,vy]; ctl=[w for w in range(n) if w not in tg]
    print(ctx.case, r, 'ctl', ctl)
    groups={}
    for i,s in enumerate(st):
        c=tuple((s>>w)&1 for w in ctl); groups.setdefault(c,[]).append(i)
    for c,ids in sorted(groups.items()):
        loc=[sum(((st[i]>>w)&1)<<k for k,w in enumerate(tg)) for i in ids]
        print(' ctl', dict(zip(ctl,c)), 'codes(L,vx,vy bits)', [format(l,'03b')[::-1] for l in loc])
        for a,i in zip(loc,ids):
            row=[(format(loc[k],'03b')[::-1], np.round(h[i,j],4)) for k,j in enumerate(ids) if abs(h[i,j])>1e-12]
            if row: print('   ', format(a,'03b')[::-1], '->', row)
