# Check: H(eta) = D H(+1) D^dag with D = exp(i phi n_x), n_x = x0 + x1, eta = e^{i phi}
import numpy as np
from fenc.compress import tasks
cs = {c.key: c.context(0.37) for c in tasks.get('twelve-hop').cases('full')}
H1 = np.asarray(cs['eta=+1'].h); S = np.asarray(cs['eta=+1'].states)
nx = (S & 1) + ((S >> 1) & 1); ny = ((S>>2)&1) + ((S>>3)&1)
for k, ctx in cs.items():
    assert np.array_equal(np.asarray(ctx.states), S)
    for sgn in (+1, -1):
        phi = sgn*np.angle(ctx.eta)
        D = np.diag(np.exp(1j*phi*nx))
        print(k, 'phi sign', sgn, 'err', np.abs(D@H1@D.conj().T - np.asarray(ctx.h)).max())
# sectors
n = nx+ny; qj = (S>>6)&1
for v in range(5): print('n=',v, 'states', int((n==v).sum()))
