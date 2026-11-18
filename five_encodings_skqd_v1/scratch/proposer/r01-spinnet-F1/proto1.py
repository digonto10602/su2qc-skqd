"""SUMMARY: prototype vertex-frame (scratch)
"""
import itertools
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator

FAMILY = "F1"
PARENT = None
USE_RCCX = False
SYM_MINUS = {"x": True}

SELF_INV = {'cx', 'h', 'x', 'z', 'cz', 'ch', 'ccx', 'ccz', 'rccx', 'swap'}


def inv(op):
    n = op[0]
    if n in SELF_INV:
        return op
    if n == 's':
        return ('sdg',) + op[1:]
    if n == 'sdg':
        return ('s',) + op[1:]
    if n == 't':
        return ('tdg',) + op[1:]
    if n == 'tdg':
        return ('t',) + op[1:]
    if n in ('rz', 'p'):
        return (n, -op[1]) + op[2:]
    raise ValueError(n)


def to_qc(ops, n):
    qc = QuantumCircuit(n)
    for op in ops:
        n_, a = op[0], op[1:]
        if n_ in ('rz', 'p'):
            getattr(qc, n_)(a[0], a[1])
        else:
            getattr(qc, n_)(*a)
    return qc


def emit(b, ops):
    for op in ops:
        n_, a = op[0], op[1:]
        if n_ in ('rz', 'p'):
            getattr(b, n_)(a[0], a[1])
        else:
            getattr(b, n_)(*a)


def ry_basis(q):
    """ops G with G Y G^dag = Z on qubit q (applied before), and its inverse."""
    pre = [('sdg', q), ('h', q)]
    return pre, [inv(o) for o in reversed(pre)]


def phase_poly(target, terms, scale):
    """exp(-i scale * sum_S c_S Z_target Z_S); terms: dict frozenset(wires)->c. Gray-greedy order."""
    ops = []
    cur = frozenset()
    rem = dict(terms)
    while rem:
        S = min(rem, key=lambda s: (len(s ^ cur), sorted(s)))
        for w in sorted(S ^ cur):
            ops.append(('cx', w, target))
        cur = S
        ops.append(('rz', 2 * scale * rem.pop(S), target))
    for w in sorted(cur):
        ops.append(('cx', w, target))
    return ops


def mc_ry(target, controls, phi):
    """Ry(phi) on target iff all controls are 1, via Y-basis phase polynomial."""
    m = len(controls)
    terms = {}
    for r in range(m + 1):
        for S in itertools.combinations(controls, r):
            terms[frozenset(S)] = (-1) ** r / 2 ** m
    pre, post = ry_basis(target)
    return pre + phase_poly(target, terms, phi / 2) + post


def walsh(f, nv):
    F = np.array(f, dtype=float)
    h = 1
    while h < len(F):
        for i in range(0, len(F), 2 * h):
            a = F[i:i + h].copy(); bb = F[i + h:i + 2 * h].copy()
            F[i:i + h] = a + bb; F[i + h:i + 2 * h] = a - bb
        h *= 2
    return F / len(F)


def best_terms(fixed, rest):
    """fixed: dict k(tuple bits over rest wires)->value. Return dict frozenset(wires)->coef minimising support."""
    nr = len(rest)
    best = None
    for size in range(0, nr + 1):
        found = []
        for V in itertools.combinations(range(nr), size):
            proj = {}
            ok = True
            for k, v in fixed.items():
                kk = tuple(k[i] for i in V)
                if kk in proj and abs(proj[kk] - v) > 1e-9:
                    ok = False; break
                proj[kk] = v
            if ok:
                found.append((V, proj))
        if found:
            for V, proj in found:
                nv = len(V)
                free = [x for x in itertools.product((0, 1), repeat=nv) if x not in proj]
                vals = sorted(set([0.0] + [round(v, 12) for v in proj.values()] + [-round(v, 12) for v in proj.values()]))
                cands = []
                if len(free) <= 4:
                    for asg in itertools.product(vals, repeat=len(free)):
                        cands.append(dict(zip(free, asg)))
                else:
                    cands.append({x: 0.0 for x in free})
                for asg in cands:
                    f = []
                    for idx in range(2 ** nv):
                        x = tuple((idx >> j) & 1 for j in range(nv))
                        f.append(proj[x] if x in proj else asg[x])
                    W = walsh(f, nv)
                    terms = {}
                    for idx in range(2 ** nv):
                        if abs(W[idx]) > 1e-12:
                            S = frozenset(rest[V[j]] for j in range(nv) if (idx >> j) & 1)
                            terms[S] = W[idx]
                    # cost: #terms*64 rotations dominate T; CX ~ path length
                    cx = cost_pp(terms)
                    score = (cx, len(terms))
                    if best is None or score < best[0]:
                        best = (score, terms)
            if size >= 0 and best is not None and size >= len(best[1]) + 2:
                break
    return best[1]


def cost_pp(terms):
    return sum(1 for o in phase_poly(-1, terms, 1.0) if o[0] == 'cx')


def ry4(q, sgn):
    return [('sdg', q), ('h', q), ('t' if sgn > 0 else 'tdg', q), ('h', q), ('s', q)]


def margolus(a, b, t):
    """Toffoli up to a real relative phase (-1 on a=1,b=0,t=1); 3 CX, 4 T."""
    return ry4(t, 1) + [('cx', b, t)] + ry4(t, 1) + [('cx', a, t)] + ry4(t, -1) + [('cx', b, t)] + ry4(t, -1)


def analyse(ctx):
    r = ctx.roles
    L = r['link']; vx = r['x']['vertex']; vy = r['y']['vertex']
    xo = [w for w in r['x']['links'] if w != L]
    yo = [w for w in r['y']['links'] if w != L]
    return L, vx, vy, xo, yo


def intertwiner_ops(ctx):
    L, vx, vy, xo, yo = analyse(ctx)
    n = ctx.n_data
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h)
    idx = {s: i for i, s in enumerate(st)}
    ops = []
    for v, oth in ((vx, xo), (vy, yo)):
        if len(oth) < 2:
            continue
        vec = None
        for i, s in enumerate(st):
            if (s >> L) & 1 and all((s >> w) & 1 for w in oth) and not (s >> v) & 1:
                s1 = s | (1 << v)
                if s1 not in idx:
                    continue
                j = idx[s1]
                for k in range(len(st)):
                    a, bb = h[i, k], h[j, k]
                    if abs(a) > 1e-12 or abs(bb) > 1e-12:
                        ratio = bb / a if abs(a) > 1e-12 else None
                        vec = (a, bb)
                        break
                if vec is not None:
                    break
        if vec is None:
            continue
        a, bb = vec
        if abs(bb) < 1e-12:
            continue
        # bright vector proportional to (a, bb) (real ratio); rotate it to |0>
        rat = bb / a
        assert abs(rat.imag) < 1e-9
        ang = np.arctan2(rat.real, 1.0)  # vector (cos, sin) ~ (1, rat)
        # Ry(phi)|0> = cos(phi/2)|0> + sin(phi/2)|1> ; want Ry(-2ang) (cos ang, sin ang) = |0>
        ops += mc_ry(v, [L] + list(oth), -2 * ang)
    return ops


def frame_ops(ctx):
    L, vx, vy, xo, yo = analyse(ctx)
    ops = intertwiner_ops(ctx)
    if SYM_MINUS.get(ctx.roles["direction"]): ops.append(("z", vx))
    for o in xo:
        ops.append(('cx', o, L))           # L := p_x = P
    w = yo[0]
    for o in xo + yo[1:]:
        ops.append(('cx', o, w))           # w := M
    # V'
    ops += [('cx', vx, vy), ('ch', vy, vx)]
    # E: Z_bx on P0 side ; X_by on P0 & M0
    ops += [('x', L), ('cz', L, vx), ('x', w)]
    ops += margolus(L, w, vy)
    ops += [('x', L), ('x', w)]
    # V'^dag
    ops += [('ch', vy, vx), ('cx', vx, vy)]
    return ops, w


def build(ctx):
    n = ctx.n_data
    L, vx, vy, xo, yo = analyse(ctx)
    fops, w = frame_ops(ctx)
    F = Operator(to_qc(fops, n)).data
    st = [int(s) for s in ctx.states]
    N = 2 ** n
    H = np.zeros((N, N), complex)
    h = np.asarray(ctx.h)
    H[np.ix_(st, st)] = h
    Hp = F @ H @ F.conj().T
    codeimg = F[:, st]
    weight = np.sum(np.abs(codeimg) ** 2, axis=1)
    rest = [q for q in range(n) if q != L]
    fixed = {}
    phases = set()
    for s in range(N):
        if (s >> L) & 1:
            continue
        s1 = s | (1 << L)
        k = tuple((s >> q) & 1 for q in rest)
        e = Hp[s1, s]
        if weight[s] > 1e-9 or weight[s1] > 1e-9:
            if abs(e) > 1e-9:
                ph = e / abs(e)
                phases.add((round(ph.real, 6), round(abs(ph.imag), 6)))
                fixed[k] = e
            else:
                fixed[k] = 0.0
    imag = any(p[1] > 0.5 for p in phases)
    assert len(set(p[1] > 0.5 for p in phases)) <= 1, phases
    fixedr = {k: (v.imag if imag else v.real) if isinstance(v, complex) else v for k, v in fixed.items()}
    terms = best_terms(fixedr, rest)
    rops = []
    if imag:
        rops += [('sdg', L), ('h', L)]
    else:
        rops += [('h', L)]
    rops += phase_poly(L, terms, ctx.theta)
    if imag:
        rops += [('h', L), ('s', L)]
    else:
        rops += [('h', L)]
    ops = fops + rops + [inv(o) for o in reversed(fops)]
    b = ctx.new_builder()
    emit(b, ops)
    return b
