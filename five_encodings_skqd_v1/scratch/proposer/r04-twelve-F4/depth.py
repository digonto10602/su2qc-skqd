import sys, importlib.util
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import fenc.compress.tasks as T
from qiskit import transpile
from qiskit.converters import circuit_to_dag
c=T.get('twelve-hop').cases('trial')[0].context(0.37)
def depth_of(path, show=False):
    spec=importlib.util.spec_from_file_location('p',path); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
    qc=P.build(c).circuit()
    q2=transpile(qc,basis_gates=['cx','h','s','sdg','t','tdg','x','z','rz'],optimization_level=0)
    if show:
        dag=circuit_to_dag(q2)
        lp=dag.longest_path()
        from collections import Counter
        ops=[n for n in lp if hasattr(n,'op')]
        print('path len',len(ops))
        wires=Counter()
        seq=[]
        for n in ops:
            qs=[q2.find_bit(q).index for q in n.qargs]
            seq.append((n.op.name,qs))
        # compress print
        print(seq)
    return q2.depth()
if __name__=='__main__':
    for p in sys.argv[1:]: print(p, depth_of(p, show=True))
