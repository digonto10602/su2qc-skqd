from common import *
import sys
key=sys.argv[1]
for c in TASK.cases('full'):
    if c.key!=key: continue
    ctx=c.context(0.37)
    h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]; n=ctx.n_data
    sup=list(ctx.support); loc={g:i for i,g in enumerate(sup)}
    print(ctx.roles, 'local link', loc[ctx.roles['link']] if ctx.roles['link'] in loc else None)
    print('local map', loc)
    for i,s in enumerate(st):
        row=[(format(st[j],f'0{n}b'),np.round(h[i,j],4)) for j in range(len(st)) if abs(h[i,j])>1e-12 and j>i]
        print(format(s,f'0{n}b'), row)
