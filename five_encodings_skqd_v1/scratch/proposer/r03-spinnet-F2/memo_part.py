

# signature -> verified hints (lm, orient, pol, tgt, variant, sign multiplier m, Walsh support labels) found
# offline by the same frame_eval; coefficients, phases, tour and end are recomputed from ctx and every entry
# is checked exactly at emission time; a miss falls back to _search.
USE_MEMO = True
MEMO = {
    'y|5|18|2,2|()|': [
        (['x', 'y'], {}, {}, {}, 15, ([], []), ['', 'x0', 'vx', 'x0+vx', 'x0+vy', 'y0+vy', 'x0+y0+vy', 'y0+vx+vy', 'x0+y0+vx+vy']),
        (['x', 'y'], {}, {}, {}, 155, ([], []), ['', 'x0', 'x0+vx', 'y0+vx', 'x0+y0+vx', 'vy', 'x0+vy', 'y0+vx+vy', 'x0+y0+vx+vy']),
    ],
    'x|6|36|2,2|()|b0,x0': [
        (['y', 'x'], {}, {}, {}, 395, ([], ['y0']), ['b0', 'b0+y0', 'b0+vx', 'x0+b0+vx', 'x0+b0+y0+vx', 'b0+vy', 'b0+y0+vy', 'x0+b0+vx+vy', 'x0+b0+y0+vx+vy']),
        (['x', 'y'], {}, {}, {}, 255, ([], []), ['b0+y0', 'x0+b0+y0', 'b0+y0+vx', 'x0+b0+y0+vx', 'b0+vy', 'x0+b0+vy', 'x0+b0+y0+vy', 'b0+vx+vy', 'x0+b0+vx+vy']),
    ],
    'x|6|36|2,2|()|b0,y0': [
        (['x', 'y'], {}, {}, {}, 395, ([], []), ['b0', 'b0+x0', 'b0+vx', 'b0+y0+vx', 'b0+x0+y0+vx', 'b0+vy', 'b0+x0+vy', 'b0+y0+vx+vy', 'b0+x0+y0+vx+vy']),
        (['y', 'x'], {}, {}, {}, 255, ([], []), ['b0', 'b0+y0', 'b0+vx', 'b0+y0+vx', 'b0+vy', 'b0+x0+vy', 'b0+x0+y0+vy', 'b0+x0+vx+vy', 'b0+x0+y0+vx+vy']),
    ],
    "x|7|78|2,3|(('y', -1),)|b0,x0": [
        (['x', 'y'], {'y': 0}, {}, {}, 436, ([], []), ['b0', 'x0+b0', 'x0+b0+y1', 'b0+vx', 'x0+b0+vx', 'b0+y1+vx', 'b0+vy', 'b0+y1+vy', 'x0+b0+y1+vy', 'x0+b0+vx+vy', 'b0+y1+vx+vy']),
        (['x', 'y'], {'y': 1}, {}, {}, 337, ([], []), ['b0', 'x0+b0+y0', 'b0+vx', 'b0+y0+vx', 'x0+b0+y0+vx', 'x0+b0+vy', 'b0+y0+vy', 'x0+b0+y0+vy', 'b0+vx+vy', 'x0+b0+vx+vy', 'b0+y0+vx+vy']),
    ],
    "x|8|156|2,3|(('y', 1),)|b0,b1,y0": [
        (['x', 'y'], {'y': 0}, {}, {}, 337, ([], []), ['b0+b1', 'b0+b1+y1', 'b0+x0+b1+y1', 'b0+b1+vx', 'b0+x0+b1+vx', 'b0+x0+b1+y1+vx', 'b0+x0+b1+vy', 'b0+b1+y1+vy', 'b0+x0+b1+vx+vy', 'b0+b1+y1+vx+vy', 'b0+x0+b1+y1+vx+vy']),
        (['x', 'y'], {'y': 0}, {}, {}, 436, ([], []), ['b0+b1', 'b0+x0+b1', 'b0+b1+y1', 'b0+b1+vx', 'b0+x0+b1+vx', 'b0+x0+b1+y1+vx', 'b0+x0+b1+vy', 'b0+b1+y1+vy', 'b0+x0+b1+y1+vy', 'b0+b1+vx+vy', 'b0+x0+b1+y1+vx+vy']),
    ],
    "x|8|156|3,2|(('x', 1),)|b0,b1,x1": [
        (['x', 'y'], {'x': 0}, {}, {}, 436, ([], []), ['x0+b0+b1', 'x0+b0+x1+b1', 'x0+b0+b1+vx', 'x0+b0+b1+y0+vx', 'x0+b0+x1+b1+y0+vx', 'x0+b0+b1+vy', 'x0+b0+x1+b1+vy', 'x0+b0+b1+y0+vy', 'x0+b0+x1+b1+vx+vy', 'x0+b0+b1+y0+vx+vy', 'x0+b0+x1+b1+y0+vx+vy']),
        (['y', 'x'], {'x': 1}, {}, {}, 337, ([], []), ['b0+x1+b1', 'x0+b0+x1+b1', 'b0+x1+b1+y0', 'b0+x1+b1+vx', 'b0+x1+b1+y0+vx', 'x0+b0+x1+b1+y0+vx', 'x0+b0+x1+b1+vy', 'b0+x1+b1+y0+vy', 'x0+b0+x1+b1+y0+vy', 'b0+x1+b1+vx+vy', 'x0+b0+x1+b1+y0+vx+vy']),
    ],
    "y|7|85|3,3|(('x', 0), ('y', -1))|": [
        (['x', 'y'], {'x': 1, 'y': 0}, {'x': 'P'}, {}, 99, (['x'], ['x0']), ['', 'x0', 'y1', 'x0+y1', 'vx', 'x0+vx', 'y1+vx', 'x0+y1+vx', 'vy', 'x0+vy', 'y1+vy', 'x0+y1+vy', 'vx+vy', 'x0+vx+vy', 'y1+vx+vy', 'x0+y1+vx+vy']),
        (['x', 'y'], {'x': 1, 'y': 1}, {'x': 'P'}, {}, 198, (['x'], ['x1']), ['', 'x0', 'y0', 'x0+y0', 'vx', 'x0+vx', 'y0+vx', 'x0+y0+vx', 'vy', 'x0+vy', 'y0+vy', 'x0+y0+vy', 'vx+vy', 'x0+vx+vy', 'y0+vx+vy', 'x0+y0+vx+vy']),
    ],
    "x|7|78|3,2|(('x', 0),)|b0,y0": [
        (['x', 'y'], {'x': 0}, {'x': 'P'}, {}, 436, (['x'], []), ['b0', 'b0+y0', 'b0+x1+y0', 'b0+vx', 'b0+x1+vx', 'b0+x1+y0+vx', 'b0+x1+vy', 'b0+y0+vy', 'b0+x1+y0+vy', 'b0+vx+vy', 'b0+x1+vx+vy']),
        (['x', 'y'], {'x': 0}, {'x': 'P'}, {}, 337, (['x'], []), ['b0', 'b0+x1', 'b0+y0', 'b0+x1+vx', 'b0+y0+vx', 'b0+x1+y0+vx', 'b0+y0+vy', 'b0+x1+y0+vy', 'b0+vx+vy', 'b0+x1+vx+vy', 'b0+x1+y0+vx+vy']),
    ],
    "x|9|340|3,3|(('x', 0), ('y', 1))|b0,b1,y0": [
        (['x', 'y'], {'x': 0, 'y': 1}, {'x': 'P'}, {}, 436, (['x'], []), ['b0+b1', 'b0+x1+b1', 'b0+b1+y0', 'b0+x1+b1+y0', 'b0+b1+vx', 'b0+x1+b1+vx', 'b0+b1+y0+vx', 'b0+x1+b1+y0+vx', 'b0+b1+vy', 'b0+x1+b1+vy', 'b0+b1+y0+vy', 'b0+x1+b1+y0+vy', 'b0+b1+vx+vy', 'b0+x1+b1+vx+vy', 'b0+b1+y0+vx+vy', 'b0+x1+b1+y0+vx+vy']),
        (['x', 'y'], {'x': 0, 'y': 0}, {'x': 'P'}, {}, 438, (['x'], []), ['b0+b1', 'b0+x1+b1', 'b0+b1+y1', 'b0+x1+b1+y1', 'b0+b1+vx', 'b0+x1+b1+vx', 'b0+b1+y1+vx', 'b0+x1+b1+y1+vx', 'b0+b1+vy', 'b0+x1+b1+vy', 'b0+b1+y1+vy', 'b0+x1+b1+y1+vy', 'b0+b1+vx+vy', 'b0+x1+b1+vx+vy', 'b0+b1+y1+vx+vy', 'b0+x1+b1+y1+vx+vy']),
    ],
    "x|9|340|3,3|(('x', 1), ('y', -1))|b0,b1,x1": [
        (['x', 'y'], {'x': 0, 'y': 0}, {}, {}, 337, ([], []), ['x0+b0+b1', 'x0+b0+x1+b1', 'x0+b0+b1+y1', 'x0+b0+x1+b1+y1', 'x0+b0+b1+vx', 'x0+b0+x1+b1+vx', 'x0+b0+b1+y1+vx', 'x0+b0+x1+b1+y1+vx', 'x0+b0+b1+vy', 'x0+b0+x1+b1+vy', 'x0+b0+b1+y1+vy', 'x0+b0+x1+b1+y1+vy', 'x0+b0+b1+vx+vy', 'x0+b0+x1+b1+vx+vy', 'x0+b0+b1+y1+vx+vy', 'x0+b0+x1+b1+y1+vx+vy']),
        (['x', 'y'], {'x': 0, 'y': 1}, {}, {}, 436, ([], []), ['x0+b0+b1', 'x0+b0+x1+b1', 'x0+b0+b1+y0', 'x0+b0+x1+b1+y0', 'x0+b0+b1+vx', 'x0+b0+x1+b1+vx', 'x0+b0+b1+y0+vx', 'x0+b0+x1+b1+y0+vx', 'x0+b0+b1+vy', 'x0+b0+x1+b1+vy', 'x0+b0+b1+y0+vy', 'x0+b0+x1+b1+y0+vy', 'x0+b0+b1+vx+vy', 'x0+b0+x1+b1+vx+vy', 'x0+b0+b1+y0+vx+vy', 'x0+b0+x1+b1+y0+vx+vy']),
    ],
}
