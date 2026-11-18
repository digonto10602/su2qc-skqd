from tsp import tsp
sup = [2, 6, 7, 18, 22, 23, 32, 38, 39, 48, 54, 55, 67, 83, 97, 113]
print('closed via 0', tsp(sup, True)[0], 'open from 0', tsp(sup, False)[0])
sh = [m ^ 4 for m in sup]
print('closed via 4 (both strays)', tsp(sh, True))
# path 0 -> ... -> 4 : open path from 0 that ends at 4: add 4 as node? compute cycle through sup+{4} minus edge (4,0)
print('0..4 path: closed tour through sup+[4]')
c, p = tsp(sup + [4], True); print(c, p)
