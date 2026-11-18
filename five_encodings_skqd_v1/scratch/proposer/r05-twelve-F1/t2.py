from common import *
ctx = ctxs()[0]
b = P4.build(ctx)
qc = b.circuit()
print(dict(qc.count_ops()), qc.depth())
print([m for m in dir(b) if not m.startswith('__')])
from qiskit import transpile
