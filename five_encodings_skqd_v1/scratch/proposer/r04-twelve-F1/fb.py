import time
from common import *
from qiskit.quantum_info import Operator
prog = load(ROOT + 'compress/programs/twelve-hop/F1/004-free-cs-exact-tour.py', 'p4')
prog.HINTS = []
ctx = tasks.get('twelve-hop').cases('full')[0].context(0.37)
t0 = time.time(); b = prog.build(ctx); print('fallback build', time.time() - t0)
qc = b.circuit(); print(dict(qc.count_ops()))
