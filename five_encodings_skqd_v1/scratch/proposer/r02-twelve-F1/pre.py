import numpy as np
from sim import *
from look import chains, lab, perm_of
from design1 import PHI,PREP
p=perm_of(PHI+PREP)
for c,nb,sg in chains():
    print('C',lab(p[c]),' leaves',[(lab(p[l]),s) for l,s in zip(nb,sg)])
iso=[int(s) for s in S if not any(abs(H[i,k])>1e-12 for i in [list(S).index(s)] for k in range(80))]
print('iso j0',sorted(lab(p[s]) for s in iso if not (s>>6)&1))
