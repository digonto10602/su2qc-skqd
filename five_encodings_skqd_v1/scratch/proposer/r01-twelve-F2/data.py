import numpy as np
from fenc.compress import tasks
def load(key='eta=+1', theta=0.37):
    for c in tasks.get('twelve-hop').cases('full'):
        if c.key == key:
            ctx = c.context(theta)
            return ctx, np.asarray(ctx.states), np.asarray(ctx.h)
NAMES = ['x0','x1','y0','y1','mp','m','qj']
def bs(s, n=7):
    return ''.join(str((int(s)>>w)&1) for w in range(n))
def desc(s):
    b = [(int(s)>>w)&1 for w in range(7)]
    x = ''.join('x%d'%a for a in range(2) if b[a]); y=''.join('y%d'%a for a in range(2) if b[2+a])
    return f"[{x or '-'}|{y or '-'}|j={b[6]} m={b[5]} m'={b[4]}]"
