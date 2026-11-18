from base import *
tot=0
for k in D:
    c=case(k); t=time.time()
    (desc,sup),r=lib.choose(c)
    F=r[1]
    print(k, c.signature(), r[0], 'frameCX',lib._cx_cost(F), 'walk', r[0][0]-2*lib._cx_cost(F), desc, c.roles if False else '', round(time.time()-t,2))
    tot+=r[0][0]
print(tot)
