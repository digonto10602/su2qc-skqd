import json, glob, sys
SP = sys.argv[1]; out = sys.argv[2]
hdr = '''"""SUMMARY: vertex frame W (clean or dirty flag Margolus per 3-valent end, flag-controlled intertwiner Ry, shared-parity P = L xor q and M = q_x xor q_y in place, V = CX.CH, CZ(P,v), real Margolus Toffoli on (L, M) with the side read from L, CH tail) maps every bright pair onto an L-flip; R = H_L . Walsh phase polynomial (OMP/IRLS + support local search, Held-Karp parity walk) . H_L; per-case frame options from an offline search used as verified hints, general fallback.
DISCOVERY: the q-parity of a 3-valent end can be computed in place on one of its links (CX(o2,o1)) and then serve both P = L xor q (one CX into L) and M (CX of the other end's links into the same wire): 1 CX per frame side less than computing P and M separately (2x3-hop3 54 -> 52, 2x3-hop5 42 -> 40).
DISCOVERY: at 2-valent links the P = L xor q_x wire is not needed: a Margolus on (not L, not M) aligns the bright pair on the bright side when q = 0 and on the partner side when q = 1, so the frame is 6 CX (M, CX.CH, Margolus); the walk then needs 12 CX instead of 10, so the 2-valent total stays 24 (26 with a between wire).
DISCOVERY: frames ending in a gate that targets L (or any diagonal gate on non-L wires) commute with X_L (x) D and can be dropped; dropping the last CX of the flag-controlled intertwiner Ry (residual CZ) never gave a valid frame.
"""
import itertools
import numpy as np

FAMILY = "F1"
PARENT = "001"
'''
eng = open(SP + '/engpart.py').read()
eng = eng.replace('import itertools\nimport numpy as np\n', '', 1)
s1 = open(SP + '/s1part.py').read()
bp = open(SP + '/buildpart.py').read()
hints = {}
import os
keys = sorted(set(f[5:-5] for f in glob.glob('res5_*.json')))
for key in keys:
    d = []
    for pref in ('res5_', 'res6_', 'res7_'):
        if os.path.exists(pref + key + '.json'):
            d += json.load(open(pref + key + '.json'))
    d.sort(key=lambda x: (x[0], x[1]))
    best = min(x[0] for x in d)
    hs = []
    for x in d:
        if x[0] <= best and len(hs) < 3:
            hs.append(x[-1])
    hints[key] = hs
hl = "HINTS = {\n" + "".join("    %r: [%s],\n" % (k, ", ".join(v)) for k, v in sorted(hints.items())) + "}\n"
bp = bp.replace("HINTS = {}\n", hl)
open(out, 'w').write(hdr + eng + "\n\n" + s1 + bp)
