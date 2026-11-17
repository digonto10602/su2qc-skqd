import sys, subprocess, time, resource, json, os
enc, L, core = sys.argv[1], sys.argv[2], sys.argv[3]
R="/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1"
cmd=["taskset","-c",core,"python",f"{R}/scripts/m4_counts.py","--only",f"{enc},{L}","--what","all","--out",f"{R}/scratch/tester/027/out","--general-dir",f"{R}/results/counts"]
t=time.time()
log=open(f"{R}/scratch/tester/027/log_{enc}_{L}.log","w")
rc=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,cwd=R).returncode
ru=resource.getrusage(resource.RUSAGE_CHILDREN)
json.dump({"enc":enc,"L":int(L),"rc":rc,"wall_s":round(time.time()-t,1),"maxrss_GiB":round(ru.ru_maxrss/2**20,2),"core":core,"cmd":cmd},open(f"{R}/scratch/tester/027/time_{enc}_{L}.json","w"))
