# Tester report 040 -- M6 step 6.3, re-check of D1 and W-a to W-d (mode `step`)

- Date: 2026-11-17
- Git commit: `fb557357`, working tree with uncommitted `scripts/m6_report.py` and `tests/unit/test_m6_report_script.py`
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (section 5, M6)
- Related: `reports/tests/039-m6-step-6-3-audit-notes.md` (defined D1 and W-a to W-d), `reports/audits/005-m6-report-gate.md`
- Raw numbers and my scripts: `scratch/tester/040/` (`out/` my render, `d1.py`, `d1_out.txt`, `plug/` monkeypatch plugins, `mixed_fail.txt`, `mixed2_fail.txt`)
- Environment: `taskset -c 13-17`, one BLAS thread, `unset FENC_SRC`, `PYTHONDONTWRITEBYTECODE=1`, `PATH=~/miniforge3/envs/coding/bin:$PATH`; pytest through `tools/pytest-safe -c $P/pytest.ini --rootdir $P` with absolute paths. No source edited, nothing committed, nothing written outside `scratch/tester/040/` and this report.

## Verdict: PASS

D1 is fixed with one counting (cp lowered to 2 CX, `n_cp` read from the JSON), the three implied plaquette numbers equal my independent values (14 / 886 / 66322), the new unit test fails under both ways of reintroducing the mixed counting, W-a to W-d read as asked, and the only differences against my render of report 039 are the D1 and W lines, the sha256 line and the T5 table.

## 1. D1: implied package plaquette CX and the T5 columns

Recomputed by `scratch/tester/040/d1.py` from `results/counts/{general,compressed}_spinnet_2x*.json`, `results/counts/table_variants.json` (`package_synthesis`) and, as an independent cross-check, the package's own per-term file `data/enc_compare/dedup_ir_counts.json` (not read by the renderer).

| lattice | package CX raw | `cp` gates | package CX, cp lowered ($\text{raw}+2n_{cp}$) | general step CX | package lowered minus general | hop sum | diag (lowered) | implied plaquette CX = lowered $-$ hop $-$ diag | report |
|---|---|---|---|---|---|---|---|---|---|
| 2x2 | 254 | 0 | 254 | 298 | **-44** | 232 | 8 | **14** | 14, -44 |
| 2x3 | 2382 | 2 | 2386 | 1756 | **+630** | 1480 | 20 | **886** | 886, +630 |
| 2x4 | 70230 | 4 | 70238 | 4370 | **+65868** | 3884 | 32 | **66322** | 66322, +65868 |

The T5 table now has the columns "package CX (raw IR count, cp not lowered)" (254 / 2382 / 70230), "package cp gates" (0 / 2 / 4), "package CX, cp lowered to CX (counting of the other columns)" (254 / 2386 / 70238) and "package CX (cp lowered) minus general CX" (-44 / 630 / 65868); the section-3 bullet gives "Package minus general CX: 2x2: -44; 2x3: +630; 2x4: +65868". All equal my values. The `cp` counts come from `package_synthesis.ir_gates.cp` (the code: `package_cx_lowered(ps) = ps["cx"] + CX_PER_CP * ps["ir_gates"].get("cp", 0)`, `CX_PER_CP = 2`), not typed per lattice.

Independent confirmation of the lowering convention and of the numbers: the package per-term file gives, at 2x2, plaquette `plaq0` = 14 CX and diagonal raw 8 CX with 0 `cp`; at 2x3, plaquettes 212 + 674 = **886** CX (no `cp` in plaquettes) and diagonal raw 16 CX with 2 `cp`, i.e. lowered $16+2\cdot2=20$, equal to the general spinnet diagonal term (20). So the convention "a `cp` lowers to 2 CX" reproduces the `general` count exactly at 2x3. At 2x4 there is no per-term package file; the general diagonal (32 CX) fits the pattern raw diagonal $=8(L_x-1)$ (8, 16, 24) plus $2\cdot4$, which gives 32, so 66322 is the consistent value; I cannot confirm 2x4 term by term. The qualitative statements are as before (14 CX is cheaper than the general plaquette, 58 CX, and the compressed one, 35 CX; 886 and 66322 are costlier than 256 and 454 CX).

No stale number is left: a grep of the markdown and CSVs for 882, 66314, 626, 65860 finds nothing (the only hits are unrelated digits in a T7 float).

## 2. The new unit test fails on mixed counting (monkeypatch, file not edited)

Test: `test_package_plaquette_uses_one_cx_counting_for_both_terms` (18th test of the file). I ran it with two pytest plugins in `scratch/tester/040/plug/` that patch the freshly loaded script module (through `SourceFileLoader.exec_module`) before the test body runs:

| run | patch | result |
|---|---|---|
| control | none | 1 passed |
| mutation 1 (`mixedcount.py`) | `package_cx_lowered = lambda ps: ps["cx"]`, i.e. the raw count is used as "lowered" | FAILED: `assert 99 == (99 + (2 * 3))` (the `lowered` assertion; the synthetic fixture has `cp` = 3) |
| mutation 2 (`mixedimplied.py`) | `lowered` left right, but `implied` recomputed as raw package CX minus (general step minus general plaquette), the original D1 defect | FAILED: `assert 45 == ((99 + (2 * 3)) - (74 - 20))` (the `implied` assertion) |

So both the helper and the subtraction are guarded; the third assertion (`implied != raw-based value`) pins that the two countings differ by $2n_{cp}$ in the fixture. The test also checks the T5 CSV columns (`lowered == 99 + 6`, difference to the general CX) and the sentence "with its `cp` gates lowered to 2 CX each" in the markdown.

## 3. W-a to W-d

| # | new text (location) | judgement |
|---|---|---|
| W-a (T7d, "Why no certificate there"/237 records) | "The Kato-Temple bracket needs $E_R<E_1$, and a subspace that is still short of the ground state can have $E_R-E_0$ larger than the gap; so the condition is the gap relative to the subspace error (tracked by $r_H$), not the gap alone: a cell with a smaller gap can have no empty record if its subspace converges quickly enough." | As asked. True in the data: 2x2 $g^2=4$ $B=1$ (gap $4.2\cdot10^{-2}$) has no empty record while 2x3 $g^2=2$ $B=1$ (gap $1.14\cdot10^{-1}$) has 30. "Tracked by $r_H$" is loose (the residual bounds the error only through the gap), acceptable |
| W-b (twelve against unit codecs) | "...is consistent with this classical post-processing choice (the subspaces are not shown to be nested, 2 records go the other way, and no control was run)." | As asked; agrees with the following sentence "not shown to be an advantage of the 12-qubit encoding itself". The 2 records are the 2x3 $g^2=4$ $B=0$ records of 039 |
| W-c (T3 constructions paragraph) | "...largely reflect which hop construction was used, not necessarily a property of the encoding" | As asked |
| W-d (T5 paragraph) | "(this sharing rests on the identical `construction` strings in the counts files; it was not compared term by term with the package's own per-term counts, which lie outside `results/` and exist only for the smaller lattices)" | Accurate from the renderer's point of view (it reads only `results/`) and the statement that per-term counts exist only for 2x2 and 2x3 is true (`data/enc_compare` has no 2x4 per-term keys). I did the term-by-term comparison myself (section 1: hops 232 and 1480 equal; plaquettes 14 and 886 equal), so the claim holds at 2x2 and 2x3 |

## 4. Diff of this render against my 039 render

`diff -rq` of the two output folders: only `five_encodings_report.md` and `tables/T5_package_baseline.csv` differ; the other 17 files (13 csv, 3 PDFs, provenance) are identical. In the markdown the differing lines are exactly these, nothing else:

| line | what changed |
|---|---|
| 3 | renderer sha256: `14eaf317...` to `863353bc4fcec29befcc7e7adf85ea6a6307da255e3062b0c1315a5b5f1fa223`, which equals `sha256sum scripts/m6_report.py` (the same string appears once in the report) |
| 57 (T3) | W-c: "not a property" to "not necessarily a property" |
| 71 (T5 paragraph) | D1 (counting sentence, 14 / 886 / 66322) and W-d |
| 141 (T7d) | W-a |
| 152 (section 3, package bullet) | D1: package lowered 254 / 2386 / 70238, minus general -44 / +630 / +65868, implied 14 / 886 / 66322, W-d |
| 155 (section 3, twelve bullet) | W-b |
| T5 table (5 lines) and `T5_package_baseline.csv` | new columns (raw, cp, lowered), difference now against the lowered count |

Nothing else changed.

## 5. Mechanical checks

| # | check | expected | got | result |
|---|---|---|---|---|
| 1 | `python scripts/m6_report.py --out scratch/tester/040/out` | 19 files | 19 files | PASS |
| 2 | `--check --out scratch/tester/040/out`, twice | identical | `CHECK PASS: 19 files identical`, both times | PASS |
| 3 | `diff -rq` against `scratch/builder6/report_out` | none | no difference (PDFs included) | PASS |
| 4 | sha256 in the report vs `sha256sum scripts/m6_report.py` | equal | `863353bc...a1fa223` both | PASS |
| 5 | `tests/unit/test_m6_report_script.py` | all pass | 18 passed in 6.1 s | PASS |
| 6 | `tests/unit -m "not slow"` | green | 397 passed in 42 s | PASS |
| 7 | plan section 9 lock commands; `sha256sum -c SHA256SUMS --quiet` (vendor) | no output, rc 0 | no output, rc 0 | PASS |

## 6. Return summary

VERDICT: PASS. D1 fixed: implied package plaquette CX 14 / 886 / 66322 (one counting, lowered, `cp` read from the JSON), package lowered 254 / 2386 / 70238, difference to the general step -44 / +630 / +65868, all recomputed by me; 886 and 14 also equal the package's own per-term file. The new unit test fails on both mixed-counting mutations (monkeypatched) and passes on the real code. W-a to W-d read as asked. Render deterministic (`--check` twice, byte-identical to the builder's), only the D1 and W lines, the sha256 line and the T5 table changed against report 039. Tests: 18 of 18 in the m6 file, 397 passed in `tests/unit -m "not slow"`, failed 0, pending 0, new failures 0. Remaining note (not blocking): the 2x4 package plaquette (66322) can be checked only through the counts file, not term by term.
