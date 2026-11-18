from common import *
c=ctxs()[1]
def W(b):
    b.cx(0,1); b.cx(3,2)
print("wires: 0=wx 1=Px 2=Py 3=wy 4=mp 5=m 6=j")
G,U,n=frame(c, W)
