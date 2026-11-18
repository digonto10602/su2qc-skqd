import numpy as np, math, cmath, sys, importlib.util
from scipy.linalg import expm
sys.path.insert(0, '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import fenc.compress.tasks as T
from qiskit.circuit.library import RCCXGate
from qiskit.quantum_info import Operator
RCCX = Operator(RCCXGate()).data.reshape(2,2,2,2,2,2)  # out(t,c2,c1) in(t,c2,c1) big-endian index
H = np.array([[1,1],[1,-1]])/math.sqrt(2)
G1 = {'x':np.array([[0,1],[1,0]]),'z':np.diag([1,-1]),'s':np.diag([1,1j]),'sdg':np.diag([1,-1j]),
      't':np.diag([1,cmath.exp(1j*math.pi/4)]),'tdg':np.diag([1,cmath.exp(-1j*math.pi/4)]),'h':H}
CXC = {'cx':(1,0),'ccx':(2,0),'cz':(1,1),'ccz':(2,1),'ch':(1,2)}
def rz(t): return np.diag([cmath.exp(-1j*t/2), cmath.exp(1j*t/2)])
def rx(t): return np.array([[math.cos(t/2), -1j*math.sin(t/2)],[-1j*math.sin(t/2), math.cos(t/2)]])
class Sim:
    def __init__(self, nq, states):
        self.n = nq
        self.psi = np.zeros((2**nq, len(states)), complex)
        for k,s in enumerate(states): self.psi[s,k] = 1
        self.psi = self.psi.reshape((2,)*nq+(len(states),))
    def ax(self, q): return self.n-1-q
    def g1(self, M, q):
        a = self.ax(q)
        self.psi = np.moveaxis(np.tensordot(M, self.psi, axes=([1],[a])), 0, a)
    def ctrl1(self, M, cs, t):
        # apply M on t where all cs are 1
        idx = [slice(None)]*(self.n+1)
        for c in cs: idx[self.ax(c)] = 1
        idx = tuple(idx)
        sub = self.psi[idx]
        # target axis in sub: count removed axes before
        a = self.ax(t); a2 = a - sum(1 for c in cs if self.ax(c) < a)
        sub = np.moveaxis(np.tensordot(M, sub, axes=([1],[a2])), 0, a2)
        self.psi[idx] = sub
    def rccx(self, c1, c2, t):
        n=self.n; ax=[self.ax(t), self.ax(c2), self.ax(c1)]
        p = np.moveaxis(self.psi, ax, [0,1,2])
        p = np.tensordot(RCCX, p, axes=([3,4,5],[0,1,2]))
        self.psi = np.moveaxis(p, [0,1,2], ax)
    def op(self, o):
        k=o[0]
        if k in G1: self.g1(G1[k], o[1])
        elif k=='rz': self.g1(rz(o[1]), o[2])
        elif k=='rx': self.g1(rx(o[1]), o[2])
        elif k=='p': self.g1(np.diag([1,cmath.exp(1j*o[1])]), o[2])
        elif k=='cx': self.ctrl1(G1['x'], [o[1]], o[2])
        elif k=='cz': self.ctrl1(G1['z'], [o[1]], o[2])
        elif k=='ch': self.ctrl1(H, [o[1]], o[2])
        elif k=='ccx': self.ctrl1(G1['x'], [o[1],o[2]], o[3])
        elif k=='ccz': self.ctrl1(G1['z'], [o[1],o[2]], o[3])
        elif k=='cs': self.ctrl1(G1['s'], [o[1]], o[2])
        elif k=='csdg': self.ctrl1(G1['sdg'], [o[1]], o[2])
        elif k=='cp': self.ctrl1(np.diag([1,cmath.exp(1j*o[1])]), [o[2]], o[3])
        elif k=='crx': self.ctrl1(rx(o[1]), [o[2]], o[3])
        elif k=='rccx': self.rccx(*o[1:])
        elif k=='swap':
            a,b=self.ax(o[1]),self.ax(o[2]); self.psi=np.swapaxes(self.psi,a,b)
        else: raise ValueError(o)
    def run(self, ops):
        for o in ops: self.op(o)
        return self
    def mat(self):
        return self.psi.reshape(2**self.n, -1)
def ctxs(mode='full', theta=0.37):
    return [c.context(theta) for c in T.get('twelve-hop').cases(mode)]
def check(ops, nq, ctx, verbose=False):
    st = list(ctx.states)
    s = Sim(nq, st).run(ops); M = s.mat()
    tgt = expm(-1j*ctx.theta*ctx.h)
    V = M[st,:]
    leak = np.linalg.norm(M)**2 - np.linalg.norm(V)**2
    k = np.argmax(np.abs(tgt)); i,j = np.unravel_index(k, tgt.shape)
    ph = V[i,j]/tgt[i,j]; ph/=abs(ph)
    err = np.abs(V - ph*tgt).max()
    return err, leak
def cxcount(ops):
    c={'cx':1,'cz':1,'ch':1,'ccx':6,'ccz':6,'rccx':3,'cs':2,'csdg':2,'cp':2,'crx':2,'swap':3}
    return sum(c.get(o[0],0) for o in ops)
