# 000 — Read-only inventory of su2qc-skqd and its agent workflow

- Date: 2026-12-09 (written 14:37 UTC)
- Git commit surveyed: `0ec27650` (HEAD of `master` at the start; this file is the only change)
- Prompt in force: the owner's 14-item survey request of 2026-12-09 (read-only; no CI, no QPU/HQC, nothing over 10 min)
- Related: `prompts/LOG.md`, `prompts/ROUTING.md`, `validation/gates.md`, `RUNBOOK.md`, `ci/README.md`,
  `noisy_encodings_skqd_v1/notes/HC-ROUND-LOG.md`, `five_encodings_skqd_v1/notes/STATUS.md`
- Written by: a Claude Code subagent (Opus 5.5). Nothing in the repo was edited, moved or regenerated. The gates of
  item 4 ran in a separate clone outside the repo (`/tmp/claude-1000/s/777463290331/scratchpad/detclone`, HEAD `0ec27650`).

**Words used below.** *Gate*: a script that checks one project milestone and writes `validation/<GATE>.json` with
`"status": "PASS"|"FAIL"`. *Token*: a gate name that Perlmutter's CI is allowed to run. *Subagent*: a separate Claude
model instance with its own instructions file (`.claude/agents/*.md`). *Effort level*: Claude Code's setting for how
much reasoning a model spends (`low … max`). *Hook*: a script Claude Code runs automatically before/after a tool call.
*Skill*: a packaged instruction file invoked as `/name`. *QPU*: quantum processing unit (real IBM hardware, billed in
seconds). *HQC*: Quantinuum's billing unit ("H-system quantum credits"). *Seed*: the integer that fixes a random
number generator. *ARPACK*: the Lanczos eigen-solver behind `scipy.sparse.linalg.eigsh`; without a fixed start vector
(`v0`) it starts from a random vector.

**Report order (owner's rule).** (1) what was asked: the 14 items below; (2) actions: file reads, `git` queries,
`ps`, one `graphify query`, and the E2/E3/CS gates run twice in the scratch clone; (3) meaning: given per item;
(4) problems and assumptions: collected at the end of each item and in section 15.

---

## 1. `~/.claude/CLAUDE.md` (verbatim) and the global Claude Code set-up

### 1.1 `~/.claude/CLAUDE.md`, pasted in full

````markdown
# graphify
- **graphify** (`~/.claude/skills/graphify/SKILL.md`) - any input to knowledge graph. Trigger: `/graphify`
When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

<!-- physics-loop:start -->
# Global rules (Digonto) — loaded in every Claude Code session

## How to report to me (every session, every project)
- Plain English. Define every jargon word the first time you use it (software, tool and physics terms).
- Never invent physics-sounding terms. If a label is your own, say so and explain it.
- Order every report: (1) what was asked, (2) concrete actions taken, (3) what the result means, (4) problems or assumptions.
- All math in LaTeX ($...$ inline, $$...$$ display), never plain-text/unicode math.
- Numbers always come with units, uncertainty/tolerance, and the command or file that produced them.

## Code understanding: graphify first
- If `graphify-out/graph.json` exists, orient with graphify BEFORE grepping or reading many files:
  `graphify query "<question>"`, `graphify explain "<symbol>"`, `graphify path "<A>" "<B>"`,
  `graphify affected "<symbol>"` (what breaks if I change this), `graphify god-nodes` (central code).
- Read raw files only after graphify has oriented you, or to edit/debug specific lines.
- After changing code, run `graphify update .` (local, no API cost) before handing work to another agent.
- Include this rule in every prompt you give a subagent that touches code.

## The physics loop (active when `notes/STATUS.md` exists in the project)
| Role | Who | Model / effort |
|---|---|---|
| coordinator (plans steps, delegates, keeps STATUS, commits) | main session | Opus 5.5, high |
| builder (writes code + unit tests, compiles) | `builder` agent | Sonnet 5.5, high |
| tester (independent verification, benchmarks) | `tester` agent | Sonnet 5.5, high |
| fixer (root-cause debugging) | `fixer` agent | Opus 5.5, high |
| auditor (physics/numerics review at milestones) | `auditor` agent | Opus 5.5, high |
| planner (web research, plans, acceptance tests) | `planner` agent | Fable 5.2, high |
| proposer (compression loop only: proposes candidate circuit programs under `compress/programs/`; never touches source, tests, prompts, reports) | `proposer` agent | Opus 5.5, high |

### Coordinator rules (main session)
- Do not write production code yourself beyond trivial one-line edits; delegate to `builder`.
  Your job: pick the next step, brief agents precisely, read their verdicts, update STATUS, commit.
- Brief agents with file paths, test ids, report paths and the plan section — not pasted file contents.
- You are the only one who edits `notes/STATUS.md`, commits, tags, and runs `acceptance-lock`.

### Shared files (the only memory agents share — keep them current)
- `notes/STATUS.md` — current milestone, step, open failures with attempt counters, next action. Update it after every agent result.
- `prompts/NNN-slug.md` — every plan. `prompts/000-*` is the starter plan from chat. Highest number = the plan in force.
- `reports/tests/`, `reports/benchmarks/`, `reports/fixes/`, `reports/audits/`, `reports/research/` — one numbered report per agent run, in its own folder.
- `docs/METHODS.md` — every numerical method in use, its equations, conventions and source (arXiv ID / DOI / URL).
- `results/` — raw numbers (JSON/CSV/HDF5), each with git commit, parameters, seed, machine.
- `tests/acceptance/mN/` — LOCKED definition of "correct" for milestone N. Only the planner writes it; changes are committed + tagged `acceptance-vN` with `~/.claude/bin/acceptance-lock`.

### Numbering rule (enforced by a hook)
- Every new file in `prompts/` or `reports/<kind>/` is named `NNN-short-slug.md` (3+ digits, lowercase, hyphens).
- Get the path with `~/.claude/bin/next-num <folder> <slug words>` (path is relative to the project root). Numbers are per folder, never reused, never renumbered, files never moved between folders.
- Every report starts with: title, date, git commit (`git rev-parse --short HEAD`), the prompt in force, and links to related reports.

### Build loop
1. Read `notes/STATUS.md` and the plan in force. Pick ONE small step with its done-check (the plan lists, per step, which acceptance test ids it must turn green).
2. Call `builder` with: the step, plan section, conventions to respect, files likely involved, the done-check.
3. Call `tester` (mode `step`) with: the step, files changed, test ids to verify.
4. Tester PASS → commit (`git add -A && git commit -m "<step> (prompts/NNN, reports/tests/NNN)"`), update STATUS, next step.
   Tester FAIL → send the failing report to `builder` to fix; record the attempt in STATUS.

### Escalation — objective triggers, counted in STATUS
Call `fixer` when ANY is true (you may escalate earlier if you can see the bug is subtle):
- the same check has failed after 3 builder attempts;
- 2 tester rounds in a row without fewer failing checks;
- the build/compile is still broken after 2 builder attempts;
- a physics check fails and the builder cannot name the cause after 1 attempt (wrong sign, wrong spectrum, broken symmetry, wrong convergence order).
Fixer FIXED → call `tester`; PASS → commit. Call `planner` when ANY is true:
- `fixer` returned NOT FIXED twice on the same issue;
- `fixer` returned NOT FIXED – METHOD (the numerical method or plan is wrong: unstable, not converging, wrong scaling, infeasible cost);
- the step needs a method that `docs/METHODS.md` does not cover.
After a planner run: `~/.claude/bin/acceptance-lock "<plan path>"`, reset the counters in STATUS, continue from step 1 of the new prompt.

### Stop and ask me (do not continue) when
- a planner plan has failed twice (two planner prompts for the same goal both escalated back);
- any agent believes an acceptance test or tolerance itself is wrong;
- a result contradicts established physics and no bug is found;
- you would need to delete data, rewrite git history, push, or spend cluster allocation not mentioned in the prompt.

### Milestone gate (all must pass, in this order)
1. `tester` mode `full`: acceptance tests of milestones 1..N all PASS, unit tests PASS, `~/.claude/bin/acceptance-check` PASS.
2. `auditor` review of the milestone diff → PASS or PASS WITH NOTES (FAIL sends the blocking issues to `fixer`).
3. `tester` mode `benchmark` (only now — never benchmark wrong code); compare with the previous benchmark report.
4. Commit, `git tag milestone-N`, update STATUS, give me a short report (format above).

### Hard rules for correctness
- Never weaken a test, loosen a tolerance, skip, xfail, or special-case a test input to make it pass. Tolerances change only through the planner, with a written justification.
- Never hard-code expected numbers into source code. Never silently catch exceptions in numerical code.
- Fixed random seeds for every stochastic test; record seeds in results.
- Use float64/complex128 for reference computations; any lower precision must be checked against them.
- When CPU and GPU paths both exist, they must agree within the stated tolerance.
- Every number that leaves the project (plot, table, report) must be traceable to a commit + command + parameters.

### Speed rules
- Fast checks after every edit; full suite at milestone gates; benchmarks only after the audit passes.
- Smallest system size that tests the logic. Long jobs go to the background or Slurm, never block the loop.
- Use graphify instead of reading whole files. Do not re-read files already in context.
- If Claude Code offers to continue (resume) the previous builder agent for the next step in the same area, prefer that over a fresh one — it keeps its context.
<!-- physics-loop:end -->
````

### 1.2 `~/.claude/agents/` (global subagents of the physics loop)

| file | model / effort (frontmatter) | what it does |
|---|---|---|
| `planner.md` | `claude-fable-5-2`, high; has WebSearch/WebFetch | researches methods, writes numbered plan `prompts/NNN-*.md` and the locked acceptance tests |
| `builder.md` | `claude-sonnet-5-5`, high | implements one step + unit tests; does not commit |
| `tester.md` | `claude-sonnet-5-5`, high | independent verification, PASS/FAIL with numbers; never edits source |
| `fixer.md` | `claude-opus-5-5`, high | root-cause debugging when escalation triggers fire |
| `auditor.md` | `claude-opus-5-5`, high | physics/numerics review of a milestone diff; read-only except its report |
| `proposer.md` | `claude-opus-5-5`, high | compression loop only: writes ONE candidate circuit program under `compress/programs/` |

Note: the body text of `planner.md` still says "Fable 5.1" while its frontmatter says `claude-fable-5-2`.

### 1.3 `~/.claude/skills/`

| skill | what it does |
|---|---|
| `graphify/` | builds and queries the code knowledge graph (`graphify query/explain/path/affected`) |
| `kickoff/` | `/kickoff`: scaffolds a physics-loop project (folders, graph, planner run, acceptance lock); `disable-model-invocation: true` (owner-only) |
| `omarchy*` (7 symlinks), `superwhisper` | desktop/OS skills, unrelated to this repo |
| `synced/` (2 bundles) | Anthropic-synced skills (docx, pdf, pptx, xlsx, deep-research, …), unrelated |

### 1.4 `~/.claude/hooks/`

| hook | trigger (from `settings.json`) | what it does |
|---|---|---|
| `session_start.py` | SessionStart (startup/resume/clear/compact) | if `notes/STATUS.md` exists in the project dir: prints STATUS, plan in force, latest reports, acceptance-lock state, and runs `graphify update .` (12 s timeout) |
| `guard.py` | PreToolUse on Edit/Write/MultiEdit/NotebookEdit/Bash | **only if `notes/STATUS.md` exists in the project root**: blocks writes to `tests/acceptance/` except by `planner`, restricts each role's write folders, enforces `NNN-slug.md` names in `prompts/` and `reports/<kind>/`; fails open on error |
| `graphify hook-guard search` / `read` (inline commands) | PreToolUse on Bash/Grep and Read/Glob | graphify's own reminder to query the graph first |

**Finding:** the repo root has no `notes/STATUS.md`, so in a session opened at `/home/digimonk/Projects/su2qc-skqd` the
guard and the session hook are **inactive**. They act only when Claude Code is opened inside
`five_encodings_skqd_v1/` or `ladder_2x5_2x6_v1/` (the two folders with `notes/STATUS.md`).

### 1.5 `~/.claude/bin/`

| script | what it does |
|---|---|
| `acceptance-check` | PASS iff `tests/acceptance/` is byte-identical to the newest `acceptance-vN` tag |
| `acceptance-lock "<reason>"` | commits `tests/acceptance`, `prompts`, `reports/research`, `docs/METHODS.md` and creates tag `acceptance-v(N+1)` |
| `next-num <folder> [slug]` | prints the next free `NNN-slug.md` path in a folder |

The sub-studies use their own tag names (`fenc-acceptance-v1..v4`, `l56-acceptance-v1` pending); `five_encodings_skqd_v1/notes/STATUS.md`
says the global `acceptance-lock/check` "do not fit this subfolder".

### 1.6 Settings (secrets: none found; summarised)

- `~/.claude/settings.json`: env `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1`; default model `opus`; per-model effort
  `high` for Sonnet 5.5, Opus 5.5, Fable 5.2; `defaultMode: auto`; `skipDangerousModePermissionPrompt: true`;
  allow-list (git read/add/commit/tag, python, pytest, conda/mamba run, make, nvcc, graphify, `~/.claude/bin/*`,
  WebSearch, WebFetch on ~30 science/doc domains); **deny** `rm -rf *`, `git reset --hard*`, `git push --force*`/`-f*`,
  `git clean *`, `git tag -d/--delete`; **ask** `git push*`, `sbatch *`, `scancel *`; the hooks of 1.4; an `autoMode`
  environment block (no secrets). No `~/.claude/settings.local.json` exists.
- `su2qc-skqd/.claude/settings.json`: allow python/pytest/git add/commit/push/log/diff/status; `effortLevel: high`.
- `su2qc-skqd/.claude/settings.local.json`: allow `scripts/ci_request.sh *`, `scripts/ci_check.sh`, git pull/fetch/merge,
  `sleep`; **deny** `ssh`, `sshproxy`, `scp`, `rsync`, `Read(~/.ssh/**)`, `Edit(ci/poll.sh)`, `Edit(ci/status.json)`;
  `defaultMode: acceptEdits`.
- Project subagents in `su2qc-skqd/.claude/agents/`: `planner-fable` (Fable 5.2 in the working tree, 5.1 at HEAD; high),
  `executor-opus` (Opus 5.5 high), `reviewer-opus` (opus, medium, read-only tools), `runner-sonnet` (sonnet, low, no
  Edit/Write tool), `scribe-haiku` (haiku, low), `genie-opus` (Opus 5.5 high, WebSearch, self-directed compression study).
  Project skill: `.claude/skills/gate/SKILL.md` (`/gate <G>`). Project agent memory: `.claude/agent-memory/{executor-opus,
  planner-fable,reviewer-opus,genie-opus}/` (gitignored, 62 notes). Owner auto-memory:
  `~/.claude/projects/-home-digimonk-Projects-su2qc-skqd/memory/` (10 notes).

---

## 2. Workflows: step tables

"done by" = script / LLM (which agent) / owner. "how checked" = what decides that the step is done.

### 2.1 Main package: prompt chain `prompts/NN_*.md` + `scripts/run_gate.py`

| step | done by | inputs | outputs | how it is checked |
|---|---|---|---|---|
| 1. Plan the step / rule on a blocked gate | LLM `planner-fable` (Fable, high; max for blocked gates) | `prompts/LOG.md`, `validation/*.json`, `validation/BLOCKED.md`, owner instruction, manual | `prompts/NN_*.md`, often `reports/*_ruling_*.md`, `scratch/planner/*` | prose; executor STOP clauses written into the prompt |
| 2. Owner decision / signature | owner | planner's decision list | `data/owner_decision_*.md`, `proposal/amendment_01_*.md`, `data/H0_replan_owner_decisions.md` | prose; one parser reads it (`scripts/gate_CV.py` reads OD1–OD4 SIGNED/UNSIGNED) |
| 3. Implement | LLM `executor-opus` (Opus 5.5 high) | the prompt | `src/skqd/*`, `scripts/gate_*.py`, `tests/test_*.py` | `pytest -q tests`, `scripts/check_package.py` |
| 4. Run the gate | script `scripts/run_gate.py G` (by `runner-sonnet` or the session) | `scripts/gate_G.py` or `laptop_G_*.py` or `gate_tokens.json` entry; `data/` | `validation/G.json`, `reports/G*.md`; on FAIL `validation/BLOCKED.md` | `"status"` read back from the JSON by `run_gate.py` |
| 5. Review | LLM `reviewer-opus` (medium) | JSON, report, code | review notes (recorded in `prompts/LOG.md`) | prose |
| 6. Commit / push | script `run_gate.py G --push` (only on PASS) or the session | working tree | commit on `master` | code: push branch only when status PASS and exit 0 |
| 7. Status tables | script `scripts/update_status.py` (by `scribe-haiku`) | `validation/*.json` | `validation/gates.md`, `reports/PROJECT_STATUS.md` | generated (last regenerated 2026-10-21 15:22 UTC) |
| 8. Log | LLM (executor/planner) | outcome | row in `prompts/LOG.md` | prose (3 rows are duplicated, see item 8) |
| 9. Hardware submission (QPU gates only) | script `scripts/h0_submit.py` / `gate_K1_2x3_fpilot.py` + owner go | committed preregistration, live calibration | `data/hardware/<G>_<backend>/` | code: `--max-qpu-seconds` cap (default 120), calibration fingerprint rule D9 |
| 10. GitHub Actions | script `.github/workflows/ci.yml` | each push | artifacts | `check_package.py`, pytest, E1, E2, E3, S1 `--quick` on Python 3.11 |

### 2.2 Campaign 33 tokens (Perlmutter CI)

| step | done by | inputs | outputs | how it is checked |
|---|---|---|---|---|
| 1. Plan + re-rulings | LLM planner-fable | prompts/33, 33a–33f | prompts | prose |
| 2. Build driver and tokens | LLM executor-opus | prompt | `scripts/campaign33.py`, `src/skqd/campaign33/*`, `scripts/gate_tokens.json` (62 tokens), `ci/allowed_jobs.campaign33`, `ci/parts/*.json` | tests `tests/test_campaign33_*.py`; laptop `--dry-run` → `validation/dryrun/<T>.json` |
| 3. Install allowlist on Perlmutter | owner (by hand on NERSC) | `ci/allowed_jobs.*` | `~/skqd-ci/allowed_jobs` | Perlmutter refuses unknown tokens (`ci/poll.sh:62-67`) |
| 4. Request | script `scripts/ci_request.sh T` (called by an LLM session) | token | commit + push of `ci/requests/NNN-T.txt` | prose rules (no pending duplicate, ≤3 in a row without PASS) |
| 5. Run | script on Perlmutter: `ci/poll.sh`/`poll_concurrent.sh` (cron :07) → `jobs/gate.sbatch` → `run_gate.py T` | snapshot of the requested commit | `validation/T.json`, `validation/ci_gate_T.json`, `reports/T.md`, `reports/ci-<jobid>.out`, `ci/status/T.json` (pushed by `skqd-ci`) | token's structural S1–S6 + physics P1–P17 criteria |
| 6. Check | script `scripts/ci_check.sh` | `ci/status*` | exit 0/2/3 | code |
| 7. Re-size / decide | scripts `campaign33_resize.py`, `campaign33_c2_decide.py` | token JSONs | `data/campaign33/*` | criteria in the scripts |
| 8. Assemble + report | script `campaign33.py --stage assemble`, `campaign33_aer_report.py` | token JSONs | `validation/C33_campaign.json` (FAIL), `validation/C33_*.json`, `reports/C33_campaign_report.md` | status field |

### 2.3 `five_encodings_skqd_v1` (physics loop of `~/.claude/CLAUDE.md`)

| step | done by | inputs | outputs | how it is checked |
|---|---|---|---|---|
| 1. Kickoff, plan, acceptance tests | LLM `planner` (Fable) + owner approval in chat | `prompts/001` | `prompts/002–006`, `tests/acceptance/m1..m8`, `docs/METHODS.md`, tags `fenc-acceptance-v1..v4` | lock tag; guard hook when the session is opened in this folder |
| 2. Pick step, update STATUS, commit | LLM coordinator (main session) | STATUS, plan | `notes/STATUS.md`, commits | prose |
| 3. Build | LLM `builder` (Sonnet) | step brief | `src/fenc/*`, unit tests | unit tests |
| 4. Verify | LLM `tester` (Sonnet) | step, test ids | `reports/tests/NNN-*.md` (070 reports) | acceptance tests |
| 5. Escalate | LLM `fixer` / `planner` | failing reports | `reports/fixes/`, new prompt | counters in STATUS |
| 6. Milestone gate | LLM tester (full) → `auditor` → tester (benchmark) | milestone diff | `reports/audits/001–007`, `reports/benchmarks/001–007`, tag `fenc-milestone-N` | PASS / PASS WITH NOTES |
| 7. Compression loop (M7) | LLM `proposer` + script evaluator | briefs (`src/fenc/compress/brief.py`) | `compress/programs/*`, archive | deterministic evaluator |
| 8. Final report | script `scripts/m6_report.py --with-m7 --check` | `results/*` | `results/report/five_encodings_report.md` | `--check` re-derives numbers |
| state | M8 closed 2026-11-19; prompts/006 (diagonal compression check) unfinished since 2026-11-22 | | | |

### 2.4 `noisy_encodings_skqd_v1` (workstreams A–G, H, HC)

| step / workstream | done by | inputs | outputs | how it is checked |
|---|---|---|---|---|
| P0 inventory, timing | LLM executor + scripts `p0_*.py` | compressed circuits of 4 encodings | `results/phase0/*.json`, `reports/000` | report |
| A noisy SKQD statistics | scripts `a_shot_plan.py`, `a_queue.py`, `a_validate.py` (executor) | circuits, device specs | `results/plan/shot_plan.json`, `results/campaign/*`, `reports/002` | `a_validate.py`, tester `reports/007` |
| B1 IBM/IonQ packages, B2 Quantinuum | scripts `b1_*.py`, `b2_*.py` (executors) | circuits, pricing | `packages/{ibm,ionq,quantinuum}/…`, manifests, `reports/003/004` | noiseless/noisy package tests; `submit.py` dry run |
| C/E Perlmutter CPU packages | scripts `c_parts.py`, `c_export.py`, `c_bitcheck.py`, `e_*.py` | parts | `perlmutter/cells`, parts files | canary bit-for-bit check (`perlmutter/bitcheck/`) |
| D device-noise queue (desktop) | script `d_queue.py` (+ coordinator restarts) | queue plan | `results/d/*` chunks | `d_validate.py`, chunk existence |
| F physics | script `f_physics.py` | A/E samples | `results/f/physics*.json` | combined-sd comparison |
| G autopilot (`skqd-auto`) | script on Perlmutter `g_autopilot.py` (scrontab :13/:43) + desktop `g_fetch.py` timer | `perlmutter/auto/requests.json` on master (owner-approved commits) | branch `perlmutter-results` (tarballs + `status.json`); merged by `c_merge.py` | sha256 allowlist of sbatch, node-hour limits on Perlmutter; merge refuses conflicts |
| H VQE (H1–H9) | LLM planner (`notes/PLAN-H-vqe.md`), executors, tester | ansatz, circuits | `src/h_ansatz.py`, `results/h/*`, `reports/012-vqe.md` (generated by `h_report.py`, 1301 numbers checked) | V3–V7, N1–N7 criteria; tester H9 |
| HC compression loop (HC0–HC11) | LLM planner (`notes/PLAN-HC-vqe-compression.md` + A1, A2), executor, `proposer` (≤60 calls), coordinator | H3 circuits | `compress_h/programs`, `compress_h/archive/*/index.json`, `compress_h/levels/round-NN.md`, `results/hc/*`, Lean `lean/CompressVqe` | evaluator X1–X4 exactness, assembly, A6; `lake build`; HC8 P1–P5; tester HC10 |
| HC round mechanics | `hc_brief.py` → proposer program → `hc_round.py --round N` → archive → level file → `HC-ROUND-LOG.md` | | | `hc_archive.check` |

### 2.5 `*_compression_using_ai_v1` (genie-opus study; code in the 2x4 folder, data split per lattice)

| step | done by | inputs | outputs | how it is checked |
|---|---|---|---|---|
| Phase 1 study | LLM `genie-opus` | papers in `~/Documents/QC_Papers/circuit_optimization_through_claude/` | `reports/001`, `notes/001` | owner review |
| Phase 2 go | owner | `notes/001` | `notes/002-owner-answers-phase2-go.md` | — |
| Loop iterations it1–it6 | genie-opus + scripts `loop_select.py` | proposals (`src/c2x4/proposals.py`) | `data/archive_it1..6.json` | evaluator `src/c2x4/evaluate.py` |
| Verification | scripts `eval_family.py`, `certify_family.py` (MILP), `verify_aer_family.py` | families | `data/families/*` | exactness/prune tolerance τ = 1e-15 |
| Proofs | genie-opus, `lake build` | `lean/Compress2x4/*.lean` (48 statements) | build | Lean kernel |
| Freeze, native exports, noise harness | scripts `freeze_family.py`, `native_family.py`, `noise/scripts/*` | | `compressed_circuit_llm_2x{2,3,4}_class{A,B}[_v1/_v2]` | `reviewer-opus` independent 28-qubit check |
| Decisions | owner | | `notes/008-owner-decisions-C1-C6.md` | — |

Smaller studies, same pattern (executor + scripts, no gate status): `ladder_2x5_2x6_v1` (M0–M2 done, auditor owed),
`compressed_noiseless_v1` (reports 001–002), `aer_readback_bug_v1` (report 001, reproducer), `gpu_env_v1` (report 001).

---

## 3. Gates and tokens

Common to every row: output `validation/<G>.json` + `reports/<G>*.md`; command `python scripts/run_gate.py <G>` unless
stated. "seeds" = integer seed literals found in the script by a regex (`default_rng(N)`, `seed=N`, `SEED…=N`); "–" =
none found (deterministic, or seeds passed from another module). Runtime = `runtime_s` of the committed JSON, on the
machine named (laptop i7-8750H unless said). Env names: `coding` = conda env (qiskit 2.5.2, aer 0.17.2, numpy 2.5.x);
`skqd` = Perlmutter conda env (qiskit 1.4.3 + qiskit-aer-gpu 0.15.1); `q-venv` = `~/.local/share/su2qc-quantinuum/venv`
(pytket; laptop only — **not present on the desktop**).

| gate | script (+args) | env / machine | runtime | seeds | main inputs | cost | prerequisites | status |
|---|---|---|---|---|---|---|---|---|
| E1 | `gate_E1.py` | coding / any CPU (also GitHub Actions) | 427 s | – | `src/skqd` (built in-process) | free | none | PASS |
| E2 | `gate_E2.py` | coding / any CPU | 15 s (4 s desktop) | 20260914 | src | free | none | PASS |
| E3 | `gate_E3.py` | coding / any CPU | 36 s (13 s desktop) | – (ARPACK random start) | src; **writes `data/references.json`** | free | none | PASS |
| S1 | `gate_S1.py [--quick]` | coding / any CPU | 223 s | 20260914 | src, `data/references.json` | free | E3 | PASS |
| CS | `report_circuit_structure.py` | coding / any CPU | 4 s | 3 | src | free | none | PASS |
| L2 | `laptop_L2_qiskit_check.py` | coding / laptop | 8 s | – | src | free | qiskit | PASS |
| L3 | `laptop_L3_cz_counts.py` | coding / laptop | 14 s | – | src | free | qiskit | FAIL (expected) |
| L4 | `laptop_L4_aer_noise.py` | coding laptop; PASS run on a GPU (job 58741899) | 677 s | 11, 7 | src | free / GPU | qiskit-aer | PASS |
| L5 | `laptop_L5_cudaq_check.py` | coding (cudaq `qpp-cpu`) | 3 s | 3 | src | free | cudaq | PASS |
| S2 | `gate_S2.py` | coding / laptop | 436 s | `--seed` arg | src | free | L3 | FAIL (cost) |
| S2D, S2D_idle | `gate_S2D.py`, `gate_S2D_idle.py` | coding / laptop | 213 s, 406 s | 11, 7 | FakeFez snapshot | free | S2 | FAIL |
| L4_fez | (L4 with FakeFez; script not resolved by name) | coding / laptop | 450 s | – | FakeFez | free | L4 | PASS |
| S3 | `gate_S3.py` (`s3_device_model.py`) | skqd / Perlmutter GPU (`ci_gate_S3.json`) | 248 s | 7 | frozen circuits | CI slot | S2D | PASS (calibration only) |
| S3_smoke | `s3_device_model.py` | coding / laptop | 295 s | 7 | | free | | FAIL |
| H0P, H0P_rehearsal, H0P_repro, H0P_ibm_fez | `gate_H0P.py` | coding / laptop | 1179 / 175 / 1741 / 319 s | 7 | `data/hardware/H0_prep`, calibration (FakeFez or live ibm_fez read) | free (live read needs IBM account) | frozen circuits | PASS |
| H0_dryrun | `gate_H0.py --counts data/hardware/H0_dryrun/counts --out H0_dryrun` | coding | 10 s | – | dry-run counts | free | H0P | PASS |
| H0_canary | (canary assemble in `gate_H0.py`/`h0_submit.py`) | coding + IBM | 11 s | – | ibm_fez job | **QPU 2.0 s** | owner go, D9 | FAIL |
| H0_diag (+_dryrun) | `gate_H0_diag.py` | coding + IBM | 1 s | – | 4 ibm_fez jobs | **QPU 15.0 s** | prereg | FAIL |
| H0_model | `gate_H0_model.py` | coding | 2 s | 11 | hardware counts | free | H0_diag | PASS |
| S2_2x4 (+ `ci_gate_S2_2x4`) | `gate_S2_2x4.py` | coding laptop + Perlmutter GPU for C6 | 0 s (assembly) | 7 | `data/S2_2x4/*` | CI slot | E3 | PASS |
| S2D_levers | `gate_S2D_levers.py` | coding / laptop | 489 s | 11, 7, 8 | kingston metadata (free read) | free | | PASS |
| H0_kpilot (+_dryrun) | `gate_H0_kpilot.py` | coding + IBM | 450 s | 10000, 11 | ibm_kingston job | **QPU 12.0 s billed** | prereg, D9 | FAIL |
| H0_ddtest (+_dryrun) | `gate_H0_ddtest.py` | coding + IBM | 601 s | 10000 | kingston job | **QPU ~20 s billed** | prereg | PASS |
| H0_2x2 (+_dryrun) | `gate_H0_2x2.py --stage assemble …` | coding + IBM | 444 s | (P9 random seeds 23..222) | 4 kingston jobs | **QPU 53.0 s billed** | owner decision 2026-10-02 | PASS |
| H0_ddrep (+_dryrun) | `gate_H0_ddrep.py` | coding + IBM | 422 s | 2000 | kingston job | **QPU 37.0 s billed** | owner decision 2026-10-06 A | PASS |
| K0_2x3_2x4 | `gate_K0_2x3_2x4.py [--live]` | coding | 943 s | – | kingston record | free | | PASS |
| K1_2x3_fpilot (+_dryrun) | `gate_K1_2x3_fpilot.py` | coding + IBM | 422 s | 11, 7 | kingston job | **QPU 188.0 s billed** | owner decision 2026-10-05 | PASS |
| Q0P_2x3, Q0P_2x3_plan, Q0P_2x2, Q0P_2x4 | `gate_Q0P_2x3.py --stage …` | q-venv / laptop | 926 / 781 / 68 / 6228 s | 7 | IR circuits | free (0 HQC) | pytket venv | PASS / PASS / PASS / FAIL (by construction) |
| CF_traj, CF_estimator_2x2_info | `gate_CF_traj.py`, `cf_estimator_information.py` | coding | 1201 / 4 s | 11, 2000 | frozen 2x3 circuits | free | | PASS |
| CV_2x3_plan, CV_2x2_info, CV_2x4_plan | `gate_CV.py --source … / --lattice 4 --stage assemble` | coding | 679 / 14 / 441 s | 20260914, 1, 2; baselines 23..222 | plan JSON, hardware counts | free | owner OD1–OD4 SIGNED (2x4) | PASS |
| ENC_compare | `gate_ENC_compare.py` | coding | 2787 s | 7 | | free | | PASS |
| QN_2x2, QN_2x4, QEMU_*, QH_*, QSC_prepared | `quantinuum_lattice_tests.py --lattice … --tier …` | coding / pecos venv / selene venv (laptop) | 18924 s (QN_2x2) / ≤ seconds | – | native circuits | free | venvs; Nexus login for QSC | PASS / infeasible / not attempted / prepared |
| QV_2x4_01..08 | `quantinuum_lattice_tests.py --lattice 4 --tier gpu-verify --slot NN` | skqd / Perlmutter 1 GPU | ≤ 60 min walltime | – | `ci/parts/QV_2x4_NN.json` | CI slot | allowlist `ci/allowed_jobs.q35` | 01–04 PASS, 05 FAIL (telemetry criterion; Slurm FAILED), 06–08 not run |
| SKQD_2x4 | (assembled from QV slots 02–04) | coding | 256 s | – | GPU samples | free | QV 02–04 | PASS |
| C1_IDEAL, C2_*, C3_*, C4_* (55 tokens) | `campaign33.py --token T` | skqd (C3_LE: `skqd-pecos`, C3_SEL: `skqd-selene`, neither exists on Perlmutter per `ci/README.md`) / Perlmutter 1 GPU | 12–55 min estimates (`gate_tokens.json`) | `33_000_000 + 1e5 × token index` (`src/skqd/campaign33/tokens.py:23,106`) | frozen circuits, parts | CI slot | allowlist, owner install | see `validation/C*.json` (C2_KCHK FAIL, C4_FCELLS_A FAIL, C4_CF FAIL, C4_PART_02/04 FAIL, C33_campaign FAIL) |
| H0, H1, H2, P1, M1 | `gate_H0.py` (H0); others not found | QPU / laptop / GPU | – | – | – | QPU / HQC | budgets | open |

Sub-study drivers (no gate status; numbers are not package results):

| driver | env / machine | runtime | seeds | outputs | cost |
|---|---|---|---|---|---|
| `five_encodings_skqd_v1/scripts/m*_*.py`, tests via `vendor/…/tools/pytest-safe` | coding, cores 9-17 | minutes–hours | fixed start vector in `src/fenc/skqd_run.py:167` | `results/*`, `reports/tests/*` | free |
| `noisy_encodings_skqd_v1/scripts/{a,d,e,h}_queue.py`, `hc_round.py` | coding, `systemd-run` scopes with MemoryMax | hours (HC round ≈ 75–100 core-hours) | `SEED_BASE` 20261202 (`src/h_ansatz.py:54`, `src/h_spsa.py:48`), 20261203 (`src/hc_units.py:68`) | `results/*`, `compress_h/*` | free |
| `noisy_encodings_skqd_v1/perlmutter/sbatch/{noisy_cpu,dupflux_cpu,h_vqe_cpu}.sbatch` via skqd-auto | Perlmutter CPU, QOS regular | 0.3–4 node-hours | parts files | `perlmutter-results` branch | Perlmutter allocation |
| `noisy_encodings_skqd_v1/packages/*/submit.py` | `qpu-ionq` / `qpu-quantinuum` / coding | – | – | dry-run records | dry run free; `--submit` needs `--max-usd` |
| `ladder_2x5_2x6_v1/scripts/m1_*.py`, `m2_*.py` | coding, cores 9-11,13-17 | up to 164 CPU-h (2x6 full check) | – | `results/m1,m2` | free |
| `compressed_noiseless_v1/scripts/*`, `gpu_env_v1/scripts/*` | coding, `skqd-gpu` (desktop RTX 3070) | – | – | reports 001–002 | free |
| `2x4_compression_using_ai_v1/scripts/*` | coding, q-venv for native checks, Lean 4.35 | – | – | `data/*`, families | free |

Problems: `validation/gates.md` was last generated 2026-10-21 and omits 84 newer/auxiliary JSONs (C1–C4 tokens,
QV_2x4_02–05, SKQD_2x4, dry runs). The "machine" column of gates.md says "desktop GPU" for S3 although the PASS
record is a Perlmutter CI file. Several gates (L4_fez, H0P_ibm_fez, H0P_rehearsal, H0_canary) have no script named after
them; the exact producing command is in their report headers, not resolved here.

---

## 4. Determinism test

**Action.** In the clone `/tmp/claude-1000/s/777463290331/scratchpad/detclone` (HEAD `0ec27650`), env `coding`
(Python 3.12.16, numpy 2.5.4, scipy 1.18.1), pinned `taskset -c 5-15`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, 3 GiB memory
cap: `scripts/gate_E2.py`, `scripts/gate_E3.py`, `scripts/report_circuit_structure.py` (CS), each twice. All six
exited 0 with PASS. Wall times: E2 4 s / 4 s, E3 13 s / 12 s, CS 2 s / 3 s. The JSONs were compared after dropping
the top-level `runtime_s` and `environment` keys (the latter holds the timestamp).

**Result.**

| gate | keys differing run 1 vs run 2 | what differs |
|---|---|---|
| E2 | 0 | identical |
| CS | 0 | identical |
| E3 | 27 | 5 are `data/build_time_s/*` (wall-clock timings: a runtime key nested inside `data`); 22 are physics floats, all at 2x4: `data/references/2x4\|g2=4.0\|2B=0/{W, dt, emax, PR, energies[0..5]}`, the same for `2B=2`, and `data/derived/2x4\|g2={2,4}/{D0, MB}`; largest relative difference 1.8e-14 |

Every criterion string and every PASS flag is identical between the two E3 runs. Against the committed copies
(cloud/laptop, Python 3.12.14 / 3.11.15, numpy 2.5.2 / 2.4.4): E2 identical; E3 120 float keys differ, largest relative
difference 4.6e-13; CS differs in one round-off value (3.97e-16 vs 4.01e-16, the "structured vs dense" maximum error,
threshold 1e-12). E3 also rewrites the tracked input `data/references.json` (116 float keys differ from the committed copy),
which other gates read.

**Cause of the E3 variation (identified):** `src/skqd/exact.py:74` `spl.eigsh(h, k=kk, which="SA", tol=1e-10)` and
`:77` `spl.eigsh(h, k=1, which="LA", tol=1e-8)` pass no `v0`, so ARPACK starts from a random vector each run; only the
2x4 sectors (large enough to use Lanczos) are affected. `five_encodings_skqd_v1` already flagged and fixed the same
pattern in its own code (audit 001 N1; `src/fenc/skqd_run.py:167` uses a fixed start vector), and
`src/skqd/selected_ci.py:52` passes `v0=np.ones(...)`.

**Known sources of run-to-run variation (file:line).**

| source | where | effect |
|---|---|---|
| ARPACK random start vector | `src/skqd/exact.py:74`, `:77`; `noisy_encodings_skqd_v1/src/h_ansatz.py:265` | last-digit (≤1e-13 relative) eigenvalue noise; measured above |
| Unseeded transpile and Aer sampling | `scripts/ci_smoke.py:46`, `:81` (`transpile(qc, sim)`, `sim.run(...)` without seeds) | smoke counts differ per run (smoke only) |
| Aer per-shot seeding `seed_simulator + j` | noted in `prompts/LOG.md` row 31 (H0_model work, commit a045bd8); executor memory `env_aer_seed_reproducibility.md` | consecutive seeds share trajectories: runs with nearby seeds are not independent |
| Aer GPU vs CPU / cache blocking | `aer_readback_bug_v1/reports/001-aer-save-amplitudes-blocking.md`; RUNBOOK rule (Aer 0.15.1 and 0.17.2) | `save_amplitudes` wrong under blocking with ≥3-cycles; GPU-vs-GPU inconsistency z ≈ 5 reported in LOG row 96 (prompts/33f R5) |
| Time-budgeted sampling | `src/skqd/campaign33/sampling.py:168-188` (deadline, rate probes) | number of shots completed depends on machine speed |
| Thread counts | not pinned in most gate scripts (17 lines set threads in `src/`+`scripts/`); `jobs/gate.sbatch` sets them to `SLURM_CPUS_PER_TASK`; C2_KCHK run 2 ran on 1 thread because `srun` lacked `--cpus-per-task` (LOG row 93) | floating-point summation order, wall time |
| Unsorted file globbing when merging parts | `src/skqd/campaign33/assemble.py:81`, `:99` | merge order follows the filesystem (affects float sums only) |
| Process pools | `scripts/{campaign33_freeze,gate_S2D_levers,enc_assignment_search,quantinuum_build_circuits,quantinuum_verify_k5,gate_Q0P_2x3}.py`, `noisy_encodings_skqd_v1/scripts/{a_*,e_*,b2_noisy,h_noiseless}.py`, `src/hc_evaluate.py` | ordering if results are not sorted (not verified per file) |
| Live calibration data | IBM backend properties (`scripts/h0_backends.py` `calibration_fingerprint`) | predictions change with every recalibration (handled by rule D9) |
| Wall-clock keys in data | `scripts/gate_E3.py:46-54` (`data/build_time_s`) and the `runtime_s`/`environment` blocks of every gate | always differ |
| dict order | Python dicts keep insertion order; no `for … in set(...)` iteration that feeds outputs was found in `src/skqd` (`set()` only for membership tests: `hardware.py:167`, `reference_sim.py:126`) | none found |
| Transpiler seeds | seeded everywhere checked (`circuits_qiskit.py:112,207`, `h0_build_circuits.py:169,227`, `gate_S2.py:362`, `s3_device_model.py:295` (7), `h0_kpilot_circuits.py:628`, `laptop_L4_aer_noise.py:247`) except `ci_smoke.py` | — |

---

## 5. Environments, lock files, hard-coded paths

**Env files in the repo:** `env/coding.yml`, `env/latex.yml`, `env/su2-quantinuum.yml`, `env/su2qc-jepa.yml`,
`env/su2qc-{quantinuum,qiskit143,pecos,selene}-venv-requirements.txt`, `env/graphify-venv-requirements.txt`,
`gpu_env_v1/env/skqd-gpu.yml` + `skqd-gpu-pip-freeze.txt` + `install_skqd_gpu.sh`, `requirements.txt` (numpy, scipy,
unpinned), `requirements-laptop.txt` (unpinned), `pyproject.toml`, `jobs/env/{C3_LE,C3_SEL}` (env name per token),
Lean: `2x4_compression_using_ai_v1/lean/{lean-toolchain,lakefile.toml,lake-manifest.json}` and the same in
`noisy_encodings_skqd_v1/lean/` (toolchain `leanprover/lean4:v4.35.0`), `five_encodings_skqd_v1/vendor/…/pyproject.toml`,
`data/campaign33/aer_gpu_kraus_report/environment/*`. **There is no hash-pinned lock file** (no conda-lock, no
`pip --require-hashes`); the `.yml` files were exported with `--no-builds`.

**What runs where (desktop `omnicommander`, envs under `~/miniforge3/envs`, measured with `pip list`):**

| env | key versions | used for |
|---|---|---|
| `coding` | Python 3.12.16, qiskit 2.5.2, qiskit-aer 0.17.2, qiskit-ibm-runtime 0.49.0, cudaq 0.15.1, numpy 2.5.4, scipy 1.18.1 | every package gate, sub-study drivers, IBM submission |
| `skqd-gpu` | Python 3.12.14, qiskit 1.4.3, qiskit-aer-gpu 0.15.1 | desktop RTX 3070 GPU twin of the Perlmutter `skqd` env |
| `qpu-quantinuum` | pytket 2.18.5, pytket-quantinuum 0.59.3, qnexus 0.52.0, qiskit 2.5.2 | noisy_encodings Quantinuum packages |
| `qpu-ionq` | qiskit 2.6.2, qiskit-aer 0.18.4, qiskit-ionq 1.1.1 | noisy_encodings IonQ package |
| `su2qc-jepa` | qnexus 0.51.2, pytket 2.18.5 | Nexus client (`qnx login`) |
| `latex`, `su2-quantinuum` | Tectonic; pytket 1.23 / qiskit 0.45 (reference only) | paper builds; legacy |
| Perlmutter `skqd` (not inspected; from docs) | qiskit 1.4.3 + aer-gpu 0.15.1 | CI tokens |
| GitHub Actions | Python 3.11, `requirements.txt` | E1/E2/E3/S1 --quick |

Venvs named in `env/README.md` (`~/.local/share/su2qc-{quantinuum,qiskit143,pecos,selene}/venv`, `~/.local/share/graphify/venv`)
**do not exist on this desktop**; graphify is installed as a `uv` tool (`~/.local/share/uv/tools/graphifyy`). The README's
recreate commands use `~/anaconda3`, but the desktop has `~/miniforge3`.

**Hard-coded machine paths in tracked files** (`git ls-files | xargs grep -c`):

| folder | `/home/digimonk` occurrences | files |
|---|---|---|
| five_encodings_skqd_v1 | 12733 | 1496 |
| noisy_encodings_skqd_v1 | 4169 | 189 |
| 2x4_compression_using_ai_v1 | 2676 | 1586 |
| 2x3_compression_using_ai_v1 | 2486 | 1370 |
| 2x2_compression_using_ai_v1 | 521 | 282 |
| data | 220 | 87 |
| validation | 152 | 15 |
| scratch | 31 | 14 |
| explain | 31 | 10 |
| reports | 15 | 11 |
| aer_readback_bug_v1 | 6 | 6 |
| scripts | 4 | 4 |
| .claude | 1 | 1 |
| **total** | **23417** | **5071** |

Other patterns (whole repo, tracked): `/home/conda` 1238 occurrences (Perlmutter-container or CI environment records),
`/home/digonto` 20, `/global/homes` 468 in 67 files (Perlmutter home paths), `$SCRATCH|/pscratch` 211 in 115,
`~/Projects` 40 in 25, `miniforge3|anaconda3` 11460 in 3715, `/tmp/` 2617 in 1240. **Load-bearing ones in code:**
`scripts/gate_CF_traj.py:75`, `scripts/gate_Q0P_2x3.py:58`, `scripts/quantinuum_stack_check.py:27`,
`scripts/quantinuum_lattice_tests.py:70` set `CODING_PY = "/home/digimonk/anaconda3/envs/coding/bin/python"`, a path
that does not exist on the desktop (miniforge3). Most other occurrences are provenance records inside JSON.

---

## 6. "never / must / only" rules: enforced by code or prose only

| # | rule (source) | enforcement |
|---|---|---|
| 1 | A gate passes only when its script writes `"status": "PASS"` (CLAUDE.md, RUNBOOK 1) | code, partly: `scripts/run_gate.py` reads the status and pushes only on PASS; claims in prose are not checked |
| 2 | Numbers in prose only from `validation/*.json` / `data/*.json`; never type a number by hand (CLAUDE.md, RUNBOOK 2) | prose; partial generators: `src/skqd/report.py` writers, `noisy_encodings_skqd_v1/scripts/h_report.py` (1301-number check), `five_encodings…/scripts/m6_report.py --check` |
| 3 | Conventions fixed; never change without re-running E1–E3 (CLAUDE.md 2, RUNBOOK 4) | prose; `tests/test_su2.py` etc. and E1–E3 test them numerically, nothing forces the re-run |
| 4 | Manual Tables 1–4 reproduced; disagreement is a bug (CLAUDE.md 3) | code: expected values are criteria inside `gate_E2.py` (TABLE2) and `gate_E3.py`; GitHub Actions runs them per push |
| 5 | 30-minute rule (CLAUDE.md 4, RUNBOOK 5) | code, partly: `run_gate.py --timeout` default **3600 s**, not 1800 |
| 6 | Commit after every gate; push on PASS (CLAUDE.md 5) | code optional (`--push` flag); prose |
| 7 | Model routing: planner decides, executors implement, runners/reviewers run, scribe formats (CLAUDE.md 6, ROUTING) | config: model/effort/tools in `.claude/agents/*.md` frontmatter (Claude Code); prose for when to call whom |
| 8 | Fable at high by default, max only for blocked gates (CLAUDE.md 6, ROUTING 1) | config (`effort: high`); prose for max |
| 9 | Every step starts with a planner prompt; executors append to LOG (CLAUDE.md 7, ROUTING 6) | prose |
| 10 | The graph is navigation, never evidence (CLAUDE.md) | prose; `.graphifyignore` keeps `validation/*.json`, `data/hardware/` out of the graph (config) |
| 11 | No login to Perlmutter: no ssh, sshproxy, SF API (CLAUDE.md, ci/README) | config: `.claude/settings.local.json` denies `ssh`, `sshproxy`, `scp`, `rsync`, `Read(~/.ssh/**)` (Claude Code only); SF API: prose |
| 12 | One job at a time, ≤6 jobs/UTC day, walltime 15–60 min, 1 GPU (ci/README) | code on Perlmutter: `ci/poll.sh:31` (squeue), `:56` (MAX_JOBS_PER_DAY), allowlist walltimes |
| 13 | Only first non-comment line of `ci/request.txt` counts; unknown tokens refused | code: `ci/poll.sh:62-67` |
| 14 | Never edit `ci/status.json`, `ci/poll.sh`, `reports/ci-*.out`, `validation/ci_*.json` | config for 2 of 4: `Edit(ci/poll.sh)`, `Edit(ci/status.json)` denied; Bash writes and the other two: prose |
| 15 | Never re-request a token while its request is pending | prose (`scripts/ci_request.sh` has no pending check) |
| 16 | Never >3 jobs in a row without a PASS; then write `prompts/BLOCKED_<gate>.md` | prose |
| 17 | Check CI no more often than every 15 min | prose |
| 18 | Never run long on the laptop to save queue time | prose |
| 19 | Engine policy; CI code must run on qiskit 1.4.3 (CLAUDE.md, RUNBOOK) | code, partly: `campaign33.py` preflight modules and the CI env itself; prose elsewhere |
| 20 | Every GPU job records wall, phases, GPUs, s/shot, peak memory, utilisation | code: campaign/QV structural criteria (QV_2x4_05 FAILED on "S3 policy telemetry non-null"); `jobs/gate.sbatch` samples nvidia-smi |
| 21 | More GPUs only with measured E(p) ≥ 0.7 (RUNBOOK, memory) | prose; resources are fixed by the Perlmutter allowlist (code there) |
| 22 | Never relax a tolerance/criterion (RUNBOOK 3, global CLAUDE.md) | prose in the main package (no `tests/acceptance/` there); code in physics-loop folders: `guard.py` + acceptance tags, only when the session is opened in that folder |
| 23 | Never `git push --force`, never rewrite history (RUNBOOK 6) | config: `~/.claude/settings.json` denies `git push --force*`, `-f*`, `git reset --hard*` |
| 24 | Never delete `validation/` or `reports/` (RUNBOOK 6) | config, partly: `rm -rf *` denied; other deletions prose |
| 25 | Never fake a missing package's output (RUNBOOK 7) | prose |
| 26 | Never trust Aer `save_amplitudes` under cache blocking (RUNBOOK) | prose + tool `aer_readback_bug_v1/scripts/blocking_model.py` |
| 27 | Never request more than the allocation; whole-node needs an owner allowlist entry | code on Perlmutter (sbatch flags in `~/skqd-ci`, `~/skqd-auto/config`) |
| 28 | Never oversubscribe threads | code: `jobs/gate.sbatch` sets threads = `SLURM_CPUS_PER_TASK`; prose elsewhere |
| 29 | Never a dense `expm` at 2x3 and above | prose |
| 30 | Only summaries into git | prose + `.gitignore` (`results/campaign33/`, caches) |
| 31 | Anything >30 min must checkpoint/resume | prose; chunked queues skip existing chunks (code in noisy queues) |
| 32 | Seed = base + rank + unit; record every seed | code in campaign33 (`tokens.py:23,106`); prose elsewhere |
| 33 | Sonnet runner never edits source (ROUTING 3) | config: `runner-sonnet` has no Edit/Write tool (Bash could still write) |
| 34 | Haiku never changes numbers (ROUTING 4) | prose |
| 35 | Effort escalation once before changing model (ROUTING 5) | prose |
| 36 | Planner has no Hermes/open-model substitute (ROUTING 7) | prose |
| 37 | Only the coordinator edits `notes/STATUS.md`, commits, tags, runs `acceptance-lock` (global) | code: `guard.py` (`acceptance-lock` and STATUS write checks), physics-loop folders only |
| 38 | `tests/acceptance/` written only by the planner (global) | code: `guard.py check_write/check_bash`; `acceptance-check` |
| 39 | New `prompts/`, `reports/<kind>/` files named `NNN-slug.md` (global) | code: `guard.py` + `next-num` (physics-loop folders; the main package's `prompts/NN_*.md` scheme is older) |
| 40 | Never hard-code expected numbers in source; never silently catch exceptions (global) | prose |
| 41 | Fixed seeds; float64 references; CPU/GPU agree (global) | prose (checked case by case in gates) |
| 42 | Include the graphify rule in every subagent prompt that touches code (global) | code for proposer briefs: `five_encodings_skqd_v1/src/fenc/compress/brief.py:76`; prose otherwise |
| 43 | Package `src/skqd` read-only from sub-studies; add-only; never `git add -A` (five_encodings, 2x4 compression READMEs) | prose |
| 44 | Cores: five_encodings 9-17; 18-19 owner's (READMEs, memory) | code, partly: `noisy_encodings_skqd_v1/scripts/a_queue.py:105` refuses cores 15-17; vendored `tools/run-capped` memory cap; prose otherwise |
| 45 | su2qc-encoding vendored, never imported live (five_encodings README) | prose (vendored copy exists) |
| 46 | Phase 2 only on owner approval (2x4 compression README) | prose |
| 47 | Each noisy workstream writes only its own paths; nothing is ever submitted by an agent (noisy PLAN) | code for submission: `packages/*/submit.py` default dry run; `--submit` needs `--backend`, `--max-usd`, credentials; paths prose |
| 48 | skqd-auto: only allowlisted sbatch, limits live only on Perlmutter; `g_fetch.py` never commits or pushes (auto README) | code: `g_autopilot.py` sha256 allowlist, `MAX_NODE_HOURS_24H=40`, `MAX_QUEUED_JOBS=6`, `MAX_WALLTIME=06:00:00`; `g_fetch.py` |
| 49 | Ladder: no commit/tag by the executor (OD10) | prose |
| 50 | QPU: submission keyed on calibration content (rule D9); cap on seconds | code: `scripts/h0_submit.py:587` (`--max-qpu-seconds`, default 120), fingerprint check |
| 51 | Quantinuum: every job carries `max_cost`; hardware needs prereg + preflight + `--cap-hqc` | code: `scripts/quantinuum_submit.py:9-16,52,142-149` |

---

## 7. Owner decisions and signed amendments

"Script-decidable?" asks whether a preregistered rule already in the repo could have produced the same decision.

| date | what was decided (file) | script-decidable? |
|---|---|---|
| 2026-09-14 | Package accepted, branch `master`, cloud gates reproduced (LOG rows 1–4) | yes (gate PASS) |
| 2026-09-16 | Combined plan: 2x2 on IBM Heron + 2x3 exact circuits on an all-to-all ion trap (`prompts/12`, CLAUDE.md) | no — strategy/budget choice |
| 2026-09-22 | Canary NO-GO, main submission not run (`validation/BLOCKED.md`, prompts/15 B5) | yes — preregistered "≥10 accepted" rule fired |
| 2026-09-23 | Amendment 01 items 1–3 SIGNED: idle-aware patch selection, budget criterion on the scheduled circuit, family judged on duration (`proposal/amendment_01_devices_and_budgets.md`); items 4 (2x3 device) and 5 (shot quota) open | no — changes the criteria themselves |
| 2026-09-30 | Nine changes of prompts/20 approved (D8', D1', D3'-f, D3''-H0, D5', C2', C3', H0P-Y', M4.4) (`data/H0_replan_owner_decisions.md`) | no — rule changes |
| 2026-09-30 | D8' becomes a code default ("change it so that it does not…", LOG row 32) | no |
| 2026-10-01 | Planner Fable at high by default, max only for blocked gates; executor Opus 5.5 high (CLAUDE.md 6) | no — cost policy |
| 2026-10-02 | Run full 2x2 SKQD on ibm_kingston even below the signed f ≥ 0.1 bar (`data/owner_decision_20261002_run_below_signed_budget.md`) | no — explicit waiver of a preregistered bar |
| 2026-10-05 | 1a: the bar reads f_ideal = f_hit / r_nc; 2a: rule D3'-R is the minimum 2x3 sizing with a convergence condition; 3a: 2x2 qualification accepted (`data/owner_decision_20261005_partB.md`) | partly — 2a's sizing is a rule; choosing the definition is not |
| 2026-10-05 | One K1 2x3 pilot on kingston, cap 300 s (`…_k1_2x3_fpilot.md`) | partly — the GO/NO-GO thresholds are preregistered; spending is not |
| 2026-10-05 | Keep Kato–Temple for B=0 width (`…_kt_certificate.md`) | no — method choice (manual allows both) |
| 2026-10-05 | 2x shot plan for B=1 (`…_b1_x2_plan.md`) | yes — the re-sizing rule s ∈ {1,1.5,2,…} in CV_2x3_plan already selected s = 2 |
| 2026-10-06 | Option A then B: record 2x3-on-Heron NO-GO from K0, spend IBM seconds on 2x2 DD first, then K1 (`…_A_then_B.md`) | partly — K0 verdict is computed; the ordering is a preference |
| 2026-10-13 | C33 work paused by the owner (LOG row 82) | no |
| 2026-10-21 | CV_2x4_plan OD1–OD4 SIGNED (`data/owner_decision_20261021_2x4_cv_plan.md`; draft generated by `gate_CV.py`) | partly — OD3 is a corrected counting identity (computable); OD1/OD2/OD4 change grid, reading point and slots |
| 2026-10-21 | 2x4 compression phase 2 GO and O1/O2 answers (`2x4_compression_using_ai_v1/notes/002-*`) | no |
| 2026-10-21 | C1–C6 on compressed circuits; C5 with public noise models (`…/notes/008-*`) | no |
| 2026-10-28 | Folder split per lattice (`…/notes/012-folder-split.md`) | no |
| 2026-10-28/29 | 2x2 k=5 circuits; selected-CI baseline (LOG rows 105–106) | no (new work requests) |
| 2026-11-16/17 | five_encodings plan 001 with scope cut to KS encodings; Q1–Q3 "yes to everything"; Q11 keep spinnet r05-F4-005 (`five_encodings_skqd_v1/notes/STATUS.md`, HANDOFF-2026-11-22) | Q4–Q9, Q12 took planner defaults (yes — defaults); others no |
| 2026-11-23 | Ladder OD1–OD10 (`ladder_2x5_2x6_v1/prompts/001-owner-decisions.md`) | OD4–OD7, OD10 are "recommended default" (yes); OD1–OD3, OD8, OD9 no |
| 2026-11-24 | Aer `save_amplitudes` rule into RUNBOOK | no |
| 2026-11-28 | Core split: skqd may use cores 0-17 when no encoding session runs; 18-19 owner's (memory) | no |
| 2026-11-30 | noisy_encodings scope: 2x3 and 2x4, three providers (`noisy_encodings_skqd_v1/notes/PLAN.md`) | no |
| 2026-12-02 | twelve_m7_2x4 H2-2 moved to Perlmutter; pushes approved; VQE D1–D8 as recommended (HANDOFF-2026-12-02) | partly — "as recommended" items yes |
| 2026-12-03 | HC-D1..D3, D5..D8 as recommended; HC-D4 CHANGED (noisy VQE starts now); HC-D9 = 60 proposer calls; HC-D10 = A, HC-D11 = yes, HC-D12 cores (`PLAN-HC-vqe-compression.md`, HANDOFF) | defaults yes; D4, D9, D12 no (resource/ordering) |
| 2026-12-07 | Perlmutter VQE requests enabled; N4 doubling approved (commits 0f15a546, 8ae5d42e) | no (spend) |
| 2026-12-07/08 | Gphase stripping and assembly-crasher rule (commit 0ec27650); round 4 resumes on request; HC-D13 (120–190 core-h) accepted; HC-D14 (A: ~100 core-h more per round vs B: stop after round 4) open | HC-D14 could be scripted from a preregistered cost cap; not done |

---

## 8. `prompts/LOG.md` entries classified

106 table rows (dated 2026-09-14 to 2026-10-29). Rule: rows whose agent is the planner = **planner ruling** (plans count
here); executor/session rows that repair a FAIL, re-assemble under a new ruling, or apply audit fixes = **fix**; other
executor/session/CI rows = **routine run**; one row is an owner ruling recorded by the session.

**Counts:** routine run 52, planner ruling 38, fix 15, owner ruling (recorded) 1. Rows 78/83, 80/84 and 81/85 are
duplicates of each other (the same entry logged twice), so the unique counts are routine 52, planner 35, fix 15, owner 1.
The LOG has no rows after 2026-10-29: the five_encodings, noisy_encodings, ladder and compression studies log in their
own folders.

| row | date | prompt | gate | agent | class | result (truncated) |
|---|---|---|---|---|---|---|
| 1 | 2026-09-14 | (package assembly, cloud sandbox) | E1, E2, E3, S1, CS | Claude Fable 5.1 (cloud sessio | routine run | all PASS |
| 2 | 2026-09-14 | (independent audit, cloud session) | E1–S1, circuits | reviewer (Opus, independent re | fix | physics confirmed; fixes applied: CUDA-Q kernel via real source file + endianness tes |
| 3 | 2026-09-14 | prompts/00_bootstrap_and_push.md (via RUNBOOK.md Phases | package check, GitHub repo, first push | Claude Fable 5.1 (RUNBOOK sess | routine run | PACKAGE OK; 14 tests passed; repo created and pushed; CI run 34905998241 green (all s |
| 4 | 2026-09-14 | prompts/01_laptop_L1_reproduce_cloud_gates.md | L1 (E1, E2, E3, S1 on the laptop) | Claude Fable 5.1 (RUNBOOK sess | routine run | all four PASS; E1, E2, E3 criteria identical to the cloud copies; S1 differs in one c |
| 5 | 2026-09-14 | prompts/02_laptop_L2_qiskit_check.md | L2 | Claude Fable 5.1 (RUNBOOK sess | routine run | PASS (26 s): max |
| 6 | 2026-09-14 | prompts/03_laptop_L3_cz_counts_S2.md | L3 | Claude Fable 5.1 (RUNBOOK sess | routine run | FAIL as expected (baseline, 15 s): CZ per coarse step 35606 all-to-all, 55459 routed |
| 7 | 2026-09-14 | prompts/10_L5_fix_20260914.md | L5 | executor-opus | fix | PASS (runtime 3.6 s) |
| 8 | 2026-09-14 | prompts/09_L4_fix_20260914.md | L4 | executor-opus | fix | FAIL (expected: yield criterion; both Weinstein criteria PASS) |
| 9 | 2026-09-15 | prompts/06_S2b_plaquette_interior_and_hopping_decomposi | S2 (stage 1) | executor-opus | routine run | structured 2x2 hopping gates, exact basic-gate circuits; coarse step 264 CZ all-to-al |
| 10 | 2026-09-15 | prompts/06 (stage 2: 2x3 hopping and interior-corner pl | S2 (stage 2) | executor-opus | routine run | all seven 2x3 links and both 14-qubit plaquettes compiled exactly to basic gates; coa |
| 11 | 2026-09-15 | prompts/06 (stage 3: gate S2) | S2 | executor-opus | routine run | FAIL on the CZ budget only (437 s): 2x2 routed 618 (<= 250), 2x3 routed 5477 (<= 500) |
| 12 | 2026-09-15 | prompts/11_S2_planner_decision_20260915.md (planner) | S2 escalation | planner-fable (max) | planner ruling | diagnostics recorded: no coupling map or term ablation reaches the budget (data/S2_es |
| 13 | 2026-09-15 | prompts/11_S2_planner_decision_20260915.md (steps 1-5) | S2 escalation (measurement, no gate PASS | executor-opus | routine run | fixed-angle generator measured: leak-free (<= 2.0e-14), S1 recall KEPT (B=0 1.000, B= |
| 14 | 2026-09-16 | prompts/12_combined_plan_device_budgets_S3_prep.md | S2D (new), L4_fez | executor-opus | routine run | S2D FAIL (2 of 8 criteria: 2x3 mean f 0.0534 < 0.1 and 2x3 shot budget 4.61e6 > 2e5 p |
| 15 | 2026-09-16 | prompts/12 follow-up (planner) | S2D check | planner-fable (max) | planner ruling | S1 criterion re-evaluated at the S2D-predicted 2x3 f: min recall 0.988 (B=0) / 0.958 |
| 16 | 2026-09-16 | prompts/13_H0_preparation_heron_and_S3_desktop_job.md | H0P (new), H0_dryrun (new), S3_smoke (ne | executor-opus | routine run | H0P FAIL (3 of 16 criteria, all three the same physics: the simulated yield at r = 2 |
| 17 | 2026-09-16 | prompts/14_H0P_fix_yield_model_20260916.md | H0P (re-run), L4_fez, H0_dryrun | executor-opus | fix | H0P PASS (16/16, 1182 s) after the yield model gained the term the manual already nam |
| 18 | 2026-09-21 | prompts/15_H0_session_ibm_fez.md (planner) | H0 (session plan; part A engineering, pa | planner-fable (max) | planner ruling | prompt written; nothing run, nothing submitted, no threshold changed |
| 19 | 2026-09-21 | prompts/15_H0_session_ibm_fez.md (part A only; part B n | H0P_repro (new), H0_dryrun (re-analysed) | executor-opus | routine run | part A criteria all met: h0_compare_prep 126/126 identical (exit 0); validation/H0P_r |
| 20 | 2026-09-21 | prompts/15_H0_session_ibm_fez.md (part B, steps B1-B3 o | H0P_ibm_fez (the day's prediction) | executor-opus | routine run | validation/H0P_ibm_fez.json FAIL (15 of 16 criteria PASS). B1 PASS: ibm_fez operation |
| 21 | 2026-09-21 | prompts/16_H0P_ibm_fez_fix_20260921.md (planner; escala | H0P_ibm_fez (FAIL 15/16 at 51ac0e6), H0 | planner-fable (max) | planner ruling | diagnosis written (reports/H0P_ibm_fez_escalation_20260921.md) and fix prompt written |
| 22 | 2026-09-21 | prompts/16_H0P_ibm_fez_fix_20260921.md (part A' only; S | H0P_rehearsal (new, PASS), H0P_repro + H | executor-opus | fix | every part-A' pass criterion met. data/H0_shot_plan_FakeFez.json: N4 11700 (B=0) / 28 |
| 23 | 2026-09-22 | amendment 01, open item 5 (planner: the shot quota of m | S2D criterion 7 / Step 9.2 quota (prereg | planner-fable (max) | planner ruling | analysis and recommendation written: reports/S2D_shot_quota_decision_20260922.md; not |
| 24 | 2026-09-22 | prompts/16_H0P_ibm_fez_fix_20260921.md (part B', steps | H0P_ibm_fez (the day's prediction, with | executor-opus | routine run | validation/H0P_ibm_fez.json PASS 18/18 at calibration stamp 20260922T0711Z (last_upda |
| 25 | 2026-09-22 | prompts/17_H0_submission_window_20260922.md (planner; t | H0P_ibm_fez (PASS 18/18 at 0c6b6f1, held | planner-fable (max) | planner ruling | decision D9: the submission preflight tests the calibration CONTENT of the frozen pat |
| 26 | 2026-09-22 | prompts/17_H0_submission_window_20260922.md (part A'' c | H0P_ibm_fez (re-predicted, PASS 18/18), | executor-opus | routine run | Part A'': every pass criterion met. Snippet 1 reproduces the pinned hashes (54c0a533. |
| 27 | 2026-09-22 | prompts/19_H0_canary_diagnostic_20260922.md (planner; r | H0_canary (FAIL, canary NO-GO 8/267), H0 | planner-fable (max) | planner ruling | Ruling (reports/H0_canary_planner_analysis_20260922.md): prompts/07 clause (b) fires |
| 28 | 2026-09-22 | prompts/19_H0_canary_diagnostic_20260922.md (parts A-F | H0_diag (new, FAIL: 6 of 8 criteria pass | executor-opus | routine run | The diagnostic answered its question and failed one preregistered criterion.  Four jo |
| 29 | 2026-09-22 | prompts/20_H0_replan_clean_yield_20260922.md (planner; | H0_diag (FAIL 6/8 as recorded, C3 decisi | planner-fable (max) | planner ruling | Rulings (reports/H0_replan_planner_analysis_20260922.md, planner computations P7–P13 |
| 30 | 2026-09-30 | owner decisions on the nine named changes of prompts/20 | (no gate; owner rulings) | owner, recorded by the session | owner ruling (recorded) | Nine approved, none amended, none rejected, ruled on one at a time with the evidence |
| 31 | 2026-09-30 | prompts/20_H0_replan_clean_yield_20260922.md (all nine | H0_model (new, PASS 5/5), H0_dryrun + H0 | executor-opus | routine run | The open physics question is answered. Gate H0_model post-dicts the clean count alrea |
| 32 | 2026-09-30 | owner instruction: "change it so that it does not defau | (no gate; D8' completion) | session, inline | fix | D8' reaches the code as a default. prompts/20 was forbidden from touching h0_submit.p |
| 33 | 2026-09-30 | prompts/22_2x4_compilation_and_device_requirement.md (p | S2_2x4 (new, open) | planner-fable (max) | planner ruling | The 2x4 device requirement the owner asked for, turned from extrapolation into a meas |
| 34 | 2026-09-30 | prompts/22_2x4_compilation_and_device_requirement.md (r | S2_2x4 (new) | executor-opus | routine run | FAIL 11/12 -- C6 open, waiting on Perlmutter. Every physics criterion passes: E3 link |
| 35 | 2026-10-01 | prompts/22 C6 on Perlmutter | S2_2x4 | GPU CI, job 59162991 | routine run | PASS 12/12. C6, the leakage of the level-3 transpiled 2x4 k=1 B=0 circuit (279,083 in |
| 36 | 2026-10-01 | prompts/23_ibm_2x2_duration_reduction.md (planner) | S2D_levers (new, open) | planner-fable | planner ruling | The 2x2-on-IBM question re-framed from "halve the duration" to "what does the kingsto |
| 37 | 2026-10-01 | prompts/23_ibm_2x2_duration_reduction.md | S2D_levers | executor-opus | routine run | FAIL 8/9 -- C6 fails on ONE E4 information cell (E4:B1_ref07_k4, r = 0.174: reference |
| 38 | 2026-10-01 | prompts/23_ibm_2x2_duration_reduction.md (addendum) | S2D_levers | executor-opus | routine run | Hidden cost of the family change, now in data.information.budgets: at the best row's |
| 39 | 2026-10-02 | prompts/21_kingston_T2star_pilot.md (planner; C6 ruling | S2D_levers (FAIL 8/9 on C6 -> ruling; re | planner-fable (high) | planner ruling | C6 ruling (reports/S2D_levers_C6_ruling_20261002.md, every number from validation/S2D |
| 40 | 2026-10-02 | prompts/21_kingston_T2star_pilot.md part 0 | S2D_levers | executor-opus | fix | PASS 9/9 on re-assembly (no Aer count re-drawn) after the planner's C6 ruling: C6 now |
| 41 | 2026-10-02 | prompts/21_kingston_T2star_pilot.md parts A-D | H0_kpilot (dry run) | executor-opus | routine run | STOPPED at Part D; nothing submitted, 0 QPU s. A: open-instance, 583 s left, kingston |
| 42 | 2026-10-02 | prompts/21a_H0_kpilot_dryrun_K3_ruling_20261002.md (pla | H0_kpilot_dryrun (FAIL on K3 only, 0.851 | planner-fable (high) | planner ruling | Option (a). The dry run is a path check against the simulator's own model; its K3 bec |
| 43 | 2026-10-02 | prompts/21a_H0_kpilot_dryrun_K3_ruling_20261002.md | H0_kpilot_dryrun | executor-opus | fix | PASS on re-assembly of the existing dry-run counts (no re-sampling): dry-run K3 now c |
| 44 | 2026-10-02 | prompts/21_kingston_T2star_pilot.md parts E-F | H0_kpilot | executor-opus | routine run | FAIL (8/9; K5 fails: T2 'measured' on 9/12 < 10). Job davv8504oijs73e88fvg on ibm_kin |
| 45 | 2026-10-02 | prompts/24_ibm_2x2_mitigation_test_then_full_skqd.md (p | H0_kpilot (NO-GO, closed), H0_ddtest (ne | planner-fable (high) | planner ruling | Literature + prototype (reports/ibm_decoherence_literature_20261002.md, 25 arXiv sour |
| 46 | 2026-10-02 | prompts/24_ibm_2x2_mitigation_test_then_full_skqd.md St | H0_ddtest PASS (8 criteria) | executor-opus | routine run | One job db01005j371s73dnmbd0 on ibm_kingston, patch [59, 71, 72, 73, 74, 75, 79, 91, |
| 47 | 2026-10-02 | prompts/24_ibm_2x2_mitigation_test_then_full_skqd.md St | H0_2x2 PASS (8 criteria) | executor-opus | routine run | Owner decision recorded verbatim (data/owner_decision_20261002_run_below_signed_budge |
| 48 | 2026-10-02 | prompts/25_2x3_2x4_kingston_check_and_ionq_prep.md (pla | K0_2x3_2x4 (new), I0P_2x3 (new), I0P_2x4 | planner-fable (high) | planner ruling | Kingston verdict (planner arithmetic on the committed record 20261002T1906Z, reports/ |
| 49 | 2026-10-02 | prompts/27 (planner; 2x3 QEC / error-detection / amplif | (no gate; stages T0/T0c/K1-draft/S3H pro | planner-fable | planner ruling | Summary from the planner's commit message (not re-verified here): QEC is 2029-class ( |
| 50 | 2026-10-02 | prompts/26_2x3_circuits_for_quantinuum_h2_helios.md (pl | Q0P_2x3 (new) | planner-fable | planner ruling | Summary from the planner's commit message: only Quantinuum H2-2 / Helios-1 meet the s |
| 51 | 2026-10-02 | prompts/26_2x3_circuits_for_quantinuum_h2_helios.md Sta | Q0P_2x3 PASS (7 criteria, validation/Q0P | executor-opus | routine run | A1 stack: coordinator ruling applied — nothing installed into coding; pytket 2.18.4 / |
| 52 | 2026-10-03 | prompts/28_2x3_shot_rule_and_clean_fraction_estimator.m | CF_traj (new), Q0P_2x3_plan (new); 2x2 i | planner-fable (high) | planner ruling | Rulings (reports/2x3_shot_rule_estimator_ruling_20261003.md, prototype scratch/planne |
| 53 | 2026-10-05 | prompts/28_2x3_shot_rule_and_clean_fraction_estimator.m | CF_traj | executor-opus | routine run | FAIL (C1 FAIL; C2 PASS; C3 PASS; C4 FAIL; C5 PASS; C6 PASS; C1/C4 fail only because t |
| 54 | 2026-10-05 | prompts/29_cf_traj_reruling_ideal_sample_fraction.md (p | CF_traj (to be completed and re-assemble | planner-fable (high) | planner ruling | Physics confirmed, f_T withdrawn, statistic re-ruled. From the trajectory records (pl |
| 55 | 2026-10-05 | prompts/29_cf_traj_reruling_ideal_sample_fraction.md Pa | CF_traj (re-assembled) | executor-opus | fix | PASS 7/7 (C1, C2, C3, C4', C5, C6, C7; validation/CF_traj.json, reports/CF_traj.md); |
| 56 | 2026-10-05 | prompts/30_convergence_and_coverage_criteria.md (planne | CV_2x3_plan (new), CV_2x2_info (new, inf | planner-fable (high) | planner ruling | Finding: coverage is checked as recall (H0_2x2, D3'-R P2/P3, prompts/27 tiers) and th |
| 57 | 2026-10-05 | prompts/29_cf_traj_reruling_ideal_sample_fraction.md Pa | Q0P_2x3_plan (new), CF_estimator_2x2_inf | executor-opus | routine run | Q0P_2x3_plan FAIL 5/7 (failing: P3 emulated check of the plan (f = 0.10, 3 seeds, cle |
| 58 | 2026-10-05 | prompts/30_convergence_and_coverage_criteria.md (with p | CV_2x3_plan (new), CV_2x2_info (new, inf | executor-opus | routine run | CV_2x3_plan FAIL 27/36 -- STOP (section 10): CV3 B=0 f=0.05; re-sizing s = 8 fails B= |
| 59 | 2026-10-05 | prompts/31_CV_2x3_plan_fix_20261005.md (planner, max ef | CV_2x3_plan (fix), Q0P_2x3_plan (P3 on B | planner-fable | planner ruling | Diagnosis, none a code bug. D1: r_H ~ sqrt(sum_{n not in B} (E0 - H_nn)^2 |
| 60 | 2026-10-05 | prompts/31_CV_2x3_plan_fix_20261005.md | CV_2x3_plan (re-assembled), Q0P_2x3_plan | executor-opus | fix | CV_2x3_plan PASS 37/37 (basis B_all |
| 61 | 2026-10-05/06 | prompts/25_2x3_2x4_kingston_check_and_ionq_prep.md Part | K0_2x3_2x4 (new, PASS 6/6); K1_2x3_fpilo | executor-opus | routine run | K0 PASS (validation/K0_2x3_2x4.json, verdict on the committed 2026-10-02 record): all |
| 62 | 2026-10-06 | prompts/32_2x2_dd_replication_and_T1_mechanism.md (plan | H0_ddrep (new; one job), K0 NO-GO note ( | planner-fable (high) | planner ruling | A1: the 2x3 IBM NO-GO is recorded as a model verdict from validation/K0_2x3_2x4.json |
| 63 | 2026-10-06 | prompts/32_2x2_dd_replication_and_T1_mechanism.md A.0 | K0 NO-GO note (information under H0_ddre | executor-opus | routine run | scripts/k0_nogo_note.py -> reports/K0_2x3_ibm_heron_nogo.md + data/K0_2x3_nogo.json, |
| 64 | 2026-10-06 | prompts/32 A.W + A.1-A.3 | H0_ddrep build + prototype + dry run | executor-opus | routine run | scripts/h0_devicewatch.py (first poll 2026-10-06T06:02Z: kingston active, 352/352 cz |
| 65 | 2026-10-06 | prompts/32 A.4-A.F | H0_ddrep PASS 8/8 (measurement gate) | executor-opus | routine run | Day's record 20261006T0501Z (1110 leaves moved vs 10-02); P2 keeps the committed patc |
| 66 | 2026-10-06 | prompts/32_2x2_dd_replication_and_T1_mechanism.md B (K1 | K0_2x3_2x4 (--live, PASS 6/6), K1_2x3_fp | executor-opus | routine run | B.0 devicewatch 07:21Z READY (active, 352/352 cz with error). B.1 account 461 s >= ma |
| 67 | 2026-10-06 | prompts/33_2x3_four_class_perlmutter_campaign.md (plann | C1_IDEAL, C2_{CAL,GATE,ECHO,STAR,XY4,COH | planner-fable (high) | planner ruling | Plan written, nothing run. Classes: (1) no noise / no optimisation (IR as built, nati |
| 68 | 2026-10-06 | prompts/33_2x3_four_class_perlmutter_campaign.md, miles | C1_IDEAL, C2_{CAL,GATE,ECHO,STAR,XY4,COH | executor-opus (high) | routine run | Built and dry-run; nothing requested. A1: scripts/gate_tokens.json (33 tokens), run_g |
| 69 | 2026-10-07 | prompts/34_encoding_comparison.md (planner; owner reque | ENC_compare (new, not run); planner list | planner-fable (high) | planner ruling | List + prototype written, nothing built. Answer to "how many encodings tried": one (s |
| 70 | 2026-10-07 | prompts/33a_campaign33_first_wave_reruling.md (planner; | C2_CAL (run 2, re-designed), C2_{GATE,EC | planner-fable (high) | planner ruling | Rulings, nothing run. R1: P5 attainable but pointless (batched slower than cuStateVec |
| 71 | 2026-10-07 | prompts/33a_campaign33_first_wave_reruling.md steps A-D | C2_CAL run 2, C2_{GATE,ECHO,STAR,XY4,COH | executor-opus (high) | routine run | Built and tested; nothing requested. A: preflight(token) first in scripts/campaign33. |
| 72 | 2026-10-07/08 | prompts/34_encoding_comparison.md (planner list reports | ENC_compare | executor-opus (high) | routine run | PASS 8/8 (validation/ENC_compare.json; PASS = measured). Dedup E2 at 2x3: qubits 20 - |
| 73 | 2026-10-11 | prompts/33a_campaign33_first_wave_reruling.md (steps B | C2_CAL (fix only; no CI run here), sizin | executor-opus (high) | fix | Fix, no gate run. C2_CAL run 2 (job 59570318, validation/C2_CAL.json FAIL 8/12): RM a |
| 74 | 2026-10-11 | prompts/33b_campaign33_scenario_aware_sizing_and_waves. | C4_F, C4_PART_01..20 (sizing and slot re | planner-fable (Fable 5.1, high | planner ruling | Ruling, no gate run. (1) Per-cell slope fits of validation/C4_FCELLS_A.json confirm t |
| 75 | 2026-10-11 | prompts/33b_campaign33_scenario_aware_sizing_and_waves. | C4_F, C4_PART_01..20 (sizing, seed rule | executor-opus (Opus 5.5, high) | routine run | Code + sizing, no CI request, 0 QPU s. scripts/campaign33_resize.py on validation/C4_ |
| 76 | 2026-10-13 | prompts/35_quantinuum_all_circuits_test.md (planner; th | Q0P_2x2, QN_2x2, QEMU_2x2, QH_2x2, Q0P_2 | planner-fable (Fable 5.1, high | planner ruling | Plan, no gate run, 0 QPU s, 0 HQC. State verified from the files: 2x3 done in T1 (val |
| 77 | 2026-10-13 | prompts/33c_class2_representation_and_cf_reruling.md (p | C2_XY4, C2_ECHO, C2_{GATE,STAR,COH}, C4_ | planner-fable (Fable 5.1, high | planner ruling | Ruling, no gate run. (1) The 54 sigma of the Kraus arm against the K1 strings is the |
| 78 | 2026-10-13 | prompts/35a_quantinuum_tests_rulings.md (planner addend | Q0P_2x2 / Q0P_2x4 (Q2, Q1L), QN_2x2 (T3 | planner-fable (Fable 5.1, high | planner ruling | Rulings, no gate run, 0 QPU s, 0 HQC. R1 Q2 corrected: circuit_set builds one coarse |
| 79 | 2026-10-13 | prompts/35_quantinuum_all_circuits_test.md + prompts/35 | Q0P_2x2, QN_2x2, QEMU_2x2, QH_2x2, Q0P_2 | executor-opus (Opus 5.5, high) | routine run | STOP (binding, prompts/35 section 7 with 35a R2): Q0P_2x4 Q1L (iii) fails on all 19 b |
| 80 | 2026-10-13 | prompts/33d_gpu_kraus_check_and_class2_representation.m | C2_KCHK (new), C2_XY4, C2_{ECHO,GATE,STA | planner-fable (Fable 5.1, high | planner ruling | Ruling, no gate run. R0: 33c R1/R2 withdrawn (the 2.64-bit estimate ignored the sx af |
| 81 | 2026-10-13 | prompts/35b_2x4_exactness_ruling.md (planner ruling on | Q0P_2x4 (Q1 / Q1L), QV_2x4_01..08 (repla | planner-fable (Fable 5.1, high | planner ruling | Ruling, no gate run, 0 QPU s, 0 HQC. Fact from the files: the 1e-10 bar was never met |
| 82 | 2026-10-13 | prompts/33c section 2 (executor; paused by owner, resum | — (C2_XY4 dry run, diagnostics) | executor-opus (Opus 5.5, high) | routine run | step 1 STOP: the RM-bug premise is not confirmed; steps 2-3 done |
| 83 | 2026-10-13 | prompts/35a_quantinuum_tests_rulings.md (planner addend | Q0P_2x2 / Q0P_2x4 (Q2, Q1L), QN_2x2 (T3 | planner-fable (Fable 5.1, high | planner ruling | Rulings, no gate run, 0 QPU s, 0 HQC. R1 Q2 corrected: circuit_set builds one coarse |
| 84 | 2026-10-13 | prompts/33d_gpu_kraus_check_and_class2_representation.m | C2_KCHK (new), C2_XY4, C2_{ECHO,GATE,STA | planner-fable (Fable 5.1, high | planner ruling | Ruling, no gate run. R0: 33c R1/R2 withdrawn (the 2.64-bit estimate ignored the sx af |
| 85 | 2026-10-13 | prompts/35b_2x4_exactness_ruling.md (planner ruling on | Q0P_2x4 (Q1 / Q1L), QV_2x4_01..08 (repla | planner-fable (Fable 5.1, high | planner ruling | Ruling, no gate run, 0 QPU s, 0 HQC. Fact from the files: the 1e-10 bar was never met |
| 86 | 2026-10-13 | prompts/33d section 1 (executor) | C2_KCHK (dry), C2_XY4 (dry) | executor-opus (Opus 5.5, high) | routine run | code done; C2_XY4 dry PASS; C2_KCHK dry FAIL on S2 only (wall time on the shared lapt |
| 87 | 2026-10-14 | prompts/35_quantinuum_all_circuits_test.md + 35a (tier | Q0P_2x2 | executor-opus (Opus 5.5, high) | routine run | PASS 5/5: Q1 max abs(dpsi) 7.21e-14, leakage 2.43e-14 (28 + 2 circuits); Q2 rzz_befor |
| 88 | 2026-10-14 | prompts/35 + 35a R3 (tiers T2 + T3, 2x2) | QN_2x2 | executor-opus (Opus 5.5, high) | routine run | PASS 5/5: N1 514 states, max z 3.59, 0 failures, 0 outside the support; N2 recall S99 |
| 89 | 2026-10-14 | prompts/35 (tier T4, 2x2 / 2x3 / 2x4) | QEMU_2x2, QEMU_2x3_laptop_smoke, QEMU_2x | executor-opus (Opus 5.5, high) | routine run | QEMU_2x2 PASS 3/3: 28 circuits x 785 shots on the offline H2-1LE (5-shot rate 0.655 s |
| 90 | 2026-10-14 | prompts/35 + 35a R5 (tier T6, 2x2 / 2x3 / 2x4) | QH_2x2, QH_2x3, QH_2x4 | executor-opus (Opus 5.5, high) | routine run | QH_2x2 PASS 4/4: 28/28 HUGR packages (guppy load_pytket -> main.compile, tket.qsystem |
| 91 | 2026-10-14 | prompts/35 + 35a + 35b (tier T1, 2x4) | Q0P_2x4 | executor-opus (Opus 5.5, high) | routine run | FAIL by construction (35b R3), status_reason "Q1 not measured on the laptop; deferred |
| 92 | 2026-10-14 | prompts/35 + 35b (tiers T3 2x4, T5, GPU slots) | QN_2x4, QSC_prepared, QV_2x4_01..08 | executor-opus (Opus 5.5, high) | routine run | QN_2x4 PASS 2/2 (analytic, 0 shots): 79 circuits x 11 scenarios, E1 log10 f0 -26.1 to |
| 93 | 2026-10-15 | prompts/33e_kchk_cpu_arm_fix_and_class2_timing.md (plan | C2_KCHK run 2, C2_XY4, class 2 timing, j | planner-fable (Fable 5.1, high | planner ruling | Ruling, no gate run. R1: cause = srun python ... without --cpus-per-task in jobs/gate |
| 94 | 2026-10-15 | prompts/33e_kchk_cpu_arm_fix_and_class2_timing.md secti | jobs/gate.sbatch, S3 affinity clause, C2 | executor-opus (Opus 5.5, high) | fix | Interim, code ready for the request; 0 QPU s, no CI request. R1: srun --cpus-per-task |
| 95 | 2026-10-18 | prompts/33e section 1 step 3 (R3) + coordinator's part- | laptop CPU reference (c33c_diag), K4, C2 | executor-opus (Opus 5.5, high) | fix | Laptop reference complete; run 2's 1-thread cause found and fixed in code; no CI requ |
| 96 | 2026-10-18 | prompts/33f_k2_exact_test_rm_production_and_upstream.md | C2 representation decision, C2_XY4, jobs | planner-fable (Fable 5.1, high | planner ruling | Ruling, no gate run; no third C2_KCHK. R1: K2's per-clbit Wald z is undefined when a |
| 97 | 2026-10-18 | prompts/33f_k2_exact_test_rm_production_and_upstream.md | C2 representation decision, C2_XY4 (dry) | executor-opus (Opus 5.5, high) | routine run | Decision rm, C2_XY4 dry PASS, bundle built, first campaign report assembled; 0 QPU s, |
| 98 | 2026-10-19 | prompts/36_2x4_full_pipeline.md (planner; owner request | CV_2x4_plan, SKQD_2x4, QV_2x4_02..07, Q0 | planner-fable (Fable 5.1, high | planner ruling | Plan written, no gate run. R1 the noiseless pipeline samples the IR-L0 family (142 28 |
| 99 | 2026-10-19 | prompts/36_2x4_full_pipeline.md Part A (+ coordinator: | CV_2x4_plan (A1-A9), SKQD_2x4 code, QV_2 | executor-opus (Opus 5.5, high) | routine run | CV_2x4_plan FAIL, STOP fired (prompts/36 section 9); nothing requested. PASS: A1 (fac |
| 100 | 2026-10-19 | prompts/36a_CV_2x4_plan_fix_20261019.md (planner; after | CV_2x4_plan (re-assembly), slots QV_2x4_ | planner-fable (Fable 5.1, high | planner ruling | Ruling, no gate run. STOP 2 is a shot limitation of the signed D3'-R plan (H2 needs W |
| 101 | 2026-10-19 | prompts/36a_CV_2x4_plan_fix_20261019.md sections 3.1-3. | CV_2x4_plan (re-assembly), provisional s | executor-opus (Opus 5.5, high) | fix | CV_2x4_plan FAIL as written (OD1-OD4 UNSIGNED); conditions_under_proposed_rules: none |
| 102 | 2026-10-19 | prompts/36a_CV_2x4_plan_fix_20261019.md addendum (plann | CV_2x4_plan (A7 wording, D2 check), owne | planner-fable (Fable 5.1, high | planner ruling | Two rulings, no gate run. A1: OD3 / R12 reworded -- the bundle count is per reference |
| 103 | 2026-10-19 | prompts/36a addendum A3 (OD3 / R12 reworded, D2 scratch | CV_2x4_plan (re-assembly) | executor-opus (Opus 5.5, high) | fix | CV_2x4_plan FAIL as written (OD1-OD4 UNSIGNED); conditions_under_proposed_rules: none |
| 104 | 2026-10-21 | prompts/36a (owner signed OD1-OD4 on 2026-10-21, verbat | CV_2x4_plan, ci/parts/QV_2x4_02..08 | executor-opus (Opus 5.5, high) | routine run | CV_2x4_plan PASS 10/10 under the signed set; STOP not fired. Parser reads OD1-OD4 SIG |
| 105 | 2026-10-28 | owner request (2026-10-28, via the coordinator): "build | none (no gate; verification records data | executor-opus (Opus 5.5, high) | routine run | 18 k = 5 circuits built and verified; 0 QPU s, 0 HQC, no CI, no push. data/quantinuum |
| 106 | 2026-10-29 | owner request (2026-10-29, via the coordinator): "do cl | none (no gate; data data/baselines/selec | executor-opus (Opus 5.5, high) | routine run | Baseline computed on 2x2, 2x3, 2x4, B=0 and B=1; no push, no CI, no QPU. New src/skqd |

**Cases where a model was wrong, and what caught it.**

| LOG row | what was wrong (model) | caught by |
|---|---|---|
| 1–2 | Cloud build (Fable 5.1): CUDA-Q kernel source, Table-3 device-row saturation, Kato–Temple denominator guard, CIPSI denominator magnitude, missing locality check | independent reviewer (Opus, rebuilt 2x2 in the 160 000-dim space) |
| 16–17 | H0P yield model lacked the term the manual names (near-miss acceptance) | gate H0P (3 of 16 criteria FAIL) |
| 20–21 | Frozen shot plan 267/130/92 made criterion 3 a coin flip (planner design) | gate H0P_ibm_fez FAIL on the live calibration; planner diagnosis |
| 27–29 | S2D's 2x2 "PASS" model omitted idle-time relaxation; "31 vs 35" misread as validating the echo-T2 model | hardware canary (8 accepted vs 71 predicted, QPU); planner re-analysis in prompts/20 |
| 31 | Aer seeding `seed + j` made runs non-independent | executor during H0_model |
| 34 | GPU stage checked the un-transpiled circuit; cached QPY v17 unreadable on Perlmutter | executor self-check before GPU time |
| 25 | A "bounded-f" check proposed for the window rule was the wrong quantity | planner (prompts/17) |
| 53–54 | Statistic f_T withdrawn | gate CF_traj FAIL → planner re-ruling (prompts/29) |
| 70 | 1e5 shots per circuit (33a R3) withdrawn | planner re-ruling on measured C2_CAL timings |
| 77, 80, 82 | Planner 33c R1/R2 ("RM is a bug") wrong (2.64-bit estimate ignored an sx gate) | executor STOP at step 1 ("premise not confirmed"), then planner 33d R0 |
| 78–79 | Planner R1 Q2 (circuit_set angle) needed correction | executor STOP under prompts/35 section 7 |
| 81 | The 1e-10 2x4 exactness bar had never been met by any compiled 2x4 circuit | gate Q0P_2x4 Q1L failing on all 19 circuits |
| 93 | C2_KCHK ran on 1 thread (`srun` without `--cpus-per-task`) | gate C2_KCHK FAIL on Perlmutter (wall time); planner 33e R1 |
| 99–103 | A7 bundle-count rule written per sector (executor note) and R12's corrected rule also failing | gate CV_2x4_plan re-assembly; owner signed OD3 |
| (noisy H7, 2026-12-03) | per-stream seeding defect in SPSA | executor stopped run 1 (`results/h/opt/run1_stream_seed/`) |
| (five_encodings 2026-11-17) | locked acceptance helper summed norms before merging outputs | builder claim → tester 009 verdict → planner fix C1 in prompts/003 |

---

## 9. Things that only work inside Claude Code

- **Subagents** with per-agent model/effort/tools: 6 global (`~/.claude/agents`), 6 project (`.claude/agents`);
  `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1`; worktree isolation (`.claude/worktrees/agent-*`, 7 left over).
- **Effort levels** (`effort:` frontmatter, `modelSettings.effortLevel`, `/effort`).
- **Skills:** `/gate` (project), `/kickoff`, `/graphify`.
- **Hooks:** SessionStart (`session_start.py`), PreToolUse (`guard.py`, `graphify hook-guard`).
- **Permissions** (allow/deny/ask lists in three settings files) — the only enforcement of "no ssh", "no force push",
  "ask before push/sbatch/scancel".
- **Memory:** owner auto-memory (10 notes) and project agent memory (`memory: project` in 4 agent files; 62 notes,
  gitignored — not in the repo, so not portable).
- **WebSearch / WebFetch:** planner (literature, e.g. LOG row 45: 25 arXiv sources), genie-opus, the 2x4 C5 noise models.
- **graphify calls:** the global rule and CLAUDE.md require them; `five_encodings…/src/fenc/compress/brief.py:76` writes
  them into proposer briefs. graphify itself is a normal CLI usable outside Claude Code.
- **Claude Code's low-memory reaper** stopped HC round 4 and the D-queue memory sampler (HC-ROUND-LOG, HANDOFF): a
  run-time behaviour other harnesses will not reproduce.
- References in code: `scripts/check_package.py:41-43` requires the `.claude/agents/*.md` and `.claude/skills/gate`
  files to exist; `noisy…/scripts/h_report.py:6` uses `~/.claude/bin/next-num` in its usage line.

---

## 10. External services

| service | credentials stored | actions that spend | ledger |
|---|---|---|---|
| IBM Quantum (ibm_fez, ibm_kingston; open/IBM Cloud plan billed in QPU seconds) | `~/.qiskit/qiskit-ibm.json` via `scripts/ibm_account.py --save` (key read from file/env/prompt, never argv). On the desktop the file holds 2 bytes (`{}`): no account saved now | `h0_submit.py --backend`, gate scripts' submit stages (capped by `--max-qpu-seconds`, fingerprint D9, prereg) | no single ledger file: per job in `data/hardware/<G>_<backend>/` (session/reserve JSON) and in LOG notes. Totals from LOG: ibm_fez 17.0 s (canary 2.0 + diag 15.0); ibm_kingston billed 12.0 (kpilot) + ~20 (ddtest) + 53.0 (H0_2x2) + 37.0 (ddrep) + 188.0 (K1) ≈ 310 s; LOG says 273 s left on the account after K1 |
| Quantinuum Nexus (H2-2, Helios-1; HQC) | `qnexus` token store `~/.qnx/auth/` via `qnx login` / `scripts/quantinuum_account.py --login` (password via getpass). On the desktop `~/.qnx` is empty | `quantinuum_submit.py --emulate/--submit` (need `--max-cost`, `--cap-hqc`, prereg); noisy `packages/quantinuum` | `data/hardware/quantinuum_sc_20261028/*/{account_before,account_after,session,summary}.json`. Only syntax-checker runs (H2-2SC, free) are recorded, with HQC *estimates* (e.g. 3580.76 for frozen 2x2, 43952.04 for frozen 2x3); **0 HQC spent** per LOG |
| IonQ | none found (`qpu-ionq` env exists; no `~/.ionq`) | `noisy…/packages/ionq/submit.py --submit` (needs `--max-usd`) | none (nothing submitted) |
| Perlmutter CI (`skqd-ci`) | on Perlmutter only: a GitHub deploy key for this repo (`SKQD-CI-SETUP.md` step 3); the owner logs in to NERSC by hand (password + OTP); the laptop/desktop hold no NERSC credential | `scripts/ci_request.sh` → 1 GPU job per request (allocation account [REDACTED]) | `ci/requests/*.txt` (55), `ci/status/*.json`, `validation/ci_gate_*.json`, `reports/ci-*.out` |
| Perlmutter autopilot (`skqd-auto`) | same deploy key; limits in `~/skqd-auto/config` on Perlmutter | enabling a request in `noisy…/perlmutter/auto/requests.json` and pushing (owner approval) → CPU node-hours, QOS regular, ≤40 node-h/24 h | `perlmutter-results` branch `status.json` (`node_hours_last_24h`, per-request job ids, telemetry per job) |
| GitHub (`origin` = `github.com/digonto10602/su2qc-skqd`) | owner's git credential helper (not inspected); Perlmutter deploy key | pushes; GitHub Actions minutes on each push | git history |

No secret values were read into this report. `~/.codex/auth.json`, `~/.ssh`, credential files and `.qnx` contents were not opened.

---

## 11. Current state (2026-12-09 ~14:30 UTC)

**Running on the desktop** (`ps -eo pid,etime,args`): `results/hc/logs/run_round04_resume3.sh` (pid 1395230, up 6 h 02 min)
→ `scripts/hc_round.py --round 4 --jobs 4 --cores 0 1 2 3` (pid 1395236) with 4 workers (each 1.4–1.6 GiB RSS, up 4 h 40 min).
Log `noisy_encodings_skqd_v1/results/hc/logs/round04_resume3.log`: dupflux-bulk `000-assembly-marker.py`, 8 cases, 176 builds
done in 1398.8 s, X1 units on the heavy 2x4 HPD|HPD sets (≈1080 core-s per batch × 32 batches each). No other project
job is running; two Claude Code sessions are open. Free memory at the start of this survey: ~8 GiB of 31 GiB.

**Perlmutter** (from files only; the local `origin/perlmutter-results` ref is as of its last fetch):
- `skqd-auto` status 2026-12-08T05:13Z: 0 jobs queued or running; `dupflux_2x4`, `twelve_m7_2x4_helios_1`,
  `twelve_m7_2x4_h2_2`, `h_vqe_dupflux_2x4`, `h_vqe_dupflux_2x4_hd_l3`, `h_vqe_dupflux_2x4_n4` all **exported**; the two
  `_optional` requests disabled. The three VQE exports are present under `noisy…/results/h/perlmutter/import/*/raw/`.
- `skqd-ci`: last job C2_ECHO 60327713 done 2026-10-26; `ci/request.txt` still holds the legacy `S2_2x4` line of
  2026-10-01. QV_2x4_05 ended Slurm FAILED; QV_2x4_06–08 never requested.

**Open items:** H0/H1/H2/P1/M1 gates; amendment 01 items 4 and 5; QV_2x4_05–08; C33_campaign FAIL; five_encodings
prompts/006; ladder M3–M6 and its owed audit; HC rounds and HC7–HC11; owner decision HC-D14; the owner's uncommitted
working-tree edits (Fable 5.2 routing text, explain/ pages, noisy HC scripts).

**Next five tasks, as I read the files:**
1. Let round 4 resume 3 finish (assembly + A6 verification), then append the result to `HC-ROUND-LOG.md`.
2. Owner decision HC-D14: round 5 at about 100 more core-hours, or close the loop after round 4 (`BUDGET_REACHED`).
3. HC7–HC11: freeze `hc_v1`, physics checks P1–P5, re-time the noisy cells, tester P6, generated report.
4. Merge the VQE N4-doubling export (`h_vqe_dupflux_2x4_n4`, imported 2026-12-08) and regenerate `reports/012-vqe.md`
   (merge state not verified here).
5. Commit the owner's pending edits; then the main-package backlog (QV_2x4_05 re-run with telemetry, 06–07, and a decision
   on H1/H2 hardware, which needs a Quantinuum budget and login).

---

## 12. Repository size

Tracked files (`git ls-files` + `stat`): **24 313 files, 747.5 MiB**; `.git` pack 197.4 MiB. Categories by extension:
source (.py .sh .lean .toml .sbatch .yml .tex …), docs/reports (.md .txt .html), data/generated (.json .csv .npz .qpy .gz
.pdf .png …), scratch (any path under a `scratch/` folder).

| folder | files | MiB | source | docs/reports | data/generated | scratch |
|---|---|---|---|---|---|---|
| five_encodings_skqd_v1 | 12284 | 320.6 | 3.5 | 2.7 | 12.8 | **301.5** |
| data | 3245 | 176.7 | 0.0 | 0.1 | 176.1 | 0 |
| noisy_encodings_skqd_v1 | 754 | 95.0 | 2.5 | 2.2 | 90.3 | 0 |
| 2x3_compression_using_ai_v1 | 2235 | 57.3 | 0 | 0 | 57.3 | 0 |
| 2x4_compression_using_ai_v1 | 3788 | 34.3 | 0.6 | 0.5 | 33.1 | 0 |
| reports | 297 | 21.0 | 3.9 | 3.6 | 13.5 | 0 |
| validation | 241 | 20.0 | 0 | 0 | 20.0 | 0 |
| 2x2_compression_using_ai_v1 | 834 | 11.3 | 0 | 0 | 11.3 | 0 |
| explain | 64 | 4.0 | 0.1 | 1.9 | 1.9 | 0 |
| scripts | 92 | 2.8 | 2.8 | 0 | 0 | 0 |
| prompts | 53 | 1.2 | 0 | 1.2 | 0 | 0 |
| aer_readback_bug_v1 | 54 | 1.1 | 0.1 | 0 | 1.0 | 0 |
| src, tests, scratch, ci, proposal, env, .claude, jobs, slurm, .github, root | 433 | 2.1 | 1.1 | 0.2 | 0.1 | 0.6 |
| **total** | **24313** | **747.5** | **14.7** | **12.5** | **417.6** | **302.2** |

Untracked on disk: `ladder_2x5_2x6_v1/` 8.5 GiB, `compressed_noiseless_v1/` 102 MiB, `gpu_env_v1/` 228 KiB (all `??` in
`git status`); `paper/` 99 MiB is excluded by `.git/info/exclude`; `graphify-out/` 1.6 GiB gitignored. On-disk sizes of
`noisy_encodings_skqd_v1/` (8.9 GiB) and `2x4_compression_using_ai_v1/` (8.1 GiB, mostly Lean `.lake`) are far larger
than their tracked parts.

**Tracked but regenerable:** `five_encodings_skqd_v1/scratch/` (302 MiB; 225 MiB is `scratch/tester`, copies of worktrees
for comparisons); `validation/*.json` and `reports/*.md` of CPU gates (regenerate by running the gate; QPU and CI results
are not regenerable); `data/S2_2x4` fragments; `data/cf_trajectories` (24.6 MiB, laptop 20 min); `explain/*.html`
(generated by `explain/data/*.py`); five_encodings `results/{angles,rerank}`; noisy `compress_h/levels` (generated by
`hc_report.py`). **Raw data that is not regenerable:** `data/hardware/` (21.2 MiB of QPU counts and calibration
records), Perlmutter exports (`noisy…/results/g/inbox`, `results/h/perlmutter/import`), `ci/status`, owner decision files.
`data/quantinuum` (106.6 MiB, compiled native circuits) is regenerable from the IR but slow.

---

## 13. Fifteen replayable tasks (CPU, under 10 minutes each)

Each: `git worktree add <dir> <commit>` (or a clone checked out at the commit), run in env `coding` unless said, compare
the listed outputs with the committed copies after stripping `runtime_s` and `environment`. Expected result per item 4:
bit-identical except Lanczos last digits at 2x4.

| # | commit | command | expected outputs | runtime recorded |
|---|---|---|---|---|
| 1 | `57b3bff` | `python scripts/gate_E2.py` | `validation/E2.json`, `reports/E2_counts_codewords_decoder.md` | 15 s laptop, 4 s desktop |
| 2 | `57b3bff` | `python scripts/gate_E3.py` | `validation/E3.json`, `reports/E3_exact_references.md`, `data/references.json` | 36 s / 13 s |
| 3 | `57b3bff` | `python scripts/gate_E1.py` | `validation/E1.json`, `reports/E1_gauss_law_two_builders.md` | 427 s laptop |
| 4 | `57b3bff` | `python scripts/gate_S1.py --quick` | `validation/S1.json`, `reports/S1_support_emulation_controls.md` | 223 s full |
| 5 | `3c32216` | `python scripts/report_circuit_structure.py` | `validation/CS.json`, `reports/circuit_structure.md` | 4 s |
| 6 | `0420211` | `python scripts/laptop_L2_qiskit_check.py` | `validation/L2.json`, `reports/L2_qiskit_check.md` | 8 s |
| 7 | `5d60461` | `python scripts/laptop_L3_cz_counts.py` | `validation/L3.json` (FAIL expected), `reports/L3_cz_counts.md` | 14 s |
| 8 | `0420211` | `python scripts/laptop_L5_cudaq_check.py` | `validation/L5.json`, `reports/L5_cudaq_check.md` | 3 s |
| 9 | `89102d2` | `python scripts/gate_S2D.py` | `validation/S2D.json` (FAIL expected), `reports/S2D_device_budgets.md` | 213 s |
| 10 | `6180c6a` | `python scripts/gate_H0_model.py` | `validation/H0_model.json`, `reports/H0_model_postdiction_2x2.md` | 2 s |
| 11 | `6180c6a` | `python scripts/gate_H0.py --counts data/hardware/H0_dryrun/counts --out H0_dryrun` | `validation/H0_dryrun.json`, `reports/H0_dryrun_hardware_2x2.md` | 10 s |
| 12 | `3d5f05a` | `python scripts/cf_estimator_information.py` | `validation/CF_estimator_2x2_info.json`, `reports/CF_estimator_2x2_information_20261003.md` | 4 s |
| 13 | `3d5f05a` | `python scripts/gate_CV.py --source counts data/hardware/H0_2x2_ibm_kingston/counts --model 2` | `validation/CV_2x2_info.json`, `reports/CV_2x2_information_20261005.md` | 14 s |
| 14 | `4e979a0` | `python scripts/gate_H0_2x2.py --stage assemble --counts data/hardware/H0_2x2_dryrun/counts --dry-run --out H0_2x2_dryrun` | `validation/H0_2x2_dryrun.json`, `reports/H0_2x2_dryrun.md` | 17 s |
| 15 | `782580c` | `python scripts/gate_S2D_levers.py` | `validation/S2D_levers.json`, `reports/S2D_levers_2x2_kingston.md` | 489 s |

Alternates: `aa4da1e` H0_ddtest dry run (15 s), `cd9ce12` H0_ddrep dry run (14 s), `761369f` H0_kpilot dry run (49 s),
`230f574` CV_2x4_plan assemble (441 s), `18f29d1` SKQD_2x4 assemble (256 s), `faf8a10` QN_2x4 (0 s, analytic).
Caveats: the argument lines of rows 11, 13, 14 are taken from the scripts' docstrings and the reports' "Status" lines,
not re-run here; row 8 needs cudaq (present in `coding`); rows 6–9 need qiskit 2.5.2; only rows 1, 2, 5 were actually
run in this survey (at `0ec27650`, not at the named commits).

---

## 14. Hermes, Codex, NIM

- **Hermes:** named only as an alternative front end in `SKQD-CI-SETUP.md:208` ("start Claude Code (or Hermes)") and
  in `prompts/ROUTING.md` (rule 7: runner → NIM model, executor → Codex, planner no substitute). No Hermes run on this
  repo was found (no commit author, LOG entry, report or config; no `~/.hermes`).
- **Codex:** the manual (`proposal/…Implementation_Manual.md:13`) says the first version of Project 2 was reviewed by
  two referees, "Claude" and "Codex", who both rebuilt the 2x2 Hamiltonian and reproduced every reference number. On
  this desktop `~/.codex/` exists; its 2026 sessions have working directories `~/Work/temp` and `~/omni_recorder` (other
  projects); they mention su2qc paths only incidentally. No Codex run on this repo was found.
- **NIM models (DeepSeek, Qwen, Nemotron):** mentioned only in `prompts/ROUTING.md` as fallbacks; no run found.
- Commit authors in the whole history: Digonto 520, `skqd-auto (perlmutter)` 320, `skqd-ci (perlmutter)` 120.

---

## 15. Problems and assumptions

- `graphify query` was run once as required; on the current 100 840-node graph (scratch copies included) it returned a
  truncated, mostly irrelevant subgraph, so files were read directly. `graphify update` was not run.
- Perlmutter state is from the local `origin/perlmutter-results` ref and committed files; no fetch was made.
- LOG classification uses a stated rule; borderline rows (e.g. 13, 32) could be read either way.
- QPU totals are summed from LOG notes (some are "billed", some "execution"); no authoritative IBM usage ledger exists in the repo.
- The seeds column of item 3 is a regex over each script and can miss seeds passed in from modules.
- Report numbers come from the commands named in each section; nothing was estimated.
