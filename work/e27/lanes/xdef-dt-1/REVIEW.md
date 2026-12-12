# REVIEW xdef-dt-1 (read-only review, 2026-12-13)

Verdict: **integrate** (data only; merge after blk-npcs-dt, as HOOKS.md says). One minor nit, no blocker.

## Checks
- Applies: `git apply --check --whitespace=error 0001-e28-xdef-dt-1.patch` passes against the working tree (MEASURED).
- New files only: 87 `diff --git` entries, all `new file mode`, no `--- a/` lines, so 0 modifications or deletions (MEASURED). All under `data/original-client/quests/e28-xdef-dt-1/`: 42 quest JSON, 42 scene JSON, register.json, check.py, test_check.py.
- Inert: register.json says `registered/enabled/live: false`. No source file under src/ refers to the folder, and the only recursive directory enumerator in src/Reimagined.Runs (JobData.cs) reads the jobs folder, not quests (MEASURED by grep). HOOKS.md step 6 correctly says no consumer exists.
- Absolute user paths: no `C:/Users`, username or user home path. The only absolute path is the default `--exd` of the installed TC sheet folder `D:/Download/FINAL FANTASY XIV TC/...` in check.py and test_check.py. It is overridable by `--exd`, `E28_EXD` or `E27_EXD` and matches project convention. Nit: not a blocker.
- Names, ids and levels spot-checked against the repo's sheet-derived `data/story/msq/quests/<id>.json`. I ran a script over all 42 quests: name, nativeId, issuer enpc id and name, issuer Level row, issuer position, level and previous-quest list. **0 mismatches** (MEASURED). I also searched the installed TC sheets directly. ContentFinderCondition holds 叢林激流生息河岸, 通天絕壁沃克佐莫山 and 艷翼蛇鳥殲滅戰. ENpcResident holds 利努哈努, 烏克・拉瑪特 and 豐讓丹. Quest_65536_tc holds 船匠烏克・耶伏. Duty ids in the quest files (InstanceContent 94/92/20093 with CFC 826/824/832) match the STATUS text. That is well over 12 distinct data points.
- Potencies, recasts and unlock levels: not applicable. This is quest data and has no skills.
- Web-informed parts: none. STATUS says every datum is local. Kill-target `referenceCandidates` come from the local world-evidence pack and are labelled reference-only, not bindings. That is the correct handling of the BNpcName rule: the 10 BNpcBase groups stay `unresolved`.
- Nothing invented: unknowns are carried as explicit open items (153 in total: scene-pin 123, eobj-not-placed 13, kill-name 10, todo-trigger 6, quest-battle-row-missing 1). QuestBattle 5068 is flagged missing (`dataFilePresent: false`, empty territory list) instead of being filled in. Order-dp pins (328) are labelled candidates only.
- Tests: test_check.py has real assertions. It runs the checker on the real data plus 32 mutation cases and fails on any miss. I did not run it, per the no-suites rule, so the "33 cases / 0 problems" claim is the lane's own and was not re-measured by me.
- STATUS honest: it says "never seen in the client", "not playable yet", and lists play gates and open counts per quest. It does not claim playability. The without-overlay result (1078 NPC-table mismatches) is stated openly, and HOOKS.md orders the merge correctly.

## Notes for the integrator
- Merge blk-npcs-dt first. check.py needs its NPC tables, or you get the 1078 mismatches.
- The lane's own claims (0 problems, 33 cases) should be re-run once after merge. That is not part of this read-only review.
- The patch is about 3.9 MB of JSON. Consider whether you want it in git, given the large-asset exclusion rule. It is not an asset, only data.
