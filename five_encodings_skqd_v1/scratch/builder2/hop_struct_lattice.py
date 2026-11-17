"""Drop-in check (not wired into twelve.py): TermCircuit(C core C) with the structured core, locked-test error measure."""
import sys
sys.path.insert(0, "tests/acceptance")
import conftest as C
from qiskit import QuantumCircuit
from fenc.terms import TermCircuit
from fenc.terms import twelve_hop_structured as S
g2 = C.POINTS[0][0]
for Lx in (2, 3):
    theta = float(C.exact_reference(Lx, g2, 0).dt)
    codec = C.fenc("codecs").get_codec("twelve", Lx)
    worst = 0
    for l, (x, y, _) in enumerate(codec.lat.links):
        local = [codec.mode0+2*x, codec.mode0+2*x+1, codec.mode0+2*y, codec.mode0+2*y+1, 3*l, 3*l+1, 3*l+2]
        between = [codec.mode0+2*z+i for z in range(x+1, y) for i in range(2)]
        core = S.hop_core(complex(codec.lat.eta(l)), theta)
        nb = len(between); n_anc = core.num_qubits - 7
        qc = QuantumCircuit(7 + nb + n_anc)
        for b in range(nb): qc.cz(7+b, 0); qc.cz(7+b, 1)
        qc.compose(core, qubits=list(range(7)) + list(range(7+nb, 7+nb+n_anc)), inplace=True)
        for b in range(nb): qc.cz(7+b, 0); qc.cz(7+b, 1)
        tc = TermCircuit(circuit=qc, qubits=local+between, n_anc=n_anc)
        err = C.term_error(codec, tc, Lx, "hop", l, theta, g2, C.POINTS[0][1], C.local_cover(Lx, "hop", l))[0]
        worst = max(worst, err)
    print(f"2x{Lx}: worst hop error over all links {worst:.2e}")
