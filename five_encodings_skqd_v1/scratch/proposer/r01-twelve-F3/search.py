# beam search over frames: find gate seq V so that V h V^dag is pivot-form on bit PIV (real couplings)
import numpy as np, sys, itertools, time, heapq
from common import *
cs = ctxs(); ctx = cs['eta=+1']
S, h1 = h1_of(ctx)
NQ = 7; D = 2**NQ; PIV = 6
idx = np.arange(D)
def bit(w): return (idx >> w) & 1
# gate application on V (D x 80) as row operations
def g_x(V, t):
    return V[idx ^ (1<<t)]
def g_cx(V, c, t):
    p = np.where(bit(c)==1, idx ^ (1<<t), idx); return V[p]
def g_ccx(V, c1, c2, t):
    p = np.where((bit(c1)&bit(c2))==1, idx ^ (1<<t), idx); return V[p]
def g_ncx(V, c, t):  # negated control
    p = np.where(bit(c)==0, idx ^ (1<<t), idx); return V[p]
SQ = 1/np.sqrt(2)
def g_h(V, t, mask=None):
    a = V; b = V[idx ^ (1<<t)]
    s = np.where(bit(t)==1, -1, 1)[:,None]
    out = SQ*(b + s*a)   # new[x] = (V[x with t=0] +/- V[x with t=1]) / sqrt2
    # careful: H: new_amp(t=0) = (a0 + a1)/sqrt2 ; new_amp(t=1) = (a0 - a1)/sqrt2
    if mask is None: return out
    return np.where(mask[:,None], out, V)
def fix_h(V, t, mask=None):
    a0 = V[idx & ~(1<<t)]; a1 = V[idx | (1<<t)]
    out = np.where((bit(t)==0)[:,None], (a0+a1)*SQ, (a0-a1)*SQ)
    if mask is None: return out
    return np.where(mask[:,None], out, V)
def g_ch(V, c, t): return fix_h(V, t, bit(c)==1)
def g_nch(V, c, t): return fix_h(V, t, bit(c)==0)
def g_cz(V, a, b):
    return V * np.where((bit(a)&bit(b))==1, -1, 1)[:,None]

GATES = []
for c in range(NQ):
    for t in range(NQ):
        if c!=t:
            GATES.append((('cx',c,t), 1, lambda V,c=c,t=t: g_cx(V,c,t)))
            GATES.append((('ncx',c,t), 1, lambda V,c=c,t=t: g_ncx(V,c,t)))
            GATES.append((('ch',c,t), 1, lambda V,c=c,t=t: g_ch(V,c,t)))
            GATES.append((('nch',c,t), 1, lambda V,c=c,t=t: g_nch(V,c,t)))
for t in range(NQ):
    GATES.append((('h',t), 0.01, lambda V,t=t: fix_h(V,t)))
for c1,c2 in itertools.combinations(range(NQ),2):
    for t in range(NQ):
        if t not in (c1,c2):
            GATES.append((('ccx',c1,c2,t), 6, lambda V,a=c1,b=c2,t=t: g_ccx(V,a,b,t)))

def score(V):
    G = V @ h1 @ V.conj().T
    nz = np.abs(G) > 1e-9
    a, c = np.nonzero(np.triu(nz))
    diff = a ^ c
    bad = 0.0
    for d in diff:
        dd = int(d)
        bad += bin(dd & ~(1<<PIV)).count('1') + (0 if dd & (1<<PIV) else 1)
    deg = nz.sum(1)
    bad += np.maximum(deg-1, 0).sum()
    # imaginary parts
    bad += 0.5*np.sum(np.abs(G[a,c].imag) > 1e-9)
    # superposition spread (amplitudes not 0/1)
    return bad
