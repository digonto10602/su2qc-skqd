import math, time
from fenc import counts
from su2plaq.metrics.cliffordt import pygridsynth_tcount as tc
t=time.time()
for phi in (0.37*0.75, -0.91*0.375, 0.123*0.75*2, 1.7*0.75):
    row=[tc(phi + k*math.pi/4, 1e-6) for k in range(8)]
    rowm=[tc(-phi + k*math.pi/4, 1e-6) for k in range(8)]
    print(round(phi,4), row, rowm)
print(time.time()-t)
from qiskit.circuit.library import RCCXGate
import numpy as np
from qiskit.quantum_info import Operator
print(np.allclose(Operator(RCCXGate()).data @ Operator(RCCXGate()).data, np.eye(8)))
print(np.round(Operator(RCCXGate()).data,3).diagonal())
