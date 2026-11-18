from common import *
c=ctxs()[1]
G,U,n=frame(c, lambda b: None, show_it=False)
print(n, np.allclose(G, full_h(c,7)))
