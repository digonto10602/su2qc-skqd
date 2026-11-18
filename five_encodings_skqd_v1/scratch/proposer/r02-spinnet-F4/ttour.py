import prog_dev as P, time
terms=[('xo1',), ('vx', 'vy', 'xo1'), (), ('yo1',), ('vy',), ('vx',), ('xo1', 'yo1'), ('vx', 'yo1'), ('vy', 'yo1'), ('vx', 'vy'), ('vx', 'vy', 'yo1'), ('vx', 'vy', 'xo1', 'yo1'), ('vx', 'xo1'), ('vy', 'xo1'), ('vx', 'xo1', 'yo1'), ('vy', 'xo1', 'yo1')]
ts=[frozenset(t) for t in terms]
t0=time.time(); c,o=P._tour(ts); print(c,len(o),len(ts),time.time()-t0)
cur=frozenset(); s=0
for S in o: s+=len(cur^S); cur=S
s+=len(cur); print('recount',s, set(o)==set(ts))
