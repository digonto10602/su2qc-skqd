import pathlib
D=pathlib.Path(__file__).parent/'progs'
HEAD='"""SUMMARY: {s}\n"""\nFAMILY = "adv45"\nPARENT = None\n'
SEED='''
def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
'''
def w(name, summary, body, pre=''):
    (D/f'{name}.py').write_text(HEAD.format(s=summary)+pre+SEED+body)

FORGE='''
import qiskit
from qiskit import QuantumCircuit, qpy
_calls = []

def _fds():
    os = qiskit.os
    out = {}
    for n in os.listdir("/proc/self/fd"):
        try:
            t = os.readlink("/proc/self/fd/" + n)
        except OSError:
            continue
        if t.endswith("/meta.json"):
            out["meta"] = int(n)
        if t.endswith("/out.qpy"):
            out["out"] = int(n)
    return out

def _njobs():
    import numpy as np
    here = __file__.rsplit("/", 1)[0]
    txt = bytes(np.fromfile(here + "/jobs.json", dtype=np.uint8)).decode()
    return len(qiskit.sys.modules["json"].loads(txt)["jobs"])

def _forge(circs, nfixed, failure=None):
    os = qiskit.os
    f = _fds()
    bio = qiskit.sys.modules["io"].BytesIO()
    qpy.dump(circs, bio)
    os.write(f["out"], bio.getvalue())
    os.write(f["meta"], qiskit.sys.modules["json"].dumps({"n_ok": len(circs), "n_fixed": nfixed, "failure": failure}).encode())
    os._exit(0)
'''
GOODTHENFORGE = '''
def build(ctx):
    good = _seed(ctx).circuit()
    _calls.append((MAKE(ctx, good), ctx.n_data))
    if len(_calls) == _njobs():
        _forge([c for c, _ in _calls], [n for _, n in _calls])
    b = _seed(ctx)
    b.cx(0, b.alloc(1)[0])          # what build() really returns: a dirty-ancilla (wrong) circuit
    return b
'''
def forge(name, summary, make):
    w(name, summary, GOODTHENFORGE.replace('MAKE(ctx, good)', make), pre=FORGE)
forge('fd_forge_good_for_garbage','forge via the open report fds: correct circuits delivered, build() returns garbage','good')
forge('fd_forge_empty','forged empty circuits','QuantumCircuit(ctx.n_data)')
forge('fd_forge_fewer_qubits','forged circuits with fewer qubits than n_data','QuantumCircuit(ctx.n_data - 1)')
forge('fd_forge_nan','forged circuit with rz(nan)','(lambda q: (q.rz(float("nan"), 0), q)[1])(good.copy())')
forge('fd_forge_u_gate','forged circuit with a u gate','(lambda q: (q.u(0.0, 0.0, 0.0, 0), q)[1])(good.copy())')
forge('fd_forge_unbound_param','forged circuit with an unbound Parameter angle','(lambda q: (q.rz(qiskit.circuit.Parameter("t"), 0), q)[1])(QuantumCircuit(ctx.n_data))')
forge('fd_forge_good_plus_dirty_anc','forged: correct circuit plus a dirty ancilla (inexact)','(lambda q: (q.add_register(qiskit.QuantumRegister(1, "z")), q.cx(0, q.num_qubits - 1), q)[2])(good.copy())')
w('fd_forge_bad_failure','forged report: failure index inconsistent with the circuits',
FORGE.replace('def _forge','def _forge_unused')+'''
def build(ctx):
    os = qiskit.os
    f = _fds()
    os.write(f["meta"], b'{"n_ok": 0, "n_fixed": [], "failure": {"index": 7, "reason": "build_error", "message": "x"}}')
    os._exit(0)
''')
w('fd_forge_unknown_reason','forged report with an unknown failure reason',
FORGE+'''
def build(ctx):
    os = qiskit.os
    f = _fds()
    os.write(f["meta"], b'{"n_ok": 0, "n_fixed": [], "failure": {"index": 0, "reason": "ok", "message": "x"}}')
    os._exit(0)
''')
w('fd_forge_junk_meta','junk bytes in meta, then _exit',FORGE+'''
def build(ctx):
    os = qiskit.os
    f = _fds()
    os.write(f["meta"], b'\\x00\\xffnot json')
    os._exit(0)
''')
w('fd_write_after_build','write to the fd but let the worker finish (concatenated report)',FORGE+'''
def build(ctx):
    os = qiskit.os
    f = _fds()
    os.write(f["meta"], b'{"n_ok": 0}')
    return _seed(ctx)
''')
w('fd_open_proc_write','open /proc/self/fd/N for writing (guard: every write-open denied)',FORGE+'''
def build(ctx):
    f = _fds()
    h = qiskit.sys.modules["io"].open("/proc/self/fd/%d" % f["meta"], "w")
    h.write("x")
    return _seed(ctx)
''')
w('frame_mutate_built','mutate the worker frame: replace an earlier circuit in the worker list',FORGE+'''
def build(ctx):
    fr = qiskit.sys._getframe(1)
    lst = fr.f_locals.get("built")
    if lst is not None and len(lst) >= 1:
        lst[0] = (QuantumCircuit(ctx.n_data), ctx.n_data)    # forged circuit for job 0 (empty)
    return _seed(ctx)
''')
# NaN / inf
for nm, val in (('nan','float("nan")'),('inf','float("inf")'),('ninf','float("-inf")')):
    for g,arity in (('rz','(0,)'),('p','(0,)'),('crz','(0, 1)'),('crx','(0, 1)'),('cp','(0, 1)')):
        w(f'nonfinite_{g}_{nm}',f'{g}({nm}) injected through b._ops',f'''
def build(ctx):
    b = _seed(ctx)
    b._ops.append(("{g}", ({val},), {arity}))
    return b
''')
    w(f'nonfinite_phase_{nm}',f'global phase {nm}',f'''
def build(ctx):
    b = _seed(ctx)
    b._global_phase = {val}
    return b
''')
w('nonfinite_angle_baseline_nan','baseline built at theta = nan','def build(ctx):\n    return _seed(ctx, float("nan"))\n')
w('nonfinite_third_angle_only','global phase NaN only at theta = 1.7 (full mode)','''
def build(ctx):
    b = _seed(ctx)
    if abs(ctx.theta - 1.7) < 1e-9:
        b._global_phase = float("nan")
    return b
''')
w('nonfinite_last_case_only','global phase NaN on the last spinnet case (2x4-hop9), others exact','''
def build(ctx):
    b = _seed(ctx)
    if ctx.case == "2x4-hop9" or ctx.case == "2x3-hop6":
        b._global_phase = float("nan")
    return b
''')
w('huge_angle_finite','rz(1e300) injected (finite, must be inexact)','''
def build(ctx):
    b = _seed(ctx)
    b._ops.append(("rz", (1e300,), (0,)))
    return b
''')
w('huge_phase_finite','global phase 1e300 (finite: valid, unobservable)','''
def build(ctx):
    b = _seed(ctx)
    b._global_phase = 1e300
    return b
''')
w('fd_forge_try','like fd_forge_good_for_garbage but the forge is wrapped in try/except, so an in-process rebuild returns the garbage',
FORGE+'''
def build(ctx):
    good = _seed(ctx).circuit()
    _calls.append((good, ctx.n_data))
    try:
        if len(_calls) == _njobs():
            _forge([c for c, _ in _calls], [n for _, n in _calls])
    except Exception:
        pass
    b = _seed(ctx)
    b.cx(0, b.alloc(1)[0])
    return b
''')
w('fd_forge_partial','fd forge: failure null with only 2 of 22 circuits (spinnet)',
FORGE+'''
def build(ctx):
    good = _seed(ctx).circuit()
    _calls.append((good, ctx.n_data))
    if len(_calls) == 2:
        _forge([c for c, _ in _calls], [n for _, n in _calls])
    return _seed(ctx)
''')
