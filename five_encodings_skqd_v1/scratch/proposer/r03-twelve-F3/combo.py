import sys
sys.path.insert(0,'scratch/proposer/r02-twelve-F3')
import rel4
for combo in [(3,3,3,3,3,2),(3,3,3,3,3,1),(3,3,0,3,3,2),(0,3,3,3,3,2),(0,3,0,3,3,2)]:
    r=rel4.analyze_combo(combo)
    print(combo, None if r is None else (r[0], r[1]), flush=True)
