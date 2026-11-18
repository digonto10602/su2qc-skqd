import pickle
from frame import *
W=[("x",X1),("x",Y0),("rccx",Y0,X1,X0),("x",X1),("x",Y0),("cx",M,MP),("x",X1),("rccx",MP,X1,M),("x",X1),
   ("cx",M,X0),("rccx",QJ,X0,M),("cx",M,X0),
   ("cx",X1,Y1),("x",Y1),("cx",MP,M),("rccx",M,Y1,MP),("cx",MP,M),
   ("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
pickle.dump(W,open("W_start2.pkl","wb"))
