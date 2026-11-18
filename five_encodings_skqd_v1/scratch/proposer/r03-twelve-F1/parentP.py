from frame import *
def P_ops(kinds):
    k=iter(kinds)
    return [('cx',6,0),('cx',0,1),('cx',4,5),('tof',0,1,6,1,4,next(k)),('cx',4,5),('cx',0,5),
            ('cx',4,3),('tof',4,0,6,1,2,next(k)),('cx',2,3),('cx',5,2),
            ('tof',0,1,1,0,5,next(k)),('tof',2,0,6,1,0,next(k)),('tof',3,1,4,1,0,next(k))]
def swapc(op):
    _,c1,p1,c2,p2,t,kind=op; return ('tof',c2,p2,c1,p1,t,kind)
