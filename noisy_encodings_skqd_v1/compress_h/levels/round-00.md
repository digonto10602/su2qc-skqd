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
