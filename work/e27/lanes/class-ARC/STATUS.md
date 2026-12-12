# e27 lane class-ARC (弓術士 class quests Lv5-30)

Patch lane: nothing in the main tree was touched except this folder. ENGINEERING CHECK ONLY: nothing here was run in the client or against a server.

## Result in one line
**No ARC class quest of Lv5-30 needs only served capabilities, so no per-quest definition file was authored** (`register.json` `quests` is `[]`). All seven are blocked; the exact blockers, with the local rows found, are in `register.json` `blocked` and summarised below. Authoring a definition file anyway would have produced a quest the front/rules refuse (`ClientQuests.FrontServedCapabilities`) or one with objects that have no position.

## Patch
`class-ARC.patch` (plain `git apply`; `git apply --check` from the repo root passes at HEAD c48625f with the writer's uncommitted edits present; it only ADDS 5 new files, no existing file is edited):
- `data/original-client/quests/e27-class-ARC/register.json`: inert data (nothing loads it). `servedCapabilities`, `quests` (eligible definition files, empty), `blocked` (7 entries: needs, per-step blockers, kill targets with spawn availability).
- `tools/e27-class-arc/_common.py`, `build_register.py` (regenerates the register from local data; writes only `--out`), `check_class_arc.py` (the checker), `test_check_class_arc.py` (9 tests).
Switches: none. Nothing is registered anywhere; the register is a data file only. No change to playable.json, QuestCatalog, bridge_front or trial/.

## Blockers (MEASURED = rows read from definitions-e25d.json / class-ARC-BRD.json / sheets / npcs and spawns datasets)
Served now (MEASURED, event_flow.py:374 = ClientQuests.cs:105, checker confirms equal): guild-join, scene-zone-move, hand-over (needs OF_QUEST_ALLOW_HANDOVER=1), cutscene.

| quest | Lv | needs | exact blocker |
|---|---|---|---|
| 65582 雙眼與單弓 | 5 | eobj-interact | seq1 todo 「使用強力射擊破壞弓術用的靶子」 x6 (counter UI8AL max 6, Action 97 = 強力射擊 per Action sheet): a SKILL HIT on an event object, not a click. 8 candidate EObj bases 2000925-2000931, 2000934 (name 弓術用的靶子 = EObjName sheet), none placed in `npcs/*.json eobjs` (0 of 8); only Level rows type 51 radius 304 in territory 132 (4240699/4240701/4240703) = search volumes. Kill step (seq3) itself is servable: 奧猴 (BNpcName 5) x8, 小食腐獸 (32) x8, area 154. |
| 65603 / 65670 蕾伊・阿里亞珀的弓術訓練 | 10 | eobj-interact | seq2 todo 「使用強力射擊破壞中央林區的弓術用的靶子」 x6 Action 97; 8 EObj bases each (65603: 2000936-2000940, 2001171, 2001173, 2001174; 65670: 2000955-2000959, 2001175, 2001177, 2001178), 0 placed; Level rows territory 148 type 51. Kills 樹生蛞蝓 (39) x8 + 兀鷲 (12) x8, area 152. 65603 reward systemRewards [6 妖怪大辭典], 65670 none (data-consistent, reason OPEN). |
| 65604 西爾瓦爾的弓術訓練 | 15 | eobj-interact, quest-battle | seq2 skill-hit on 弓術用的靶子 x6 in 152 (2000941-2000946, 2001179, 2001180; 0 placed); seq4 wait-at-location 「在北部林區的指定地點等待」 EObj 2000962 指定地點 (0 placed; Level row 3781085 territory 154 type 45; EVENT_ACTION_WAITING2_MIDDLE 12); QuestBattle 6, territory 228 (e0007), entry scene [28], placement unknown, behaviour never complete; reward 後躍射擊 (Action 112, sheet) via 65604. |
| 65606 射向黑暗之箭 | 20 | eobj-interact, quest-battle | seq2 search 3 objects 捕獸夾 2000947 / 偷獵者的箭 2000948 / 又髒又舊的酒瓶 2000949 (territory 153, none placed); seq3 wait EObj 2001105 指定地點; seq4 search 細微的足跡 2000136; QuestBattle 5, territory 229, entry scene [16]. |
| 65607 霧中的歧路 | 25 | eobj-interact, quest-battle | seq3 wait EObj 2000951 指定地點 (153); seq4 talk step also lists EObj 2001840 (no name in sheet, unplaced); QuestBattle 4, territory 230, entry [7]. |
| 65612 毫無迷惘的眼瞳 | 30 | eobj-interact, quest-battle | seq2 「在指定地點吹響骨製警笛」 EObj 2000709 指定地點 (0 placed); QuestBattle 2 (territory 231, entry [2, 11]) and 3 (territory 236, entry none aligned); seq1 lists EObj 2001841 (unnamed, unplaced). |

Not blockers here: emote, event enemy, quest battle id for 65582-65603 (none), hand-over. No ARC class quest in scope uses emote or an event enemy, so the "emote / event enemy" blocker categories do not occur for this class.
Nothing else in the data could unblock these without live work: the missing piece for every row is EObj placement (and for 65604+ the quest battle). `wait-at-location` has no capability string of its own in definitions-e25d (those quests carry `eobj-interact`); the checker derives it from the step type.

## Checker (`check_class_arc.py`, default exit 0 = no issue)
Validates: served lists equal; every chain quest accounted for once; computed needs == register needs; register not stale against the data (rebuild comparison); NPC names vs ENpcResident sheet and placement (instanceId + position within 0.01 in `npcs/<terr>.json`); EObj names vs EObjName sheet and placement in `npcs/*.json eobjs`; kill BNpcName vs BNpcName sheet and todo text `討伐<name>`; spawn availability in `spawns/<terr>.json` for the todo's area territory; a registered quest with unplaced EObj, missing spawn, or non-served need is an ISSUE. Also compares Codex's ARC rows with the data (below).
Spawn availability (MEASURED, spawn groups tier legacy_layout_candidate = Sapphire 3.3 export, NOT client layout; `clientLayoutFinding.battleNpcObjectsInLevelLgb` = 0): 奧猴 154: 50 points Lv5-9; 小食腐獸 148: 27 / 154: 28 Lv6-8; 樹生蛞蝓 152: 18 Lv10-12 (148: 47); 兀鷲 152: 16 Lv11-13.

## Codex jobs (starter.patch / advance/) checked for ARC
No correction needed. MEASURED: starter verified.json ARC plan: quest 65557, guild 65717, join 65667, follow 65755, issuer 1000197 艾塞麗娜, mentor/receiver 1000200 呂西安娜 (ENpcResident sheet), scenes [0,1,2] = scenes/65557.json (seq 0 / 1 / 255), hunts 松鼠 37, 花甲蟲 49, 叢林魔菇 47 names = BNpcName sheet, zones [148,154] / [134,135,140,148,154] / [148] = spawn datasets. advance rows 65582/65603/65604/65670: Level, Prior/Any, Sibling, ChoiceCount (5), Skill (112 only for 65604), SystemRewards ([6] only for 65603), Battles/EntryScenes (65604: [6]/[28]), eobj base lists, counts (6), action 97, kill targets 5/32 and 39/12 all equal the local data (`codex_diffs` returns 0 differences; test included).
Observations (not errors): (1) BaseId = NameId in the starter Hunts is the Sapphire-legacy convention and INFERRED, not a TC BNpcBase fact (definitions say nameEvidence INFERRED for 5/32/39/12/47; todo text + BNpcName sheet agree, placement is not client layout): OPEN until a live name check (tools/job_audit/check_enemy_names.py). (2) Codex's 65603/65670 asymmetry in SystemRewards ([6] vs []) mirrors the class file. (3) Codex's "Distinct" for the target kills assumes the 6 hits must be on 6 distinct objects; the todo only says counter max 6 (UI8AL): OPEN.

## Ran / could not run
Ran (outside the repo, scratch copy; data read from the repo): `build_register.py` (register: 0 eligible, 7 blocked), `check_class_arc.py` (issues 0, notes 16, sheetChecked true, Codex diffs 0), `test_check_class_arc.py` 9/9 OK (also run after applying the patch to an empty scratch dir with E27_ARC_ROOT pointing at the repo), `git apply --check` OK. Python = work/original-client-study/venv, `-I -B -X utf8`. No .NET, no front/rules tests (nothing in src or work/original-client-run changed), no live session.
Test needs the install tables for the sheet checks (D:/Download/FINAL FANTASY XIV TC/...named_tables/exd, read-only); without them `--no-sheet` skips only those comparisons.
Note: tests recompute the register, so if definitions-e25d.json or the spawn datasets change, regenerate with `build_register.py --out data/original-client/quests/e27-class-ARC/register.json`.

## Questions only a live session can answer
1. Does the client draw the 弓術用的靶子 EObjs itself, and is the Heavy Shot hit on them reported as a skill hit or as an EventAction interact (which counter, UI8AL)? Where are the instances (no layout row exists locally)?
2. Do 奧猴 / 小食腐獸 / 樹生蛞蝓 / 兀鷲 spawned from the legacy layout show those names in the client (AGENTS.md name rule)?
3. 65670 vs 65603 system reward difference (妖怪大辭典 only on 65603).
