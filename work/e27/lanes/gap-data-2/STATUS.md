# E27 lane gap-data-2 (MISSING DATA, slice 2 of 6)

Baseline HEAD 68e145e at build (70a50a6 at survey; 2026-12-12; working tree dirty from other lanes, none of the patch paths exist).
Engineering data only: nothing here was run in the client, nothing is claimed about client behaviour. Every quest stays closed.

## Selection (MEASURED, work/codex/arr-base/quest-status.json)

- Entries with status != 等實機 whose `reason` matches `no scene mapping|no BNpcName|spawn group|not placed|placement` (case-insensitive): 75, sorted by quest id.
- Slice 2 of 6 = index % 6 == 1: 13 quests: 65588 65645 65697 65801 65887 65959 66005 66098 66260 66585 66617 66751 70058.
- Covered by other lanes (each lane patch creates a definition file for the quest, MEASURED by `+++ b/<file>` in the patch): 65588 msq2x-24-25, 65801 job-PLD, 66098 class-PGL (also job-MNK), 66585 job-WAR, 66617 job-WHM. Not reworked here.
- Remaining 8: 6 resolved (missing datum found, definition authored), 1 partial, 1 open.

## Deliverable

`gap-data-2.patch`: 8 NEW files under `data/original-client/quests/e27-gap-data-2/` and nothing else:
`65645.json 65697.json 65959.json 66005.json 66260.json 66751.json register.json check_gap_data_2.py`.
Each quest file holds `missingDatum` (baseline gate, resolution, label, evidence), the corrected `definition` (definitions-e25d.json record with the fix applied and the resolved gate removed), `closedBecause`, `live`, and per quest `sceneMapEdits` / `questBattleEntry` / `introTourRow` / `killBinding` for the integrator. The folder is inert until merged; no shared list is edited. Merge steps are in `register.json` `merge`.

Builder (not in the patch): `build_gap_data_2.py` in this folder (repo read-only; writes `stage/` and the patch).

## Per-quest results

| Quest | Name | Baseline gate | Result | Missing datum found | Label | Still closed because |
|---|---|---|---|---|---|---|
| 65645 | 冒險者入門 (Limsa ACN) | deliver-item target 8 not placed | RESOLVED | target 8 = Aetheryte row 8 (AETHERYTE0), Level 3693860 Object 8 Type 12 Territory 129; step = same 3-ToDo tour as 65644: aetheryte UI8BL, 斯沃茲佈雷特 hand-over UI8BH (item 2000105, item counter UI8CH), 繆里 guild UI8AL. introTourRow proposed. | MEASURED (Quest listener 0 = 8; Level row; Lua defines + IsAcceptEvent + GetEventItems). Scene numbers INFERRED (same content rule as 65644) | not in playable.json / intro-tour.json yet; same live checks as 65644 |
| 65697 | 蕾亞的遺物 | steps [3] have no scene mapping | RESOLVED | seq 3 庫普魯・叩波 1003002 -> scene 5 = YesNoQuestBattle(QB 14). Generator had chained 5 after seq-2 呂凱洛 scene 4 (removed). | INFERRED: client Lua (scene 5 is the only YesNoQuestBattle, IsAcceptEvent SEQ_3 ACTOR4, Quest listener 4) + reference Sapphire SubFst055.cpp (Actor4 seq 3 -> Scene00005) | quest-battle capability closed; steps 1/2/4 order-dp; EObj 2000053/2001837 unplaced |
| 65959 | 臨時護衛 | kill target BNpcBase 130 has no BNpcName | RESOLVED | BNpcBase 130 at Level 5607530 (seq 7, 蛇蛻林) = BNpcName 3342 蛻皮蝙蝠 | INFERRED: Level row MEASURED (Object 130, T153, (93.226, 22.141, 178.035)); name from AkuTrack pack-reference: base 130 + nid 3342 observed at distance 0.0 m from the Level point, all 4 observations of 3342 within 12.1 m; elsewhere in 153 base 130 = 112 狐蝠 / 171 小狐蝠. BNpcName 3342 Column0 verbatim | event-enemies capability closed |
| 66005 | 背叛的代價 | steps [4] have no scene mapping | RESOLVED | seq 4 索扎伊・拉扎伊 1002647 -> scene 19 (Talk SOZAIRARZAI_000_30 "賽弗林…快去救救他！" + YesNoQuestBattle QB 29). Generator had chained 19 after seq-3 紋有藍色刺青的男人 scene 17 (removed). Speaker-consistent remap of seq 2-4 recorded as proposal (not applied). | INFERRED: client Lua + Quest listener 14 + ToDo 3 text; speaker key -> name by transliteration; no Sapphire script | quest-battle closed; steps 1/2/3/5 order-dp; EObj 2001734 unplaced |
| 66260 | 克拉克希奧的決心 | steps [3] have no scene mapping | RESOLVED | seq 3 克拉克希奧 1002998 -> scene 4 (FadeOut + YesNoQuestBattle QB 57); target placed: Level 3853930 T152 (-283.916, 12.378, -39.365), npcs/152.json layer QST_SUBFST091_001 quest-gated 66260. Scene 90 = SEQ_0_ACTOR0_LQ accept scene (moved to seq 0 playPlan; removed from EObj 2000983). Scene 4 removed from seq 2 科姆希奧. | MEASURED: define SEQ_0_ACTOR0_LQ = 90, scene 90 QuestAccepted, Level row, layout. INFERRED: 1002998 -> 4 (Lua + listener 2 + Sapphire GaiUsa201.cpp) | quest-battle closed; EObj 2002270/2000723/2000983 unplaced; 2000983 has no scene |
| 66751 | 食人莊園 | receiver ENpc 2003023 (莊園大門) is not in the placement files (territory 148) | RESOLVED | receiver is an EObj: 莊園大門 2003023, Level 4515177 Object 2003023 Type 45 T148 (-576.115, 68.156, 69.422), npcs/148.json eobjs instance 4515177 layer QST_SubCts101 | MEASURED (Quest listener 1 seq 255, Level, EObjName, layout) | policy gate (unlock:dungeon-unlock, not MSQ/class); eobj-interact capability closed |
| 65887 | 圍困之危 | steps [3] have no scene mapping | PARTIAL (OPEN) | MEASURED: scene 4 is the seq-2 強壯的劍術士 line (same text as 15), wrongly given to corpse 1002323; corpse scenes lie in empty handlers 5..13 (IsAcceptEvent SEQ_3 ACTOR4 UI8AL, ACTOR5 UI8BH, ACTOR6 UI8BL, then ACTOR2 -> 14, ACTOR3 -> 15). INFERRED: 5-7 / 8-10 / 11-13 per corpse. | OPEN: which empty scene per corpse; no Sapphire ClsThm200 | no definition file |
| 70058 | 超越幻想，究極武器 | steps [6] have no scene mapping | OPEN | seq 6 listener 拉哈布雷亞 1039201 (listener 24), ToDo 打倒無影拉哈布雷亞; candidate scene 30 (CUT_SCENE_CONTENT_31 + staff roll), INFERRED. IsAcceptEvent (38 branches incl. territory/player branches) does not map 1:1 | OPEN | instance 1053 / QB 5061 / duty lane duty-2 |

Also found (for the integrator, not applied to shared files): quest-battles/index.json entries are wrong for QB 14 (seq 2 呂凱洛 -> should be seq 3 庫普魯・叩波), QB 29 (seq 3 紋有藍色刺青的男人 -> seq 4 索扎伊・拉扎伊), QB 57 (seq 2 科姆希奧 -> seq 3 克拉克希奧). `questBattleEntry` in each file. The generator gate for 65645 / 66751 checks ENpc placements only and so also misreports Aetheryte and EObj targets.

## What I ran (repo read-only; scratch C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/gd2)

1. Survey: quest-status.json selection; other lanes' patches for covered quests; definitions-e25d.json, scenes/<id>.json, data/story/scenes/<id>.json (IsAcceptEvent, defines, scene methods/speakers), msq-arr.json, npcs/<T>.json, spawn-groups-e25d.json, work/codex/kill-binding (clue only).
2. Sheets read via tools/story/_msq_schema.py (named_tables/exd): Quest (Name, Id, QuestListenerParams), Level, ENpcResident, EObjName, BNpcName.
3. Sapphire 3.3 scripts in the world evidence pack (reference tier, not TC 7.3 truth): SubFst055.cpp, GaiUsa201.cpp, ManSea003.cpp. None exist for ClsThm200, GaiUse611, SubSea057, SubCts101, XxcFst503.
4. AkuTrack catalogue `work/world-evidence-pack/v5-objects/.../battle_npc_observations.jsonl.gz` streamed for base 130 in zone 153 (no extraction, no rescan of assets).
5. `build_gap_data_2.py` -> stage + patch; `check_gap_data_2.py --aku` on the stage: **6 resolved, 2 open, 5 covered; 0 errors** (MEASURED). AkuTrack note: 4 rows, nearest 0.0 m, farthest 12.1 m.
6. `git apply --check -v work/e27/lanes/gap-data-2/gap-data-2.patch` from the repo root: 8 files, exit 0. `git apply` into an empty scratch repo + checker there: 0 errors; content equal to stage modulo CRLF (global autocrlf).
7. Negative mutations (scratch neg.py, 10 cases: quest name, QB scene, wrong listener actor, BNpcName id, resolved gate left in, EObj instance, intro counter, scene 90 back on an EObj, OPEN quest with a file, closed=false): all 10 caught.

Not run: the game, any server/listener, work/e14/run-suites.sh, repo test suites, tools/job_audit/check_enemy_names.py (no playable encounter is generated by this patch; run it after 65959 is merged into an encounter), .NET build.

## Open items (top first) and shortest live measurement

1. **65887 seq 3 corpse scenes**: at 豐饒神井 (140) investigate corpse 咒術士的屍體 1002322; record the event action shown, the scene number the client accepts and whether UI8AL ticks (then 1002323 / UI8BH, 1002324 / UI8BL).
2. **70058 seq 6**: inside territory 1053, after 拉哈布雷亞 falls, record the scene played (expect 30, the staff roll) and the next sequence.
3. 65697 / 66005 / 66260 QB prompts: talk to 庫普魯・叩波 (65697 seq 3), 索扎伊・拉扎伊 (66005 seq 4), 克拉克希奧 at (-283.9, 12.4, -39.4) in 152 (66260 seq 3); each must show the YesNo quest-battle prompt (scenes 5 / 19 / 4). Needs the quest-battle capability first.
4. 65959 seq 7 at 蛇蛻林 (153, ~93, 22, 178): enemies must display 蛻皮蝙蝠 and tick ToDo 6 (needs event-enemies).
5. 65645 with OF_QUEST_INTRO=1 (ACN start): aetheryte, 八分儀 hand-over to 斯沃茲佈雷特, 繆里; three ToDo ticks and seq 255 (as 65644).
6. 66751 seq 255: interact with 莊園大門 at (-576.1, 68.2, 69.4) in 148; report scene 4 (needs eobj-interact and a policy decision on dungeon-unlock quests).

## FINAL (2026-12-12)

Integration-ready output is in `FINAL/` (patch regenerated against HEAD 26eea7f6, register.json, HOOKS.md, READY.md). Read FINAL/READY.md first.
