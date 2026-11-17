import sys
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc.terms import archive
qc, nd, no = archive.program_circuit("twelve", "r05-F2-005", 0.0, 0.1)
print(nd, no, qc.num_qubits, len(qc.data))
for i, inst in enumerate(qc.data):
    idx = [qc.find_bit(q).index for q in inst.qubits]
    if any(nd <= j < nd+no for j in idx):
        print(i, inst.operation.name, idx)
from collections import Counter
print(Counter(inst.operation.name for inst in qc.data))
