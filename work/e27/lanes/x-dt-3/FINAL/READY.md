# READY: x-dt-3 (2026-12-12, HEAD 26eea7f6)
## Verdict
**ready-data-only.** An inventory plus 12 inert drafts. Nothing becomes playable by itself.
## Codex version
**None.** work/codex/takeover2/x-dt-3 does not exist. Codex dt-base (routes/main.json order, per-quest clue folders) was used only as a cross-check; the lane's own check already asserts that its order equals Codex main.json.
## Files the patch adds
FINAL/x-dt-3.patch (identical bytes to x-dt-3-e27-definitions.patch; SHA-256 25121da824b31e7da50647b0313259c975499cdb08f87f387de3a738bb058bc8) adds 18 new files and edits nothing, all under data/original-client/quests/e27-x-dt-3/: build_xdt3.py, check_xdt3.py, inventory.json, inventory.md, register.json, territories.md, and 12 drafts (70480, 70483, 70489, 70492, 70494, 70781, 70784, 70786, 70839, 70900, 70906, 70909). FINAL/register.json is a copy of the patched register.
## Fixes applied
- STATUS.md OPEN item 2 corrected: 7.1-7.3 main story IS present (CORRECTION-7x.md: 100 + 7 + 8 + 10 quests, ending at 70909 = 7.3 finale). The patch itself never contained the wrong claim (grep of patched files: none), so the patch is unchanged.
## Hooks the integrator must add
None. Nothing reads this folder. Switch name: none (data only; register.json registered/enabled/live all false).
## Quests / duties it would make playable
0 now. Slice = 41 quests (70480-70909; 7.0 tail 16, 7.1 7, 7.2 8, 7.3 10). 0 listed in register quests[]. 12 drafts use only served capabilities. Each still needs:
- NPC data for 28 Dawntrail territories (data/original-client/npcs/<t>.json, none exist; shortest measurement: run the NPC-placement builder for 1186 and confirm the file);
- scene dispatch measured in the client (29 quests complete=false, 6 inferred-order);
- closed capabilities: eobj-interact 28 quests (4 area-only: 70484, 70490, 70903, 70908), instance-duty 5 (70481, 70495, 70782, 70840, 70907), event-enemies 4 (70486, 70487, 70842, 70902; no BNpcName binding), quest-battle 1 (70785 QB 5081), emote 1.
Quests blocked only by territory: 70480, 70483, 70839, 70909 (first candidates). Best case after territory data and scene acceptance: 4 playable; 12 if scene dispatch of all drafts is measured. Nothing is client-verified.
## Checks run (scratch apply outside the repo, repo sheets read-only)
- git apply --check at HEAD: OK.
- check_xdt3.py with XDT3_ROOT=repo, XDT3_DIR=scratch folder: 0 failures; --selftest: 0 failures, 8 planted mistakes caught.
- Independent spot check: 10 random inventory names vs data/story quests: 10/10 equal. The earlier review also compared 41 quest + 82 NPC names, 0 mismatches.
- Not run: game, server, dotnet, run-suites.
## Conflicts with other lanes (register.json compared)
- No quest id shared with x-dt-1/x-dt-2/x-ew-*. No file path collision (own folder).
- c5-dt-duties FINAL register defines the duty/solo-battle content for 70481, 70495, 70782, 70785, 70840, 70907. Complementary, not a duplicate: this lane lists those quests as closed (instance-duty / quest-battle). Even after c5-dt-duties lands, the instance-duty capability is not in FrontServedCapabilities, so these stay closed until the integrator opens it.
- c5-dt-currents FINAL register lists 70480 and 70494 as "x-dt-3" (it defers to this lane); no duplicate definition.
