from phase import *
for k in ['rccx','rccxc']:
    t=local_action2(k); print(k,{format(x,'03b')[::-1]:(format(y,'03b')[::-1],p) for x,(y,p) in t.items()})
