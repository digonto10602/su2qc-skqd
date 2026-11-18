import sys, itertools, time
sys.path.insert(0,'scratch/proposer/r02-twelve-F3')
import rel1, rel4
def rel4b(b, a, c, t):
    b.h(t); b.tdg(t); b.cx(a, t); b.t(t); b.cx(c, t); b.tdg(t); b.cx(a, t); b.t(t); b.cx(c, t); b.h(t)
def emit_op(b, it, var):
    nm = it[0]
    if nm == 'cx': b.cx(it[1], it[2]); return
    if nm == 'z': b.z(it[1]); return
    _, a, pa, c, pc, t = it
    if not pa: b.x(a)
    if not pc: b.x(c)
    if var == 0: f = lambda: b.ccx(a, c, t)
    elif var == 1: f = lambda: b.rccx(a, c, t)
    elif var == 2: f = lambda: b.rccx(c, a, t)
    elif var == 3: f = lambda: rel1.rel4(b, a, c, t)
    elif var == 4: f = lambda: rel4b(b, a, c, t)
    if nm == 'rccx': b.rccx(a, c, t)
    elif nm == 'cch':
        b.sdg(t); b.h(t); b.t(t); b.h(t); b.s(t)
        f()
        b.sdg(t); b.h(t); b.tdg(t); b.h(t); b.s(t)
    else: f()
    if not pa: b.x(a)
    if not pc: b.x(c)
rel4.emit_op = emit_op
mode=sys.argv[1]
if mode=='zero':
    combos=[c+(l,) for c in itertools.product([3,4],repeat=5) for l in [1,2,3,4]]
else:
    combos=[]
    for k in range(5):
        for c in itertools.product([3,4],repeat=4):
            cc=list(c); cc.insert(k,0)
            for l in [1,2,3,4]: combos.append(tuple(cc)+(l,))
cost={0:6,1:3,2:3,3:4,4:4}
for combo in combos:
    t=time.time()
    r=rel4.analyze_combo(combo)
    print(combo, sum(cost[x] for x in combo), None if r is None else (r[0], r[1]), round(time.time()-t,1), flush=True)
