from common import *
import time
t=time.time(); Lx=4
tot=0; mx=0; n=0
sizes=[]
for c in range(len(skqd_run._classes(Lx)[1])):
    keys, T = skqd_run._class_table(Lx, c)
    b = T.nbytes+keys.nbytes; tot += b; mx = max(mx,b); n+=1
    skqd_run._tables.clear(); skqd_run._table_bytes = 0
    if n % 5000 == 0: print(n, tot/2**20, "MiB so far", time.time()-t, "s", flush=True)
json.dump(dict(Lx=4, classes=n, total_MiB=tot/2**20, max_class_MiB=mx/2**20, seconds=time.time()-t), open("tables24.json","w"))
print("2x4 total all-class tables MiB", tot/2**20, "max", mx/2**20, "s", time.time()-t)
