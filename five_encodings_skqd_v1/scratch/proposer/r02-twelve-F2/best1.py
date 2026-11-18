from frame3 import *
import pickle
W=[("cx",A1,X0),
   ("cx",M,MP),("x",X1),("ccx",X1,MP,M),("x",X1),
   ("cx",M,X0),("rccx",QJ,X0,M),("cx",M,X0),
   ("cx",X1,Y1),("x",Y1),("cx",MP,M),("ccx",Y1,M,MP),("cx",MP,M),("x",Y1),("cx",X1,Y1),
   ("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
for variant in ["a","b"]:
    W2=list(W)
    if variant=="b": W2[3]=("rccx",MP,X1,M)
    r,msg=analyse3(W2)
    print(variant,cxcount(W2),msg,r[0] if r else None, r[1] if r else None, len(r[2]) if r else None)
    if r:
        full=emit_W(W2,r[2],r[1])
        # verify with analyse (old) that the emitted W has zero-cost sign fix at end
        from frame import analyse
        print("  recheck:",analyse(full)[:3])
        pickle.dump(full,open(f"Wbest_{variant}.pkl","wb"))
