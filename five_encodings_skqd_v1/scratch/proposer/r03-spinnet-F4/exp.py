import math, itertools, numpy as np
import lib
from gad import gadgets
GAD=sorted(gadgets().items())
def gad_ops(gi, a, b, t):
    key,(ncz,G,order,r)=GAD[gi]
    m={'a':a,'b':b}
    ops=[('ry',r[0],t)]
    for k in range(3):
        ops.append((G[k],m[order[k]],t)); ops.append(('ry',r[k+1],t))
    return ops
def c2ry(v, L, g, a, impl):
    if impl in ('m4p','m4m'):
        a = a + (math.pi if impl=='m4p' else -math.pi); impl='m4'
    if impl=='m4n':
        a = -a; impl='m4'
    if impl=='m4':
        terms=[(frozenset(),a/4),(frozenset([L]),-a/4),(frozenset([g]),-a/4),(frozenset([L,g]),a/4)]
        return lib.mux_ops(v,'y',terms,0.5)
    if impl[0] in 'gLu':
        sg={'+':1,'-':-1}[impl[-1]]; sh=math.pi if 'p' in impl else 0.0
        aa=sg*a+sh
        if impl[0]=='u': return [('ry',aa,v)]
        c=g if impl[0]=='g' else L
        return [('ry',aa/2,v),('cx',c,v),('ry',-aa/2,v),('cx',c,v)]
    e=L if impl[1]=='L' else g
    o=g if e==L else L
    s=1 if impl[2]=='+' else -1
    # U = Ry(b4) Z^xo Ry(b3) Z^xe Ry(b2) Z^xo Ry(b1); net = b4 + (-1)^xo b3 + (-1)^(xo+xe) b2 + (-1)^xe b1
    A=[];y=[]
    for xo in (0,1):
        for xe in (0,1):
            A.append([(-1)**xe,(-1)**(xo+xe),(-1)**xo,1])
            xl = xe if e==L else xo; xg = xo if e==L else xe
            y.append(s*a*xl*xg)
    bb=np.linalg.solve(np.array(A,float),np.array(y,float))
    return [('ry',bb[0],v),('cz',o,v),('ry',bb[1],v),('cz',e,v),('ry',bb[2],v),('cz',o,v),('ry',bb[3],v)]

class Case2(lib.Case):
    def frame(self, desc):
        pe, fm, cshift, gz, bell, t, p1, p2, mk, orient, sub, perm = desc[:12]
        fs = desc[12] if len(desc) > 12 else 0
        gi = desc[13] if len(desc) > 13 else None
        c2 = desc[14] if len(desc) > 14 else ('m4','m4')
        c2 = dict(zip('xy', c2))
        PH = desc[15] if len(desc) > 15 else (0, 0, 0, 0, 0)
        kx, ky, kb, kL1, kL2 = PH
        fm = dict(zip('xy', fm))
        L = self.L
        ops = []; nq = self.n; flags = {}
        for E in 'xy':
            if fm[E] == 'anc':
                flags[E] = nq; nq += 1
                ops.append(('rccx', self.ends[E]['o'][0], self.ends[E]['o'][1], flags[E]))
        for E in 'xy':
            e = self.ends[E]
            if e['ang'] is not None:
                if E not in flags: return None
                ang = e['ang'] + 2 * math.pi * cshift
                ops += c2ry(e['v'], L, flags[E], ang, c2[E])
        for E in 'xy':
            mm = fm[E]
            if mm.startswith('xor:'):
                if mm == 'xor:flag':
                    oth = 'y' if E == 'x' else 'x'
                    if oth not in flags: return None
                    wt = flags[oth]
                else:
                    k = int(mm[4:])
                    if k >= len(self.pure): return None
                    wt = self.pure[k]
                ops.append(('rccx', self.ends[E]['o'][0], self.ends[E]['o'][1], wt))
        q = {}
        for E in 'xy':
            o = self.ends[E]['o']
            if len(o) == 2:
                ops.append(('cx', o[0], o[1])); q[E] = o[1]
            else:
                q[E] = o[0]
        oth = 'y' if pe == 'x' else 'x'
        if fm[pe] == 'pp':
            o1, o2 = self.ends[pe]['o']
            m = [1, -1, -1, 1]
            if fs:
                if fs > 3: return None
                m[0] += 2; m[fs] -= 2
            m[0] += kL1; m[3] += kL2
            ops += [('ph', m[0] % 8, L), ('cx', o1, L), ('ph', m[1] % 8, L), ('cx', o2, L),
                    ('ph', m[2] % 8, L), ('cx', o1, L), ('ph', m[3] % 8, L)]
            ops = [o for o in ops if not (o[0] == 'ph' and o[1] == 0)]
        else:
            if fs > 1: return None
            if fs: ops.append(('s', L))
            if kL1 % 8: ops.append(('ph', kL1 % 8, L))
            ops.append(('cx', q[pe], L))
            if fs: ops.append(('sdg', L))
            if kL2 % 8: ops.append(('ph', kL2 % 8, L))
        ops.append(('cx', q[pe], q[oth]))
        M = q[oth]
        vx, vy = self.vx, self.vy
        if gz & 1: ops.append(('z', vx))
        if gz & 2: ops.append(('z', vy))
        p, qq = (vx, vy) if bell == 0 else (vy, vx)
        if kx % 8: ops.append(('ph', kx % 8, vx))
        if ky % 8: ops.append(('ph', ky % 8, vy))
        ops += [('cx', p, qq)]
        if kb % 8: ops.append(('ph', kb % 8, qq))
        ops += [('ch', qq, p)]
        tw = vx if t == 'x' else vy
        X = [('x', c) for c, pol in ((L, p1), (M, p2)) if not pol]
        a_, b_ = (L, M) if orient == 0 else (M, L)
        if gi is None:
            G = [(mk, a_, b_, tw)]
        else:
            G = gad_ops(gi, a_, b_, tw)
        Mg = X + G + X
        onesd = {'czLx': [('cz', L, vx)], 'czLy': [('cz', L, vy)], 'chyx': [('ch', vy, vx)], 'chxy': [('ch', vx, vy)]}
        items = [onesd[lib.ONES[i]] for i in sub] + [Mg]
        for i in perm: ops += items[i]
        cand = sorted(set(self.btw + list(flags.values()) + self.xo + self.yo))
        return ops, nq, cand
