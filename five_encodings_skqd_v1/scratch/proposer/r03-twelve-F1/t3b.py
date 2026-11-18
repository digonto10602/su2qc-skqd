from parentP import *
from z8 import smith_left, residual_ok
import time
ops=P_ops(['rccx']*5)
t0=time.time(); A,r,names=system2(ops); print(A.shape, time.time()-t0)
t0=time.time(); U,d=smith_left(A); print(time.time()-t0, sum(1 for x in d if x))
