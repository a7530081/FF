# Lane gap-order-1 (ORDER-ONLY MAPPING, slice 1 of 6) - STATUS

Date 2026-12-12. Patch lane: nothing in the main tree was edited; everything is in this folder. Nothing was run in the game or any server; no client behaviour is claimed.
Labels: MEASURED = read from a project file (file) or an installed TC sheet row by `check_gap_order_1.py`; INFERRED = a rule over MEASURED facts; OPEN = needs a live observation.

## Selection (MEASURED, work/codex/arr-base/quest-status.json)
Group = entries whose `reason` contains `order-dp` or `order alone` (173 entries, sorted by id); slice 1 of 6 = index % 6 == 0 -> 29 quests:
65582 65606 65628 65683 65749 65797 65853 65885 65902 65965 65993 66005 66082 66156 66236 66323 66391 66447 66492 66540 66590 66600 66611 66619 66638 66660 66888 67115 69408.
(If another lane used only 'order alone' the sorted indices shift; this lane used the union as written in its line.)

## Result
- 29 in slice: **15 covered** by other lanes (a definition file or register entry in msq-a, class-*, job-*; list in `register.json`), **14 analysed**.
- Of the 14: **2 closed (order-dp fully pinned): 65965, 66236**, shipped as HELD definitions (`enabled:false`, still capability/gate blocked, see below). **12 stay open**.
- Row level (150 order-dp interactions in the 14 quests): **15 pinned**, **13 corrected** (existing head scene contradicts a static invariant, a replacement is given), the rest reference-agrees / conflict-open / open.
- `git apply --check work/e27/lanes/gap-order-1/gap-order-1.patch` from the repo root: OK.

## Method (all static, all in `check_gap_order_1.py`)
1. **CONTENT** (hand-coded pins, machine-checked): scene contents in the decoded script (`data/story/scenes/<id>.json`: NpcTrade, NameMyChocobo, PlayCutScene, PlayQuestGimmickReaction, QuestReward, Talk) plus the Lua helper `IsAcceptEvent`/`IsAnnounce` branches for the actor at that sequence.
2. **NAME-BIND**: a speaker key bound to a display name by a structure/join/order-exact interaction of the same quest; the order-dp row's actor has that name and is the only interaction with that name in its seq.
3. **KEY invariant (new)**: one NPC speaks under one speaker key in every sequence. Applied to the existing scene maps, it is violated by order-dp rows of 65749, 66005, 66391, 66540, 69408 (so those head scenes are wrong, not merely unconfirmed). Where the Sapphire-3.3 script (reference tier, `work/world-evidence-pack/.../Sapphire/.../*.cpp`) assigns the actor scenes whose keys are all one key (and equal to the key from its structure/join/exact rows) while the current head scene has another key, the row is `corrected` to the Sapphire scene(s). INFERRED, reference tier; Sapphire alone is never treated as a pin.
4. Verdicts: `pinned` (CONTENT or NAME-BIND), `corrected` (KEY), `reference-agrees` (Sapphire same scene, not promoted), `conflict-open` (Sapphire differs, no key support), `open`.

## Per-quest table (rows = order-dp interactions)
| quest | Lv | capabilities (definitions-e25d) | rows | verdicts | key-violating actors | result |
|---|---|---|---|---|---|---|
| 65749 刃與心 | 30 | eobj-interact, quest-battle | 12 | open 12 | 1 (1010616 朧: OBORO s5/s9 vs TSUBAME s14) | open |
| 65902 前往密約之塔 | 50 | instance-duty | 3 | pinned 1, open 2 | 0 | open (s19 cutscene, s20 duty-entry system message) |
| **65965 犧牲與誓言** | 50 | eobj-interact, scene-zone-move | 1 | pinned 1 | 0 | **closed, held** (eobj-interact closed) |
| 66005 背叛的代價 | 9 | quest-battle | 13 | pinned 1, open 12 | 4 (1002644/46/48/50: key differs between seq2 and seq3) | open |
| **66236 我的專屬陸行鳥（雙蛇黨）** | 20 | hand-over | 3 | pinned 3 | 0 | **closed, held** (gates below) |
| 66323 怨念之岩 | 28 | eobj-interact | 7 | agrees 1, conflict 4, open 2 | 0 | open |
| 66391 永遠的海雄旅團 | 33 | cutscene, eobj-interact, event-npc | 33 | corrected 2, conflict 1, open 30 | 4 | open |
| 66447 線索 | 38 | eobj-interact | 29 | agrees 10, conflict 2, open 17 | 0 | open |
| 66492 翻越火牆 | 41 | eobj-interact | 5 | pinned 1, agrees 3, conflict 1 | 0 | open |
| 66540 奪取魔導裝甲 | 46 | emote, eobj-interact, quest-battle | 16 | corrected 11, agrees 1, conflict 2, open 2 | 6 (every NPC) | open |
| 66660 復甦的上古武器（酒神杖） | 50 | eobj-interact, hand-over, instance-duty | 1 | conflict 1 | 0 | open |
| 66888 前往烏爾達哈 | 50 | event-enemies | 13 | pinned 8, open 5 | 0 | open (eobj s8/s10/s16, cutscene s18, s27) |
| 67115 復甦的上古武器（吉光） | 50 | eobj-interact, hand-over, instance-duty | 1 | open 1 | 0 | open |
| 69408 士氣如火 | 49 | emote | 13 | open 13 | 2 | open |

## The two closed quests (held definitions, `enabled:false`, definition copied verbatim from definitions-e25d.json plus an `e27` block)
- **66236**: seq1 沃爾賽勒 -> scene 3, seq2 陸行鳥 -> scene 4, seq2 辛格爾 -> scene 5. MEASURED: scene 1 = NpcTrade, scene 2 = bare cutscene NCUT0 (no speaker, no listener row, so a continuation after the trade, INFERRED), scene 4 = NameMyChocobo + CHOCOBO key, scene 6 = QuestReward; `IsAcceptEvent` true for ACTOR0@SEQ_1, ACTOR2@SEQ_2, ACTOR1@SEQ_2; Item sheet 6018 = 雙蛇黨陸行鳥券 (trade item RITEM0), 6001 = 陸行鳥笛 (reward). Gates still open: Quest sheet GrandCompany = 雙蛇黨 and questLock [66237, 66238] (no grand-company state in the front); scene 4 NameMyChocobo text prompt has no served capability; hand-over needs OF_QUEST_ALLOW_HANDOVER=1; mount reward/HOW_TO_CHOCOBO; group unlock:mounts. Not registerable.
- **65965**: seq1 EObj 2005045 指定地點 -> scene 6 (PlayQuestGimmickReaction + FadeOut), continuation scene 7 = cutscene N_01 (INFERRED: 15 listener rows vs scenes 2..18 minus the listener-less 7 and 14; the choice 6 vs 7 as the row's scene rests on content + IsAnnounce true only for EOBJECT0@SEQ_1). Gate: eobj-interact closed (OF_QUEST_EOBJ).

## Corrections the writer should know (existing scenes/<id>.json is wrong by the KEY invariant; reference-tier replacement)
- 66540: every NPC talk row. seq1: 1006553 3->5, 1006706 4->6, 1006707 5->7, 1006708 6->8, 1006705 8->10; seq2: 1006553 11->13, 1006706 13->14, 1006707 14->15, 1006708 15->16, 1006709 16->17, 1006705 17->18. After correction the six NPCs keep one key (NPCA/C/D/E/B/F) in both sequences, which the current map does not. The eobj 指定地點 (2002329) rows 9/10 are probably 11/12 (s12 = YesNoQuestBattle QB 63) - OPEN. 1006554 (unnamed, `ACTOR6`) is not in Sapphire; its rows (7 and 18) are likely the key-less empty scenes 9 and 19 - OPEN.
- 66391 seq3: 1006318 53->57/58 (BRAYFLOX), 1006319 54->59/61 (SHAMANILOHMANI); scenes 53/54 (LANDENEL) belong to 1006317 and 55/56 (UODHNUN) to 1006316, which have no seq3 row in the current map.
- 66323 / 66447 / 66391 / 66540 eobj rows: `IsAcceptEvent` has two branches per EObj (a counter-gated false branch and a plain true branch) and Sapphire consumes scenes in pairs (66323 crystals 4,6,8,10,12; 66447 cargo 10,12,14). The current map assigns one scene per EObj row (66323: 4,5,6,12,13; 66447: 10,14,15), which drifts. OPEN until measured: which scene of each pair the server must play.

## Why the others stay open
Empty-handler EObj scenes (66323, 66391, 66447, 66492 partly, 66888, 66660, 67115) carry no speaker or content, so no static fact distinguishes them; talk rows with generic keys (NPC/ENPC1/NPCA..) cannot be name-bound (65749, 66005, 69408, 66391 seq2/255). All 12 also have a closed capability (eobj-interact, quest-battle, emote, event-enemies, instance-duty, event-npc) or, for 66005, a quest battle, so none would be servable even when fully pinned.

## Shortest live measurements (per open quest; one natural pass settles all rows of a step)
The full per-step text is `analysed[].liveMeasurement` in the patch `register.json`. Highest value first:
1. **66540** step 1: talk to 明朗的軍團兵/著急的軍團兵/苦惱的軍團兵/陶醉的軍團兵/大意的軍團兵 once each and log the scene id (expect 5/6/7/8/10 if the correction holds, current map says 3/4/5/6/8); step 2 same (expect 13..18).
2. **66447** step 3: click 運往艾因哈特家的貨物 / 運往澤梅爾家的貨物 and log scene ids (expect 10/12/14 pairs vs current 10/14/15). Same pair question for 66323 step 2 crystals.
3. **66391** step 3: talk to 布雷福洛克斯 and 夏馬尼・洛馬尼 (expect 57/59, not 53/54).
4. **65965** step 1: step on 指定地點 and log whether the server plays 6 then 7 or only 7.
5. 66888 / 69408 / 66005 / 65749 / 65902 / 66492: one pass at each listed step.

## What I ran
- `check_gap_order_1.py --root D:/Download/remake` (from a scratch copy of the applied files): "rows 150: pinned 15, corrected 13; closed quests: [65965, 66236]; errors: 0"; ENpcResident names verified for 45 actors (read-only via tools/job_audit/local_excel.py).
- `test_check_gap_order_1.py` (6 tests: register freshness, 66236/65965 pins, key violation flag, corrections need reference, definitions disabled): OK.
- `git apply --check` of the patch from the repo root: OK. Patch built by `gen_lane.py <scratch dir>` (not in the patch).
Not run: .NET, game, servers, the writer's suites. Slice-rule note and covered list: `register.json` (this folder, small) and the patch's `register.json` (full).
