"""generate a program file from a weak-frame solution"""
import sys, pprint
PH={1:["t"],2:["s"],3:["s","t"],4:["z"],5:["z","t"],6:["sdg"],7:["tdg"]}
def flat_w(wops, phases, endcz):
    """wops: atomic ops (incl rccx/mrg/ccx/cx/x); phases: {(t,wire):v} t = position after t ops"""
    out=[]
    def addph(t):
        for (tt,w),v in sorted(phases.items()):
            if tt==t:
                for g in PH[v%8]: out.append((g,w))
    addph(0)
    for i,o in enumerate(wops):
        out.append(o); addph(i+1)
    for a,b in endcz: out.append(("cz",a,b))
    return out
TEMPLATE='''"""SUMMARY: {summary}
{disc}"""
import math
FAMILY = "F4"
PARENT = "001"
X0, X1, Y0, Y1, MP, M, QJ = range(7)
INV = {{"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}}
def _ry(sign, q):
    return [("sdg", q), ("h", q), ("t" if sign > 0 else "tdg", q), ("h", q), ("s", q)]
def _lower(ops):
    out = []
    for o in ops:
        if o[0] == "mrg":
            c1, c2, t = o[1:]
            out += _ry(1, t) + [("cx", c2, t)] + _ry(1, t) + [("cx", c1, t)] + _ry(-1, t) + [("cx", c2, t)] + _ry(-1, t)
        else:
            out.append(o)
    return out
def _inv(ops):
    out = []
    for o in reversed(ops):
        k = o[0]
        if k in INV: out.append((INV[k],) + o[1:])
        elif k in ("rz", "p", "cp"): out.append((k, -o[1]) + o[2:])
        else: out.append(o)
    return out
def _mux(target, controls, fn):
    k = len(controls); n = 2 ** k
    phi = [fn(tuple((i >> j) & 1 for j in range(k))) for i in range(n)]
    a = [sum(phi[i] * (-1) ** bin(i & s).count("1") for i in range(n)) / n for s in range(n)]
    ops = [("rz", a[0], target)]; cur = 0
    for s in [i ^ (i >> 1) for i in range(1, n)] + [0]:
        j = (s ^ cur).bit_length() - 1
        ops.append(("cx", controls[j], target)); cur = s
        if s: ops.append(("rz", a[s], target))
    return ops
def _emit(b, ops):
    for o in ops:
        k = o[0]
        if k in ("rz", "p"): getattr(b, k)(o[1], o[2])
        elif k == "cp": b.cp(o[1], o[2], o[3])
        else: getattr(b, k)(*o[1:])
TAU = [("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
WFRAME = {wframe}
WD = {wd}
WCELLS = {wcells}
WCTRL = {wctrl}
def _ops(th, A1, A2, A3):
    sub = lambda ops: [tuple({{"A1": A1, "A2": A2, "A3": A3}}.get(x, x) if isinstance(x, str) and x.startswith("A") else x for x in o) for o in ops]
    flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
    sflag = [("rccx", A2, Y0, A3)]
    sfr = [("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ), ("x", MP), ("rccx", M, MP, QJ), ("x", MP)]
    strong = sfr + [("s", M), ("h", M)] + _mux(M, [X0, QJ, A3], lambda c: -2 * th if c == (0, 0, 1) else 0.0) + [("h", M), ("sdg", M)] + _inv(sfr)
    wk = _lower(sub(WFRAME)) + [("ch", QJ, WD)]
    ctrl = [{{"A1": A1, "A2": A2}}.get(c, c) for c in WCTRL]
    rot = [("h", QJ)] + _mux(QJ, ctrl, lambda c: th * WCELLS.get(c, 0)) + [("h", QJ)]
    pre = TAU + flags
    return pre + sflag + strong + sflag + wk + rot + _inv(wk) + _inv(pre)
def build(ctx):
    b = ctx.new_builder()
    A1, A2, A3 = b.alloc(3)
    phi = math.atan2(ctx.eta.imag, ctx.eta.real)
    b.p(-phi, X0); b.p(-phi, X1)
    _emit(b, _ops(float(ctx.theta), A1, A2, A3))
    b.p(phi, X0); b.p(phi, X1)
    b.free([A1, A2, A3])
    return b
'''
def write(path, wframe, wd, wcells, wctrl, summary, disc=""):
    open(path,"w").write(TEMPLATE.format(summary=summary,disc=disc,wframe=pprint.pformat(wframe,width=110),wd=wd,wcells=repr(wcells),wctrl=repr(wctrl)))
