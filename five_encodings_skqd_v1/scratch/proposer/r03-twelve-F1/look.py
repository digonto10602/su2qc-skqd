from parentP import *
ops=P_ops(['ccx']*5)
pos,ph=trace(ops)
fin=pos[-1]
def lab(s): return ''.join(str((s>>w)&1) for w in range(7))
print('x0x1y0y1 w4w5w6  (orig -> after P)')
for comp in COMPS:
    print(' | '.join(f"{lab(S[s])}->{lab(fin[s])}{'*' if s in CENT else ''}" for s in comp))
iso=[s for s in range(N) if not any(s in c for c in COMPS)]
print('isolated:', ' '.join(lab(fin[s]) for s in iso))
