# rotation-ACN FINAL (2026-12-12, regenerated against HEAD cd242cec)

## Verdict
**ready**, in two steps:
- **0001 is inert.** It adds new files only and can be applied now.
- **0003 + 0002 are the activation set.** They have no off switch (see Switch). Apply them only when a live ACN/SMN rotation change is intended, then rerun the Server.Checks pacing matrix.
- Order: 0001, 0003, 0002. Never apply 0002 without 0003: the catalog then refuses to load because of unknown ability ids.

The lane has no row in any WAVE*-SUMMARY.md.

Everything below is engine-only evidence from a scratch copy. Nothing was run in the client, on the host, or in a party.

## Version chosen
- No Codex version exists. `work/codex/takeover2/rotation-ACN` is absent, and a grep of `work/codex` finds no mention of this lane.
- The lane's own version is used. REVIEW.md had no must-fix items, so the content is unchanged.
- The three patches were regenerated from a scratch git tree built from `git archive HEAD` (cd242cec). 0002 is about 12 KB smaller than the lane copy only because of different diff hunking. Applying the FINAL patches to a fresh HEAD tree gives a tree identical to the one tested (`git diff` empty).

## Files the patches add or change
- `rotation-ACN-0001-new-files.patch` adds new files only:
  - `data/jobs/arcanist-rotation.json` (16 abilities, no jobs)
  - `tests/Reimagined.ArcanistRotation.Checks/` (Program.cs and csproj)
  - `tools/job_audit/check_acn_rotation_sheet.py`
- `rotation-ACN-0003-manifest-line.patch` adds one line, `"arcanist-rotation.json"`, after `"arcanist-starter.json"` in `data/jobs/catalog-manifest.json`.
- `rotation-ACN-0002-activation-class-files.patch` changes the ACN/SMN blocks only:
  - `data/jobs/arcanist-starter.json` (ACN and SMN blocks; SCH untouched)
  - `data/jobs/curated/acn.kit.json` and `smn.kit.json` (7 gauges, `projectAbilities` with `pool: false`)
  - `data/jobs/spec-rotations/acn.json` and `smn.json` (Lv1-51 brackets)

## Hooks the integrator must add
- None in code.
- Optional: add `tests/Reimagined.ArcanistRotation.Checks` to the suite list. Run it with `dotnet <dll> <root>`; it should report 21 passed.
- After any `tools/job_audit/spec_rotations.py` regeneration, rerun `work/e27/lanes/rotation-ACN/build_acn_hooks.py` on the tree. The generator overwrites the ACN/SMN brackets.

## Switch
- There is no new switch: applying 0003 + 0002 is the activation.
- The rotation then runs under the existing `OF_SPEC_ROTATION`, which is on by default. `OF_SPEC_ROTATION=0` makes the E21 planner ignore the new actions.
- Unlike the sibling overlay lanes, this one cannot be switched off by an environment variable, because the activation is catalog data (`allowedSkillIds`).

## What it would make playable
- **0 quests, 0 duties, 0 items.** The lane changes the automatic rotation of ACN 巴術士 / SMN 召喚士 (Lv1-50) for the player and for AI party members.
- Each item still needs a live measurement or a capability:
  1. **Client acceptance of server-driven effects** for Action 25798 / 25800 / 25802-25810 / 25814-25816 (summons, gem forms): icons, pet VFX, and whether the Carbuncle pet actor must be spawned first. Needs a live session.
  2. **Gauge wire.** `work/original-client-run/gauge_wire.py` (ClassJob 26/27) encodes only aetherflow, so the client gauge shows no favour or attunement. This needs the byte layout, which is UNKNOWN.
  3. **Quest-complete flag packet.** 黃寶石召喚 (66639), 中毀滅 (65997) and the Egi summons (66627 / 66628 / 66631) may stay greyed in the client until the flag is sent. That packet is UNKNOWN. Under the live default `OF_QUEST_LOCK_INTERIM=1` the server already treats them as owned.
  4. **Live cast timing** of 紅寶石毀滅 (2.8 s cast) and 綠寶石毀滅 (1.5 s recast).
  5. **Not modelled** (STATUS OPEN 1-7): the 乙太蓄能 potency bonus, attunement expiry, GCD utilities run as weaves, attuned 中毀滅 forms, trait 471, pet position, role actions.
  6. **Lv52 cliff.** The Lv52+ brackets are untouched, so a Lv52+ ACN/SMN falls back to the old generated lists: Ruin + Energy Drain, with no Fester and no summons. Out of this lane's Lv1-50 scope.
  7. **Not re-measured:** the Server.Checks pacing matrix for ACN at Lv1-50 and `evidence/jobs/quest-lock-interim.json`. Server.Checks needs host state that the scratch copy does not have.

## Checks run (scratch: %TEMP%/claude/s/190163945200/scratchpad/rdy4-rrh-acn-arc-cnj; base = HEAD cd242cec, patched = base + FINAL 0001/0003/0002)

| check | base | patched |
|---|---|---|
| `git apply --check` from the repo root (each patch, then all three in order) | - | OK |
| real apply to a fresh HEAD tree, compared with the tested tree | - | identical |
| build (work/engine_route/dotnet, -m:1, private artifacts) of ArcanistRotation, JobEngine, Runs, Combat checks and JobSim | 0 errors | 0 errors |
| Reimagined.ArcanistRotation.Checks | - | **21 passed, 0 failed** |
| check_acn_rotation_sheet.py (TC exd, read-only) | - | **113 values match, 0 mismatches (16 abilities)** |
| JobEngine.Checks (needs the git-ignored input `evidence/jobs/quest-gates-applied.json`, copied read-only into scratch) | 55/0 | 55/0 |
| Combat.Checks | 115/1 | 115/1, the same list |
| Runs.Checks, run from the scratch tree as cwd | 37/0 | **37/0** |
| `build_acn_hooks.py` on fresh HEAD + 0001, compared with the 0001+0003+0002 tree | - | identical |
| JobSim `rotation` / `roles` / `starters` | 0 failures | 0 failures; goldens unchanged |

Notes on the table:
- **Combat.Checks:** the one failure, `territory_totorak_pack_present`, needs `state/conversion-cache`, which is deliberately not copied.
- **Runs.Checks finds its project root from the working directory, not from argv.**
  - My first five Runs.Checks runs started in the session directory, so they found and tested the **main tree** (HEAD data), not the patched scratch tree. Those results (36/1 or 37/0, with the failure `deferred_writer_survives_process_kills...`) say nothing about this lane.
  - Those runs also overwrote two git-ignored check outputs in the main tree: `evidence/run-checks-v31.json` and `evidence/client/creation/hair-eligibility-authority.json`, at 22:35. Both now hold the result for HEAD data; the suite normally rewrites them.
  - Those runs also created temp folders under `state/run-checks/`, which the checks remove themselves. `state/server-v31/careers.json` was read and copied, not changed (`realSaveUnchanged`).
  - The rerun was made with cwd set to the scratch trees. A copy of `docs/MASTER-SPEC-V3.1.md` from HEAD serves as the root marker there. Base and patched both give 37/0.
- **JobSim starters:** its golden includes ACN/SMN/SCH scenarios and is byte-identical (EOL aside) to `tests/Reimagined.JobSim/starters-golden.txt`. No golden patch is needed.

Not run: Server.Checks (needs host state), run-suites.sh (forbidden), any game, server or listener.

## Conflicts with other lanes
- **Files:** no other patch under `work/e27/lanes/*` (including FINAL folders) touches these files:
  - `catalog-manifest.json`, `arcanist-starter.json`, `acn.kit.json`, `smn.kit.json`
  - `spec-rotations/acn.json`, `spec-rotations/smn.json`
  - `arcanist-rotation.json`
- **Ability ids:** none of the 27 `register.json` files defines the new ability ids (`acn.*` and the smn Egi summons).
- **Manifest:** if another lane later appends to `catalog-manifest.json`, add the line by hand.
- **SCH:** SCH is untouched here; the job-SCH lane owns it.
