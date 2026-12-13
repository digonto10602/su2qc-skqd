# Level after round 0

Source: `compress_h/levels/assembly-r00.json`; rules from `compress_h/lean_rules.json` (build log sha256 `e71158a899fdcbdc2f639018839f767b42e69d828bd004f56eb7c84ddc3b052f`).  Every number below is read from `compress_h/levels/round-00.json`.

Round 0 against the H3 baseline (`results/h/circuits/gate_counts.json`): PASS (56 of 56 units equal).

## 1. Level table

| encoding | unit | key before | key after | -ln P0 after (H2-2 / Helios-1) | pieces | X1 | valid |
|---|---|---|---|---|---|---|---|
| dupflux | U1 2x3 HD | [687, None, None] | [687, 537, 735] | 0.9109 / 1.4913 | 1 | 7.69e-13 | True |
| dupflux | U1 2x3 HPD | [859, None, None] | [859, 610, 899] | 1.1370 / 1.8626 | 1 | 9.54e-13 | True |
| dupflux | U1 2x4 HD | [1107, None, None] | [1107, 809, 1258] | 1.4693 / 2.4139 | 1 | 2.62e-12 | True |
| dupflux | U1 2x4 HPD | [1480, None, None] | [1480, 947, 1606] | 1.9573 / 3.2124 | 1 | 6.05e-12 | True |
| dupflux | U2 2x3 HD | n/a | [1374, 942, 1470] | 1.8257 / 2.9956 | 1 | 1.69e-12 | True |
| dupflux | U2 2x3 HPD | n/a | [1718, 1220, 1798] | 2.2754 / 3.7356 | 1 | 2.02e-12 | True |
| dupflux | U2 2x4 HD | n/a | [2214, 1286, 2516] | 2.9418 / 4.8308 | 1 | 4.7e-12 | True |
| dupflux | U2 2x4 HPD | n/a | [2960, 1840, 3212] | 3.9176 / 6.4403 | 1 | 1.22e-11 | True |
| dupflux | U3 2x3 B0 HD L=1 | [687, None, None] | [687, 537, 738] | 0.9119 / 1.4923 | 1 | 8.01e-13 | True |
| dupflux | U3 2x3 B0 HPD L=1 | [859, None, None] | [859, 610, 902] | 1.1372 / 1.8628 | 1 | 9.4e-13 | True |
| dupflux | U3 2x3 B1 HD L=1 | [691, None, None] | [691, 537, 744] | 0.9185 / 1.5078 | 1 | 7.68e-13 | True |
| dupflux | U3 2x3 B1 HPD L=1 | [863, None, None] | [863, 610, 908] | 1.1440 / 1.8784 | 1 | 9.47e-13 | True |
| dupflux | U3 2x4 B0 HD L=1 | [1107, None, None] | [1107, 809, 1262] | 1.4711 / 2.4156 | 1 | 1.3e-12 | True |
| dupflux | U3 2x4 B0 HPD L=1 | [1480, None, None] | [1480, 947, 1610] | 1.9580 / 3.2130 | 1 | 3.99e-12 | True |
| dupflux | U3 2x4 B1 HD L=1 | [1114, None, None] | [1114, 809, 1268] | 1.4779 / 2.4222 | 1 | 1.29e-12 | True |
| dupflux | U3 2x4 B1 HPD L=1 | [1487, None, None] | [1487, 947, 1616] | 1.9691 / 3.2364 | 1 | 4.37e-12 | True |
| dupflux | U4 2x3 B0 HD L=2 | [1374, None, None] | [1374, 942, 1473] | 1.8256 / 2.9954 | 2 | 1.52e-12 | True |
| dupflux | U4 2x3 B0 HD L=3 | [2061, None, None] | [2061, 1347, 2208] | 2.7398 / 4.4991 | 2 | 2.3e-12 | True |
| dupflux | U4 2x3 B0 HPD L=2 | [1718, None, None] | [1718, 1220, 1801] | 2.2770 / 3.7371 | 2 | 1.89e-12 | True |
| dupflux | U4 2x3 B0 HPD L=3 | [2577, None, None] | [2577, 1830, 2700] | 3.4141 / 5.6088 | 2 | 3.68e-12 | True |
| dupflux | U4 2x3 B1 HD L=2 | [1378, None, None] | [1378, 942, 1479] | 1.8299 / 2.9996 | 2 | 1.53e-12 | True |
| dupflux | U4 2x3 B1 HD L=3 | [2065, None, None] | [2065, 1347, 2214] | 2.7450 / 4.5041 | 2 | 2.29e-12 | True |
| dupflux | U4 2x3 B1 HPD L=2 | [1722, None, None] | [1722, 1220, 1807] | 2.2827 / 3.7517 | 2 | 1.9e-12 | True |
| dupflux | U4 2x3 B1 HPD L=3 | [2581, None, None] | [2581, 1830, 2706] | 3.4224 / 5.6259 | 2 | 2.83e-12 | True |
| dupflux | U4 2x4 B0 HD L=2 | [2214, None, None] | [2214, 1286, 2520] | 2.9400 / 4.8291 | 2 | 4.44e-12 | True |
| dupflux | U4 2x4 B0 HD L=3 | [3321, None, None] | [3321, 1763, 3778] | 4.4099 / 7.2436 | 2 | 3.9e-12 | True |
| dupflux | U4 2x4 B0 HPD L=2 | [2960, None, None] | [2960, 1840, 3216] | 3.9196 / 6.4423 | 2 | 1.01e-11 | True |
| dupflux | U4 2x4 B0 HPD L=3 | [4440, None, None] | [4440, 2733, 4822] | 5.8791 / 9.6694 | 2 | 5e-12 | True |
| dupflux | U4 2x4 B1 HD L=2 | [2221, None, None] | [2221, 1286, 2526] | 2.9489 / 4.8376 | 2 | 2.57e-12 | True |
| dupflux | U4 2x4 B1 HD L=3 | [3328, None, None] | [3328, 1763, 3784] | 4.4184 / 7.2517 | 2 | 4.07e-12 | True |
| dupflux | U4 2x4 B1 HPD L=2 | [2967, None, None] | [2967, 1840, 3222] | 3.9288 / 6.4510 | 2 | 5.83e-12 | True |
| dupflux | U4 2x4 B1 HPD L=3 | [4447, None, None] | [4447, 2733, 4828] | 5.8886 / 9.6785 | 2 | 5.16e-12 | True |
| spinnet | U1 2x3 HD | [301, None, None] | [301, 201, 534] | 0.4015 / 0.6586 | 1 | 5.94e-13 | True |
| spinnet | U1 2x3 HPD | [511, None, None] | [511, 354, 902] | 0.6802 / 1.1157 | 1 | 9.89e-13 | True |
| spinnet | U1 2x4 HD | [498, None, None] | [498, 316, 885] | 0.6618 / 1.0800 | 1 | 9.82e-13 | True |
| spinnet | U1 2x4 HPD | [883, None, None] | [883, 576, 1565] | 1.1819 / 1.9625 | 1 | 4.98e-12 | True |
| spinnet | U2 2x3 HD | n/a | [602, 399, 1068] | 0.8028 / 1.3171 | 1 | 1.23e-12 | True |
| spinnet | U2 2x3 HPD | n/a | [1022, 705, 1804] | 1.3600 / 2.2311 | 1 | 1.99e-12 | True |
| spinnet | U2 2x4 HD | n/a | [996, 624, 1770] | 1.3257 / 2.1711 | 1 | 2.71e-12 | True |
| spinnet | U2 2x4 HPD | n/a | [1766, 1143, 3130] | 2.3664 / 3.9389 | 1 | 3.69e-12 | True |
| spinnet | U3 2x3 B0 HD L=1 | [301, None, None] | [301, 201, 537] | 0.4015 / 0.6586 | 1 | 6.03e-13 | True |
| spinnet | U3 2x3 B0 HPD L=1 | [511, None, None] | [511, 354, 905] | 0.6802 / 1.1157 | 1 | 9.72e-13 | True |
| spinnet | U3 2x3 B1 HD L=1 | [305, None, None] | [305, 201, 543] | 0.4059 / 0.6629 | 1 | 5.89e-13 | True |
| spinnet | U3 2x3 B1 HPD L=1 | [515, None, None] | [515, 354, 911] | 0.6846 / 1.1200 | 1 | 9.77e-13 | True |
| spinnet | U3 2x4 B0 HD L=1 | [498, None, None] | [498, 316, 889] | 0.6618 / 1.0800 | 1 | 9.84e-13 | True |
| spinnet | U3 2x4 B0 HPD L=1 | [883, None, None] | [883, 576, 1569] | 1.1819 / 1.9625 | 1 | 2.77e-12 | True |
| spinnet | U3 2x4 B1 HD L=1 | [505, None, None] | [505, 316, 895] | 0.6719 / 1.0988 | 1 | 9.75e-13 | True |
| spinnet | U3 2x4 B1 HPD L=1 | [890, None, None] | [890, 576, 1575] | 1.1926 / 1.9842 | 1 | 3.35e-12 | True |
| spinnet | U4 2x3 B0 HD L=2 | [602, None, None] | [602, 399, 1071] | 0.8028 / 1.3171 | 2 | 1.17e-12 | True |
| spinnet | U4 2x3 B0 HD L=3 | [903, None, None] | [903, 597, 1605] | 1.2041 / 1.9755 | 2 | 1.78e-12 | True |
| spinnet | U4 2x3 B0 HPD L=2 | [1022, None, None] | [1022, 705, 1807] | 1.3600 / 2.2311 | 2 | 1.95e-12 | True |
| spinnet | U4 2x3 B0 HPD L=3 | [1533, None, None] | [1533, 1056, 2709] | 2.0399 / 3.3464 | 2 | 3.26e-12 | True |
| spinnet | U4 2x3 B1 HD L=2 | [606, None, None] | [606, 399, 1077] | 0.8073 / 1.3213 | 2 | 1.18e-12 | True |
| spinnet | U4 2x3 B1 HD L=3 | [907, None, None] | [907, 597, 1611] | 1.2086 / 1.9798 | 2 | 1.76e-12 | True |
| spinnet | U4 2x3 B1 HPD L=2 | [1026, None, None] | [1026, 705, 1813] | 1.3645 / 2.2354 | 2 | 1.95e-12 | True |
| spinnet | U4 2x3 B1 HPD L=3 | [1537, None, None] | [1537, 1056, 2715] | 2.0443 / 3.3507 | 2 | 2.92e-12 | True |
| spinnet | U4 2x4 B0 HD L=2 | [996, None, None] | [996, 624, 1774] | 1.3257 / 2.1711 | 2 | 3.03e-12 | True |
| spinnet | U4 2x4 B0 HD L=3 | [1494, None, None] | [1494, 932, 2659] | 1.9896 / 3.2621 | 2 | 2.92e-12 | True |
| spinnet | U4 2x4 B0 HPD L=2 | [1766, None, None] | [1766, 1143, 3134] | 2.3664 / 3.9389 | 2 | 5.66e-12 | True |
| spinnet | U4 2x4 B0 HPD L=3 | [2649, None, None] | [2649, 1710, 4699] | 3.5478 / 5.9009 | 2 | 5.08e-12 | True |
| spinnet | U4 2x4 B1 HD L=2 | [1003, None, None] | [1003, 624, 1780] | 1.3359 / 2.1899 | 2 | 1.95e-12 | True |
| spinnet | U4 2x4 B1 HD L=3 | [1501, None, None] | [1501, 932, 2665] | 1.9998 / 3.2809 | 2 | 2.96e-12 | True |
| spinnet | U4 2x4 B1 HPD L=2 | [1773, None, None] | [1773, 1143, 3140] | 2.3741 / 3.9463 | 2 | 4.71e-12 | True |
| spinnet | U4 2x4 B1 HPD L=3 | [2656, None, None] | [2656, 1710, 4705] | 3.5585 / 5.9226 | 2 | 5.13e-12 | True |

Proven lower bounds (plan section 1): start circuit of the B=1 start only; layers have only trivial bounds.

| cell | B=1 start bound (two-qubit gates) | best B=1 start key | proof |
|---|---|---|---|
| dupflux 2x3 | [2] | [4, 4, 9] | argument on paper, not Lean (product_over_components) |
| spinnet 2x3 | [2] | [4, 4, 9] | argument on paper, not Lean (product_over_components) |
| dupflux 2x4 | [3] | [7, 4, 10] | argument on paper, not Lean (product_over_components) |
| spinnet 2x4 | [3] | [7, 4, 10] | argument on paper, not Lean (product_over_components) |

## 2. Adopted candidates

### `r00-seed-000` (dupflux-bulk, family seed, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "every operator-exact segment is built as the H3 term circuits (src/h_circuits.py builders) concatenated in factor order, with no finishing pass."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "each H3 term circuit equals exp(-i theta H_gamma) on every valid state of both sectors and keeps them valid (H3 check T, results/h/circuits/verify.json), so their product in factor order equals the segment's unitary on the valid states."
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag` | inside a term | n/a | [18, 5, 19] | 2.46e-14 | 4 | 4412 | 0 / 2.19e-14 | 0 | 4.44e-16 | n/a |
| `2x3:diag|hop0` | layer boundary | n/a | [148, 120, 165] | 1.72e-13 | 4 | 4412 | 2.99e-15 / 1.63e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0` | inside a term | n/a | [130, 115, 146] | 1.5e-13 | 4 | 4412 | 2.84e-15 / 1.41e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1` | term boundary | n/a | [182, 145, 182] | 1.9e-13 | 4 | 4412 | 2.69e-15 / 1.8e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | n/a | [712, 553, 716] | 7.47e-13 | 4 | 4412 | 1.54e-14 / 7.08e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | n/a | [730, 554, 735] | 7.7e-13 | 4 | 4412 | 1.24e-14 / 7.3e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | n/a | [1460, 973, 1470] | 1.74e-12 | 4 | 4412 | 2.31e-13 / 1.46e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | n/a | [914, 626, 899] | 9.54e-13 | 4 | 4412 | 1.54e-14 / 9.07e-13 | 0 | 4.44e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | n/a | [1828, 1252, 1798] | 2.01e-12 | 4 | 4412 | 1.34e-13 / 1.81e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop1` | inside a term | n/a | [52, 40, 36] | 4.17e-14 | 4 | 4412 | 3.18e-16 / 3.86e-14 | 0 | 0 | n/a |
| `2x3:hop1>hop2` | term boundary | n/a | [162, 123, 118] | 1.36e-13 | 4 | 4412 | 2.09e-15 / 1.26e-13 | 0 | 0 | n/a |
| `2x3:hop2` | inside a term | n/a | [110, 92, 82] | 9.37e-14 | 4 | 4412 | 1.85e-15 / 8.7e-14 | 0 | 0 | n/a |
| `2x3:hop2>hop3` | term boundary | n/a | [234, 197, 184] | 2.16e-13 | 4 | 4412 | 9.19e-15 / 2.01e-13 | 0 | 0 | n/a |
| `2x3:hop3` | inside a term | n/a | [124, 111, 102] | 1.25e-13 | 4 | 4412 | 7.81e-15 / 1.14e-13 | 0 | 0 | n/a |
| `2x3:hop3>hop4` | term boundary | n/a | [254, 203, 266] | 2.83e-13 | 4 | 4412 | 8.95e-15 / 2.66e-13 | 0 | 0 | n/a |
| `2x3:hop4` | inside a term | n/a | [130, 101, 164] | 1.58e-13 | 4 | 4412 | 1.29e-15 / 1.52e-13 | 0 | 0 | n/a |
| `2x3:hop4>hop5` | term boundary | n/a | [244, 188, 314] | 3.02e-13 | 4 | 4412 | 3.66e-15 / 2.89e-13 | 0 | 0 | n/a |
| `2x3:hop5` | inside a term | n/a | [114, 89, 150] | 1.43e-13 | 4 | 4412 | 1.85e-15 / 1.37e-13 | 0 | 0 | n/a |
| `2x3:hop5>hop6` | term boundary | n/a | [166, 130, 186] | 1.85e-13 | 4 | 4412 | 2.15e-15 / 1.75e-13 | 0 | 0 | n/a |
| `2x3:hop6` | inside a term | n/a | [52, 41, 36] | 4.17e-14 | 4 | 4412 | 3.29e-16 / 3.86e-14 | 0 | 0 | n/a |
| `2x3:hop6>diag` | term boundary | n/a | [70, 42, 55] | 6.45e-14 | 4 | 4412 | 2.76e-16 / 6.05e-14 | 0 | 4.44e-16 | n/a |
| `2x3:hop6>plaq0` | term boundary | n/a | [140, 55, 110] | 1.26e-13 | 4 | 4412 | 1.28e-15 / 1.19e-13 | 0 | 0 | n/a |
| `2x3:plaq0` | inside a term | n/a | [88, 55, 74] | 8.38e-14 | 4 | 4412 | 8.42e-16 / 8e-14 | 0 | 0 | n/a |
| `2x3:plaq0>plaq1` | term boundary | n/a | [184, 112, 164] | 1.86e-13 | 4 | 4412 | 1.54e-15 / 1.77e-13 | 0 | 0 | n/a |
| `2x3:plaq1` | inside a term | n/a | [96, 57, 90] | 1.02e-13 | 4 | 4412 | 7.97e-16 / 9.71e-14 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | n/a | [114, 62, 109] | 1.23e-13 | 4 | 4412 | 7.97e-16 / 1.19e-13 | 0 | 1.78e-15 | n/a |
| `2x4:diag` | inside a term | n/a | [28, 5, 26] | 3.65e-14 | 4 | 4016 | 0 / 3.14e-14 | 0 | 8.88e-16 | n/a |
| `2x4:diag|hop0` | layer boundary | n/a | [158, 120, 172] | 2.13e-13 | 4 | 4016 | 3.59e-14 / 1.73e-13 | 0 | 4.44e-16 | n/a |
| `2x4:hop0` | inside a term | n/a | [130, 115, 146] | 3.94e-13 | 4 | 4016 | 2.49e-13 / 1.41e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1` | term boundary | n/a | [182, 145, 182] | 6.71e-13 | 4 | 4016 | 4.85e-13 / 1.8e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | n/a | [1144, 832, 1232] | 2.06e-12 | 4 | 4016 | 8.17e-13 / 1.2e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | n/a | [1172, 833, 1258] | 2.44e-12 | 4 | 4016 | 1.17e-12 / 1.23e-12 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | n/a | [2344, 1322, 2516] | 4.62e-12 | 4 | 4016 | 2.07e-12 / 2.47e-12 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | n/a | [1558, 972, 1606] | 6.18e-12 | 4 | 4016 | 4.14e-12 / 1.61e-12 | 5.18e-26 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | n/a | [3116, 1889, 3212] | 1.16e-11 | 4 | 4016 | 8.08e-12 / 3.22e-12 | 4.31e-26 | 4.44e-16 | n/a |
| `2x4:hop1` | inside a term | n/a | [52, 40, 36] | 1.45e-13 | 4 | 4016 | 1.04e-13 / 3.86e-14 | 0 | 0 | n/a |
| `2x4:hop1>hop2` | term boundary | n/a | [162, 123, 118] | 2.14e-13 | 4 | 4016 | 8.27e-14 / 1.26e-13 | 0 | 0 | n/a |
| `2x4:hop2` | inside a term | n/a | [110, 92, 82] | 2.03e-13 | 4 | 4016 | 1.12e-13 / 8.7e-14 | 0 | 0 | n/a |
| `2x4:hop2>hop3` | term boundary | n/a | [278, 202, 272] | 4.27e-13 | 4 | 4016 | 1.46e-13 / 2.73e-13 | 0 | 0 | n/a |
| `2x4:hop3` | inside a term | n/a | [168, 129, 190] | 1.95e-13 | 4 | 4016 | 2.86e-15 / 1.86e-13 | 0 | 0 | n/a |
| `2x4:hop3>hop4` | term boundary | n/a | [298, 212, 354] | 4.16e-13 | 4 | 4016 | 6.94e-14 / 3.37e-13 | 0 | 0 | n/a |
| `2x4:hop4` | inside a term | n/a | [130, 101, 164] | 2.89e-13 | 4 | 4016 | 1.33e-13 / 1.52e-13 | 0 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | n/a | [264, 187, 326] | 5.92e-13 | 4 | 4016 | 2.74e-13 / 3.08e-13 | 0 | 0 | n/a |
| `2x4:hop5` | inside a term | n/a | [134, 95, 162] | 2.43e-13 | 4 | 4016 | 8.22e-14 / 1.56e-13 | 0 | 0 | n/a |
| `2x4:hop5>hop6` | term boundary | n/a | [258, 200, 264] | 5.31e-13 | 4 | 4016 | 2.53e-13 / 2.7e-13 | 0 | 0 | n/a |
| `2x4:hop6` | inside a term | n/a | [124, 111, 102] | 3.81e-13 | 4 | 4016 | 2.64e-13 / 1.14e-13 | 0 | 0 | n/a |
| `2x4:hop6>hop7` | term boundary | n/a | [254, 203, 266] | 6.77e-13 | 4 | 4016 | 4.04e-13 / 2.66e-13 | 0 | 0 | n/a |
| `2x4:hop7` | inside a term | n/a | [130, 101, 164] | 2.34e-13 | 4 | 4016 | 7.81e-14 / 1.52e-13 | 0 | 0 | n/a |
| `2x4:hop7>hop8` | term boundary | n/a | [244, 188, 314] | 4.39e-13 | 4 | 4016 | 1.42e-13 / 2.89e-13 | 0 | 0 | n/a |
| `2x4:hop8` | inside a term | n/a | [114, 89, 150] | 2.87e-13 | 4 | 4016 | 1.46e-13 / 1.37e-13 | 0 | 0 | n/a |
| `2x4:hop8>hop9` | term boundary | n/a | [166, 130, 186] | 5.09e-13 | 4 | 4016 | 3.27e-13 / 1.75e-13 | 0 | 0 | n/a |
| `2x4:hop9` | inside a term | n/a | [52, 41, 36] | 1.01e-13 | 4 | 4016 | 5.96e-14 / 3.86e-14 | 0 | 0 | n/a |
| `2x4:hop9>diag` | term boundary | n/a | [80, 42, 62] | 1.31e-13 | 4 | 4016 | 5.88e-14 / 6.99e-14 | 0 | 0 | n/a |
| `2x4:hop9>plaq0` | term boundary | n/a | [140, 55, 110] | 5.08e-13 | 4 | 4016 | 3.42e-13 / 1.19e-13 | 1.88e-27 | 0 | n/a |
| `2x4:plaq0` | inside a term | n/a | [88, 55, 74] | 6.99e-13 | 4 | 4016 | 4.89e-13 / 8e-14 | 1.66e-26 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | n/a | [290, 181, 258] | 2.3e-12 | 4 | 4016 | 1.77e-12 / 2.78e-13 | 5.83e-26 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | n/a | [386, 236, 348] | 3.13e-12 | 4 | 4016 | 2.52e-12 / 3.75e-13 | 5.05e-26 | 0 | n/a |
| `2x4:plaq1` | inside a term | n/a | [202, 126, 184] | 1.67e-12 | 4 | 4016 | 1.28e-12 / 1.98e-13 | 3.63e-26 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | n/a | [298, 181, 274] | 2.85e-12 | 4 | 4016 | 2.27e-12 / 2.95e-13 | 7.8e-26 | 0 | n/a |
| `2x4:plaq2` | inside a term | n/a | [96, 57, 90] | 6.36e-13 | 4 | 4016 | 5.18e-13 / 9.71e-14 | 3.26e-28 | 0 | n/a |
| `2x4:plaq2>diag` | term boundary | n/a | [124, 62, 116] | 6.74e-13 | 4 | 4016 | 5.24e-13 / 1.28e-13 | 3.37e-28 | 4.44e-16 | n/a |

### `r00-seed-001` (dupflux-bulk, family seed, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "c2x4 peephole pass pp2 (merge equal-axis rotations and cancel CX pairs across commuting gates, then CNOT-run resynthesis, then the peephole again), applied to the parent circuit."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "every cancellation commutes a CX past gates that commute with it (disjoint qubits, diagonal gates off its target, CX pairs without control-target conflict, X-type gates on its target) and removes CX CX = 1, and every resynthesised CNOT run has the same GF(2) permutation as the run it replaces (checked on all labels), so the rewritten circuit is the same operator for every angle."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag|hop0` | layer boundary | [148, 120, 165] | [144, 119, 165] | 1.72e-13 | 4 | 4412 | 3.27e-15 / 1.63e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0` | inside a term | [130, 115, 146] | [126, 114, 146] | 1.5e-13 | 4 | 4412 | 2.84e-15 / 1.41e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1` | term boundary | [182, 145, 182] | [174, 142, 182] | 1.9e-13 | 4 | 4412 | 2.71e-15 / 1.8e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [712, 553, 716] | [669, 536, 716] | 7.48e-13 | 4 | 4412 | 1.56e-14 / 7.08e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [730, 554, 735] | [687, 537, 735] | 7.69e-13 | 4 | 4412 | 1.25e-14 / 7.3e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1460, 973, 1470] | [1374, 942, 1470] | 1.69e-12 | 4 | 4412 | 1.85e-13 / 1.46e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [914, 626, 899] | [859, 610, 899] | 9.54e-13 | 4 | 4412 | 1.57e-14 / 9.07e-13 | 0 | 4.44e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1828, 1252, 1798] | [1718, 1220, 1798] | 2.02e-12 | 4 | 4412 | 1.45e-13 / 1.81e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop1` | inside a term | [52, 40, 36] | [48, 38, 36] | 4.17e-14 | 4 | 4412 | 2.96e-16 / 3.86e-14 | 0 | 0 | n/a |
| `2x3:hop1>hop2` | term boundary | [162, 123, 118] | [149, 119, 118] | 1.36e-13 | 4 | 4412 | 2.03e-15 / 1.26e-13 | 0 | 0 | n/a |
| `2x3:hop2` | inside a term | [110, 92, 82] | [101, 90, 82] | 9.37e-14 | 4 | 4412 | 1.76e-15 / 8.7e-14 | 0 | 0 | n/a |
| `2x3:hop2>hop3` | term boundary | [234, 197, 184] | [220, 189, 184] | 2.16e-13 | 4 | 4412 | 9.02e-15 / 2.01e-13 | 0 | 0 | n/a |
| `2x3:hop3` | inside a term | [124, 111, 102] | [123, 109, 102] | 1.24e-13 | 4 | 4412 | 7.68e-15 / 1.14e-13 | 0 | 0 | n/a |
| `2x3:hop3>hop4` | term boundary | [254, 203, 266] | [240, 198, 266] | 2.83e-13 | 4 | 4412 | 8.79e-15 / 2.66e-13 | 0 | 0 | n/a |
| `2x3:hop4` | inside a term | [130, 101, 164] | [121, 98, 164] | 1.58e-13 | 4 | 4412 | 1.16e-15 / 1.52e-13 | 0 | 0 | n/a |
| `2x3:hop4>hop5` | term boundary | [244, 188, 314] | [231, 184, 314] | 3.02e-13 | 4 | 4412 | 3.38e-15 / 2.89e-13 | 0 | 0 | n/a |
| `2x3:hop5` | inside a term | [114, 89, 150] | [110, 88, 150] | 1.43e-13 | 4 | 4412 | 1.84e-15 / 1.37e-13 | 0 | 0 | n/a |
| `2x3:hop5>hop6` | term boundary | [166, 130, 186] | [158, 127, 186] | 1.85e-13 | 4 | 4412 | 2.13e-15 / 1.75e-13 | 0 | 0 | n/a |
| `2x3:hop6` | inside a term | [52, 41, 36] | [48, 39, 36] | 4.17e-14 | 4 | 4412 | 3.1e-16 / 3.86e-14 | 0 | 0 | n/a |
| `2x3:hop6>diag` | term boundary | [70, 42, 55] | [66, 40, 55] | 6.45e-14 | 4 | 4412 | 2.97e-16 / 6.05e-14 | 0 | 4.44e-16 | n/a |
| `2x3:hop6>plaq0` | term boundary | [140, 55, 110] | [136, 55, 110] | 1.26e-13 | 4 | 4412 | 1.27e-15 / 1.19e-13 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | [114, 62, 109] | [106, 61, 109] | 1.23e-13 | 4 | 4412 | 7.97e-16 / 1.19e-13 | 0 | 1.78e-15 | n/a |
| `2x4:diag|hop0` | layer boundary | [158, 120, 172] | [154, 119, 172] | 2.13e-13 | 4 | 4016 | 3.57e-14 / 1.73e-13 | 0 | 4.44e-16 | n/a |
| `2x4:hop0` | inside a term | [130, 115, 146] | [126, 114, 146] | 4.01e-13 | 4 | 4016 | 2.55e-13 / 1.41e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1` | term boundary | [182, 145, 182] | [174, 142, 182] | 5.29e-13 | 4 | 4016 | 3.43e-13 / 1.8e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [1144, 832, 1232] | [1079, 808, 1232] | 2.14e-12 | 4 | 4016 | 8.97e-13 / 1.2e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1172, 833, 1258] | [1107, 809, 1258] | 2.62e-12 | 4 | 4016 | 1.35e-12 / 1.23e-12 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2344, 1322, 2516] | [2214, 1286, 2516] | 4.7e-12 | 4 | 4016 | 2.16e-12 / 2.47e-12 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1558, 972, 1606] | [1480, 947, 1606] | 6.05e-12 | 4 | 4016 | 3.93e-12 / 1.61e-12 | 5.79e-26 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [3116, 1889, 3212] | [2960, 1840, 3212] | 1.22e-11 | 4 | 4016 | 8.66e-12 / 3.22e-12 | 4.35e-26 | 4.44e-16 | n/a |
| `2x4:hop1` | inside a term | [52, 40, 36] | [48, 38, 36] | 4.19e-14 | 4 | 4016 | 2.79e-16 / 3.86e-14 | 0 | 0 | n/a |
| `2x4:hop1>hop2` | term boundary | [162, 123, 118] | [149, 119, 118] | 3.1e-13 | 4 | 4016 | 1.78e-13 / 1.26e-13 | 0 | 0 | n/a |
| `2x4:hop2` | inside a term | [110, 92, 82] | [101, 90, 82] | 1.44e-13 | 4 | 4016 | 5.36e-14 / 8.7e-14 | 0 | 0 | n/a |
| `2x4:hop2>hop3` | term boundary | [278, 202, 272] | [261, 195, 272] | 3.56e-13 | 4 | 4016 | 7.42e-14 / 2.73e-13 | 0 | 0 | n/a |
| `2x4:hop3` | inside a term | [168, 129, 190] | [164, 128, 190] | 1.95e-13 | 4 | 4016 | 2.82e-15 / 1.86e-13 | 0 | 0 | n/a |
| `2x4:hop3>hop4` | term boundary | [298, 212, 354] | [281, 208, 354] | 3.52e-13 | 4 | 4016 | 4.34e-15 / 3.37e-13 | 0 | 0 | n/a |
| `2x4:hop4` | inside a term | [130, 101, 164] | [121, 98, 164] | 2.85e-13 | 4 | 4016 | 1.29e-13 / 1.52e-13 | 0 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | [264, 187, 326] | [250, 181, 326] | 4.44e-13 | 4 | 4016 | 1.26e-13 / 3.08e-13 | 0 | 0 | n/a |
| `2x4:hop5` | inside a term | [134, 95, 162] | [129, 92, 162] | 2.43e-13 | 4 | 4016 | 8.22e-14 / 1.56e-13 | 0 | 0 | n/a |
| `2x4:hop5>hop6` | term boundary | [258, 200, 264] | [252, 195, 264] | 4.91e-13 | 4 | 4016 | 2.12e-13 / 2.7e-13 | 0 | 0 | n/a |
| `2x4:hop6` | inside a term | [124, 111, 102] | [123, 109, 102] | 4.13e-13 | 4 | 4016 | 2.96e-13 / 1.14e-13 | 0 | 0 | n/a |
| `2x4:hop6>hop7` | term boundary | [254, 203, 266] | [240, 198, 266] | 6.55e-13 | 4 | 4016 | 3.82e-13 / 2.66e-13 | 0 | 0 | n/a |
| `2x4:hop7` | inside a term | [130, 101, 164] | [121, 98, 164] | 2.32e-13 | 4 | 4016 | 7.61e-14 / 1.52e-13 | 0 | 0 | n/a |
| `2x4:hop7>hop8` | term boundary | [244, 188, 314] | [231, 184, 314] | 6.77e-13 | 4 | 4016 | 3.8e-13 / 2.89e-13 | 0 | 0 | n/a |
| `2x4:hop8` | inside a term | [114, 89, 150] | [110, 88, 150] | 2.6e-13 | 4 | 4016 | 1.19e-13 / 1.37e-13 | 0 | 0 | n/a |
| `2x4:hop8>hop9` | term boundary | [166, 130, 186] | [158, 127, 186] | 4.73e-13 | 4 | 4016 | 2.91e-13 / 1.75e-13 | 0 | 0 | n/a |
| `2x4:hop9` | inside a term | [52, 41, 36] | [48, 39, 36] | 4.22e-14 | 4 | 4016 | 2.91e-16 / 3.86e-14 | 0 | 0 | n/a |
| `2x4:hop9>diag` | term boundary | [80, 42, 62] | [76, 40, 62] | 7.36e-14 | 4 | 4016 | 3.65e-16 / 6.99e-14 | 0 | 0 | n/a |
| `2x4:hop9>plaq0` | term boundary | [140, 55, 110] | [136, 55, 110] | 4.31e-13 | 4 | 4016 | 2.66e-13 / 1.19e-13 | 1.78e-27 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [290, 181, 258] | [289, 181, 258] | 2.33e-12 | 4 | 4016 | 1.81e-12 / 2.78e-13 | 5.56e-26 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [386, 236, 348] | [385, 234, 348] | 3.14e-12 | 4 | 4016 | 2.53e-12 / 3.75e-13 | 5.06e-26 | 0 | n/a |
| `2x4:plaq1` | inside a term | [202, 126, 184] | [201, 126, 184] | 1.69e-12 | 4 | 4016 | 1.31e-12 / 1.98e-13 | 3.49e-26 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [298, 181, 274] | [297, 179, 274] | 2.95e-12 | 4 | 4016 | 2.44e-12 / 2.95e-13 | 4.09e-26 | 0 | n/a |
| `2x4:plaq2>diag` | term boundary | [124, 62, 116] | [116, 61, 116] | 6.74e-13 | 4 | 4016 | 5.24e-13 / 1.28e-13 | 3.37e-28 | 4.44e-16 | n/a |

### `r00-seed-000` (dupflux-start, family seed, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "the start state is prepared by the H3 start circuit (X gates for B0, h_circuits.sparse_prep_ir for the B1 fixed-symmetry start) followed by the H3 term circuits of the first n factors, with no finishing pass."; segments ['start', 'start+layer:*']
- (b) WHY (proposer's words): "the H3 start circuit prepares the encoded start vector exactly (H3 check S) and each H3 term circuit equals exp(-i theta H_gamma) on every valid state (H3 check T), so the product prepares the ansatz state after n factors."
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:B0:start` | start | n/a | [0, 0, 3] | 0 | 4 | 4 | 0 / 0 | 0 | 0 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | n/a | [730, 554, 738] | 7.78e-13 | 4 | 4 | 2.44e-14 / 7.3e-13 | 0 | 4.44e-16 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | n/a | [914, 626, 902] | 9.42e-13 | 4 | 4 | 9.38e-15 / 9.07e-13 | 0 | 0 | n/a |
| `2x3:B1:start` | start | n/a | [4, 4, 9] | 3.36e-15 | 8 | 8 | 5.55e-17 / 3.14e-15 | 0 | 0 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | n/a | [734, 554, 744] | 7.65e-13 | 8 | 8 | 6.69e-15 / 7.34e-13 | 0 | 8.88e-16 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | n/a | [918, 626, 908] | 9.5e-13 | 8 | 8 | 7.67e-15 / 9.11e-13 | 0 | 4.44e-16 | n/a |
| `2x4:B0:start` | start | n/a | [0, 0, 4] | 0 | 4 | 4 | 0 / 0 | 0 | 0 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | n/a | [1172, 833, 1262] | 1.29e-12 | 4 | 4 | 3e-14 / 1.23e-12 | 0 | 4.44e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | n/a | [1558, 972, 1610] | 4.08e-12 | 11 | 11 | 2.1e-12 / 1.61e-12 | 2.39e-28 | 0 | n/a |
| `2x4:B1:start` | start | n/a | [7, 4, 10] | 5.51e-15 | 16 | 16 | 6.21e-17 / 5.23e-15 | 0 | 0 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | n/a | [1179, 833, 1268] | 1.29e-12 | 16 | 16 | 1.09e-14 / 1.24e-12 | 0 | 0 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | n/a | [1565, 972, 1616] | 4.28e-12 | 24 | 24 | 2.35e-12 / 1.61e-12 | 0 | 1.78e-15 | n/a |

### `r00-seed-001` (dupflux-start, family seed, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "c2x4 peephole pass pp2 (merge equal-axis rotations and cancel CX pairs across commuting gates, then CNOT-run resynthesis, then the peephole again), applied to the parent circuit."; segments ['start', 'start+layer:*']
- (b) WHY (proposer's words): "every cancellation commutes a CX past gates that commute with it (disjoint qubits, diagonal gates off its target, CX pairs without control-target conflict, X-type gates on its target) and removes CX CX = 1, and every resynthesised CNOT run has the same GF(2) permutation as the run it replaces (checked on all labels), so the rewritten circuit is the same operator for every angle."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [730, 554, 738] | [687, 537, 738] | 8.01e-13 | 4 | 4 | 4.58e-14 / 7.3e-13 | 0 | 4.44e-16 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [914, 626, 902] | [859, 610, 902] | 9.4e-13 | 4 | 4 | 7.25e-15 / 9.07e-13 | 0 | 0 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [734, 554, 744] | [691, 537, 744] | 7.68e-13 | 8 | 8 | 9e-15 / 7.34e-13 | 0 | 8.88e-16 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [918, 626, 908] | [863, 610, 908] | 9.47e-13 | 8 | 8 | 9.04e-15 / 9.11e-13 | 0 | 4.44e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [1172, 833, 1262] | [1107, 809, 1262] | 1.3e-12 | 4 | 4 | 2.99e-14 / 1.23e-12 | 0 | 4.44e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [1558, 972, 1610] | [1480, 947, 1610] | 3.99e-12 | 11 | 11 | 2e-12 / 1.61e-12 | 1.11e-27 | 0 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [1179, 833, 1268] | [1114, 809, 1268] | 1.29e-12 | 16 | 16 | 1.08e-14 / 1.24e-12 | 0 | 0 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [1565, 972, 1616] | [1487, 947, 1616] | 4.37e-12 | 24 | 24 | 2.42e-12 / 1.61e-12 | 5.2e-28 | 1.78e-15 | n/a |

### `r00-seed-000` (spinnet-bulk, family seed, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "every operator-exact segment is built as the H3 term circuits (src/h_circuits.py builders) concatenated in factor order, with no finishing pass."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "each H3 term circuit equals exp(-i theta H_gamma) on every valid state of both sectors and keeps them valid (H3 check T, results/h/circuits/verify.json), so their product in factor order equals the segment's unitary on the valid states."
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag` | inside a term | n/a | [20, 15, 25] | 2.9e-14 | 4 | 4412 | 0 / 2.61e-14 | 0 | 8.88e-16 | n/a |
| `2x3:diag|hop0` | layer boundary | n/a | [66, 45, 115] | 1.34e-13 | 4 | 4412 | 7.44e-15 / 1.22e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0` | inside a term | n/a | [46, 33, 90] | 1.06e-13 | 4 | 4412 | 6.87e-15 / 9.62e-14 | 0 | 0 | n/a |
| `2x3:hop0>hop1` | term boundary | n/a | [69, 48, 128] | 1.44e-13 | 4 | 4412 | 5.37e-15 / 1.35e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | n/a | [281, 189, 509] | 5.75e-13 | 4 | 4412 | 2.33e-14 / 5.39e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | n/a | [301, 201, 534] | 5.94e-13 | 4 | 4412 | 1.35e-14 / 5.65e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | n/a | [602, 399, 1068] | 1.23e-12 | 4 | 4412 | 6.38e-14 / 1.13e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | n/a | [511, 354, 902] | 9.89e-13 | 4 | 4412 | 2.53e-14 / 9.42e-13 | 0 | 4.44e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | n/a | [1022, 705, 1804] | 1.99e-12 | 4 | 4412 | 5.96e-14 / 1.88e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop1` | inside a term | n/a | [23, 18, 38] | 4.22e-14 | 4 | 4412 | 1.52e-15 / 3.87e-14 | 0 | 0 | n/a |
| `2x3:hop1>hop2` | term boundary | n/a | [71, 47, 128] | 1.46e-13 | 4 | 4412 | 8.41e-15 / 1.34e-13 | 0 | 0 | n/a |
| `2x3:hop2` | inside a term | n/a | [48, 32, 90] | 1.03e-13 | 4 | 4412 | 5.36e-15 / 9.51e-14 | 0 | 0 | n/a |
| `2x3:hop2>hop3` | term boundary | n/a | [98, 65, 180] | 2.02e-13 | 4 | 4412 | 5.2e-15 / 1.91e-13 | 0 | 0 | n/a |
| `2x3:hop3` | inside a term | n/a | [50, 33, 90] | 1.01e-13 | 4 | 4412 | 1.82e-15 / 9.62e-14 | 0 | 0 | n/a |
| `2x3:hop3>hop4` | term boundary | n/a | [105, 71, 192] | 2.15e-13 | 4 | 4412 | 5.87e-15 / 2.04e-13 | 0 | 0 | n/a |
| `2x3:hop4` | inside a term | n/a | [55, 38, 102] | 1.15e-13 | 4 | 4412 | 4.46e-15 / 1.08e-13 | 0 | 0 | n/a |
| `2x3:hop4>hop5` | term boundary | n/a | [91, 62, 162] | 1.86e-13 | 4 | 4412 | 8.97e-15 / 1.72e-13 | 0 | 0 | n/a |
| `2x3:hop5` | inside a term | n/a | [36, 25, 60] | 6.79e-14 | 4 | 4412 | 1.09e-15 / 6.48e-14 | 0 | 0 | n/a |
| `2x3:hop5>hop6` | term boundary | n/a | [59, 42, 99] | 1.1e-13 | 4 | 4412 | 2.64e-15 / 1.06e-13 | 0 | 0 | n/a |
| `2x3:hop6` | inside a term | n/a | [23, 18, 39] | 4.27e-14 | 4 | 4412 | 9.74e-16 / 4.08e-14 | 0 | 0 | n/a |
| `2x3:hop6>diag` | term boundary | n/a | [43, 30, 64] | 7.19e-14 | 4 | 4412 | 6.78e-16 / 6.69e-14 | 0 | 4.44e-16 | n/a |
| `2x3:hop6>plaq0` | term boundary | n/a | [128, 93, 223] | 2.38e-13 | 4 | 4412 | 3.44e-15 / 2.29e-13 | 0 | 8.88e-16 | n/a |
| `2x3:plaq0` | inside a term | n/a | [105, 77, 184] | 1.96e-13 | 4 | 4412 | 2.27e-15 / 1.88e-13 | 0 | 0 | n/a |
| `2x3:plaq0>plaq1` | term boundary | n/a | [210, 154, 368] | 3.9e-13 | 4 | 4412 | 3.65e-15 / 3.76e-13 | 0 | 0 | n/a |
| `2x3:plaq1` | inside a term | n/a | [105, 77, 184] | 1.95e-13 | 4 | 4412 | 2.03e-15 / 1.88e-13 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | n/a | [125, 90, 209] | 2.22e-13 | 4 | 4412 | 2.26e-15 / 2.14e-13 | 0 | 8.88e-16 | n/a |
| `2x4:diag` | inside a term | n/a | [32, 21, 38] | 4.48e-14 | 4 | 4016 | 0 / 3.97e-14 | 0 | 8.88e-16 | n/a |
| `2x4:diag|hop0` | layer boundary | n/a | [78, 45, 128] | 1.48e-13 | 4 | 4016 | 9.33e-15 / 1.36e-13 | 0 | 4.44e-16 | n/a |
| `2x4:hop0` | inside a term | n/a | [46, 33, 90] | 1.03e-13 | 4 | 4016 | 3.7e-15 / 9.62e-14 | 0 | 0 | n/a |
| `2x4:hop0>hop1` | term boundary | n/a | [69, 48, 128] | 1.46e-13 | 4 | 4016 | 6.51e-15 / 1.35e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | n/a | [466, 304, 847] | 9.47e-13 | 4 | 4016 | 2.66e-14 / 8.98e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | n/a | [498, 316, 885] | 9.82e-13 | 4 | 4016 | 2.28e-14 / 9.38e-13 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | n/a | [996, 624, 1770] | 2.71e-12 | 4 | 4016 | 6.64e-13 / 1.88e-12 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | n/a | [883, 576, 1565] | 4.98e-12 | 4 | 4016 | 2.81e-12 / 1.64e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | n/a | [1766, 1143, 3130] | 3.69e-12 | 4 | 4016 | 2.96e-13 / 3.28e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop1` | inside a term | n/a | [23, 18, 38] | 4.26e-14 | 4 | 4016 | 1.61e-15 / 3.87e-14 | 0 | 0 | n/a |
| `2x4:hop1>hop2` | term boundary | n/a | [71, 47, 128] | 1.46e-13 | 4 | 4016 | 8.76e-15 / 1.34e-13 | 0 | 0 | n/a |
| `2x4:hop2` | inside a term | n/a | [48, 32, 90] | 1.06e-13 | 4 | 4016 | 7.65e-15 / 9.51e-14 | 0 | 0 | n/a |
| `2x4:hop2>hop3` | term boundary | n/a | [119, 71, 223] | 2.55e-13 | 4 | 4016 | 1.16e-14 / 2.36e-13 | 0 | 0 | n/a |
| `2x4:hop3` | inside a term | n/a | [71, 39, 133] | 1.54e-13 | 4 | 4016 | 9.32e-15 / 1.41e-13 | 0 | 0 | n/a |
| `2x4:hop3>hop4` | term boundary | n/a | [126, 77, 235] | 2.72e-13 | 4 | 4016 | 1.67e-14 / 2.49e-13 | 0 | 0 | n/a |
| `2x4:hop4` | inside a term | n/a | [55, 38, 102] | 1.14e-13 | 4 | 4016 | 3.8e-15 / 1.08e-13 | 0 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | n/a | [114, 76, 206] | 2.35e-13 | 4 | 4016 | 1.13e-14 / 2.18e-13 | 0 | 0 | n/a |
| `2x4:hop5` | inside a term | n/a | [59, 38, 104] | 1.17e-13 | 4 | 4016 | 3.08e-15 / 1.11e-13 | 0 | 0 | n/a |
| `2x4:hop5>hop6` | term boundary | n/a | [109, 71, 194] | 2.17e-13 | 4 | 4016 | 4.95e-15 / 2.07e-13 | 0 | 0 | n/a |
| `2x4:hop6` | inside a term | n/a | [50, 33, 90] | 1.01e-13 | 4 | 4016 | 2.2e-15 / 9.62e-14 | 0 | 0 | n/a |
| `2x4:hop6>hop7` | term boundary | n/a | [105, 71, 190] | 2.17e-13 | 4 | 4016 | 9.01e-15 / 2.03e-13 | 0 | 0 | n/a |
| `2x4:hop7` | inside a term | n/a | [55, 38, 100] | 1.16e-13 | 4 | 4016 | 6.74e-15 / 1.07e-13 | 0 | 0 | n/a |
| `2x4:hop7>hop8` | term boundary | n/a | [91, 62, 160] | 1.83e-13 | 4 | 4016 | 7.76e-15 / 1.71e-13 | 0 | 0 | n/a |
| `2x4:hop8` | inside a term | n/a | [36, 25, 60] | 6.76e-14 | 4 | 4016 | 1.56e-15 / 6.48e-14 | 0 | 0 | n/a |
| `2x4:hop8>hop9` | term boundary | n/a | [59, 42, 100] | 1.1e-13 | 4 | 4016 | 2.39e-15 / 1.06e-13 | 0 | 0 | n/a |
| `2x4:hop9` | inside a term | n/a | [23, 18, 40] | 4.27e-14 | 4 | 4016 | 9.14e-16 / 4.08e-14 | 0 | 0 | n/a |
| `2x4:hop9>diag` | term boundary | n/a | [55, 30, 78] | 8.51e-14 | 4 | 4016 | 8.63e-16 / 8.05e-14 | 0 | 8.88e-16 | n/a |
| `2x4:hop9>plaq0` | term boundary | n/a | [128, 77, 224] | 2.38e-13 | 4 | 4016 | 3.01e-15 / 2.29e-13 | 0 | 0 | n/a |
| `2x4:plaq0` | inside a term | n/a | [105, 77, 184] | 1.95e-13 | 4 | 4016 | 2.07e-15 / 1.88e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | n/a | [280, 212, 496] | 5.32e-13 | 4 | 4016 | 5.64e-15 / 5.12e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | n/a | [385, 289, 680] | 7.26e-13 | 4 | 4016 | 7.38e-15 / 7e-13 | 0 | 0 | n/a |
| `2x4:plaq1` | inside a term | n/a | [175, 135, 312] | 3.37e-13 | 4 | 4016 | 3.87e-15 / 3.24e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | n/a | [280, 212, 496] | 5.33e-13 | 4 | 4016 | 6.39e-15 / 5.12e-13 | 0 | 0 | n/a |
| `2x4:plaq2` | inside a term | n/a | [105, 77, 184] | 1.95e-13 | 4 | 4016 | 2.08e-15 / 1.88e-13 | 0 | 0 | n/a |
| `2x4:plaq2>diag` | term boundary | n/a | [137, 93, 222] | 2.37e-13 | 4 | 4016 | 2.08e-15 / 2.28e-13 | 0 | 4.44e-16 | n/a |

### `r00-seed-000` (spinnet-start, family seed, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "the start state is prepared by the H3 start circuit (X gates for B0, h_circuits.sparse_prep_ir for the B1 fixed-symmetry start) followed by the H3 term circuits of the first n factors, with no finishing pass."; segments ['start', 'start+layer:*']
- (b) WHY (proposer's words): "the H3 start circuit prepares the encoded start vector exactly (H3 check S) and each H3 term circuit equals exp(-i theta H_gamma) on every valid state (H3 check T), so the product prepares the ansatz state after n factors."
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:B0:start` | start | n/a | [0, 0, 3] | 0 | 4 | 4 | 0 / 0 | 0 | 0 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | n/a | [301, 201, 537] | 6.03e-13 | 4 | 4 | 1.93e-14 / 5.65e-13 | 0 | 8.88e-16 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | n/a | [511, 354, 905] | 9.72e-13 | 4 | 4 | 6.31e-15 / 9.42e-13 | 0 | 8.88e-16 | n/a |
| `2x3:B1:start` | start | n/a | [4, 4, 9] | 3.36e-15 | 8 | 8 | 5.55e-17 / 3.14e-15 | 0 | 0 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | n/a | [305, 201, 543] | 5.89e-13 | 8 | 8 | 6.73e-15 / 5.69e-13 | 0 | 8.88e-16 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | n/a | [515, 354, 911] | 9.77e-13 | 8 | 8 | 8.85e-15 / 9.45e-13 | 0 | 4.44e-16 | n/a |
| `2x4:B0:start` | start | n/a | [0, 0, 4] | 0 | 4 | 4 | 0 / 0 | 0 | 0 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | n/a | [498, 316, 889] | 9.84e-13 | 4 | 4 | 2.35e-14 / 9.38e-13 | 0 | 4.44e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | n/a | [883, 576, 1569] | 2.77e-12 | 11 | 11 | 8.87e-13 / 1.64e-12 | 0 | 8.88e-16 | n/a |
| `2x4:B1:start` | start | n/a | [7, 4, 10] | 5.51e-15 | 16 | 16 | 6.21e-17 / 5.23e-15 | 0 | 0 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | n/a | [505, 316, 895] | 9.75e-13 | 16 | 16 | 9.47e-15 / 9.43e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | n/a | [890, 576, 1575] | 3.35e-12 | 24 | 24 | 1.41e-12 / 1.64e-12 | 0 | 8.88e-16 | n/a |

## 3. Rejected candidates

None.

## 4. Loop state

- dupflux-bulk: verdict n/a; runs used 0; live families ['seed']; retired []
- dupflux-start: verdict n/a; runs used 0; live families ['seed']; retired []
- spinnet-bulk: verdict n/a; runs used 0; live families ['seed']; retired []
- spinnet-start: verdict n/a; runs used 0; live families ['seed']; retired []


# Level after round 1

Source: `compress_h/levels/assembly-r01.json`; rules from `compress_h/lean_rules.json` (build log sha256 `e71158a899fdcbdc2f639018839f767b42e69d828bd004f56eb7c84ddc3b052f`).  Every number below is read from `compress_h/levels/round-01.json`.

## 1. Level table

| encoding | unit | key before | key after | -ln P0 after (H2-2 / Helios-1) | pieces | X1 | valid |
|---|---|---|---|---|---|---|---|
| dupflux | U1 2x3 HD | [687, 537, 735] | [667, 524, 707] | 0.8812 / 1.4447 | 1 | 7.47e-13 | True |
| dupflux | U1 2x3 HPD | [859, 610, 899] | [819, 604, 859] | 1.0860 / 1.7774 | 3 | 9.12e-13 | True |
| dupflux | U1 2x4 HD | [1107, 809, 1258] | [1079, 789, 1218] | 1.4291 / 2.3500 | 1 | 2.73e-12 | True |
| dupflux | U1 2x4 HPD | [1480, 947, 1606] | [1369, 911, 1541] | 1.8128 / 2.9723 | 3 | 6.11e-12 | True |
| dupflux | U2 2x3 HD | [1374, 942, 1470] | [1334, 917, 1414] | 1.7697 / 2.9055 | 1 | 1.71e-12 | True |
| dupflux | U2 2x3 HPD | [1718, 1220, 1798] | [1638, 1208, 1718] | 2.1716 / 3.5636 | 6 | 1.94e-12 | True |
| dupflux | U2 2x4 HD | [2214, 1286, 2516] | [2158, 1258, 2436] | 2.8649 / 4.7063 | 1 | 4.89e-12 | True |
| dupflux | U2 2x4 HPD | [2960, 1840, 3212] | [2738, 1814, 3082] | 3.6283 / 5.9599 | 6 | 5.37e-12 | True |
| dupflux | U3 2x3 B0 HD L=1 | [687, 537, 738] | [212, 157, 198] | 0.2756 / 0.4553 | 1 | 2.71e-13 | True |
| dupflux | U3 2x3 B0 HPD L=1 | [859, 610, 902] | [364, 212, 341] | 0.4768 / 0.7845 | 1 | 3.97e-13 | True |
| dupflux | U3 2x3 B1 HD L=1 | [691, 537, 744] | [282, 220, 244] | 0.3707 / 0.6101 | 1 | 2.99e-13 | True |
| dupflux | U3 2x3 B1 HPD L=1 | [863, 610, 908] | [434, 275, 387] | 0.5706 / 0.9381 | 1 | 4.49e-13 | True |
| dupflux | U3 2x4 B0 HD L=1 | [1107, 809, 1262] | [326, 229, 291] | 0.4222 / 0.6978 | 1 | 3.9e-13 | True |
| dupflux | U3 2x4 B0 HPD L=1 | [1480, 947, 1610] | [631, 325, 574] | 0.8260 / 1.3647 | 1 | 2.45e-12 | True |
| dupflux | U3 2x4 B1 HD L=1 | [1114, 809, 1268] | [424, 316, 349] | 0.5563 / 0.9154 | 1 | 4.26e-13 | True |
| dupflux | U3 2x4 B1 HPD L=1 | [1487, 947, 1616] | [729, 413, 632] | 0.9581 / 1.5805 | 1 | 2.63e-12 | True |
| dupflux | U4 2x3 B0 HD L=2 | [1374, 942, 1473] | [879, 624, 905] | 1.1595 / 1.9027 | 2 | 9.85e-13 | True |
| dupflux | U4 2x3 B0 HD L=3 | [2061, 1347, 2208] | [1546, 1017, 1612] | 2.0470 / 3.3625 | 2 | 1.74e-12 | True |
| dupflux | U4 2x3 B0 HPD L=2 | [1718, 1220, 1801] | [1183, 816, 1200] | 1.5667 / 2.5748 | 4 | 1.29e-12 | True |
| dupflux | U4 2x3 B0 HPD L=3 | [2577, 1830, 2700] | [2002, 1420, 2059] | 2.6497 / 4.3584 | 7 | 2.85e-12 | True |
| dupflux | U4 2x3 B1 HD L=2 | [1378, 942, 1479] | [949, 687, 951] | 1.2535 / 2.0563 | 2 | 1.04e-12 | True |
| dupflux | U4 2x3 B1 HD L=3 | [2065, 1347, 2214] | [1616, 1080, 1658] | 2.1426 / 3.5177 | 2 | 1.77e-12 | True |
| dupflux | U4 2x3 B1 HPD L=2 | [1722, 1220, 1807] | [1253, 879, 1246] | 1.6579 / 2.7258 | 4 | 1.34e-12 | True |
| dupflux | U4 2x3 B1 HPD L=3 | [2581, 1830, 2706] | [2072, 1483, 2105] | 2.7474 / 4.5156 | 7 | 2.23e-12 | True |
| dupflux | U4 2x4 B0 HD L=2 | [2214, 1286, 2520] | [1405, 889, 1509] | 1.8505 / 3.0471 | 2 | 3.58e-12 | True |
| dupflux | U4 2x4 B0 HD L=3 | [3321, 1763, 3778] | [2484, 1358, 2727] | 3.2854 / 5.4025 | 2 | 2.94e-12 | True |
| dupflux | U4 2x4 B0 HPD L=2 | [2960, 1840, 3216] | [2000, 1181, 2115] | 2.6390 / 4.3372 | 4 | 7.89e-12 | True |
| dupflux | U4 2x4 B0 HPD L=3 | [4440, 2733, 4822] | [3369, 2084, 3656] | 4.4522 / 7.3226 | 7 | 3.81e-12 | True |
| dupflux | U4 2x4 B1 HD L=2 | [2221, 1286, 2526] | [1503, 952, 1567] | 1.9888 / 3.2686 | 2 | 1.67e-12 | True |
| dupflux | U4 2x4 B1 HD L=3 | [3328, 1763, 3784] | [2582, 1421, 2785] | 3.4166 / 5.6173 | 2 | 3.04e-12 | True |
| dupflux | U4 2x4 B1 HPD L=2 | [2967, 1840, 3222] | [2098, 1269, 2173] | 2.7742 / 4.5558 | 4 | 4.53e-12 | True |
| dupflux | U4 2x4 B1 HPD L=3 | [4447, 2733, 4828] | [3467, 2172, 3714] | 4.5883 / 7.5421 | 7 | 4.09e-12 | True |
| spinnet | U1 2x3 HD | [301, 201, 534] | [294, 197, 529] | 0.3881 / 0.6394 | 1 | 5.94e-13 | True |
| spinnet | U1 2x3 HPD | [511, 354, 902] | [445, 300, 801] | 0.5883 / 0.9640 | 1 | 8.82e-13 | True |
| spinnet | U1 2x4 HD | [498, 316, 885] | [489, 312, 878] | 0.6440 / 1.0538 | 1 | 9.82e-13 | True |
| spinnet | U1 2x4 HPD | [883, 576, 1565] | [758, 464, 1361] | 1.0093 / 1.6836 | 1 | 4.77e-12 | True |
| spinnet | U2 2x3 HD | [602, 399, 1068] | [588, 392, 1058] | 0.7802 / 1.2827 | 1 | 1.2e-12 | True |
| spinnet | U2 2x3 HPD | [1022, 705, 1804] | [890, 598, 1602] | 1.1770 / 1.9375 | 1 | 1.8e-12 | True |
| spinnet | U2 2x4 HD | [996, 624, 1770] | [978, 618, 1756] | 1.2962 / 2.1245 | 1 | 2.64e-12 | True |
| spinnet | U2 2x4 HPD | [1766, 1143, 3130] | [1516, 921, 2722] | 2.0179 / 3.3664 | 1 | 3.28e-12 | True |
| spinnet | U3 2x3 B0 HD L=1 | [301, 201, 537] | [179, 127, 295] | 0.2313 / 0.3810 | 1 | 3.56e-13 | True |
| spinnet | U3 2x3 B0 HPD L=1 | [511, 354, 905] | [358, 271, 563] | 0.4724 / 0.7898 | 1 | 6.2e-13 | True |
| spinnet | U3 2x3 B1 HD L=1 | [305, 201, 543] | [201, 144, 408] | 0.2597 / 0.4273 | 1 | 4.6e-13 | True |
| spinnet | U3 2x3 B1 HPD L=1 | [515, 354, 911] | [383, 293, 682] | 0.5055 / 0.8474 | 1 | 7.51e-13 | True |
| spinnet | U3 2x4 B0 HD L=1 | [498, 316, 889] | [276, 186, 433] | 0.3580 / 0.6026 | 1 | 5.16e-13 | True |
| spinnet | U3 2x4 B0 HPD L=1 | [883, 576, 1569] | [602, 409, 1112] | 0.7819 / 1.3180 | 1 | 2.86e-12 | True |
| spinnet | U3 2x4 B1 HD L=1 | [505, 316, 895] | [323, 214, 638] | 0.4163 / 0.6902 | 1 | 7.24e-13 | True |
| spinnet | U3 2x4 B1 HPD L=1 | [890, 576, 1575] | [649, 437, 1317] | 0.8426 / 1.4217 | 1 | 3.58e-12 | True |
| spinnet | U4 2x3 B0 HD L=2 | [602, 399, 1071] | [473, 322, 824] | 0.6214 / 1.0222 | 2 | 9.19e-13 | True |
| spinnet | U4 2x3 B0 HD L=3 | [903, 597, 1605] | [767, 517, 1353] | 1.0121 / 1.6641 | 2 | 1.53e-12 | True |
| spinnet | U4 2x3 B0 HPD L=2 | [1022, 705, 1807] | [803, 569, 1364] | 1.0591 / 1.7427 | 2 | 1.49e-12 | True |
| spinnet | U4 2x3 B0 HPD L=3 | [1533, 1056, 2709] | [1248, 867, 2165] | 1.6423 / 2.7019 | 2 | 2.76e-12 | True |
| spinnet | U4 2x3 B1 HD L=2 | [606, 399, 1077] | [495, 339, 937] | 0.6494 / 1.0682 | 2 | 1.05e-12 | True |
| spinnet | U4 2x3 B1 HD L=3 | [907, 597, 1611] | [789, 534, 1466] | 1.0423 / 1.7122 | 2 | 1.64e-12 | True |
| spinnet | U4 2x3 B1 HPD L=2 | [1026, 705, 1813] | [828, 591, 1483] | 1.0883 / 1.7889 | 2 | 1.62e-12 | True |
| spinnet | U4 2x3 B1 HPD L=3 | [1537, 1056, 2715] | [1273, 889, 2284] | 1.6786 / 2.7639 | 2 | 2.48e-12 | True |
| spinnet | U4 2x4 B0 HD L=2 | [996, 624, 1774] | [765, 492, 1311] | 1.0002 / 1.6500 | 2 | 2.37e-12 | True |
| spinnet | U4 2x4 B0 HD L=3 | [1494, 932, 2659] | [1254, 798, 2189] | 1.6505 / 2.7189 | 2 | 2.47e-12 | True |
| spinnet | U4 2x4 B0 HPD L=2 | [1766, 1143, 3134] | [1360, 866, 2473] | 1.7915 / 3.0019 | 2 | 5.51e-12 | True |
| spinnet | U4 2x4 B0 HPD L=3 | [2649, 1710, 4699] | [2118, 1323, 3834] | 2.7978 / 4.6825 | 2 | 4.17e-12 | True |
| spinnet | U4 2x4 B1 HD L=2 | [1003, 624, 1780] | [812, 520, 1516] | 1.0657 / 1.7583 | 2 | 1.7e-12 | True |
| spinnet | U4 2x4 B1 HD L=3 | [1501, 932, 2665] | [1301, 826, 2394] | 1.7118 / 2.8232 | 2 | 2.78e-12 | True |
| spinnet | U4 2x4 B1 HPD L=2 | [1773, 1143, 3140] | [1407, 894, 2678] | 1.8551 / 3.1082 | 2 | 4.59e-12 | True |
| spinnet | U4 2x4 B1 HPD L=3 | [2656, 1710, 4705] | [2165, 1351, 4039] | 2.8629 / 4.7904 | 2 | 4.49e-12 | True |

Proven lower bounds (plan section 1): start circuit of the B=1 start only; layers have only trivial bounds.

| cell | B=1 start bound (two-qubit gates) | best B=1 start key | proof |
|---|---|---|---|
| dupflux 2x3 | [2] | [3, 3, 8] | argument on paper, not Lean (product_over_components) |
| spinnet 2x3 | [2] | [3, 3, 8] | argument on paper, not Lean (product_over_components) |
| dupflux 2x4 | [3] | [5, 5, 12] | argument on paper, not Lean (product_over_components) |
| spinnet 2x4 | [3] | [5, 5, 12] | argument on paper, not Lean (product_over_components) |

## 2. Adopted candidates

### `r01-diagfold-001` (dupflux-bulk, family diagfold, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "the diag factor becomes one diagonal block per vertex (corner: phase on the parity of its two flux bits; interior: phases on the flux parity P, on P*iw and on iw) plus single-wire phases, all solved once from the diag generator on the valid codes of both sectors; a block may leave the diag across every whole term whose generator commutes with it on both sectors and then enter the tail (head) gates of the next term that commute with it on the whole register; a corner block is one rzz or a cx-p-cx and an interior block a two-CX fold onto any duplicated-flux copy of its wires; position and form of every block are chosen by coordinate descent on the pp2-finished key at fixed reference angles, and the plain H3 circuit is kept unless beaten."; segments ['term:diag', 'pair:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "every block is a diagonal operator equal on each valid code to its part of exp(-i theta H_diag) (linear identity in the features checked to 1e-10, duplicated-flux wires are equal on valid codes, folds are undone), it crosses only whole terms whose generator commutes with it on both sectors (their exact unitaries commute with it on the valid subspace, which every term circuit preserves) and inside a term only gates that commute with it on the whole register, so the segment equals the ordered product on the valid states up to one global phase, and the choice reads gate counts at fixed angles only (one skeleton, angles -theta w affine)."
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag` | inside a term | [18, 5, 19] | [14, 5, 15] | 4.93e-14 | 4 | 4412 | 0 / 2.72e-14 | 0 | 8.88e-16 | n/a |
| `2x3:diag|hop0` | layer boundary | [144, 119, 165] | [136, 116, 161] | 1.98e-13 | 4 | 4412 | 3.32e-15 / 1.69e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [687, 537, 735] | [674, 541, 732] | 7.81e-13 | 4 | 4412 | 1.36e-14 / 7.35e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1374, 942, 1470] | [1347, 945, 1465] | 1.76e-12 | 4 | 4412 | 2.52e-13 / 1.47e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [859, 610, 899] | [855, 610, 899] | 9.62e-13 | 4 | 4412 | 1.59e-14 / 9.09e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1718, 1220, 1798] | [1710, 1220, 1798] | 2.04e-12 | 4 | 4412 | 1.64e-13 / 1.82e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop6>diag` | term boundary | [66, 40, 55] | [62, 39, 51] | 9.73e-14 | 4 | 4412 | 2.97e-16 / 6.57e-14 | 0 | 4.44e-16 | n/a |
| `2x4:diag` | inside a term | [28, 5, 26] | [24, 5, 22] | 7.82e-14 | 4 | 4016 | 0 / 3.66e-14 | 0 | 1.78e-15 | n/a |
| `2x4:diag|hop0` | layer boundary | [154, 119, 172] | [146, 116, 168] | 3.63e-13 | 4 | 4016 | 1.81e-13 / 1.78e-13 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1107, 809, 1258] | [1086, 818, 1255] | 2.94e-12 | 4 | 4016 | 1.66e-12 / 1.24e-12 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2214, 1286, 2516] | [2171, 1299, 2511] | 5.05e-12 | 4 | 4016 | 2.5e-12 / 2.47e-12 | 8.03e-28 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1480, 947, 1606] | [1468, 950, 1606] | 6.11e-12 | 4 | 4016 | 3.97e-12 / 1.61e-12 | 8.16e-26 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2960, 1840, 3212] | [2936, 1845, 3212] | 1.28e-11 | 4 | 4016 | 9.19e-12 / 3.22e-12 | 7.48e-26 | 8.88e-16 | n/a |
| `2x4:hop9>diag` | term boundary | [76, 40, 62] | [72, 39, 58] | 1.04e-13 | 4 | 4016 | 3.65e-16 / 7.52e-14 | 0 | 8.88e-16 | n/a |
| `2x4:plaq2>diag` | term boundary | [116, 61, 116] | [114, 60, 114] | 6.77e-13 | 4 | 4016 | 5.24e-13 / 1.32e-13 | 3.37e-28 | 4.44e-16 | n/a |

### `r01-finish-001` (dupflux-bulk, family finish, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "pp2 peephole, then every pair CX(c,t) ... CX(c,t) whose middle holds only Z-type (rz/p) or only Y-type (ry) rotations on t plus gates that avoid t and are diagonal on c becomes one rzz(c,t) (Y-type: dressed by rx(+-pi/2) on t), repeated with pp2 to a fixed point."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "the middle gates that avoid t and are diagonal on c (or use c as a CX control) commute with CX(c,t) and with Z_c, and the t-rotations live on t alone, so CX R_A(theta) CX = exp(-i theta/2 Z_c A_t) (A = Z: rzz_as_cx_rz_cx, plus a global phase for p; A = Y: exp_conj_cx_yt with the frame rx(-pi/2) Z rx(pi/2) = Y) is the same operator at every angle, with a parameter that is the affine sum of the merged rotation parameters."
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `cx_conj_yt`: Compress2x4.cx_conj_yt (`lean/Compress2x4/Ucr.lean`): W1: one CNOT from control i into the target turns Y_t into Z_i Y_t.; stays numerical: ['(hit : i ≠ t)']
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:plaq1>diag` | term boundary | [106, 61, 109] | [104, 61, 107] | 1.25e-13 | 4 | 4412 | 7.97e-16 / 1.21e-13 | 0 | 1.78e-15 | n/a |

### `r01-frameshare-001` (dupflux-bulk, family frameshare, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "carry the interior-vertex coupling basis: the closing edge block of a term (constant single-label multiplexed Ry on the intertwiner wire, controlled by the vertex's three flux bits) is carried past every later term that commutes with it exactly and merged with the next opening block at that vertex into one block (8 CX; 5 two-qubit gates when the product is -1 on the label; nothing when it is +1); blocks are placed in the folded or the raw flux frame per term kind (4 placements), each finished with pp2, and the lowest (n_2q, 2q depth, n_1q) wins."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "each term equals G_close T_stripped G_open exactly on the whole register (fold CNOTs only relabel the block's controls, the other gates beside it act on other wires), a carried G crosses only whole terms that commute with it on every state (checked by simulation at fixed reference angles, independent of the case angles), two single-label operators on one label multiply label by label, and the choice among placements uses gate counts only, which do not depend on the angles, so the gate list is one skeleton with constant block angles."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `conj_merge`: CompressVqe.conj_merge (`lean/CompressVqe/Seed.lean`): `conj_merge`: two terms in the same frame W (W W' = 1) share it: (W' A W)(W' B W) = W' (A B) W.; stays numerical: ["(hW : W * W' = 1)"]
  - rule `conj_merge_through`: CompressVqe.conj_merge_through (`lean/CompressVqe/Seed.lean`): `conj_merge_through`: an operator M that commutes with the frame W can sit between the two terms: (W' A W) M (W' B W) = W' (A M B) W.; stays numerical: ["(hW : W * W' = 1)", '(hM : W * M = M * W)']
  - rule `exp_comm_indep_angles`: CompressVqe.exp_comm_indep_angles (`lean/CompressVqe/Seed.lean`): `exp_comm_indep_angles`: if A B = B A, then e^{aA} e^{bB} = e^{bB} e^{aA} for all a, b (independent angles): commuting terms may be reordered whatever their angles.; stays numerical: ['(h : A * B = B * A)']
  - rule `ccz_phase`: Compress2x4.ccz_phase (`lean/Compress2x4/Bits.lean`): The phase identity behind the doubly-controlled Z built from three controlled phases and two CNOTs: pi/2 (b c - (a xor b) c + a c) = pi a b c for bits a, b, c.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0` | inside a term | [126, 114, 146] | [126, 114, 142] | 1.44e-13 | 4 | 4412 | 2.53e-15 / 1.37e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [669, 536, 716] | [653, 524, 692] | 7.2e-13 | 4 | 4412 | 1.55e-14 / 6.83e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [674, 541, 732] | [671, 525, 711] | 7.43e-13 | 4 | 4412 | 1.49e-14 / 7.05e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1347, 945, 1465] | [1342, 918, 1422] | 1.72e-12 | 4 | 4412 | 2.77e-13 / 1.41e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [855, 610, 899] | [835, 591, 865] | 9.14e-13 | 4 | 4412 | 1.54e-14 / 8.69e-13 | 0 | 4.44e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1710, 1220, 1798] | [1643, 1171, 1690] | 1.88e-12 | 4 | 4412 | 1.31e-13 / 1.7e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop1>hop2` | term boundary | [149, 119, 118] | [148, 118, 114] | 1.3e-13 | 4 | 4412 | 1.99e-15 / 1.21e-13 | 0 | 0 | n/a |
| `2x3:hop2` | inside a term | [101, 90, 82] | [100, 90, 78] | 8.82e-14 | 4 | 4412 | 1.58e-15 / 8.25e-14 | 0 | 0 | n/a |
| `2x3:hop4` | inside a term | [121, 98, 164] | [121, 97, 160] | 1.53e-13 | 4 | 4412 | 1.41e-15 / 1.47e-13 | 0 | 0 | n/a |
| `2x3:hop4>hop5` | term boundary | [231, 184, 314] | [231, 183, 310] | 2.96e-13 | 4 | 4412 | 2.97e-15 / 2.84e-13 | 0 | 0 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [184, 112, 164] | [176, 105, 154] | 1.71e-13 | 4 | 4412 | 1.04e-15 / 1.64e-13 | 0 | 0 | n/a |
| `2x4:hop0` | inside a term | [126, 114, 146] | [126, 114, 142] | 3.8e-13 | 4 | 4016 | 2.4e-13 / 1.37e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [1079, 808, 1232] | [1055, 789, 1196] | 2.18e-12 | 4 | 4016 | 9.77e-13 / 1.16e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1086, 818, 1255] | [1083, 790, 1222] | 2.73e-12 | 4 | 4016 | 1.5e-12 / 1.19e-12 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2171, 1299, 2511] | [2166, 1259, 2444] | 5.18e-12 | 4 | 4016 | 2.72e-12 / 2.39e-12 | 1.02e-28 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1468, 950, 1606] | [1440, 924, 1550] | 5.86e-12 | 4 | 4016 | 3.83e-12 / 1.54e-12 | 6.71e-26 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2936, 1845, 3212] | [2826, 1788, 3020] | 1.11e-11 | 4 | 4016 | 7.87e-12 / 3.01e-12 | 1.31e-26 | 4.44e-16 | n/a |
| `2x4:hop1>hop2` | term boundary | [149, 119, 118] | [148, 118, 114] | 1.96e-13 | 4 | 4016 | 7.06e-14 / 1.21e-13 | 0 | 0 | n/a |
| `2x4:hop2` | inside a term | [101, 90, 82] | [100, 90, 78] | 2.44e-13 | 4 | 4016 | 1.59e-13 / 8.25e-14 | 0 | 0 | n/a |
| `2x4:hop4` | inside a term | [121, 98, 164] | [121, 97, 160] | 1.53e-13 | 4 | 4016 | 1.37e-15 / 1.47e-13 | 0 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | [250, 181, 326] | [250, 179, 318] | 3.11e-13 | 4 | 4016 | 2.37e-15 / 2.99e-13 | 0 | 0 | n/a |
| `2x4:hop5` | inside a term | [129, 92, 162] | [129, 92, 158] | 1.6e-13 | 4 | 4016 | 1.13e-15 / 1.51e-13 | 0 | 0 | n/a |
| `2x4:hop5>hop6` | term boundary | [252, 195, 264] | [252, 194, 256] | 5.81e-13 | 4 | 4016 | 3.14e-13 / 2.61e-13 | 0 | 0 | n/a |
| `2x4:hop7` | inside a term | [121, 98, 164] | [121, 97, 160] | 1.53e-13 | 4 | 4016 | 1.09e-15 / 1.47e-13 | 0 | 0 | n/a |
| `2x4:hop7>hop8` | term boundary | [231, 184, 314] | [231, 183, 310] | 5.38e-13 | 4 | 4016 | 2.47e-13 / 2.84e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [289, 181, 258] | [281, 176, 248] | 2.49e-12 | 4 | 4016 | 1.93e-12 / 2.65e-13 | 8.54e-26 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [385, 234, 348] | [369, 225, 328] | 3.58e-12 | 4 | 4016 | 2.98e-12 / 3.49e-13 | 6.28e-26 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [297, 179, 274] | [289, 175, 264] | 2.57e-12 | 4 | 4016 | 2.1e-12 / 2.82e-13 | 3.51e-26 | 0 | n/a |

### `r01-termresynth-001` (dupflux-bulk, family termresynth, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "re-synthesise every plaquette term from the H3 circuit's corner frames and ladder: replace the per-corner flags g = third AND q by exact dark indicators d = (third XOR x) AND q (one in-place CX + one Margolus relative-phase Toffoli per interior corner), either OR them into one flag G (relative-phase OR tree; spare wires obtained by clearing a duplicated link copy outside the plaquette with one CX, also used instead of 2-CX in-frame clears) and rotate with a multiplexor over (x, G), or rotate with a multiplexor over (x, d); move each CCZ sign correction of the frame into the rotation as a relative-phase Toffoli flip of the target around the parity walk (3 CX instead of 5); Walsh support and walk re-solved on the theta-free table (exhaustive for 4 controls, MILP for 5, LP above); the variant with the lowest (n_2q, 2q depth, n_1q) is kept."; segments ['term:*', 'group:plaqs']
- (b) WHY (proposer's words): "the frame F (H3's without its flags and CCZ blocks) maps the plaquette generator to X_t (x) diag(s Phi) on the occupied strings, where the sign s = (-1)^((NOT x) AND third) of each removed CCZ is restored exactly by flipping t with that bit inside the diagonal walk, Phi is a function of the multiplexor's controls on every occupied string (checked at build), the flag computation C and the flips are permutations times phases diagonal on wires other than t, so they cancel against their inverses and F^-1 C^-1 M C F = exp(-i theta h) on every valid state; a cleared link copy is restored by the same CX because the plaquette never changes that link."
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `ucr_comm_ctrl_phase`: Compress2x4.ucr_comm_ctrl_phase (`lean/Compress2x4/Conj.lean`): Flags (linsynth._flag_gates): a uniformly controlled rotation commutes with any phase that is diagonal in its control labels (here: the relative phase of a Margolus/RC3X AND whose inputs and output are all controls of the multiplexor), so a relative-phase compute ... uncompute pair around it cancels (with `relphase_cancel`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `exp_agree_mulVec`: Compress2x4.exp_agree_mulVec (`lean/Compress2x4/Exp.lean`): Vector form: the exponentials agree on every vector fixed by the projector.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)', '(hv : P *ᵥ v = v)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `xorLinear_conj_flip`: Compress2x4.xorLinear_conj_flip (`lean/Compress2x4/Bits.lean`): Conjugating an X-string by a CNOT network gives the X-string of the transformed flip vector.; stays numerical: ['(hL : XorLinear L)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `ccz_phase`: Compress2x4.ccz_phase (`lean/Compress2x4/Bits.lean`): The phase identity behind the doubly-controlled Z built from three controlled phases and two CNOTs: pi/2 (b c - (a xor b) c + a c) = pi a b c for bits a, b, c.; stays numerical: none
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:plaq0` | inside a term | [88, 55, 74] | [74, 38, 80] | 7.32e-14 | 4 | 4412 | 1.54e-15 / 6.94e-14 | 0 | 0 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [176, 105, 154] | [156, 78, 152] | 1.56e-13 | 4 | 4412 | 2.16e-15 / 1.47e-13 | 0 | 0 | n/a |
| `2x3:plaq1` | inside a term | [96, 57, 90] | [82, 40, 72] | 8.21e-14 | 4 | 4412 | 8.19e-16 / 7.81e-14 | 0 | 0 | n/a |
| `2x4:plaq0` | inside a term | [88, 55, 74] | [74, 38, 80] | 7.34e-14 | 4 | 4016 | 1.16e-15 / 6.94e-14 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [369, 225, 328] | [302, 131, 326] | 3.18e-13 | 4 | 4016 | 3.16e-15 / 3.03e-13 | 0 | 0 | n/a |
| `2x4:plaq1` | inside a term | [201, 126, 184] | [146, 57, 174] | 1.63e-13 | 4 | 4016 | 1.8e-15 / 1.56e-13 | 0 | 0 | n/a |
| `2x4:plaq2` | inside a term | [96, 57, 90] | [82, 39, 72] | 8.24e-14 | 4 | 4016 | 8.19e-16 / 7.81e-14 | 0 | 0 | n/a |

### `r01-startreach-001` (dupflux-start, family startreach, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "B=1 start as a one-hot (W-type) preparation with one rzz-form controlled-ry per extra branch (3 two-qubit gates at 2x3, 5 at 2x4, against 4 and 7); every layer-1 hop (c2x4 rpkg_lin) and plaquette (cfg_t_lin) synthesised only on the blocks of its term graph touched by the sign-independent reachable set (where cheaper than the H3 term at the fixed reference angle 0.37), diagonal group as in H3; then every two-qubit gate with a qubit constant on the state's support (or a diagonal gate seeing at most 3 of its 4 pair values), read from sparse simulations at two fixed generic reference angle sets and all sign patterns, is replaced by its one-qubit reduct; then the pp2 finishing pass."; segments ['start', 'start+layer:*']
- (b) WHY (proposer's words): "the one-hot start equals cos(a) u1 + sin(a) u on every sign pattern (cry_as_rzz, cx_xorLinear), each restricted term equals exp(-i theta H_gamma) on every string of the blocks its reachable set touches so by induction the state stays exact (agree_on_reachable_n, circuit_exact_on_reachable), each reduced gate agrees with the original on every column of the support (kron_agree_of_support, up to one global phase for the diagonal case) and the support at a generic reference point contains the support at every angle set (amplitudes are trigonometric polynomials in the angles), and pp2 only rewrites operator identities."
  - rule `agree_on_reachable_n`: Compress2x4.agree_on_reachable_n (`lean/Compress2x4/Reach.lean`): theorem agree_on_reachable_n (U V : ℕ → M → M) (S : ℕ → Set M) (hagree : ∀ i, ∀ x ∈ S i, V i x = U i x) (hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1)) : ∀ k, ∀ x ∈ S 0, run V k x = run U k x ∧ run U k x ∈ S k; stays numerical: ['(hagree : ∀ i, ∀ x ∈ S i, V i x = U i x)', '(hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1))']
  - rule `circuit_exact_on_reachable`: Compress2x4.circuit_exact_on_reachable (`lean/Compress2x4/Glue.lean`): G3: per-step agreement on vectors supported on S_i and the reachability map S_i -> S_{i+1} of the exact steps give: the candidate circuit equals the exact one on the reference basis vector (and every vector supported on S_0).; stays numerical: ['(hagree : ∀ i v, (∀ p, p ∉ S i → v p = 0) → V i v = U i v)', '(hmap : ∀ i v, (∀ p, p ∉ S i → v p = 0) → ∀ p, p ∉ S (i + 1) → U i v p = 0)', '(hv : ∀ p, p ∉ S 0 → v p = 0)']
  - rule `exp_step_maps`: Compress2x4.exp_step_maps (`lean/Compress2x4/Glue.lean`): G2 in the form G3 needs: an exact step exp(M) with M block diagonal for C = S_{i+1} ⊇ S_i maps vectors supported on S_i to vectors supported on S_{i+1}.; stays numerical: ['(hsub : Si ⊆ Sj)', '(hM : ∀ i j, (i ∈ Sj ∧ j ∉ Sj) ∨ (i ∉ Sj ∧ j ∈ Sj) → M i j = 0)', '(hv : ∀ p, p ∉ Si → v p = 0)']
  - rule `exp_mulVec_supported`: Compress2x4.exp_mulVec_supported (`lean/Compress2x4/Glue.lean`): theorem exp_mulVec_supported (M : Matrix ι ι ℂ) (C : Set ι) [DecidablePred (· ∈ C)] (hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0) (v : ι → ℂ) (hv : ∀ i, i ∉ C → v i = 0) : ∀ i, i ∉ C → (exp M *ᵥ v) i = 0; stays numerical: ['(hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0)', '(hv : ∀ i, i ∉ C → v i = 0)']
  - rule `kron_agree_of_support`: Compress2x4.kron_agree_of_support (`lean/Compress2x4/Glue.lean`): theorem kron_agree_of_support (W U : Matrix σ σ ℂ) (T : Set σ) (hcol : ∀ i, ∀ j ∈ T, W i j = U i j) (v : σ × τ → ℂ) (hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0) : (W ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v = (U ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v; stays numerical: ['(hcol : ∀ i, ∀ j ∈ T, W i j = U i j)', '(hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `cx_xorLinear`: Compress2x4.cx_xorLinear (`lean/Compress2x4/Bits.lean`): theorem cx_xorLinear {n : ℕ} (c t : Fin n) (hct : c ≠ t) : XorLinear (cxE c t hct); stays numerical: ['(hct : c ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [687, 537, 738] | [232, 168, 190] | 2.35e-13 | 4 | 4 | 2.05e-14 / 1.99e-13 | 0 | 4.44e-16 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [859, 610, 902] | [378, 222, 327] | 3.67e-13 | 4 | 4 | 1.95e-15 / 3.5e-13 | 0 | 0 | n/a |
| `2x3:B1:start` | start | [4, 4, 9] | [3, 3, 8] | 5.52e-15 | 8 | 8 | 1.64e-16 / 5.23e-15 | 0 | 0 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [691, 537, 744] | [297, 230, 241] | 2.73e-13 | 8 | 8 | 1.36e-15 / 2.55e-13 | 0 | 8.88e-16 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [863, 610, 908] | [443, 284, 378] | 4.28e-13 | 8 | 8 | 1.94e-15 / 4.06e-13 | 0 | 4.44e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [1107, 809, 1262] | [355, 245, 278] | 3.36e-13 | 4 | 4 | 2.4e-14 / 2.92e-13 | 0 | 4.44e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [1480, 947, 1610] | [655, 340, 554] | 2.4e-12 | 11 | 11 | 1.51e-12 / 5.96e-13 | 8.7e-28 | 8.88e-16 | n/a |
| `2x4:B1:start` | start | [7, 4, 10] | [5, 5, 12] | 9.9e-15 | 16 | 16 | 1.7e-16 / 9.41e-15 | 0 | 0 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [1114, 809, 1268] | [445, 329, 344] | 3.9e-13 | 16 | 16 | 2.33e-15 / 3.65e-13 | 0 | 0 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [1487, 947, 1616] | [745, 426, 620] | 2.6e-12 | 24 | 24 | 1.64e-12 / 6.69e-13 | 4.29e-28 | 1.78e-15 | n/a |

### `r01-frameshare-001` (spinnet-bulk, family frameshare, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "between two consecutive spin-network plaquettes P, Q the wrapper tail V_P^dag and head V_Q are fused: at every interior corner s that both plaquettes share (same three links a, b, c, same vertex bit v), the two 17-CX corner blocks (3-AND flag, corner-bit uncompute/compute, recoupling cry) become one 10-CX block S_v Z_w . CX(v,w) . UCRy_{abc->v}(r_Q^T r_P) . CX(v,w) . S_v^dag Z_w, with Q's corner-bit wires relabelled so that both plaquettes use the same corner wire w; unshared corners, gauge CZs and the inner circuits are the continued H3 gates unchanged."; segments ['pair:plaq0,plaq1', 'group:plaqs', 'pair:*', 'layer:HPD', 'layer2:HPD']
- (b) WHY (proposer's words): "on states with the scratch flags t1 = t2 = 0 each corner block equals ctrl_{abc}[Y (v,w)] ctrl_{abc}[r on v] with Y = CX(v->w).S_v Z_w the rccx(t2, v, cb) at t2 = 1 (identity at t2 = 0), so the P-tail/Q-head product at s is ctrl_{abc}[Y Rm Y] = S_v Z_w CX ctrl_{abc}(Rm) CX S_v^dag Z_w (the outer factors cancel at abc != 111), blocks on different corners act on disjoint targets with links only as controls and commute, and a reflection part Z_v of Rm equals Z_w on the input because Y must clear w there (w = abc AND v, the exactness of P's term circuit); a permutation of ancilla wires that are |0> at a term's start does not change the term."
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `agree_on_reachable`: Compress2x4.agree_on_reachable (`lean/Compress2x4/Sanity.lean`): Restriction to reachable states, two steps: if the candidate step V1 agrees with the exact step U1 on a set S1 of inputs, U1 maps S1 into S2, and V2 agrees with U2 on S2, then the two-step products agree on S1. A circuit only has to be exact on the states it can actually receive.; stays numerical: ['(h1 : ∀ x ∈ S1, V1 x = U1 x)', '(hmap : ∀ x ∈ S1, U1 x ∈ S2)', '(h2 : ∀ y ∈ S2, V2 y = U2 y)']
  - rule `z_ry_z`: Compress2x4.z_ry_z (`lean/Compress2x4/Conj.lean`): theorem z_ry_z (φ : ℝ) : pz * Ry φ * pz = Ry (-φ); stays numerical: none
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `walk_factors_comm`: Compress2x4.walk_factors_comm (`lean/Compress2x4/Pair.lean`): The factors Z_i Y_t and Z_j Y_t of the parity walk commute (i, j != t), the premise of W2.; stays numerical: ['(hi : i ≠ t)', '(hj : j ≠ t)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [511, 354, 902] | [462, 313, 797] | 8.74e-13 | 4 | 4412 | 2.45e-14 / 8.31e-13 | 0 | 4.44e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1022, 705, 1804] | [924, 623, 1594] | 1.8e-12 | 4 | 4412 | 8.86e-14 / 1.66e-12 | 0 | 8.88e-16 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [210, 154, 368] | [161, 113, 263] | 2.74e-13 | 4 | 4412 | 2.65e-15 / 2.65e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [883, 576, 1565] | [785, 483, 1355] | 4.43e-12 | 4 | 4016 | 2.54e-12 / 1.42e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [1766, 1143, 3130] | [1570, 957, 2710] | 3.2e-12 | 4 | 4016 | 2.68e-13 / 2.83e-12 | 0 | 8.88e-16 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [280, 212, 496] | [231, 163, 391] | 4.16e-13 | 4 | 4016 | 4.71e-15 / 4.01e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [385, 289, 680] | [287, 196, 470] | 4.95e-13 | 4 | 4016 | 5.59e-15 / 4.79e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [280, 212, 496] | [231, 168, 391] | 4.16e-13 | 4 | 4016 | 4.36e-15 / 4.01e-13 | 0 | 0 | n/a |

### `r01-native2q-001` (spinnet-bulk, family native2q, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass that finds every run of two-qubit gates on one qubit pair (cx, cz, cp, rzz; one-qubit gates on the two wires and, for a chosen control wire c, other two-qubit gates that touch c only through its Z basis may sit in between) in which c is a Z-control of every run gate and carries only diagonal one-qubit gates, writes the run as sum_k |k><k|_c (x) e^{i g_k} R_P(psi_k) C_k by a symbolic Clifford-frame normal form (C_k constant Clifford, psi_k and g_k affine in the gate parameters with exact rational coefficients), and re-emits it as one rzz (C_1 C_0^dag a rotation of P by a multiple of pi/2), one cx / cz (C_1 C_0^dag = R_P(k pi/2) Q, Q a Pauli anticommuting with P), or one-qubit gates only when the branches agree."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "a c-diagonal block with branches e^{i g_0} R_P(psi_0) C_0 and e^{i g_1} R_P(psi_1) Q^e C_0 equals p_c(g_1-g_0) V^dag rz(m) rzz(d) V C_0 (e = 0; m, d the half sum and half difference, V P V^dag = Z; rules rzz_as_cx_rz_cx, cry_as_rzz) or p_c(g_1-g_0) R_P((psi_0+psi_1)/2) CQ R_P((psi_0-psi_1)/2) C_0 (e = 1) as an operator identity for every angle, gates that act on c only through Z commute with every gate of such a block so the block may be moved past them, the new parameters are fixed rational combinations of the old ones plus multiples of pi/2 (skeleton and affine law kept), and every replaced 4x4 block is compared with the original at build time."
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `z_ry_z`: Compress2x4.z_ry_z (`lean/Compress2x4/Conj.lean`): theorem z_ry_z (φ : ℝ) : pz * Ry φ * pz = Ry (-φ); stays numerical: none
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `RZZ_mul_RZZ`: Compress2x4.RZZ_mul_RZZ (`lean/Compress2x4/Sanity.lean`): Two ZZ rotations on the same pair merge by adding their angles (rewrite: RZZ a RZZ b = RZZ (a + b)); in particular they commute.; stays numerical: none
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag` | inside a term | [20, 15, 25] | [14, 11, 19] | 2.89e-14 | 4 | 4412 | 0 / 2.61e-14 | 0 | 8.88e-16 | n/a |
| `2x3:diag|hop0` | layer boundary | [66, 45, 115] | [60, 42, 109] | 1.34e-13 | 4 | 4412 | 7.46e-15 / 1.22e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [301, 201, 534] | [294, 197, 529] | 5.94e-13 | 4 | 4412 | 1.35e-14 / 5.65e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [602, 399, 1068] | [588, 392, 1058] | 1.2e-12 | 4 | 4412 | 3.57e-14 / 1.13e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [462, 313, 797] | [445, 300, 801] | 8.82e-13 | 4 | 4412 | 2.45e-14 / 8.39e-13 | 0 | 4.44e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [924, 623, 1594] | [890, 598, 1602] | 1.8e-12 | 4 | 4412 | 7.86e-14 / 1.68e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop6>diag` | term boundary | [43, 30, 64] | [36, 26, 59] | 7.34e-14 | 4 | 4412 | 6.78e-16 / 6.69e-14 | 0 | 4.44e-16 | n/a |
| `2x3:hop6>plaq0` | term boundary | [128, 93, 223] | [117, 84, 220] | 2.36e-13 | 4 | 4412 | 3.34e-15 / 2.26e-13 | 0 | 8.88e-16 | n/a |
| `2x3:plaq0` | inside a term | [105, 77, 184] | [94, 68, 181] | 1.93e-13 | 4 | 4412 | 2.44e-15 / 1.86e-13 | 0 | 0 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [161, 113, 263] | [151, 104, 271] | 2.81e-13 | 4 | 4412 | 2.78e-15 / 2.72e-13 | 0 | 0 | n/a |
| `2x3:plaq1` | inside a term | [105, 77, 184] | [98, 71, 188] | 2.03e-13 | 4 | 4412 | 1.94e-15 / 1.95e-13 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | [125, 90, 209] | [112, 81, 207] | 2.29e-13 | 4 | 4412 | 2.2e-15 / 2.21e-13 | 0 | 8.88e-16 | n/a |
| `2x4:diag` | inside a term | [32, 21, 38] | [24, 16, 30] | 4.5e-14 | 4 | 4016 | 0 / 3.97e-14 | 0 | 8.88e-16 | n/a |
| `2x4:diag|hop0` | layer boundary | [78, 45, 128] | [70, 42, 120] | 1.45e-13 | 4 | 4016 | 5.86e-15 / 1.36e-13 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [498, 316, 885] | [489, 312, 878] | 9.82e-13 | 4 | 4016 | 2.28e-14 / 9.38e-13 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [996, 624, 1770] | [978, 618, 1756] | 2.64e-12 | 4 | 4016 | 6.07e-13 / 1.88e-12 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [785, 483, 1355] | [758, 464, 1361] | 4.77e-12 | 4 | 4016 | 2.82e-12 / 1.43e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [1570, 957, 2710] | [1516, 921, 2722] | 3.28e-12 | 4 | 4016 | 3.19e-13 / 2.86e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop9>diag` | term boundary | [55, 30, 78] | [46, 26, 71] | 8.6e-14 | 4 | 4016 | 8.63e-16 / 8.05e-14 | 0 | 8.88e-16 | n/a |
| `2x4:hop9>plaq0` | term boundary | [128, 77, 224] | [117, 68, 221] | 2.36e-13 | 4 | 4016 | 3.3e-15 / 2.26e-13 | 0 | 0 | n/a |
| `2x4:plaq0` | inside a term | [105, 77, 184] | [94, 68, 181] | 1.93e-13 | 4 | 4016 | 2.08e-15 / 1.86e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [231, 163, 391] | [213, 147, 396] | 4.21e-13 | 4 | 4016 | 4.75e-15 / 4.07e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [287, 196, 470] | [269, 180, 482] | 5.06e-13 | 4 | 4016 | 5.04e-15 / 4.9e-13 | 0 | 0 | n/a |
| `2x4:plaq1` | inside a term | [175, 135, 312] | [160, 121, 313] | 3.42e-13 | 4 | 4016 | 3.7e-15 / 3.29e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [231, 168, 391] | [216, 154, 399] | 4.28e-13 | 4 | 4016 | 4.11e-15 / 4.12e-13 | 0 | 0 | n/a |
| `2x4:plaq2` | inside a term | [105, 77, 184] | [98, 71, 188] | 2.02e-13 | 4 | 4016 | 1.99e-15 / 1.95e-13 | 0 | 0 | n/a |
| `2x4:plaq2>diag` | term boundary | [137, 93, 222] | [122, 83, 218] | 2.44e-13 | 4 | 4016 | 2.03e-15 / 2.34e-13 | 0 | 4.44e-16 | n/a |

### `r01-termresynth-001` (spinnet-bulk, family termresynth, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "each plaquette term is re-synthesised from ctx.term_matrix: CX fan-out from a pivot link onto the other plaquette links, greedy class-controlled Givens rotations (Gray-code uniformly controlled Ry, the class given by the pivot side and 2-3 frame-bit literals) on the recoupled vertex bits until every coupling is a pivot flip, up to two rccx AND-flags on clean ancillas, then H . (sparse Walsh phase polynomial of the pivot amplitude D, rz/rzz on a TSP-ordered parity walk, angles 2 theta w_S) . H and the inverse frame; plaquettes whose multiplexor needs more than 9 control bits (2x4 plaq1) and all other factors keep the continued H3 term circuit."; segments ['term:plaq0', 'term:plaq1', 'group:plaqs']
- (b) WHY (proposer's words): "in the theta-free frame W (fan-out, Givens rotations, AND-flags) the generator on the span of the valid image equals X_pivot (x) diag(D) (every coupling checked at build time to be the pivot partner, to 1e-11), D = sum_S w_S Z_S exactly on every constrained entry, so W^dag H_p exp(-i theta sum_S w_S Z_S Z_p) H_p W = exp(-i theta H_gamma) on every valid state of both sectors and every theta, and the rccx relative phases are diagonal on wires the middle block only reads, so they cancel."
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_agree_on_invariant`: Compress2x4.exp_agree_on_invariant (`lean/Compress2x4/Exp.lean`): Projector form: if P is idempotent, A and B agree on the range of P, and B maps the range of P into itself, then exp A and exp B agree on the range of P.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:plaq0` | inside a term | [94, 68, 181] | [77, 63, 82] | 8.38e-14 | 4 | 4412 | 1.48e-15 / 8.05e-14 | 0 | 0 | n/a |
| `2x3:plaq1` | inside a term | [98, 71, 188] | [86, 72, 91] | 9.9e-14 | 4 | 4412 | 1.11e-15 / 9.51e-14 | 0 | 0 | n/a |
| `2x4:plaq0` | inside a term | [94, 68, 181] | [77, 63, 82] | 8.34e-14 | 4 | 4016 | 8.74e-16 / 8.05e-14 | 0 | 0 | n/a |

### `r01-startreach-001` (spinnet-start, family startreach, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "B=1 start as a one-hot preparation (ry(2a) on the sin pivot, one rzz-form controlled-ry per extra branch, parity fan-out; 3 two-qubit gates at 2x3, 5 at 2x4 against 4 and 7); every layer-1 hop and plaquette either as the continued H3 term or, where cheaper at the fixed reference angle 0.37, as the c2x4 block synthesis (reach.synth_on, LP linear-reversible stage) on the sector strings of the components that the reachable set touches only; diagonal group as in H3; then every two-qubit gate with a qubit constant on the structural support (sparse simulations at two fixed generic reference angle sets, every sign pattern) is replaced by its one-qubit reduct, then the pp2 finishing pass."; segments ['start', 'start+layer:*']
- (b) WHY (proposer's words): "the one-hot start equals cos(a) u1 + sin(a) u on every sign pattern (cry_as_rzz, cx_xorLinear), each restricted term equals exp(-i theta H_gamma) on every codeword of the components its reachable set touches so by induction the state stays exact (agree_on_reachable_n, circuit_exact_on_reachable), each reduced gate agrees with the original on every column of the support (kron_agree_of_support, one global phase for the diagonal case), whose generic-point value contains the support at every angle set, and pp2 only rewrites operator identities."
  - rule `agree_on_reachable_n`: Compress2x4.agree_on_reachable_n (`lean/Compress2x4/Reach.lean`): theorem agree_on_reachable_n (U V : ℕ → M → M) (S : ℕ → Set M) (hagree : ∀ i, ∀ x ∈ S i, V i x = U i x) (hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1)) : ∀ k, ∀ x ∈ S 0, run V k x = run U k x ∧ run U k x ∈ S k; stays numerical: ['(hagree : ∀ i, ∀ x ∈ S i, V i x = U i x)', '(hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1))']
  - rule `circuit_exact_on_reachable`: Compress2x4.circuit_exact_on_reachable (`lean/Compress2x4/Glue.lean`): G3: per-step agreement on vectors supported on S_i and the reachability map S_i -> S_{i+1} of the exact steps give: the candidate circuit equals the exact one on the reference basis vector (and every vector supported on S_0).; stays numerical: ['(hagree : ∀ i v, (∀ p, p ∉ S i → v p = 0) → V i v = U i v)', '(hmap : ∀ i v, (∀ p, p ∉ S i → v p = 0) → ∀ p, p ∉ S (i + 1) → U i v p = 0)', '(hv : ∀ p, p ∉ S 0 → v p = 0)']
  - rule `exp_step_maps`: Compress2x4.exp_step_maps (`lean/Compress2x4/Glue.lean`): G2 in the form G3 needs: an exact step exp(M) with M block diagonal for C = S_{i+1} ⊇ S_i maps vectors supported on S_i to vectors supported on S_{i+1}.; stays numerical: ['(hsub : Si ⊆ Sj)', '(hM : ∀ i j, (i ∈ Sj ∧ j ∉ Sj) ∨ (i ∉ Sj ∧ j ∈ Sj) → M i j = 0)', '(hv : ∀ p, p ∉ Si → v p = 0)']
  - rule `exp_mulVec_supported`: Compress2x4.exp_mulVec_supported (`lean/Compress2x4/Glue.lean`): theorem exp_mulVec_supported (M : Matrix ι ι ℂ) (C : Set ι) [DecidablePred (· ∈ C)] (hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0) (v : ι → ℂ) (hv : ∀ i, i ∉ C → v i = 0) : ∀ i, i ∉ C → (exp M *ᵥ v) i = 0; stays numerical: ['(hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0)', '(hv : ∀ i, i ∉ C → v i = 0)']
  - rule `kron_agree_of_support`: Compress2x4.kron_agree_of_support (`lean/Compress2x4/Glue.lean`): theorem kron_agree_of_support (W U : Matrix σ σ ℂ) (T : Set σ) (hcol : ∀ i, ∀ j ∈ T, W i j = U i j) (v : σ × τ → ℂ) (hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0) : (W ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v = (U ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v; stays numerical: ['(hcol : ∀ i, ∀ j ∈ T, W i j = U i j)', '(hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `cx_xorLinear`: Compress2x4.cx_xorLinear (`lean/Compress2x4/Bits.lean`): theorem cx_xorLinear {n : ℕ} (c t : Fin n) (hct : c ≠ t) : XorLinear (cxE c t hct); stays numerical: ['(hct : c ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [301, 201, 537] | [197, 137, 301] | 3.5e-13 | 4 | 4 | 2.21e-14 / 3.14e-13 | 0 | 1.33e-15 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [511, 354, 905] | [382, 286, 566] | 6.04e-13 | 4 | 4 | 4.14e-15 / 5.83e-13 | 0 | 8.88e-16 | n/a |
| `2x3:B1:start` | start | [4, 4, 9] | [3, 3, 8] | 5.52e-15 | 8 | 8 | 1.64e-16 / 5.23e-15 | 0 | 0 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [305, 201, 543] | [218, 154, 429] | 4.67e-13 | 8 | 8 | 4.84e-15 / 4.5e-13 | 0 | 8.88e-16 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [515, 354, 911] | [405, 308, 699] | 7.5e-13 | 8 | 8 | 6.7e-15 / 7.25e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [498, 316, 889] | [304, 202, 443] | 5.02e-13 | 4 | 4 | 2.1e-14 / 4.61e-13 | 0 | 4.44e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [883, 576, 1569] | [663, 451, 1139] | 2.32e-12 | 11 | 11 | 9.24e-13 / 1.16e-12 | 0 | 8.88e-16 | n/a |
| `2x4:B1:start` | start | [7, 4, 10] | [5, 5, 12] | 9.9e-15 | 16 | 16 | 1.7e-16 / 9.41e-15 | 0 | 0 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [505, 316, 895] | [350, 229, 674] | 7.37e-13 | 16 | 16 | 6.87e-15 / 7.1e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [890, 576, 1575] | [709, 478, 1370] | 2.99e-12 | 24 | 24 | 1.3e-12 / 1.4e-12 | 0 | 1.78e-15 | n/a |

## 3. Rejected candidates

- `r01-flagflow-001` (dupflux-bulk, flagflow): reason `timeout`, decisions [], worst case `n/a` error n/a

## 4. Loop state

- dupflux-bulk: verdict n/a; runs used 5; live families ['seed', 'diagfold', 'finish', 'flagflow', 'frameshare', 'termresynth']; retired []
- dupflux-start: verdict n/a; runs used 1; live families ['seed', 'startreach']; retired []
- spinnet-bulk: verdict n/a; runs used 3; live families ['seed', 'frameshare', 'native2q', 'termresynth']; retired []
- spinnet-start: verdict n/a; runs used 1; live families ['seed', 'startreach']; retired []


# Level after round 2

Source: `compress_h/levels/assembly-r02.json`; rules from `compress_h/lean_rules.json` (build log sha256 `e71158a899fdcbdc2f639018839f767b42e69d828bd004f56eb7c84ddc3b052f`).  Every number below is read from `compress_h/levels/round-02.json`.

## 1. Level table

| encoding | unit | key before | key after | -ln P0 after (H2-2 / Helios-1) | pieces | X1 | valid |
|---|---|---|---|---|---|---|---|
| dupflux | U1 2x3 HD | [667, 524, 707] | [649, 512, 622] | 0.8575 / 1.4038 | 1 | 6.86e-13 | True |
| dupflux | U1 2x3 HPD | [819, 604, 859] | [797, 581, 759] | 1.0572 / 1.7316 | 3 | 8.38e-13 | True |
| dupflux | U1 2x4 HD | [1079, 789, 1218] | [1044, 779, 1052] | 1.3816 / 2.2662 | 1 | 2.98e-12 | True |
| dupflux | U1 2x4 HPD | [1369, 911, 1541] | [1337, 908, 1333] | 1.7713 / 2.9071 | 3 | 6.17e-12 | True |
| dupflux | U2 2x3 HD | [1334, 917, 1414] | [1295, 889, 1245] | 1.7189 / 2.8205 | 1 | 1.51e-12 | True |
| dupflux | U2 2x3 HPD | [1638, 1208, 1718] | [1592, 1162, 1517] | 2.1119 / 3.4700 | 6 | 1.78e-12 | True |
| dupflux | U2 2x4 HD | [2158, 1258, 2436] | [2085, 1241, 2104] | 2.7658 / 4.5349 | 1 | 6.39e-12 | True |
| dupflux | U2 2x4 HPD | [2738, 1814, 3082] | [2672, 1809, 2665] | 3.5398 / 5.8114 | 6 | 5.7e-12 | True |
| dupflux | U3 2x3 B0 HD L=1 | [212, 157, 198] | [206, 158, 170] | 0.2675 / 0.4385 | 1 | 2.24e-13 | True |
| dupflux | U3 2x3 B0 HPD L=1 | [364, 212, 341] | [341, 194, 288] | 0.4476 / 0.7384 | 1 | 3.32e-13 | True |
| dupflux | U3 2x3 B1 HD L=1 | [282, 220, 244] | [261, 206, 202] | 0.3447 / 0.5671 | 1 | 2.43e-13 | True |
| dupflux | U3 2x3 B1 HPD L=1 | [434, 275, 387] | [396, 242, 319] | 0.5201 / 0.8533 | 1 | 3.95e-13 | True |
| dupflux | U3 2x4 B0 HD L=1 | [326, 229, 291] | [316, 228, 256] | 0.4100 / 0.6734 | 1 | 3.45e-13 | True |
| dupflux | U3 2x4 B0 HPD L=1 | [631, 325, 574] | [580, 274, 498] | 0.7626 / 1.2532 | 1 | 2.8e-12 | True |
| dupflux | U3 2x4 B1 HD L=1 | [424, 316, 349] | [398, 301, 298] | 0.5239 / 0.8589 | 1 | 3.88e-13 | True |
| dupflux | U3 2x4 B1 HPD L=1 | [729, 413, 632] | [662, 347, 539] | 0.8735 / 1.4359 | 1 | 2.8e-12 | True |
| dupflux | U4 2x3 B0 HD L=2 | [879, 624, 905] | [853, 609, 792] | 1.1280 / 1.8542 | 2 | 8.95e-13 | True |
| dupflux | U4 2x3 B0 HD L=3 | [1546, 1017, 1612] | [1499, 986, 1415] | 1.9859 / 3.2584 | 2 | 1.6e-12 | True |
| dupflux | U4 2x3 B0 HPD L=2 | [1183, 816, 1200] | [1137, 775, 1044] | 1.5048 / 2.4700 | 4 | 1.14e-12 | True |
| dupflux | U4 2x3 B0 HPD L=3 | [2002, 1420, 2059] | [1932, 1356, 1802] | 2.5571 / 4.2061 | 7 | 2.6e-12 | True |
| dupflux | U4 2x3 B1 HD L=2 | [949, 687, 951] | [908, 657, 824] | 1.2021 / 1.9708 | 2 | 9.02e-13 | True |
| dupflux | U4 2x3 B1 HD L=3 | [1616, 1080, 1658] | [1554, 1034, 1447] | 2.0630 / 3.3869 | 2 | 1.58e-12 | True |
| dupflux | U4 2x3 B1 HPD L=2 | [1253, 879, 1246] | [1192, 823, 1075] | 1.5770 / 2.5938 | 4 | 1.2e-12 | True |
| dupflux | U4 2x3 B1 HPD L=3 | [2072, 1483, 2105] | [1987, 1404, 1833] | 2.6339 / 4.3251 | 7 | 2e-12 | True |
| dupflux | U4 2x4 B0 HD L=2 | [1405, 889, 1509] | [1355, 876, 1308] | 1.7873 / 2.9355 | 2 | 3.67e-12 | True |
| dupflux | U4 2x4 B0 HD L=3 | [2484, 1358, 2727] | [2396, 1338, 2360] | 3.1753 / 5.2205 | 2 | 2.76e-12 | True |
| dupflux | U4 2x4 B0 HPD L=2 | [2000, 1181, 2115] | [1916, 1174, 1828] | 2.5315 / 4.1579 | 4 | 9.44e-12 | True |
| dupflux | U4 2x4 B0 HPD L=3 | [3369, 2084, 3656] | [3251, 2075, 3160] | 4.3030 / 7.0779 | 7 | 3.45e-12 | True |
| dupflux | U4 2x4 B1 HD L=2 | [1503, 952, 1567] | [1437, 924, 1350] | 1.9036 / 3.1233 | 2 | 1.55e-12 | True |
| dupflux | U4 2x4 B1 HD L=3 | [2582, 1421, 2785] | [2478, 1386, 2402] | 3.2863 / 5.4032 | 2 | 2.93e-12 | True |
| dupflux | U4 2x4 B1 HPD L=2 | [2098, 1269, 2173] | [1998, 1247, 1869] | 2.6450 / 4.3431 | 4 | 4.43e-12 | True |
| dupflux | U4 2x4 B1 HPD L=3 | [3467, 2172, 3714] | [3333, 2148, 3201] | 4.4143 / 7.2609 | 7 | 3.58e-12 | True |
| spinnet | U1 2x3 HD | [294, 197, 529] | [294, 197, 529] | 0.3881 / 0.6394 | 1 | 5.94e-13 | True |
| spinnet | U1 2x3 HPD | [445, 300, 801] | [421, 279, 697] | 0.5534 / 0.9070 | 3 | 7.71e-13 | True |
| spinnet | U1 2x4 HD | [489, 312, 878] | [489, 312, 878] | 0.6440 / 1.0538 | 1 | 9.82e-13 | True |
| spinnet | U1 2x4 HPD | [758, 464, 1361] | [749, 458, 1243] | 0.9912 / 1.6549 | 3 | 4.85e-12 | True |
| spinnet | U2 2x3 HD | [588, 392, 1058] | [588, 392, 1058] | 0.7802 / 1.2827 | 1 | 1.2e-12 | True |
| spinnet | U2 2x3 HPD | [890, 598, 1602] | [842, 556, 1394] | 1.1058 / 1.8213 | 6 | 1.59e-12 | True |
| spinnet | U2 2x4 HD | [978, 618, 1756] | [978, 618, 1756] | 1.2962 / 2.1245 | 1 | 2.64e-12 | True |
| spinnet | U2 2x4 HPD | [1516, 921, 2722] | [1498, 909, 2486] | 1.9815 / 3.3090 | 10 | 3.14e-12 | True |
| spinnet | U3 2x3 B0 HD L=1 | [179, 127, 295] | [156, 116, 286] | 0.2002 / 0.3321 | 1 | 3.52e-13 | True |
| spinnet | U3 2x3 B0 HPD L=1 | [358, 271, 563] | [272, 198, 438] | 0.3533 / 0.6017 | 1 | 4.9e-13 | True |
| spinnet | U3 2x3 B1 HD L=1 | [201, 144, 408] | [190, 135, 404] | 0.2478 / 0.4095 | 1 | 4.63e-13 | True |
| spinnet | U3 2x3 B1 HPD L=1 | [383, 293, 682] | [308, 218, 552] | 0.3992 / 0.6765 | 1 | 6.25e-13 | True |
| spinnet | U3 2x4 B0 HD L=1 | [276, 186, 433] | [260, 180, 424] | 0.3371 / 0.5652 | 1 | 5.05e-13 | True |
| spinnet | U3 2x4 B0 HPD L=1 | [602, 409, 1112] | [482, 313, 746] | 0.6294 / 1.0582 | 1 | 1.69e-12 | True |
| spinnet | U3 2x4 B1 HD L=1 | [323, 214, 638] | [307, 208, 630] | 0.3965 / 0.6530 | 1 | 7.29e-13 | True |
| spinnet | U3 2x4 B1 HPD L=1 | [649, 437, 1317] | [527, 333, 954] | 0.6859 / 1.1465 | 1 | 2.63e-12 | True |
| spinnet | U4 2x3 B0 HD L=2 | [473, 322, 824] | [450, 312, 815] | 0.5905 / 0.9735 | 2 | 9.19e-13 | True |
| spinnet | U4 2x3 B0 HD L=3 | [767, 517, 1353] | [744, 507, 1344] | 0.9811 / 1.6154 | 2 | 1.52e-12 | True |
| spinnet | U4 2x3 B0 HPD L=2 | [803, 569, 1364] | [693, 475, 1135] | 0.9054 / 1.4983 | 4 | 1.25e-12 | True |
| spinnet | U4 2x3 B0 HPD L=3 | [1248, 867, 2165] | [1114, 752, 1832] | 1.4540 / 2.4006 | 7 | 2.34e-12 | True |
| spinnet | U4 2x3 B1 HD L=2 | [495, 339, 937] | [484, 331, 933] | 0.6381 / 1.0510 | 2 | 1.04e-12 | True |
| spinnet | U4 2x3 B1 HD L=3 | [789, 534, 1466] | [778, 526, 1462] | 1.0298 / 1.6939 | 2 | 1.64e-12 | True |
| spinnet | U4 2x3 B1 HPD L=2 | [828, 591, 1483] | [729, 495, 1249] | 0.9490 / 1.5728 | 4 | 1.38e-12 | True |
| spinnet | U4 2x3 B1 HPD L=3 | [1273, 889, 2284] | [1150, 772, 1946] | 1.5055 / 2.4827 | 7 | 2.12e-12 | True |
| spinnet | U4 2x4 B0 HD L=2 | [765, 492, 1311] | [749, 491, 1302] | 0.9805 / 1.6129 | 2 | 2.5e-12 | True |
| spinnet | U4 2x4 B0 HD L=3 | [1254, 798, 2189] | [1238, 797, 2180] | 1.6299 / 2.6810 | 2 | 2.44e-12 | True |
| spinnet | U4 2x4 B0 HPD L=2 | [1360, 866, 2473] | [1231, 767, 1989] | 1.6185 / 2.7111 | 4 | 4.75e-12 | True |
| spinnet | U4 2x4 B0 HPD L=3 | [2118, 1323, 3834] | [1980, 1218, 3232] | 2.6132 / 4.3806 | 11 | 3.52e-12 | True |
| spinnet | U4 2x4 B1 HD L=2 | [812, 520, 1516] | [796, 519, 1508] | 1.0459 / 1.7211 | 2 | 1.69e-12 | True |
| spinnet | U4 2x4 B1 HD L=3 | [1301, 826, 2394] | [1285, 825, 2386] | 1.6914 / 2.7854 | 2 | 2.81e-12 | True |
| spinnet | U4 2x4 B1 HPD L=2 | [1407, 894, 2678] | [1276, 790, 2197] | 1.6814 / 2.8168 | 4 | 3.79e-12 | True |
| spinnet | U4 2x4 B1 HPD L=3 | [2165, 1351, 4039] | [2025, 1241, 3440] | 2.6703 / 4.4695 | 11 | 3.75e-12 | True |

Proven lower bounds (plan section 1): start circuit of the B=1 start only; layers have only trivial bounds.

| cell | B=1 start bound (two-qubit gates) | best B=1 start key | proof |
|---|---|---|---|
| dupflux 2x3 | [2] | [3, 3, 8] | argument on paper, not Lean (product_over_components) |
| spinnet 2x3 | [2] | [3, 3, 8] | argument on paper, not Lean (product_over_components) |
| dupflux 2x4 | [3] | [5, 5, 12] | argument on paper, not Lean (product_over_components) |
| spinnet 2x4 | [3] | [5, 5, 12] | argument on paper, not Lean (product_over_components) |

## 2. Adopted candidates

### `r02-diagfold-002` (dupflux-bulk, family diagfold, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "the diag factor becomes one diagonal block per vertex (corner: phase on its flux parity; interior: phases on P, P*iw and iw together) plus single-wire phases; every block crosses whole terms whose generator commutes with it on both sectors, may swap any wire for a duplicated-flux copy at a term boundary, and then slides into a neighbouring term circuit (plaquettes = termresynth 001's construction, verbatim; hops = H3) by exact moves only: CX and X relabel its phase function, diagonal gates and gates off its wires commute, any other gate is crossed only inside a window that commutes with the block as a whole (dense check on at most 9 wires at three reference angles); at the reached point the block is synthesised by a breadth-first optimal CX/rzz phase-polynomial circuit, the cheapest points are kept and a coordinate descent on the pp2-finished key at fixed reference angles picks among them."; segments ['pair:*', 'layer:HPD', 'layer2:HPD']
- (b) WHY (proposer's words): "each block equals its part of exp(-i theta H_diag) on every valid code (checked), it crosses whole terms only where it commutes with their generator on both sectors and swaps duplicated wires only at term boundaries where the state is valid, and inside a term every move is an exact operator identity on the whole register (relabelling through CX/X, commuting gates, commuting windows), so the segment equals the ordered product on the valid states up to one global phase; all choices read gate counts at fixed angles, so the gate list is one skeleton with angles -theta a_m (affine)."
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `comm_on_invariant`: CompressVqe.comm_on_invariant (`lean/CompressVqe/Seed.lean`): `comm_on_invariant`: circuits C1, C2 that equal commuting operators A1, A2 on a set V that both A1 and A2 map into itself commute on V.; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = A1 *ᵥ v)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = A2 *ᵥ v)', '(hA1 : ∀ v ∈ V, A1 *ᵥ v ∈ V)', '(hA2 : ∀ v ∈ V, A2 *ᵥ v ∈ V)', '(hcomm : A1 * A2 = A2 * A1)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `xt_comm_zd`: Compress2x4.xt_comm_zd (`lean/Compress2x4/Ucr.lean`): theorem xt_comm_zd (t i : Fin n) (h : i ≠ t) : xt t * zd i = zd i * xt t; stays numerical: ['(h : i ≠ t)']
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `ucr_comm_ctrl_phase`: Compress2x4.ucr_comm_ctrl_phase (`lean/Compress2x4/Conj.lean`): Flags (linsynth._flag_gates): a uniformly controlled rotation commutes with any phase that is diagonal in its control labels (here: the relative phase of a Margolus/RC3X AND whose inputs and output are all controls of the multiplexor), so a relative-phase compute ... uncompute pair around it cancels (with `relphase_cancel`).; stays numerical: none
  - rule `exp_agree_mulVec`: Compress2x4.exp_agree_mulVec (`lean/Compress2x4/Exp.lean`): Vector form: the exponentials agree on every vector fixed by the projector.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)', '(hv : P *ᵥ v = v)']
  - rule `xorLinear_conj_flip`: Compress2x4.xorLinear_conj_flip (`lean/Compress2x4/Bits.lean`): Conjugating an X-string by a CNOT network gives the X-string of the transformed flip vector.; stays numerical: ['(hL : XorLinear L)']
  - rule `ccz_phase`: Compress2x4.ccz_phase (`lean/Compress2x4/Bits.lean`): The phase identity behind the doubly-controlled Z built from three controlled phases and two CNOTs: pi/2 (b c - (a xor b) c + a c) = pi a b c for bits a, b, c.; stays numerical: none
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [835, 591, 865] | [827, 612, 885] | 9.35e-13 | 4 | 4412 | 1.61e-14 / 8.85e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop6>diag` | term boundary | [62, 39, 51] | [62, 39, 49] | 9.95e-14 | 4 | 4412 | 2.97e-16 / 7.2e-14 | 0 | 4.44e-16 | n/a |
| `2x3:plaq1>diag` | term boundary | [104, 61, 107] | [86, 40, 87] | 1.45e-13 | 4 | 4412 | 8.61e-16 / 1.09e-13 | 0 | 1.78e-15 | n/a |
| `2x4:diag|hop0` | layer boundary | [146, 116, 168] | [145, 119, 165] | 2.25e-13 | 4 | 4016 | 3.57e-14 / 1.85e-13 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1440, 924, 1550] | [1383, 928, 1579] | 6.26e-12 | 4 | 4016 | 4.12e-12 / 1.54e-12 | 3.22e-27 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2826, 1788, 3020] | [2766, 1848, 3158] | 5.13e-12 | 4 | 4016 | 1.95e-12 / 3.09e-12 | 0 | 8.88e-16 | n/a |
| `2x4:plaq2>diag` | term boundary | [114, 60, 114] | [96, 39, 92] | 1.57e-13 | 4 | 4016 | 8.4e-16 / 1.21e-13 | 0 | 4.44e-16 | n/a |

### `r02-finish-002` (dupflux-bulk, family finish, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case that, to a fixed point, (a) slides every Z-type one-qubit gate (p, rz, s, sdg, diagonal constant) across cx controls and diagonal two-qubit gates and every X-type one (x, X-type constant) across cx targets when that joins it to another one-qubit gate on the wire, (b) rewrites every maximal one-qubit run as rotations pushed through its Clifford constants (h p h -> rx, x x -> nothing, p h h p -> one rz, same-axis rotations added, a final R(k pi/2) constant absorbed) when that is shorter, (c) re-runs pp2, the round-1 zy-fuse (cx R cx -> rzz) and the archived native2q same-pair c-diagonal fusion (cz cz -> nothing, cx ry x cx -> rzz in a Y frame), merges diagonal two-qubit gates on one pair across commuting gates, and cancels cx pairs across diagonal / X-type constants."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "every move is an operator identity for all angles decided from gate names, wires and constant matrices only (a Z-type gate commutes with a cx control and with diagonals, an X-type gate with a cx target; K^dag R_P(t) K = R_{P'}(+-t) for a Clifford constant K; cz cz = 1, cp/rzz products are one diagonal), every new parameter is a signed sum of old ones plus a constant, and each run and each fused 4x4 block is checked as a matrix at build time."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `xt_mul_xt`: Compress2x4.xt_mul_xt (`lean/Compress2x4/Pair.lean`): theorem xt_mul_xt (t : Fin n) : xt t * xt t = 1; stays numerical: none
  - rule `ht_diag_ht`: Compress2x4.ht_diag_ht (`lean/Compress2x4/Pair.lean`): theorem ht_diag_ht (t : Fin n) (D : Q n → ℂ) (hD : ∀ s, D ((flipE (unitVec t)) s) = D s) : ht t * diagonal D * ht t = diagonal D; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `z_ry_z`: Compress2x4.z_ry_z (`lean/Compress2x4/Conj.lean`): theorem z_ry_z (φ : ℝ) : pz * Ry φ * pz = Ry (-φ); stays numerical: none
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `cx_conj_yt`: Compress2x4.cx_conj_yt (`lean/Compress2x4/Ucr.lean`): W1: one CNOT from control i into the target turns Y_t into Z_i Y_t.; stays numerical: ['(hit : i ≠ t)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `RZZ_mul_RZZ`: Compress2x4.RZZ_mul_RZZ (`lean/Compress2x4/Sanity.lean`): Two ZZ rotations on the same pair merge by adding their angles (rewrite: RZZ a RZZ b = RZZ (a + b)); in particular they commute.; stays numerical: none
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `CZ_mul_CZ`: Compress2x4.CZ_mul_CZ (`lean/Compress2x4/Sanity.lean`): Two adjacent CZ gates on the same pair cancel (template: CZ CZ = I).; stays numerical: none
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag|hop0` | layer boundary | [136, 116, 161] | [136, 116, 144] | 1.89e-13 | 4 | 4412 | 3.12e-15 / 1.6e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0` | inside a term | [126, 114, 142] | [126, 114, 126] | 1.36e-13 | 4 | 4412 | 2.41e-15 / 1.29e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1` | term boundary | [174, 142, 182] | [174, 142, 161] | 1.75e-13 | 4 | 4412 | 2.3e-15 / 1.67e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [653, 524, 692] | [651, 523, 611] | 6.62e-13 | 4 | 4412 | 1.48e-14 / 6.32e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [671, 525, 711] | [664, 523, 624] | 6.92e-13 | 4 | 4412 | 1.42e-14 / 6.54e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1342, 918, 1422] | [1326, 915, 1248] | 1.53e-12 | 4 | 4412 | 1.96e-13 / 1.31e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [827, 612, 885] | [821, 607, 785] | 8.71e-13 | 4 | 4412 | 1.6e-14 / 8.21e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1643, 1171, 1690] | [1632, 1168, 1524] | 1.77e-12 | 4 | 4412 | 1.33e-13 / 1.59e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop1` | inside a term | [48, 38, 36] | [48, 38, 32] | 3.62e-14 | 4 | 4412 | 3.58e-16 / 3.4e-14 | 0 | 0 | n/a |
| `2x3:hop1>hop2` | term boundary | [148, 118, 114] | [148, 118, 107] | 1.21e-13 | 4 | 4412 | 2.2e-15 / 1.13e-13 | 0 | 0 | n/a |
| `2x3:hop2` | inside a term | [100, 90, 78] | [100, 90, 75] | 8.44e-14 | 4 | 4412 | 1.56e-15 / 7.91e-14 | 0 | 0 | n/a |
| `2x3:hop2>hop3` | term boundary | [220, 189, 184] | [218, 188, 178] | 2.07e-13 | 4 | 4412 | 9.54e-15 / 1.92e-13 | 0 | 0 | n/a |
| `2x3:hop3` | inside a term | [123, 109, 102] | [121, 108, 99] | 1.18e-13 | 4 | 4412 | 7.81e-15 / 1.09e-13 | 0 | 0 | n/a |
| `2x3:hop3>hop4` | term boundary | [240, 198, 266] | [238, 197, 236] | 2.6e-13 | 4 | 4412 | 8.52e-15 / 2.47e-13 | 0 | 0 | n/a |
| `2x3:hop4` | inside a term | [121, 97, 160] | [121, 97, 137] | 1.4e-13 | 4 | 4412 | 1.54e-15 / 1.36e-13 | 0 | 0 | n/a |
| `2x3:hop4>hop5` | term boundary | [231, 183, 310] | [231, 183, 264] | 2.71e-13 | 4 | 4412 | 3.17e-15 / 2.62e-13 | 0 | 0 | n/a |
| `2x3:hop5` | inside a term | [110, 88, 150] | [110, 88, 127] | 1.32e-13 | 4 | 4412 | 2e-15 / 1.26e-13 | 0 | 0 | n/a |
| `2x3:hop5>hop6` | term boundary | [158, 127, 186] | [158, 127, 158] | 1.65e-13 | 4 | 4412 | 2.2e-15 / 1.59e-13 | 0 | 0 | n/a |
| `2x3:hop6` | inside a term | [48, 39, 36] | [48, 39, 31] | 3.49e-14 | 4 | 4412 | 3e-16 / 3.29e-14 | 0 | 0 | n/a |
| `2x3:hop6>diag` | term boundary | [62, 39, 49] | [62, 39, 43] | 9.52e-14 | 4 | 4412 | 2.74e-16 / 6.52e-14 | 0 | 4.44e-16 | n/a |
| `2x3:hop6>plaq0` | term boundary | [136, 55, 110] | [136, 55, 105] | 1.19e-13 | 4 | 4412 | 1.29e-15 / 1.13e-13 | 0 | 0 | n/a |
| `2x3:plaq0` | inside a term | [74, 38, 80] | [74, 38, 76] | 7.32e-14 | 4 | 4412 | 1.53e-15 / 6.94e-14 | 0 | 0 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [156, 78, 152] | [155, 76, 143] | 1.5e-13 | 4 | 4412 | 1.95e-15 / 1.43e-13 | 0 | 0 | n/a |
| `2x3:plaq1` | inside a term | [82, 40, 72] | [82, 40, 68] | 7.69e-14 | 4 | 4412 | 7.26e-16 / 7.35e-14 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | [86, 40, 87] | [86, 40, 83] | 1.41e-13 | 4 | 4412 | 8.02e-16 / 1.05e-13 | 0 | 1.78e-15 | n/a |
| `2x4:diag|hop0` | layer boundary | [145, 119, 165] | [145, 119, 147] | 4.02e-13 | 4 | 4016 | 2.23e-13 / 1.76e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0` | inside a term | [126, 114, 142] | [126, 114, 126] | 1.51e-13 | 4 | 4016 | 1.95e-14 / 1.29e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1` | term boundary | [174, 142, 182] | [174, 142, 161] | 4.05e-13 | 4 | 4016 | 2.34e-13 / 1.67e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [1055, 789, 1196] | [1045, 788, 1038] | 1.99e-12 | 4 | 4016 | 9.02e-13 / 1.06e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1083, 790, 1222] | [1068, 788, 1056] | 2.78e-12 | 4 | 4016 | 1.67e-12 / 1.09e-12 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2166, 1259, 2444] | [2134, 1256, 2111] | 5.52e-12 | 4 | 4016 | 3.29e-12 / 2.19e-12 | 3.25e-28 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1383, 928, 1579] | [1366, 920, 1371] | 6.5e-12 | 4 | 4016 | 4.47e-12 / 1.42e-12 | 7.34e-27 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2766, 1848, 3158] | [2727, 1832, 2733] | 1.15e-11 | 4 | 4016 | 8.56e-12 / 2.83e-12 | 0 | 1.78e-15 | n/a |
| `2x4:hop1` | inside a term | [48, 38, 36] | [48, 38, 32] | 6.55e-14 | 4 | 4016 | 3e-14 / 3.4e-14 | 0 | 0 | n/a |
| `2x4:hop1>hop2` | term boundary | [148, 118, 114] | [148, 118, 107] | 3.79e-13 | 4 | 4016 | 2.62e-13 / 1.13e-13 | 0 | 0 | n/a |
| `2x4:hop2` | inside a term | [100, 90, 78] | [100, 90, 75] | 2.4e-13 | 4 | 4016 | 1.59e-13 / 7.91e-14 | 0 | 0 | n/a |
| `2x4:hop2>hop3` | term boundary | [261, 195, 272] | [257, 195, 240] | 4.31e-13 | 4 | 4016 | 1.75e-13 / 2.49e-13 | 0 | 0 | n/a |
| `2x4:hop3` | inside a term | [164, 128, 190] | [160, 128, 161] | 2.62e-13 | 4 | 4016 | 9.31e-14 / 1.66e-13 | 0 | 0 | n/a |
| `2x4:hop3>hop4` | term boundary | [281, 208, 354] | [277, 208, 300] | 3.88e-13 | 4 | 4016 | 7.75e-14 / 3.05e-13 | 0 | 0 | n/a |
| `2x4:hop4` | inside a term | [121, 97, 160] | [121, 97, 137] | 1.88e-13 | 4 | 4016 | 5.08e-14 / 1.36e-13 | 0 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | [250, 179, 318] | [246, 179, 271] | 4.31e-13 | 4 | 4016 | 1.55e-13 / 2.71e-13 | 0 | 0 | n/a |
| `2x4:hop5` | inside a term | [129, 92, 158] | [125, 92, 134] | 2.11e-13 | 4 | 4016 | 7.23e-14 / 1.35e-13 | 0 | 0 | n/a |
| `2x4:hop5>hop6` | term boundary | [252, 194, 256] | [246, 193, 229] | 5.91e-13 | 4 | 4016 | 3.48e-13 / 2.39e-13 | 0 | 0 | n/a |
| `2x4:hop6` | inside a term | [123, 109, 102] | [121, 108, 99] | 3.51e-13 | 4 | 4016 | 2.4e-13 / 1.09e-13 | 0 | 0 | n/a |
| `2x4:hop6>hop7` | term boundary | [240, 198, 266] | [238, 197, 237] | 5.85e-13 | 4 | 4016 | 3.32e-13 / 2.48e-13 | 0 | 0 | n/a |
| `2x4:hop7` | inside a term | [121, 97, 160] | [121, 97, 138] | 2.07e-13 | 4 | 4016 | 6.85e-14 / 1.37e-13 | 0 | 0 | n/a |
| `2x4:hop7>hop8` | term boundary | [231, 183, 310] | [231, 183, 265] | 6.16e-13 | 4 | 4016 | 3.48e-13 / 2.63e-13 | 0 | 0 | n/a |
| `2x4:hop8` | inside a term | [110, 88, 150] | [110, 88, 127] | 2.01e-13 | 4 | 4016 | 7.16e-14 / 1.26e-13 | 0 | 0 | n/a |
| `2x4:hop8>hop9` | term boundary | [158, 127, 186] | [158, 127, 161] | 3.55e-13 | 4 | 4016 | 1.86e-13 / 1.63e-13 | 0 | 0 | n/a |
| `2x4:hop9` | inside a term | [48, 39, 36] | [48, 39, 34] | 1.16e-13 | 4 | 4016 | 7.76e-14 / 3.66e-14 | 0 | 0 | n/a |
| `2x4:hop9>diag` | term boundary | [72, 39, 58] | [72, 39, 55] | 1.53e-13 | 4 | 4016 | 7.9e-14 / 7.2e-14 | 0 | 8.88e-16 | n/a |
| `2x4:hop9>plaq0` | term boundary | [136, 55, 110] | [136, 55, 108] | 7.33e-13 | 4 | 4016 | 5.25e-13 / 1.17e-13 | 7.54e-27 | 0 | n/a |
| `2x4:plaq0` | inside a term | [74, 38, 80] | [74, 38, 76] | 7.34e-14 | 4 | 4016 | 1.15e-15 / 6.94e-14 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [281, 176, 248] | [281, 176, 247] | 2.49e-12 | 4 | 4016 | 1.93e-12 / 2.64e-13 | 8.54e-26 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [302, 131, 326] | [296, 126, 293] | 3.06e-13 | 4 | 4016 | 4.15e-15 / 2.93e-13 | 0 | 0 | n/a |
| `2x4:plaq1` | inside a term | [146, 57, 174] | [144, 55, 152] | 1.58e-13 | 4 | 4016 | 2.21e-15 / 1.51e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [289, 175, 264] | [289, 175, 259] | 2.62e-12 | 4 | 4016 | 2.07e-12 / 2.76e-13 | 7.18e-26 | 0 | n/a |
| `2x4:plaq2` | inside a term | [82, 39, 72] | [82, 39, 68] | 7.7e-14 | 4 | 4016 | 7.26e-16 / 7.35e-14 | 0 | 0 | n/a |
| `2x4:plaq2>diag` | term boundary | [96, 39, 92] | [96, 39, 88] | 1.62e-13 | 4 | 4016 | 1.02e-15 / 1.16e-13 | 0 | 4.44e-16 | n/a |

### `r02-flagflow-002` (dupflux-bulk, family flagflow, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "pass over the parent circuit: every adjacent pair "uncompute relative-phase 3-control AND on flag wire t, CX/X-only middle avoiding t, recompute a different AND on t" is rebuilt with both ANDs' outer literal (the control of their H-T-CX-Tdg-H halves) chosen so that the halves commute through the middle and cancel, the two diagonal cores and the middle re-synthesised as one exact CX+phase circuit (cached per region, angle-independent), the literal choices minimised exactly by dynamic programming along each chain of transitions on one flag wire instead of 001's product over all pairs of the case; then pp2."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "a 3-control relative-phase AND is X_t^f times a phase diagonal on its own wires, so re-choosing its outer literal multiplies compute and uncompute by the same diagonal, which commutes with everything between them (checked structurally) and cancels (relphase_cancel); in a transition A(o) A(o) = 1 once the constant middle commutes with A(o), and the remaining CX+phase circuit is replaced by one with the same phase polynomial and affine map, each replacement checked as an exact identity on its local wires (global phase emitted as gphase), so the pass is the same operator at every angle."
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `ucr_comm_ctrl_phase`: Compress2x4.ucr_comm_ctrl_phase (`lean/Compress2x4/Conj.lean`): Flags (linsynth._flag_gates): a uniformly controlled rotation commutes with any phase that is diagonal in its control labels (here: the relative phase of a Margolus/RC3X AND whose inputs and output are all controls of the multiplexor), so a relative-phase compute ... uncompute pair around it cancels (with `relphase_cancel`).; stays numerical: none
  - rule `ht_mul_ht`: Compress2x4.ht_mul_ht (`lean/Compress2x4/Pair.lean`): theorem ht_mul_ht (t : Fin n) : ht t * ht t = 1; stays numerical: none
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag|hop0` | layer boundary | [136, 116, 144] | [135, 114, 144] | 1.89e-13 | 4 | 4412 | 3.1e-15 / 1.6e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0` | inside a term | [126, 114, 126] | [125, 112, 126] | 1.36e-13 | 4 | 4412 | 2.41e-15 / 1.29e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1` | term boundary | [174, 142, 161] | [173, 140, 161] | 1.75e-13 | 4 | 4412 | 2.18e-15 / 1.67e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [651, 523, 611] | [650, 521, 611] | 6.63e-13 | 4 | 4412 | 1.58e-14 / 6.32e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [664, 523, 624] | [663, 521, 624] | 6.9e-13 | 4 | 4412 | 1.25e-14 / 6.54e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1326, 915, 1248] | [1324, 911, 1248] | 1.5e-12 | 4 | 4412 | 1.68e-13 / 1.31e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [821, 607, 785] | [820, 605, 785] | 8.7e-13 | 4 | 4412 | 1.56e-14 / 8.21e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1632, 1168, 1524] | [1630, 1164, 1524] | 1.79e-12 | 4 | 4412 | 1.52e-13 / 1.59e-12 | 0 | 8.88e-16 | n/a |
| `2x4:diag|hop0` | layer boundary | [145, 119, 147] | [144, 117, 147] | 4.52e-13 | 4 | 4016 | 2.73e-13 / 1.76e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0` | inside a term | [126, 114, 126] | [125, 112, 126] | 1.51e-13 | 4 | 4016 | 1.93e-14 / 1.29e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1` | term boundary | [174, 142, 161] | [173, 140, 161] | 5.34e-13 | 4 | 4016 | 3.62e-13 / 1.67e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [1045, 788, 1038] | [1044, 786, 1038] | 2.27e-12 | 4 | 4016 | 1.18e-12 / 1.06e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1068, 788, 1056] | [1067, 786, 1056] | 2.48e-12 | 4 | 4016 | 1.36e-12 / 1.09e-12 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2134, 1256, 2111] | [2132, 1254, 2111] | 4.58e-12 | 4 | 4016 | 2.34e-12 / 2.19e-12 | 4.18e-28 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1366, 920, 1371] | [1365, 918, 1371] | 6.91e-12 | 4 | 4016 | 4.83e-12 / 1.42e-12 | 3.99e-27 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2727, 1832, 2733] | [2725, 1828, 2733] | 1.57e-11 | 4 | 4016 | 1.28e-11 / 2.83e-12 | 0 | 1.78e-15 | n/a |

### `r02-frameshare-002` (dupflux-bulk, family frameshare, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "001's coupling-basis carry, plus the diag moved into its neighbours' parity frames: every parity term of the H3 diag's phase polynomial (per wire-connected diag component, moved or kept by one coordinate-descent sweep) slides gate by gate backward and forward from the diag (CX relabels its mask, X flips its sign, diagonal gates and gates off its wires commute) to the reachable point where its mask is one wire (one p) or two wires (one rzz); the finish adds a pass that gathers CX gates across commuting gates into blocks of at most 4 wires and replaces each by an optimal CNOT circuit (breadth-first over GL(4,2))."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "the carry is 001's (exact on every valid state); every diag move is an exact identity on the whole register (a phase on parity m after CX(c,t) is the phase on m with bit c toggled when m holds t before it, X turns [m.x] into 1-[m.x], diagonal and disjoint gates commute), so the circuit is 001's operator; a regrouped CX block crosses only gates that commute with it by pp2's rules and keeps its GF(2) map (checked on all labels); all choices read gate counts only, so the gate list is one skeleton."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `conj_merge`: CompressVqe.conj_merge (`lean/CompressVqe/Seed.lean`): `conj_merge`: two terms in the same frame W (W W' = 1) share it: (W' A W)(W' B W) = W' (A B) W.; stays numerical: ["(hW : W * W' = 1)"]
  - rule `conj_merge_through`: CompressVqe.conj_merge_through (`lean/CompressVqe/Seed.lean`): `conj_merge_through`: an operator M that commutes with the frame W can sit between the two terms: (W' A W) M (W' B W) = W' (A M B) W.; stays numerical: ["(hW : W * W' = 1)", '(hM : W * M = M * W)']
  - rule `exp_comm_indep_angles`: CompressVqe.exp_comm_indep_angles (`lean/CompressVqe/Seed.lean`): `exp_comm_indep_angles`: if A B = B A, then e^{aA} e^{bB} = e^{bB} e^{aA} for all a, b (independent angles): commuting terms may be reordered whatever their angles.; stays numerical: ['(h : A * B = B * A)']
  - rule `ccz_phase`: Compress2x4.ccz_phase (`lean/Compress2x4/Bits.lean`): The phase identity behind the doubly-controlled Z built from three controlled phases and two CNOTs: pi/2 (b c - (a xor b) c + a c) = pi a b c for bits a, b, c.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag|hop0` | layer boundary | [135, 114, 144] | [134, 114, 162] | 1.78e-13 | 4 | 4412 | 3.16e-15 / 1.69e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1` | term boundary | [173, 140, 161] | [172, 138, 182] | 1.9e-13 | 4 | 4412 | 2.63e-15 / 1.8e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [650, 521, 611] | [647, 510, 692] | 7.2e-13 | 4 | 4412 | 1.51e-14 / 6.83e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [663, 521, 624] | [652, 514, 708] | 7.49e-13 | 4 | 4412 | 1.26e-14 / 7.11e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1324, 911, 1248] | [1301, 893, 1419] | 1.71e-12 | 4 | 4412 | 2.49e-13 / 1.42e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1630, 1164, 1524] | [1627, 1145, 1690] | 1.94e-12 | 4 | 4412 | 1.79e-13 / 1.7e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop1` | inside a term | [48, 38, 32] | [47, 36, 36] | 4.17e-14 | 4 | 4412 | 2.96e-16 / 3.86e-14 | 0 | 0 | n/a |
| `2x3:hop1>hop2` | term boundary | [148, 118, 107] | [146, 113, 114] | 1.3e-13 | 4 | 4412 | 1.95e-15 / 1.21e-13 | 0 | 0 | n/a |
| `2x3:hop2` | inside a term | [100, 90, 75] | [99, 87, 78] | 8.82e-14 | 4 | 4412 | 1.58e-15 / 8.25e-14 | 0 | 0 | n/a |
| `2x3:hop2>hop3` | term boundary | [218, 188, 178] | [218, 183, 184] | 2.18e-13 | 4 | 4412 | 1.09e-14 / 2.01e-13 | 0 | 0 | n/a |
| `2x3:hop4>hop5` | term boundary | [231, 183, 264] | [230, 181, 310] | 2.95e-13 | 4 | 4412 | 3.24e-15 / 2.84e-13 | 0 | 0 | n/a |
| `2x3:hop5` | inside a term | [110, 88, 127] | [109, 86, 150] | 1.44e-13 | 4 | 4412 | 1.92e-15 / 1.37e-13 | 0 | 0 | n/a |
| `2x3:hop5>hop6` | term boundary | [158, 127, 158] | [156, 123, 186] | 1.85e-13 | 4 | 4412 | 2.19e-15 / 1.75e-13 | 0 | 0 | n/a |
| `2x3:hop6` | inside a term | [48, 39, 31] | [47, 37, 36] | 4.17e-14 | 4 | 4412 | 3.1e-16 / 3.86e-14 | 0 | 0 | n/a |
| `2x3:hop6>plaq0` | term boundary | [136, 55, 105] | [135, 55, 110] | 1.26e-13 | 4 | 4412 | 1.37e-15 / 1.19e-13 | 0 | 0 | n/a |
| `2x4:diag|hop0` | layer boundary | [144, 117, 147] | [144, 114, 169] | 3.63e-13 | 4 | 4016 | 1.81e-13 / 1.78e-13 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1` | term boundary | [173, 140, 161] | [172, 138, 182] | 6.57e-13 | 4 | 4016 | 4.71e-13 / 1.8e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1067, 786, 1056] | [1055, 781, 1219] | 3.06e-12 | 4 | 4016 | 1.83e-12 / 1.2e-12 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2132, 1254, 2111] | [2107, 1243, 2441] | 5.64e-12 | 4 | 4016 | 3.16e-12 / 2.4e-12 | 6.11e-28 | 4.44e-16 | n/a |
| `2x4:hop1` | inside a term | [48, 38, 32] | [47, 36, 36] | 4.19e-14 | 4 | 4016 | 2.79e-16 / 3.86e-14 | 0 | 0 | n/a |
| `2x4:hop1>hop2` | term boundary | [148, 118, 107] | [146, 113, 114] | 4.54e-13 | 4 | 4016 | 3.28e-13 / 1.21e-13 | 0 | 0 | n/a |
| `2x4:hop2` | inside a term | [100, 90, 75] | [99, 87, 78] | 2.44e-13 | 4 | 4016 | 1.59e-13 / 8.25e-14 | 0 | 0 | n/a |
| `2x4:hop7>hop8` | term boundary | [231, 183, 265] | [230, 181, 310] | 9.32e-13 | 4 | 4016 | 6.41e-13 / 2.84e-13 | 0 | 0 | n/a |
| `2x4:hop8` | inside a term | [110, 88, 127] | [109, 86, 150] | 2.68e-13 | 4 | 4016 | 1.27e-13 / 1.37e-13 | 0 | 0 | n/a |
| `2x4:hop8>hop9` | term boundary | [158, 127, 161] | [156, 123, 186] | 4.69e-13 | 4 | 4016 | 2.88e-13 / 1.75e-13 | 0 | 0 | n/a |
| `2x4:hop9` | inside a term | [48, 39, 34] | [47, 37, 36] | 4.22e-14 | 4 | 4016 | 2.91e-16 / 3.86e-14 | 0 | 0 | n/a |
| `2x4:hop9>plaq0` | term boundary | [136, 55, 108] | [135, 55, 110] | 4.31e-13 | 4 | 4016 | 2.66e-13 / 1.19e-13 | 1.78e-27 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [281, 176, 247] | [280, 175, 248] | 2.68e-12 | 4 | 4016 | 2.24e-12 / 2.65e-13 | 2.87e-26 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [289, 175, 259] | [288, 174, 264] | 2.53e-12 | 4 | 4016 | 2.13e-12 / 2.82e-13 | 1.25e-26 | 0 | n/a |

### `r02-termresynth-002` (dupflux-bulk, family termresynth, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "every plaquette is the 001 construction (exact dark flags OR'd into one flag, CCZ signs moved into the rotation), emitted per factor with term-boundary markers; then (i) each interior-vertex edge block (a constant single-label 3-control Ry on an intertwiner wire, 8 CX) is carried forward through the gates it commutes with exactly (CX inside its control set relabel the label, CX from a control to another wire, diagonal gates, gates on other wires) and merged with the next block on the same wire and controls into one 8-CX block (none if the product is the identity); (ii) neighbouring plaquettes take each other's duplicated-link spare copies first, so the restore/clear CX pairs at the boundary meet; (iii) CX pairs that meet across gates on other wires cancel; (iv) the CX gates next to each boundary are gathered and re-synthesised by a deterministic IDA* on the affine hull of the codewords (a wire crossed by a moved block is a free variable of that hull); hops and the diagonal are the H3 term circuits."; segments ['group:plaqs', 'pair:*']
- (b) WHY (proposer's words): "the plaquettes are 001's exact circuits and each later step is an exact identity on the states that can occur there: the merged block equals the product of the two blocks label by label (matrix-checked at build) and only passes gates that commute with it, a cancelled CX pair passes only gates on other wires, and a re-synthesised CX run maps every point of the boundary's affine hull (which contains the support, because each term circuit maps the valid states into their span) to the same point as the original run (checked at build); no term is reordered."
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `ucr_comm_ctrl_phase`: Compress2x4.ucr_comm_ctrl_phase (`lean/Compress2x4/Conj.lean`): Flags (linsynth._flag_gates): a uniformly controlled rotation commutes with any phase that is diagonal in its control labels (here: the relative phase of a Margolus/RC3X AND whose inputs and output are all controls of the multiplexor), so a relative-phase compute ... uncompute pair around it cancels (with `relphase_cancel`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `exp_agree_mulVec`: Compress2x4.exp_agree_mulVec (`lean/Compress2x4/Exp.lean`): Vector form: the exponentials agree on every vector fixed by the projector.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)', '(hv : P *ᵥ v = v)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `xorLinear_conj_flip`: Compress2x4.xorLinear_conj_flip (`lean/Compress2x4/Bits.lean`): Conjugating an X-string by a CNOT network gives the X-string of the transformed flip vector.; stays numerical: ['(hL : XorLinear L)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `ccz_phase`: Compress2x4.ccz_phase (`lean/Compress2x4/Bits.lean`): The phase identity behind the doubly-controlled Z built from three controlled phases and two CNOTs: pi/2 (b c - (a xor b) c + a c) = pi a b c for bits a, b, c.; stays numerical: none
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `exact_on_span`: CompressVqe.exact_on_span (`lean/CompressVqe/Seed.lean`): `exact_on_span`: a circuit that equals e^{i phi} U (one common phase) on every reference state equals it on every superposition of the references.; stays numerical: ['(h : ∀ r ∈ s, C *ᵥ v r = Complex.exp (φ * Complex.I) • (U *ᵥ v r))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop6>plaq0` | term boundary | [135, 55, 110] | [124, 77, 116] | 1.15e-13 | 4 | 4412 | 2.04e-15 / 1.08e-13 | 0 | 0 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [155, 76, 143] | [147, 72, 142] | 1.44e-13 | 4 | 4412 | 2.24e-15 / 1.37e-13 | 0 | 0 | n/a |
| `2x4:hop9>plaq0` | term boundary | [135, 55, 110] | [124, 68, 116] | 1.59e-13 | 4 | 4016 | 4.69e-14 / 1.08e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [280, 175, 248] | [208, 90, 244] | 2.24e-13 | 4 | 4016 | 2.86e-15 / 2.14e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [296, 126, 293] | [279, 128, 306] | 2.94e-13 | 4 | 4016 | 3.55e-15 / 2.82e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [288, 174, 264] | [217, 95, 236] | 2.33e-13 | 4 | 4016 | 2.38e-15 / 2.23e-13 | 0 | 0 | n/a |

### `r02-startreach-002` (dupflux-start, family startreach, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "the round-1 startreach circuit (one-hot B=1 start; layer-1 terms synthesised on the reachable set; support-constant reduction; pp2) with four changes: the diagonal group becomes a phase polynomial exp(-i theta sum_S x_S Z_S) fitted on the codewords reachable before it, parities S inside the wire blocks of the H3 diagonal circuit, minimum-cost support (rzz for two wires, CX ladder around an rzz for more) by MILP and exact least-squares coefficients; each plaquette may use the termresynth-001 dark-flag construction with its Walsh table fixed only on the slots that the frame image of the reachable strings occupies (or on all slots); each hop may use the restricted block synthesis with the set of strings that must be acted on tracked round by round from the reachable strings (two-level ops on two empty strings dropped); then termresynth-002's edge-block merge across all terms; constant 2x2 unitaries are emitted as named rz/ry/rz gates."; segments ['start', 'start+layer:*']
- (b) WHY (proposer's words): "every factor circuit equals exp(-i theta H_gamma) on each vector supported on the strings reachable before it (diag: H_diag = c0 + sum x_S Z_S on every reachable codeword, so the phases agree up to the one global phase exp(-i theta c0); plaquette: the multiplexor agrees with the frame generator on every slot the frame image of those strings touches; hop: a two-level op on two empty strings acts on zero amplitude and every occupied string stays a must-act string), so by induction the state stays exact (circuit_exact_on_reachable, agree_on_reachable_n), and the edge-block merge, the support-constant reduction, the ZYZ rewrite and pp2 are identities on the states that occur."
  - rule `agree_on_reachable_n`: Compress2x4.agree_on_reachable_n (`lean/Compress2x4/Reach.lean`): theorem agree_on_reachable_n (U V : ℕ → M → M) (S : ℕ → Set M) (hagree : ∀ i, ∀ x ∈ S i, V i x = U i x) (hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1)) : ∀ k, ∀ x ∈ S 0, run V k x = run U k x ∧ run U k x ∈ S k; stays numerical: ['(hagree : ∀ i, ∀ x ∈ S i, V i x = U i x)', '(hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1))']
  - rule `circuit_exact_on_reachable`: Compress2x4.circuit_exact_on_reachable (`lean/Compress2x4/Glue.lean`): G3: per-step agreement on vectors supported on S_i and the reachability map S_i -> S_{i+1} of the exact steps give: the candidate circuit equals the exact one on the reference basis vector (and every vector supported on S_0).; stays numerical: ['(hagree : ∀ i v, (∀ p, p ∉ S i → v p = 0) → V i v = U i v)', '(hmap : ∀ i v, (∀ p, p ∉ S i → v p = 0) → ∀ p, p ∉ S (i + 1) → U i v p = 0)', '(hv : ∀ p, p ∉ S 0 → v p = 0)']
  - rule `exp_step_maps`: Compress2x4.exp_step_maps (`lean/Compress2x4/Glue.lean`): G2 in the form G3 needs: an exact step exp(M) with M block diagonal for C = S_{i+1} ⊇ S_i maps vectors supported on S_i to vectors supported on S_{i+1}.; stays numerical: ['(hsub : Si ⊆ Sj)', '(hM : ∀ i j, (i ∈ Sj ∧ j ∉ Sj) ∨ (i ∉ Sj ∧ j ∈ Sj) → M i j = 0)', '(hv : ∀ p, p ∉ Si → v p = 0)']
  - rule `exp_mulVec_supported`: Compress2x4.exp_mulVec_supported (`lean/Compress2x4/Glue.lean`): theorem exp_mulVec_supported (M : Matrix ι ι ℂ) (C : Set ι) [DecidablePred (· ∈ C)] (hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0) (v : ι → ℂ) (hv : ∀ i, i ∉ C → v i = 0) : ∀ i, i ∉ C → (exp M *ᵥ v) i = 0; stays numerical: ['(hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0)', '(hv : ∀ i, i ∉ C → v i = 0)']
  - rule `kron_agree_of_support`: Compress2x4.kron_agree_of_support (`lean/Compress2x4/Glue.lean`): theorem kron_agree_of_support (W U : Matrix σ σ ℂ) (T : Set σ) (hcol : ∀ i, ∀ j ∈ T, W i j = U i j) (v : σ × τ → ℂ) (hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0) : (W ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v = (U ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v; stays numerical: ['(hcol : ∀ i, ∀ j ∈ T, W i j = U i j)', '(hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0)']
  - rule `projOn_mulVec_of_support`: Compress2x4.projOn_mulVec_of_support (`lean/Compress2x4/Glue.lean`): theorem projOn_mulVec_of_support (C : Set ι) [DecidablePred (· ∈ C)] (v : ι → ℂ) (hv : ∀ i, i ∉ C → v i = 0) : projOn C *ᵥ v = v; stays numerical: ['(hv : ∀ i, i ∉ C → v i = 0)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `cx_xorLinear`: Compress2x4.cx_xorLinear (`lean/Compress2x4/Bits.lean`): theorem cx_xorLinear {n : ℕ} (c t : Fin n) (hct : c ≠ t) : XorLinear (cxE c t hct); stays numerical: ['(hct : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `diagonal_mulVec_single`: Compress2x4.diagonal_mulVec_single (`lean/Compress2x4/Sanity.lean`): A diagonal operator acting on a computational-basis vector returns that vector times one phase. This is the fact behind dropping the diagonal term group of the coarse step when it acts first on the reference basis state: its effect is a global phase.; stays numerical: none
  - rule `phase_invariance`: CompressVqe.phase_invariance (`lean/CompressVqe/Seed.lean`): `phase_invariance` (energy): a global phase c with conj(c) c = 1 does not change <psi|H|psi>.; stays numerical: ['(hc : (starRingEnd ℂ) c * c = 1)']
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `ucr_comm_ctrl_phase`: Compress2x4.ucr_comm_ctrl_phase (`lean/Compress2x4/Conj.lean`): Flags (linsynth._flag_gates): a uniformly controlled rotation commutes with any phase that is diagonal in its control labels (here: the relative phase of a Margolus/RC3X AND whose inputs and output are all controls of the multiplexor), so a relative-phase compute ... uncompute pair around it cancels (with `relphase_cancel`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `ccz_phase`: Compress2x4.ccz_phase (`lean/Compress2x4/Bits.lean`): The phase identity behind the doubly-controlled Z built from three controlled phases and two CNOTs: pi/2 (b c - (a xor b) c + a c) = pi a b c for bits a, b, c.; stays numerical: none
  - rule `walk_factors_comm`: Compress2x4.walk_factors_comm (`lean/Compress2x4/Pair.lean`): The factors Z_i Y_t and Z_j Y_t of the parity walk commute (i, j != t), the premise of W2.; stays numerical: ['(hi : i ≠ t)', '(hj : j ≠ t)']
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [232, 168, 190] | [219, 167, 163] | 2.03e-13 | 4 | 4 | 1.97e-14 / 1.71e-13 | 0 | 8.88e-16 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [378, 222, 327] | [356, 203, 276] | 3.07e-13 | 4 | 4 | 1.64e-15 / 2.93e-13 | 0 | 1.78e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [297, 230, 241] | [270, 214, 198] | 2.29e-13 | 8 | 8 | 1e-15 / 2.08e-13 | 0 | 3.55e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [443, 284, 378] | [407, 250, 311] | 3.79e-13 | 8 | 8 | 1.66e-15 / 3.29e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [355, 245, 278] | [336, 242, 244] | 3.11e-13 | 4 | 4 | 2.86e-14 / 2.56e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [655, 340, 554] | [603, 288, 479] | 2.7e-12 | 11 | 11 | 1.82e-12 / 5.03e-13 | 2.15e-27 | 1.78e-15 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [445, 329, 344] | [411, 312, 292] | 3.67e-13 | 16 | 16 | 2.33e-15 / 3.07e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [745, 426, 620] | [678, 358, 527] | 2.91e-12 | 24 | 24 | 2.01e-12 / 5.54e-13 | 4.94e-28 | 1.78e-15 | n/a |

### `r02-finish-002` (spinnet-bulk, family finish, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case that walks forward from the segment start and backward from the segment end, where every ancilla is |0> on every valid state, keeps for each ancilla wire a known computational value while it only meets x (flip), phases (dropped as a global phase) and gates that use it through its Z basis (cx control -> identity or x on the target, cz / cp -> identity or a phase on the partner, rzz -> rz on the partner), stops the knowledge at any other gate, cancels x.x on one wire, and then re-runs the archived native2q same-pair c-diagonal fusion (code copied from r01-native2q-001) on the shorter list, repeated to a fixed point."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "the parent is exact with ancillas |0> at both ends, so on every valid input an ancilla wire untouched by non-Z-type gates between an end and a gate holds a fixed basis value at that gate, where a controlled gate acts as identity or as its target gate and a phase as a global phase; the decisions read only gate names and wires (never a parameter value), every new parameter is an old one or its negative, and the native2q fusion is an operator identity for every angle checked as a 4x4 matrix at build time."
  - rule `diagonal_mulVec_single`: Compress2x4.diagonal_mulVec_single (`lean/Compress2x4/Sanity.lean`): A diagonal operator acting on a computational-basis vector returns that vector times one phase. This is the fact behind dropping the diagonal term group of the coarse step when it acts first on the reference basis state: its effect is a global phase.; stays numerical: none
  - rule `kron_agree_of_support`: Compress2x4.kron_agree_of_support (`lean/Compress2x4/Glue.lean`): theorem kron_agree_of_support (W U : Matrix σ σ ℂ) (T : Set σ) (hcol : ∀ i, ∀ j ∈ T, W i j = U i j) (v : σ × τ → ℂ) (hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0) : (W ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v = (U ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v; stays numerical: ['(hcol : ∀ i, ∀ j ∈ T, W i j = U i j)', '(hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0)']
  - rule `agree_on_reachable_n`: Compress2x4.agree_on_reachable_n (`lean/Compress2x4/Reach.lean`): theorem agree_on_reachable_n (U V : ℕ → M → M) (S : ℕ → Set M) (hagree : ∀ i, ∀ x ∈ S i, V i x = U i x) (hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1)) : ∀ k, ∀ x ∈ S 0, run V k x = run U k x ∧ run U k x ∈ S k; stays numerical: ['(hagree : ∀ i, ∀ x ∈ S i, V i x = U i x)', '(hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1))']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `xt_mul_xt`: Compress2x4.xt_mul_xt (`lean/Compress2x4/Pair.lean`): theorem xt_mul_xt (t : Fin n) : xt t * xt t = 1; stays numerical: none
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `z_ry_z`: Compress2x4.z_ry_z (`lean/Compress2x4/Conj.lean`): theorem z_ry_z (φ : ℝ) : pz * Ry φ * pz = Ry (-φ); stays numerical: none
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `RZZ_mul_RZZ`: Compress2x4.RZZ_mul_RZZ (`lean/Compress2x4/Sanity.lean`): Two ZZ rotations on the same pair merge by adding their angles (rewrite: RZZ a RZZ b = RZZ (a + b)); in particular they commute.; stays numerical: none
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop6>plaq0` | term boundary | [117, 84, 220] | [111, 82, 214] | 2.33e-13 | 4 | 4412 | 3.27e-15 / 2.24e-13 | 0 | 8.88e-16 | n/a |
| `2x3:plaq0` | inside a term | [77, 63, 82] | [76, 62, 81] | 8.38e-14 | 4 | 4412 | 1.48e-15 / 8.05e-14 | 0 | 0 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [151, 104, 271] | [139, 100, 267] | 2.79e-13 | 4 | 4412 | 2.7e-15 / 2.7e-13 | 0 | 0 | n/a |
| `2x3:plaq1` | inside a term | [86, 72, 91] | [86, 72, 89] | 9.9e-14 | 4 | 4412 | 1.11e-15 / 9.51e-14 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | [112, 81, 207] | [106, 79, 209] | 2.29e-13 | 4 | 4412 | 2.23e-15 / 2.21e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [758, 464, 1361] | [750, 460, 1363] | 4.67e-12 | 4 | 4016 | 2.74e-12 / 1.43e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [1516, 921, 2722] | [1508, 917, 2724] | 3.22e-12 | 4 | 4016 | 2.62e-13 / 2.86e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop9>plaq0` | term boundary | [117, 68, 221] | [111, 66, 215] | 2.34e-13 | 4 | 4016 | 3.32e-15 / 2.24e-13 | 0 | 0 | n/a |
| `2x4:plaq0` | inside a term | [77, 63, 82] | [76, 62, 81] | 8.34e-14 | 4 | 4016 | 8.74e-16 / 8.05e-14 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [213, 147, 396] | [209, 145, 393] | 4.2e-13 | 4 | 4016 | 5.33e-15 / 4.05e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [269, 180, 482] | [259, 176, 481] | 5.05e-13 | 4 | 4016 | 5.11e-15 / 4.89e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [216, 154, 399] | [210, 152, 401] | 4.28e-13 | 4 | 4016 | 4.05e-15 / 4.12e-13 | 0 | 0 | n/a |
| `2x4:plaq2` | inside a term | [98, 71, 188] | [92, 69, 190] | 2.02e-13 | 4 | 4016 | 2.01e-15 / 1.95e-13 | 0 | 0 | n/a |
| `2x4:plaq2>diag` | term boundary | [122, 83, 218] | [116, 81, 220] | 2.44e-13 | 4 | 4016 | 1.96e-15 / 2.34e-13 | 0 | 4.44e-16 | n/a |

### `r02-frameshare-002` (spinnet-bulk, family frameshare, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "every run of consecutive spin-network plaquettes is built from the termresynth 002 pivot frames (W, H . sparse Walsh walk . H, W^dag; construction reused from compress_h/programs/spinnet-bulk/termresynth/002-corner-flag-mux.py) and each junction W_Q W_P^dag is compressed: a controlled recoupling Ry of Q is moved back onto P's inverse Ry on the same vertex bit when both conditions agree on the support (2x3 / 2x4: the shared corner, 3-AND of its links) and the angles are added, then every ancilla that P uncomputes is paired (assignment over a relabelling of Q's ancillas) with a flag Q computes and the uncompute/compute pair is replaced by one relative-phase Toffoli t ^= f_P ^ f_Q (on a CX-made link parity) with one-qubit phase fixes, and 3-literal flags may be split into two kept 2-literal ANDs when that helps; hops and diag are the continued H3 term circuits."; segments ['pair:*', 'group:plaqs', 'layer:HPD', 'layer2:HPD']
- (b) WHY (proposer's words): "on the support of the junction input (the frame image Vp of P's valid states, closed under the pivot pairing of M_P) the moved Ry commutes with every op in between (none touches its target; their diagonals do not involve it) and its condition, replayed classically, equals the earlier one state by state, and each transition block reproduces the classical map and the phase (rccx phase table, checked per state up to one constant) of the pair it replaces, so the new junction equals W_Q W_P^dag on that support up to a global phase, while each single frame W stays a permutation times a pivot-free diagonal so W^dag M W is the term exponential as in termresynth 002."
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_agree_on_invariant`: Compress2x4.exp_agree_on_invariant (`lean/Compress2x4/Exp.lean`): Projector form: if P is idempotent, A and B agree on the range of P, and B maps the range of P into itself, then exp A and exp B agree on the range of P.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `comm_on_invariant`: CompressVqe.comm_on_invariant (`lean/CompressVqe/Seed.lean`): `comm_on_invariant`: circuits C1, C2 that equal commuting operators A1, A2 on a set V that both A1 and A2 map into itself commute on V.; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = A1 *ᵥ v)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = A2 *ᵥ v)', '(hA1 : ∀ v ∈ V, A1 *ᵥ v ∈ V)', '(hA2 : ∀ v ∈ V, A2 *ᵥ v ∈ V)', '(hcomm : A1 * A2 = A2 * A1)']
  - rule `agree_on_reachable`: Compress2x4.agree_on_reachable (`lean/Compress2x4/Sanity.lean`): Restriction to reachable states, two steps: if the candidate step V1 agrees with the exact step U1 on a set S1 of inputs, U1 maps S1 into S2, and V2 agrees with U2 on S2, then the two-step products agree on S1. A circuit only has to be exact on the states it can actually receive.; stays numerical: ['(h1 : ∀ x ∈ S1, V1 x = U1 x)', '(hmap : ∀ x ∈ S1, U1 x ∈ S2)', '(h2 : ∀ y ∈ S2, V2 y = U2 y)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [445, 300, 801] | [427, 282, 703] | 7.71e-13 | 4 | 4412 | 2.41e-14 / 7.32e-13 | 0 | 4.44e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [890, 598, 1602] | [854, 561, 1406] | 1.6e-12 | 4 | 4412 | 8.87e-14 / 1.46e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop6>plaq0` | term boundary | [111, 82, 214] | [90, 58, 144] | 1.47e-13 | 4 | 4412 | 2.39e-15 / 1.41e-13 | 0 | 8.88e-16 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [139, 100, 267] | [126, 82, 169] | 1.72e-13 | 4 | 4412 | 1.96e-15 / 1.66e-13 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | [106, 79, 209] | [85, 53, 119] | 1.24e-13 | 4 | 4412 | 1.39e-15 / 1.19e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop9>plaq0` | term boundary | [111, 66, 215] | [88, 40, 141] | 1.45e-13 | 4 | 4016 | 2.23e-15 / 1.39e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [209, 145, 393] | [199, 129, 296] | 2.9e-13 | 4 | 4016 | 3.17e-15 / 2.8e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [259, 176, 481] | [259, 164, 366] | 3.6e-13 | 4 | 4016 | 4.01e-15 / 3.48e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [210, 152, 401] | [199, 131, 293] | 2.88e-13 | 4 | 4016 | 3.22e-15 / 2.79e-13 | 0 | 0 | n/a |
| `2x4:plaq2>diag` | term boundary | [116, 81, 220] | [97, 56, 132] | 1.38e-13 | 4 | 4016 | 1.36e-15 / 1.33e-13 | 0 | 4.44e-16 | n/a |

### `r02-termresynth-002` (spinnet-bulk, family termresynth, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "each spin-network plaquette is re-synthesised from ctx.term_matrix in a pivot frame built from its corners: CX fan-out from a pivot link (at a corner away from the pivot the link parity is formed and the recoupling done before the fan-out), per 3-valent corner an rccx flag r = e AND (a == b) (e the outside link, a, b the corner's plaquette links), the recoupling Givens rotation as Ry on the vertex bit controlled by r and one link (2-control Gray walk, 4 CX; or a 3-control walk without r when ancillas are short; r may be uncomputed at once to free its wire), the dark flag T = r AND v (rccx; rc3x at a corner without recoupling), optionally N = AND of the NOT T, then H . (sparse Walsh phase polynomial of the pivot amplitude on frame bits plus flags, rz/rzz on a TSP-ordered parity walk, angles 2 theta w_S) . H and the inverse frame; the variant (pivot, flag set) with the fewest two-qubit gates is kept (2x3 plaq0 77 -> 67, plaq1 86 -> 65; 2x4 plaq0 77 -> 65, plaq1 160 -> 139, plaq2 98 -> 65); hops and diag are the continued H3 term circuits."; segments ['term:*', 'pair:*', 'group:plaqs']
- (b) WHY (proposer's words): "in the theta-free frame W (fan-out, corner rotations, flags; each relative-phase Toffoli is a permutation times a diagonal that never involves the pivot, because every pivot-controlled CX comes first) the generator on the valid image equals X_pivot (x) diag(D) (checked at build time by transporting every coupling through the full op list to 1e-11), D = sum_S w_S Z_S exactly on every constrained entry, so W^dag H_p exp(-i theta sum_S w_S Z_S Z_p) H_p W = exp(-i theta H_gamma) on every valid state of both sectors and every theta, the diagonals cancelling between W and W^dag."
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_agree_on_invariant`: Compress2x4.exp_agree_on_invariant (`lean/Compress2x4/Exp.lean`): Projector form: if P is idempotent, A and B agree on the range of P, and B maps the range of P into itself, then exp A and exp B agree on the range of P.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:plaq0` | inside a term | [76, 62, 81] | [67, 43, 105] | 1.04e-13 | 4 | 4412 | 1.13e-15 / 1e-13 | 0 | 0 | n/a |
| `2x3:plaq1` | inside a term | [86, 72, 89] | [65, 40, 94] | 9.67e-14 | 4 | 4412 | 1.48e-15 / 9.3e-14 | 0 | 0 | n/a |
| `2x4:plaq0` | inside a term | [76, 62, 81] | [65, 40, 101] | 1.02e-13 | 4 | 4016 | 1.11e-15 / 9.82e-14 | 0 | 0 | n/a |
| `2x4:plaq1` | inside a term | [160, 121, 313] | [139, 96, 223] | 2.18e-13 | 4 | 4016 | 2.56e-15 / 2.11e-13 | 0 | 0 | n/a |
| `2x4:plaq2` | inside a term | [92, 69, 190] | [65, 40, 94] | 9.62e-14 | 4 | 4016 | 1.25e-15 / 9.3e-14 | 0 | 0 | n/a |

### `r02-startreach-002` (spinnet-start, family startreach, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "the round-1 construction (one-hot B=1 start; per hop the continued H3 term or the LinRot block synthesis on the touched components; support-constant reduction; pp2) with two new term options chosen at the fixed reference angle 0.37: every plaquette may be the termresynth-002 pivot-frame circuit (fan-out, corner AND flags, Gray-walk recoupling, sparse Walsh multiplexor) synthesised either on all valid codes or only on the sector strings of the term-graph components the reachable set touches, and the diagonal factor becomes exp(-i theta sum_S w_S Z_S) with a minimum-cost Walsh support (columns: sub-masks of the H3 diagonal's parity masks; greedy and cost-weighted reweighted-L1 pruning, exact least-squares re-solve) fitted only on the reachable codewords before it (rz / rzz / CX ladder around one rzz); every synthesised option must also reproduce exp(-i theta H_gamma) on a fixed pseudo-random vector over the reachable set at two fixed check angles (sparse simulation against expm_multiply, 1e-9) or it is dropped; at 2x3 the per-term options (H3, LinRot, both pivot frames, diagonal) are then re-chosen by coordinate-descent sweeps on the finished key at the fixed reference points."; segments ['start', 'start+layer:*']
- (b) WHY (proposer's words): "each term option equals exp(-i theta H_gamma) on the span of the codewords it is synthesised for (pivot frame: the generator transported through the theta-free frame is X_pivot (x) diag(D) on that invariant span and D is matched exactly by the Walsh sum; diagonal: sum_S w_S Z_S equals H_diag minus one constant on every reachable codeword, checked to 1e-12), that span contains the reachable set before the term, so by induction over the factors the state stays exact (agree_on_reachable_n, circuit_exact_on_reachable, exp_agree_on_invariant), and the support reduction and pp2 are the round-1 argument unchanged."
  - rule `agree_on_reachable_n`: Compress2x4.agree_on_reachable_n (`lean/Compress2x4/Reach.lean`): theorem agree_on_reachable_n (U V : ℕ → M → M) (S : ℕ → Set M) (hagree : ∀ i, ∀ x ∈ S i, V i x = U i x) (hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1)) : ∀ k, ∀ x ∈ S 0, run V k x = run U k x ∧ run U k x ∈ S k; stays numerical: ['(hagree : ∀ i, ∀ x ∈ S i, V i x = U i x)', '(hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1))']
  - rule `circuit_exact_on_reachable`: Compress2x4.circuit_exact_on_reachable (`lean/Compress2x4/Glue.lean`): G3: per-step agreement on vectors supported on S_i and the reachability map S_i -> S_{i+1} of the exact steps give: the candidate circuit equals the exact one on the reference basis vector (and every vector supported on S_0).; stays numerical: ['(hagree : ∀ i v, (∀ p, p ∉ S i → v p = 0) → V i v = U i v)', '(hmap : ∀ i v, (∀ p, p ∉ S i → v p = 0) → ∀ p, p ∉ S (i + 1) → U i v p = 0)', '(hv : ∀ p, p ∉ S 0 → v p = 0)']
  - rule `exp_step_maps`: Compress2x4.exp_step_maps (`lean/Compress2x4/Glue.lean`): G2 in the form G3 needs: an exact step exp(M) with M block diagonal for C = S_{i+1} ⊇ S_i maps vectors supported on S_i to vectors supported on S_{i+1}.; stays numerical: ['(hsub : Si ⊆ Sj)', '(hM : ∀ i j, (i ∈ Sj ∧ j ∉ Sj) ∨ (i ∉ Sj ∧ j ∈ Sj) → M i j = 0)', '(hv : ∀ p, p ∉ Si → v p = 0)']
  - rule `exp_mulVec_supported`: Compress2x4.exp_mulVec_supported (`lean/Compress2x4/Glue.lean`): theorem exp_mulVec_supported (M : Matrix ι ι ℂ) (C : Set ι) [DecidablePred (· ∈ C)] (hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0) (v : ι → ℂ) (hv : ∀ i, i ∉ C → v i = 0) : ∀ i, i ∉ C → (exp M *ᵥ v) i = 0; stays numerical: ['(hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0)', '(hv : ∀ i, i ∉ C → v i = 0)']
  - rule `kron_agree_of_support`: Compress2x4.kron_agree_of_support (`lean/Compress2x4/Glue.lean`): theorem kron_agree_of_support (W U : Matrix σ σ ℂ) (T : Set σ) (hcol : ∀ i, ∀ j ∈ T, W i j = U i j) (v : σ × τ → ℂ) (hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0) : (W ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v = (U ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v; stays numerical: ['(hcol : ∀ i, ∀ j ∈ T, W i j = U i j)', '(hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `cx_xorLinear`: Compress2x4.cx_xorLinear (`lean/Compress2x4/Bits.lean`): theorem cx_xorLinear {n : ℕ} (c t : Fin n) (hct : c ≠ t) : XorLinear (cxE c t hct); stays numerical: ['(hct : c ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_agree_on_invariant`: Compress2x4.exp_agree_on_invariant (`lean/Compress2x4/Exp.lean`): Projector form: if P is idempotent, A and B agree on the range of P, and B maps the range of P into itself, then exp A and exp B agree on the range of P.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [197, 137, 301] | [170, 125, 289] | 3.41e-13 | 4 | 4 | 1.85e-14 / 3.06e-13 | 0 | 8.88e-16 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [382, 286, 566] | [285, 206, 440] | 4.79e-13 | 4 | 4 | 3.3e-15 / 4.59e-13 | 0 | 1.78e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [218, 154, 429] | [202, 143, 420] | 4.73e-13 | 8 | 8 | 4.84e-15 / 4.45e-13 | 0 | 3.55e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [405, 308, 699] | [319, 225, 569] | 6.33e-13 | 8 | 8 | 6.65e-15 / 5.97e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [304, 202, 443] | [279, 192, 427] | 4.9e-13 | 4 | 4 | 2.1e-14 / 4.5e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [663, 451, 1139] | [501, 325, 749] | 1.67e-12 | 11 | 11 | 6.84e-13 / 7.68e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [350, 229, 674] | [325, 219, 659] | 7.42e-13 | 16 | 16 | 6.82e-15 / 7e-13 | 0 | 1.78e-15 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [709, 478, 1370] | [546, 344, 982] | 2.4e-12 | 24 | 24 | 1.11e-12 / 1.02e-12 | 0 | 3.55e-15 | n/a |

## 3. Rejected candidates

- `r02-native2q-002` (spinnet-bulk, native2q): reason `build_error`, decisions ['rejected: build_error'], worst case `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` error 1.46e-12

## 4. Loop state

- dupflux-bulk: verdict n/a; runs used 10; live families ['seed', 'diagfold', 'finish', 'flagflow', 'frameshare', 'termresynth']; retired []
- dupflux-start: verdict n/a; runs used 2; live families ['seed', 'startreach']; retired []
- spinnet-bulk: verdict n/a; runs used 7; live families ['seed', 'frameshare', 'native2q', 'termresynth', 'finish']; retired []
- spinnet-start: verdict n/a; runs used 2; live families ['seed', 'startreach']; retired []


# Level after round 3

Source: `compress_h/levels/assembly-r03.json`; rules from `compress_h/lean_rules.json` (build log sha256 `e71158a899fdcbdc2f639018839f767b42e69d828bd004f56eb7c84ddc3b052f`).  Every number below is read from `compress_h/levels/round-03.json`.

## 1. Level table

| encoding | unit | key before | key after | -ln P0 after (H2-2 / Helios-1) | pieces | X1 | valid |
|---|---|---|---|---|---|---|---|
| dupflux | U1 2x3 HD | [649, 512, 622] | [646, 513, 622] | 0.8526 / 1.3991 | 1 | 6.83e-13 | True |
| dupflux | U1 2x3 HPD | [797, 581, 759] | [786, 576, 760] | 1.0424 / 1.7084 | 1 | 8.29e-13 | True |
| dupflux | U1 2x4 HD | [1044, 779, 1052] | [1040, 781, 1054] | 1.3758 / 2.2606 | 1 | 3.97e-12 | True |
| dupflux | U1 2x4 HPD | [1337, 908, 1333] | [1308, 886, 1334] | 1.7325 / 2.8445 | 1 | 6.62e-12 | True |
| dupflux | U2 2x3 HD | [1295, 889, 1245] | [1290, 891, 1245] | 1.7107 / 2.8126 | 1 | 1.54e-12 | True |
| dupflux | U2 2x3 HPD | [1592, 1162, 1517] | [1540, 1140, 1489] | 2.0449 / 3.3603 | 1 | 1.76e-12 | True |
| dupflux | U2 2x4 HD | [2085, 1241, 2104] | [2078, 1244, 2109] | 2.7558 / 4.5253 | 1 | 6.09e-12 | True |
| dupflux | U2 2x4 HPD | [2672, 1809, 2665] | [2557, 1751, 2603] | 3.3871 / 5.5633 | 1 | 6.1e-12 | True |
| dupflux | U3 2x3 B0 HD L=1 | [206, 158, 170] | [192, 147, 164] | 0.2478 / 0.4105 | 1 | 2.21e-13 | True |
| dupflux | U3 2x3 B0 HPD L=1 | [341, 194, 288] | [325, 183, 288] | 0.4244 / 0.6980 | 1 | 3.33e-13 | True |
| dupflux | U3 2x3 B1 HD L=1 | [261, 206, 202] | [241, 188, 196] | 0.3180 / 0.5232 | 1 | 2.34e-13 | True |
| dupflux | U3 2x3 B1 HPD L=1 | [396, 242, 319] | [375, 224, 319] | 0.4927 / 0.8089 | 1 | 3.95e-13 | True |
| dupflux | U3 2x4 B0 HD L=1 | [316, 228, 256] | [293, 214, 246] | 0.3767 / 0.6161 | 1 | 3.36e-13 | True |
| dupflux | U3 2x4 B0 HPD L=1 | [580, 274, 498] | [551, 261, 495] | 0.7215 / 1.1884 | 1 | 3.23e-12 | True |
| dupflux | U3 2x4 B1 HD L=1 | [398, 301, 298] | [362, 272, 289] | 0.4746 / 0.7736 | 1 | 3.78e-13 | True |
| dupflux | U3 2x4 B1 HPD L=1 | [662, 347, 539] | [621, 319, 535] | 0.8169 / 1.3435 | 1 | 3.14e-12 | True |
| dupflux | U4 2x3 B0 HD L=2 | [853, 609, 792] | [837, 602, 785] | 1.1022 / 1.8114 | 2 | 8.91e-13 | True |
| dupflux | U4 2x3 B0 HD L=3 | [1499, 986, 1415] | [1481, 980, 1408] | 1.9597 / 3.2243 | 2 | 1.58e-12 | True |
| dupflux | U4 2x3 B0 HPD L=2 | [1137, 775, 1044] | [1107, 757, 1045] | 1.4622 / 2.4020 | 2 | 1.13e-12 | True |
| dupflux | U4 2x3 B0 HPD L=3 | [1932, 1356, 1802] | [1863, 1322, 1774] | 2.4686 / 4.0577 | 2 | 2.94e-12 | True |
| dupflux | U4 2x3 B1 HD L=2 | [908, 657, 824] | [886, 643, 818] | 1.1714 / 1.9231 | 2 | 8.94e-13 | True |
| dupflux | U4 2x3 B1 HD L=3 | [1554, 1034, 1447] | [1530, 1021, 1441] | 2.0288 / 3.3360 | 2 | 1.57e-12 | True |
| dupflux | U4 2x3 B1 HPD L=2 | [1192, 823, 1075] | [1157, 798, 1076] | 1.5297 / 2.5121 | 2 | 1.19e-12 | True |
| dupflux | U4 2x3 B1 HPD L=3 | [1987, 1404, 1833] | [1913, 1363, 1805] | 2.5370 / 4.1686 | 2 | 1.95e-12 | True |
| dupflux | U4 2x4 B0 HD L=2 | [1355, 876, 1308] | [1331, 952, 1299] | 1.7547 / 2.8915 | 2 | 3.81e-12 | True |
| dupflux | U4 2x4 B0 HD L=3 | [2396, 1338, 2360] | [2369, 1415, 2354] | 3.1350 / 5.1565 | 2 | 2.75e-12 | True |
| dupflux | U4 2x4 B0 HPD L=2 | [1916, 1174, 1828] | [1856, 1140, 1831] | 2.4488 / 4.0279 | 2 | 1.3e-11 | True |
| dupflux | U4 2x4 B0 HPD L=3 | [3251, 2075, 3160] | [3107, 2005, 3094] | 4.1051 / 6.7484 | 2 | 3.37e-12 | True |
| dupflux | U4 2x4 B1 HD L=2 | [1437, 924, 1350] | [1401, 1006, 1342] | 1.8558 / 3.0521 | 2 | 1.5e-12 | True |
| dupflux | U4 2x4 B1 HD L=3 | [2478, 1386, 2402] | [2439, 1469, 2397] | 3.2302 / 5.3114 | 2 | 2.82e-12 | True |
| dupflux | U4 2x4 B1 HPD L=2 | [1998, 1247, 1869] | [1925, 1198, 1872] | 2.5445 / 4.1833 | 2 | 5.42e-12 | True |
| dupflux | U4 2x4 B1 HPD L=3 | [3333, 2148, 3201] | [3175, 2062, 3136] | 4.1981 / 6.9011 | 2 | 3.7e-12 | True |
| spinnet | U1 2x3 HD | [294, 197, 529] | [282, 189, 464] | 0.3766 / 0.6339 | 2 | 5.22e-13 | True |
| spinnet | U1 2x3 HPD | [421, 279, 697] | [404, 266, 642] | 0.5307 / 0.8689 | 3 | 7.04e-13 | True |
| spinnet | U1 2x4 HD | [489, 312, 878] | [465, 300, 754] | 0.6189 / 1.0325 | 2 | 8.47e-13 | True |
| spinnet | U1 2x4 HPD | [749, 458, 1243] | [717, 437, 1131] | 0.9476 / 1.5791 | 3 | 4.65e-12 | True |
| spinnet | U2 2x3 HD | [588, 392, 1058] | [564, 376, 922] | 0.7572 / 1.2716 | 4 | 1.11e-12 | True |
| spinnet | U2 2x3 HPD | [842, 556, 1394] | [808, 530, 1278] | 1.0605 / 1.7451 | 6 | 1.45e-12 | True |
| spinnet | U2 2x4 HD | [978, 618, 1756] | [930, 594, 1502] | 1.2460 / 2.0824 | 4 | 2.34e-12 | True |
| spinnet | U2 2x4 HPD | [1498, 909, 2486] | [1434, 867, 2256] | 1.8974 / 3.1716 | 6 | 2.9e-12 | True |
| spinnet | U3 2x3 B0 HD L=1 | [156, 116, 286] | [150, 111, 273] | 0.1935 / 0.3193 | 1 | 3.39e-13 | True |
| spinnet | U3 2x3 B0 HPD L=1 | [272, 198, 438] | [265, 190, 428] | 0.3466 / 0.5875 | 1 | 4.78e-13 | True |
| spinnet | U3 2x3 B1 HD L=1 | [190, 135, 404] | [169, 116, 367] | 0.2222 / 0.3659 | 1 | 4.26e-13 | True |
| spinnet | U3 2x3 B1 HPD L=1 | [308, 218, 552] | [285, 195, 528] | 0.3763 / 0.6314 | 1 | 5.94e-13 | True |
| spinnet | U3 2x4 B0 HD L=1 | [260, 180, 424] | [233, 157, 388] | 0.3001 / 0.5039 | 1 | 4.7e-13 | True |
| spinnet | U3 2x4 B0 HPD L=1 | [482, 313, 746] | [450, 273, 708] | 0.5881 / 0.9846 | 1 | 1.71e-12 | True |
| spinnet | U3 2x4 B1 HD L=1 | [307, 208, 630] | [277, 180, 580] | 0.3596 / 0.5904 | 1 | 6.78e-13 | True |
| spinnet | U3 2x4 B1 HPD L=1 | [527, 333, 954] | [493, 293, 901] | 0.6468 / 1.0863 | 1 | 2.54e-12 | True |
| spinnet | U4 2x3 B0 HD L=2 | [450, 312, 815] | [432, 299, 734] | 0.5750 / 0.9674 | 3 | 8.32e-13 | True |
| spinnet | U4 2x3 B0 HD L=3 | [744, 507, 1344] | [714, 486, 1192] | 0.9563 / 1.6126 | 5 | 1.36e-12 | True |
| spinnet | U4 2x3 B0 HPD L=2 | [693, 475, 1135] | [669, 454, 1070] | 0.8760 / 1.4455 | 4 | 1.17e-12 | True |
| spinnet | U4 2x3 B0 HPD L=3 | [1114, 752, 1832] | [1073, 718, 1706] | 1.4043 / 2.3203 | 7 | 2.19e-12 | True |
| spinnet | U4 2x3 B1 HD L=2 | [484, 331, 933] | [451, 304, 828] | 0.6041 / 1.0157 | 3 | 9.29e-13 | True |
| spinnet | U4 2x3 B1 HD L=3 | [778, 526, 1462] | [733, 491, 1286] | 0.9840 / 1.6527 | 5 | 1.45e-12 | True |
| spinnet | U4 2x3 B1 HPD L=2 | [729, 495, 1249] | [689, 459, 1169] | 0.9036 / 1.4883 | 4 | 1.28e-12 | True |
| spinnet | U4 2x3 B1 HPD L=3 | [1150, 772, 1946] | [1093, 723, 1805] | 1.4385 / 2.3694 | 7 | 1.95e-12 | True |
| spinnet | U4 2x4 B0 HD L=2 | [749, 491, 1302] | [698, 456, 1142] | 0.9206 / 1.5416 | 3 | 2.13e-12 | True |
| spinnet | U4 2x4 B0 HD L=3 | [1238, 797, 2180] | [1163, 750, 1890] | 1.5472 / 2.5910 | 5 | 2.13e-12 | True |
| spinnet | U4 2x4 B0 HPD L=2 | [1231, 767, 1989] | [1167, 706, 1838] | 1.5363 / 2.5755 | 4 | 4.68e-12 | True |
| spinnet | U4 2x4 B0 HPD L=3 | [1980, 1218, 3232] | [1884, 1136, 2963] | 2.4866 / 4.1686 | 7 | 3.22e-12 | True |
| spinnet | U4 2x4 B1 HD L=2 | [796, 519, 1508] | [742, 479, 1334] | 0.9872 / 1.6531 | 3 | 1.51e-12 | True |
| spinnet | U4 2x4 B1 HD L=3 | [1285, 825, 2386] | [1207, 773, 2082] | 1.6032 / 2.6829 | 5 | 2.43e-12 | True |
| spinnet | U4 2x4 B1 HPD L=2 | [1276, 790, 2197] | [1210, 729, 2031] | 1.5942 / 2.6651 | 4 | 3.52e-12 | True |
| spinnet | U4 2x4 B1 HPD L=3 | [2025, 1241, 3440] | [1927, 1159, 3156] | 2.5422 / 4.2559 | 7 | 3.43e-12 | True |

Proven lower bounds (plan section 1): start circuit of the B=1 start only; layers have only trivial bounds.

| cell | B=1 start bound (two-qubit gates) | best B=1 start key | proof |
|---|---|---|---|
| dupflux 2x3 | [2] | [3, 3, 8] | argument on paper, not Lean (product_over_components) |
| spinnet 2x3 | [2] | [3, 3, 8] | argument on paper, not Lean (product_over_components) |
| dupflux 2x4 | [3] | [5, 5, 12] | argument on paper, not Lean (product_over_components) |
| spinnet 2x4 | [3] | [5, 5, 12] | argument on paper, not Lean (product_over_components) |

## 2. Adopted candidates

### `r03-diagfold-003` (dupflux-bulk, family diagfold, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "one HPD layer is built from two exact runs: the hop run is frameshare 002's carried-basis circuit (copied verbatim, its winning variant cached), and the tail (plaquettes, then diag) is termresynth 002's plaquette group in which, before its junction steps, every per-vertex diag block of diagfold 002 (corner: phase on the flux parity; interior: P, P*iw and iw phases together) is moved by diagfold 002's exact moves (whole commuting terms, duplicated-copy swaps at term boundaries, CX/X relabelling, commuting windows) into the plaquette frame where its phase function is cheapest and synthesised there by the optimal CX/rzz phase-polynomial search; then the edge-block merge, CX cancel, gather and hull re-synthesis of termresynth 002 and one pp2 pass."; segments ['layer:HPD']
- (b) WHY (proposer's words): "the hop run is frameshare 002's operator-exact circuit of the same run, the tail's plaquettes are termresynth 002's exact circuits and the diag blocks equal exp(-i theta H_diag) on every valid code and move only by diagfold 002's exact identities, the junction steps are termresynth 002's (each checked at build), and the two runs meet at a term boundary where the state is valid, so the layer equals the ordered product on the valid states up to one global phase; every choice reads gate counts at fixed reference angles, so the gate list is one skeleton."
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `ucr_comm_ctrl_phase`: Compress2x4.ucr_comm_ctrl_phase (`lean/Compress2x4/Conj.lean`): Flags (linsynth._flag_gates): a uniformly controlled rotation commutes with any phase that is diagonal in its control labels (here: the relative phase of a Margolus/RC3X AND whose inputs and output are all controls of the multiplexor), so a relative-phase compute ... uncompute pair around it cancels (with `relphase_cancel`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `exp_agree_mulVec`: Compress2x4.exp_agree_mulVec (`lean/Compress2x4/Exp.lean`): Vector form: the exponentials agree on every vector fixed by the projector.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)', '(hv : P *ᵥ v = v)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `xorLinear_conj_flip`: Compress2x4.xorLinear_conj_flip (`lean/Compress2x4/Bits.lean`): Conjugating an X-string by a CNOT network gives the X-string of the transformed flip vector.; stays numerical: ['(hL : XorLinear L)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `ccz_phase`: Compress2x4.ccz_phase (`lean/Compress2x4/Bits.lean`): The phase identity behind the doubly-controlled Z built from three controlled phases and two CNOTs: pi/2 (b c - (a xor b) c + a c) = pi a b c for bits a, b, c.; stays numerical: none
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `exact_on_span`: CompressVqe.exact_on_span (`lean/CompressVqe/Seed.lean`): `exact_on_span`: a circuit that equals e^{i phi} U (one common phase) on every reference state equals it on every superposition of the references.; stays numerical: ['(h : ∀ r ∈ s, C *ᵥ v r = Complex.exp (φ * Complex.I) • (U *ᵥ v r))']
  - rule `conj_merge`: CompressVqe.conj_merge (`lean/CompressVqe/Seed.lean`): `conj_merge`: two terms in the same frame W (W W' = 1) share it: (W' A W)(W' B W) = W' (A B) W.; stays numerical: ["(hW : W * W' = 1)"]
  - rule `conj_merge_through`: CompressVqe.conj_merge_through (`lean/CompressVqe/Seed.lean`): `conj_merge_through`: an operator M that commutes with the frame W can sit between the two terms: (W' A W) M (W' B W) = W' (A M B) W.; stays numerical: ["(hW : W * W' = 1)", '(hM : W * M = M * W)']
  - rule `exp_comm_indep_angles`: CompressVqe.exp_comm_indep_angles (`lean/CompressVqe/Seed.lean`): `exp_comm_indep_angles`: if A B = B A, then e^{aA} e^{bB} = e^{bB} e^{aA} for all a, b (independent angles): commuting terms may be reordered whatever their angles.; stays numerical: ['(h : A * B = B * A)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `comm_on_invariant`: CompressVqe.comm_on_invariant (`lean/CompressVqe/Seed.lean`): `comm_on_invariant`: circuits C1, C2 that equal commuting operators A1, A2 on a set V that both A1 and A2 map into itself commute on V.; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = A1 *ᵥ v)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = A2 *ᵥ v)', '(hA1 : ∀ v ∈ V, A1 *ᵥ v ∈ V)', '(hA2 : ∀ v ∈ V, A2 *ᵥ v ∈ V)', '(hcomm : A1 * A2 = A2 * A1)']
  - rule `xt_comm_zd`: Compress2x4.xt_comm_zd (`lean/Compress2x4/Ucr.lean`): theorem xt_comm_zd (t i : Fin n) (h : i ≠ t) : xt t * zd i = zd i * xt t; stays numerical: ['(h : i ≠ t)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [820, 605, 785] | [794, 579, 850] | 8.97e-13 | 4 | 4412 | 1.59e-14 / 8.48e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1365, 918, 1371] | [1329, 893, 1523] | 6.2e-12 | 4 | 4016 | 4.1e-12 / 1.48e-12 | 8.73e-27 | 8.88e-16 | n/a |

### `r03-finish-003` (dupflux-bulk, family finish, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case that runs the round-2 finish (finish-002: pp2, one-qubit Clifford-run merging and slides, zy-fuse, native2q same-pair fusion, diagonal-pair merge, extended cx cancellation) and frameshare-002's optimal 4-wire CX-block regrouping, then, to a fixed point, gathers every run of cx / p / rz / rzz / cp / cz gates (and ry on wires that are only cx targets, treated in the rx(pi/2) frame) on at most 4 wires across commuting gates and replaces it by a shortest equivalent CNOT + phase circuit (A* over the GF(2) wire map and the set of phase parities already applied: a parity on one wire costs 0, on two wires one rzz, every cx 1), each followed by the round-2 finish again."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "a region of cx and Z rotations is exactly the permutation x -> A x times the phase exp(-i/2 sum_m theta_m (-1)^{m.x}) with theta_m a signed sum of its rotation parameters (cp, cz split into three parities), so any circuit with the same A and the same parities (theta_m placed whenever some wire or wire pair holds parity m) is the same operator for every angle; a target-only ry wire is the same after the rx(pi/2) frame change; every choice reads gate names and wires only, and each replaced region is checked as a dense matrix at build time."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `xt_mul_xt`: Compress2x4.xt_mul_xt (`lean/Compress2x4/Pair.lean`): theorem xt_mul_xt (t : Fin n) : xt t * xt t = 1; stays numerical: none
  - rule `ht_diag_ht`: Compress2x4.ht_diag_ht (`lean/Compress2x4/Pair.lean`): theorem ht_diag_ht (t : Fin n) (D : Q n → ℂ) (hD : ∀ s, D ((flipE (unitVec t)) s) = D s) : ht t * diagonal D * ht t = diagonal D; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `z_ry_z`: Compress2x4.z_ry_z (`lean/Compress2x4/Conj.lean`): theorem z_ry_z (φ : ℝ) : pz * Ry φ * pz = Ry (-φ); stays numerical: none
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `cx_conj_yt`: Compress2x4.cx_conj_yt (`lean/Compress2x4/Ucr.lean`): W1: one CNOT from control i into the target turns Y_t into Z_i Y_t.; stays numerical: ['(hit : i ≠ t)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `RZZ_mul_RZZ`: Compress2x4.RZZ_mul_RZZ (`lean/Compress2x4/Sanity.lean`): Two ZZ rotations on the same pair merge by adding their angles (rewrite: RZZ a RZZ b = RZZ (a + b)); in particular they commute.; stays numerical: none
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `CZ_mul_CZ`: Compress2x4.CZ_mul_CZ (`lean/Compress2x4/Sanity.lean`): Two adjacent CZ gates on the same pair cancel (template: CZ CZ = I).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `zd_mul_diag`: Compress2x4.zd_mul_diag (`lean/Compress2x4/Pair.lean`): The diagonal in the frame: Z_t diag(D) = diag(s -> (-1)^{s_t} D(s)).; stays numerical: none
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag|hop0` | layer boundary | [134, 114, 162] | [132, 111, 145] | 1.83e-13 | 4 | 4412 | 3.04e-15 / 1.6e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0` | inside a term | [125, 112, 126] | [122, 107, 130] | 1.4e-13 | 4 | 4412 | 2.56e-15 / 1.34e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1` | term boundary | [172, 138, 182] | [170, 135, 161] | 1.76e-13 | 4 | 4412 | 2.3e-15 / 1.68e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [647, 510, 692] | [641, 507, 611] | 6.66e-13 | 4 | 4412 | 1.56e-14 / 6.34e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [652, 514, 708] | [646, 513, 622] | 6.88e-13 | 4 | 4412 | 1.22e-14 / 6.57e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1301, 893, 1419] | [1290, 891, 1245] | 1.58e-12 | 4 | 4412 | 2.42e-13 / 1.31e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [794, 579, 850] | [786, 576, 760] | 8.38e-13 | 4 | 4412 | 1.61e-14 / 7.94e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1627, 1145, 1690] | [1598, 1130, 1547] | 1.81e-12 | 4 | 4412 | 1.55e-13 / 1.61e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop1` | inside a term | [47, 36, 36] | [47, 36, 32] | 3.62e-14 | 4 | 4412 | 3.58e-16 / 3.4e-14 | 0 | 0 | n/a |
| `2x3:hop1>hop2` | term boundary | [146, 113, 114] | [146, 113, 107] | 1.21e-13 | 4 | 4412 | 2.18e-15 / 1.13e-13 | 0 | 0 | n/a |
| `2x3:hop2` | inside a term | [99, 87, 78] | [99, 87, 75] | 8.44e-14 | 4 | 4412 | 1.56e-15 / 7.91e-14 | 0 | 0 | n/a |
| `2x3:hop2>hop3` | term boundary | [218, 183, 184] | [215, 183, 177] | 2.07e-13 | 4 | 4412 | 1.03e-14 / 1.92e-13 | 0 | 0 | n/a |
| `2x3:hop3` | inside a term | [121, 108, 99] | [120, 106, 99] | 1.19e-13 | 4 | 4412 | 8.47e-15 / 1.09e-13 | 0 | 0 | n/a |
| `2x3:hop3>hop4` | term boundary | [238, 197, 236] | [236, 194, 236] | 2.61e-13 | 4 | 4412 | 9.27e-15 / 2.48e-13 | 0 | 0 | n/a |
| `2x3:hop4` | inside a term | [121, 97, 137] | [119, 96, 139] | 1.44e-13 | 4 | 4412 | 1.38e-15 / 1.4e-13 | 0 | 0 | n/a |
| `2x3:hop4>hop5` | term boundary | [230, 181, 310] | [228, 180, 265] | 2.75e-13 | 4 | 4412 | 3.42e-15 / 2.66e-13 | 0 | 0 | n/a |
| `2x3:hop5` | inside a term | [109, 86, 150] | [109, 86, 127] | 1.32e-13 | 4 | 4412 | 1.81e-15 / 1.26e-13 | 0 | 0 | n/a |
| `2x3:hop5>hop6` | term boundary | [156, 123, 186] | [156, 123, 158] | 1.66e-13 | 4 | 4412 | 2e-15 / 1.59e-13 | 0 | 0 | n/a |
| `2x3:hop6` | inside a term | [47, 37, 36] | [47, 37, 31] | 3.49e-14 | 4 | 4412 | 3e-16 / 3.29e-14 | 0 | 0 | n/a |
| `2x3:hop6>diag` | term boundary | [62, 39, 43] | [61, 37, 43] | 9.52e-14 | 4 | 4412 | 2.74e-16 / 6.52e-14 | 0 | 4.44e-16 | n/a |
| `2x3:hop6>plaq0` | term boundary | [124, 77, 116] | [121, 73, 107] | 1.08e-13 | 4 | 4412 | 1.9e-15 / 1.02e-13 | 0 | 0 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [147, 72, 142] | [145, 71, 135] | 1.4e-13 | 4 | 4412 | 2.17e-15 / 1.34e-13 | 0 | 0 | n/a |
| `2x4:diag|hop0` | layer boundary | [144, 114, 169] | [142, 111, 152] | 3.29e-13 | 4 | 4016 | 1.57e-13 / 1.7e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0` | inside a term | [125, 112, 126] | [122, 107, 130] | 1.55e-13 | 4 | 4016 | 1.93e-14 / 1.34e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1` | term boundary | [172, 138, 182] | [170, 135, 161] | 2.11e-13 | 4 | 4016 | 3.87e-14 / 1.68e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [1044, 786, 1038] | [1030, 765, 1044] | 2.26e-12 | 4 | 4016 | 1.17e-12 / 1.07e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1055, 781, 1219] | [1040, 781, 1054] | 3.48e-12 | 4 | 4016 | 2.36e-12 / 1.1e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2107, 1243, 2441] | [2078, 1244, 2109] | 6.17e-12 | 4 | 4016 | 3.94e-12 / 2.19e-12 | 3.08e-28 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1329, 893, 1523] | [1308, 886, 1334] | 6.6e-12 | 4 | 4016 | 4.43e-12 / 1.38e-12 | 4.35e-27 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2725, 1828, 2733] | [2698, 1786, 2750] | 1.38e-11 | 4 | 4016 | 1.09e-11 / 2.85e-12 | 0 | 1.78e-15 | n/a |
| `2x4:hop1` | inside a term | [47, 36, 36] | [47, 36, 32] | 6.55e-14 | 4 | 4016 | 3e-14 / 3.4e-14 | 0 | 0 | n/a |
| `2x4:hop1>hop2` | term boundary | [146, 113, 114] | [146, 113, 107] | 3.65e-13 | 4 | 4016 | 2.48e-13 / 1.13e-13 | 0 | 0 | n/a |
| `2x4:hop2` | inside a term | [99, 87, 78] | [99, 87, 75] | 2.4e-13 | 4 | 4016 | 1.59e-13 / 7.91e-14 | 0 | 0 | n/a |
| `2x4:hop2>hop3` | term boundary | [257, 195, 240] | [251, 189, 241] | 5.13e-13 | 4 | 4016 | 2.55e-13 / 2.53e-13 | 0 | 0 | n/a |
| `2x4:hop3` | inside a term | [160, 128, 161] | [156, 124, 164] | 3.77e-13 | 4 | 4016 | 2.03e-13 / 1.71e-13 | 0 | 0 | n/a |
| `2x4:hop3>hop4` | term boundary | [277, 208, 300] | [273, 202, 303] | 4.74e-13 | 4 | 4016 | 1.6e-13 / 3.09e-13 | 0 | 0 | n/a |
| `2x4:hop4` | inside a term | [121, 97, 137] | [119, 96, 139] | 2.63e-13 | 4 | 4016 | 1.21e-13 / 1.4e-13 | 0 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | [246, 179, 271] | [242, 179, 274] | 4.92e-13 | 4 | 4016 | 2.08e-13 / 2.79e-13 | 0 | 0 | n/a |
| `2x4:hop5` | inside a term | [125, 92, 134] | [123, 89, 137] | 2.15e-13 | 4 | 4016 | 7.23e-14 / 1.39e-13 | 0 | 0 | n/a |
| `2x4:hop5>hop6` | term boundary | [246, 193, 229] | [242, 189, 233] | 5.25e-13 | 4 | 4016 | 2.75e-13 / 2.46e-13 | 0 | 0 | n/a |
| `2x4:hop6` | inside a term | [121, 108, 99] | [120, 106, 99] | 3.01e-13 | 4 | 4016 | 1.9e-13 / 1.09e-13 | 0 | 0 | n/a |
| `2x4:hop6>hop7` | term boundary | [238, 197, 237] | [236, 194, 237] | 5.11e-13 | 4 | 4016 | 2.58e-13 / 2.49e-13 | 0 | 0 | n/a |
| `2x4:hop7` | inside a term | [121, 97, 138] | [119, 96, 140] | 1.67e-13 | 4 | 4016 | 2.37e-14 / 1.41e-13 | 0 | 0 | n/a |
| `2x4:hop7>hop8` | term boundary | [230, 181, 310] | [228, 180, 266] | 3.81e-13 | 4 | 4016 | 1.08e-13 / 2.67e-13 | 0 | 0 | n/a |
| `2x4:hop8` | inside a term | [109, 86, 150] | [109, 86, 127] | 2.01e-13 | 4 | 4016 | 7.15e-14 / 1.26e-13 | 0 | 0 | n/a |
| `2x4:hop8>hop9` | term boundary | [156, 123, 186] | [156, 123, 161] | 3.76e-13 | 4 | 4016 | 2.08e-13 / 1.63e-13 | 0 | 0 | n/a |
| `2x4:hop9` | inside a term | [47, 37, 36] | [47, 37, 34] | 1.16e-13 | 4 | 4016 | 7.76e-14 / 3.66e-14 | 0 | 0 | n/a |
| `2x4:hop9>diag` | term boundary | [72, 39, 55] | [71, 37, 55] | 1.53e-13 | 4 | 4016 | 7.9e-14 / 7.2e-14 | 0 | 8.88e-16 | n/a |
| `2x4:hop9>plaq0` | term boundary | [124, 68, 116] | [121, 64, 110] | 1.87e-13 | 4 | 4016 | 7.73e-14 / 1.06e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [208, 90, 244] | [205, 87, 220] | 2.23e-13 | 4 | 4016 | 3.02e-15 / 2.13e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [279, 128, 306] | [274, 124, 279] | 2.89e-13 | 4 | 4016 | 3.63e-15 / 2.77e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [217, 95, 236] | [213, 92, 211] | 2.24e-13 | 4 | 4016 | 2.7e-15 / 2.15e-13 | 0 | 0 | n/a |

### `r03-frameshare-003` (dupflux-bulk, family frameshare, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "two HPD layers, each built as frameshare 002's carried hop run followed by termresynth 002's plaquette group with the diag blocks in its frames (diagfold 003's layer construction, copied verbatim), except that the last closing edge block of every interior vertex in layer 1's plaquette group is pushed by exact pass-through to the end of layer 1, removed there, and handed to layer 2's frameshare carry as a pending raw-frame single-label block, which merges it with the first opening block at that vertex in layer 2's hop run; then pp2."; segments ['layer2:HPD']
- (b) WHY (proposer's words): "the pushed block crosses only gates it commutes with exactly on every state (CX among its controls relabel its label, CX from a control to another wire, X on a control, diagonal gates and gates off its wires), and from the seam on it is frameshare 001/002's pending block (whole terms crossed only when they commute with it by simulation, merged blocks re-synthesised and checked as single-label operators), so the circuit is the ordered product of the two layers' factors on every valid state; every choice reads gate counts at fixed reference angles, so the gate list is one skeleton."
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `ucr_comm_ctrl_phase`: Compress2x4.ucr_comm_ctrl_phase (`lean/Compress2x4/Conj.lean`): Flags (linsynth._flag_gates): a uniformly controlled rotation commutes with any phase that is diagonal in its control labels (here: the relative phase of a Margolus/RC3X AND whose inputs and output are all controls of the multiplexor), so a relative-phase compute ... uncompute pair around it cancels (with `relphase_cancel`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `exp_agree_mulVec`: Compress2x4.exp_agree_mulVec (`lean/Compress2x4/Exp.lean`): Vector form: the exponentials agree on every vector fixed by the projector.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)', '(hv : P *ᵥ v = v)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `xorLinear_conj_flip`: Compress2x4.xorLinear_conj_flip (`lean/Compress2x4/Bits.lean`): Conjugating an X-string by a CNOT network gives the X-string of the transformed flip vector.; stays numerical: ['(hL : XorLinear L)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `ccz_phase`: Compress2x4.ccz_phase (`lean/Compress2x4/Bits.lean`): The phase identity behind the doubly-controlled Z built from three controlled phases and two CNOTs: pi/2 (b c - (a xor b) c + a c) = pi a b c for bits a, b, c.; stays numerical: none
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `exact_on_span`: CompressVqe.exact_on_span (`lean/CompressVqe/Seed.lean`): `exact_on_span`: a circuit that equals e^{i phi} U (one common phase) on every reference state equals it on every superposition of the references.; stays numerical: ['(h : ∀ r ∈ s, C *ᵥ v r = Complex.exp (φ * Complex.I) • (U *ᵥ v r))']
  - rule `conj_merge`: CompressVqe.conj_merge (`lean/CompressVqe/Seed.lean`): `conj_merge`: two terms in the same frame W (W W' = 1) share it: (W' A W)(W' B W) = W' (A B) W.; stays numerical: ["(hW : W * W' = 1)"]
  - rule `conj_merge_through`: CompressVqe.conj_merge_through (`lean/CompressVqe/Seed.lean`): `conj_merge_through`: an operator M that commutes with the frame W can sit between the two terms: (W' A W) M (W' B W) = W' (A M B) W.; stays numerical: ["(hW : W * W' = 1)", '(hM : W * M = M * W)']
  - rule `exp_comm_indep_angles`: CompressVqe.exp_comm_indep_angles (`lean/CompressVqe/Seed.lean`): `exp_comm_indep_angles`: if A B = B A, then e^{aA} e^{bB} = e^{bB} e^{aA} for all a, b (independent angles): commuting terms may be reordered whatever their angles.; stays numerical: ['(h : A * B = B * A)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `comm_on_invariant`: CompressVqe.comm_on_invariant (`lean/CompressVqe/Seed.lean`): `comm_on_invariant`: circuits C1, C2 that equal commuting operators A1, A2 on a set V that both A1 and A2 map into itself commute on V.; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = A1 *ᵥ v)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = A2 *ᵥ v)', '(hA1 : ∀ v ∈ V, A1 *ᵥ v ∈ V)', '(hA2 : ∀ v ∈ V, A2 *ᵥ v ∈ V)', '(hcomm : A1 * A2 = A2 * A1)']
  - rule `xt_comm_zd`: Compress2x4.xt_comm_zd (`lean/Compress2x4/Ucr.lean`): theorem xt_comm_zd (t i : Fin n) (h : i ≠ t) : xt t * zd i = zd i * xt t; stays numerical: ['(h : i ≠ t)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1598, 1130, 1547] | [1561, 1149, 1660] | 1.83e-12 | 4 | 4412 | 1.16e-13 / 1.66e-12 | 0 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2698, 1786, 2750] | [2604, 1769, 2966] | 5.43e-12 | 4 | 4016 | 2.46e-12 / 2.89e-12 | 0 | 8.88e-16 | n/a |

### `r03-termresynth-003` (dupflux-bulk, family termresynth, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case: every multiplexed-Ry parity walk (a maximal run of cx(c, t) and ry(t) on one target t, extended across gates that avoid t and commute with every later cx of the run, which are moved behind it) is rewritten as the shortest CX walk that visits the same parity masks with the same angles (rotations on equal masks merged) and ends with the same target parity, found by an exact Held-Karp travelling-salesman programme in the Hamming metric (at most 16 distinct masks; skipped when the walk already meets the lower bound), followed by the c2x4 peephole; each case keeps the smaller key of parent and rewrite."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "a parity walk equals the product of the factors exp(-i phi/2 Z^m Y_t) times the final X_t^R, these factors commute pairwise (walk_factors_comm, exp_sum_commuting), so every order of the same (mask, angle) multiset with the same final parity R is the same operator on the whole register, and every moved gate avoids t and commutes with each cx it passes."
  - rule `walk_factors_comm`: Compress2x4.walk_factors_comm (`lean/Compress2x4/Pair.lean`): The factors Z_i Y_t and Z_j Y_t of the parity walk commute (i, j != t), the premise of W2.; stays numerical: ['(hi : i ≠ t)', '(hj : j ≠ t)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `cx_conj_yt`: Compress2x4.cx_conj_yt (`lean/Compress2x4/Ucr.lean`): W1: one CNOT from control i into the target turns Y_t into Z_i Y_t.; stays numerical: ['(hit : i ≠ t)']
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `zd_comm_yt`: Compress2x4.zd_comm_yt (`lean/Compress2x4/Pair.lean`): Z_i commutes with Y_t for i != t (Y_t = i X_t Z_t).; stays numerical: ['(h : i ≠ t)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [641, 507, 611] | [639, 505, 611] | 6.65e-13 | 4 | 4412 | 1.65e-14 / 6.34e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [646, 513, 622] | [644, 511, 622] | 6.89e-13 | 4 | 4412 | 1.38e-14 / 6.57e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1290, 891, 1245] | [1286, 887, 1245] | 1.65e-12 | 4 | 4412 | 2.96e-13 / 1.31e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [786, 576, 760] | [784, 574, 760] | 8.41e-13 | 4 | 4412 | 1.61e-14 / 7.94e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1561, 1149, 1660] | [1557, 1145, 1660] | 1.85e-12 | 4 | 4412 | 1.29e-13 / 1.66e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop1>hop2` | term boundary | [146, 113, 107] | [144, 111, 107] | 1.21e-13 | 4 | 4412 | 2.09e-15 / 1.13e-13 | 0 | 0 | n/a |
| `2x3:hop2` | inside a term | [99, 87, 75] | [97, 85, 75] | 8.42e-14 | 4 | 4412 | 1.55e-15 / 7.91e-14 | 0 | 0 | n/a |
| `2x3:hop2>hop3` | term boundary | [215, 183, 177] | [213, 181, 177] | 2.06e-13 | 4 | 4412 | 1.03e-14 / 1.92e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [1030, 765, 1044] | [1028, 764, 1044] | 2.94e-12 | 4 | 4016 | 1.81e-12 / 1.07e-12 | 1.07e-27 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1040, 781, 1054] | [1038, 780, 1054] | 3.95e-12 | 4 | 4016 | 2.83e-12 / 1.1e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2078, 1244, 2109] | [2074, 1243, 2109] | 6.51e-12 | 4 | 4016 | 4.27e-12 / 2.19e-12 | 1.02e-27 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1308, 886, 1334] | [1306, 885, 1334] | 7.13e-12 | 4 | 4016 | 4.99e-12 / 1.38e-12 | 1.88e-27 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2604, 1769, 2966] | [2600, 1767, 2966] | 4.86e-12 | 4 | 4016 | 1.89e-12 / 2.89e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop1>hop2` | term boundary | [146, 113, 107] | [144, 111, 107] | 3.62e-13 | 4 | 4016 | 2.45e-13 / 1.13e-13 | 1.2e-28 | 0 | n/a |
| `2x4:hop2` | inside a term | [99, 87, 75] | [97, 85, 75] | 2.4e-13 | 4 | 4016 | 1.59e-13 / 7.91e-14 | 0 | 0 | n/a |
| `2x4:hop2>hop3` | term boundary | [251, 189, 241] | [249, 187, 241] | 4.91e-13 | 4 | 4016 | 2.32e-13 / 2.53e-13 | 0 | 0 | n/a |

### `r03-startreach-003` (dupflux-start, family startreach, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "the round-2 startreach circuit (002: one-hot B=1 start, layer-1 terms synthesised on the reachable set, support-constant reduction, pp2) with two passes that use the structural support of the state (union over two reference points and every sign pattern): (1) every block of CX/X gates that can be gathered across commuting gates (forward or backward, up to 6 wires) is replaced by the shortest CNOT list (bidirectional BFS) that equals the block's GF(2) map only on the span of the support values of its wires before (forward) or after (backward) the block; (2) the diagonal group is held back and each of its parities exp(-i theta x Z_S) is tracked backward through CX, X and diagonal gates, switched to a parity equal to it up to a fixed sign on the support when a gate blocks it, and inserted where one wire (or a pair) carries it; terms with x = 0 or constant on the end support are dropped and one-wire terms equal on the end support (duplicated-flux copies) share one rz; then pp2 again."; segments ['start', 'start+layer:*']
- (b) WHY (proposer's words): "a CNOT list that agrees with the block's linear map on the span of the support values maps every basis state that carries amplitude exactly as the block does (cx_xorLinear, perm_eq_of_fun_eq restricted to the support, kron_agree_of_support), and exp(-i phi Z_P) at the end equals exp(-+i phi Z_Q) inserted earlier because between the two points Z_P is conjugated exactly by CX and X (perm_conj_diagonal), commutes with diagonal gates and with gates off its wires (cx_comm_diagonal_of_indep, kron_disjoint_comm), and is replaced only by parities equal to it up to a fixed sign on the support at that point (a constant one is a global phase, diagonal_mulVec_single); with 002's per-factor argument (circuit_exact_on_reachable, agree_on_reachable_n) the state stays exact for every angle, sign pattern and start angle."
  - rule `agree_on_reachable_n`: Compress2x4.agree_on_reachable_n (`lean/Compress2x4/Reach.lean`): theorem agree_on_reachable_n (U V : ℕ → M → M) (S : ℕ → Set M) (hagree : ∀ i, ∀ x ∈ S i, V i x = U i x) (hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1)) : ∀ k, ∀ x ∈ S 0, run V k x = run U k x ∧ run U k x ∈ S k; stays numerical: ['(hagree : ∀ i, ∀ x ∈ S i, V i x = U i x)', '(hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1))']
  - rule `circuit_exact_on_reachable`: Compress2x4.circuit_exact_on_reachable (`lean/Compress2x4/Glue.lean`): G3: per-step agreement on vectors supported on S_i and the reachability map S_i -> S_{i+1} of the exact steps give: the candidate circuit equals the exact one on the reference basis vector (and every vector supported on S_0).; stays numerical: ['(hagree : ∀ i v, (∀ p, p ∉ S i → v p = 0) → V i v = U i v)', '(hmap : ∀ i v, (∀ p, p ∉ S i → v p = 0) → ∀ p, p ∉ S (i + 1) → U i v p = 0)', '(hv : ∀ p, p ∉ S 0 → v p = 0)']
  - rule `exp_step_maps`: Compress2x4.exp_step_maps (`lean/Compress2x4/Glue.lean`): G2 in the form G3 needs: an exact step exp(M) with M block diagonal for C = S_{i+1} ⊇ S_i maps vectors supported on S_i to vectors supported on S_{i+1}.; stays numerical: ['(hsub : Si ⊆ Sj)', '(hM : ∀ i j, (i ∈ Sj ∧ j ∉ Sj) ∨ (i ∉ Sj ∧ j ∈ Sj) → M i j = 0)', '(hv : ∀ p, p ∉ Si → v p = 0)']
  - rule `exp_mulVec_supported`: Compress2x4.exp_mulVec_supported (`lean/Compress2x4/Glue.lean`): theorem exp_mulVec_supported (M : Matrix ι ι ℂ) (C : Set ι) [DecidablePred (· ∈ C)] (hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0) (v : ι → ℂ) (hv : ∀ i, i ∉ C → v i = 0) : ∀ i, i ∉ C → (exp M *ᵥ v) i = 0; stays numerical: ['(hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0)', '(hv : ∀ i, i ∉ C → v i = 0)']
  - rule `kron_agree_of_support`: Compress2x4.kron_agree_of_support (`lean/Compress2x4/Glue.lean`): theorem kron_agree_of_support (W U : Matrix σ σ ℂ) (T : Set σ) (hcol : ∀ i, ∀ j ∈ T, W i j = U i j) (v : σ × τ → ℂ) (hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0) : (W ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v = (U ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v; stays numerical: ['(hcol : ∀ i, ∀ j ∈ T, W i j = U i j)', '(hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0)']
  - rule `projOn_mulVec_of_support`: Compress2x4.projOn_mulVec_of_support (`lean/Compress2x4/Glue.lean`): theorem projOn_mulVec_of_support (C : Set ι) [DecidablePred (· ∈ C)] (v : ι → ℂ) (hv : ∀ i, i ∉ C → v i = 0) : projOn C *ᵥ v = v; stays numerical: ['(hv : ∀ i, i ∉ C → v i = 0)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `cx_xorLinear`: Compress2x4.cx_xorLinear (`lean/Compress2x4/Bits.lean`): theorem cx_xorLinear {n : ℕ} (c t : Fin n) (hct : c ≠ t) : XorLinear (cxE c t hct); stays numerical: ['(hct : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `diagonal_mulVec_single`: Compress2x4.diagonal_mulVec_single (`lean/Compress2x4/Sanity.lean`): A diagonal operator acting on a computational-basis vector returns that vector times one phase. This is the fact behind dropping the diagonal term group of the coarse step when it acts first on the reference basis state: its effect is a global phase.; stays numerical: none
  - rule `phase_invariance`: CompressVqe.phase_invariance (`lean/CompressVqe/Seed.lean`): `phase_invariance` (energy): a global phase c with conj(c) c = 1 does not change <psi|H|psi>.; stays numerical: ['(hc : (starRingEnd ℂ) c * c = 1)']
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `ucr_comm_ctrl_phase`: Compress2x4.ucr_comm_ctrl_phase (`lean/Compress2x4/Conj.lean`): Flags (linsynth._flag_gates): a uniformly controlled rotation commutes with any phase that is diagonal in its control labels (here: the relative phase of a Margolus/RC3X AND whose inputs and output are all controls of the multiplexor), so a relative-phase compute ... uncompute pair around it cancels (with `relphase_cancel`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `ccz_phase`: Compress2x4.ccz_phase (`lean/Compress2x4/Bits.lean`): The phase identity behind the doubly-controlled Z built from three controlled phases and two CNOTs: pi/2 (b c - (a xor b) c + a c) = pi a b c for bits a, b, c.; stays numerical: none
  - rule `walk_factors_comm`: Compress2x4.walk_factors_comm (`lean/Compress2x4/Pair.lean`): The factors Z_i Y_t and Z_j Y_t of the parity walk commute (i, j != t), the premise of W2.; stays numerical: ['(hi : i ≠ t)', '(hj : j ≠ t)']
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [219, 167, 163] | [207, 158, 153] | 2e-13 | 4 | 4 | 2.43e-14 / 1.61e-13 | 0 | 8.88e-16 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [356, 203, 276] | [344, 195, 267] | 2.98e-13 | 4 | 4 | 1.53e-15 / 2.83e-13 | 0 | 1.78e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [270, 214, 198] | [251, 198, 189] | 2.15e-13 | 8 | 8 | 1.09e-15 / 1.98e-13 | 0 | 3.55e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [407, 250, 311] | [389, 235, 302] | 3.71e-13 | 8 | 8 | 1.69e-15 / 3.2e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [336, 242, 244] | [314, 229, 230] | 2.96e-13 | 4 | 4 | 2.43e-14 / 2.41e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [603, 288, 479] | [581, 279, 469] | 2.36e-12 | 11 | 11 | 1.56e-12 / 4.92e-13 | 1.43e-27 | 1.78e-15 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [411, 312, 292] | [376, 285, 279] | 3.52e-13 | 16 | 16 | 2.18e-15 / 2.93e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [678, 358, 527] | [644, 335, 515] | 2.67e-12 | 24 | 24 | 1.8e-12 / 5.41e-13 | 9.27e-28 | 1.78e-15 | n/a |

### `r03-finish-003` (spinnet-bulk, family finish, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case that alternates, to a fixed point, spinnet finish-002's known-ancilla sweeps (every ancilla is |0> at both segment ends; a gate that uses a wire of known value through its Z basis becomes identity, x or a phase) with the support-neutral part of the round-2 dupflux finish (pp2 cx cancellation, merging and gaussian cx-run resynthesis; Z/X one-qubit slides; cx-rotation-cx fusion to rzz; native2q same-pair c-diagonal fusion; diagonal-pair merge; extended cx cancellation), leaves out the one-qubit run normal forms, cx-block regrouping and phase-region gathering, emits s / sdg as p(+-pi/2), and finally pads free gphase(0) gates so that every surviving two-qubit gate keeps its list index in the parent."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "every rewrite is an operator identity for all angles (cx and cz involutions and commutations, same-axis rotation sums, the cx-rotation-cx = rzz identity, the native2q 4x4 block identity checked as a matrix at build time, gphase(0) = 1) except the known-ancilla edits, which are exact on every valid input because the parent returns every ancilla to |0> at both ends; every decision reads gate names and wires only and every new parameter is a signed sum of old ones, so the gate list is one list for all angle sets and affine in them."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `xt_mul_xt`: Compress2x4.xt_mul_xt (`lean/Compress2x4/Pair.lean`): theorem xt_mul_xt (t : Fin n) : xt t * xt t = 1; stays numerical: none
  - rule `ht_diag_ht`: Compress2x4.ht_diag_ht (`lean/Compress2x4/Pair.lean`): theorem ht_diag_ht (t : Fin n) (D : Q n → ℂ) (hD : ∀ s, D ((flipE (unitVec t)) s) = D s) : ht t * diagonal D * ht t = diagonal D; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `z_ry_z`: Compress2x4.z_ry_z (`lean/Compress2x4/Conj.lean`): theorem z_ry_z (φ : ℝ) : pz * Ry φ * pz = Ry (-φ); stays numerical: none
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `cx_conj_yt`: Compress2x4.cx_conj_yt (`lean/Compress2x4/Ucr.lean`): W1: one CNOT from control i into the target turns Y_t into Z_i Y_t.; stays numerical: ['(hit : i ≠ t)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `RZZ_mul_RZZ`: Compress2x4.RZZ_mul_RZZ (`lean/Compress2x4/Sanity.lean`): Two ZZ rotations on the same pair merge by adding their angles (rewrite: RZZ a RZZ b = RZZ (a + b)); in particular they commute.; stays numerical: none
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `CZ_mul_CZ`: Compress2x4.CZ_mul_CZ (`lean/Compress2x4/Sanity.lean`): Two adjacent CZ gates on the same pair cancel (template: CZ CZ = I).; stays numerical: none
  - rule `diagonal_mulVec_single`: Compress2x4.diagonal_mulVec_single (`lean/Compress2x4/Sanity.lean`): A diagonal operator acting on a computational-basis vector returns that vector times one phase. This is the fact behind dropping the diagonal term group of the coarse step when it acts first on the reference basis state: its effect is a global phase.; stays numerical: none
  - rule `kron_agree_of_support`: Compress2x4.kron_agree_of_support (`lean/Compress2x4/Glue.lean`): theorem kron_agree_of_support (W U : Matrix σ σ ℂ) (T : Set σ) (hcol : ∀ i, ∀ j ∈ T, W i j = U i j) (v : σ × τ → ℂ) (hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0) : (W ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v = (U ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v; stays numerical: ['(hcol : ∀ i, ∀ j ∈ T, W i j = U i j)', '(hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0)']
  - rule `agree_on_reachable_n`: Compress2x4.agree_on_reachable_n (`lean/Compress2x4/Reach.lean`): theorem agree_on_reachable_n (U V : ℕ → M → M) (S : ℕ → Set M) (hagree : ∀ i, ∀ x ∈ S i, V i x = U i x) (hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1)) : ∀ k, ∀ x ∈ S 0, run V k x = run U k x ∧ run U k x ∈ S k; stays numerical: ['(hagree : ∀ i, ∀ x ∈ S i, V i x = U i x)', '(hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1))']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag` | inside a term | [14, 11, 19] | [14, 11, 15] | 2.9e-14 | 4 | 4412 | 0 / 2.61e-14 | 0 | 8.88e-16 | n/a |
| `2x3:diag|hop0` | layer boundary | [60, 42, 109] | [60, 42, 103] | 1.4e-13 | 4 | 4412 | 1.19e-14 / 1.24e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1` | term boundary | [69, 48, 128] | [69, 48, 127] | 1.47e-13 | 4 | 4412 | 7.51e-15 / 1.36e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [281, 189, 509] | [281, 189, 501] | 5.76e-13 | 4 | 4412 | 2.37e-14 / 5.4e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [294, 197, 529] | [294, 197, 510] | 5.91e-13 | 4 | 4412 | 1.31e-14 / 5.64e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [588, 392, 1058] | [588, 392, 1014] | 1.2e-12 | 4 | 4412 | 3.59e-14 / 1.13e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [427, 282, 703] | [420, 278, 682] | 7.82e-13 | 4 | 4412 | 2.47e-14 / 7.41e-13 | 0 | 4.44e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [854, 561, 1406] | [840, 554, 1358] | 1.62e-12 | 4 | 4412 | 7.81e-14 / 1.49e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop3>hop4` | term boundary | [105, 71, 192] | [105, 71, 189] | 2.15e-13 | 4 | 4412 | 5.99e-15 / 2.04e-13 | 0 | 0 | n/a |
| `2x3:hop4` | inside a term | [55, 38, 102] | [55, 38, 99] | 1.15e-13 | 4 | 4412 | 4.55e-15 / 1.08e-13 | 0 | 0 | n/a |
| `2x3:hop4>hop5` | term boundary | [91, 62, 162] | [91, 62, 156] | 1.84e-13 | 4 | 4412 | 8.79e-15 / 1.71e-13 | 0 | 0 | n/a |
| `2x3:hop5` | inside a term | [36, 25, 60] | [36, 25, 57] | 6.68e-14 | 4 | 4412 | 1.1e-15 / 6.38e-14 | 0 | 0 | n/a |
| `2x3:hop5>hop6` | term boundary | [59, 42, 99] | [59, 42, 95] | 1.11e-13 | 4 | 4412 | 2.9e-15 / 1.07e-13 | 0 | 0 | n/a |
| `2x3:hop6>diag` | term boundary | [36, 26, 59] | [36, 26, 53] | 7.24e-14 | 4 | 4412 | 7.34e-16 / 6.58e-14 | 0 | 4.44e-16 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [126, 82, 169] | [125, 81, 169] | 1.73e-13 | 4 | 4412 | 1.96e-15 / 1.67e-13 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | [85, 53, 119] | [79, 50, 109] | 1.34e-13 | 4 | 4412 | 1.37e-15 / 1.3e-13 | 0 | 8.88e-16 | n/a |
| `2x4:diag` | inside a term | [24, 16, 30] | [24, 16, 22] | 4.47e-14 | 4 | 4016 | 0 / 3.97e-14 | 0 | 8.88e-16 | n/a |
| `2x4:diag|hop0` | layer boundary | [70, 42, 120] | [70, 42, 110] | 1.48e-13 | 4 | 4016 | 5.77e-15 / 1.38e-13 | 0 | 1.78e-15 | n/a |
| `2x4:hop0>hop1` | term boundary | [69, 48, 128] | [69, 48, 127] | 1.5e-13 | 4 | 4016 | 9.81e-15 / 1.36e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [466, 304, 847] | [466, 304, 833] | 9.47e-13 | 4 | 4016 | 2.59e-14 / 8.99e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [489, 312, 878] | [489, 312, 847] | 9.82e-13 | 4 | 4016 | 2.37e-14 / 9.36e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [978, 618, 1756] | [978, 618, 1688] | 2.64e-12 | 4 | 4016 | 6.09e-13 / 1.87e-12 | 0 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [1508, 917, 2724] | [1508, 917, 2640] | 3.25e-12 | 4 | 4016 | 2.92e-13 / 2.85e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop3>hop4` | term boundary | [126, 77, 235] | [126, 77, 232] | 2.67e-13 | 4 | 4016 | 1.18e-14 / 2.49e-13 | 0 | 0 | n/a |
| `2x4:hop4` | inside a term | [55, 38, 102] | [55, 38, 99] | 1.14e-13 | 4 | 4016 | 3.91e-15 / 1.08e-13 | 0 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | [114, 76, 206] | [114, 76, 199] | 2.32e-13 | 4 | 4016 | 1.15e-14 / 2.16e-13 | 0 | 0 | n/a |
| `2x4:hop5` | inside a term | [59, 38, 104] | [59, 38, 100] | 1.14e-13 | 4 | 4016 | 2.81e-15 / 1.09e-13 | 0 | 0 | n/a |
| `2x4:hop5>hop6` | term boundary | [109, 71, 194] | [109, 71, 190] | 2.18e-13 | 4 | 4016 | 5.01e-15 / 2.08e-13 | 0 | 0 | n/a |
| `2x4:hop6>hop7` | term boundary | [105, 71, 190] | [105, 71, 188] | 2.17e-13 | 4 | 4016 | 8.75e-15 / 2.03e-13 | 0 | 0 | n/a |
| `2x4:hop7` | inside a term | [55, 38, 100] | [55, 38, 98] | 1.15e-13 | 4 | 4016 | 6.71e-15 / 1.07e-13 | 0 | 0 | n/a |
| `2x4:hop8` | inside a term | [36, 25, 60] | [36, 25, 57] | 6.66e-14 | 4 | 4016 | 1.56e-15 / 6.38e-14 | 0 | 0 | n/a |
| `2x4:hop8>hop9` | term boundary | [59, 42, 100] | [59, 42, 96] | 1.11e-13 | 4 | 4016 | 2.47e-15 / 1.07e-13 | 0 | 0 | n/a |
| `2x4:hop9>diag` | term boundary | [46, 26, 71] | [46, 26, 61] | 8.57e-14 | 4 | 4016 | 8.63e-16 / 7.94e-14 | 0 | 8.88e-16 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [199, 129, 296] | [199, 129, 292] | 2.94e-13 | 4 | 4016 | 3.17e-15 / 2.84e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [259, 164, 366] | [259, 164, 360] | 3.66e-13 | 4 | 4016 | 4.01e-15 / 3.54e-13 | 0 | 0 | n/a |
| `2x4:plaq1` | inside a term | [139, 96, 223] | [139, 96, 219] | 2.22e-13 | 4 | 4016 | 2.56e-15 / 2.15e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [199, 131, 293] | [199, 131, 287] | 2.94e-13 | 4 | 4016 | 3.22e-15 / 2.85e-13 | 0 | 0 | n/a |
| `2x4:plaq2>diag` | term boundary | [97, 56, 132] | [89, 52, 116] | 1.53e-13 | 4 | 4016 | 1.41e-15 / 1.47e-13 | 0 | 4.44e-16 | n/a |

### `r03-frameshare-003` (spinnet-bulk, family frameshare, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "in every run of consecutive spin-network hops, the closing cone of hop a at vertex bit v (the gates at its end that act on v and on its flag ancilla and use the links of v's site only as controls; exact reordering, found by a per-wire commutation scan) is carried forward across the following hops that do not flip v (each checked to be block-diagonal in the links of v as a full unitary; flag ancillas reassigned by interval colouring so the carried flag wire is never touched) to the next hop b at v, where it meets b's opening cone; the pair is replaced by one block: the two relative-phase Toffolis on the flag wire telescoped by cancellation, one uniformly controlled Rz walk on v conditioned on (one link) AND (the new flag), fixed one-qubit frames on v, and p gates on the links for the link-only phases, solved from the 2x2 blocks of the pair and kept only when cheaper and when it reproduces the pair on every valid link configuration (2x3: v9 hop0->hop3, v10 hop2->hop4, hop run 281 -> 269; 2x4: v12 hop0->hop3, v13 hop2->hop4, v14 hop3->hop6, v15 hop5->hop7, 466 -> 442); all other gates are the continued H3 hop circuits."; segments ['group:hops']
- (b) WHY (proposer's words): "a cone acts only on v and its flag wire and is diagonal in the link wires, and the hops in between never touch v or that wire and are block-diagonal in the links of v as full unitaries, so the cone commutes with them as an operator identity; at the meeting point the links hold valid configurations and the flag holds f_a(links) (the cone maps that flag value to 0 unitarily on every valid configuration), and the new block equals the two cones there up to one constant phase (checked block by block at build time), so the run equals the product of the H3 hop circuits on the valid states."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `commute_proj_of_block`: Compress2x4.commute_proj_of_block (`lean/Compress2x4/Glue.lean`): theorem commute_proj_of_block (M : Matrix ι ι ℂ) (C : Set ι) [DecidablePred (· ∈ C)] (hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0) : Commute M (projOn C); stays numerical: ['(hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0)']
  - rule `comm_on_invariant`: CompressVqe.comm_on_invariant (`lean/CompressVqe/Seed.lean`): `comm_on_invariant`: circuits C1, C2 that equal commuting operators A1, A2 on a set V that both A1 and A2 map into itself commute on V.; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = A1 *ᵥ v)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = A2 *ᵥ v)', '(hA1 : ∀ v ∈ V, A1 *ᵥ v ∈ V)', '(hA2 : ∀ v ∈ V, A2 *ᵥ v ∈ V)', '(hcomm : A1 * A2 = A2 * A1)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `exact_on_span`: CompressVqe.exact_on_span (`lean/CompressVqe/Seed.lean`): `exact_on_span`: a circuit that equals e^{i phi} U (one common phase) on every reference state equals it on every superposition of the references.; stays numerical: ['(h : ∀ r ∈ s, C *ᵥ v r = Complex.exp (φ * Complex.I) • (U *ᵥ v r))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [281, 189, 501] | [269, 181, 465] | 5.24e-13 | 4 | 4412 | 2.08e-14 / 4.93e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [466, 304, 833] | [442, 292, 757] | 8.47e-13 | 4 | 4016 | 2.5e-14 / 8.04e-13 | 0 | 0 | n/a |

### `r03-native2q-003` (spinnet-bulk, family native2q, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case that (i) finds every qiskit-form rccx block (h, p, cx, p, cx, p, cx, p, h on one flag wire, the four phases asserted to be +-pi/4), (ii) certifies the control swap of a block by a sum-over-paths tracking of every wire's computational value as an ANF polynomial over GF(2) in the input bits and path variables (from the segment start with ancillas 0, and again from the segment end; x / cx / Toffoli update it, diagonal gates and control uses keep it, any other gate gives a fresh path variable), (iii) gives two consecutive certified blocks on one flag a shared outer control and moves one block across the gap between them when its controls see only Z-type gates there, so that cx . p . h | h . p . cx telescopes (6 -> 4 CX per pair), and (iv) runs to a fixed point the r02-native2q-002 one-qubit-run, commutation-cancellation and r01-native2q-001 same-pair c-diagonal fusion passes (code copied) on symbolic parameters (every parent parameter an opaque variable; named gates, constant unitaries and the asserted rccx phases are constants), with one-qubit runs split at idle stretches of more than 6 gates and every merged gate placed where the last gate it replaces stood."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "rccx(q0,q1;t) = rccx(q1,q0;t) (-1)^{t (q0 xor q1)} and the tracking proves t (q0 xor q1) = 0 as a polynomial on every path of the parent's state at the block (the parent is exact with ancillas 0 at both segment ends, the tracked polynomials are exact basis values path by path, and a certified swap leaves the state unchanged, so the certificates of later blocks stay valid); block moves, cancellations, one-qubit merges and the 001 block identity (checked as a 4x4 matrix at build time) are operator identities for all angles; decisions read only gate names, wires and symbolic coefficients, never a parameter value, so the gate list is one list for all angle sets and every new parameter is a rational combination of parent parameters."
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `z_ry_z`: Compress2x4.z_ry_z (`lean/Compress2x4/Conj.lean`): theorem z_ry_z (φ : ℝ) : pz * Ry φ * pz = Ry (-φ); stays numerical: none
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `RZZ_mul_RZZ`: Compress2x4.RZZ_mul_RZZ (`lean/Compress2x4/Sanity.lean`): Two ZZ rotations on the same pair merge by adding their angles (rewrite: RZZ a RZZ b = RZZ (a + b)); in particular they commute.; stays numerical: none
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `CZ_mul_CZ`: Compress2x4.CZ_mul_CZ (`lean/Compress2x4/Sanity.lean`): Two adjacent CZ gates on the same pair cancel (template: CZ CZ = I).; stays numerical: none
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `ht_mul_ht`: Compress2x4.ht_mul_ht (`lean/Compress2x4/Pair.lean`): theorem ht_mul_ht (t : Fin n) : ht t * ht t = 1; stays numerical: none
  - rule `xt_mul_xt`: Compress2x4.xt_mul_xt (`lean/Compress2x4/Pair.lean`): theorem xt_mul_xt (t : Fin n) : xt t * xt t = 1; stays numerical: none
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `cx_xorLinear`: Compress2x4.cx_xorLinear (`lean/Compress2x4/Bits.lean`): theorem cx_xorLinear {n : ℕ} (c t : Fin n) (hct : c ≠ t) : XorLinear (cxE c t hct); stays numerical: ['(hct : c ≠ t)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `diagonal_mulVec_single`: Compress2x4.diagonal_mulVec_single (`lean/Compress2x4/Sanity.lean`): A diagonal operator acting on a computational-basis vector returns that vector times one phase. This is the fact behind dropping the diagonal term group of the coarse step when it acts first on the reference basis state: its effect is a global phase.; stays numerical: none
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0` | inside a term | [46, 33, 90] | [46, 33, 82] | 1.1e-13 | 4 | 4412 | 7.01e-15 / 8.78e-14 | 0 | 4.44e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [269, 181, 465] | [269, 181, 437] | 5.05e-13 | 4 | 4412 | 2.23e-14 / 4.67e-13 | 0 | 0 | n/a |
| `2x3:hop1` | inside a term | [23, 18, 38] | [23, 18, 37] | 4.52e-14 | 4 | 4412 | 1.37e-15 / 3.87e-14 | 0 | 4.44e-16 | n/a |
| `2x3:hop1>hop2` | term boundary | [71, 47, 128] | [71, 47, 118] | 1.44e-13 | 4 | 4412 | 8.21e-15 / 1.25e-13 | 0 | 4.44e-16 | n/a |
| `2x3:hop2` | inside a term | [48, 32, 90] | [48, 32, 81] | 1.05e-13 | 4 | 4412 | 5.73e-15 / 8.68e-14 | 0 | 0 | n/a |
| `2x3:hop2>hop3` | term boundary | [98, 65, 180] | [96, 63, 157] | 1.8e-13 | 4 | 4412 | 5.66e-15 / 1.68e-13 | 0 | 0 | n/a |
| `2x3:hop3` | inside a term | [50, 33, 90] | [50, 33, 82] | 1.03e-13 | 4 | 4412 | 1.39e-15 / 8.78e-14 | 0 | 0 | n/a |
| `2x3:hop6>plaq0` | term boundary | [90, 58, 144] | [90, 58, 142] | 1.55e-13 | 4 | 4412 | 2.6e-15 / 1.41e-13 | 0 | 8.88e-16 | n/a |
| `2x3:plaq0` | inside a term | [67, 43, 105] | [67, 43, 103] | 1.05e-13 | 4 | 4412 | 1.49e-15 / 1e-13 | 0 | 0 | n/a |
| `2x4:hop0` | inside a term | [46, 33, 90] | [46, 33, 82] | 1e-13 | 4 | 4016 | 3.8e-15 / 8.78e-14 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [442, 292, 757] | [442, 292, 706] | 7.98e-13 | 4 | 4016 | 2.4e-14 / 7.55e-13 | 0 | 4.44e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [750, 460, 1363] | [744, 456, 1239] | 4.39e-12 | 4 | 4016 | 2.57e-12 / 1.31e-12 | 0 | 0 | n/a |
| `2x4:hop1` | inside a term | [23, 18, 38] | [23, 18, 37] | 4.76e-14 | 4 | 4016 | 1.48e-15 / 3.87e-14 | 0 | 0 | n/a |
| `2x4:hop1>hop2` | term boundary | [71, 47, 128] | [71, 47, 118] | 1.51e-13 | 4 | 4016 | 8.46e-15 / 1.25e-13 | 0 | 0 | n/a |
| `2x4:hop2` | inside a term | [48, 32, 90] | [48, 32, 81] | 1.03e-13 | 4 | 4016 | 7.99e-15 / 8.68e-14 | 0 | 0 | n/a |
| `2x4:hop2>hop3` | term boundary | [119, 71, 223] | [117, 69, 193] | 2.26e-13 | 4 | 4016 | 1.19e-14 / 2.06e-13 | 0 | 0 | n/a |
| `2x4:hop3` | inside a term | [71, 39, 133] | [71, 39, 118] | 1.37e-13 | 4 | 4016 | 7.79e-15 / 1.25e-13 | 0 | 0 | n/a |
| `2x4:hop6` | inside a term | [50, 33, 90] | [50, 33, 82] | 9.94e-14 | 4 | 4016 | 1.6e-15 / 8.78e-14 | 0 | 0 | n/a |
| `2x4:hop7>hop8` | term boundary | [91, 62, 160] | [91, 62, 147] | 1.74e-13 | 4 | 4016 | 7.76e-15 / 1.58e-13 | 0 | 0 | n/a |
| `2x4:hop9` | inside a term | [23, 18, 40] | [23, 18, 39] | 6.05e-14 | 4 | 4016 | 8.35e-16 / 4.08e-14 | 0 | 0 | n/a |
| `2x4:hop9>plaq0` | term boundary | [88, 40, 141] | [88, 40, 138] | 1.52e-13 | 4 | 4016 | 2.29e-15 / 1.39e-13 | 0 | 0 | n/a |
| `2x4:plaq0` | inside a term | [65, 40, 101] | [65, 40, 99] | 1.02e-13 | 4 | 4016 | 1.24e-15 / 9.82e-14 | 0 | 0 | n/a |

### `r03-termresynth-003` (spinnet-bulk, family termresynth, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "each spin-network plaquette is re-synthesised in the termresynth 002 pivot frame (CX fan-out from a pivot link, per 3-valent corner the flag r = e AND (a == b), recoupling Ry on the vertex bit v under r AND pivot, dark flag T, optional N, H . sparse Walsh walk on the pivot . H, inverse frame), but every recoupling Ry is emitted as an OPEN Gray walk (3 instead of 4 CX; 7 instead of 8 in the flag-free 3-control form) that ends with v holding v XOR r (resp. v XOR e); the dark flag then reads v with a negated literal and the multiplexor table is re-fitted on the new frame (open and closed variants are both searched); runs of consecutive plaquettes reuse the frameshare 002 junction code (rotation merge at the shared corner, flag transitions; code copied from compress_h/programs/spinnet-bulk/frameshare/002-junction-frame-share.py) with each open rotation split into rotation + residual cx and re-fused when they stay adjacent; hops and diag are the continued H3 terms; a final exact peephole turns cx(a,b) . (p / rz on b, diagonal on a, other wires) . cx(a,b) into one rzz (2x3 plaq0 67 -> 65, plaq1 65 -> 61, plaq0>plaq1 126 -> 122, HPD layer 427 -> 417; 2x4 plaq1 139 -> 133, group 259 -> 251, HPD layer 750 -> 741)."; segments ['term:*', 'pair:*', 'group:plaqs', 'layer:HPD', 'layer2:HPD']
- (b) WHY (proposer's words): "an open Gray walk of rz on v between CX(c -> v) equals CX(resid -> v) times the diagonal phase polynomial of the closed walk and CX(resid -> v) commutes with rx(+-pi/2) on v (cx_comm_lincomb_flip_target), so the emitted gates are exactly CX(resid -> v) . mRy; resid is a positive literal of the dark flag's AND, so T keeps its value with the negated v literal, and the new frame W' is checked at build time by transporting every coupling through the full op list (generator = X_pivot (x) diag(D) on the valid image, D = sum_S w_S Z_S to 1e-10), whence W'^dag H exp(-i theta sum w_S Z_S Z_p) H W' = exp(-i theta H_gamma) on every valid state of both sectors; junctions keep frameshare 002's argument (the residual cx is an ordinary op there, so a moved rotation still crosses no op touching its target), and cx . exp(-i a Z_b) . cx = exp(-i a Z_a Z_b) for the fusion."
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_agree_on_invariant`: Compress2x4.exp_agree_on_invariant (`lean/Compress2x4/Exp.lean`): Projector form: if P is idempotent, A and B agree on the range of P, and B maps the range of P into itself, then exp A and exp B agree on the range of P.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `cx_comm_lincomb_flip_target`: Compress2x4.cx_comm_lincomb_flip_target (`lean/Compress2x4/Peephole.lean`): Any linear combination a 1 + b X_t (in particular Rx(theta) on the target) commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [420, 278, 682] | [417, 275, 703] | 7.71e-13 | 4 | 4412 | 2.41e-14 / 7.32e-13 | 0 | 4.44e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [840, 554, 1358] | [834, 548, 1406] | 1.59e-12 | 4 | 4412 | 7.37e-14 / 1.46e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop6>plaq0` | term boundary | [90, 58, 142] | [88, 57, 146] | 1.47e-13 | 4 | 4412 | 2.39e-15 / 1.41e-13 | 0 | 8.88e-16 | n/a |
| `2x3:plaq0` | inside a term | [67, 43, 103] | [65, 42, 107] | 1.04e-13 | 4 | 4412 | 1.13e-15 / 1e-13 | 0 | 0 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [125, 81, 169] | [122, 78, 175] | 1.72e-13 | 4 | 4412 | 1.96e-15 / 1.66e-13 | 0 | 0 | n/a |
| `2x3:plaq1` | inside a term | [65, 40, 94] | [61, 38, 98] | 9.67e-14 | 4 | 4412 | 1.48e-15 / 9.3e-14 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | [79, 50, 109] | [75, 48, 117] | 1.24e-13 | 4 | 4412 | 1.39e-15 / 1.19e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [744, 456, 1239] | [741, 449, 1255] | 4.96e-12 | 4 | 4016 | 2.9e-12 / 1.29e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [1508, 917, 2640] | [1482, 891, 2510] | 3.17e-12 | 4 | 4016 | 4.32e-13 / 2.57e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop9>plaq0` | term boundary | [88, 40, 138] | [86, 40, 143] | 1.45e-13 | 4 | 4016 | 2.23e-15 / 1.39e-13 | 0 | 0 | n/a |
| `2x4:plaq0` | inside a term | [65, 40, 99] | [63, 40, 103] | 1.02e-13 | 4 | 4016 | 1.11e-15 / 9.82e-14 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [199, 129, 292] | [193, 121, 304] | 2.89e-13 | 4 | 4016 | 3.06e-15 / 2.8e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [259, 164, 360] | [251, 154, 378] | 3.59e-13 | 4 | 4016 | 4.09e-15 / 3.48e-13 | 0 | 0 | n/a |
| `2x4:plaq1` | inside a term | [139, 96, 219] | [133, 90, 229] | 2.18e-13 | 4 | 4016 | 2.3e-15 / 2.11e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [199, 131, 287] | [191, 123, 303] | 2.88e-13 | 4 | 4016 | 3.16e-15 / 2.79e-13 | 0 | 0 | n/a |
| `2x4:plaq2` | inside a term | [65, 40, 94] | [61, 38, 98] | 9.62e-14 | 4 | 4016 | 1.25e-15 / 9.3e-14 | 0 | 0 | n/a |
| `2x4:plaq2>diag` | term boundary | [89, 52, 116] | [85, 50, 128] | 1.39e-13 | 4 | 4016 | 1.36e-15 / 1.33e-13 | 0 | 4.44e-16 | n/a |

### `r03-startreach-003` (spinnet-start, family startreach, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "the round-2 circuit (one-hot B=1 start; per term the continued H3 circuit, the LinRot block synthesis or the pivot-frame plaquette on the touched strings, the restricted Walsh diagonal; support-constant reduction; pp2), then up to 6 rounds of a new pass: every maximal block of CX / rzz / cz / cp / p / rz / x gates on at most 7 wires that can be gathered at its first gate is replaced by a cheaper CNOT-phase block that equals it only on the region values the structural support carries there (don't cares elsewhere): its final linear map may differ by the annihilator of those values, its phase function is refitted on them with a sparse parity set (backward elimination over all parities of the block's wires) and resynthesised as the block's own network with gates deleted, as a Gray-synth network or as a TSP parity walk into one wire, the cheapest kept; the parity weights are a fixed pseudo-inverse of the case's own phase values, so they stay affine in the angles on one gate list; each round is followed by the support-constant reduction and pp2, and is kept only if the final states at 2 reference and 6 extra sample points equal the unoptimised ones to 1e-9."; segments ['start', 'start+layer:*']
- (b) WHY (proposer's words): "each replaced block acts as W (x) 1 and its replacement W' agrees with W up to one constant phase on every column of the region values present in the generic structural support (kron_agree_of_support, perm_conj_diagonal), which contains the support at every angle set, the blocks only move past gates on disjoint wires or past gates that close their wires (kron_disjoint_comm), and the phase weights lie in the span checked at redundant sample points, so the state equals the round-2 state (itself exact by agree_on_reachable_n / circuit_exact_on_reachable) up to a global phase at every angle set."
  - rule `agree_on_reachable_n`: Compress2x4.agree_on_reachable_n (`lean/Compress2x4/Reach.lean`): theorem agree_on_reachable_n (U V : ℕ → M → M) (S : ℕ → Set M) (hagree : ∀ i, ∀ x ∈ S i, V i x = U i x) (hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1)) : ∀ k, ∀ x ∈ S 0, run V k x = run U k x ∧ run U k x ∈ S k; stays numerical: ['(hagree : ∀ i, ∀ x ∈ S i, V i x = U i x)', '(hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1))']
  - rule `circuit_exact_on_reachable`: Compress2x4.circuit_exact_on_reachable (`lean/Compress2x4/Glue.lean`): G3: per-step agreement on vectors supported on S_i and the reachability map S_i -> S_{i+1} of the exact steps give: the candidate circuit equals the exact one on the reference basis vector (and every vector supported on S_0).; stays numerical: ['(hagree : ∀ i v, (∀ p, p ∉ S i → v p = 0) → V i v = U i v)', '(hmap : ∀ i v, (∀ p, p ∉ S i → v p = 0) → ∀ p, p ∉ S (i + 1) → U i v p = 0)', '(hv : ∀ p, p ∉ S 0 → v p = 0)']
  - rule `exp_step_maps`: Compress2x4.exp_step_maps (`lean/Compress2x4/Glue.lean`): G2 in the form G3 needs: an exact step exp(M) with M block diagonal for C = S_{i+1} ⊇ S_i maps vectors supported on S_i to vectors supported on S_{i+1}.; stays numerical: ['(hsub : Si ⊆ Sj)', '(hM : ∀ i j, (i ∈ Sj ∧ j ∉ Sj) ∨ (i ∉ Sj ∧ j ∈ Sj) → M i j = 0)', '(hv : ∀ p, p ∉ Si → v p = 0)']
  - rule `exp_mulVec_supported`: Compress2x4.exp_mulVec_supported (`lean/Compress2x4/Glue.lean`): theorem exp_mulVec_supported (M : Matrix ι ι ℂ) (C : Set ι) [DecidablePred (· ∈ C)] (hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0) (v : ι → ℂ) (hv : ∀ i, i ∉ C → v i = 0) : ∀ i, i ∉ C → (exp M *ᵥ v) i = 0; stays numerical: ['(hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0)', '(hv : ∀ i, i ∉ C → v i = 0)']
  - rule `kron_agree_of_support`: Compress2x4.kron_agree_of_support (`lean/Compress2x4/Glue.lean`): theorem kron_agree_of_support (W U : Matrix σ σ ℂ) (T : Set σ) (hcol : ∀ i, ∀ j ∈ T, W i j = U i j) (v : σ × τ → ℂ) (hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0) : (W ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v = (U ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v; stays numerical: ['(hcol : ∀ i, ∀ j ∈ T, W i j = U i j)', '(hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `cx_xorLinear`: Compress2x4.cx_xorLinear (`lean/Compress2x4/Bits.lean`): theorem cx_xorLinear {n : ℕ} (c t : Fin n) (hct : c ≠ t) : XorLinear (cxE c t hct); stays numerical: ['(hct : c ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_agree_on_invariant`: Compress2x4.exp_agree_on_invariant (`lean/Compress2x4/Exp.lean`): Projector form: if P is idempotent, A and B agree on the range of P, and B maps the range of P into itself, then exp A and exp B agree on the range of P.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `exact_on_span`: CompressVqe.exact_on_span (`lean/CompressVqe/Seed.lean`): `exact_on_span`: a circuit that equals e^{i phi} U (one common phase) on every reference state equals it on every superposition of the references.; stays numerical: ['(h : ∀ r ∈ s, C *ᵥ v r = Complex.exp (φ * Complex.I) • (U *ᵥ v r))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [170, 125, 289] | [162, 119, 270] | 3.23e-13 | 4 | 4 | 2.32e-14 / 2.84e-13 | 0 | 1.78e-15 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [285, 206, 440] | [277, 198, 424] | 4.61e-13 | 4 | 4 | 3.39e-15 / 4.4e-13 | 0 | 1.78e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [202, 143, 420] | [175, 122, 376] | 4.27e-13 | 8 | 8 | 7.62e-15 / 3.99e-13 | 0 | 4e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [319, 225, 569] | [291, 201, 535] | 5.94e-13 | 8 | 8 | 8.09e-15 / 5.57e-13 | 0 | 1.33e-15 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [279, 192, 427] | [252, 170, 390] | 4.53e-13 | 4 | 4 | 2.12e-14 / 4.12e-13 | 0 | 1.78e-15 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [501, 325, 749] | [469, 286, 709] | 1.51e-12 | 11 | 11 | 6.15e-13 / 7.26e-13 | 0 | 1.78e-15 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [325, 219, 659] | [290, 191, 599] | 6.84e-13 | 16 | 16 | 9.48e-15 / 6.41e-13 | 0 | 1.78e-15 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [546, 344, 982] | [507, 304, 918] | 2.49e-12 | 24 | 24 | 1.26e-12 / 9.55e-13 | 0 | 3.55e-15 | n/a |

## 3. Rejected candidates

- `r03-flagflow-003` (dupflux-bulk, flagflow): reason `build_error`, decisions [], worst case `n/a` error n/a

Revoked by A6:
- `r03-native2q-003`: assembly_build_error in 2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag assemble U1 2x4 HPD covering 0: 2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag assemble U1 2x4 HPD covering 0: RuntimeError: native2q-003: structural rccx at 414 has a phase -0.5235987755982987 != 0.7853981633974483

## 4. Loop state

- dupflux-bulk: verdict n/a; runs used 15; live families ['seed', 'diagfold', 'finish', 'flagflow', 'frameshare', 'termresynth']; retired []
- dupflux-start: verdict n/a; runs used 3; live families ['seed', 'startreach']; retired []
- spinnet-bulk: verdict n/a; runs used 11; live families ['seed', 'frameshare', 'termresynth', 'finish']; retired ['native2q']
- spinnet-start: verdict n/a; runs used 3; live families ['seed', 'startreach']; retired []


# Level after round 4

Source: `compress_h/levels/assembly-r04.json`; rules from `compress_h/lean_rules.json` (build log sha256 `e71158a899fdcbdc2f639018839f767b42e69d828bd004f56eb7c84ddc3b052f`).  Every number below is read from `compress_h/levels/round-04.json`.

## 1. Level table

| encoding | unit | key before | key after | -ln P0 after (H2-2 / Helios-1) | pieces | X1 | valid |
|---|---|---|---|---|---|---|---|
| dupflux | U1 2x3 HD | [646, 513, 622] | [629, 484, 601] | 0.8294 / 1.3587 | 1 | 6.63e-13 | True |
| dupflux | U1 2x3 HPD | [786, 576, 760] | [766, 536, 746] | 1.0159 / 1.6648 | 1 | 8.24e-13 | True |
| dupflux | U1 2x4 HD | [1040, 781, 1054] | [1003, 732, 1014] | 1.3257 / 2.1745 | 1 | 5.17e-12 | True |
| dupflux | U1 2x4 HPD | [1308, 886, 1334] | [1265, 828, 1294] | 1.6761 / 2.7522 | 1 | 1.98e-11 | True |
| dupflux | U2 2x3 HD | [1290, 891, 1245] | [1257, 840, 1201] | 1.6643 / 2.7318 | 2 | 1.47e-12 | True |
| dupflux | U2 2x3 HPD | [1540, 1140, 1489] | [1510, 1070, 1455] | 2.0070 / 3.2967 | 1 | 1.72e-12 | True |
| dupflux | U2 2x4 HD | [2078, 1244, 2109] | [2006, 1168, 2025] | 2.6604 / 4.3703 | 2 | 1.48e-11 | True |
| dupflux | U2 2x4 HPD | [2557, 1751, 2603] | [2476, 1637, 2517] | 3.2832 / 5.3874 | 1 | 2.53e-11 | True |
| dupflux | U3 2x3 B0 HD L=1 | [192, 147, 164] | [152, 99, 176] | 0.1920 / 0.3206 | 1 | 2.49e-13 | True |
| dupflux | U3 2x3 B0 HPD L=1 | [325, 183, 288] | [286, 148, 300] | 0.3691 / 0.6087 | 1 | 3.57e-13 | True |
| dupflux | U3 2x3 B1 HD L=1 | [241, 188, 196] | [168, 121, 194] | 0.2129 / 0.3498 | 1 | 2.52e-13 | True |
| dupflux | U3 2x3 B1 HPD L=1 | [375, 224, 319] | [302, 170, 320] | 0.3896 / 0.6464 | 1 | 4.18e-13 | True |
| dupflux | U3 2x4 B0 HD L=1 | [293, 214, 246] | [249, 165, 252] | 0.3152 / 0.5189 | 1 | 3.54e-13 | True |
| dupflux | U3 2x4 B0 HPD L=1 | [551, 261, 495] | [508, 225, 503] | 0.6599 / 1.0911 | 1 | 4.55e-12 | True |
| dupflux | U3 2x4 B1 HD L=1 | [362, 272, 289] | [302, 221, 288] | 0.3905 / 0.6420 | 1 | 3.94e-13 | True |
| dupflux | U3 2x4 B1 HPD L=1 | [621, 319, 535] | [561, 283, 537] | 0.7327 / 1.2119 | 1 | 3.62e-12 | True |
| dupflux | U4 2x3 B0 HD L=2 | [837, 602, 785] | [780, 551, 776] | 1.0248 / 1.6918 | 2 | 8.97e-13 | True |
| dupflux | U4 2x3 B0 HD L=3 | [1481, 980, 1408] | [1407, 906, 1376] | 1.8539 / 3.0501 | 3 | 1.54e-12 | True |
| dupflux | U4 2x3 B0 HPD L=2 | [1107, 757, 1045] | [1049, 682, 1044] | 1.3819 / 2.2704 | 2 | 1.15e-12 | True |
| dupflux | U4 2x3 B0 HPD L=3 | [1863, 1322, 1774] | [1793, 1220, 1751] | 2.3718 / 3.9013 | 2 | 2.89e-12 | True |
| dupflux | U4 2x3 B1 HD L=2 | [886, 643, 818] | [796, 573, 794] | 1.0446 / 1.7198 | 2 | 8.94e-13 | True |
| dupflux | U4 2x3 B1 HD L=3 | [1530, 1021, 1441] | [1423, 928, 1394] | 1.8780 / 3.0915 | 3 | 1.55e-12 | True |
| dupflux | U4 2x3 B1 HPD L=2 | [1157, 798, 1076] | [1065, 704, 1064] | 1.4025 / 2.3084 | 2 | 1.2e-12 | True |
| dupflux | U4 2x3 B1 HPD L=3 | [1913, 1363, 1805] | [1809, 1242, 1771] | 2.3919 / 3.9296 | 2 | 1.94e-12 | True |
| dupflux | U4 2x4 B0 HD L=2 | [1331, 952, 1299] | [1248, 872, 1264] | 1.6409 / 2.7061 | 2 | 6.08e-12 | True |
| dupflux | U4 2x4 B0 HD L=3 | [2369, 1415, 2354] | [2251, 1308, 2275] | 2.9718 / 4.8855 | 3 | 2.8e-12 | True |
| dupflux | U4 2x4 B0 HPD L=2 | [1856, 1140, 1831] | [1772, 1035, 1793] | 2.3337 / 3.8412 | 2 | 2.05e-11 | True |
| dupflux | U4 2x4 B0 HPD L=3 | [3107, 2005, 3094] | [2983, 1845, 3015] | 3.9437 / 6.4919 | 2 | 3.4e-12 | True |
| dupflux | U4 2x4 B1 HD L=2 | [1401, 1006, 1342] | [1302, 909, 1297] | 1.7194 / 2.8323 | 2 | 1.73e-12 | True |
| dupflux | U4 2x4 B1 HD L=3 | [2439, 1469, 2397] | [2305, 1345, 2308] | 3.0443 / 5.0059 | 3 | 3.03e-12 | True |
| dupflux | U4 2x4 B1 HPD L=2 | [1925, 1198, 1872] | [1824, 1093, 1826] | 2.4060 / 3.9614 | 2 | 8.43e-12 | True |
| dupflux | U4 2x4 B1 HPD L=3 | [3175, 2062, 3136] | [3034, 1903, 3048] | 4.0104 / 6.5940 | 2 | 3.92e-12 | True |
| spinnet | U1 2x3 HD | [282, 189, 464] | [274, 174, 475] | 0.3661 / 0.6170 | 1 | 5.35e-13 | True |
| spinnet | U1 2x3 HPD | [404, 266, 642] | [395, 245, 650] | 0.5191 / 0.8496 | 1 | 7.16e-13 | True |
| spinnet | U1 2x4 HD | [465, 300, 754] | [452, 278, 767] | 0.6015 / 1.0063 | 1 | 8.64e-13 | True |
| spinnet | U1 2x4 HPD | [717, 437, 1131] | [702, 401, 1141] | 0.9278 / 1.5487 | 1 | 4.74e-12 | True |
| spinnet | U2 2x3 HD | [564, 376, 922] | [548, 346, 950] | 0.7363 / 1.2379 | 1 | 1.13e-12 | True |
| spinnet | U2 2x3 HPD | [808, 530, 1278] | [790, 489, 1300] | 1.0377 / 1.7069 | 1 | 1.49e-12 | True |
| spinnet | U2 2x4 HD | [930, 594, 1502] | [904, 512, 1534] | 1.2095 / 2.0188 | 1 | 2.49e-12 | True |
| spinnet | U2 2x4 HPD | [1434, 867, 2256] | [1404, 798, 2282] | 1.8576 / 3.1107 | 1 | 3e-12 | True |
| spinnet | U3 2x3 B0 HD L=1 | [150, 111, 273] | [148, 103, 219] | 0.1906 / 0.3165 | 1 | 2.81e-13 | True |
| spinnet | U3 2x3 B0 HPD L=1 | [265, 190, 428] | [263, 174, 375] | 0.3417 / 0.5751 | 1 | 4.18e-13 | True |
| spinnet | U3 2x3 B1 HD L=1 | [169, 116, 367] | [167, 106, 304] | 0.2184 / 0.3559 | 1 | 3.61e-13 | True |
| spinnet | U3 2x3 B1 HPD L=1 | [285, 195, 528] | [283, 177, 466] | 0.3742 / 0.6294 | 1 | 5.3e-13 | True |
| spinnet | U3 2x4 B0 HD L=1 | [233, 157, 388] | [229, 144, 332] | 0.2951 / 0.4991 | 1 | 4.12e-13 | True |
| spinnet | U3 2x4 B0 HPD L=1 | [450, 273, 708] | [446, 227, 650] | 0.5832 / 0.9798 | 1 | 8.53e-12 | True |
| spinnet | U3 2x4 B1 HD L=1 | [277, 180, 580] | [274, 165, 452] | 0.3560 / 0.5870 | 1 | 5.44e-13 | True |
| spinnet | U3 2x4 B1 HPD L=1 | [493, 293, 901] | [490, 246, 772] | 0.6403 / 1.0687 | 1 | 5.52e-12 | True |
| spinnet | U4 2x3 B0 HD L=2 | [432, 299, 734] | [422, 275, 690] | 0.5616 / 0.9478 | 2 | 7.83e-13 | True |
| spinnet | U4 2x3 B0 HD L=3 | [714, 486, 1192] | [696, 447, 1165] | 0.9306 / 1.5675 | 2 | 1.33e-12 | True |
| spinnet | U4 2x3 B0 HPD L=2 | [669, 454, 1070] | [658, 418, 1024] | 0.8613 / 1.4233 | 2 | 1.12e-12 | True |
| spinnet | U4 2x3 B0 HPD L=3 | [1073, 718, 1706] | [1053, 662, 1674] | 1.3788 / 2.2796 | 2 | 2.62e-12 | True |
| spinnet | U4 2x3 B1 HD L=2 | [451, 304, 828] | [441, 278, 774] | 0.5915 / 0.9968 | 2 | 8.72e-13 | True |
| spinnet | U4 2x3 B1 HD L=3 | [733, 491, 1286] | [715, 450, 1249] | 0.9609 / 1.6170 | 2 | 1.41e-12 | True |
| spinnet | U4 2x3 B1 HPD L=2 | [689, 459, 1169] | [678, 421, 1114] | 0.8902 / 1.4673 | 2 | 1.22e-12 | True |
| spinnet | U4 2x3 B1 HPD L=3 | [1093, 723, 1805] | [1073, 665, 1764] | 1.4129 / 2.3286 | 2 | 1.91e-12 | True |
| spinnet | U4 2x4 B0 HD L=2 | [698, 456, 1142] | [681, 387, 1095] | 0.8983 / 1.5106 | 2 | 2.23e-12 | True |
| spinnet | U4 2x4 B0 HD L=3 | [1163, 750, 1890] | [1133, 621, 1862] | 1.5054 / 2.5223 | 2 | 2.12e-12 | True |
| spinnet | U4 2x4 B0 HPD L=2 | [1167, 706, 1838] | [1148, 627, 1790] | 1.5085 / 2.5262 | 2 | 1.11e-11 | True |
| spinnet | U4 2x4 B0 HPD L=3 | [1884, 1136, 2963] | [1850, 1021, 2931] | 2.4389 / 4.0888 | 2 | 3.19e-12 | True |
| spinnet | U4 2x4 B1 HD L=2 | [742, 479, 1334] | [726, 406, 1214] | 0.9641 / 1.6118 | 2 | 1.38e-12 | True |
| spinnet | U4 2x4 B1 HD L=3 | [1207, 773, 2082] | [1178, 642, 1981] | 1.5626 / 2.6153 | 2 | 2.45e-12 | True |
| spinnet | U4 2x4 B1 HPD L=2 | [1210, 729, 2031] | [1192, 646, 1911] | 1.5709 / 2.6315 | 2 | 9.03e-12 | True |
| spinnet | U4 2x4 B1 HPD L=3 | [1927, 1159, 3156] | [1894, 1040, 3052] | 2.4957 / 4.1773 | 2 | 4.07e-12 | True |

Proven lower bounds (plan section 1): start circuit of the B=1 start only; layers have only trivial bounds.

| cell | B=1 start bound (two-qubit gates) | best B=1 start key | proof |
|---|---|---|---|
| dupflux 2x3 | [2] | [3, 3, 8] | argument on paper, not Lean (product_over_components) |
| spinnet 2x3 | [2] | [3, 3, 8] | argument on paper, not Lean (product_over_components) |
| dupflux 2x4 | [3] | [5, 5, 12] | argument on paper, not Lean (product_over_components) |
| spinnet 2x4 | [3] | [5, 4, 12] | argument on paper, not Lean (product_over_components) |

## 2. Adopted candidates

### `r04-diagfold-004` (dupflux-bulk, family diagfold, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case that leaves every gate unchanged and only re-orders gates that commute: each gate gets a role per wire (Z: cx control, cz, cp, rzz, p, rz, s, sdg; X: cx target, x, rx; Y: ry; O: everything else), two gates commute when every shared wire has the same role and none is O, a critical-path list scheduler (and a commutation-aware ASAP scheduler, each run forward and on the reversed list) packs the two-qubit gates into the fewest layers allowed by the non-commuting precedences, and the list is re-emitted as a topological order of the new per-wire sequences with the original position as priority (so no gate leaves its neighbourhood and no wire is opened earlier); a case keeps the parent unless its two-qubit depth falls."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "two gates whose actions on every shared wire lie in one commutative algebra ({1, Z} for the diagonal role, {1, X} for the X role, {1, Y} for ry) commute exactly (cx_comm_cx, cx_comm_diagonal_of_indep, cx_comm_flip_target, cx_comm_lincomb_flip_target, kron_disjoint_comm, RZZ_comm), every pair whose order changes on some wire is checked to be such a pair before emission, and a permutation whose inversions all commute leaves the product unchanged for every angle; the choices read gate names and wires only, so the gate list is one skeleton."
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_lincomb_flip_target`: Compress2x4.cx_comm_lincomb_flip_target (`lean/Compress2x4/Peephole.lean`): Any linear combination a 1 + b X_t (in particular Rx(theta) on the target) commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `exp_comm_indep_angles`: CompressVqe.exp_comm_indep_angles (`lean/CompressVqe/Seed.lean`): `exp_comm_indep_angles`: if A B = B A, then e^{aA} e^{bB} = e^{bB} e^{aA} for all a, b (independent angles): commuting terms may be reordered whatever their angles.; stays numerical: ['(h : A * B = B * A)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag|hop0` | layer boundary | [132, 111, 145] | [132, 108, 145] | 1.84e-13 | 4 | 4412 | 3.06e-15 / 1.6e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0` | inside a term | [122, 107, 130] | [122, 104, 130] | 1.4e-13 | 4 | 4412 | 2.53e-15 / 1.34e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1` | term boundary | [170, 135, 161] | [170, 132, 161] | 1.76e-13 | 4 | 4412 | 2.6e-15 / 1.68e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [786, 576, 760] | [786, 554, 760] | 8.44e-13 | 4 | 4412 | 1.68e-14 / 7.94e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1561, 1149, 1660] | [1561, 1116, 1660] | 1.87e-12 | 4 | 4412 | 1.49e-13 / 1.66e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop1>hop2` | term boundary | [146, 113, 107] | [146, 112, 107] | 1.21e-13 | 4 | 4412 | 2.2e-15 / 1.13e-13 | 0 | 0 | n/a |
| `2x3:hop2` | inside a term | [99, 87, 75] | [99, 84, 75] | 8.44e-14 | 4 | 4412 | 1.56e-15 / 7.91e-14 | 0 | 0 | n/a |
| `2x3:hop2>hop3` | term boundary | [215, 183, 177] | [215, 163, 177] | 2.07e-13 | 4 | 4412 | 1.04e-14 / 1.92e-13 | 0 | 0 | n/a |
| `2x3:hop3` | inside a term | [120, 106, 99] | [120, 104, 99] | 1.2e-13 | 4 | 4412 | 8.5e-15 / 1.09e-13 | 0 | 0 | n/a |
| `2x3:hop3>hop4` | term boundary | [236, 194, 236] | [236, 191, 236] | 2.63e-13 | 4 | 4412 | 1.01e-14 / 2.48e-13 | 0 | 0 | n/a |
| `2x3:hop4>hop5` | term boundary | [228, 180, 265] | [228, 179, 265] | 2.75e-13 | 4 | 4412 | 3.26e-15 / 2.66e-13 | 0 | 0 | n/a |
| `2x3:hop6>plaq0` | term boundary | [121, 73, 107] | [121, 66, 107] | 1.08e-13 | 4 | 4412 | 1.76e-15 / 1.02e-13 | 0 | 0 | n/a |
| `2x3:plaq0` | inside a term | [74, 38, 76] | [74, 36, 76] | 7.32e-14 | 4 | 4412 | 1.53e-15 / 6.94e-14 | 0 | 0 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [145, 71, 135] | [145, 66, 135] | 1.41e-13 | 4 | 4412 | 2.67e-15 / 1.34e-13 | 0 | 0 | n/a |
| `2x3:plaq1` | inside a term | [82, 40, 68] | [82, 36, 68] | 7.68e-14 | 4 | 4412 | 9.79e-16 / 7.35e-14 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | [86, 40, 83] | [86, 36, 83] | 1.42e-13 | 4 | 4412 | 8.53e-16 / 1.05e-13 | 0 | 1.78e-15 | n/a |
| `2x4:diag|hop0` | layer boundary | [142, 111, 152] | [142, 108, 152] | 3.29e-13 | 4 | 4016 | 1.57e-13 / 1.7e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0` | inside a term | [122, 107, 130] | [122, 104, 130] | 1.55e-13 | 4 | 4016 | 1.94e-14 / 1.34e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1` | term boundary | [170, 135, 161] | [170, 132, 161] | 3.52e-13 | 4 | 4016 | 1.8e-13 / 1.68e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [1030, 765, 1044] | [1030, 754, 1044] | 6.33e-12 | 4 | 4016 | 5.12e-12 / 1.07e-12 | 1.13e-26 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1040, 781, 1054] | [1040, 771, 1054] | 7.65e-12 | 4 | 4016 | 6.53e-12 / 1.1e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2078, 1244, 2109] | [2078, 1230, 2109] | 1.46e-11 | 4 | 4016 | 1.23e-11 / 2.19e-12 | 6.14e-28 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1308, 886, 1334] | [1308, 868, 1334] | 1.82e-11 | 4 | 4016 | 1.68e-11 / 1.38e-12 | 5.38e-26 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2604, 1769, 2966] | [2604, 1735, 2966] | 1.8e-11 | 4 | 4016 | 1.5e-11 / 2.89e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop1>hop2` | term boundary | [146, 113, 107] | [146, 112, 107] | 3.65e-13 | 4 | 4016 | 2.48e-13 / 1.13e-13 | 0 | 0 | n/a |
| `2x4:hop2` | inside a term | [99, 87, 75] | [99, 84, 75] | 2.4e-13 | 4 | 4016 | 1.59e-13 / 7.91e-14 | 0 | 0 | n/a |
| `2x4:hop2>hop3` | term boundary | [251, 189, 241] | [251, 176, 241] | 4.01e-13 | 4 | 4016 | 1.43e-13 / 2.53e-13 | 0 | 0 | n/a |
| `2x4:hop3>hop4` | term boundary | [273, 202, 303] | [273, 200, 303] | 5.72e-13 | 4 | 4016 | 2.58e-13 / 3.09e-13 | 0 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | [242, 179, 274] | [242, 177, 274] | 4.86e-13 | 4 | 4016 | 2.02e-13 / 2.79e-13 | 0 | 0 | n/a |
| `2x4:hop5>hop6` | term boundary | [242, 189, 233] | [242, 188, 233] | 8.74e-13 | 4 | 4016 | 6.24e-13 / 2.46e-13 | 0 | 0 | n/a |
| `2x4:hop6` | inside a term | [120, 106, 99] | [120, 104, 99] | 3.03e-13 | 4 | 4016 | 1.92e-13 / 1.09e-13 | 0 | 0 | n/a |
| `2x4:hop6>hop7` | term boundary | [236, 194, 237] | [236, 191, 237] | 1.04e-12 | 4 | 4016 | 7.82e-13 / 2.49e-13 | 0 | 0 | n/a |
| `2x4:hop7>hop8` | term boundary | [228, 180, 266] | [228, 179, 266] | 4.25e-13 | 4 | 4016 | 1.52e-13 / 2.67e-13 | 0 | 0 | n/a |
| `2x4:hop9>plaq0` | term boundary | [121, 64, 110] | [121, 63, 110] | 1.87e-13 | 4 | 4016 | 7.73e-14 / 1.06e-13 | 0 | 0 | n/a |
| `2x4:plaq0` | inside a term | [74, 38, 76] | [74, 36, 76] | 7.34e-14 | 4 | 4016 | 1.15e-15 / 6.94e-14 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [205, 87, 220] | [205, 80, 220] | 2.23e-13 | 4 | 4016 | 2.6e-15 / 2.13e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [274, 124, 279] | [274, 115, 279] | 2.89e-13 | 4 | 4016 | 3.84e-15 / 2.77e-13 | 0 | 0 | n/a |
| `2x4:plaq1` | inside a term | [144, 55, 152] | [144, 49, 152] | 1.58e-13 | 4 | 4016 | 1.96e-15 / 1.51e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [213, 92, 211] | [213, 84, 211] | 2.25e-13 | 4 | 4016 | 2.87e-15 / 2.15e-13 | 0 | 0 | n/a |
| `2x4:plaq2` | inside a term | [82, 39, 68] | [82, 36, 68] | 7.71e-14 | 4 | 4016 | 9.79e-16 / 7.35e-14 | 0 | 0 | n/a |
| `2x4:plaq2>diag` | term boundary | [96, 39, 88] | [96, 36, 88] | 1.62e-13 | 4 | 4016 | 1.11e-15 / 1.16e-13 | 0 | 4.44e-16 | n/a |

### `r04-finish-004` (dupflux-bulk, family finish, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case that keeps every gate and re-orders them only: it builds the dependence graph of the gate list (two gates depend iff they share a wire on which their actions are not both Z-type, both X-type or both Y-type, cx = Z on the control and X on the target, cz / cp / rzz / p / rz = Z, x / rx = X, ry = Y, h and general constant unitaries depend on everything on their wire), lays the two-qubit gates out in layers by list scheduling (priority = longest remaining two-qubit path, a gate may run at most 4 two-qubit gates ahead of its original rank), places every one-qubit gate in the slot next to the two-qubit gate it sat beside on its wire, and keeps the result only if the two-qubit depth falls and an independent per-wire inversion check passes."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "every pair of gates whose order changes shares no wire or acts on each shared wire through operators from one commuting family (functions of Z, of X or of Y on that wire), so the two gates commute and the re-ordered list is the same operator for every angle; the order is computed from gate names, wires and constant matrices only, never from an angle."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_lincomb_flip_target`: Compress2x4.cx_comm_lincomb_flip_target (`lean/Compress2x4/Peephole.lean`): Any linear combination a 1 + b X_t (in particular Rx(theta) on the target) commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `exp_comm_indep_angles`: CompressVqe.exp_comm_indep_angles (`lean/CompressVqe/Seed.lean`): `exp_comm_indep_angles`: if A B = B A, then e^{aA} e^{bB} = e^{bB} e^{aA} for all a, b (independent angles): commuting terms may be reordered whatever their angles.; stays numerical: ['(h : A * B = B * A)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [641, 507, 611] | [641, 496, 611] | 6.66e-13 | 4 | 4412 | 1.58e-14 / 6.34e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [646, 513, 622] | [646, 502, 622] | 6.89e-13 | 4 | 4412 | 1.46e-14 / 6.57e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1290, 891, 1245] | [1290, 872, 1245] | 1.55e-12 | 4 | 4412 | 2.08e-13 / 1.31e-12 | 0 | 1.78e-15 | n/a |

### `r04-flagflow-004` (dupflux-bulk, family flagflow, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "flagflow 003's pass (AND blocks on a flag wire found by their CX skeleton, canonicalised by an exact local identity, uncompute/recompute transitions merged by 002's per-chain dynamic program, every changed chain window checked old == new on seeded random states, then pp2) on the round-3 best circuits, with every zero-qubit gphase removed before the pass (phases summed), find_blocks skipping zero-qubit gates, and exactly one gphase carrying the summed phase appended to every changed circuit (also when it is 0, so the gate list does not depend on the angles)."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "removing gphase gates and appending one gphase with their exact sum is the same operator; the rest is 003's exact rewrite (a relative-phase AND is X_t^f times a diagonal, so changing the outer literal multiplies compute and uncompute by one diagonal that commutes with the structurally checked pair middle, and halves cancel through a middle that commutes with them), with every changed chain window compared with the original operator."
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `ucr_comm_ctrl_phase`: Compress2x4.ucr_comm_ctrl_phase (`lean/Compress2x4/Conj.lean`): Flags (linsynth._flag_gates): a uniformly controlled rotation commutes with any phase that is diagonal in its control labels (here: the relative phase of a Margolus/RC3X AND whose inputs and output are all controls of the multiplexor), so a relative-phase compute ... uncompute pair around it cancels (with `relphase_cancel`).; stays numerical: none
  - rule `ht_mul_ht`: Compress2x4.ht_mul_ht (`lean/Compress2x4/Pair.lean`): theorem ht_mul_ht (t : Fin n) : ht t * ht t = 1; stays numerical: none
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag|hop0` | layer boundary | [132, 108, 145] | [127, 104, 138] | 1.73e-13 | 4 | 4412 | 3.27e-15 / 1.5e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0` | inside a term | [122, 104, 130] | [117, 100, 123] | 1.35e-13 | 4 | 4412 | 2.68e-15 / 1.28e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1` | term boundary | [170, 132, 161] | [165, 128, 154] | 1.71e-13 | 4 | 4412 | 2.59e-15 / 1.63e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [641, 496, 611] | [626, 484, 590] | 6.48e-13 | 4 | 4412 | 1.56e-14 / 6.17e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [646, 502, 622] | [631, 490, 601] | 6.64e-13 | 4 | 4412 | 1.4e-14 / 6.33e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1290, 872, 1245] | [1270, 856, 1217] | 1.5e-12 | 4 | 4412 | 1.91e-13 / 1.27e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [786, 554, 760] | [776, 546, 746] | 8.21e-13 | 4 | 4412 | 1.72e-14 / 7.73e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1561, 1116, 1660] | [1539, 1100, 1600] | 1.83e-12 | 4 | 4412 | 1.71e-13 / 1.59e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop3>hop4` | term boundary | [236, 191, 236] | [231, 187, 229] | 2.58e-13 | 4 | 4412 | 1e-14 / 2.42e-13 | 0 | 0 | n/a |
| `2x3:hop4` | inside a term | [119, 96, 139] | [114, 92, 132] | 1.39e-13 | 4 | 4412 | 1.37e-15 / 1.35e-13 | 0 | 0 | n/a |
| `2x3:hop4>hop5` | term boundary | [228, 179, 265] | [218, 171, 251] | 2.63e-13 | 4 | 4412 | 3.08e-15 / 2.55e-13 | 0 | 0 | n/a |
| `2x3:hop5` | inside a term | [109, 86, 127] | [104, 82, 120] | 1.26e-13 | 4 | 4412 | 2.07e-15 / 1.21e-13 | 0 | 0 | n/a |
| `2x3:hop5>hop6` | term boundary | [156, 123, 158] | [151, 119, 151] | 1.6e-13 | 4 | 4412 | 2.27e-15 / 1.54e-13 | 0 | 0 | n/a |
| `2x4:diag|hop0` | layer boundary | [142, 108, 152] | [137, 104, 145] | 2.61e-13 | 4 | 4016 | 9.89e-14 / 1.59e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0` | inside a term | [122, 104, 130] | [117, 100, 123] | 2.21e-13 | 4 | 4016 | 9.08e-14 / 1.28e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1` | term boundary | [170, 132, 161] | [165, 128, 154] | 6.03e-13 | 4 | 4016 | 4.36e-13 / 1.63e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [1030, 754, 1044] | [1000, 730, 1002] | 5.54e-12 | 4 | 4016 | 4.44e-12 / 1.04e-12 | 1.84e-27 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1040, 771, 1054] | [1010, 747, 1012] | 7.49e-12 | 4 | 4016 | 6.42e-12 / 1.05e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2078, 1230, 2109] | [2038, 1206, 2053] | 1.72e-11 | 4 | 4016 | 1.51e-11 / 2.13e-12 | 7.56e-28 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1308, 868, 1334] | [1278, 844, 1292] | 1.68e-11 | 4 | 4016 | 1.54e-11 / 1.33e-12 | 2.05e-26 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2604, 1735, 2966] | [2542, 1689, 2758] | 1.57e-11 | 4 | 4016 | 1.29e-11 / 2.71e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop2>hop3` | term boundary | [251, 176, 241] | [246, 172, 234] | 3.27e-13 | 4 | 4016 | 7.45e-14 / 2.48e-13 | 0 | 0 | n/a |
| `2x4:hop3` | inside a term | [156, 124, 164] | [151, 120, 157] | 3.71e-13 | 4 | 4016 | 2.03e-13 / 1.65e-13 | 0 | 0 | n/a |
| `2x4:hop3>hop4` | term boundary | [273, 200, 303] | [263, 192, 289] | 7.47e-13 | 4 | 4016 | 4.45e-13 / 2.97e-13 | 0 | 0 | n/a |
| `2x4:hop4` | inside a term | [119, 96, 139] | [114, 92, 132] | 2.57e-13 | 4 | 4016 | 1.21e-13 / 1.35e-13 | 0 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | [242, 177, 274] | [232, 169, 260] | 6.65e-13 | 4 | 4016 | 3.93e-13 / 2.68e-13 | 0 | 0 | n/a |
| `2x4:hop5` | inside a term | [123, 89, 137] | [118, 85, 130] | 2.09e-13 | 4 | 4016 | 7.24e-14 / 1.34e-13 | 0 | 0 | n/a |
| `2x4:hop5>hop6` | term boundary | [242, 188, 233] | [237, 184, 226] | 4.13e-13 | 4 | 4016 | 1.68e-13 / 2.4e-13 | 0 | 0 | n/a |
| `2x4:hop6>hop7` | term boundary | [236, 191, 237] | [231, 187, 230] | 1.28e-12 | 4 | 4016 | 9.75e-13 / 2.43e-13 | 1.05e-27 | 0 | n/a |
| `2x4:hop7` | inside a term | [119, 96, 140] | [114, 92, 133] | 1.61e-13 | 4 | 4016 | 2.35e-14 / 1.36e-13 | 0 | 0 | n/a |
| `2x4:hop7>hop8` | term boundary | [228, 179, 266] | [218, 171, 252] | 6.27e-13 | 4 | 4016 | 3.67e-13 / 2.56e-13 | 0 | 0 | n/a |
| `2x4:hop8` | inside a term | [109, 86, 127] | [104, 82, 120] | 2.42e-13 | 4 | 4016 | 1.18e-13 / 1.21e-13 | 0 | 0 | n/a |
| `2x4:hop8>hop9` | term boundary | [156, 123, 161] | [151, 119, 154] | 4.66e-13 | 4 | 4016 | 3.03e-13 / 1.58e-13 | 0 | 0 | n/a |

### `r04-frameshare-004` (dupflux-bulk, family frameshare, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case that types every gate on every wire it touches (Z: cx control, p, rz, cz, cp, rzz, diagonal unitary; X: cx target, x, rx, X-type unitary; Y: ry, Y-type unitary; anything else opaque), splits each wire's gate sequence into maximal runs of one type (the wire's commuting frames), cancels cx / cz / x pairs and merges cp / rzz / p / rz / rx / ry gates of one kind that share a frame on every wire they touch, then lowers the two-qubit depth by a deterministic list scheduler over the commutation order (non-diagonal one-qubit gates kept in parent order, forward and backward sweeps, three priority rules) and writes the result in the parent's order wherever the new per-wire order allows, so that the X1 simulator's support stays near the parent's; the parent is kept when no lower depth is found."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "two gates that share a wire with the same type there (both diagonal, both X-type, both Y-type) commute and gates on disjoint wires commute, so any list that keeps, on every wire, the same sequence of frames with the same members is the same operator for every angle (checked at build: the per-wire frame sequences of input and output are compared and the input is returned if they differ), and gates of one kind that share a frame on every wire they touch meet through commuting gates only, where cx cx = cz cz = x x = 1 and equal-axis rotations add their (affine) parameters."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `RZZ_mul_RZZ`: Compress2x4.RZZ_mul_RZZ (`lean/Compress2x4/Sanity.lean`): Two ZZ rotations on the same pair merge by adding their angles (rewrite: RZZ a RZZ b = RZZ (a + b)); in particular they commute.; stays numerical: none
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `CZ_mul_CZ`: Compress2x4.CZ_mul_CZ (`lean/Compress2x4/Sanity.lean`): Two adjacent CZ gates on the same pair cancel (template: CZ CZ = I).; stays numerical: none
  - rule `xt_mul_xt`: Compress2x4.xt_mul_xt (`lean/Compress2x4/Pair.lean`): theorem xt_mul_xt (t : Fin n) : xt t * xt t = 1; stays numerical: none
  - rule `xt_comm_zd`: Compress2x4.xt_comm_zd (`lean/Compress2x4/Ucr.lean`): theorem xt_comm_zd (t i : Fin n) (h : i ≠ t) : xt t * zd i = zd i * xt t; stays numerical: ['(h : i ≠ t)']
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag|hop0` | layer boundary | [127, 104, 138] | [127, 103, 138] | 1.73e-13 | 4 | 4412 | 3.35e-15 / 1.5e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0` | inside a term | [117, 100, 123] | [117, 99, 123] | 1.35e-13 | 4 | 4412 | 2.71e-15 / 1.28e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [631, 490, 601] | [631, 485, 601] | 6.64e-13 | 4 | 4412 | 1.35e-14 / 6.33e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1270, 856, 1217] | [1270, 849, 1217] | 1.54e-12 | 4 | 4412 | 2.3e-13 / 1.27e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1539, 1100, 1600] | [1531, 1098, 1540] | 1.83e-12 | 4 | 4412 | 1.86e-13 / 1.59e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop3` | inside a term | [120, 104, 99] | [120, 103, 99] | 1.2e-13 | 4 | 4412 | 8.5e-15 / 1.09e-13 | 0 | 0 | n/a |
| `2x3:hop3>hop4` | term boundary | [231, 187, 229] | [231, 185, 229] | 2.58e-13 | 4 | 4412 | 1.02e-14 / 2.42e-13 | 0 | 0 | n/a |
| `2x3:hop4` | inside a term | [114, 92, 132] | [114, 91, 132] | 1.39e-13 | 4 | 4412 | 1.39e-15 / 1.35e-13 | 0 | 0 | n/a |
| `2x3:hop4>hop5` | term boundary | [218, 171, 251] | [218, 169, 251] | 2.63e-13 | 4 | 4412 | 3.12e-15 / 2.55e-13 | 0 | 0 | n/a |
| `2x3:hop5` | inside a term | [104, 82, 120] | [104, 81, 120] | 1.27e-13 | 4 | 4412 | 2.11e-15 / 1.21e-13 | 0 | 0 | n/a |
| `2x3:hop5>hop6` | term boundary | [151, 119, 151] | [151, 118, 151] | 1.6e-13 | 4 | 4412 | 2.33e-15 / 1.54e-13 | 0 | 0 | n/a |
| `2x4:diag|hop0` | layer boundary | [137, 104, 145] | [137, 103, 145] | 2.61e-13 | 4 | 4016 | 9.89e-14 / 1.59e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0` | inside a term | [117, 100, 123] | [117, 99, 123] | 2.21e-13 | 4 | 4016 | 9.09e-14 / 1.28e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [1000, 730, 1002] | [1000, 723, 1002] | 5.75e-12 | 4 | 4016 | 4.65e-12 / 1.04e-12 | 2.74e-27 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1010, 747, 1012] | [1010, 740, 1012] | 8.25e-12 | 4 | 4016 | 7.1e-12 / 1.05e-12 | 3.88e-27 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2038, 1206, 2053] | [2038, 1200, 2053] | 1.38e-11 | 4 | 4016 | 1.17e-11 / 2.13e-12 | 3.79e-28 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2542, 1689, 2758] | [2518, 1685, 2634] | 1.31e-11 | 4 | 4016 | 1.04e-11 / 2.69e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop3` | inside a term | [151, 120, 157] | [151, 118, 157] | 4.62e-13 | 4 | 4016 | 2.93e-13 / 1.65e-13 | 0 | 0 | n/a |
| `2x4:hop3>hop4` | term boundary | [263, 192, 289] | [263, 190, 289] | 7.47e-13 | 4 | 4016 | 4.45e-13 / 2.97e-13 | 0 | 0 | n/a |
| `2x4:hop4` | inside a term | [114, 92, 132] | [114, 91, 132] | 1.87e-13 | 4 | 4016 | 5.08e-14 / 1.35e-13 | 0 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | [232, 169, 260] | [232, 167, 260] | 6.65e-13 | 4 | 4016 | 3.93e-13 / 2.68e-13 | 0 | 0 | n/a |
| `2x4:hop5` | inside a term | [118, 85, 130] | [118, 84, 130] | 1.7e-13 | 4 | 4016 | 3.28e-14 / 1.34e-13 | 0 | 0 | n/a |
| `2x4:hop5>hop6` | term boundary | [237, 184, 226] | [237, 183, 226] | 6.82e-13 | 4 | 4016 | 4.37e-13 / 2.4e-13 | 0 | 0 | n/a |
| `2x4:hop6` | inside a term | [120, 104, 99] | [120, 103, 99] | 3.03e-13 | 4 | 4016 | 1.92e-13 / 1.09e-13 | 0 | 0 | n/a |
| `2x4:hop6>hop7` | term boundary | [231, 187, 230] | [231, 185, 230] | 1.28e-12 | 4 | 4016 | 9.75e-13 / 2.43e-13 | 1.05e-27 | 0 | n/a |
| `2x4:hop7` | inside a term | [114, 92, 133] | [114, 91, 133] | 1.61e-13 | 4 | 4016 | 2.35e-14 / 1.36e-13 | 0 | 0 | n/a |
| `2x4:hop7>hop8` | term boundary | [218, 171, 252] | [218, 169, 252] | 5.85e-13 | 4 | 4016 | 3.24e-13 / 2.56e-13 | 0 | 0 | n/a |
| `2x4:hop8` | inside a term | [104, 82, 120] | [104, 81, 120] | 2.42e-13 | 4 | 4016 | 1.18e-13 / 1.21e-13 | 0 | 0 | n/a |

### `r04-termresynth-004` (dupflux-bulk, family termresynth, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case: termresynth-003's rewrite (every multiplexed-Ry parity walk re-ordered to an exact Held-Karp shortest Hamming tour with the same masks, angles and final parity, then the c2x4 peephole; code unchanged), followed by a re-ordering that changes no gate, done inside each aligned 32-gate block of the list (the X1 simulator's prune interval, so the state after every block stays the parent's): each wire's gates are cut into maximal runs of one type on that wire (Z-type: p, rz, s, sdg, cz, cp, rzz, cx control; X-type: x, rx, cx target; any other gate is a run of its own), a gate may only follow every gate of the previous run on each of its wires, and a greedy list scheduler (ready gate on the lowest current wire level first, longest remaining two-qubit path as tie-break, forward and on the reversed list, 4 rounds, wire levels carried across blocks) keeps the order with the smallest two-qubit depth; zero-qubit gphase gates are carried as wire-less gates; each case keeps the smallest key of parent, walk rewrite and schedule."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "the walk rewrite is termresynth-003's operator identity (walk_factors_comm, exp_sum_commuting, exp_conj_cx_yt; every moved gate avoids t and commutes with each cx it passes), and the schedule only swaps gates that share no wire or have the same type on every shared wire, which commute as operators on the whole register (kron_disjoint_comm; diagonal gates and cx controls: RZZ_comm, cx_comm_diagonal_of_indep, cx_comm_cx; x, rx and cx targets: cx_comm_flip_target, cx_comm_lincomb_flip_target, cx_comm_cx), a property re-checked on the output (on every wire the run index of the parent never decreases, else the parent order is kept), so the pass is the same operator at every angle and sign pattern."
  - rule `walk_factors_comm`: Compress2x4.walk_factors_comm (`lean/Compress2x4/Pair.lean`): The factors Z_i Y_t and Z_j Y_t of the parity walk commute (i, j != t), the premise of W2.; stays numerical: ['(hi : i ≠ t)', '(hj : j ≠ t)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `cx_conj_yt`: Compress2x4.cx_conj_yt (`lean/Compress2x4/Ucr.lean`): W1: one CNOT from control i into the target turns Y_t into Z_i Y_t.; stays numerical: ['(hit : i ≠ t)']
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `zd_comm_yt`: Compress2x4.zd_comm_yt (`lean/Compress2x4/Pair.lean`): Z_i commutes with Y_t for i != t (Y_t = i X_t Z_t).; stays numerical: ['(h : i ≠ t)']
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_lincomb_flip_target`: Compress2x4.cx_comm_lincomb_flip_target (`lean/Compress2x4/Peephole.lean`): Any linear combination a 1 + b X_t (in particular Rx(theta) on the target) commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [626, 484, 590] | [624, 479, 590] | 6.48e-13 | 4 | 4412 | 1.66e-14 / 6.17e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [631, 485, 601] | [629, 484, 601] | 6.63e-13 | 4 | 4412 | 1.25e-14 / 6.33e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1270, 849, 1217] | [1266, 847, 1217] | 1.5e-12 | 4 | 4412 | 1.95e-13 / 1.27e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [776, 546, 746] | [774, 543, 746] | 8.21e-13 | 4 | 4412 | 1.68e-14 / 7.73e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1531, 1098, 1540] | [1527, 1092, 1540] | 1.8e-12 | 4 | 4412 | 1.45e-13 / 1.59e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop1>hop2` | term boundary | [146, 112, 107] | [144, 110, 107] | 1.21e-13 | 4 | 4412 | 2.1e-15 / 1.13e-13 | 0 | 0 | n/a |
| `2x3:hop2` | inside a term | [99, 84, 75] | [97, 82, 75] | 8.42e-14 | 4 | 4412 | 1.55e-15 / 7.91e-14 | 0 | 0 | n/a |
| `2x3:hop2>hop3` | term boundary | [215, 163, 177] | [213, 162, 177] | 2.07e-13 | 4 | 4412 | 1.03e-14 / 1.92e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [1000, 723, 1002] | [998, 722, 1002] | 5.9e-12 | 4 | 4016 | 4.82e-12 / 1.04e-12 | 1.72e-27 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1010, 740, 1012] | [1008, 739, 1012] | 9.34e-12 | 4 | 4016 | 8.2e-12 / 1.05e-12 | 2.98e-27 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2038, 1200, 2053] | [2034, 1198, 2053] | 1.23e-11 | 4 | 4016 | 1.02e-11 / 2.13e-12 | 1.07e-27 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1278, 844, 1292] | [1276, 837, 1292] | 1.49e-11 | 4 | 4016 | 1.36e-11 / 1.33e-12 | 2.9e-26 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2518, 1685, 2634] | [2514, 1671, 2634] | 1.38e-11 | 4 | 4016 | 1.11e-11 / 2.69e-12 | 2.15e-28 | 8.88e-16 | n/a |
| `2x4:hop1>hop2` | term boundary | [146, 112, 107] | [144, 110, 107] | 3.62e-13 | 4 | 4016 | 2.45e-13 / 1.13e-13 | 1.2e-28 | 0 | n/a |
| `2x4:hop2` | inside a term | [99, 84, 75] | [97, 82, 75] | 2.4e-13 | 4 | 4016 | 1.59e-13 / 7.91e-14 | 0 | 0 | n/a |
| `2x4:hop2>hop3` | term boundary | [246, 172, 234] | [244, 170, 234] | 3.27e-13 | 4 | 4016 | 7.45e-14 / 2.48e-13 | 0 | 0 | n/a |
| `2x4:hop8>hop9` | term boundary | [151, 119, 154] | [151, 118, 154] | 4.66e-13 | 4 | 4016 | 3.03e-13 / 1.58e-13 | 0 | 0 | n/a |

### `r04-startreach-004` (dupflux-start, family startreach, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "startreach 003 (one-hot B=1 start, layer-1 terms synthesised on the reachable set, support-constant reduction, support-span CNOT blocks, diagonal folding, pp2) with one more hop candidate, the vertex-frame hop: on the reachable local strings of a hop (closed over the FB = 0 strings of every touched component) every coupling sets the same bits FB and changes at most one vertex pair (c, f), so the hop is Post . exp(-i theta sum_x g(x) Y_b |x><x|) . Pre with Pre = a CX parity frame on <= 2 context bits and a fixed Givens(+-pi/4) on (c, f) (bright and dark vertex strings apart), Post = a fixed phase on b, a relative-phase Toffoli c ^= b AND [parity == v], CX(b -> the other FB bits), the inverse Givens and frame; g is read from Post^-1 H |s> = G Pre |s>, its Walsh support is the cheapest closed parity walk (Held-Karp) with don't-cares on strings that never occur; a design is searched over a small finite set (no angle), checked on the G-Krylov space of every occupied string and against expm at three fixed angles; at 2x3 it replaces hop1, hop2, hop3, hop6 (28, 24-44, 24-44, 52 -> 12, 14-16, 14-16, 18 two-qubit gates), at 2x4 the hops it beats likewise (layer cases B0 HD 314 -> 263, B1 HD 376 -> 312, B0 HPD 581 -> 531, B1 HPD 644 -> 580)."; segments ['start', 'start+layer:*']
- (b) WHY (proposer's words): "on every occupied local string s, Post Pre |s> = |s> and the frame generator H' = Post^-1 H Post equals G on the whole G-Krylov space of Pre |s> (checked at build time), so exp(-i theta H) |s> = Post exp(-i theta G) Pre |s> for every theta (exp_conj_frame, exp_agree_on_invariant; the walk is exp(-i theta G) by cx_conj_yt, exp_conj_cx_yt, walk_factors_comm), the circuit is exact on the reachable set of the state (circuit_exact_on_reachable, agree_on_reachable_n, kron_agree_of_support) and everything else is 003's argument; all choices are theta-free and the angles are 2 theta w_m, so the gate list is one skeleton."
  - rule `exp_agree_on_invariant`: Compress2x4.exp_agree_on_invariant (`lean/Compress2x4/Exp.lean`): Projector form: if P is idempotent, A and B agree on the range of P, and B maps the range of P into itself, then exp A and exp B agree on the range of P.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)']
  - rule `cx_conj_yt`: Compress2x4.cx_conj_yt (`lean/Compress2x4/Ucr.lean`): W1: one CNOT from control i into the target turns Y_t into Z_i Y_t.; stays numerical: ['(hit : i ≠ t)']
  - rule `agree_on_reachable_n`: Compress2x4.agree_on_reachable_n (`lean/Compress2x4/Reach.lean`): theorem agree_on_reachable_n (U V : ℕ → M → M) (S : ℕ → Set M) (hagree : ∀ i, ∀ x ∈ S i, V i x = U i x) (hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1)) : ∀ k, ∀ x ∈ S 0, run V k x = run U k x ∧ run U k x ∈ S k; stays numerical: ['(hagree : ∀ i, ∀ x ∈ S i, V i x = U i x)', '(hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1))']
  - rule `circuit_exact_on_reachable`: Compress2x4.circuit_exact_on_reachable (`lean/Compress2x4/Glue.lean`): G3: per-step agreement on vectors supported on S_i and the reachability map S_i -> S_{i+1} of the exact steps give: the candidate circuit equals the exact one on the reference basis vector (and every vector supported on S_0).; stays numerical: ['(hagree : ∀ i v, (∀ p, p ∉ S i → v p = 0) → V i v = U i v)', '(hmap : ∀ i v, (∀ p, p ∉ S i → v p = 0) → ∀ p, p ∉ S (i + 1) → U i v p = 0)', '(hv : ∀ p, p ∉ S 0 → v p = 0)']
  - rule `exp_step_maps`: Compress2x4.exp_step_maps (`lean/Compress2x4/Glue.lean`): G2 in the form G3 needs: an exact step exp(M) with M block diagonal for C = S_{i+1} ⊇ S_i maps vectors supported on S_i to vectors supported on S_{i+1}.; stays numerical: ['(hsub : Si ⊆ Sj)', '(hM : ∀ i j, (i ∈ Sj ∧ j ∉ Sj) ∨ (i ∉ Sj ∧ j ∈ Sj) → M i j = 0)', '(hv : ∀ p, p ∉ Si → v p = 0)']
  - rule `exp_mulVec_supported`: Compress2x4.exp_mulVec_supported (`lean/Compress2x4/Glue.lean`): theorem exp_mulVec_supported (M : Matrix ι ι ℂ) (C : Set ι) [DecidablePred (· ∈ C)] (hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0) (v : ι → ℂ) (hv : ∀ i, i ∉ C → v i = 0) : ∀ i, i ∉ C → (exp M *ᵥ v) i = 0; stays numerical: ['(hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0)', '(hv : ∀ i, i ∉ C → v i = 0)']
  - rule `kron_agree_of_support`: Compress2x4.kron_agree_of_support (`lean/Compress2x4/Glue.lean`): theorem kron_agree_of_support (W U : Matrix σ σ ℂ) (T : Set σ) (hcol : ∀ i, ∀ j ∈ T, W i j = U i j) (v : σ × τ → ℂ) (hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0) : (W ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v = (U ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v; stays numerical: ['(hcol : ∀ i, ∀ j ∈ T, W i j = U i j)', '(hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0)']
  - rule `projOn_mulVec_of_support`: Compress2x4.projOn_mulVec_of_support (`lean/Compress2x4/Glue.lean`): theorem projOn_mulVec_of_support (C : Set ι) [DecidablePred (· ∈ C)] (v : ι → ℂ) (hv : ∀ i, i ∉ C → v i = 0) : projOn C *ᵥ v = v; stays numerical: ['(hv : ∀ i, i ∉ C → v i = 0)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `cx_xorLinear`: Compress2x4.cx_xorLinear (`lean/Compress2x4/Bits.lean`): theorem cx_xorLinear {n : ℕ} (c t : Fin n) (hct : c ≠ t) : XorLinear (cxE c t hct); stays numerical: ['(hct : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `diagonal_mulVec_single`: Compress2x4.diagonal_mulVec_single (`lean/Compress2x4/Sanity.lean`): A diagonal operator acting on a computational-basis vector returns that vector times one phase. This is the fact behind dropping the diagonal term group of the coarse step when it acts first on the reference basis state: its effect is a global phase.; stays numerical: none
  - rule `phase_invariance`: CompressVqe.phase_invariance (`lean/CompressVqe/Seed.lean`): `phase_invariance` (energy): a global phase c with conj(c) c = 1 does not change <psi|H|psi>.; stays numerical: ['(hc : (starRingEnd ℂ) c * c = 1)']
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `ucr_comm_ctrl_phase`: Compress2x4.ucr_comm_ctrl_phase (`lean/Compress2x4/Conj.lean`): Flags (linsynth._flag_gates): a uniformly controlled rotation commutes with any phase that is diagonal in its control labels (here: the relative phase of a Margolus/RC3X AND whose inputs and output are all controls of the multiplexor), so a relative-phase compute ... uncompute pair around it cancels (with `relphase_cancel`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `ccz_phase`: Compress2x4.ccz_phase (`lean/Compress2x4/Bits.lean`): The phase identity behind the doubly-controlled Z built from three controlled phases and two CNOTs: pi/2 (b c - (a xor b) c + a c) = pi a b c for bits a, b, c.; stays numerical: none
  - rule `walk_factors_comm`: Compress2x4.walk_factors_comm (`lean/Compress2x4/Pair.lean`): The factors Z_i Y_t and Z_j Y_t of the parity walk commute (i, j != t), the premise of W2.; stays numerical: ['(hi : i ≠ t)', '(hj : j ≠ t)']
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [207, 158, 153] | [159, 115, 180] | 2.39e-13 | 4 | 4 | 2.21e-14 / 2.05e-13 | 0 | 8.88e-16 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [344, 195, 267] | [297, 175, 293] | 3.44e-13 | 4 | 4 | 2.64e-15 / 3.27e-13 | 0 | 1.78e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [251, 198, 189] | [177, 134, 197] | 2.43e-13 | 8 | 8 | 3.09e-15 / 2.23e-13 | 0 | 3.55e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [389, 235, 302] | [315, 194, 310] | 3.99e-13 | 8 | 8 | 6.02e-15 / 3.45e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [314, 229, 230] | [263, 184, 251] | 3.35e-13 | 4 | 4 | 1.46e-14 / 2.79e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [581, 279, 469] | [531, 257, 489] | 2.73e-12 | 11 | 11 | 1.77e-12 / 5.3e-13 | 6.89e-27 | 1.78e-15 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [376, 285, 279] | [312, 235, 290] | 3.83e-13 | 16 | 16 | 4.12e-15 / 3.21e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [644, 335, 515] | [580, 308, 526] | 2.89e-12 | 24 | 24 | 1.95e-12 / 5.7e-13 | 1.48e-27 | 1.78e-15 | n/a |

### `r04-frameshare-004` (spinnet-bulk, family frameshare, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "every hop run of the segment is built exactly as frameshare 003 builds it (continued H3 hop circuits; each hop's closing vertex cone carried across the hops that do not touch the vertex and fused with the next hop's opening cone there; merges never cross the diag), the diag is the continued H3 term; then, in lock-step on the list at the case angles and at two fixed reference angle sets of the same skeleton, (i) consecutive one-qubit Z-diagonal gates on one wire (p, rz, s, sdg, z with nothing else on that wire in between) become one p, dropped when its angle is 0 mod 2 pi at all three sets, (ii) cx(a,b) . p(phi)_b . cx(a,b) with nothing else on b and only Z-diagonal gates on a in between becomes rzz(phi) at the second cx (the diag: 20 -> 14 at 2x3, 32 -> 24 at 2x4), and (iii) the list is re-ordered by list scheduling on its commutation DAG (two gates keep their order iff they share a wire on which their actions are not both Z-diagonal or both X-diagonal), two-qubit gates chosen by ASAP level and longest remaining two-qubit chain, one-qubit gates re-inserted at their original list time as far as the DAG allows, the order of least two-qubit depth kept (2x3 hop run (269, 181, 465) -> (269, 167, 439), HD layer 294 -> 283, two-layer HD 588 -> 566; 2x4 hop run (442, 292, 757) -> (442, 258, 708), HD layer 489 -> 466, two-layer HD 978 -> 932)."; segments ['group:hops', 'layer:HD', 'layer2:HD']
- (b) WHY (proposer's words): "the 003 list equals the product of the H3 terms on the valid states (003's argument, with the diag appended unchanged), and each later step is an operator identity on all inputs up to a global phase: adjacent Z-diagonal one-qubit gates multiply to one phase gate, cx.p(phi).cx = e^{i phi (a xor b)} = e^{i phi/2} rzz(phi) commutes with the Z-diagonal gates on a it crosses, and swapping two gates whose actions on every shared wire are diagonal in the same (Z or X) basis leaves the product unchanged."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `commute_proj_of_block`: Compress2x4.commute_proj_of_block (`lean/Compress2x4/Glue.lean`): theorem commute_proj_of_block (M : Matrix ι ι ℂ) (C : Set ι) [DecidablePred (· ∈ C)] (hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0) : Commute M (projOn C); stays numerical: ['(hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0)']
  - rule `comm_on_invariant`: CompressVqe.comm_on_invariant (`lean/CompressVqe/Seed.lean`): `comm_on_invariant`: circuits C1, C2 that equal commuting operators A1, A2 on a set V that both A1 and A2 map into itself commute on V.; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = A1 *ᵥ v)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = A2 *ᵥ v)', '(hA1 : ∀ v ∈ V, A1 *ᵥ v ∈ V)', '(hA2 : ∀ v ∈ V, A2 *ᵥ v ∈ V)', '(hcomm : A1 * A2 = A2 * A1)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `exact_on_span`: CompressVqe.exact_on_span (`lean/CompressVqe/Seed.lean`): `exact_on_span`: a circuit that equals e^{i phi} U (one common phase) on every reference state equals it on every superposition of the references.; stays numerical: ['(h : ∀ r ∈ s, C *ᵥ v r = Complex.exp (φ * Complex.I) • (U *ᵥ v r))']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `diag_comm_xt`: Compress2x4.diag_comm_xt (`lean/Compress2x4/Pair.lean`): A phase table that ignores bit t commutes with X_t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `xt_comm_zd`: Compress2x4.xt_comm_zd (`lean/Compress2x4/Ucr.lean`): theorem xt_comm_zd (t i : Fin n) (h : i ≠ t) : xt t * zd i = zd i * xt t; stays numerical: ['(h : i ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [269, 181, 465] | [269, 167, 439] | 5e-13 | 4 | 4412 | 2.33e-14 / 4.66e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [294, 197, 510] | [283, 175, 450] | 5.08e-13 | 4 | 4412 | 1.14e-14 / 4.84e-13 | 0 | 1.78e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [588, 392, 1014] | [566, 345, 895] | 1.31e-12 | 4 | 4412 | 2.55e-13 / 9.63e-13 | 0 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [442, 292, 757] | [442, 258, 708] | 7.97e-13 | 4 | 4016 | 2.62e-14 / 7.53e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [489, 312, 847] | [466, 266, 724] | 8.21e-13 | 4 | 4016 | 2.62e-14 / 7.78e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [978, 618, 1688] | [932, 506, 1443] | 2.86e-12 | 4 | 4016 | 1.04e-12 / 1.55e-12 | 1.76e-27 | 1.78e-15 | n/a |

### `r04-finish-004` (spinnet-bulk, family finish, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case that runs spinnet finish-003 unchanged (known-ancilla sweeps alternating with the support-neutral pp2 / zy-fuse / native2q fusion / diagonal-merge / cx-cancellation steps, s / sdg as p(+-pi/2)) and then re-orders the gate list by a list schedule on its commutation DAG (an edge only between two gates that share a wire on which one acts through {I, Z} and the other through {I, X}, or either acts with another one-qubit operator: rz / p / cz / cp / rzz and a cx control are Z-type, x / rx and a cx target X-type, h / ry / unitary other; per-wire runs of one type give the exact transitive reduction) plus a chain that keeps the relative order of all non-monomial one-qubit gates (h, ry, rx, unitary), choosing among the ready two-qubit gates the lowest start level (ties: longest remaining two-qubit chain), forward and on the reversed list in two priority orders, iterated while the two-qubit depth falls; zero-qubit gphase gates are taken out first and one gphase with their sum is appended, and free gphase(0) pads keep the matched non-monomial gates at their parent list index."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "finish-003's rewrites are exact (operator identities for all angles; known-ancilla edits exact on every valid input because the parent returns every ancilla to |0>), and the schedule only exchanges gates that commute as operators (on every shared wire both generators lie in {I, Z} or both in {I, X}: kron_disjoint_comm, cx_comm_cx, cx_comm_diagonal_of_indep, cx_comm_flip_target, diag_comm_xt, xt_comm_zd, RZZ_comm), so the output is a topological order of the commutation DAG and equals the input for all angles; decisions read gate names and wires only, so the gate list is one list for all angle sets and every parameter is the parent's (or finish-003's signed sum of the parent's)."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `diag_comm_xt`: Compress2x4.diag_comm_xt (`lean/Compress2x4/Pair.lean`): A phase table that ignores bit t commutes with X_t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `xt_comm_zd`: Compress2x4.xt_comm_zd (`lean/Compress2x4/Ucr.lean`): theorem xt_comm_zd (t i : Fin n) (h : i ≠ t) : xt t * zd i = zd i * xt t; stays numerical: ['(h : i ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `xt_mul_xt`: Compress2x4.xt_mul_xt (`lean/Compress2x4/Pair.lean`): theorem xt_mul_xt (t : Fin n) : xt t * xt t = 1; stays numerical: none
  - rule `ht_diag_ht`: Compress2x4.ht_diag_ht (`lean/Compress2x4/Pair.lean`): theorem ht_diag_ht (t : Fin n) (D : Q n → ℂ) (hD : ∀ s, D ((flipE (unitVec t)) s) = D s) : ht t * diagonal D * ht t = diagonal D; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `z_ry_z`: Compress2x4.z_ry_z (`lean/Compress2x4/Conj.lean`): theorem z_ry_z (φ : ℝ) : pz * Ry φ * pz = Ry (-φ); stays numerical: none
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `cx_conj_yt`: Compress2x4.cx_conj_yt (`lean/Compress2x4/Ucr.lean`): W1: one CNOT from control i into the target turns Y_t into Z_i Y_t.; stays numerical: ['(hit : i ≠ t)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `RZZ_mul_RZZ`: Compress2x4.RZZ_mul_RZZ (`lean/Compress2x4/Sanity.lean`): Two ZZ rotations on the same pair merge by adding their angles (rewrite: RZZ a RZZ b = RZZ (a + b)); in particular they commute.; stays numerical: none
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `CZ_mul_CZ`: Compress2x4.CZ_mul_CZ (`lean/Compress2x4/Sanity.lean`): Two adjacent CZ gates on the same pair cancel (template: CZ CZ = I).; stays numerical: none
  - rule `diagonal_mulVec_single`: Compress2x4.diagonal_mulVec_single (`lean/Compress2x4/Sanity.lean`): A diagonal operator acting on a computational-basis vector returns that vector times one phase. This is the fact behind dropping the diagonal term group of the coarse step when it acts first on the reference basis state: its effect is a global phase.; stays numerical: none
  - rule `kron_agree_of_support`: Compress2x4.kron_agree_of_support (`lean/Compress2x4/Glue.lean`): theorem kron_agree_of_support (W U : Matrix σ σ ℂ) (T : Set σ) (hcol : ∀ i, ∀ j ∈ T, W i j = U i j) (v : σ × τ → ℂ) (hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0) : (W ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v = (U ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v; stays numerical: ['(hcol : ∀ i, ∀ j ∈ T, W i j = U i j)', '(hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0)']
  - rule `agree_on_reachable_n`: Compress2x4.agree_on_reachable_n (`lean/Compress2x4/Reach.lean`): theorem agree_on_reachable_n (U V : ℕ → M → M) (S : ℕ → Set M) (hagree : ∀ i, ∀ x ∈ S i, V i x = U i x) (hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1)) : ∀ k, ∀ x ∈ S 0, run V k x = run U k x ∧ run U k x ∈ S k; stays numerical: ['(hagree : ∀ i, ∀ x ∈ S i, V i x = U i x)', '(hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1))']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag` | inside a term | [14, 11, 15] | [14, 10, 15] | 2.58e-14 | 4 | 4412 | 0 / 2.3e-14 | 0 | 8.88e-16 | n/a |
| `2x3:diag|hop0` | layer boundary | [60, 42, 103] | [60, 37, 103] | 1.52e-13 | 4 | 4412 | 7.26e-15 / 1.41e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0` | inside a term | [46, 33, 90] | [46, 32, 90] | 1.14e-13 | 4 | 4412 | 1.12e-14 / 1e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1` | term boundary | [69, 48, 127] | [69, 44, 127] | 1.52e-13 | 4 | 4412 | 7.84e-15 / 1.4e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [269, 167, 439] | [269, 165, 438] | 5.05e-13 | 4 | 4412 | 2.38e-14 / 4.71e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [283, 175, 450] | [281, 173, 445] | 5.11e-13 | 4 | 4412 | 1.36e-14 / 4.85e-13 | 0 | 1.78e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [566, 345, 895] | [562, 341, 884] | 1.23e-12 | 4 | 4412 | 1.75e-13 / 9.75e-13 | 0 | 1.78e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [417, 275, 703] | [416, 264, 688] | 7.78e-13 | 4 | 4412 | 2.45e-14 / 7.38e-13 | 0 | 4.44e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [834, 548, 1406] | [832, 523, 1370] | 1.62e-12 | 4 | 4412 | 8.89e-14 / 1.47e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop2>hop3` | term boundary | [98, 65, 180] | [98, 64, 180] | 2.12e-13 | 4 | 4412 | 7.92e-15 / 1.99e-13 | 0 | 0 | n/a |
| `2x3:hop3` | inside a term | [50, 33, 90] | [50, 32, 90] | 1.06e-13 | 4 | 4412 | 1.59e-15 / 1.01e-13 | 0 | 0 | n/a |
| `2x3:hop3>hop4` | term boundary | [105, 71, 189] | [105, 69, 189] | 2.21e-13 | 4 | 4412 | 6.21e-15 / 2.09e-13 | 0 | 0 | n/a |
| `2x3:hop4` | inside a term | [55, 38, 99] | [55, 37, 99] | 1.18e-13 | 4 | 4412 | 4.45e-15 / 1.11e-13 | 0 | 0 | n/a |
| `2x3:hop5` | inside a term | [36, 25, 57] | [36, 24, 57] | 7.11e-14 | 4 | 4412 | 1.22e-15 / 6.79e-14 | 0 | 0 | n/a |
| `2x3:hop5>hop6` | term boundary | [59, 42, 95] | [59, 40, 95] | 1.18e-13 | 4 | 4412 | 2.93e-15 / 1.14e-13 | 0 | 0 | n/a |
| `2x3:hop6>plaq0` | term boundary | [88, 57, 146] | [88, 55, 146] | 1.56e-13 | 4 | 4412 | 2.33e-15 / 1.49e-13 | 0 | 8.88e-16 | n/a |
| `2x3:plaq0` | inside a term | [65, 42, 107] | [65, 40, 107] | 1.07e-13 | 4 | 4412 | 1.28e-15 / 1.03e-13 | 0 | 0 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [122, 78, 175] | [121, 76, 175] | 1.75e-13 | 4 | 4412 | 1.95e-15 / 1.69e-13 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | [75, 48, 117] | [75, 48, 113] | 1.2e-13 | 4 | 4412 | 1.37e-15 / 1.15e-13 | 0 | 8.88e-16 | n/a |
| `2x4:diag` | inside a term | [24, 16, 22] | [24, 14, 22] | 3.76e-14 | 4 | 4016 | 0 / 3.24e-14 | 0 | 8.88e-16 | n/a |
| `2x4:diag|hop0` | layer boundary | [70, 42, 110] | [70, 37, 110] | 1.79e-13 | 4 | 4016 | 9.34e-15 / 1.66e-13 | 0 | 1.78e-15 | n/a |
| `2x4:hop0` | inside a term | [46, 33, 90] | [46, 32, 90] | 1.09e-13 | 4 | 4016 | 5.75e-15 / 1e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1` | term boundary | [69, 48, 127] | [69, 44, 127] | 1.54e-13 | 4 | 4016 | 9.84e-15 / 1.4e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [442, 258, 708] | [442, 255, 707] | 8.11e-13 | 4 | 4016 | 2.77e-14 / 7.64e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [466, 266, 724] | [464, 263, 717] | 8.23e-13 | 4 | 4016 | 2.36e-14 / 7.83e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [932, 506, 1443] | [928, 500, 1428] | 2.8e-12 | 4 | 4016 | 9.83e-13 / 1.57e-12 | 6.35e-27 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [741, 449, 1255] | [741, 431, 1224] | 4.68e-12 | 4 | 4016 | 2.63e-12 / 1.29e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [1482, 891, 2510] | [1482, 849, 2442] | 3.06e-12 | 4 | 4016 | 3.35e-13 / 2.58e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop2>hop3` | term boundary | [119, 71, 223] | [119, 70, 223] | 2.68e-13 | 4 | 4016 | 1.61e-14 / 2.46e-13 | 0 | 0 | n/a |
| `2x4:hop3>hop4` | term boundary | [126, 77, 232] | [126, 75, 232] | 2.74e-13 | 4 | 4016 | 1.18e-14 / 2.56e-13 | 0 | 0 | n/a |
| `2x4:hop4` | inside a term | [55, 38, 99] | [55, 37, 99] | 1.17e-13 | 4 | 4016 | 3.86e-15 / 1.11e-13 | 0 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | [114, 76, 199] | [114, 74, 199] | 2.38e-13 | 4 | 4016 | 1.15e-14 / 2.21e-13 | 0 | 0 | n/a |
| `2x4:hop5` | inside a term | [59, 38, 100] | [59, 37, 100] | 1.17e-13 | 4 | 4016 | 2.85e-15 / 1.12e-13 | 0 | 0 | n/a |
| `2x4:hop6` | inside a term | [50, 33, 90] | [50, 32, 90] | 1.06e-13 | 4 | 4016 | 2.14e-15 / 1.01e-13 | 0 | 0 | n/a |
| `2x4:hop6>hop7` | term boundary | [105, 71, 188] | [105, 69, 188] | 2.22e-13 | 4 | 4016 | 8.93e-15 / 2.08e-13 | 0 | 0 | n/a |
| `2x4:hop7` | inside a term | [55, 38, 98] | [55, 37, 98] | 1.19e-13 | 4 | 4016 | 6.97e-15 / 1.1e-13 | 0 | 0 | n/a |
| `2x4:hop8` | inside a term | [36, 25, 57] | [36, 24, 57] | 7.08e-14 | 4 | 4016 | 1.5e-15 / 6.79e-14 | 0 | 0 | n/a |
| `2x4:hop8>hop9` | term boundary | [59, 42, 96] | [59, 40, 96] | 1.19e-13 | 4 | 4016 | 2.7e-15 / 1.14e-13 | 0 | 0 | n/a |
| `2x4:hop9>plaq0` | term boundary | [86, 40, 143] | [86, 38, 143] | 1.56e-13 | 4 | 4016 | 2.1e-15 / 1.51e-13 | 0 | 0 | n/a |
| `2x4:plaq0` | inside a term | [63, 40, 103] | [63, 38, 103] | 1.05e-13 | 4 | 4016 | 1.19e-15 / 1.01e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [193, 121, 304] | [193, 114, 300] | 2.98e-13 | 4 | 4016 | 3.09e-15 / 2.88e-13 | 0 | 0 | n/a |
| `2x4:plaq1` | inside a term | [133, 90, 229] | [133, 88, 225] | 2.24e-13 | 4 | 4016 | 2.43e-15 / 2.17e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [191, 123, 303] | [191, 121, 297] | 2.99e-13 | 4 | 4016 | 3.22e-15 / 2.91e-13 | 0 | 0 | n/a |
| `2x4:plaq2>diag` | term boundary | [85, 50, 128] | [85, 48, 120] | 1.31e-13 | 4 | 4016 | 1.63e-15 / 1.24e-13 | 0 | 4.44e-16 | n/a |

### `r04-termresynth-004` (spinnet-bulk, family termresynth, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "the diag term is no longer emitted as its own CX ladder: every wire of the segment circuit is tracked as an affine function of path variables (inputs, ancilla zeros, one fresh variable per non-diagonal one-qubit gate), and each Walsh term of the diag's phase polynomial (a 4-body site term first re-expressed through the don't-care patterns of the valid codes on its wires when that is cheaper) is placed as one rz wherever some wire holds its parity, else as one rzz wherever two wires do, else as cx.rzz.cx on three wires, else as the original ladder at the diag's slot; plaquette runs are termresynth 003's pivot frames with junctions, the full hop run is frameshare 003's carried hop run (code copied, names prefixed _fs_), every other term is the continued H3 circuit, and 003's cx.diag.cx -> rzz fusion runs last (2x3 HPD layer 417 -> 396, HD layer 294 -> 274, two layers 834 -> 792 and 588 -> 548; 2x4 HPD 741 -> 702, HD 489 -> 452, two layers 1482 -> 1404 and 978 -> 904)."; segments ['term:diag', 'pair:*', 'layer:HPD', 'layer:HD', 'layer2:HPD', 'layer2:HD']
- (b) WHY (proposer's words): "in the path sum of the circuit each wire carries on every path the value of its tracked affine function (CX and X update it, diagonal gates keep it, any other gate starts a new variable), so a phase e^{i lambda f} applied where one wire, or the XOR of two or three wires, holds f multiplies every path by the same factor as at the diag's slot and moving it there is an operator identity on all inputs; the circuit before the slot is exact on the valid states (termresynth 003, frameshare 003, H3), so the state at the slot lies in the span of valid codes with clean ancillas, where every re-expressed term equals the original parity up to a constant (a global phase), and the segment equals the ansatz product on every valid state of both sectors up to one global phase (compose_exact_on_invariant)."
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_agree_on_invariant`: Compress2x4.exp_agree_on_invariant (`lean/Compress2x4/Exp.lean`): Projector form: if P is idempotent, A and B agree on the range of P, and B maps the range of P into itself, then exp A and exp B agree on the range of P.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `cx_comm_lincomb_flip_target`: Compress2x4.cx_comm_lincomb_flip_target (`lean/Compress2x4/Peephole.lean`): Any linear combination a 1 + b X_t (in particular Rx(theta) on the target) commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `commute_proj_of_block`: Compress2x4.commute_proj_of_block (`lean/Compress2x4/Glue.lean`): theorem commute_proj_of_block (M : Matrix ι ι ℂ) (C : Set ι) [DecidablePred (· ∈ C)] (hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0) : Commute M (projOn C); stays numerical: ['(hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0)']
  - rule `comm_on_invariant`: CompressVqe.comm_on_invariant (`lean/CompressVqe/Seed.lean`): `comm_on_invariant`: circuits C1, C2 that equal commuting operators A1, A2 on a set V that both A1 and A2 map into itself commute on V.; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = A1 *ᵥ v)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = A2 *ᵥ v)', '(hA1 : ∀ v ∈ V, A1 *ᵥ v ∈ V)', '(hA2 : ∀ v ∈ V, A2 *ᵥ v ∈ V)', '(hcomm : A1 * A2 = A2 * A1)']
  - rule `exact_on_span`: CompressVqe.exact_on_span (`lean/CompressVqe/Seed.lean`): `exact_on_span`: a circuit that equals e^{i phi} U (one common phase) on every reference state equals it on every superposition of the references.; stays numerical: ['(h : ∀ r ∈ s, C *ᵥ v r = Complex.exp (φ * Complex.I) • (U *ᵥ v r))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag` | inside a term | [14, 10, 15] | [14, 8, 13] | 3.36e-14 | 4 | 4412 | 0 / 1.99e-14 | 0 | 8.88e-16 | n/a |
| `2x3:diag|hop0` | layer boundary | [60, 37, 103] | [59, 39, 104] | 1.41e-13 | 4 | 4412 | 7.58e-15 / 1.16e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [281, 173, 445] | [274, 183, 485] | 5.44e-13 | 4 | 4412 | 1.15e-14 / 5.19e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [562, 341, 884] | [548, 365, 970] | 1.11e-12 | 4 | 4412 | 3.54e-14 / 1.04e-12 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [416, 264, 688] | [396, 258, 660] | 7.26e-13 | 4 | 4412 | 2.2e-14 / 6.86e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [832, 523, 1370] | [792, 516, 1320] | 1.51e-12 | 4 | 4412 | 8e-14 / 1.37e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop6>diag` | term boundary | [36, 26, 53] | [36, 24, 53] | 7.07e-14 | 4 | 4412 | 6.78e-16 / 6.06e-14 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | [75, 48, 113] | [71, 43, 111] | 1.22e-13 | 4 | 4412 | 1.39e-15 / 1.13e-13 | 0 | 8.88e-16 | n/a |
| `2x4:diag` | inside a term | [24, 14, 22] | [24, 12, 18] | 4.03e-14 | 4 | 4016 | 0 / 2.72e-14 | 0 | 8.88e-16 | n/a |
| `2x4:diag|hop0` | layer boundary | [70, 37, 110] | [69, 41, 109] | 1.44e-13 | 4 | 4016 | 5.88e-15 / 1.23e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [464, 263, 717] | [452, 298, 784] | 8.82e-13 | 4 | 4016 | 2.27e-14 / 8.4e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [928, 500, 1428] | [904, 595, 1568] | 2.44e-12 | 4 | 4016 | 6.08e-13 / 1.68e-12 | 0 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [741, 431, 1224] | [702, 427, 1164] | 4.8e-12 | 4 | 4016 | 2.83e-12 / 1.19e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [1482, 849, 2442] | [1404, 853, 2328] | 3.01e-12 | 4 | 4016 | 4.56e-13 / 2.38e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop9>diag` | term boundary | [46, 26, 61] | [46, 24, 59] | 8.11e-14 | 4 | 4016 | 8.63e-16 / 6.79e-14 | 0 | 8.88e-16 | n/a |
| `2x4:plaq2>diag` | term boundary | [85, 48, 120] | [81, 46, 116] | 1.38e-13 | 4 | 4016 | 1.36e-15 / 1.2e-13 | 0 | 0 | n/a |

### `r04-startreach-004` (spinnet-start, family startreach, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a segment on the best circuit of each start case (ctx.parent_ir(), zero-qubit gphase gates dropped) that applies, to a fixed point, only exact identities chosen from gate names and wires: same-kind two-qubit gates across commuting gates (per-wire roles Z / X / Y / O, a two-qubit Pauli rotation having the role of its letter on each wire) cancel (cx, cz) or merge (rzz, cp, Pauli rotations); a pair cx(c,t) M cx(c,t) whose gates on c and t either commute with the CX (Z-role on c, X-role on t) or are Pauli rotations / x on {c, t} (p, rz, rx, ry, rzz, cp, cz, earlier folded rotations) is replaced by M with each such rotation conjugated by the CX (a Pauli rotation again, sign tracked), when that lowers the two-qubit count; weight-two rotations are emitted as one rzz between constant basis changes (h, or a constant rx(+-pi/2) unitary); one-qubit Z-role runs merge into one p / rz across Z-role gates, X-role runs into one rx / x across X-role gates, h h and h Z h within 6 list positions cancel / become rx, adjacent constant gates become one constant (dropped if a multiple of 1, a p if diagonal); then a commutation-respecting list scheduler (diagfold-004's) re-orders for two-qubit depth; the case keeps the parent when its key does not fall."; segments ['start', 'start+layer:*']
- (b) WHY (proposer's words): "every step is an operator identity for all parameter values (CX conjugation maps Pauli rotations to Pauli rotations: cx_conj_zd_target, cx_conj_yt, exp_conj_cx_yt, cx_conj_xt_target, ht_diag_ht, zz_on_parity_wire, rzz_as_cx_rz_cx; gates with equal per-wire algebras commute: cx_comm_cx, cx_comm_diagonal_of_indep, cx_comm_flip_target, RZZ_comm, kron_disjoint_comm; pairs cancel or add: cx_involutive, CZ_mul_CZ, RZZ_mul_RZZ, ht_mul_ht, xt_mul_xt), new parameters are signed sums of the parent's affine parameters and the only dropped factors are global phases, so the state equals the parent's (exact by r03-startreach-003's argument) up to one global phase at every angle set, on one gate list."
  - rule `cx_conj_zd_target`: Compress2x4.cx_conj_zd_target (`lean/Compress2x4/Ucr.lean`): theorem cx_conj_zd_target (i t : Fin n) (hit : i ≠ t) : perm (cxE i t hit) * zd t * perm (cxE i t hit).symm = zd i * zd t; stays numerical: ['(hit : i ≠ t)']
  - rule `cx_conj_yt`: Compress2x4.cx_conj_yt (`lean/Compress2x4/Ucr.lean`): W1: one CNOT from control i into the target turns Y_t into Z_i Y_t.; stays numerical: ['(hit : i ≠ t)']
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `cx_conj_xt_target`: Compress2x4.cx_conj_xt_target (`lean/Compress2x4/Ucr.lean`): theorem cx_conj_xt_target (i t : Fin n) (hit : i ≠ t) : perm (cxE i t hit) * xt t * perm (cxE i t hit).symm = xt t; stays numerical: ['(hit : i ≠ t)']
  - rule `ht_diag_ht`: Compress2x4.ht_diag_ht (`lean/Compress2x4/Pair.lean`): theorem ht_diag_ht (t : Fin n) (D : Q n → ℂ) (hD : ∀ s, D ((flipE (unitVec t)) s) = D s) : ht t * diagonal D * ht t = diagonal D; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `ht_mul_ht`: Compress2x4.ht_mul_ht (`lean/Compress2x4/Pair.lean`): theorem ht_mul_ht (t : Fin n) : ht t * ht t = 1; stays numerical: none
  - rule `xt_mul_xt`: Compress2x4.xt_mul_xt (`lean/Compress2x4/Pair.lean`): theorem xt_mul_xt (t : Fin n) : xt t * xt t = 1; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_lincomb_flip_target`: Compress2x4.cx_comm_lincomb_flip_target (`lean/Compress2x4/Peephole.lean`): Any linear combination a 1 + b X_t (in particular Rx(theta) on the target) commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `RZZ_mul_RZZ`: Compress2x4.RZZ_mul_RZZ (`lean/Compress2x4/Sanity.lean`): Two ZZ rotations on the same pair merge by adding their angles (rewrite: RZZ a RZZ b = RZZ (a + b)); in particular they commute.; stays numerical: none
  - rule `CZ_mul_CZ`: Compress2x4.CZ_mul_CZ (`lean/Compress2x4/Sanity.lean`): Two adjacent CZ gates on the same pair cancel (template: CZ CZ = I).; stays numerical: none
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `zd_mul_zd`: Compress2x4.zd_mul_zd (`lean/Compress2x4/Pair.lean`): theorem zd_mul_zd (t : Fin n) : zd t * zd t = 1; stays numerical: none
  - rule `exp_comm_indep_angles`: CompressVqe.exp_comm_indep_angles (`lean/CompressVqe/Seed.lean`): `exp_comm_indep_angles`: if A B = B A, then e^{aA} e^{bB} = e^{bB} e^{aA} for all a, b (independent angles): commuting terms may be reordered whatever their angles.; stays numerical: ['(h : A * B = B * A)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [162, 119, 270] | [149, 103, 224] | 2.84e-13 | 4 | 4 | 2.24e-14 / 2.48e-13 | 0 | 1.78e-15 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [277, 198, 424] | [264, 174, 380] | 4.23e-13 | 4 | 4 | 4.23e-15 / 4.05e-13 | 0 | 1.78e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [175, 122, 376] | [169, 106, 308] | 3.64e-13 | 8 | 8 | 8.27e-15 / 3.36e-13 | 0 | 4e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [291, 201, 535] | [285, 177, 470] | 5.34e-13 | 8 | 8 | 8.79e-15 / 4.97e-13 | 0 | 1.33e-15 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [252, 170, 390] | [232, 144, 341] | 4.19e-13 | 4 | 4 | 2.08e-14 / 3.8e-13 | 0 | 1.78e-15 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [469, 286, 709] | [449, 227, 659] | 6.97e-12 | 11 | 11 | 4.53e-12 / 6.95e-13 | 0 | 1.78e-15 | n/a |
| `2x4:B1:start` | start | [5, 5, 12] | [5, 4, 12] | 9.9e-15 | 16 | 16 | 1.7e-16 / 9.41e-15 | 0 | 0 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [290, 191, 599] | [277, 165, 461] | 5.52e-13 | 16 | 16 | 8.58e-15 / 5.12e-13 | 0 | 1.78e-15 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [507, 304, 918] | [494, 246, 780] | 5.96e-12 | 24 | 24 | 3.92e-12 / 8.27e-13 | 0 | 3.55e-15 | n/a |

## 3. Rejected candidates

None.

Build time of the candidates (worker-seconds in all; longest single build job):
- `r04-diagfold-004`: 1.18e+04 worker-s, longest job 127 s
- `r04-finish-004`: 1.14e+04 worker-s, longest job 124 s
- `r04-flagflow-004`: 1.18e+04 worker-s, longest job 114 s
- `r04-frameshare-004`: 1.24e+04 worker-s, longest job 123 s
- `r04-termresynth-004`: 1.24e+04 worker-s, longest job 126 s
- `r04-startreach-004`: 1.58e+04 worker-s, longest job 151 s
- `r04-frameshare-004`: 1.18e+03 worker-s, longest job 0.9 s
- `r04-finish-004`: 6.43e+03 worker-s, longest job 48.1 s
- `r04-termresynth-004`: 4.47e+03 worker-s, longest job 46.2 s
- `r04-startreach-004`: 9.6e+04 worker-s, longest job 856 s

## 4. Loop state

- dupflux-bulk: verdict n/a; runs used 20; live families ['seed', 'diagfold', 'finish', 'frameshare', 'termresynth']; retired ['flagflow']
- dupflux-start: verdict n/a; runs used 4; live families ['seed', 'startreach']; retired []
- spinnet-bulk: verdict n/a; runs used 14; live families ['seed', 'frameshare', 'termresynth', 'finish']; retired ['native2q']
- spinnet-start: verdict n/a; runs used 4; live families ['seed', 'startreach']; retired []


# Level after round 5

Source: `compress_h/levels/assembly-r05.json`; rules from `compress_h/lean_rules.json` (build log sha256 `e71158a899fdcbdc2f639018839f767b42e69d828bd004f56eb7c84ddc3b052f`).  Every number below is read from `compress_h/levels/round-05.json`.

## 1. Level table

| encoding | unit | key before | key after | -ln P0 after (H2-2 / Helios-1) | pieces | X1 | valid |
|---|---|---|---|---|---|---|---|
| dupflux | U1 2x3 HD | [629, 484, 601] | [621, 475, 594] | 0.8182 / 1.3480 | 1 | 6.57e-13 | True |
| dupflux | U1 2x3 HPD | [766, 536, 746] | [760, 528, 737] | 1.0064 / 1.6557 | 1 | 8.14e-13 | True |
| dupflux | U1 2x4 HD | [1003, 732, 1014] | [996, 720, 1003] | 1.3157 / 2.1649 | 1 | 6.65e-12 | True |
| dupflux | U1 2x4 HPD | [1265, 828, 1294] | [1257, 817, 1279] | 1.6615 / 2.7255 | 1 | 1.71e-11 | True |
| dupflux | U2 2x3 HD | [1257, 840, 1201] | [1235, 915, 1190] | 1.6282 / 2.6791 | 3 | 1.69e-12 | True |
| dupflux | U2 2x3 HPD | [1510, 1070, 1455] | [1495, 1042, 1440] | 1.9755 / 3.2484 | 1 | 1.76e-12 | True |
| dupflux | U2 2x4 HD | [2006, 1168, 2025] | [1990, 1148, 2005] | 2.6352 / 4.3334 | 2 | 1.67e-11 | True |
| dupflux | U2 2x4 HPD | [2476, 1637, 2517] | [2460, 1610, 2489] | 3.2565 / 5.3491 | 1 | 2.34e-11 | True |
| dupflux | U3 2x3 B0 HD L=1 | [152, 99, 176] | [103, 64, 170] | 0.1245 / 0.2105 | 1 | 2.49e-13 | True |
| dupflux | U3 2x3 B0 HPD L=1 | [286, 148, 300] | [234, 109, 294] | 0.2973 / 0.4943 | 1 | 3.63e-13 | True |
| dupflux | U3 2x3 B1 HD L=1 | [168, 121, 194] | [114, 75, 178] | 0.1398 / 0.2343 | 1 | 2.52e-13 | True |
| dupflux | U3 2x3 B1 HPD L=1 | [302, 170, 320] | [245, 119, 302] | 0.3101 / 0.5156 | 1 | 4.18e-13 | True |
| dupflux | U3 2x4 B0 HD L=1 | [249, 165, 252] | [155, 93, 247] | 0.1883 / 0.3208 | 1 | 3.75e-13 | True |
| dupflux | U3 2x4 B0 HPD L=1 | [508, 225, 503] | [408, 154, 498] | 0.5210 / 0.8689 | 1 | 6.36e-12 | True |
| dupflux | U3 2x4 B1 HD L=1 | [302, 221, 288] | [175, 111, 260] | 0.2151 / 0.3592 | 1 | 4.82e-13 | True |
| dupflux | U3 2x4 B1 HPD L=1 | [561, 283, 537] | [426, 170, 509] | 0.5445 / 0.9041 | 1 | 6.46e-12 | True |
| dupflux | U4 2x3 B0 HD L=2 | [780, 551, 776] | [721, 507, 762] | 0.9414 / 1.5572 | 2 | 8.94e-13 | True |
| dupflux | U4 2x3 B0 HD L=3 | [1407, 906, 1376] | [1337, 956, 1357] | 1.7515 / 2.8884 | 4 | 1.57e-12 | True |
| dupflux | U4 2x3 B0 HPD L=2 | [1049, 682, 1044] | [989, 632, 1028] | 1.2939 / 2.1315 | 2 | 1.15e-12 | True |
| dupflux | U4 2x3 B0 HPD L=3 | [1793, 1220, 1751] | [1726, 1150, 1731] | 2.2684 / 3.7385 | 2 | 3.57e-12 | True |
| dupflux | U4 2x3 B1 HD L=2 | [796, 573, 794] | [732, 518, 770] | 0.9551 / 1.5795 | 2 | 8.99e-13 | True |
| dupflux | U4 2x3 B1 HD L=3 | [1423, 928, 1394] | [1348, 863, 1383] | 1.7680 / 2.9133 | 2 | 1.57e-12 | True |
| dupflux | U4 2x3 B1 HPD L=2 | [1065, 704, 1064] | [1001, 646, 1037] | 1.3118 / 2.1669 | 2 | 1.19e-12 | True |
| dupflux | U4 2x3 B1 HPD L=3 | [1809, 1242, 1771] | [1734, 1160, 1739] | 2.2800 / 3.7587 | 2 | 1.93e-12 | True |
| dupflux | U4 2x4 B0 HD L=2 | [1248, 872, 1264] | [1150, 783, 1247] | 1.5036 / 2.4854 | 2 | 7.19e-12 | True |
| dupflux | U4 2x4 B0 HD L=3 | [2251, 1308, 2275] | [2143, 1211, 2250] | 2.8204 / 4.6513 | 3 | 2.69e-12 | True |
| dupflux | U4 2x4 B0 HPD L=2 | [1772, 1035, 1793] | [1663, 966, 1778] | 2.1780 / 3.5900 | 2 | 2.29e-11 | True |
| dupflux | U4 2x4 B0 HPD L=3 | [2983, 1845, 3015] | [2863, 1760, 2986] | 3.7710 / 6.2117 | 2 | 3.37e-12 | True |
| dupflux | U4 2x4 B1 HD L=2 | [1302, 909, 1297] | [1170, 774, 1260] | 1.5328 / 2.5261 | 2 | 1.76e-12 | True |
| dupflux | U4 2x4 B1 HD L=3 | [2305, 1345, 2308] | [2162, 1206, 2260] | 2.8434 / 4.6861 | 3 | 3.57e-12 | True |
| dupflux | U4 2x4 B1 HPD L=2 | [1824, 1093, 1826] | [1683, 972, 1791] | 2.2081 / 3.6443 | 2 | 9.48e-12 | True |
| dupflux | U4 2x4 B1 HPD L=3 | [3034, 1903, 3048] | [2885, 1764, 2996] | 3.8016 / 6.2666 | 2 | 3.79e-12 | True |
| spinnet | U1 2x3 HD | [274, 174, 475] | [274, 174, 439] | 0.3661 / 0.6170 | 1 | 4.95e-13 | True |
| spinnet | U1 2x3 HPD | [395, 245, 650] | [393, 245, 624] | 0.5170 / 0.8475 | 1 | 6.87e-13 | True |
| spinnet | U1 2x4 HD | [452, 278, 767] | [452, 278, 705] | 0.6015 / 1.0063 | 1 | 7.99e-13 | True |
| spinnet | U1 2x4 HPD | [702, 401, 1141] | [699, 403, 1096] | 0.9245 / 1.5455 | 1 | 4.75e-12 | True |
| spinnet | U2 2x3 HD | [548, 346, 950] | [548, 346, 865] | 0.7363 / 1.2379 | 1 | 9.97e-13 | True |
| spinnet | U2 2x3 HPD | [790, 489, 1300] | [786, 489, 1235] | 1.0334 / 1.7027 | 1 | 1.4e-12 | True |
| spinnet | U2 2x4 HD | [904, 512, 1534] | [904, 512, 1393] | 1.2095 / 2.0188 | 1 | 2.22e-12 | True |
| spinnet | U2 2x4 HPD | [1404, 798, 2282] | [1398, 802, 2175] | 1.8479 / 3.0901 | 1 | 2.97e-12 | True |
| spinnet | U3 2x3 B0 HD L=1 | [148, 103, 219] | [148, 103, 215] | 0.1906 / 0.3165 | 1 | 2.76e-13 | True |
| spinnet | U3 2x3 B0 HPD L=1 | [263, 174, 375] | [263, 174, 373] | 0.3417 / 0.5751 | 1 | 4.17e-13 | True |
| spinnet | U3 2x3 B1 HD L=1 | [167, 106, 304] | [166, 106, 299] | 0.2174 / 0.3550 | 1 | 3.54e-13 | True |
| spinnet | U3 2x3 B1 HPD L=1 | [283, 177, 466] | [282, 177, 460] | 0.3735 / 0.6287 | 1 | 5.23e-13 | True |
| spinnet | U3 2x4 B0 HD L=1 | [229, 144, 332] | [226, 143, 326] | 0.2928 / 0.4969 | 1 | 4.03e-13 | True |
| spinnet | U3 2x4 B0 HPD L=1 | [446, 227, 650] | [444, 227, 646] | 0.5816 / 0.9783 | 1 | 9.25e-12 | True |
| spinnet | U3 2x4 B1 HD L=1 | [274, 165, 452] | [270, 163, 446] | 0.3529 / 0.5840 | 1 | 5.34e-13 | True |
| spinnet | U3 2x4 B1 HPD L=1 | [490, 246, 772] | [488, 246, 766] | 0.6386 / 1.0671 | 1 | 6.74e-12 | True |
| spinnet | U4 2x3 B0 HD L=2 | [422, 275, 690] | [421, 275, 643] | 0.5609 / 0.9471 | 2 | 7.33e-13 | True |
| spinnet | U4 2x3 B0 HD L=3 | [696, 447, 1165] | [695, 447, 1069] | 0.9299 / 1.5669 | 2 | 1.23e-12 | True |
| spinnet | U4 2x3 B0 HPD L=2 | [658, 418, 1024] | [656, 418, 988] | 0.8570 / 1.4110 | 2 | 1.08e-12 | True |
| spinnet | U4 2x3 B0 HPD L=3 | [1053, 662, 1674] | [1049, 661, 1599] | 1.3724 / 2.2652 | 2 | 2.46e-12 | True |
| spinnet | U4 2x3 B1 HD L=2 | [441, 278, 774] | [440, 278, 725] | 0.5893 / 0.9880 | 2 | 8.19e-13 | True |
| spinnet | U4 2x3 B1 HD L=3 | [715, 450, 1249] | [714, 450, 1151] | 0.9601 / 1.6162 | 2 | 1.31e-12 | True |
| spinnet | U4 2x3 B1 HPD L=2 | [678, 421, 1114] | [675, 421, 1075] | 0.8874 / 1.4647 | 2 | 1.18e-12 | True |
| spinnet | U4 2x3 B1 HPD L=3 | [1073, 665, 1764] | [1068, 664, 1686] | 1.4056 / 2.3133 | 2 | 1.82e-12 | True |
| spinnet | U4 2x4 B0 HD L=2 | [681, 387, 1095] | [678, 387, 1016] | 0.8933 / 1.4963 | 2 | 2.12e-12 | True |
| spinnet | U4 2x4 B0 HD L=3 | [1133, 621, 1862] | [1130, 621, 1704] | 1.5040 / 2.5210 | 2 | 1.93e-12 | True |
| spinnet | U4 2x4 B0 HPD L=2 | [1148, 627, 1790] | [1143, 626, 1730] | 1.5040 / 2.5218 | 2 | 1.13e-11 | True |
| spinnet | U4 2x4 B0 HPD L=3 | [1850, 1021, 2931] | [1842, 1025, 2809] | 2.4276 / 4.0666 | 2 | 3.07e-12 | True |
| spinnet | U4 2x4 B1 HD L=2 | [726, 406, 1214] | [722, 403, 1136] | 0.9609 / 1.6088 | 2 | 1.3e-12 | True |
| spinnet | U4 2x4 B1 HD L=3 | [1178, 642, 1981] | [1174, 637, 1824] | 1.5607 / 2.6135 | 2 | 2.21e-12 | True |
| spinnet | U4 2x4 B1 HPD L=2 | [1192, 646, 1911] | [1187, 644, 1850] | 1.5634 / 2.6129 | 2 | 9.57e-12 | True |
| spinnet | U4 2x4 B1 HPD L=3 | [1894, 1040, 3052] | [1886, 1043, 2929] | 2.4879 / 4.1698 | 2 | 3.64e-12 | True |

Proven lower bounds (plan section 1): start circuit of the B=1 start only; layers have only trivial bounds.

| cell | B=1 start bound (two-qubit gates) | best B=1 start key | proof |
|---|---|---|---|
| dupflux 2x3 | [2] | [3, 3, 8] | argument on paper, not Lean (product_over_components) |
| spinnet 2x3 | [2] | [3, 3, 8] | argument on paper, not Lean (product_over_components) |
| dupflux 2x4 | [3] | [5, 5, 12] | argument on paper, not Lean (product_over_components) |
| spinnet 2x4 | [3] | [5, 4, 12] | argument on paper, not Lean (product_over_components) |

## 2. Adopted candidates

### `r05-diagfold-005` (dupflux-bulk, family diagfold, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case that changes only one-qubit gates: (1) inside each wire's commuting frame (a maximal stretch of gates that all act on the wire as Z-type -- cx control, cz, cp, rzz, p, rz, s, sdg, diagonal unitary --, X-type -- cx target, x, rx, X-type unitary -- or Y-type -- ry, Y-type unitary, each recognised up to a global phase) all one-qubit members are multiplied into one rotation about the frame's axis, and (2) every maximal run of consecutive one-qubit gates on one wire is rewritten as its constant part times its rotations pulled through the constants (h p(t) h -> rx(t), x ry(t) x -> ry(-t), identity unitaries dropped), adjacent same-axis rotations merged, when every pulled-through axis is a coordinate axis and the run gets shorter; every removed gate leaves a gphase(0) in its list slot and the phases go to one closing gphase, so no other gate changes its list index."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "one-qubit gates in one frame of a wire commute with every gate of that frame (kron_disjoint_comm on other wires, the frame's common axis on the wire), so their product is one rotation about that axis with the affine sum of their angles; a rotation conjugated by a constant unitary is the rotation about the conjugated axis (exp_conj_frame, ht_xt_ht / exp_xt_diag, z_ry_z, xt_zd_anticomm), so a run equals constant times rotations whose angles are signed copies of the input angles; all choices read gate names, wires and the constant unitaries only (one skeleton), and each rewritten run or frame is checked against the product of the gates it replaces before emission."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `ht_xt_ht`: Compress2x4.ht_xt_ht (`lean/Compress2x4/Pair.lean`): theorem ht_xt_ht (t : Fin n) : ht t * xt t * ht t = zd t; stays numerical: none
  - rule `ht_mul_ht`: Compress2x4.ht_mul_ht (`lean/Compress2x4/Pair.lean`): theorem ht_mul_ht (t : Fin n) : ht t * ht t = 1; stays numerical: none
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `z_ry_z`: Compress2x4.z_ry_z (`lean/Compress2x4/Conj.lean`): theorem z_ry_z (φ : ℝ) : pz * Ry φ * pz = Ry (-φ); stays numerical: none
  - rule `xt_zd_anticomm`: Compress2x4.xt_zd_anticomm (`lean/Compress2x4/Pair.lean`): X_t Z_t X_t = - Z_t, written as an anticommutation.; stays numerical: none
  - rule `xt_mul_xt`: Compress2x4.xt_mul_xt (`lean/Compress2x4/Pair.lean`): theorem xt_mul_xt (t : Fin n) : xt t * xt t = 1; stays numerical: none
  - rule `zd_mul_zd`: Compress2x4.zd_mul_zd (`lean/Compress2x4/Pair.lean`): theorem zd_mul_zd (t : Fin n) : zd t * zd t = 1; stays numerical: none
  - rule `cx_comm_lincomb_flip_target`: Compress2x4.cx_comm_lincomb_flip_target (`lean/Compress2x4/Peephole.lean`): Any linear combination a 1 + b X_t (in particular Rx(theta) on the target) commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag|hop0` | layer boundary | [127, 103, 138] | [127, 103, 136] | 1.74e-13 | 4 | 4412 | 3.39e-15 / 1.51e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0` | inside a term | [117, 99, 123] | [117, 99, 121] | 1.35e-13 | 4 | 4412 | 2.72e-15 / 1.29e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1` | term boundary | [170, 132, 161] | [170, 132, 156] | 1.76e-13 | 4 | 4412 | 2.51e-15 / 1.69e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [624, 479, 590] | [624, 479, 576] | 6.44e-13 | 4 | 4412 | 1.64e-14 / 6.16e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [629, 484, 601] | [629, 484, 590] | 6.6e-13 | 4 | 4412 | 1.2e-14 / 6.33e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1266, 847, 1217] | [1266, 847, 1196] | 1.49e-12 | 4 | 4412 | 1.95e-13 / 1.27e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [774, 543, 746] | [774, 543, 732] | 8.17e-13 | 4 | 4412 | 1.74e-14 / 7.73e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1527, 1092, 1540] | [1527, 1092, 1435] | 1.78e-12 | 4 | 4412 | 1.45e-13 / 1.59e-12 | 0 | 5.33e-15 | n/a |
| `2x3:hop1` | inside a term | [47, 36, 32] | [47, 36, 30] | 3.66e-14 | 4 | 4412 | 2.92e-16 / 3.49e-14 | 0 | 0 | n/a |
| `2x3:hop1>hop2` | term boundary | [144, 110, 107] | [144, 110, 104] | 1.21e-13 | 4 | 4412 | 2.04e-15 / 1.14e-13 | 0 | 0 | n/a |
| `2x3:hop2` | inside a term | [97, 82, 75] | [97, 82, 74] | 8.53e-14 | 4 | 4412 | 1.5e-15 / 8e-14 | 0 | 0 | n/a |
| `2x3:hop2>hop3` | term boundary | [213, 162, 177] | [213, 162, 175] | 2.07e-13 | 4 | 4412 | 1.02e-14 / 1.93e-13 | 0 | 0 | n/a |
| `2x3:hop3` | inside a term | [120, 103, 99] | [120, 103, 98] | 1.21e-13 | 4 | 4412 | 8.5e-15 / 1.1e-13 | 0 | 0 | n/a |
| `2x3:hop3>hop4` | term boundary | [231, 185, 229] | [231, 185, 226] | 2.58e-13 | 4 | 4412 | 1.01e-14 / 2.43e-13 | 0 | 0 | n/a |
| `2x3:hop4` | inside a term | [114, 91, 132] | [114, 91, 131] | 1.39e-13 | 4 | 4412 | 1.43e-15 / 1.36e-13 | 0 | 0 | n/a |
| `2x3:hop4>hop5` | term boundary | [218, 169, 251] | [218, 169, 248] | 2.63e-13 | 4 | 4412 | 3.11e-15 / 2.55e-13 | 0 | 0 | n/a |
| `2x3:hop5` | inside a term | [104, 81, 120] | [104, 81, 118] | 1.27e-13 | 4 | 4412 | 2.13e-15 / 1.22e-13 | 0 | 0 | n/a |
| `2x3:hop5>hop6` | term boundary | [151, 118, 151] | [151, 118, 146] | 1.6e-13 | 4 | 4412 | 2.39e-15 / 1.55e-13 | 0 | 0 | n/a |
| `2x3:hop6` | inside a term | [47, 37, 31] | [47, 37, 28] | 3.5e-14 | 4 | 4412 | 3.15e-16 / 3.36e-14 | 0 | 0 | n/a |
| `2x3:hop6>diag` | term boundary | [61, 37, 43] | [61, 37, 41] | 9.54e-14 | 4 | 4412 | 2.24e-16 / 6.6e-14 | 0 | 4.44e-16 | n/a |
| `2x3:hop6>plaq0` | term boundary | [121, 66, 107] | [121, 66, 104] | 1.08e-13 | 4 | 4412 | 1.82e-15 / 1.03e-13 | 0 | 0 | n/a |
| `2x4:diag|hop0` | layer boundary | [137, 103, 145] | [137, 103, 143] | 2.61e-13 | 4 | 4016 | 9.89e-14 / 1.6e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0` | inside a term | [117, 99, 123] | [117, 99, 121] | 2.22e-13 | 4 | 4016 | 9.09e-14 / 1.29e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1` | term boundary | [170, 132, 161] | [170, 132, 156] | 3.52e-13 | 4 | 4016 | 1.8e-13 / 1.69e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [998, 722, 1002] | [998, 722, 981] | 5.9e-12 | 4 | 4016 | 4.82e-12 / 1.04e-12 | 1.72e-27 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1008, 739, 1012] | [1008, 739, 998] | 9.34e-12 | 4 | 4016 | 8.2e-12 / 1.05e-12 | 2.98e-27 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2034, 1198, 2053] | [2034, 1198, 2025] | 1.23e-11 | 4 | 4016 | 1.02e-11 / 2.13e-12 | 1.07e-27 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1276, 837, 1292] | [1276, 837, 1274] | 1.49e-11 | 4 | 4016 | 1.36e-11 / 1.33e-12 | 2.9e-26 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2514, 1671, 2634] | [2514, 1671, 2488] | 1.41e-11 | 4 | 4016 | 1.13e-11 / 2.7e-12 | 2.15e-28 | 5.33e-15 | n/a |
| `2x4:hop1` | inside a term | [47, 36, 32] | [47, 36, 30] | 6.59e-14 | 4 | 4016 | 3e-14 / 3.49e-14 | 0 | 0 | n/a |
| `2x4:hop1>hop2` | term boundary | [144, 110, 107] | [144, 110, 104] | 3.62e-13 | 4 | 4016 | 2.45e-13 / 1.14e-13 | 1.2e-28 | 0 | n/a |
| `2x4:hop2` | inside a term | [97, 82, 75] | [97, 82, 74] | 2.4e-13 | 4 | 4016 | 1.59e-13 / 8e-14 | 0 | 0 | n/a |
| `2x4:hop2>hop3` | term boundary | [244, 170, 234] | [244, 170, 230] | 3.27e-13 | 4 | 4016 | 7.45e-14 / 2.48e-13 | 0 | 0 | n/a |
| `2x4:hop3` | inside a term | [151, 118, 157] | [151, 118, 153] | 4.61e-13 | 4 | 4016 | 2.93e-13 / 1.66e-13 | 0 | 0 | n/a |
| `2x4:hop3>hop4` | term boundary | [263, 190, 289] | [263, 190, 283] | 7.47e-13 | 4 | 4016 | 4.45e-13 / 2.99e-13 | 0 | 0 | n/a |
| `2x4:hop4` | inside a term | [114, 91, 132] | [114, 91, 131] | 1.88e-13 | 4 | 4016 | 5.08e-14 / 1.36e-13 | 0 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | [232, 167, 260] | [232, 167, 256] | 6.65e-13 | 4 | 4016 | 3.93e-13 / 2.68e-13 | 0 | 0 | n/a |
| `2x4:hop5` | inside a term | [118, 84, 130] | [118, 84, 127] | 1.7e-13 | 4 | 4016 | 3.28e-14 / 1.35e-13 | 0 | 0 | n/a |
| `2x4:hop5>hop6` | term boundary | [237, 183, 226] | [237, 183, 222] | 6.82e-13 | 4 | 4016 | 4.37e-13 / 2.41e-13 | 0 | 0 | n/a |
| `2x4:hop6` | inside a term | [120, 103, 99] | [120, 103, 98] | 3.04e-13 | 4 | 4016 | 1.92e-13 / 1.1e-13 | 0 | 0 | n/a |
| `2x4:hop6>hop7` | term boundary | [231, 185, 230] | [231, 185, 226] | 1.28e-12 | 4 | 4016 | 9.75e-13 / 2.44e-13 | 1.05e-27 | 0 | n/a |
| `2x4:hop7` | inside a term | [114, 91, 133] | [114, 91, 131] | 1.62e-13 | 4 | 4016 | 2.35e-14 / 1.37e-13 | 0 | 0 | n/a |
| `2x4:hop7>hop8` | term boundary | [218, 169, 252] | [218, 169, 248] | 5.85e-13 | 4 | 4016 | 3.24e-13 / 2.56e-13 | 0 | 0 | n/a |
| `2x4:hop8` | inside a term | [104, 81, 120] | [104, 81, 118] | 2.42e-13 | 4 | 4016 | 1.18e-13 / 1.22e-13 | 0 | 0 | n/a |
| `2x4:hop8>hop9` | term boundary | [151, 118, 154] | [151, 118, 152] | 4.67e-13 | 4 | 4016 | 3.03e-13 / 1.59e-13 | 0 | 0 | n/a |

### `r05-finish-005` (dupflux-bulk, family finish, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case that alternates, up to 3 times while the cost key falls, finish-003's rewrite (round-2 finish: pp2, one-qubit run merging, zy-fuse, same-pair fusion, extended cx cancellation; frameshare-002's 4-wire CX regrouping; 4-wire phase-region re-synthesis) and termresynth-004's rewrite (every multiplexed-Ry parity walk re-ordered to a shortest Hamming tour, the c2x4 peephole, a commuting re-order inside aligned 32-gate blocks), both copied unchanged, keeps the circuit with the smallest (n_2q, depth_2q, n_1q) seen and returns the parent unchanged unless that key is strictly smaller; at 2x4 only segments of at most 2 factors are rewritten (single terms and pairs), longer 2x4 segments keep the parent."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "each step is one of the two archived passes, each an exact operator identity for every angle (finish-003: a cx / Z-rotation region is the permutation A times the phase polynomial of its parities, re-synthesised with the same A and parities and checked as a dense matrix; termresynth-004: walk_factors_comm, exp_sum_commuting, exp_conj_cx_yt and re-orders of commuting gates only), a composition of exact identities is exact, and every choice reads gate names, wires and constant matrices only, never an angle value."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `xt_mul_xt`: Compress2x4.xt_mul_xt (`lean/Compress2x4/Pair.lean`): theorem xt_mul_xt (t : Fin n) : xt t * xt t = 1; stays numerical: none
  - rule `ht_diag_ht`: Compress2x4.ht_diag_ht (`lean/Compress2x4/Pair.lean`): theorem ht_diag_ht (t : Fin n) (D : Q n → ℂ) (hD : ∀ s, D ((flipE (unitVec t)) s) = D s) : ht t * diagonal D * ht t = diagonal D; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `z_ry_z`: Compress2x4.z_ry_z (`lean/Compress2x4/Conj.lean`): theorem z_ry_z (φ : ℝ) : pz * Ry φ * pz = Ry (-φ); stays numerical: none
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `cx_conj_yt`: Compress2x4.cx_conj_yt (`lean/Compress2x4/Ucr.lean`): W1: one CNOT from control i into the target turns Y_t into Z_i Y_t.; stays numerical: ['(hit : i ≠ t)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `RZZ_mul_RZZ`: Compress2x4.RZZ_mul_RZZ (`lean/Compress2x4/Sanity.lean`): Two ZZ rotations on the same pair merge by adding their angles (rewrite: RZZ a RZZ b = RZZ (a + b)); in particular they commute.; stays numerical: none
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `CZ_mul_CZ`: Compress2x4.CZ_mul_CZ (`lean/Compress2x4/Sanity.lean`): Two adjacent CZ gates on the same pair cancel (template: CZ CZ = I).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `zd_mul_diag`: Compress2x4.zd_mul_diag (`lean/Compress2x4/Pair.lean`): The diagonal in the frame: Z_t diag(D) = diag(s -> (-1)^{s_t} D(s)).; stays numerical: none
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `walk_factors_comm`: Compress2x4.walk_factors_comm (`lean/Compress2x4/Pair.lean`): The factors Z_i Y_t and Z_j Y_t of the parity walk commute (i, j != t), the premise of W2.; stays numerical: ['(hi : i ≠ t)', '(hj : j ≠ t)']
  - rule `zd_comm_yt`: Compress2x4.zd_comm_yt (`lean/Compress2x4/Pair.lean`): Z_i commutes with Y_t for i != t (Y_t = i X_t Z_t).; stays numerical: ['(h : i ≠ t)']
  - rule `cx_comm_lincomb_flip_target`: Compress2x4.cx_comm_lincomb_flip_target (`lean/Compress2x4/Peephole.lean`): Any linear combination a 1 + b X_t (in particular Rx(theta) on the target) commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1` | term boundary | [170, 132, 156] | [169, 132, 157] | 1.77e-13 | 4 | 4412 | 3.03e-15 / 1.7e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [624, 479, 576] | [614, 467, 580] | 6.52e-13 | 4 | 4412 | 1.57e-14 / 6.25e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [629, 484, 590] | [621, 475, 594] | 6.7e-13 | 4 | 4412 | 1.25e-14 / 6.41e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1266, 847, 1196] | [1248, 825, 1203] | 1.53e-12 | 4 | 4412 | 2.17e-13 / 1.29e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [774, 543, 732] | [761, 532, 736] | 8.29e-13 | 4 | 4412 | 1.87e-14 / 7.81e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1527, 1092, 1435] | [1499, 1050, 1442] | 1.83e-12 | 4 | 4412 | 1.67e-13 / 1.61e-12 | 0 | 5.33e-15 | n/a |
| `2x3:hop1>hop2` | term boundary | [144, 110, 104] | [143, 109, 105] | 1.24e-13 | 4 | 4412 | 2.06e-15 / 1.16e-13 | 0 | 0 | n/a |
| `2x3:hop2` | inside a term | [97, 82, 74] | [96, 81, 75] | 8.73e-14 | 4 | 4412 | 1.49e-15 / 8.21e-14 | 0 | 0 | n/a |
| `2x3:hop2>hop3` | term boundary | [213, 162, 175] | [210, 157, 177] | 2.13e-13 | 4 | 4412 | 1.05e-14 / 1.98e-13 | 0 | 0 | n/a |
| `2x3:hop3` | inside a term | [120, 103, 98] | [117, 99, 100] | 1.26e-13 | 4 | 4412 | 8.27e-15 / 1.15e-13 | 0 | 0 | n/a |
| `2x3:hop3>hop4` | term boundary | [231, 185, 226] | [226, 175, 229] | 2.64e-13 | 4 | 4412 | 1.05e-14 / 2.49e-13 | 0 | 0 | n/a |
| `2x3:hop4` | inside a term | [114, 91, 131] | [113, 90, 131] | 1.39e-13 | 4 | 4412 | 1.41e-15 / 1.36e-13 | 0 | 0 | n/a |
| `2x3:hop4>hop5` | term boundary | [218, 169, 248] | [214, 165, 247] | 2.66e-13 | 4 | 4412 | 3.63e-15 / 2.57e-13 | 0 | 0 | n/a |
| `2x3:hop5` | inside a term | [104, 81, 118] | [103, 80, 119] | 1.29e-13 | 4 | 4412 | 1.9e-15 / 1.24e-13 | 0 | 0 | n/a |
| `2x3:hop5>hop6` | term boundary | [151, 118, 146] | [150, 117, 147] | 1.62e-13 | 4 | 4412 | 2.03e-15 / 1.57e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1` | term boundary | [170, 132, 156] | [169, 132, 157] | 4.92e-13 | 4 | 4016 | 3.2e-13 / 1.7e-13 | 0 | 0 | n/a |
| `2x4:hop1>hop2` | term boundary | [144, 110, 104] | [143, 109, 105] | 4.39e-13 | 4 | 4016 | 3.2e-13 / 1.16e-13 | 1.2e-28 | 0 | n/a |
| `2x4:hop2` | inside a term | [97, 82, 74] | [96, 81, 75] | 2.42e-13 | 4 | 4016 | 1.59e-13 / 8.21e-14 | 0 | 0 | n/a |
| `2x4:hop3>hop4` | term boundary | [263, 190, 283] | [260, 187, 283] | 9.67e-13 | 4 | 4016 | 6.63e-13 / 3e-13 | 0 | 0 | n/a |
| `2x4:hop4` | inside a term | [114, 91, 131] | [113, 90, 131] | 4.79e-13 | 4 | 4016 | 2.8e-13 / 1.36e-13 | 3.81e-27 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | [232, 167, 256] | [229, 164, 255] | 7.09e-13 | 4 | 4016 | 4.37e-13 / 2.68e-13 | 0 | 0 | n/a |
| `2x4:hop5>hop6` | term boundary | [237, 183, 222] | [234, 178, 226] | 4.19e-13 | 4 | 4016 | 1.68e-13 / 2.47e-13 | 0 | 0 | n/a |
| `2x4:hop6` | inside a term | [120, 103, 98] | [117, 99, 100] | 2.84e-13 | 4 | 4016 | 1.67e-13 / 1.15e-13 | 0 | 0 | n/a |
| `2x4:hop6>hop7` | term boundary | [231, 185, 226] | [226, 175, 229] | 1.34e-12 | 4 | 4016 | 1.08e-12 / 2.5e-13 | 0 | 0 | n/a |
| `2x4:hop7` | inside a term | [114, 91, 131] | [113, 90, 131] | 2.11e-13 | 4 | 4016 | 7.31e-14 / 1.37e-13 | 0 | 0 | n/a |
| `2x4:hop7>hop8` | term boundary | [218, 169, 248] | [214, 165, 247] | 8.51e-13 | 4 | 4016 | 5.89e-13 / 2.59e-13 | 0 | 0 | n/a |
| `2x4:hop8` | inside a term | [104, 81, 118] | [103, 80, 119] | 2.36e-13 | 4 | 4016 | 1.09e-13 / 1.24e-13 | 0 | 0 | n/a |

### `r05-frameshare-005` (dupflux-bulk, family frameshare, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case that strips the zero-qubit gphase gates (one summed gphase is appended at the end), runs finish-003's phase-region re-synthesis and finish (pp2, Clifford-run merging, zy-fuse, 4-wire CX regrouping, A* CNOT + phase re-synthesis of every <= 4-wire region of cx / Z rotations gathered across commuting gates, each region checked as a dense matrix), then alternates frameshare-004's frame merge (cx / cz / x pairs cancelled and equal-axis rotations added when they share a commuting frame on every wire) with that re-synthesis while the cost key falls, ends with frameshare-004's commutation-aware depth schedule (parent order kept where the per-wire order allows), and keeps the parent unless the key (n_2q, depth_2q, n_1q) is strictly smaller."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "every step is an exact identity for all angles -- gates that share only same-type frames (diagonal, X-type, Y-type) or no wire commute, cx cx = cz cz = x x = 1 and equal-axis rotations add their affine parameters, a cx + Z-rotation region is the permutation x -> A x times exp(-i/2 sum_m theta_m (-1)^{m.x}) so any circuit with the same A and parities is the same operator (each replaced region is compared as a dense matrix at build), and the gphase sum keeps the global phase; every choice reads gate names, wires and constant matrices only, so the gate list is one skeleton."
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `xt_mul_xt`: Compress2x4.xt_mul_xt (`lean/Compress2x4/Pair.lean`): theorem xt_mul_xt (t : Fin n) : xt t * xt t = 1; stays numerical: none
  - rule `ht_diag_ht`: Compress2x4.ht_diag_ht (`lean/Compress2x4/Pair.lean`): theorem ht_diag_ht (t : Fin n) (D : Q n → ℂ) (hD : ∀ s, D ((flipE (unitVec t)) s) = D s) : ht t * diagonal D * ht t = diagonal D; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `z_ry_z`: Compress2x4.z_ry_z (`lean/Compress2x4/Conj.lean`): theorem z_ry_z (φ : ℝ) : pz * Ry φ * pz = Ry (-φ); stays numerical: none
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `cx_conj_yt`: Compress2x4.cx_conj_yt (`lean/Compress2x4/Ucr.lean`): W1: one CNOT from control i into the target turns Y_t into Z_i Y_t.; stays numerical: ['(hit : i ≠ t)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `RZZ_mul_RZZ`: Compress2x4.RZZ_mul_RZZ (`lean/Compress2x4/Sanity.lean`): Two ZZ rotations on the same pair merge by adding their angles (rewrite: RZZ a RZZ b = RZZ (a + b)); in particular they commute.; stays numerical: none
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `CZ_mul_CZ`: Compress2x4.CZ_mul_CZ (`lean/Compress2x4/Sanity.lean`): Two adjacent CZ gates on the same pair cancel (template: CZ CZ = I).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `zd_mul_diag`: Compress2x4.zd_mul_diag (`lean/Compress2x4/Pair.lean`): The diagonal in the frame: Z_t diag(D) = diag(s -> (-1)^{s_t} D(s)).; stays numerical: none
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `xt_comm_zd`: Compress2x4.xt_comm_zd (`lean/Compress2x4/Ucr.lean`): theorem xt_comm_zd (t i : Fin n) (h : i ≠ t) : xt t * zd i = zd i * xt t; stays numerical: ['(h : i ≠ t)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [1248, 825, 1203] | [1247, 823, 1204] | 1.53e-12 | 4 | 4412 | 2.36e-13 / 1.27e-12 | 0 | 1.78e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [761, 532, 736] | [761, 529, 736] | 8.13e-13 | 4 | 4412 | 1.71e-14 / 7.65e-13 | 0 | 8.88e-16 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1499, 1050, 1442] | [1499, 1048, 1442] | 1.74e-12 | 4 | 4412 | 1.88e-13 / 1.5e-12 | 0 | 3.55e-15 | n/a |
| `2x3:hop3` | inside a term | [117, 99, 100] | [117, 98, 100] | 1.26e-13 | 4 | 4412 | 8.28e-15 / 1.14e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [998, 722, 981] | [989, 710, 987] | 5.1e-12 | 4 | 4016 | 4.06e-12 / 1.02e-12 | 1.21e-27 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [1008, 739, 998] | [996, 720, 1004] | 7.48e-12 | 4 | 4016 | 6.39e-12 / 1.05e-12 | 6.67e-28 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [2034, 1198, 2025] | [2013, 1174, 2033] | 1.9e-11 | 4 | 4016 | 1.68e-11 / 2.12e-12 | 7.65e-28 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [1276, 837, 1274] | [1263, 824, 1279] | 2.06e-11 | 4 | 4016 | 1.93e-11 / 1.32e-12 | 1.73e-26 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [2514, 1671, 2488] | [2467, 1623, 2491] | 1.56e-11 | 4 | 4016 | 1.3e-11 / 2.57e-12 | 0 | 5.33e-15 | n/a |
| `2x4:hop5>hop6` | term boundary | [234, 178, 226] | [234, 177, 226] | 6.43e-13 | 4 | 4016 | 3.97e-13 / 2.42e-13 | 0 | 0 | n/a |
| `2x4:hop6` | inside a term | [117, 99, 100] | [117, 98, 100] | 2.83e-13 | 4 | 4016 | 1.67e-13 / 1.14e-13 | 0 | 0 | n/a |

### `r05-termresynth-005` (dupflux-bulk, family termresynth, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case: every diagonal parity walk on one target t (a run of cx(c, t) and items rz(t), p(t), cz / cp / rzz(t, x), extended across gates that avoid t and commute with every later run gate, as in termresynth-003's walk search) is re-planned by an exact dynamic programme over (items done, cursor mask) in which the cursor moves by cx steps through the item masks, the empty mask and Hamming-1 Steiner masks, and a one-qubit item whose mask is one control bit w away from the cursor is applied in place as rzz(w, t) (p items: plus a gphase), ending at the walk's own target parity; a walk is replaced only when its emitted two-qubit count is strictly smaller and the old and new run agree on random states of the run's wires (else the region is left unchanged); then termresynth-004's prune-block-confined commuting depth schedule; each case keeps the smallest key of parent, rewrite and schedule; circuits on more than 20 wires with more than 600 two-qubit gates (the heavy 2x4 layer units) are returned unchanged.  The Ry-walk version of the cover (rx(pi/2) rzz rx(-pi/2) on t) is implemented but off (MODES), because it multiplies the X1 simulator support."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "a diagonal walk is the permutation x_t -> x_t xor R.x times a product of diagonal factors, each a phase function of (x_t xor m.x, x) bound to its mask m, which commute (zd_mul_diag, exp_sum_commuting) and are carried through the cx steps by cx_conj_zd_target / zz_on_parity_wire, so any order and any cursor path with the same items and final parity is the same operator; an rz(theta) item at mask m = c xor {w} seen from cursor c is exp(-i theta/2 Z_w Z_t) = rzz(theta) on (w, t) (rzz_as_cx_rz_cx; p = rz times the global phase e^{i lambda/2}, emitted as gphase), moved gates avoid t and commute with every gate they pass (cx_comm_cx, cx_comm_diagonal_of_indep, kron_disjoint_comm), and the schedule is termresynth-004's commuting re-order."
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `zd_mul_diag`: Compress2x4.zd_mul_diag (`lean/Compress2x4/Pair.lean`): The diagonal in the frame: Z_t diag(D) = diag(s -> (-1)^{s_t} D(s)).; stays numerical: none
  - rule `cx_conj_zd_target`: Compress2x4.cx_conj_zd_target (`lean/Compress2x4/Ucr.lean`): theorem cx_conj_zd_target (i t : Fin n) (hit : i ≠ t) : perm (cxE i t hit) * zd t * perm (cxE i t hit).symm = zd i * zd t; stays numerical: ['(hit : i ≠ t)']
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_lincomb_flip_target`: Compress2x4.cx_comm_lincomb_flip_target (`lean/Compress2x4/Peephole.lean`): Any linear combination a 1 + b X_t (in particular Rx(theta) on the target) commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `walk_factors_comm`: Compress2x4.walk_factors_comm (`lean/Compress2x4/Pair.lean`): The factors Z_i Y_t and Z_j Y_t of the parity walk commute (i, j != t), the premise of W2.; stays numerical: ['(hi : i ≠ t)', '(hj : j ≠ t)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [1499, 1048, 1442] | [1498, 1046, 1439] | 1.75e-12 | 4 | 4412 | 1.97e-13 / 1.5e-12 | 0 | 3.55e-15 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [145, 66, 135] | [144, 65, 132] | 1.41e-13 | 4 | 4412 | 2.65e-15 / 1.34e-13 | 0 | 0 | n/a |
| `2x3:plaq1` | inside a term | [82, 36, 68] | [81, 35, 65] | 7.7e-14 | 4 | 4412 | 1.07e-15 / 7.35e-14 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | [86, 36, 83] | [85, 35, 80] | 1.31e-13 | 4 | 4412 | 8.44e-16 / 9.44e-14 | 0 | 1.78e-15 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [205, 80, 220] | [204, 81, 217] | 2.23e-13 | 4 | 4016 | 3e-15 / 2.13e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1>plaq2` | term boundary | [274, 115, 279] | [272, 115, 273] | 2.89e-13 | 4 | 4016 | 4.01e-15 / 2.77e-13 | 0 | 0 | n/a |
| `2x4:plaq1` | inside a term | [144, 49, 152] | [143, 50, 149] | 1.58e-13 | 4 | 4016 | 2.12e-15 / 1.51e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [213, 84, 211] | [211, 84, 205] | 2.25e-13 | 4 | 4016 | 2.93e-15 / 2.15e-13 | 0 | 0 | n/a |
| `2x4:plaq2` | inside a term | [82, 36, 68] | [81, 35, 65] | 7.7e-14 | 4 | 4016 | 1.07e-15 / 7.35e-14 | 0 | 0 | n/a |
| `2x4:plaq2>diag` | term boundary | [96, 36, 88] | [95, 35, 85] | 1.47e-13 | 4 | 4016 | 9.73e-16 / 1.02e-13 | 0 | 4.44e-16 | n/a |

### `r05-startreach-005` (dupflux-start, family startreach, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "startreach 004 (one-hot B=1 start, layer-1 terms synthesised on the reachable set, vertex-frame hops, support-constant reduction, support-span CNOT blocks, diagonal folding, pp2) with the vertex-frame hop allowed a parity frame on up to 3 context bits, 5 walk controls and 11-bit local registers; for 5 controls the exact Walsh support with don't-cares is found by a node-limited MILP (fewest masks, 3 alternatives by no-good cuts, each ordered by a Held-Karp tour), and the design search simulates all occupied strings as one block and checks against expm on the term's own state list; this turns the cb1 hops into vertex-frame hops: 2x3 hop4 70-74 -> 24 and hop5 40 -> 18 two-qubit gates, 2x4 hop3 44 -> 16, hop4 74 -> 24, hop5 40 -> 18, hop7 68 -> 24, hop8 56 -> 20."; segments ['start', 'start+layer:*']
- (b) WHY (proposer's words): "unchanged from startreach 004: on every occupied local string s, Post Pre |s> = |s> and Post^-1 H Post equals G = sum_x g(x) Y_b |x><x| on the whole G-Krylov space of Pre |s> (checked at build time, and the local circuit is checked against expm at three fixed angles), so exp(-i theta H) |s> = Post exp(-i theta G) Pre |s> for every theta (exp_conj_frame, exp_agree_on_invariant; the walk is exp(-i theta G) by cx_conj_yt, exp_conj_cx_yt, walk_factors_comm) and the circuit is exact on the reachable set (circuit_exact_on_reachable, agree_on_reachable_n, kron_agree_of_support); the MILP only chooses which exact Walsh support to use, every choice is theta-free and the angles are 2 theta w_m, so the gate list is one skeleton."
  - rule `exp_agree_on_invariant`: Compress2x4.exp_agree_on_invariant (`lean/Compress2x4/Exp.lean`): Projector form: if P is idempotent, A and B agree on the range of P, and B maps the range of P into itself, then exp A and exp B agree on the range of P.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)']
  - rule `cx_conj_yt`: Compress2x4.cx_conj_yt (`lean/Compress2x4/Ucr.lean`): W1: one CNOT from control i into the target turns Y_t into Z_i Y_t.; stays numerical: ['(hit : i ≠ t)']
  - rule `agree_on_reachable_n`: Compress2x4.agree_on_reachable_n (`lean/Compress2x4/Reach.lean`): theorem agree_on_reachable_n (U V : ℕ → M → M) (S : ℕ → Set M) (hagree : ∀ i, ∀ x ∈ S i, V i x = U i x) (hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1)) : ∀ k, ∀ x ∈ S 0, run V k x = run U k x ∧ run U k x ∈ S k; stays numerical: ['(hagree : ∀ i, ∀ x ∈ S i, V i x = U i x)', '(hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1))']
  - rule `circuit_exact_on_reachable`: Compress2x4.circuit_exact_on_reachable (`lean/Compress2x4/Glue.lean`): G3: per-step agreement on vectors supported on S_i and the reachability map S_i -> S_{i+1} of the exact steps give: the candidate circuit equals the exact one on the reference basis vector (and every vector supported on S_0).; stays numerical: ['(hagree : ∀ i v, (∀ p, p ∉ S i → v p = 0) → V i v = U i v)', '(hmap : ∀ i v, (∀ p, p ∉ S i → v p = 0) → ∀ p, p ∉ S (i + 1) → U i v p = 0)', '(hv : ∀ p, p ∉ S 0 → v p = 0)']
  - rule `exp_step_maps`: Compress2x4.exp_step_maps (`lean/Compress2x4/Glue.lean`): G2 in the form G3 needs: an exact step exp(M) with M block diagonal for C = S_{i+1} ⊇ S_i maps vectors supported on S_i to vectors supported on S_{i+1}.; stays numerical: ['(hsub : Si ⊆ Sj)', '(hM : ∀ i j, (i ∈ Sj ∧ j ∉ Sj) ∨ (i ∉ Sj ∧ j ∈ Sj) → M i j = 0)', '(hv : ∀ p, p ∉ Si → v p = 0)']
  - rule `exp_mulVec_supported`: Compress2x4.exp_mulVec_supported (`lean/Compress2x4/Glue.lean`): theorem exp_mulVec_supported (M : Matrix ι ι ℂ) (C : Set ι) [DecidablePred (· ∈ C)] (hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0) (v : ι → ℂ) (hv : ∀ i, i ∉ C → v i = 0) : ∀ i, i ∉ C → (exp M *ᵥ v) i = 0; stays numerical: ['(hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0)', '(hv : ∀ i, i ∉ C → v i = 0)']
  - rule `kron_agree_of_support`: Compress2x4.kron_agree_of_support (`lean/Compress2x4/Glue.lean`): theorem kron_agree_of_support (W U : Matrix σ σ ℂ) (T : Set σ) (hcol : ∀ i, ∀ j ∈ T, W i j = U i j) (v : σ × τ → ℂ) (hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0) : (W ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v = (U ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v; stays numerical: ['(hcol : ∀ i, ∀ j ∈ T, W i j = U i j)', '(hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0)']
  - rule `projOn_mulVec_of_support`: Compress2x4.projOn_mulVec_of_support (`lean/Compress2x4/Glue.lean`): theorem projOn_mulVec_of_support (C : Set ι) [DecidablePred (· ∈ C)] (v : ι → ℂ) (hv : ∀ i, i ∉ C → v i = 0) : projOn C *ᵥ v = v; stays numerical: ['(hv : ∀ i, i ∉ C → v i = 0)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `cx_xorLinear`: Compress2x4.cx_xorLinear (`lean/Compress2x4/Bits.lean`): theorem cx_xorLinear {n : ℕ} (c t : Fin n) (hct : c ≠ t) : XorLinear (cxE c t hct); stays numerical: ['(hct : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `diagonal_mulVec_single`: Compress2x4.diagonal_mulVec_single (`lean/Compress2x4/Sanity.lean`): A diagonal operator acting on a computational-basis vector returns that vector times one phase. This is the fact behind dropping the diagonal term group of the coarse step when it acts first on the reference basis state: its effect is a global phase.; stays numerical: none
  - rule `phase_invariance`: CompressVqe.phase_invariance (`lean/CompressVqe/Seed.lean`): `phase_invariance` (energy): a global phase c with conj(c) c = 1 does not change <psi|H|psi>.; stays numerical: ['(hc : (starRingEnd ℂ) c * c = 1)']
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `ucr_comm_ctrl_phase`: Compress2x4.ucr_comm_ctrl_phase (`lean/Compress2x4/Conj.lean`): Flags (linsynth._flag_gates): a uniformly controlled rotation commutes with any phase that is diagonal in its control labels (here: the relative phase of a Margolus/RC3X AND whose inputs and output are all controls of the multiplexor), so a relative-phase compute ... uncompute pair around it cancels (with `relphase_cancel`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `ccz_phase`: Compress2x4.ccz_phase (`lean/Compress2x4/Bits.lean`): The phase identity behind the doubly-controlled Z built from three controlled phases and two CNOTs: pi/2 (b c - (a xor b) c + a c) = pi a b c for bits a, b, c.; stays numerical: none
  - rule `walk_factors_comm`: Compress2x4.walk_factors_comm (`lean/Compress2x4/Pair.lean`): The factors Z_i Y_t and Z_j Y_t of the parity walk commute (i, j != t), the premise of W2.; stays numerical: ['(hi : i ≠ t)', '(hj : j ≠ t)']
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [159, 115, 180] | [109, 72, 179] | 2.48e-13 | 4 | 4 | 2.26e-14 / 2.12e-13 | 0 | 8.88e-16 | n/a |
| `2x3:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [297, 175, 293] | [245, 130, 292] | 3.53e-13 | 4 | 4 | 3.39e-15 / 3.34e-13 | 0 | 1.78e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | start | [177, 134, 197] | [121, 83, 187] | 2.5e-13 | 8 | 8 | 1.18e-14 / 2.22e-13 | 0 | 3.55e-15 | n/a |
| `2x3:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | start | [315, 194, 310] | [256, 141, 301] | 4.07e-13 | 8 | 8 | 1.67e-14 / 3.44e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [263, 184, 251] | [162, 102, 263] | 3.7e-13 | 4 | 4 | 1.87e-14 / 3.13e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B0:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [531, 257, 489] | [426, 180, 501] | 2.92e-12 | 11 | 11 | 1.99e-12 / 5.63e-13 | 8.64e-28 | 1.78e-15 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | start | [312, 235, 290] | [182, 119, 276] | 3.93e-13 | 16 | 16 | 6.41e-15 / 3.28e-13 | 0 | 8.88e-16 | n/a |
| `2x4:B1:start+hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | start | [580, 308, 526] | [443, 194, 513] | 2.69e-12 | 24 | 24 | 1.76e-12 / 5.77e-13 | 1.02e-27 | 1.78e-15 | n/a |

### `r05-finish-005` (spinnet-bulk, family finish, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case that folds every diagonal phase (rz, p, rzz, degenerate cz / cp) onto the affine GF(2) parity of path variables it multiplies (inputs, ancilla zeros, one fresh variable per non-monomial gate), merging the phases of one parity into one p gate (or one rzz when no single wire holds it) only where the parity stays in the span of the wire functions over the whole move, then (except on 2x4 segments of more than two factors, which keep the fold only, to hold the X1 simulator's support at the parent's) runs finish-004 unchanged (finish-003 rewrites, commutation-DAG depth schedule with the non-monomial one-qubit gates in parent order), folds once more and re-schedules; gphase gates are summed into one and free gphase(0) pads keep the non-monomial gates at their parent list index."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "in the sum over paths every wire holds its tracked affine function on every path (cx and x update it, diagonal gates keep it, any other gate starts a fresh variable), so a phase e^{i k v} applied wherever some wire holds the same parity v (a constant offset goes to the global phase) multiplies every path by the same factor, which makes each merge an operator identity for all angles on inputs whose ancillas are 0; merged parameters are signed sums of parent parameters (affine), decisions read gate names, wires and parities only, and finish-004 is exact as argued in its own WHY."
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `diag_comm_xt`: Compress2x4.diag_comm_xt (`lean/Compress2x4/Pair.lean`): A phase table that ignores bit t commutes with X_t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `xt_comm_zd`: Compress2x4.xt_comm_zd (`lean/Compress2x4/Ucr.lean`): theorem xt_comm_zd (t i : Fin n) (h : i ≠ t) : xt t * zd i = zd i * xt t; stays numerical: ['(h : i ≠ t)']
  - rule `cx_involutive`: Compress2x4.cx_involutive (`lean/Compress2x4/Bits.lean`): theorem cx_involutive {n : ℕ} (c t : Fin n) (hct : c ≠ t) : perm (cxE c t hct) * perm (cxE c t hct) = 1; stays numerical: ['(hct : c ≠ t)']
  - rule `perm_eq_of_fun_eq`: Compress2x4.perm_eq_of_fun_eq (`lean/Compress2x4/Conj.lean`): CNOT-run resynthesis (peephole.resynth_cx_runs): two CNOT lists that are the same relabelling of the basis labels (checked exhaustively by the code) are the same operator.; stays numerical: ['(h : ∀ s, σ s = τ s)']
  - rule `xt_mul_xt`: Compress2x4.xt_mul_xt (`lean/Compress2x4/Pair.lean`): theorem xt_mul_xt (t : Fin n) : xt t * xt t = 1; stays numerical: none
  - rule `ht_diag_ht`: Compress2x4.ht_diag_ht (`lean/Compress2x4/Pair.lean`): theorem ht_diag_ht (t : Fin n) (D : Q n → ℂ) (hD : ∀ s, D ((flipE (unitVec t)) s) = D s) : ht t * diagonal D * ht t = diagonal D; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `z_ry_z`: Compress2x4.z_ry_z (`lean/Compress2x4/Conj.lean`): theorem z_ry_z (φ : ℝ) : pz * Ry φ * pz = Ry (-φ); stays numerical: none
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `exp_conj_cx_yt`: Compress2x4.exp_conj_cx_yt (`lean/Compress2x4/Ucr.lean`): The exponential form used by the circuits: exp(c Z_i Y_t) = CX exp(c Y_t) CX.; stays numerical: ['(hit : i ≠ t)']
  - rule `cx_conj_yt`: Compress2x4.cx_conj_yt (`lean/Compress2x4/Ucr.lean`): W1: one CNOT from control i into the target turns Y_t into Z_i Y_t.; stays numerical: ['(hit : i ≠ t)']
  - rule `cry_as_rzz`: CompressVqe.cry_as_rzz (`lean/CompressVqe/Seed.lean`): `cry_as_rzz`: a controlled Ry(phi) equals Ry(phi/2) on the target times one two-qubit rotation exp(i (phi/4) Z (x) Y) (`RZY (phi/4)`). A controlled rotation is one parametrised two-qubit gate.; stays numerical: none
  - rule `RZZ_mul_RZZ`: Compress2x4.RZZ_mul_RZZ (`lean/Compress2x4/Sanity.lean`): Two ZZ rotations on the same pair merge by adding their angles (rewrite: RZZ a RZZ b = RZZ (a + b)); in particular they commute.; stays numerical: none
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `CZ_mul_CZ`: Compress2x4.CZ_mul_CZ (`lean/Compress2x4/Sanity.lean`): Two adjacent CZ gates on the same pair cancel (template: CZ CZ = I).; stays numerical: none
  - rule `diagonal_mulVec_single`: Compress2x4.diagonal_mulVec_single (`lean/Compress2x4/Sanity.lean`): A diagonal operator acting on a computational-basis vector returns that vector times one phase. This is the fact behind dropping the diagonal term group of the coarse step when it acts first on the reference basis state: its effect is a global phase.; stays numerical: none
  - rule `kron_agree_of_support`: Compress2x4.kron_agree_of_support (`lean/Compress2x4/Glue.lean`): theorem kron_agree_of_support (W U : Matrix σ σ ℂ) (T : Set σ) (hcol : ∀ i, ∀ j ∈ T, W i j = U i j) (v : σ × τ → ℂ) (hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0) : (W ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v = (U ⊗ₖ (1 : Matrix τ τ ℂ)) *ᵥ v; stays numerical: ['(hcol : ∀ i, ∀ j ∈ T, W i j = U i j)', '(hv : ∀ p : σ × τ, p.1 ∉ T → v p = 0)']
  - rule `agree_on_reachable_n`: Compress2x4.agree_on_reachable_n (`lean/Compress2x4/Reach.lean`): theorem agree_on_reachable_n (U V : ℕ → M → M) (S : ℕ → Set M) (hagree : ∀ i, ∀ x ∈ S i, V i x = U i x) (hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1)) : ∀ k, ∀ x ∈ S 0, run V k x = run U k x ∧ run U k x ∈ S k; stays numerical: ['(hagree : ∀ i, ∀ x ∈ S i, V i x = U i x)', '(hmap : ∀ i, ∀ x ∈ S i, U i x ∈ S (i + 1))']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:diag` | inside a term | [14, 8, 13] | [14, 5, 13] | 3.47e-14 | 4 | 4412 | 0 / 2.09e-14 | 0 | 8.88e-16 | n/a |
| `2x3:diag|hop0` | layer boundary | [59, 39, 104] | [59, 35, 92] | 1.57e-13 | 4 | 4412 | 1.19e-14 / 1.3e-13 | 0 | 1.78e-15 | n/a |
| `2x3:hop0` | inside a term | [46, 32, 90] | [46, 32, 82] | 1.15e-13 | 4 | 4412 | 1.13e-14 / 1.01e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1` | term boundary | [69, 44, 127] | [69, 44, 119] | 1.51e-13 | 4 | 4412 | 7.86e-15 / 1.4e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6` | term boundary | [269, 165, 438] | [269, 165, 434] | 5.06e-13 | 4 | 4412 | 2.34e-14 / 4.72e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | term boundary | [274, 183, 485] | [274, 174, 439] | 5.43e-13 | 4 | 4412 | 1.27e-14 / 5.18e-13 | 0 | 3.55e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>diag` | layer boundary | [548, 365, 970] | [548, 346, 865] | 1.11e-12 | 4 | 4412 | 3.66e-14 / 1.04e-12 | 0 | 1.42e-14 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [396, 258, 660] | [395, 245, 623] | 7.35e-13 | 4 | 4412 | 2.37e-14 / 6.95e-13 | 0 | 1.78e-15 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [792, 516, 1320] | [790, 489, 1233] | 1.52e-12 | 4 | 4412 | 7.99e-14 / 1.38e-12 | 0 | 1.33e-14 | n/a |
| `2x3:hop1>hop2` | term boundary | [71, 47, 128] | [71, 47, 120] | 1.47e-13 | 4 | 4412 | 8.55e-15 / 1.35e-13 | 0 | 0 | n/a |
| `2x3:hop2` | inside a term | [48, 32, 90] | [48, 32, 82] | 1.04e-13 | 4 | 4412 | 5.37e-15 / 9.62e-14 | 0 | 0 | n/a |
| `2x3:hop2>hop3` | term boundary | [98, 64, 180] | [98, 64, 163] | 2.12e-13 | 4 | 4412 | 7.86e-15 / 2e-13 | 0 | 0 | n/a |
| `2x3:hop3` | inside a term | [50, 32, 90] | [50, 32, 81] | 1.07e-13 | 4 | 4412 | 1.74e-15 / 1.02e-13 | 0 | 0 | n/a |
| `2x3:hop3>hop4` | term boundary | [105, 69, 189] | [105, 69, 171] | 2.2e-13 | 4 | 4412 | 5.83e-15 / 2.09e-13 | 0 | 0 | n/a |
| `2x3:hop4` | inside a term | [55, 37, 99] | [55, 37, 91] | 1.17e-13 | 4 | 4412 | 4.5e-15 / 1.11e-13 | 0 | 0 | n/a |
| `2x3:hop6>diag` | term boundary | [36, 24, 53] | [36, 21, 49] | 6.75e-14 | 4 | 4412 | 9.46e-16 / 5.75e-14 | 0 | 4.44e-16 | n/a |
| `2x3:plaq1>diag` | term boundary | [71, 43, 111] | [71, 42, 111] | 1.24e-13 | 4 | 4412 | 1.42e-15 / 1.15e-13 | 0 | 8.88e-16 | n/a |
| `2x4:diag` | inside a term | [24, 12, 18] | [24, 5, 18] | 4.12e-14 | 4 | 4016 | 0 / 2.82e-14 | 0 | 8.88e-16 | n/a |
| `2x4:diag|hop0` | layer boundary | [69, 41, 109] | [69, 35, 97] | 1.74e-13 | 4 | 4016 | 6.25e-15 / 1.53e-13 | 0 | 1.78e-15 | n/a |
| `2x4:hop0` | inside a term | [46, 32, 90] | [46, 32, 82] | 1.09e-13 | 4 | 4016 | 5.83e-15 / 1.01e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1` | term boundary | [69, 44, 127] | [69, 44, 119] | 1.53e-13 | 4 | 4016 | 9.96e-15 / 1.4e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9` | term boundary | [442, 255, 707] | [442, 255, 700] | 8.12e-13 | 4 | 4016 | 2.76e-14 / 7.65e-13 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [452, 298, 784] | [452, 298, 705] | 8.65e-13 | 4 | 4016 | 2.27e-14 / 8.25e-13 | 0 | 5.33e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [904, 595, 1568] | [904, 595, 1393] | 2.43e-12 | 4 | 4016 | 6.08e-13 / 1.66e-12 | 0 | 8.88e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [702, 427, 1164] | [702, 427, 1099] | 4.79e-12 | 4 | 4016 | 2.83e-12 / 1.19e-12 | 0 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [1404, 853, 2328] | [1404, 853, 2181] | 3e-12 | 4 | 4016 | 4.56e-13 / 2.38e-12 | 0 | 1.07e-14 | n/a |
| `2x4:hop1>hop2` | term boundary | [71, 47, 128] | [71, 47, 120] | 1.46e-13 | 4 | 4016 | 8.85e-15 / 1.35e-13 | 0 | 0 | n/a |
| `2x4:hop2` | inside a term | [48, 32, 90] | [48, 32, 82] | 1.06e-13 | 4 | 4016 | 7.63e-15 / 9.62e-14 | 0 | 0 | n/a |
| `2x4:hop2>hop3` | term boundary | [119, 70, 223] | [119, 70, 198] | 2.68e-13 | 4 | 4016 | 1.61e-14 / 2.47e-13 | 0 | 0 | n/a |
| `2x4:hop3>hop4` | term boundary | [126, 75, 232] | [126, 75, 206] | 2.73e-13 | 4 | 4016 | 1.16e-14 / 2.56e-13 | 0 | 0 | n/a |
| `2x4:hop4` | inside a term | [55, 37, 99] | [55, 37, 91] | 1.17e-13 | 4 | 4016 | 3.81e-15 / 1.11e-13 | 0 | 0 | n/a |
| `2x4:hop4>hop5` | term boundary | [114, 74, 199] | [114, 74, 183] | 2.36e-13 | 4 | 4016 | 1.13e-14 / 2.21e-13 | 0 | 0 | n/a |
| `2x4:hop5` | inside a term | [59, 37, 100] | [59, 37, 92] | 1.17e-13 | 4 | 4016 | 2.87e-15 / 1.12e-13 | 0 | 0 | n/a |
| `2x4:hop6` | inside a term | [50, 32, 90] | [50, 32, 81] | 1.08e-13 | 4 | 4016 | 2.4e-15 / 1.02e-13 | 0 | 0 | n/a |
| `2x4:hop6>hop7` | term boundary | [105, 69, 188] | [105, 69, 170] | 2.21e-13 | 4 | 4016 | 8.51e-15 / 2.08e-13 | 0 | 0 | n/a |
| `2x4:hop7` | inside a term | [55, 37, 98] | [55, 37, 90] | 1.19e-13 | 4 | 4016 | 6.78e-15 / 1.1e-13 | 0 | 0 | n/a |
| `2x4:hop9>diag` | term boundary | [46, 24, 59] | [46, 21, 55] | 7.81e-14 | 4 | 4016 | 1.03e-15 / 6.48e-14 | 0 | 8.88e-16 | n/a |
| `2x4:plaq2>diag` | term boundary | [81, 46, 116] | [81, 42, 116] | 1.39e-13 | 4 | 4016 | 1.53e-15 / 1.21e-13 | 0 | 0 | n/a |

### `r05-frameshare-005` (spinnet-bulk, family frameshare, parent best, certificate level N)

- (a) SUMMARY (proposer's words): "a pass on the best circuit of each case: (i) on each wire, every one-qubit Z-diagonal gate (p, rz, s, sdg) slides back to the earliest Z-diagonal one-qubit gate it reaches through gates that act on that wire through {I, Z} only (cx controls, cz, cp, rzz, phases) or as x (angle sign flipped, phase e^{i a} to the global phase) and merges into it as one p (rz(a) = e^{-i a/2} p(a)); (ii) two cz / cp or two rzz on one pair whose wires see only {I, Z} uses in between merge (cz cz cancels); (iii) x . x on one wire with only {I, X} uses in between cancels; (iv) the list is re-ordered by finish-004's list schedule on the commutation DAG with the non-monomial one-qubit gates (h, ry, rx, unitary) kept in parent order (code copied from compress_h/programs/spinnet-bulk/finish/004-commute-depth-schedule.py, names prefixed _f4_), kept only if the key falls, and gphase(0) pads put every matched non-monomial gate back at its parent list index; all decisions read gate names and wires only."; segments ['term:*', 'pair:*', 'group:*', 'layer:*', 'layer2:*']
- (b) WHY (proposer's words): "every step is an operator identity on all inputs for all angles up to a global phase -- a phase on a wire commutes with every gate that is diagonal on that wire (cx_comm_diagonal_of_indep, RZZ_comm, kron_disjoint_comm), X p(a) = e^{i a} p(-a) X (xt_zd_anticomm), cz cz = 1 and rzz(a) rzz(b) = rzz(a + b) (CZ_mul_CZ, RZZ_mul_RZZ), x commutes with a cx target (cx_comm_flip_target, xt_mul_xt), and the schedule only exchanges gates whose actions on every shared wire lie both in {I, Z} or both in {I, X}; merged parameters are sums of the parent's affine parameters, so the list is one gate list for all angle sets and affine in them."
  - rule `cx_comm_diagonal_of_indep`: Compress2x4.cx_comm_diagonal_of_indep (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_diagonal_of_indep (c t : Fin n) (hct : c ≠ t) (d : Q n → ℂ) (hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s) : perm (cxE c t hct) * diagonal d = diagonal d * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', '(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `RZZ_comm`: Compress2x4.RZZ_comm (`lean/Compress2x4/Sanity.lean`): theorem RZZ_comm (a b : ℝ) : RZZ a * RZZ b = RZZ b * RZZ a; stays numerical: none
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `xt_zd_anticomm`: Compress2x4.xt_zd_anticomm (`lean/Compress2x4/Pair.lean`): X_t Z_t X_t = - Z_t, written as an anticommutation.; stays numerical: none
  - rule `CZ_mul_CZ`: Compress2x4.CZ_mul_CZ (`lean/Compress2x4/Sanity.lean`): Two adjacent CZ gates on the same pair cancel (template: CZ CZ = I).; stays numerical: none
  - rule `RZZ_mul_RZZ`: Compress2x4.RZZ_mul_RZZ (`lean/Compress2x4/Sanity.lean`): Two ZZ rotations on the same pair merge by adding their angles (rewrite: RZZ a RZZ b = RZZ (a + b)); in particular they commute.; stays numerical: none
  - rule `cx_comm_flip_target`: Compress2x4.cx_comm_flip_target (`lean/Compress2x4/Peephole.lean`): R4: X on the target commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `xt_mul_xt`: Compress2x4.xt_mul_xt (`lean/Compress2x4/Pair.lean`): theorem xt_mul_xt (t : Fin n) : xt t * xt t = 1; stays numerical: none
  - rule `cx_comm_cx`: Compress2x4.cx_comm_cx (`lean/Compress2x4/Peephole.lean`): theorem cx_comm_cx (c t c' t' : Fin n) (hct : c ≠ t) (hc't' : c' ≠ t') (h1 : c ≠ t') (h2 : c' ≠ t) : perm (cxE c t hct) * perm (cxE c' t' hc't') = perm (cxE c' t' hc't') * perm (cxE c t hct); stays numerical: ['(hct : c ≠ t)', "(hc't' : c' ≠ t')", "(h1 : c ≠ t')", "(h2 : c' ≠ t)"]
  - rule `diag_comm_xt`: Compress2x4.diag_comm_xt (`lean/Compress2x4/Pair.lean`): A phase table that ignores bit t commutes with X_t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `xt_comm_zd`: Compress2x4.xt_comm_zd (`lean/Compress2x4/Ucr.lean`): theorem xt_comm_zd (t i : Fin n) (h : i ≠ t) : xt t * zd i = zd i * xt t; stays numerical: ['(h : i ≠ t)']
  - rule `exp_phase_unit`: CompressVqe.exp_phase_unit (`lean/CompressVqe/Seed.lean`): The global phases of the evaluator are e^{i phi}: conj(e^{i phi}) e^{i phi} = 1.; stays numerical: none
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | term boundary | [452, 298, 705] | [452, 278, 705] | 8.79e-13 | 4 | 4016 | 2.66e-14 / 8.35e-13 | 0 | 5.33e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>diag` | layer boundary | [904, 595, 1393] | [904, 512, 1393] | 2.49e-12 | 4 | 4016 | 6.38e-13 / 1.68e-12 | 0 | 8.88e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [702, 427, 1099] | [702, 401, 1093] | 4.81e-12 | 4 | 4016 | 2.76e-12 / 1.2e-12 | 0 | 1.78e-15 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [1404, 853, 2181] | [1404, 798, 2169] | 3.08e-12 | 4 | 4016 | 4.67e-13 / 2.4e-12 | 0 | 1.07e-14 | n/a |

### `r05-termresynth-005` (spinnet-bulk, family termresynth, parent n/a, certificate level N)

- (a) SUMMARY (proposer's words): "termresynth 004 (pivot-frame plaquette runs with junctions, frameshare 003 hop runs, diag phase fold) plus three exact changes: (1) a plaquette whose pivot table D carries one wire s in every Walsh term (2x3 plaq1 and 2x4 plaq1: s = link 2) runs its walk on the terms without s between two cz(s, pivot) at the walk ends (h.cx(s,p) = cz(s,p).h), (2) every cz whose parity f_a xor f_b (affine wire tracking of the whole segment) some single wire holds somewhere becomes p(pi/2) a, p(pi/2) b and one p(-+pi/2) on that carrier, and h.cx / cx.h pairs whose cz form is absorbable that way are turned into it, (3) each plaquette keeps up to 6 near-tie frames (within 3 two-qubit gates of its best) and a run picks its frames by coordinate descent on the run key; the build emits with and without (1)-(2) and keeps the smaller key (2x3 plaq0>plaq1 122 -> 120, HPD layer 396 -> 394, two layers 792 -> 788; 2x4 plaq0>plaq1 193 -> 192, plaq1>plaq2 191 -> 190, plaq group 251 -> 250, HPD layer 702 -> 701, two layers 1404 -> 1402)."; segments ['term:diag', 'pair:*', 'layer:HPD', 'layer:HD', 'layer2:HPD', 'layer2:HD']
- (b) WHY (proposer's words): "X_p Z_s D' = CZ(s,p) X_p D' CZ(s,p) and H_p CX(s->p) H_p = CZ(s,p) make the sign-factored walk an operator identity, a phase on the affine function f held by a wire multiplies every path of the path sum by the same factor wherever a wire holds f (pi f_a f_b = pi/2 (f_a + f_b - f_a xor f_b)), and every near-tie frame passes the same independent frame-transport check as the best one, so each segment still equals 004's (exact on every valid state of both sectors, up to one global phase)."
  - rule `ht_xt_ht`: Compress2x4.ht_xt_ht (`lean/Compress2x4/Pair.lean`): theorem ht_xt_ht (t : Fin n) : ht t * xt t * ht t = zd t; stays numerical: none
  - rule `zd_mul_diag`: Compress2x4.zd_mul_diag (`lean/Compress2x4/Pair.lean`): The diagonal in the frame: Z_t diag(D) = diag(s -> (-1)^{s_t} D(s)).; stays numerical: none
  - rule `diag_cx_invariant`: Compress2x4.diag_cx_invariant (`lean/Compress2x4/Peephole.lean`): R2: a phase function that ignores the target bit is invariant under the CNOT relabelling.; stays numerical: ['(hd : ∀ s : Q n, ∀ b : Bool, d (Function.update s t b) = d s)']
  - rule `exp_conj_frame`: Compress2x4.exp_conj_frame (`lean/Compress2x4/Exp.lean`): Changing frame: the exponential of a conjugated generator is the conjugated exponential.; stays numerical: ['(hU : IsUnit U)']
  - rule `exp_agree_on_invariant`: Compress2x4.exp_agree_on_invariant (`lean/Compress2x4/Exp.lean`): Projector form: if P is idempotent, A and B agree on the range of P, and B maps the range of P into itself, then exp A and exp B agree on the range of P.; stays numerical: ['(hP : P * P = P)', '(hAB : A * P = B * P)', '(hinv : B * P = P * B * P)']
  - rule `exp_xt_diag`: Compress2x4.exp_xt_diag (`lean/Compress2x4/Pair.lean`): G5: exp(c X_t diag D) = H_t exp(c Z_t diag D) H_t for D ignoring bit t.; stays numerical: ['(hD : ∀ s, D ((flipE (unitVec t)) s) = D s)']
  - rule `exp_sum_commuting`: Compress2x4.exp_sum_commuting (`lean/Compress2x4/Ucr.lean`): W2: the exponential of a sum of pairwise commuting generators is the product of the exponentials.; stays numerical: ['(h : (s : Set ι).Pairwise (fun a b => Commute (f a) (f b)))']
  - rule `zz_on_parity_wire`: CompressVqe.zz_on_parity_wire (`lean/CompressVqe/Seed.lean`): `zz_on_parity_wire`: a phase f on wire t, sandwiched between two CNOTs with control c and target t, is the phase f(x_t xor x_c) on the parity of the two wires: a ZZ-type phase is a one-qubit phase on a wire that carries the parity inside a CNOT network (corollary of `perm_conj_diagonal`).; stays numerical: ['(h : c ≠ t)']
  - rule `rzz_as_cx_rz_cx`: CompressVqe.rzz_as_cx_rz_cx (`lean/CompressVqe/Seed.lean`): `rzz_as_cx_rz_cx`: CNOT, Rz(theta) on the target, CNOT equals one ZZ rotation by theta (`RZZ`).; stays numerical: none
  - rule `perm_conj_diagonal`: Compress2x4.perm_conj_diagonal (`lean/Compress2x4/Bits.lean`): Moving a diagonal (phase) operator through a permutation (a CNOT network).; stays numerical: none
  - rule `relphase_cancel`: Compress2x4.relphase_cancel (`lean/Compress2x4/Reach.lean`): Relative-phase compute/uncompute: with R = D T (T the exact gate, D a phase that commutes with the middle block B), R^-1 B R = T^-1 B T. Stated with explicit inverses.; stays numerical: ['(hD : Dinv * D = 1)', '(hcomm : D * B = B * D)']
  - rule `compose_exact_on_invariant`: CompressVqe.compose_exact_on_invariant (`lean/CompressVqe/Seed.lean`): `compose_exact_on_invariant`: if the circuit C1 equals e^{i phi1} U1 on a set V of states, U1 maps V into V, and C2 equals e^{i phi2} U2 on V, then C2 C1 equals e^{i (phi1 + phi2)} U2 U1 on V. Segments that are exact on the valid states compose to an exact unit (the assembler).; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = Complex.exp (φ1 * Complex.I) • (U1 *ᵥ v))', '(hinv : ∀ v ∈ V, U1 *ᵥ v ∈ V)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = Complex.exp (φ2 * Complex.I) • (U2 *ᵥ v))']
  - rule `cx_comm_lincomb_flip_target`: Compress2x4.cx_comm_lincomb_flip_target (`lean/Compress2x4/Peephole.lean`): Any linear combination a 1 + b X_t (in particular Rx(theta) on the target) commutes with the CNOT.; stays numerical: ['(hct : c ≠ t)']
  - rule `kron_disjoint_comm`: Compress2x4.kron_disjoint_comm (`lean/Compress2x4/Sanity.lean`): Operators on disjoint tensor factors commute: (A (x) 1)(1 (x) B) = (1 (x) B)(A (x) 1). This is the fact behind reordering coarse-step terms whose qubit supports are disjoint.; stays numerical: none
  - rule `commute_proj_of_block`: Compress2x4.commute_proj_of_block (`lean/Compress2x4/Glue.lean`): theorem commute_proj_of_block (M : Matrix ι ι ℂ) (C : Set ι) [DecidablePred (· ∈ C)] (hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0) : Commute M (projOn C); stays numerical: ['(hM : ∀ i j, (i ∈ C ∧ j ∉ C) ∨ (i ∉ C ∧ j ∈ C) → M i j = 0)']
  - rule `comm_on_invariant`: CompressVqe.comm_on_invariant (`lean/CompressVqe/Seed.lean`): `comm_on_invariant`: circuits C1, C2 that equal commuting operators A1, A2 on a set V that both A1 and A2 map into itself commute on V.; stays numerical: ['(h1 : ∀ v ∈ V, C1 *ᵥ v = A1 *ᵥ v)', '(h2 : ∀ v ∈ V, C2 *ᵥ v = A2 *ᵥ v)', '(hA1 : ∀ v ∈ V, A1 *ᵥ v ∈ V)', '(hA2 : ∀ v ∈ V, A2 *ᵥ v ∈ V)', '(hcomm : A1 * A2 = A2 * A1)']
  - rule `exact_on_span`: CompressVqe.exact_on_span (`lean/CompressVqe/Seed.lean`): `exact_on_span`: a circuit that equals e^{i phi} U (one common phase) on every reference state equals it on every superposition of the references.; stays numerical: ['(h : ∀ r ∈ s, C *ᵥ v r = Complex.exp (φ * Complex.I) • (U *ᵥ v r))']
- (c) cases:

| case | where | key before | key after | X1 | sets | columns | prune / rounding bound | X5 | affine | coverage min |
|---|---|---|---|---|---|---|---|---|---|---|
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | term boundary | [395, 245, 623] | [394, 260, 666] | 7.33e-13 | 4 | 4412 | 2.2e-14 / 6.93e-13 | 0 | 0 | n/a |
| `2x3:hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>plaq0>plaq1>diag` | layer boundary | [790, 489, 1233] | [788, 520, 1332] | 1.5e-12 | 4 | 4412 | 7.21e-14 / 1.39e-12 | 0 | 1.78e-15 | n/a |
| `2x3:plaq0>plaq1` | term boundary | [121, 76, 175] | [120, 80, 181] | 1.79e-13 | 4 | 4412 | 1.99e-15 / 1.74e-13 | 0 | 0 | n/a |
| `2x3:plaq1>diag` | term boundary | [71, 42, 111] | [70, 45, 114] | 1.28e-13 | 4 | 4412 | 1.41e-15 / 1.18e-13 | 0 | 8.88e-16 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | term boundary | [702, 401, 1093] | [699, 428, 1173] | 4.92e-12 | 4 | 4016 | 2.86e-12 / 1.2e-12 | 0 | 0 | n/a |
| `2x4:hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag|hop0>hop1>hop2>hop3>hop4>hop5>hop6>hop7>hop8>hop9>plaq0>plaq1>plaq2>diag` | layer boundary | [1404, 798, 2169] | [1398, 855, 2346] | 3.14e-12 | 4 | 4016 | 5.16e-13 / 2.41e-12 | 0 | 8.88e-16 | n/a |
| `2x4:hop9>plaq0` | term boundary | [86, 38, 143] | [85, 40, 146] | 1.48e-13 | 4 | 4016 | 2.25e-15 / 1.42e-13 | 0 | 0 | n/a |
| `2x4:plaq0>plaq1` | term boundary | [193, 114, 300] | [191, 126, 303] | 2.94e-13 | 4 | 4016 | 3.65e-15 / 2.83e-13 | 0 | 0 | n/a |
| `2x4:plaq1>plaq2` | term boundary | [191, 121, 297] | [189, 124, 309] | 2.97e-13 | 4 | 4016 | 3.16e-15 / 2.88e-13 | 0 | 0 | n/a |
| `2x4:plaq2>diag` | term boundary | [81, 42, 116] | [80, 48, 119] | 1.43e-13 | 4 | 4016 | 1.38e-15 / 1.25e-13 | 0 | 0 | n/a |

## 3. Rejected candidates

None.

Build time of the candidates (worker-seconds in all; longest single build job):
- `r05-diagfold-005`: 7.82e+03 worker-s, longest job 75.9 s
- `r05-finish-005`: 8.48e+03 worker-s, longest job 50.2 s
- `r05-frameshare-005`: 9.92e+03 worker-s, longest job 69 s
- `r05-termresynth-005`: 9.51e+03 worker-s, longest job 66.3 s
- `r05-startreach-005`: 1.52e+04 worker-s, longest job 141 s
- `r05-finish-005`: 6.45e+03 worker-s, longest job 46.2 s
- `r05-frameshare-005`: 6.6e+03 worker-s, longest job 50.8 s
- `r05-termresynth-005`: 9.11e+03 worker-s, longest job 129 s

## 4. Loop state

- dupflux-bulk: verdict BUDGET_REACHED; runs used 24; live families ['seed', 'diagfold', 'finish', 'frameshare', 'termresynth']; retired ['flagflow']
- dupflux-start: verdict BUDGET_REACHED; runs used 5; live families ['seed', 'startreach']; retired []
- spinnet-bulk: verdict BUDGET_REACHED; runs used 17; live families ['seed', 'frameshare', 'termresynth', 'finish']; retired ['native2q']
- spinnet-start: verdict BUDGET_REACHED; runs used 4; live families ['seed', 'startreach']; retired []
