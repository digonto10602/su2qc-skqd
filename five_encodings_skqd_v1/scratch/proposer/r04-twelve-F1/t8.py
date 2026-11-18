from gtsp import *
import time
# parent support in 6-bit (w0,w1,w2,w4,w5,an)?? -> convert from earlier 7-bit masks (bits 0..5 = w0..w5, bit 6 = an)
sup = [2, 6, 7, 18, 22, 23, 32, 38, 39, 48, 54, 55, 67, 83, 97, 113]
I = [1 << i for i in range(7)]
t0 = time.time()
print('identity only', gtsp(sup, [I], [[0]]), time.time() - t0)
best = []
for a in range(7):
    for b in range(7):
        if a == b: continue
        F = list(I); F[b] = I[b] ^ I[a]
        c = gtsp(sup, [I, F], [[0, 1], [1, 0]])
        best.append((c, a, b))
best.sort(); print(best[:10], time.time() - t0)
