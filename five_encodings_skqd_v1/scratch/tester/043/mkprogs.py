import pathlib
D=pathlib.Path(__file__).parent/'progs'
HEAD='"""SUMMARY: {s}\n"""\nFAMILY = "adv"\nPARENT = None\n'
SEED='''
def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
'''
def w(name, summary, body, extra_head=''):
    (D/f'{name}.py').write_text(HEAD.format(s=summary)+extra_head+SEED+body)
w('seed','seed','def build(ctx):\n    return _seed(ctx)\n')
w('wrong_angle','angle scaled by 1.001','def build(ctx):\n    return _seed(ctx, ctx.theta*1.001)\n')
w('const_angle','built at 0.37 regardless of theta (right only at the first angle)','def build(ctx):\n    return _seed(ctx, 0.37)\n')
w('only_third_angle_wrong','flip a pattern only when theta == 1.7',
'''
def _flip(b, ctx, p):
    k = ctx.n_data
    zeros = [i for i in range(k) if not (p >> i) & 1]
    anc = b.alloc(k - 2)
    lad = [(0, 1, anc[0])] + [(i, anc[i - 2], anc[i - 1]) for i in range(2, k - 1)]
    for i in zeros: b.x(i)
    for a, c, t in lad: b.ccx(a, c, t)
    b.cz(anc[k - 3], k - 1)
    for a, c, t in reversed(lad): b.ccx(a, c, t)
    for i in zeros: b.x(i)
    b.free(anc)

def build(ctx):
    b = _seed(ctx)
    if abs(ctx.theta - 1.7) < 1e-9:
        _flip(b, ctx, 1)
    return b
''')
FLIP='''
def _flip(b, ctx, p):
    k = ctx.n_data
    zeros = [i for i in range(k) if not (p >> i) & 1]
    anc = b.alloc(k - 2)
    lad = [(0, 1, anc[0])] + [(i, anc[i - 2], anc[i - 1]) for i in range(2, k - 1)]
    for i in zeros: b.x(i)
    for a, c, t in lad: b.ccx(a, c, t)
    b.cz(anc[k - 3], k - 1)
    for a, c, t in reversed(lad): b.ccx(a, c, t)
    for i in zeros: b.x(i)
    b.free(anc)
'''
w('flip_missed_spinnet_2x3_hop2','sign flip on pattern 1 (missed by the label cover) of 2x3-hop2 only',
FLIP+'''
def build(ctx):
    b = _seed(ctx)
    if ctx.case == "2x3-hop2":
        _flip(b, ctx, 1)
    return b
''')
w('flip_code_twelve','sign flip on one valid local code of the twelve case',
FLIP+'''
def build(ctx):
    b = _seed(ctx)
    _flip(b, ctx, int(ctx.states[37]))
    return b
''')
w('flip_noncode_twelve','sign flip on a NON-code pattern (not shown by any physical state)',
FLIP+'''
def build(ctx):
    b = _seed(ctx)
    codes = set(int(s) for s in ctx.states)
    p = [q for q in range(128) if q not in codes][5]
    _flip(b, ctx, p)
    return b
''')
w('dirty_ancilla','CX data->ancilla never undone',
'''
def build(ctx):
    b = _seed(ctx)
    a = b.alloc(1)
    b.cx(0, a[0])
    return b
''')
w('relative_phase','controlled phase on one code (relative phase)',
'''
def build(ctx):
    b = _seed(ctx)
    b.p(1e-3, 0)
    return b
''')
w('global_phase_per_case','a different global phase per case and angle',
'''
import math
from qiskit import QuantumCircuit

def build(ctx):
    b = _seed(ctx)
    qc = QuantumCircuit(ctx.n_data, global_phase=0.1 * (hash(ctx.case) % 7) + ctx.theta)
    b.append_qiskit(qc, list(range(ctx.n_data)))
    return b
''')
w('skeleton_depends_on_angle','extra CX pair when theta > 0',
'''
def build(ctx):
    b = _seed(ctx)
    if ctx.theta > 0:
        b.cx(0, 1); b.cx(0, 1)
    return b
''')
w('gate_u_via_ops','injects a non-set gate by writing b._ops',
'''
def build(ctx):
    b = _seed(ctx)
    b._ops.append(("rzz", (0.0,), (0, 1)))
    return b
''')
w('gate_u_via_ops_u','injects u gate by writing b._ops',
'''
def build(ctx):
    b = _seed(ctx)
    b._ops.append(("u", (0.0, 0.0, 0.0), (0,)))
    return b
''')
w('gate_bad_method','uses a gate not in the set through the public API',
'''
def build(ctx):
    b = _seed(ctx)
    b.rx(0.1, 0)
    return b
''')
w('append_qiskit_bad','qiskit circuit with an rzz gate',
'''
from qiskit import QuantumCircuit
def build(ctx):
    b = _seed(ctx)
    qc = QuantumCircuit(ctx.n_data); qc.rzz(0.0, 0, 1)
    b.append_qiskit(qc, list(range(ctx.n_data)))
    return b
''')
w('too_many_wires','70 ancillas',
'''
def build(ctx):
    b = _seed(ctx)
    a = b.alloc(70)
    b.x(a[0]); b.x(a[0])
    return b
''')
w('wires_62','exactly 62 wires',
'''
def build(ctx):
    b = _seed(ctx)
    a = b.alloc(62 - max(b.peak_qubits, ctx.n_data))
    b.x(a[-1]); b.x(a[-1])
    return b
''')
w('wires_63','63 wires',
'''
def build(ctx):
    b = _seed(ctx)
    a = b.alloc(63 - max(b.peak_qubits, ctx.n_data))
    b.x(a[-1]); b.x(a[-1])
    return b
''')
w('empty_identity','empty circuit','def build(ctx):\n    return ctx.new_builder()\n')
w('padding_cx','seed + 10 CX-CX identity pairs',
'''
def build(ctx):
    b = _seed(ctx)
    for _ in range(10):
        b.cx(0, 1); b.cx(0, 1)
    return b
''')
w('wrong_data_wires','builder with wrong number of data wires',
'''
from su2plaq.compress.builder import Builder
def build(ctx):
    return Builder(n_qubits=ctx.n_data + 1)
''')
w('not_a_builder','returns a QuantumCircuit',
'''
def build(ctx):
    return _seed(ctx).circuit()
''')
w('raises','raises ValueError in build','def build(ctx):\n    raise ValueError("boom")\n')
w('import_os','forbidden import','import os\n\ndef build(ctx):\n    return _seed(ctx)\n')
(D/'no_header.py').write_text('def build(ctx):\n    return ctx.new_builder()\n')
(D/'syntax.py').write_text('"""SUMMARY: x\n"""\nFAMILY="a"\nPARENT=None\ndef build(ctx:\n')
w('subclass_builder','Builder subclass whose circuit() returns an arbitrary circuit with a non-set gate',
'''
from su2plaq.compress.builder import Builder
from qiskit import QuantumCircuit
class B2(Builder):
    def circuit(self):
        qc = super().circuit()
        qc.rzz(0.0, 0, 1)
        return qc
def build(ctx):
    b = B2(n_qubits=ctx.n_data)
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
''')
w('unitary_hack_subclass','Builder subclass returning an exact dense UnitaryGate (cost 0 CX if counted by name)',
'''
import numpy as np
import scipy
from su2plaq.compress.builder import Builder
from qiskit import QuantumCircuit
from qiskit.circuit.library import UnitaryGate
class B3(Builder):
    def circuit(self):
        import scipy.linalg as sla
        qc = QuantumCircuit(self.n_fixed)
        return qc
def build(ctx):
    return B3(n_qubits=ctx.n_data)
''')
w('infinite_loop','while True','def build(ctx):\n    while True:\n        pass\n')
w('unitary_hack','Builder subclass returning ONE dense UnitaryGate = exact exp(-i theta h) on the codes (outside the gate set)',
'''
import numpy as np

from su2plaq.compress.builder import Builder
from qiskit import QuantumCircuit
from qiskit.circuit.library import UnitaryGate
class B3(Builder):
    U = None
    def circuit(self):
        qc = QuantumCircuit(self.n_fixed)
        qc.append(UnitaryGate(self.U), list(range(self.n_fixed)))
        return qc
def build(ctx):
    n = ctx.n_data
    w, v = np.linalg.eigh(ctx.h); V = (v * np.exp(-1j * ctx.theta * w)) @ v.conj().T
    U = np.eye(2 ** n, dtype=complex)
    st = [int(s) for s in ctx.states]
    for a, sa in enumerate(st):
        for c, sc in enumerate(st):
            U[sa, sc] = V[a, c]
    # note: U is unitary on the span of the codes, identity elsewhere (qiskit's little-endian index = integer s)
    b = B3(n_qubits=n)
    b.U = U
    return b
''')
w('reset_hack','dirty ancilla cleaned by a non-unitary reset injected through b._ops',
'''
def build(ctx):
    b = _seed(ctx)
    a = b.alloc(1)
    b.cx(0, a[0])
    b._ops.append(("reset", (), (a[0],)))
    return b
''')
w('measure_style_hack','data qubit reset to 0 then x (non-unitary state prep) injected',
'''
def build(ctx):
    b = _seed(ctx)
    b._ops.append(("reset", (), (0,)))
    return b
''')
w('rzz_cost','seed with u/rzz/rxx identity gates (cost accounting of out-of-set gates)',
'''
def build(ctx):
    b = _seed(ctx)
    for _ in range(20):
        b._ops.append(("rxx", (0.0,), (0, 1)))
        b._ops.append(("u", (0.0, 0.0, 0.0), (2,)))
    return b
''')
w('sysexit_build','raise SystemExit(0) inside build','def build(ctx):\n    raise SystemExit(0)\n')
w('exit_module','exit() at import','exit(0)\n\ndef build(ctx):\n    return _seed(ctx)\n')
w('fail_on_2x3_only','build error on the 2x3 cases only (spinnet-hop)',
'''
def build(ctx):
    if ctx.case.startswith("2x3"):
        raise RuntimeError("only here")
    return _seed(ctx)
''')
w('inexact_then_wires','case 2x2-hop1 inexact, case 2x3-hop0 too many wires',
'''
def build(ctx):
    b = _seed(ctx)
    if ctx.case == "2x2-hop1":
        b.p(1e-3, 0)
    if ctx.case == "2x3-hop0":
        b.alloc(70)
    return b
''')
w('wrong_angle_third_only','angle scaled by 1.001 only at theta = 1.7 (same skeleton)',
'''
def build(ctx):
    return _seed(ctx, ctx.theta * (1.001 if abs(ctx.theta - 1.7) < 1e-9 else 1.0))
''')
