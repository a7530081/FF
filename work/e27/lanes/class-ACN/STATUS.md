# e27 lane class-ACN (巴術士 class quests Lv5-30)

Patch lane: nothing in the main tree was touched except this folder. ENGINEERING CHECK ONLY: nothing was run in the client or against a server.
(Name note: TC sheet name is 巴術士 = ACN, ClassJob 26; "秘術士" in the task line is read as the same class.)

## Result
**No ACN class quest of Lv5-30 needs only served capabilities and is not already registered, so no per-quest definition file was authored** (`register.json` `quests` is `[]`). One quest, 66639 黃玉的魔紋 (Lv15), needs no unserved capability but is already in `playable.json` (so a second definition would be a duplicate; the checker fails if one is registered); it stays unreachable because its prerequisites 65992/65993 need a quest battle (`reachableFromServedOnly false`). The other 7 are blocked, exact blockers below.

## Patch: `class-ACN.patch` (plain `git apply`; `git apply --check` passes at HEAD 35d2c69 with the writer's uncommitted edits present; it ADDS 5 new files, edits none)
- `data/original-client/quests/e27-class-ACN/register.json`: inert data, nothing loads it. `servedCapabilities`, `quests` ([]), `alreadyPlayable` (66639), `blocked` (7, with needs, per-step blockers, kills with spawn availability, NPC placement flags).
- `tools/e27-class-acn/_common.py`, `build_register.py` (regenerates the register; writes only `--out`), `check_class_acn.py` (checker), `test_check_class_acn.py` (13 tests).
Switches: none. Nothing is registered anywhere (no playable.json / QuestCatalog / bridge_front / trial change).

## Blockers (MEASURED = rows of definitions-e25d.json / class-ACN-SMN-SCH.json / install sheets / npcs / spawns / quest-battles)
Served now (MEASURED event_flow.py:374 = ClientQuests.cs:105, checker confirms equal): guild-join, scene-zone-move, hand-over (needs OF_QUEST_ALLOW_HANDOVER=1), cutscene.

| quest | Lv | needs | exact blocker |
|---|---|---|---|
| 65991 創造現實的魔紋 | 5 | eobj-interact, event-enemies | seq1 kills 渡渡鳥 (BNpcName 393, area 135: 1 spawn group) and 小曼德拉草 (405; 134/135), counter max 3, are servable. seq3 todo 「調查和風陸門南邊的〔…〕」 = EObj 訓練用的木箱 2002266/2001889 (placed in npcs/134) spawns two event enemies BNpcBase 39 at Level rows 4260926 and 4260927 (T134 map 15; Level sheet Object 39 for both): no BNpcName in the listener rows (name 樹生蛞蝓 for base 39 is only a legacy/INFERRED pairing, OPEN). seq4 「獲取〔…〕」 EObj 2002476 (placed, Level 4314044 type 45). Scene mapping seq4 order-dp. |
| 65992 / 65993 策劃戰術的關鍵 | 10 | quest-battle | kills 妖紅花 (400) + 狂野黑豺 (399) area 138 servable (spawn groups present). Blocker: QuestBattle 50 (T285 e0053, entry scene [4], confidence order-dp); steps 3/5 have no scene mapping, step 4 order-dp. `quest-battles/50.json` names only 65993; both variants carry linkedQuest 852183 (OPEN meaning). |
| 66639 黃玉的魔紋 | 15 | none | only talk 克・莉霞 1005199 (T129, placed) + report 圖比爾蓋姆; already in playable.json; unreachable only through 65992/65993. Reward action 黃寶石召喚 25803. |
| 65994 淒慘的臨檢戰術 | 15 | eobj-interact, event-enemies, quest-battle | seq2 event enemies BNpcBase 317/318 (Level 4261265, 4261272, T138, Object 317 and 318 per Level sheet): no BNpcName. seq4 wait-at-location EObj 2002009 (placed Level 4265079) + 2001896 (placed in npcs/138), action EVENT_ACTION_WAITING2_MIDDLE 12. QuestBattle 51 (T286, entry [19]). Scenes steps 1,3 order-dp. |
| 65995 固執的夾擊戰術 | 20 | eobj-interact, quest-battle | seq6 wait-at-location EObj 2002010 指定地點 (placed in npcs/135, Level 4265088); QuestBattle 52 (T287, entry [11], battle file names quest 65995). |
| 65996 灑脫的佯攻戰術 | 25 | emote, eobj-interact, event-enemies (+ hand-over, switched) | emote 「跳舞」 (Emote sheet row 11 = 跳舞) on 舊木箱 2002478 (seq5), 梅梅盧恩 1005249 (seq8), 克・莉霞 1005228 (seq9); EObj searches 隱藏的書卷 x3 (seq3), 舊木箱 (seq7); event enemies seq6: Level rows 4264454/4264456/4264457 (T139, BNpcBase 39, BNpcName 樹生蛞蝓 bound via listener rows + legacy pairing); deliver-item seq4/10 (served only with OF_QUEST_ALLOW_HANDOVER=1). order-dp scenes 1,2,3,7. |
| 65997 巴術最高級命題的證明 | 30 | quest-battle (+ hand-over, switched) | 6 deliver-item steps + two talk steps listing EObj 2001897/2002012/2002274; QuestBattle 53 (T288, entry [55]). order-dp steps 4, 7. |

Not blockers: NPC placement (all NPCs of all 8 quests have a matching npcs/<terr>.json row; checker verifies names vs ENpcResident and levelRow/position). Unlike the ARC lane, every event object here HAS a placement row in `npcs/*.json eobjs` (and several a Level-sheet type 45 row); what is missing is the runtime (eobj-interact, wait-at-location, emote, event enemies, quest battle), not positions.
Spawn availability (MEASURED, spawn tier legacy_layout_candidate = Sapphire export, NOT client layout, binding INFERRED): all four ambient kill targets have spawn groups in their quest-area territory (see register `kills[].spawn`).

## Corrections to Codex (starter.patch plan / advance/ ACN rows; `codex_diffs`)
All other fields equal the local data: Level, Prior/Any, Sibling (65992<->65993), ChoiceCount 5, Skill (25803 only 66639), SystemRewards ([6] only 65992, [] for 65993: mirrors class file, reason OPEN), Battles/EntryScenes, kill targets and counter max 3, wait action 12, EObj lists; starter plan 65989 (guild 65987, join 65988, follow 65990, NPCs 繆里 1000895 / 圖比爾蓋姆 1000909, scenes [0,2,3], hunts 417/563/49).
**One correction (MEASURED):** advance.py row 65991 seq 3 `event-death` Targets `[4260926]` Count 1. `class-ACN-SMN-SCH.json` 65991 step 3 `rawListenerRows` index 4 and 5 are two Level rows, 4260926 AND 4260927 (defines ENEMY2/ENEMY3); the install Level sheet gives 4260927 = (-1.544, 24.327, 196.601), Object 39, T134, map 15. Correct is Targets [4260926, 4260927], Count 2. Cause: definitions-e25d.json lists row 4260926 twice and drops 4260927 (same pattern for 65996 seq6: it repeats 4264454 three times, listener rows are 4264454/4264456/4264457; outside Codex's 5-15 range). The checker NOTEs both.

## Checker `check_class_acn.py` (default exit 0 = no issue)
Validates: served lists equal; every chain quest accounted once; register not stale (rebuild comparison); needs recomputed; NPC names vs ENpcResident sheet + placement; EObj names vs EObjName sheet; kill BNpcName vs sheet and todo text; spawn availability; event-enemy Level rows vs install Level sheet (Object) and BNpcName where bound; emote id vs Emote sheet; quest battle files; registering a blocked or already-playable quest is an ISSUE; Codex ACN rows compared (1 known DIFF, asserted by a test).

## Ran / could not run
Ran (scratch copy outside the repo, repo data read-only; python = work/original-client-study/venv, `-I -B -X utf8`): `build_register.py` (0 eligible, 1 already playable, 7 blocked), `check_class_acn.py` (issues 0, notes 19, sheetChecked true, Codex diffs 1), `test_check_class_acn.py` 13/13 OK (also after applying the patch into an empty scratch dir with E27_ACN_ROOT pointing at the repo), `git apply --check` OK. Tests recompute the register (~55 s because the sheets are read each time); regenerate with `build_register.py --out data/original-client/quests/e27-class-ACN/register.json` if definitions-e25d / spawns / served lists change.
Could not run: .NET (nothing in src changed), front tests, any live session.

## Questions only a live session can answer
1. Are the two 65991 event enemies (Level 4260926/4260927) shown as 樹生蛞蝓 in the client (AGENTS.md name rule), and how is the seq3 step credited?
2. Do 65992 and 65993 both exist for one character and share QuestBattle 50 (linkedQuest 852183)?
3. BNpcName of the 65994 enemies (BNpcBase 317/318): no local row; observe in client.
4. Is the emote credit 「跳舞」 reported as an emote packet or an EventAction (65996 seq 5/8/9), and which counter?
