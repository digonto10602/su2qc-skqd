from common import *
import sys
key=sys.argv[1]
for c in TASK.cases('full'):
    if c.key!=key: continue
    ctx=c.context(0.37)
    h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]; n=ctx.n_data
    R=ctx.roles; L=R['link']; vx=R['x']['vertex']; vy=R['y']['vertex']
    ox=[w for w in R['x']['links'] if w!=L]; oy=[w for w in R['y']['links'] if w!=L]
    btw=[w for blk in R['between'] for w in blk]
    print(R, 'ox',ox,'oy',oy,'btw',btw)
    tw=[L,vx,vy]; cw=[w for w in range(n) if w not in tw]
    print('control wires',cw)
    idx={s:i for i,s in enumerate(st)}
    groups={}
    for s in st:
        cc=tuple((s>>w)&1 for w in cw); t=tuple((s>>w)&1 for w in tw)
        groups.setdefault(cc,[]).append(s)
    for cc,ss in sorted(groups.items()):
        lines=[]
        for i,s in enumerate(ss):
            for s2 in ss:
                if s2>s and abs(h[idx[s],idx[s2]])>1e-12:
                    t1=''.join(str((s>>w)&1) for w in tw); t2=''.join(str((s2>>w)&1) for w in tw)
                    lines.append(f'{t1}-{t2}:{np.round(h[idx[s],idx[s2]],4)}')
        # check no coupling across groups
        codes=sorted(''.join(str((s>>w)&1) for w in tw) for s in ss)
        print(dict(zip(cw,cc)), 'codes(L vx vy)',codes, ' | '.join(lines))
    # cross-group check
    bad=0
    for i,s in enumerate(st):
        for j,s2 in enumerate(st):
            if abs(h[i,j])>1e-12 and any(((s>>w)&1)!=((s2>>w)&1) for w in cw): bad+=1
    print('cross',bad)
