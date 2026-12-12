# Lane class-GLA (劍術士 class quests Lv5-30) - STATUS

Labels: MEASURED = a sheet row / project dataset row was read in this pass; INFERRED = derived from such rows, not stated by a source; OPEN = no local source decides it. Nothing here was run in the client or against a server; all checks are engineering checks of data.

## Result in one paragraph
**Zero quests were registered.** The front-served capability set is {guild-join, scene-zone-move, hand-over, cutscene} (MEASURED: `git show HEAD:src/Reimagined.Runs/ClientQuests.cs` line 101, `git show HEAD:work/original-client-run/event_flow.py` line 370; the writer's working tree has the same set). Each of the seven GLA class quests of Lv5-30 (65792, 65797, 65824, 65798, 65799, 65800, 65801) needs at least one capability outside that set, so no definition file was written (a playable-shaped file for a blocked quest would only repeat `definitions-e25d.json`). The default-off trial paths (`tools/quest-trials/emote.json` rows are `enabled:false`, `OF_QUEST_EVENT_ENEMIES`, `OF_QUEST_BATTLE`, `OF_QUEST_TRIAL`) were not counted as served. Delivered instead: exact blocker rows per quest, an independent checker, and corrections to Codex's entries.

## Patch
`class-GLA-01-blockers-checker.patch` (new files only, `git apply --check` from the repo root passes against current HEAD plus the writer's uncommitted tree):
- `data/original-client/quests/e27-class-GLA/register.json` - `register: []`, `held` = one reason per quest. Nothing reads this folder (inert).
- `data/original-client/quests/e27-class-GLA/blockers.json` - generated rows per quest: capabilities, unserved capabilities, gates, step needs, NPC/EObj placements (territory, Level row, position), emote rows, event-enemy rows (BNpcBase, Level row, BNpcName, binding label, spawn-dataset membership), hand-over EventItems, quest-battle entry, scene-map gaps.
- `tools/e27/class_gla.py` - `build` (regenerate blockers.json) and `check`.
- `tools/e27/test_class_gla.py` - 17 checks (positive, determinism, three register negatives, stale-file negative, three TC-sheet negatives).
Switches: none; no existing file is touched, nothing imports the new files.

## What the checker validates (`python -I -B -X utf8 tools/e27/class_gla.py check [--root R] [--exd EXD]`)
- Served set re-read from `ClientQuests.cs` text; `register.json` lists only quests with all capabilities served and covers every scope quest; every held quest has an unserved capability or a gate.
- blockers.json equals a fresh build from project data (staleness).
- Project datasets: every target ENpc is in `data/original-client/npcs/<terr>.json` with the same name and position (<=0.5); every placed EObj likewise; every event-enemy Level row is in `spawns/<terr>.json separate.levelSheet` with the same base; the base is NOT in ambient field spawns (so the enemies exist only as quest placements); the legacy twin name agrees with the bound BNpcName.
- TC sheets (read through `tools/job_audit/local_excel.read_sheet`, independent of the JSON copies): Quest name, ENpcResident names, EObjName names, Level rows (object id, territory, position, type 9 for BNpc), BNpcName displayed names, Emote name vs todo text, EventItem names. A sheet that cannot be read is reported OPEN, never passed.
- Last run: 283 passed, 0 failed, 14 open (the open lines are listed below).

## Blockers per quest (rows: blockers.json)
| quest | Lv | unserved | rows behind it |
|---|---|---|---|
| 65792 粉碎戰斧的劍風 | 5 | emote, event-enemies (hand-over is served but needs OF_QUEST_ALLOW_HANDOVER=1) | emote 23 展示 (Emote sheet MEASURED) on 4 ENpc 1003984/1003990/1003992/1003994 (placed in territory 130, npcs dataset; the definition has no Level row for them) qty 4, then 法爾莫爾 1004222 (Level 3995609, 130) qty 1; seq 6 enemies base 1246 Level 3968834 -> 1179 粗野的斧術士 and base 1390 Level 4148249 -> 1178 疾風怒濤 法爾莫爾 (territory 140; both INFERRED, see below); EObj 運輸商品 2001408 (Level 3972501) / 2001409 (3972503); EObj 2001725 has no placement anywhere; deliver EventItem 2000524 運輸商品 to 害怕的商人 1003985; scene map: seq 1, 2, 5, 6, 7, 255 order-dp only or unmapped, scene 25 shared |
| 65797 折斷長槍的劍光 (start variant) | 10 | eobj-interact, event-enemies, quest-battle | base 1245 Level 3976825 / 3976826 (territory 141) -> 923 黑影之民傭兵, todo qty 2; wait-at-location EObj 指定地點 2001426 (Level 3976856, 141); quest battle 19 (territory 253 e0019, levelSync 14); seq 4 and 5 order-dp |
| 65824 same name (join variant) | 10 | same three | same enemies but todo qty 1 (counter conflict OPEN); wait EObj 2001756 (Level 4167293); QB 19 entry scenes 5/7 |
| 65798 箭雨中的勝機 | 15 | event-enemies, quest-battle | base 1244 Level 3982631 / 3982632 (145) -> 1177 蜥蜴人破壞者 (name from step text, MEASURED), todo qty 1, two placements; EObj 2001430-2001433, 2001727 unplaced; QB 20 (territory 254, levelSync 19), entry head 27 / prompt 40 at order-dp; seq 4 no scene; grants 投盾 (Action 24) |
| 65799 蠢動的黑暗 | 20 | eobj-interact, quest-battle (hand-over served-with-switch) | EObj 襲擊現場 2001434 (Level 3983423, 141); 2001726 unplaced; hand-over EventItems 2000402 特製治療劑 / 2000403 蠍紋戒指; QB 21 (255, levelSync 24, entry actor 密拉 1004092 scenes 17/18 join); seq 2, 3, 5 order-dp |
| 65800 利劍與鐵拳的交鋒 | 25 | event-enemies, quest-battle | base 1243 Level 3986472 (140) -> 1305 鉗蠍幫貞潔術士; one Level row but the step wants "enemies" (todo qty 1, Lua counter max 0; 3 listings x2): kill requirement OPEN; QB 22 (256, levelSync 29, entry 露露茨 1002277 scenes 5/6); seq 5 EObj 2001742 unplaced, scene 7 order-dp |
| 65801 納爾札爾雙劍 | 30 | event-enemies, quest-battle (hand-over served-with-switch) | enemies base 1240 (Level 3995643) / 1241 (3987754) / 1242 (3987753), territory 146, no BNpcName bound; EObj 毒藥交易帳單 2001435 / 拉爾戈的膽汁 2001455 have names (EObjName sheet) but no placement; hand-over EventItems 2000404 / 2000411; QB 23 (257, levelSync 34, entry 納爾札爾教團的祭司 1004142 scenes 10/11 structure) |

Out of scope: 66591 自由騎士的誓約 (Lv30) is the PLD job quest, not a GLA class quest.

## Corrections / verification of Codex round2-fixes/jobs (starter + advance), GLA entries
MEASURED agreement: 65789 first scenes 0 / 1 / 5 (`scenes/65789.json`); issuer 露露茨 1002277 and mentor/report 密拉 1001739; 3 kills each of 星點栗鼠 / 大黃蜂 / 猛烈鼩鼱 (todo qty 3 each) and all three exist in `spawns/141.json` ambient (50 / 92 / 71, Lv 1-2 / 1-4 / 3-4). 65792 prerequisites (65789 or 65822), emote id 23 = 展示, item 2000524 = 運輸商品, 4 + 1 emote targets and quantities; 65797 prerequisites all of 65792 + 65789, kill qty 2 = TC ToDoQty, system reward 6 (妖怪大辭典); 65824 no system reward; 65798 prerequisites any of 65797/65824, Action 24 投盾 (`progression/GLA.json` unlockLink 65798), EntryScenes 40 = QB 20 promptScene (order-dp).
Corrections / caveats:
1. **65792 seq 6 `event-death` Count 2.** TC todo 5 ("調查運輸商品 打倒斧術士") has ToDoQty 1 (class-GLA-PLD.json), while two Level rows exist (3968834, 4148249). Count 2 is a choice, not a sheet value; Codex also drops the two EObj interactions (2001408 / 2001409) that the same step lists, so whether the enemies appear on interact is not modelled. OPEN.
2. **65792 seq 1 `Distinct: true`.** The client Lua `isAcceptEvent` only stops accepting once UI8AL >= 4 for the four actors (ACTOR1-4); it does not say each actor counts once. Per-actor dedupe is INFERRED. The Lua also lists four more emote-accepting actors (1003983, 1003991, 1003993, 1003989, unnamed in ENpcResident) with no counter condition; Codex's goal ignores them (acceptable only if they do not count: INFERRED).
3. **65798 seq 1 `kill-UI8AH` Count 1.** Equals the TC ToDoQty (1) but two placements exist (3982631, 3982632) and the Lua `todoArgs` carries no max (0). Codex accepted 65798 on qty 1 and rejected 65824 for the same qty-versus-placements pattern: the policy is inconsistent. The plan note "UI8AH max 2 (Sapphire)" could not be re-found in any local file (grep ClsGla150 hits no Sapphire text). OPEN.
4. **65797 EntryScenes [5].** Quest battle 19's file derives its entry (head 5, prompt 7) from the 65824 variant (`fileOwnerQuest` 65824). For 65797 the scene map lists seq 3 scenes [3, 5] and seq 5 order-dp; scene 5 as the prompt is INFERRED by analogy, not stated for 65797. 65824 [7] and 65798 [40] agree with the file.
5. **wait-at-location Action 10 (65797) / 12 (65824).** Both are EventAction rows named 等待 (MEASURED, EventAction sheet) differing only in Column5 (2 vs 5, meaning not read); they are the Quest sheet's EVENT_ACTION_WAITING tag values per variant, consistent with Codex.
6. 65801-adjacent: Codex stops at Lv15; 65799 / 65800 / 65801 have no Codex entry (this lane only documents their blockers).

## Name bindings (AGENTS rule: BNpcName verbatim from the TC sheet, placement evidence separate)
- 1179 粗野的斧術士, 1178 疾風怒濤 法爾莫爾, 923 黑影之民傭兵, 1177 蜥蜴人破壞者, 1305 鉗蠍幫貞潔術士: displayed names MEASURED against the BNpcName sheet. Binding of base -> name: 1177 MEASURED-static text match (step text); the others INFERRED (Garland sole pairing) with extra reference support: `spawns/<terr>.json separate.levelSheet[].legacyTwin` ties the client Level row id to a Sapphire 3.3 layout instance of the same base at distance <= 0.001 m (layers QST_CLSGLA050_002 / 100_001 / 150 / 250_001). Reference tier, not client evidence.
- 65792 base 1390: 1178 is supported by the territory-140 twin (Lv5, same layer as the quest) while `spawns/138.json` names the same base 908 蠻橫的保鑣 for another territory: the old 908/1178 ambiguity now has a same-territory, same-level twin for 1178. Still INFERRED; confirm in client.
- 65801 bases 1240 / 1241 / 1242: no binding. The reference twin in layer QST_CLSGLA_300_001 suggests 1304 鉗蠍幫寬容術士 / 929 鉗蠍幫節欲術士 / 974 不法之徒弓術士 (candidates only, NOT bound; the content stays closed).
- None of these bases is in ambient field spawns: the enemies exist only as quest placements, so a field-spawn lookup cannot supply them.

## What I ran / could not run
Ran: `class_gla.py build` (read-only against the repo, output to scratch), `class_gla.py check` (283 passed, 0 failed, 14 open), `test_class_gla.py` (17 passed, 0 failed) with the venv python `-I -B -X utf8`, in a scratch tree where the patch was applied to an empty git repo; `git apply --check` from the repo root passes. TC exd folder and the sheets were read through the existing `local_excel` (read-only); nothing rescanned.
Not run: dotnet (no C# touched), the front tests, any client or server, `tools/job_audit/check_enemy_names.py` (no enemy source was generated).
Open lines of the checker: 11 EObjs without any placement or territory (2001725, 2001430-33, 2001727, 2001726, 2001742, 2001435, 2001455, 2001743) and the three 65801 enemy names.

## Questions only a live session can answer
- 65792: which interaction spawns which of the two enemies, how many must fall (todo qty 1 vs two placements), whether the emote counts per actor or per use, and the real name shown for base 1390.
- 65797 / 65824 / 65798: kill counter (2 vs 1) and the quest-battle prompt scene numbers; what the wait EObj (EventAction 等待) does on trigger.
- 65800: what the single Level row 3986472 spawns (1 or 3 enemies).
- 65801: displayed names of the three event enemies; where the two named EObjs stand.
- Quest-battle enemy names and behaviour (19-23) stay OPEN in every source.
