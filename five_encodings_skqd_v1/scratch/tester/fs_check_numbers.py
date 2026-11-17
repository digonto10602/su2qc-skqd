import json, sys, time
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc, fenc.ks as ks
t=time.time(); o=ks.full_space_check(2); o["wall_s"]=time.time()-t; o["commit"]="44571a3f+uncommitted"
print(o); json.dump(o,open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/fs_check_numbers.json","w"),indent=1)
