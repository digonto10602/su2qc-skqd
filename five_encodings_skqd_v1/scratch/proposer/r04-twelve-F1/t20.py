from gmodel import *
base = pivot_table(frame_V(an_fin)); print('base ok', base is not None)
free = []
for i in range(len(S)):
    g = an_fin.copy(); g[i] ^= 1
    if pivot_table(frame_V(g)) is not None: free.append(i)
print('codes where g may differ from an (single flips)', len(free), [format(int(fin[i]), '07b')[::-1] for i in free])
np.save('fin.npy', fin); np.save('free.npy', np.array(free))
