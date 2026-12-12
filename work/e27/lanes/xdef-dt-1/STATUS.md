# xdef-dt-1 STATUS (2026-12-13)

Lane: full definitions for 黃金遺產 (Dawntrail 7.0-7.3) main story slice 1 of 3 (chain positions 1-42, 70396 前往未知的冒險 .. 70437 慈父之慮; sizes 42/42/41 = divmod(125,3), same as x-dt-1). Engineering data only; nothing played, no game/server/listener started, no git write, main tree untouched outside this folder. Labels: MEASURED (file/sheet/command output), INFERRED (rule), OPEN (exact missing datum).

## Result (MEASURED: check.py + test_check.py on the patch applied in a scratch repo, blk-npcs-dt overlay)
- 42 of 42 quests defined (`<id>.json` + `scenes/<id>.json`, schema e28-xdef-dt-1-quest/1); check.py 0 problems; test_check.py 33 cases (real data + 32 mutations) 0 failures.
- definition.open == []: 11 quests (70401 70407 70412 70413 70416 70420 70424 70430 70431 70435 70437); other 31 carry 153 open items total: scene-pin-open 123, eobj-not-placed 13, kill-name-open 10, todo-trigger-open 6, quest-battle-row-missing 1.
- Interaction confidence (1085): join 614, structure 84, order-exact 59, order-dp 328 (candidates only, never counted as pins).
- NPC placement: every issuer, receiver and step NPC is bound to its Level row and to the blk-npcs-dt table (npcTable claims re-derived by the checker). 42/42 touch territories without served-index entries (11 territories; 1167 1193 1195 1210 are duty/QB territories with 0 NPC rows).
- Event objects: the template compared the first ToDo Level row; the EObj is placed at the Level row whose Object == EObj base (Type 45). This lane fixes that (builder + checker); total open items fell from 164 to 153, eobj-not-placed now 13, all of them EObjs whose ToDo only has Type 51 area rows (70404 x3, 70410 x5, 70417 x3, 70434 x2).
- Kill targets: 10 BNpcBase groups (70404 17687, 70405 17688-17690, 70411 17691, 70422 17692-17694, 70429 17695-17696), 0 bound to a BNpcName: no text macro, no unique plain-text match, enemy-bindings.json unresolved, no QuestBattle. Reference-only candidates from the world-evidence pack are stored in `referenceCandidates` and never used as a binding (they disagree across territories, e.g. 17688 -> 小海牛 / 徘徊臭殼蛇頸龜).
- Duties / battles by id: 70415 InstanceContent 94 (CFC 826 叢林激流生息河岸, TT 1167), 70427 IC 92 (CFC 824 通天絕壁沃克佐莫山, TT 1193), 70430 IC 20093 (CFC 832 艷翼蛇鳥殲滅戰, TT 1195), 70419 QuestBattle 5068: the installed QuestBattle sheet has rows 1-200 only, so territory/layout/enemies are unknowable (open item quest-battle-row-missing; checker accepts an empty territory list only with that item).
- Slice problems: 67150 and 68498 (and 67181) are other expansions, not in this slice (checker asserts). Joins recorded: 70414 <- 70406 + 70413; branch 70407 follows 70400. Entered from 70289 (Endwalker); next slice starts 70438 為守護笑容而戰.

## Method
1. Template: the xdef-shb-1 builder/checker/tests (vendored side-north pipeline: build_quest_steps + scene_mapper alignment; IsAcceptEvent pairing; Quest TODO text macros for BNpcName; Emote sheet binding), re-derived by derive.py with every substitution asserted, plus the passes above.
2. NPC tables: blk-npcs-dt.patch applied in a scratch repo (git apply --include npcs/*); tables there win over the repo's.
3. Web: not used; every datum is local (Quest/Level/EObj/QuestBattle sheets, data/story, blk-npcs-dt tables).
4. 70414 area-target step (talk to 豐讓丹 inside a type-51 area) is capability-wise a talk step; x-dt-1 counted every area as eobj-interact, this lane follows the pipeline rule (INFERRED).

## Per-quest table (pos | id | name | Lv | capabilities | open | play gates)
| # | id | name | Lv | capabilities | open | play gates |
|---|---|---|---|---|---|---|
| 1 | 70396 | 前往未知的冒險 | 90 | cutscene,eobj-interact,scene-zone-move | scene-pin-open 8 | closed:eobj-interact; terr:962,987,1185,1206 |
| 2 | 70397 | 圖萊尤拉聯合王國 | 90 | eobj-interact | scene-pin-open 5 | closed:eobj-interact; terr:1185 |
| 3 | 70398 | 遊覽王都 | 90 | eobj-interact | scene-pin-open 4 | closed:eobj-interact; terr:1185 |
| 4 | 70399 | 王走過的旅程 | 90 | cutscene,eobj-interact | scene-pin-open 3 | closed:eobj-interact; terr:1185 |
| 5 | 70400 | 繼位儀式 | 90 | cutscene,eobj-interact | scene-pin-open 3 | closed:eobj-interact; terr:1185 |
| 6 | 70401 | 克扎瑪烏卡濕地 | 90 | cutscene,scene-zone-move | none | terr:1185,1188 |
| 7 | 70402 | 祭祀之民——哈努族 | 90 | cutscene,eobj-interact | scene-pin-open 4 | closed:eobj-interact; terr:1188 |
| 8 | 70403 | 葦之試煉 | 90 | eobj-interact | scene-pin-open 6 | closed:eobj-interact; terr:1188 |
| 9 | 70404 | 船匠烏克・耶伏 | 90 | cutscene,eobj-interact,event-enemies,hand-over | scene-pin-open 7, eobj-not-placed 3, kill-name-open 1 | closed:eobj-interact,event-enemies; terr:1188 |
| 10 | 70405 | 展翅節 | 90 | cutscene,eobj-interact,event-enemies | kill-name-open 3, scene-pin-open 4 | closed:eobj-interact,event-enemies; terr:1188 |
| 11 | 70406 | 了解哈努族 | 90 | cutscene | scene-pin-open 7 | terr:1185,1188 |
| 12 | 70407 | 奧闊帕恰山 | 90 | cutscene,scene-zone-move | none | terr:1185,1187 |
| 13 | 70408 | 行商之民——佩魯佩魯族 | 90 | cutscene,eobj-interact | scene-pin-open 7 | closed:eobj-interact; terr:1187 |
| 14 | 70409 | 金之試煉 | 90 | hand-over | scene-pin-open 4 | terr:1187 |
| 15 | 70410 | 瑪布露的夢想 | 90 | eobj-interact,hand-over | scene-pin-open 2, eobj-not-placed 5 | closed:eobj-interact; terr:1187 |
| 16 | 70411 | 出色的交易 | 90 | eobj-interact,event-enemies,hand-over | scene-pin-open 5, kill-name-open 1 | closed:eobj-interact,event-enemies; terr:1187 |
| 17 | 70412 | 烏克・拉瑪特與羊駝 | 90 | cutscene,emote,hand-over | none | closed:emote; terr:1187 |
| 18 | 70413 | 了解佩魯佩魯族 | 90 | cutscene | none | terr:1185,1187 |
| 19 | 70414 | 真正的自己 | 91 | - | scene-pin-open 2 | terr:1185 |
| 20 | 70415 | 為了圖拉爾的人民 | 91 | cutscene,instance-duty,scene-zone-move | scene-pin-open 5 | closed:instance-duty; terr:1167,1185,1188 |
| 21 | 70416 | 收集之民——莫布林族 | 92 | - | none | terr:1188 |
| 22 | 70417 | 罐子工的看護人 | 92 | cutscene,eobj-interact,hand-over | scene-pin-open 3, eobj-not-placed 3 | closed:eobj-interact; terr:1188 |
| 23 | 70418 | 罐之試煉 | 92 | cutscene | scene-pin-open 3 | terr:1185,1188 |
| 24 | 70419 | 一位國王，一位父親 | 92 | cutscene,quest-battle,scene-zone-move | scene-pin-open 2, quest-battle-row-missing 1 | closed:quest-battle; terr:1185,1210 |
| 25 | 70420 | 和平的形式 | 92 | cutscene,eobj-interact,scene-zone-move | none | closed:eobj-interact; terr:1185,1188 |
| 26 | 70421 | 失蹤的公主 | 92 | emote | scene-pin-open 5, todo-trigger-open 3 | closed:emote; terr:1188 |
| 27 | 70422 | 兄長之責 | 92 | cutscene,eobj-interact,event-enemies | scene-pin-open 6, kill-name-open 3 | closed:eobj-interact,event-enemies; terr:1188 |
| 28 | 70423 | 艾倫維爾與海牛 | 92 | eobj-interact | scene-pin-open 4 | closed:eobj-interact; terr:1188 |
| 29 | 70424 | 拯救烏克・拉瑪特 | 92 | cutscene | none | terr:1188 |
| 30 | 70425 | 記憶之民——尤卡巨人族 | 93 | cutscene | scene-pin-open 2 | terr:1187,1188 |
| 31 | 70426 | 墓之試煉 | 93 | eobj-interact | scene-pin-open 6 | closed:eobj-interact; terr:1187 |
| 32 | 70427 | 祭司長固伏魯 | 93 | cutscene,instance-duty,scene-zone-move | scene-pin-open 2 | closed:instance-duty; terr:1187,1193 |
| 33 | 70428 | 混亂的迴響 | 93 | cutscene,eobj-interact | scene-pin-open 5 | closed:eobj-interact; terr:1187 |
| 34 | 70429 | 追蹤！乙太指向器 | 93 | event-enemies | todo-trigger-open 3, kill-name-open 2 | closed:event-enemies; terr:1187 |
| 35 | 70430 | 最強威爪 | 93 | cutscene,instance-duty,scene-zone-move | none | closed:instance-duty; terr:1187,1195 |
| 36 | 70431 | 封之試煉 | 93 | cutscene | none | terr:1187 |
| 37 | 70432 | 烏克・拉瑪特眼中的和平 | 93 | cutscene | scene-pin-open 1 | terr:1185,1187 |
| 38 | 70433 | 飛向亞克特爾樹海 | 94 | cutscene,scene-zone-move | scene-pin-open 2 | terr:1185,1189 |
| 39 | 70434 | 森林獵人——靈豹之民 | 94 | cutscene,eobj-interact | scene-pin-open 3, eobj-not-placed 2 | closed:eobj-interact; terr:1189 |
| 40 | 70435 | 無知引發衝突，理解建立友誼 | 94 | cutscene | none | terr:1189 |
| 41 | 70436 | 食之試煉 | 94 | cutscene,eobj-interact | scene-pin-open 3 | closed:eobj-interact; terr:1189 |
| 42 | 70437 | 慈父之慮 | 94 | - | none | terr:1189 |
