import numpy as np, math
from fenc.compress import tasks
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator

T = tasks.get('twelve-hop')
def ctx(k=1, theta=0.37):
    return T.cases('full')[k].context(theta)

W = dict(x0=0, x1=1, y0=2, y1=3, qmp=4, qm=5, qj=6)
NAMES = ['x0','x1','y0','y1','qmp','qm','qj']

class Circ:
    def __init__(self, n): self.n = n; self.ops = []
    def __getattr__(self, name):
        def f(*args):
            self.ops.append((name, args)); return self
        return f
    def extend(self, other): self.ops += other.ops; return self
    def inverse(self):
        c = Circ(self.n)
        inv = {'s':'sdg','sdg':'s','t':'tdg','tdg':'t'}
        for name, args in reversed(self.ops):
            if name == 'mcrx':
                c.ops.append((name, (-args[0],) + tuple(args[1:])))
            elif name in ('rz','p','crx','crz','cp','ry','rx'):
                c.ops.append((name, (-args[0],) + tuple(args[1:])))
            else:
                c.ops.append((inv.get(name, name), args))
        return c
    def qc(self):
        qc = QuantumCircuit(self.n)
        from qiskit.circuit.library import HGate, RXGate, XGate
        for name, args in self.ops:
            if name == 'mch':
                ctrls, t, cs = args
                qc.append(HGate().control(len(ctrls), ctrl_state=cs), list(ctrls) + [t])
            elif name == 'mcrx':
                th, ctrls, t, cs = args
                qc.append(RXGate(th).control(len(ctrls), ctrl_state=cs), list(ctrls) + [t])
            elif name == 'mcx_':
                ctrls, t, cs = args
                qc.append(XGate().control(len(ctrls), ctrl_state=cs), list(ctrls) + [t])
            else:
                getattr(qc, name)(*args)
        return qc
    def U(self):
        return Operator(self.qc()).data

def bs(s, n=7):
    return ''.join(str((s >> w) & 1) for w in range(n))

def analyze(circ, c, tol=1e-9, show=True):
    n = circ.n
    U = circ.U()
    S = np.asarray(c.states); H = np.asarray(c.h)
    V = U[:, S]
    Hp = V @ H @ V.conj().T
    # components among basis states
    idx = np.where(np.abs(Hp).sum(1) > tol)[0]
    seen = set(); comps = []
    for i in idx:
        if i in seen: continue
        st = [i]; seen.add(i); comp = []
        while st:
            a = st.pop(); comp.append(a)
            for j in np.where(np.abs(Hp[a]) > tol)[0]:
                if j not in seen: seen.add(j); st.append(j)
        comps.append(sorted(comp))
    if show:
        for comp in comps:
            sub = Hp[np.ix_(comp, comp)]
            print([bs(a, n) for a in comp])
            print(np.round(sub, 4))
    return Hp, comps, V
