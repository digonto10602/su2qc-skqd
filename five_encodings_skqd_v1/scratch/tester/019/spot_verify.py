"""Independent full-basis check of one term circuit: qiskit Statevector on the LOCAL circuit (no fenc.sim / su2plaq sparse_sim / fenc.verify)."""
import sys, json, numpy as np, scipy.linalg as sl
sys.path.insert(0,"src")
import fenc
from fenc import ks, terms
from fenc.codecs import get_codec
from fenc.terms import term_sequence
from fenc.params import POINTS
from qiskit.quantum_info import Statevector
enc, Lx, kind, index, g2 = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), float(sys.argv[5])
hc = sys.argv[6] if len(sys.argv)>6 else None
m = POINTS[g2]; theta = ks.reference(Lx, g2, 0)["dt"]
M = ks.model(Lx); codec = get_codec(enc, Lx)
if enc=="twelve" and hc:
    from fenc.terms import twelve
    tc = twelve.build_term(Lx, kind, index, theta, g2, None, "general", hc)
else:
    tc = terms.build_term(enc, Lx, kind, index, theta, g2)
name = "diag" if kind=="diag" else f"{kind}{index}"
H = ks.groups(Lx, g2, m)[ks.group_names(Lx).index(name)].toarray()
U = sl.expm(-1j*theta*H)                      # dense reference on the whole basis (both sectors)
qs = list(tc.qubits); k=len(qs); nw = tc.circuit.num_qubits
basis_idx = [int(b) for t in (0,2) for b in M.basis.sector(t)]
print("basis states in sectors 0,2:", len(basis_idx), "of dim", M.basis.dim, "local wires", nw)
enc_cache = {}
def E(b):
    if b not in enc_cache:
        ks_, am = codec.encode(int(b)); enc_cache[b] = {int(a):complex(c) for a,c in zip(ks_, am)}
    return enc_cache[b]
loc_cache = {}
def local(bits):
    if bits not in loc_cache:
        sv = Statevector.from_int(bits, 2**nw).evolve(tc.circuit)       # qubit i = bit i
        a = sv.data; nz = np.nonzero(np.abs(a) > 1e-15)[0]
        loc_cache[bits] = {int(i): a[i] for i in nz}
    return loc_cache[bits]
outs, refs = [], []; dirty = 0.0
for b in basis_idx:
    o = {}
    for key, amp in E(b).items():
        bits = sum(((key>>q)&1)<<i for i,q in enumerate(qs))
        mask = sum(1<<q for q in qs); env = key & ~mask
        for li, la in local(bits).items():
            if li >> k:                     # dirty ancilla
                dirty = max(dirty, abs(amp*la)); continue
            nk = env | sum(((li>>i)&1)<<q for i,q in enumerate(qs))
            o[nk] = o.get(nk, 0) + amp*la
    r = {}
    col = U[:, b]
    for bp in np.nonzero(np.abs(col) > 1e-15)[0]:
        for key, amp in E(int(bp)).items():
            r[key] = r.get(key, 0) + col[bp]*amp
    outs.append(o); refs.append(r)
ov = sum(np.vdot(np.array([r.get(kk,0) for kk in set(o)|set(r)]), np.array([o.get(kk,0) for kk in set(o)|set(r)])) for o,r in zip(outs,refs))
phi = np.angle(ov)
errs = []
for o,r in zip(outs,refs):
    keys = set(o)|set(r)
    errs.append(np.sqrt(sum(abs(o.get(kk,0)-np.exp(1j*phi)*r.get(kk,0))**2 for kk in keys)))
print(enc, Lx, name, hc, "g2",g2,"theta",theta, "max err over ALL basis columns", max(errs), "max dirty-ancilla amp", dirty, "phi", phi)
# also the group-by-theta check: wrong angle
