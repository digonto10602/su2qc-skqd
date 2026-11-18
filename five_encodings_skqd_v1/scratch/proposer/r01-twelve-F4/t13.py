from wb import *
import t10
def variant2(tq,tm,g):
    C=t10.variant(tq,tm,g)
    ops=C.ops
    C.ops = ops[:2]+[('cz',(3,6))]+ops[2:6]+[('z',(0,))]+ops[6:]
    return C
if __name__=='__main__':
    for tq in (0,1):
        for tm in (0,1):
            for g in ('b','c'):
                t=t10.table(variant2(tq,tm,g))
                print(tq,tm,g,sorted((bs(u,6),round(v)) for u,v in t.items()))
