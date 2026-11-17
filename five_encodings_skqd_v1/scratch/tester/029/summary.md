| enc | lattice | n_qubits (data) | general: wires | general CX | general T(1e-6) | compressed: wires | compressed CX | compressed T(1e-6) | dCX | dT | max err general | max err compressed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| twelve | 2x2 | 20 | 42 | 2486 | 9340 | 25 | 2303 | 9332 | -183 | -8 | 3.22e-13 | 3.13e-13 |
| twelve | 2x3 | 33 | 55 | 4428 | 16096 | 38 | 4062 | 16056 | -366 | -40 | 1.67e-12 | 1.58e-12 |
| twelve | 2x4 | 46 | 68 | 6370 | 23464 | 51 | 5821 | 23410 | -549 | -54 | 7.74e-13 | 7.62e-13 |
| spinnet | 2x2 | 8 | 21 | 298 | 7074 | 15 | 275 | 7598 | -23 | 524 | 1.77e-14 | 1.26e-14 |
| spinnet | 2x3 | 13 | 26 | 1756 | 55408 | 20 | 1710 | 56496 | -46 | 1088 | 1.01e-13 | 7.49e-14 |
| spinnet | 2x4 | 18 | 31 | 4370 | 158182 | 25 | 4301 | 159838 | -69 | 1656 | 1.01e-13 | 8.77e-14 |
| lsh | 2x2 | 12 | 25 | 370 | 7138 | 19 | 347 | 7662 | -23 | 524 | 2.20e-14 | 1.68e-14 |
| lsh | 2x3 | 24 | 37 | 1918 | 55548 | 31 | 1872 | 56636 | -46 | 1088 | 1.16e-13 | 8.90e-14 |
| lsh | 2x4 | 36 | 49 | 4622 | 158398 | 43 | 4553 | 160054 | -69 | 1656 | 1.09e-13 | 9.63e-14 |

| lattice | r05-F2-005 max err (gauss) | min err (zero) | gauss cx (per plaq) | zero cx | status |
|---|---|---|---|---|---|
| 2x2 | 2.454e-14 | 6.124e-02 | [111] | [111] | PASS (none refused: True, rows 2) |
| 2x3 | 8.099e-14 | 3.911e-02 | [113] | [111] | PASS (none refused: True, rows 4) |
| 2x4 | 3.135e-13 | 2.867e-02 | [113, 115] | [111] | PASS (none refused: True, rows 6) |

table_variants status: PASS

| lattice | twelve general block-hop CX | T(1e-6) |
|---|---|---|
| 2x2 | 4942 | 235308 |
| 2x3 | 8726 | 417896 |
| 2x4 | 12510 | 597664 |