from common import *
import importlib.util,sys
spec=importlib.util.spec_from_file_location('p',sys.argv[1]); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for c in TASK.cases('full'):
    if c.key!=sys.argv[2]: continue
    ctx=c.context(0.37); b=m.build(ctx); qc=b.circuit()
    print(ctx.roles)
    for ins in qc.data:
        print(ins.operation.name, [qc.find_bit(q).index for q in ins.qubits], [round(float(p),4) for p in ins.operation.params])
