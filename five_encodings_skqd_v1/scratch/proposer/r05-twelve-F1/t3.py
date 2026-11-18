from common import *
from lower import lower
ctx = ctxs()[0]
b = P4.build(ctx)
qc = lower(b.circuit())
print(dict(qc.count_ops()), qc.depth())
