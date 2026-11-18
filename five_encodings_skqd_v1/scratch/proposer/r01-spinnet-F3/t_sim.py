import sys; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from sim import *
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
rng=np.random.default_rng(1)
n=4
circ=[('h',(0,)),('cx',(0,2)),('ch',(3,1)),('rccx',(2,0,3)),('ccx',(1,3,0)),('cz',(2,1)),('ry',(2,),0.3),('cry',(0,3),0.7),('s',(1,)),('swap',(0,3)),('mcry',(0,1,2,3),0.4)]
qc=QuantumCircuit(n)
for g in circ:
    nm=g[0]
    if nm=='mcry': 
        from qiskit.circuit.library import RYGate
        qc.append(RYGate(g[2]).control(3),list(g[1]))
    elif len(g)==3: getattr(qc,nm)(g[2],*g[1])
    else: getattr(qc,nm)(*g[1])
U=Operator(qc).data
M=run(circ,n,np.eye(2**n,dtype=complex))
print(np.abs(U-M).max())
M2=run(inv(circ),n,M); print(np.abs(M2-np.eye(2**n)).max())
