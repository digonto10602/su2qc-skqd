"""SUMMARY: vertex frame W of 002 (flag Margolus, flag-controlled intertwiner Ry, shared q-parity, CX.CH, CZ, real Margolus, CH tail; at an intertwiner-free 3-valent end no flag and an L-parity path through L, L^o1, L^o2, L^o1^o2) with free Z/8 frame phases: the wire-time functions of W on the frame image give (i) symmetric S/T phase sets that re-sign the pivot diagonal (the recoupling sign becomes T phases) and (ii) output-side phases that absorb the stray CZ of an open-ended Walsh parity walk (no return CX); R = H_L . open Walsh walk . H_L; verified hints, general fallback.
DISCOVERY: open walks: dropping the return segment of the Walsh parity walk leaves (-1)^(L e.y) at the frame boundary; it is free whenever 2 L (e.y) lies in the Z/4 (or Z/8) span of the frame's wire-time functions on the frame image (Howell form), which holds for 1-2 wires in 17 of the 21 cases: 1-2 CX per case (890 -> 866 on the round-2 frames).
DISCOVERY: solving the frame's free phases as a Z/8 module (kernel of the pair-difference map over Z/4, lifted) generalises the T-phase recoupling sign: at an intertwiner-free 3-valent end the flag Margolus can go and the 4-CX parity path L -> L^o1 -> L^o2 -> L^o1^o2 makes the sign T phases (hop5-type 40 -> 36, hop4-type 60 -> 55, 2x4-hop5 62 -> 60 together with open walks).
DISCOVERY: the 2-valent 5-wire link reaches 23 CX (7+7 frame, 9-CX open walk; or 6+6+11) and intertwiner frames stay at 17 CX per side in the round-2 frame space; free Z/4/Z/8 signs add nothing there (all sign options give the same walk), so further gains need a different intertwiner datapath.
"""
import itertools
import numpy as np

FAMILY = "F1"
PARENT = "002"

