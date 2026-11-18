import sys; sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3')
from fast import *
from drive import OPS, TOFI, OPT
t0=time.time()
kopts = {i: OPT[OPS[i][0]] for i in TOFI}
sy = System(OPS, kopts)
print("built", time.time()-t0, sy.A.shape, "rank", sy.r, "bright", len(sy.bright), flush=True)
res=[]
for assign in itertools.product(*[OPT[OPS[i][0]] for i in TOFI]):
    a = dict(zip(TOFI, assign))
    c = sum(op_cx(o, a.get(i)) for i, o in enumerate(OPS))
    s = sy.solve(a)
    if s is None: continue
    x0, gens, s0, sg = s
    basis = gf2_span(sg)
    res.append((c, assign, len(basis)))
res.sort()
print(len(res), time.time()-t0)
for r in res[:30]: print(r)
# verify best
c, assign, _ = res[0]
a = dict(zip(TOFI, assign)); x0, gens, s0, sg = sy.solve(a)
kinds = [a.get(i, exact_kind(o)) for i, o in enumerate(OPS)]
V = frame_U(OPS, kinds, phases_of(x0, sy.var))
lam, bad, occ = pivot(V)
print('verify bad', bad, 'imag', max(abs((v*np.exp(-1j*cmath.phase(max(lam.values(),key=abs)))).imag) for v in lam.values()))
