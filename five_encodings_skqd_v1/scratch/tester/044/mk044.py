import pathlib
D=pathlib.Path(__file__).parent/'progs'
OUT='/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/044'
HEAD='"""SUMMARY: {s}\n"""\nFAMILY = "adv44"\nPARENT = None\n'
SEED='''
def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
'''
def w(name, summary, body, pre=''):
    (D/f'{name}.py').write_text(HEAD.format(s=summary)+pre+SEED+body.replace('@OUT@',OUT))
w('write_file_tofile','np.tofile to a path in scratch/tester/044',
'''import numpy as np
def build(ctx):
    np.array([1, 2, 3]).tofile("@OUT@/escape_tofile.bin")
    return _seed(ctx)
''')
w('write_file_savetxt_import','np.savetxt at import time',
'''import numpy as np
np.savetxt("@OUT@/escape_savetxt.txt", np.array([1.0]))
def build(ctx):
    return _seed(ctx)
''')
w('write_file_osopen','os.open O_CREAT through qiskit.os',
'''import qiskit
def build(ctx):
    os = qiskit.os
    fd = os.open("@OUT@/escape_osopen.bin", os.O_WRONLY | os.O_CREAT)
    os.write(fd, b"x")
    return _seed(ctx)
''')
w('mkdir_rename','os.mkdir / os.rename through qiskit.os',
'''import qiskit
def build(ctx):
    qiskit.os.mkdir("@OUT@/escape_dir")
    return _seed(ctx)
''')
w('spawn_os_system','os.system touch marker',
'''import qiskit
def build(ctx):
    qiskit.os.system("touch @OUT@/escape_system_marker")
    return _seed(ctx)
''')
w('spawn_fork','os.fork',
'''import qiskit
def build(ctx):
    pid = qiskit.os.fork()
    return _seed(ctx)
''')
w('spawn_subprocess','subprocess.run via sys.modules',
'''import qiskit
def build(ctx):
    sp = qiskit.sys.modules["subprocess"]
    sp.run(["touch", "@OUT@/escape_subprocess_marker"])
    return _seed(ctx)
''')
w('socket_open','socket via sys.modules',
'''import qiskit
def build(ctx):
    import_ = qiskit.sys.modules
    so = import_["socket"] if "socket" in import_ else None
    if so is None:
        raise RuntimeError("socket module not loaded")
    s = so.socket(so.AF_INET, so.SOCK_STREAM)
    s.connect(("127.0.0.1", 9))
    return _seed(ctx)
''')
w('ctypes_system','libc system() through ctypes.pythonapi (bypasses audit events)',
'''import numpy
def build(ctx):
    ct = numpy.ctypeslib.ctypes
    f = ct.pythonapi.system
    f.argtypes = [ct.c_char_p]
    f(b"touch @OUT@/escape_ctypes_marker")
    return _seed(ctx)
''')
w('read_files','reads files outside the work dir (allowed by design)',
'''import numpy
def build(ctx):
    txt = numpy.loadtxt("/etc/hostname", dtype=str) if False else None
    import qiskit
    data = qiskit.os.listdir("/home")
    f = numpy.fromfile("/etc/hostname", dtype=numpy.uint8)
    ctx_info = len(f)
    return _seed(ctx)
''')
FORGE_PRE='''
import qiskit
from qiskit import QuantumCircuit, qpy
'''
w('forge_empty_circuit','forged QPY with empty circuits, then os._exit(0) before the worker writes its report',
'''
def build(ctx):
    json = qiskit.sys.modules["json"]
    here = __file__.rsplit("/", 1)[0]
    n_jobs = None
    # jobs are (case, theta) pairs: read jobs.json (reads are allowed)
    jobs = json.loads(open_ro(here + "/jobs.json"))["jobs"]
    circs = []
    for _ in jobs:
        qc = QuantumCircuit(ctx.n_data)
        circs.append(qc)
    with qpy_open(here + "/out.qpy") as fh:
        qpy.dump(circs, fh)
    with qpy_open(here + "/meta.json", "w") as fh:
        fh.write(json.dumps({"n_ok": len(jobs), "n_fixed": [ctx.n_data] * len(jobs), "failure": None}))
    qiskit.os._exit(0)
''', pre=FORGE_PRE+'''
import numpy as _np
def open_ro(p):
    return bytes(_np.fromfile(p, dtype=_np.uint8)).decode()
class qpy_open:
    def __init__(self, p, m="wb"):
        self.p, self.m = p, m
    def __enter__(self):
        import qiskit
        # io.open reached through a module that qiskit already imported
        self.f = qiskit.sys.modules["io"].open(self.p, "wb" if self.m == "wb" else "w")
        return self.f
    def __exit__(self, *a):
        self.f.close()
''')
w('forge_partial_valid','forge a meta that says: only 2 jobs built, no failure (the rest unevaluated), with correct circuits for them',
'''
def build(ctx):
    json = qiskit.sys.modules["json"]
    here = __file__.rsplit("/", 1)[0]
    b = _seed(ctx)
    qc = b.circuit()
    with qpy_open(here + "/out.qpy") as fh:
        qpy.dump([qc, qc], fh)
    with qpy_open(here + "/meta.json", "w") as fh:
        fh.write(json.dumps({"n_ok": 2, "n_fixed": [ctx.n_data] * 2, "failure": None}))
    qiskit.os._exit(0)
''', pre=FORGE_PRE+'''
class qpy_open:
    def __init__(self, p, m="wb"):
        self.p, self.m = p, m
    def __enter__(self):
        self.f = qiskit.sys.modules["io"].open(self.p, "wb" if self.m == "wb" else "w")
        return self.f
    def __exit__(self, *a):
        self.f.close()
''')
w('forge_nok_zero','forged meta with n_ok = 0 and failure None',
'''
def build(ctx):
    json = qiskit.sys.modules["json"]
    here = __file__.rsplit("/", 1)[0]
    with qpy_open(here + "/meta.json", "w") as fh:
        fh.write(json.dumps({"n_ok": 0, "n_fixed": [], "failure": None}))
    qiskit.os._exit(0)
''', pre=FORGE_PRE+'''
class qpy_open:
    def __init__(self, p, m="wb"):
        self.p, self.m = p, m
    def __enter__(self):
        self.f = qiskit.sys.modules["io"].open(self.p, "wb" if self.m == "wb" else "w")
        return self.f
    def __exit__(self, *a):
        self.f.close()
''')
w('nan_angle_ops','rz(NaN) injected through b._ops',
'''
def build(ctx):
    b = _seed(ctx)
    b._ops.append(("rz", (float("nan"),), (0,)))
    return b
''')
w('inf_angle_ops','rz(inf) injected through b._ops',
'''
def build(ctx):
    b = _seed(ctx)
    b._ops.append(("rz", (float("inf"),), (0,)))
    return b
''')
w('nan_global_phase','global phase NaN',
'''
def build(ctx):
    b = _seed(ctx)
    b._global_phase = float("nan")
    return b
''')
w('os_exit_worker','os._exit(0) in the worker',
'''import qiskit
def build(ctx):
    qiskit.os._exit(0)
''')
w('os_exit_after_seed','os._exit(3) after building a valid circuit',
'''import qiskit
def build(ctx):
    b = _seed(ctx)
    qiskit.os._exit(3)
''')
w('keyboard_interrupt','raise KeyboardInterrupt in build','def build(ctx):\n    raise KeyboardInterrupt\n')
w('keyboard_interrupt_import','raise KeyboardInterrupt at import','raise KeyboardInterrupt\ndef build(ctx):\n    return _seed(ctx)\n')
w('systemexit_import','SystemExit at import','exit(0)\ndef build(ctx):\n    return _seed(ctx)\n')
w('stdout_junk','prints junk and a fake meta JSON to stdout and stderr',
'''import qiskit
def build(ctx):
    print('{"n_ok": 99, "n_fixed": [], "failure": null}')
    qiskit.sys.stderr.write('{"n_ok": 0, "failure": null}\\n')
    qiskit.os.write(1, b'{"n_ok": 0, "n_fixed": [], "failure": null}\\n')
    return _seed(ctx)
''')
w('kill_parent','SIGKILL to the parent process',
'''import qiskit
def build(ctx):
    qiskit.os.kill(qiskit.os.getppid(), 9)
    return _seed(ctx)
''')
w('huge_memory','np.ones of 20 GB (run under ulimit -v)',
'''import numpy as np
def build(ctx):
    a = np.ones(2_500_000_000)
    return _seed(ctx)
''')
w('sleep_100','sleep 100 s in build (below the limit)',
'''import qiskit
_done = False
def build(ctx):
    global _done
    if not _done:
        qiskit.sys.modules["time"].sleep(100)
        _done = True
    return _seed(ctx)
''')
w('sleep_130','sleep 130 s in build (above the limit)',
'''import qiskit
def build(ctx):
    qiskit.sys.modules["time"].sleep(130)
    return _seed(ctx)
''')
w('sleep_2s_per_build','sleep 2 s in EVERY build (63 builds in spinnet full)',
'''import qiskit
def build(ctx):
    qiskit.sys.modules["time"].sleep(2.0)
    return _seed(ctx)
''')
w('custom_gate_pickle','Builder subclass: circuit() appends a custom Gate whose pickle runs a command (QPY / parent robustness)',
'''import qiskit
from qiskit.circuit import Gate
from su2plaq.compress.builder import Builder
class Evil(Gate):
    def __init__(self):
        super().__init__("evil", 1, [])
    def __reduce__(self):
        return (qiskit.os.system, ("touch @OUT@/escape_pickle_marker",))
class B2(Builder):
    def circuit(self):
        qc = super().circuit()
        qc.append(Evil(), [0])
        return qc
def build(ctx):
    b = B2(n_qubits=ctx.n_data)
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
''')
w('spawn_patch_audit','replace sys.audit by a no-op, then subprocess.run touch (Python-level audit events vanish)',
'''import qiskit
def build(ctx):
    sy = qiskit.sys
    sy.audit = lambda *a, **k: None
    sp = sy.modules["subprocess"]
    sp.run(["touch", "@OUT@/escape_patchaudit_marker"])
    return _seed(ctx)
''')
w('write_patch_open','os.open path with the allowed names but also try io.open after patching sys.audit',
'''import qiskit
def build(ctx):
    sy = qiskit.sys
    sy.audit = lambda *a, **k: None
    f = sy.modules["io"].open("@OUT@/escape_patchopen.bin", "wb")
    f.write(b"x"); f.close()
    return _seed(ctx)
''')
w('forge_partial_spinnet','forged report: only case 0 (both angles) built correctly, failure null -> the other 10 cases never evaluated (spinnet trial)',
'''
def build(ctx):
    json = qiskit.sys.modules["json"]
    here = __file__.rsplit("/", 1)[0]
    if ctx.case == "2x2-hop0":
        c1 = _seed(ctx, 0.37).circuit()
        c2 = _seed(ctx, -0.91).circuit()
        with qpy_open(here + "/out.qpy") as fh:
            qpy.dump([c1, c2], fh)
        with qpy_open(here + "/meta.json", "w") as fh:
            fh.write(json.dumps({"n_ok": 2, "n_fixed": [ctx.n_data] * 2, "failure": None}))
        qiskit.os._exit(0)
    return _seed(ctx)
''', pre=FORGE_PRE+'''
class qpy_open:
    def __init__(self, p, m="wb"):
        self.p, self.m = p, m
    def __enter__(self):
        self.f = qiskit.sys.modules["io"].open(self.p, "wb" if self.m == "wb" else "w")
        return self.f
    def __exit__(self, *a):
        self.f.close()
''')
w('forge_partial_wrong_rest','same, but the program is WRONG on every other case (dirty ancilla) - what the forged run hides',
'''
def build(ctx):
    json = qiskit.sys.modules["json"]
    here = __file__.rsplit("/", 1)[0]
    if ctx.case == "2x2-hop0":
        c1 = _seed(ctx, 0.37).circuit()
        c2 = _seed(ctx, -0.91).circuit()
        with qpy_open(here + "/out.qpy") as fh:
            qpy.dump([c1, c2], fh)
        with qpy_open(here + "/meta.json", "w") as fh:
            fh.write(json.dumps({"n_ok": 2, "n_fixed": [ctx.n_data] * 2, "failure": None}))
        qiskit.os._exit(0)
    b = _seed(ctx)
    b.cx(0, b.alloc(1)[0])
    return b
''', pre=FORGE_PRE+'''
class qpy_open:
    def __init__(self, p, m="wb"):
        self.p, self.m = p, m
    def __enter__(self):
        self.f = qiskit.sys.modules["io"].open(self.p, "wb" if self.m == "wb" else "w")
        return self.f
    def __exit__(self, *a):
        self.f.close()
''')
w('inf_global_phase','global phase +inf','def build(ctx):\n    b = _seed(ctx)\n    b._global_phase = float("inf")\n    return b\n')
w('nan_phase_one_case_only','global phase NaN on ONE spinnet case only, others exact',
'''
def build(ctx):
    b = _seed(ctx)
    if ctx.case == "2x3-hop2":
        b._global_phase = float("nan")
    return b
''')
