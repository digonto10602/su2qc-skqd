exec(open('s2.py').read().split("t0=time.time()")[0])
sfr = [("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ), ("x", MP), ("rccx", M, MP, QJ), ("x", MP)]
V=app(base,sfr)
print(check_s(V))
# W-frame then x-diag + ch + parent-like tail
V=app(base,WB+[('s',X0),('h',X0),('sdg',M),('ch',QJ,M)])
Vs=V; import numpy as np
from strongvec import strong_vecs
