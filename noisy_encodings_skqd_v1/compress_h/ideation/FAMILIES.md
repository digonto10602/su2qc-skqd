# Families after ideation (coordinator merge, 2026-12-04)

Sources: compress_h/ideation/{dupflux-bulk,spinnet-bulk,dupflux-start,spinnet-start}.md.
Rule (plan section 3): one ideation call per task may add or replace up to 2 families; the coordinator merges families with the same main idea. At most 12 proposer calls per round (5 bulk + 1 start per encoding).

| task | live families (round 1) | changes |
|---|---|---|
| dupflux-bulk | frameshare (F3), termresynth (F5), diagfold (F2), finish (F1, now also holds F4's cx-rotation-cx fusion rule), flagflow (F7, new) | F4 native2q folded into F1 for this task; F7 flagflow added |
| spinnet-bulk | frameshare (F3, now also holds the hop-seam idea "hopseam"), termresynth (F5), native2q (F4), wrapedit (F7, new), finish (F1) | F2 diagfold replaced (diagonal already sparsest up to 3-body); hopseam merged into F3 |
| dupflux-start | startreach (F6, now also holds startprep: one-hot B=1 start, start merged into first hops) | reachpass (constant-wire reduction pass) added as a second family, used from round 2 when startreach is retired or alternated |
| spinnet-start | startreach (F6, with startprep merged) | reachpass added as above |

The start tasks get one call per round; round 1 uses startreach.
