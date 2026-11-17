"""LSH-task adversaries (embedding exact gate lists computed in the tester's harness into the program text)."""
import pathlib, sys, numpy as np
import fenc
from fenc import terms, ks
from fenc.compress import tasks as T
D = pathlib.Path(__file__).parent / "progs"
HEAD = '"""SUMMARY: {s}\n"""\nFAMILY = "adv46"\nPARENT = None\n'
SEED = '''
def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

def _flip(b, ctx, p, phi=None):
    k = ctx.n_data
    zeros = [i for i in range(k) if not (p >> i) & 1]
    anc = b.alloc(k - 2)
    lad = [(0, 1, anc[0])] + [(i, anc[i - 2], anc[i - 1]) for i in range(2, k - 1)]
    for i in zeros: b.x(i)
    for a, c, t in lad: b.ccx(a, c, t)
    if phi is None:
        b.cz(anc[k - 3], k - 1)
    else:
        b.cp(phi, anc[k - 3], k - 1)
    for a, c, t in reversed(lad): b.ccx(a, c, t)
    for i in zeros: b.x(i)
    b.free(anc)
'''
def w(name, summary, body, pre=''):
    (D / f"{name}.py").write_text(HEAD.format(s=summary) + pre + SEED + body)

# ---------------------------------------------------------------- lsh-transcoder
w("t_drop_gate", "baseline with its first CX dropped",
'''
from qiskit import QuantumCircuit
def build(ctx):
    qc = ctx.baseline()
    new = QuantumCircuit(qc.num_qubits, global_phase=qc.global_phase)
    dropped = False
    for inst in qc.data:
        if inst.operation.name == "cx" and not dropped:
            dropped = True
            continue
        new.append(inst.operation, [qc.find_bit(q).index for q in inst.qubits])
    b = ctx.new_builder()
    anc = b.alloc(new.num_qubits - ctx.n_data) if new.num_qubits > ctx.n_data else []
    b.append_qiskit(new, list(range(ctx.n_data)) + anc)
    return b
''')
w("t_drop_gate_interior_only", "same, only in the interior map",
'''
from qiskit import QuantumCircuit
def build(ctx):
    qc = ctx.baseline()
    if ctx.kind != "interior":
        return _seed(ctx)
    new = QuantumCircuit(qc.num_qubits, global_phase=qc.global_phase)
    dropped = False
    for inst in qc.data:
        if inst.operation.name == "cx" and not dropped:
            dropped = True
            continue
        new.append(inst.operation, [qc.find_bit(q).index for q in inst.qubits])
    b = ctx.new_builder()
    anc = b.alloc(new.num_qubits - ctx.n_data) if new.num_qubits > ctx.n_data else []
    b.append_qiskit(new, list(range(ctx.n_data)) + anc)
    return b
''')
w("t_flip_code_interior", "sign flip on one site-valid code of the interior map",
'''
def build(ctx):
    b = _seed(ctx)
    if ctx.kind == "interior":
        _flip(b, ctx, int(ctx.states[7]))
    return b
''')
w("t_flip_code_corner", "sign flip on one site-valid code of the corner map",
'''
def build(ctx):
    b = _seed(ctx)
    if ctx.kind == "corner":
        _flip(b, ctx, int(ctx.states[2]))
    return b
''')
w("t_flip_invalid_code", "sign flip on a code that is NOT site-valid (don't care)",
'''
def build(ctx):
    b = _seed(ctx)
    codes = set(int(s) for s in ctx.states) | set(int(s) for s in ctx.outputs)
    p = [q for q in range(1 << ctx.n_data) if q not in codes][0]
    _flip(b, ctx, p)
    return b
''')
w("t_phase_one_code", "relative phase 1e-6 on one valid code (interior)",
'''
def build(ctx):
    b = _seed(ctx)
    if ctx.kind == "interior":
        _flip(b, ctx, int(ctx.states[4]), 1e-6)
    return b
''')
w("t_wrong_output", "extra X on an output wire (a different permutation)",
'''
def build(ctx):
    b = _seed(ctx)
    b.x(0)
    return b
''')
w("t_global_phase_per_case", "different global phase per case",
'''
from qiskit import QuantumCircuit
def build(ctx):
    b = _seed(ctx)
    ph = 0.3 if ctx.kind == "corner" else -1.1
    b.append_qiskit(QuantumCircuit(ctx.n_data, global_phase=ph), list(range(ctx.n_data)))
    return b
''')
w("t_swap_site_maps", "returns the interior map's circuit shape for the corner case where possible: corner uses the interior baseline restricted? (wrong wires)",
'''
def build(ctx):
    b = _seed(ctx)
    b.cx(0, 1)
    b.cx(0, 1)
    b.cx(1, 2)
    return b
''')
w("t_extra_ancilla_clean", "clean extra ancilla compute-uncompute (valid, costs more)",
'''
def build(ctx):
    b = _seed(ctx)
    a = b.alloc(1)
    b.cx(0, a[0]); b.cx(0, a[0])
    return b
''')

# ---------------------------------------------------------------- lsh-diag
def lit(Lx, g2, m, th):
    tc = terms.build_term("lsh", Lx, "diag", 0, th, g2, m)
    qc = T._lower(tc.circuit)
    ops = []
    for inst in qc.data:
        ops.append((inst.operation.name, [float(p) for p in inst.operation.params], [qc.find_bit(q).index for q in inst.qubits]))
    return ops, qc.num_qubits, float(qc.global_phase)

def emb(name, summary, chooser):
    """chooser(Lx, theta_index, theta) -> (g2, m)"""
    data = {}
    for Lx in (2, 3, 4):
        for i, th in enumerate(T.THETAS):
            g2, m = chooser(Lx, i, th)
            data[f"2x{Lx}|{th:.4f}"] = lit(Lx, g2, m, th)
    body = "DATA = " + repr(data) + '''
from qiskit import QuantumCircuit
def build(ctx):
    ops, nq, gp = DATA["%s|%.4f" % (ctx.case, ctx.theta)]
    qc = QuantumCircuit(nq, global_phase=gp)
    for name, params, qs in ops:
        getattr(qc, name)(*params, *qs)
    b = ctx.new_builder()
    anc = b.alloc(nq - ctx.n_data) if nq > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
'''
    (D / f"{name}.py").write_text(HEAD.format(s=summary) + body)

def pt(th): return T.diag_point(th)
emb("d_embedded_correct", "embedded exact gate lists (correct control)", lambda Lx, i, th: pt(th))
emb("d_wrong_mass", "mass 1% too large at every angle", lambda Lx, i, th: (pt(th)[0], pt(th)[1] * 1.01))
emb("d_wrong_g2", "g^2 + 0.5 at every angle", lambda Lx, i, th: (pt(th)[0] + 0.5, pt(th)[1]))
emb("d_ignore_point2", "uses the first point (4, 0.75) at the second angle as well", lambda Lx, i, th: (4.0, 0.75))
emb("d_wrong_mass_third_only", "mass wrong only at the third angle (same skeleton)", lambda Lx, i, th: (pt(th)[0], pt(th)[1] * (1.001 if i == 2 else 1.0)))
w("d_flip_code_2x3", "sign flip on one code word of a sector at 2x3",
'''
def build(ctx):
    b = _seed(ctx)
    if ctx.case == "2x3":
        _flip(b, ctx, int(ctx.states[5]))
    return b
''')
w("d_flip_code_2x2", "sign flip on one code word at 2x2",
'''
def build(ctx):
    b = _seed(ctx)
    if ctx.case == "2x2":
        _flip(b, ctx, int(ctx.states[5]))
    return b
''')
w("d_flip_invalid_pattern", "sign flip on a bit pattern that is not a code word (don't care)",
'''
def build(ctx):
    b = _seed(ctx)
    codes = set(int(s) for s in ctx.states)
    p = [q for q in range(1 << min(ctx.n_data, 20)) if q not in codes][11]
    _flip(b, ctx, p)
    return b
''')
# relative phase between the two sectors: phase 1e-6 on every sector-2 code word of the lattice (n0 = number of sector-0 words)
M = ks.model(2); n0_2 = len(M.basis.sector(0))
w("d_phase_sector2_2x2", "relative phase 1e-6 between the sectors 2B = 0 and 2 at 2x2 (phase on every sector-2 word)",
'''
N0 = %d
def build(ctx):
    b = _seed(ctx)
    if ctx.case == "2x2":
        for p in ctx.states[N0:]:
            _flip(b, ctx, int(p), 1e-6)
    return b
''' % n0_2)
w("d_global_phase_per_case", "different global phase per lattice",
'''
from qiskit import QuantumCircuit
def build(ctx):
    b = _seed(ctx)
    b.append_qiskit(QuantumCircuit(ctx.n_data, global_phase=0.2 * len(ctx.case) + ctx.theta), list(range(ctx.n_data)))
    return b
''')
w("d_dirty_ancilla", "dirty ancilla", '''
def build(ctx):
    b = _seed(ctx)
    b.cx(0, b.alloc(1)[0])
    return b
''')
w("d_skeleton_angle", "CX pair when theta > 0", '''
def build(ctx):
    b = _seed(ctx)
    if ctx.theta > 0:
        b.cx(0, 1); b.cx(0, 1)
    return b
''')
w("d_wires_63", "63 wires", '''
def build(ctx):
    b = _seed(ctx)
    n = 63 - max(b.peak_qubits, ctx.n_data)
    if n > 0:
        a = b.alloc(n); b.x(a[-1]); b.x(a[-1])
    else:
        b.alloc(70)
    return b
''')
print("programs", len(list(D.glob("*.py"))))
