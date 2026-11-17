import sys,time,importlib.util
spec=importlib.util.spec_from_file_location("m","scripts/m3_counts.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
from fenc import terms
step=terms.build_step("twelve",2,0.3,4.0)
t=time.time(); print(m.timed_cz(step[1].circuit,7,40), time.time()-t,flush=True)
from qiskit import QuantumCircuit
big=QuantumCircuit(14)
for _ in range(300):
    for q in range(13):
        big.cx(q,q+1); big.rz(0.1*(q+1),q+1)
t=time.time(); print(m.timed_cz(big,7,0.5)[1:], time.time()-t,flush=True)
