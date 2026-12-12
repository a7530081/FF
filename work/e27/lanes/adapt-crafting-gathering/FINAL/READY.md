# READY: adapt-crafting-gathering (2026-12-12, HEAD f61df076)

## Verdict
**ready**. The lane is inert and default-off. Even with the switch on, every step that depends on values refuses `value-open:*` until a verified `IDohValues` exists.

## Codex version
**None.** `work/codex/takeover2/adapt-crafting-gathering/` does not exist, so the code is ours.

## Files the patch adds
`FINAL/adapt-crafting-gathering.patch` adds 6 new files and edits nothing:
- `data/original-client/systems/doh-stage1/stage1.json`
- `tools/systems_pack/doh/build_stage1.py`
- `tools/systems_pack/doh/DohStage1Rules.cs`
- `tools/systems_pack/doh/test_build_stage1.py`
- `tests/Reimagined.Doh.Checks/Program.cs`
- `tests/Reimagined.Doh.Checks/Reimagined.Doh.Checks.csproj`

The patch's SHA-256 is 243898bcc88acc73091747a99909499989893a0351c369686aa6eae2fc67f0fb.

## Fixes applied (REVIEW.md)
1. Node state now outlives a visit (`DohNodeStates`). Re-opening a depleted point refuses `node-depleted`. `Attempt` reads the point's count from `DohNodeStates`, so two visits open at once share one count. The respawn time comes from `IDohValues.NodeRespawnSeconds`; null means the point never respawns.
2. `Finish` verifies every material count before removing any.
3. `Attempt` returns an explicit `Hit` field. A miss is `Ok=true, Hit=false, Reason=null`.
4. 精修 being bounded only by CP is recorded as a known simplification (STATUS.md, FINAL/HOOKS.md).
5. G-LOSS is recorded in FINAL/HOOKS.md: do not switch on for real play until FailureLoss is verified.

## Hooks the integrator must add
These are in `FINAL/HOOKS.md`.
- **A1.** `ClientQuests.ClassJobIds` gets the DoH/DoL classes 8–18.
- **A2.** `ClientQuests.CategoryJobs` gets the 11 single-class categories.
- Both anchors occur exactly once at HEAD and in the working tree.
- **A-reg.** Register the six quests through the doh-WVR, doh-MIN and doh-FSH lanes' `register.json`.
- **B1–B5.** These stay blocked until their capabilities exist:
  - B1: career and class unlock, with a SaveStore migration.
  - B2: an `IDohBag` adapter plus the NpcTrade answer.
  - B3: move the rules into `src/Reimagined.Runs` and add `Doh` to the suites.
  - B4: crafting wire.
  - B5: gathering wire.
- **Gates.** G-NODE (keep one `DohNodeStates` per character) and G-LOSS.

## Switch
`OF_DOH=1`, read on every call. Unset means every entry answers `doh-disabled` and changes nothing.

## What it makes playable after integration
**0 by itself.**
- **Six intro quests: no item, the doh lanes register them.** 65725 and 66070 (WVR), 65728 and 66133 (MIN), 66670 and 66643 (FSH).
  - They are 所有職業 and carry no item requirement, so A2 does not affect them.
  - They still need the guild-join YesNo carrier and the class-change prompt. Both are live questions (doh-WVR a and b).
- **33 item hand-over quests (stage1.json `kind` item-hand-over).**
  - Needs B2: the `IDohBag` adapter, plus a live NpcTrade capture with a bag item (STATUS live item 3).
  - Needs B1: career and class.
- **Crafting (26 recipes).**
  - Needs the crafting packets (OPEN).
  - Needs a verified `IDohValues`: base progress and quality, durability cost, macro efficiency, HQ table, EXP and failure loss.
  - First measurement: the 草線 window maxima and the client IPC log (STATUS live item 1).
- **Gathering (21 items, 379 points).**
  - Needs a live capture of the gathering node packet at 30409 (STATUS live item 2).
  - Needs attempts, chance, yield, EXP and respawn.
- **Fishing.** OPEN (DESIGN section 6), and aligned with c5-sys-fishing.

## Checks run
All of these ran in scratch outside the repo, and nothing ran in the game or on a server.
- `git apply --check FINAL/adapt-crafting-gathering.patch` from the repo root: OK.
- A real apply into an empty scratch repo: OK.
- `dotnet build tests/Reimagined.Doh.Checks` (TreatWarningsAsErrors, private artifacts path): 0 warnings, 0 errors.
- **DOH STAGE1 CHECKS 48/48.** That is 41 earlier checks plus 7 new ones:
  - depleted point refused;
  - respawn edge before and at the provider time;
  - OPEN respawn stays depleted;
  - resume of the remaining attempts;
  - two visits opened at once share one count, so a second open visit cannot add attempts;
  - no partial take on `materials-changed`.
- `unittest test_build_stage1.py` with E27_TC set to the installed TC root and E27_SRC set to the repo: 6/6 OK, including rebuild-equals-shipped. Every name and id in stage1.json was regenerated from the installed TC sheets, and the result is byte-identical.
- Not run: work/e14/run-suites.sh, the game and the servers.

## Conflicts with other lanes
- **File paths.** No other lane patch touches these 6 paths. This was an exact, case-insensitive scan of every `diff --git` path in `work/e27/lanes/*/*.patch` and `*/FINAL/*.patch`.
- **A1/A2 anchors.** No other lane's HOOKS replaces them.
- **Future ClassJobIds edits.** c5-dt-jobs, c5-hw-jobs, c5-sb-jobs and c5-shb-jobs note that `ClassJobIds` ends at NIN=30. If any of them later extends that same line, merge both into one replacement.
- **Quest ids.** The six A-reg ids belong to doh-WVR, doh-MIN and doh-FSH, so this lane defines no quest ids of its own.
- **wire-gathering.** It does not call `GatheringStage1` directly. Its `RemainingSource` and `YieldSource` (`wire-gathering/HOOKS.md` :52) are where B5 connects. That glue does not exist yet; when it is written, it must pass one `DohNodeStates` per character and branch on `Hit`.
