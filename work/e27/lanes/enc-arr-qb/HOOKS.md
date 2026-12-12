# HOOKS: enc-arr-qb

The patch adds new files only and edits no existing file. Nothing reads `data/original-client/encounters/e28-arr-qb/` until the hooks below are added. MEASURED: `grep -rn e28-arr-qb src work/original-client-run` returned nothing at HEAD 182ae008.

## Apply order
1. `git apply work/e27/lanes/blk-qb-enemies/blk-qb-enemies.patch`. This is needed only to re-run the generator, because its default `--bindings` path points at that file. The data files themselves are self-contained.
2. `git apply work/e27/lanes/enc-arr-qb/enc-arr-qb.patch`
3. Run `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/quest-battles/e28_arr_qb/check_e28_arr_qb.py --selftest`. Expected output: 0 issues and 15/15 mutations caught.

## One-line hooks (integrator adds them; switch `OF_QB_ENCOUNTERS=1`, default off)
- **Check suite.** Add this line where the integrator lists data checkers:
  `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/quest-battles/e28_arr_qb/check_e28_arr_qb.py`
- **Dataset path.** In `src/Reimagined.OriginalFront/Program.cs`, inside the `dataset` lambda (about line 287), add this branch before the `spawns/encounters` fallback. `activeQuestBattle` is the QB id the quest-battle instance host has open; that host does not exist yet.
  `: Environment.GetEnvironmentVariable("OF_QB_ENCOUNTERS") == "1" && activeQuestBattle(id) is int qb && File.Exists(Path.Combine(project, "data/original-client/encounters/e28-arr-qb", $"qb-{qb}.json")) ? Path.Combine(project, "data/original-client/encounters/e28-arr-qb", $"qb-{qb}.json")`

## Code the hook needs, which is not a one-liner and is not in this patch
These come from a reading of `src/Reimagined.Server/FieldWorld.OriginalSpawns.cs` (INFERRED from code, not run):
- **Wave gate.** The loader (`:44-108`) spawns every `ambient[]` point at once. Waves must be released per `x_encounter.wavePlan` (by `spawnId` = `m<territory>.<instanceId>`). Without a gate, every wave and the boss appear together.
- **No respawn.** `:107` uses `Math.Max(5, popIntervalRaw)`, so every placement respawns after 5 s or more. Quest-battle enemies must not respawn, otherwise the win condition can never be met.
- **Aggro.** `:66-67` maps only sense 1 or 2. 870 of 1200 points carry the Sapphire raw `sense [3,0]` or similar, so the loader reads them as passive. The wave gate must aggro released members onto the player and allies. Sapphire's scripts do the same with `hateListAdd`.
- **Win and loss.** Read `x_encounter.winCondition` (adapted: every ambient enemy of every wave defeated). Helpers, unbound rows and `duplicateLevelRows` are outside `ambient[]` and must not be counted.
- **Boss fallback.** Use `bosses[].fallback` (改編): an auto-attack, plus `fallback.usesActionIds` on TC recast. HP comes from `hp.fallback.value` (monster-hp-v3, rank x1) while `hp.evidence` is OPEN.

## Conflicts
- **Territory overlap.** 11 QB territories already have an auto-loaded file in `data/original-client/spawns/encounters/`: 248, 266, 267, 268, 269, 270, 271, 273, 274, 317 and 318. With the hook on, the e28 file must take precedence for the active QB.
- **Duty lanes.** There is no overlap with the duty lanes. MEASURED: duty-1..3 and blk-duty-bosses territories ∩ QB territories = ∅.
