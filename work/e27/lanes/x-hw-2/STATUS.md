> NOTE 2026-12-12: superseded in part by FINAL/READY.md. The slice is now stations 36-70 (67150 stays with x-hw-1, 67181 added); the install path is read from env E27_EXD. Counts below describe the pre-FINAL patch.

# E27 lane x-hw-2: 蒼天 Heavensward main story (3.0-3.56), slice 2 of 4, stations 35-69

Engineering data only. Nothing here was played in the original client. No server, listener or game was started, no state/ or game folder was touched, and git was used read-only (`git apply --check` only). Labels: MEASURED (file:line, sheet row, command output), INFERRED, OPEN.

## Result

| Item | Count |
|---|---|
| Slice 2 quests (stations 35-69, ids 67150 ... 67180) | 35 |
| Registered (definition + scene map, needs only served capabilities) | **1**: 67531 令人懷念的香氣 (Lv56, hand-over) |
| OPEN | **34** (22 capability, 10 territory, 2 scene-dispatch; every quest lists all its blockers in `register.json` `inventory[].blockers`) |
| Already in playable.json | 0 |
| Overlap with other lanes | none (no quest of this slice appears in any other lane's register.json / STATUS.md / patch; x-hw-4 has scripts only so far) |
| `git apply --check` | passes against HEAD 5525a4fe (working tree dirty from other lanes; none of the paths exist) |
| Checker | `check_x_hw_2.py --selftest`: 0 errors, 4/4 mutations detected |

Top open item: 22 of the 35 quests need a capability the front does not serve (`enter-area` 14, `event-enemies` 7, `instance-duty` 4, `quest-battle` 2; counts by blocker, a quest can have several) and 10 more are blocked only by a territory without `npcs/<t>.json`. Territory 400 德拉瓦尼亞雲海 alone carries 16 of the 35 quests.

## Slice rule (so that x-hw-1 / -3 / -4 can tile)

- Population: 138 Expansion-1 main-scenario quests (story record `inMsq`, expansion id 1; all are ScenarioTree rows, checked). MEASURED: 138 = 94 first-release + 44 follow-up, same number as work/codex/hw-base/routes/report.md (clue only; the count was re-derived here).
- Order: ScenarioTree.Column6, then Column0, then quest id (tools/story/build_msq.py method; id order is NOT the story order: 67529-67532 sit between 67174 and 67175). Order keys are unique (138 distinct).
- Slice k of 4 = `ordered[(k-1)*138//4 : k*138//4]` -> slices 0:34, **34:69**, 69:103, 103:138 (34, 35, 34, 35 quests). Slice 2 = stations 35-69.
- Neighbours: station 34 = 67149 離群一族 (last of slice 1), station 70 = 67181 豁達的尊杜族 (first of slice 3). If another lane uses a different rule, the boundary quests 67149/67150/67180/67181 are the ones to reconcile.
- `previous` comes from the Quest sheet PreviousQuest[] (MEASURED, checker): 67156, 67157, 67158 are parallel after 67155; 67159 joins all three (join = all); the rest of the slice is a linear chain. No quest in the slice has join "any".

## Patch

`0001-e27-x-hw-2.patch`: 6 NEW files, all under `data/original-client/quests/e27-x-hw-2/`; nothing existing is modified.

| File | Content |
|---|---|
| `register.json` | `slice`, `quests[]` (1), `open[]` (34, kind + blocker), `installed[]` (empty), `territories[]` (19 TerritoryType rows with served flag), `inventory[]` (35 rows) |
| `67531.json` | playable.json-entry-shaped definition (`order -1`, `needsTestGrant [67530]`, `prerequisitesInList false`, `e27` block with merge preconditions) |
| `scenes/67531.json` | scene map (schema original-client-quest-scenes/1) |
| `tools/xhw2_common.py`, `tools/build_x_hw_2.py`, `tools/check_x_hw_2.py` | builder (writes only below `--out`), checker with `--selftest` |

Switches: none. The folder is inert until merged: nothing under src/ or work/original-client-run/ names it (checked by the checker). Merge = append `67531.json` to playable.json `quests`, copy `scenes/67531.json` to `data/original-client/quests/scenes/67531.json` (SceneDocs reads only `scenes/<id>.json`).

Merge preconditions for 67531 (all recorded in its `e27.mergePreconditions`, none solved here): playable.json `selection.maxLevel` is 50 and the front refuses a quest while `mirror.level < quest level` (quest Lv56); OF_SCENES_NEW=1 and OF_QUEST_ALLOW_HANDOVER=1; predecessor 67530 (blocked by territory 419) needs `questgrant`.

## 67531 (the registered quest)

- MEASURED (Quest sheet row 67531, checker): Id HeaVna408_01995, ClassJobLevel 56, PreviousQuest 67530, issuer = target = ENpcResident 1011192 吉布里隆 (Level row 5581899, territory 418), ToDo 0 hand over to 熱拉迪厄 1012169 (Level 5839396, territory 418), ToDo 1 report to 吉布里隆, gil 496, ExpFactor 400, no item or special reward.
- MEASURED (data/original-client/npcs/418.json): 吉布里隆 row policy quest-gated, questIds include 67531; 熱拉迪厄 row quest-gated for [67531].
- MEASURED (data/story/scenes/67531.json): event item 2001593 特製香料葡萄酒 (hook GetEventItems, var UI8BH at seq 0/1), scene 2 contains SetNpcTradeItem/NpcTrade.
- INFERRED dispatch (not a client observation): IsAcceptEvent true branches after the offer scenes 0/1 are (SEQ_1 ACTOR1 熱拉迪厄), (SEQ_1 ACTOR0 吉布里隆), (SEQ_FINISH ACTOR0), (SEQ_FINISH ACTOR1); the non-offer scenes are 2-6; scene 2 holds the trade so scene 3 is its continuation. Result: seq1 熱拉迪厄 -> 2 (+3 when the hand-over is confirmed), seq1 吉布里隆 -> 4 (repeat), seq255 吉布里隆 -> 5 (QuestReward), seq255 熱拉迪厄 -> 6 (repeat). Validation: one speaker key per actor, GIBRILLONT (decoded name 吉布里隆) in scenes 4 and 5, GERRALDIEUX in 2, 3 and 6. The existing tools/story scene map (data/story/msq/scene-map.json) agrees (step 熱拉迪厄 scenes [2,3,6], turn-in 5, unassigned 4). This is the same structure as the served ARR hand-over quest 66414 (scene 2 item-hand-over, scene 3 continuation).
- Confidence in the scene map is `order-exact`, `mappedButUnconfirmed: true`. The `qty 0` of the deliver-item ToDo copies the 66414 pattern (INFERRED).
- OPEN: whether the front plays scenes 2/3 and the hand-over correctly for this quest (needs OF_QUEST_ALLOW_HANDOVER and the answer carrier, "M2 OPEN" in work/e26/plan/msq-c.md).

## Method notes and rules used for classification (all re-checked by `check_x_hw_2.py`)

- Step kinds come from the listener roles of the Quest sheet projection (data/story/quests/quests/<id>.json, built from the same sheets): ENpcResident `target` = talk/report; `enemy`, `enemy-target`, pseudo listener `enemy-group` = kill (event-enemies); `area-target` (EObj or ENpc) = enter-area (range event, OF_QUEST_RANGE, work/e26/specs/range-packets-rooms.md); pseudo listener `content-result` without a duty or quest battle link = zone/area arrival, treated as enter-area; `content-entry` = quest-battle or instance-duty.
- Capability tags follow definitions-e25d.json (`instance-duty`, `quest-battle`, `event-enemies`) plus `enter-area` for arrival/range steps. FrontServedCapabilities (src/Reimagined.Runs/ClientQuests.cs) = guild-join, scene-zone-move, hand-over, cutscene (parsed by the checker).
- "Served territory" = `data/original-client/npcs/<territory>.json` exists (the front loads exactly that file, work/original-client-run/bridge_front.py:818, event_flow.py:301-306). INFERRED proxy: no other served-territory list exists in the repo. Served here: 131, 133, 140, 212, 351, 418.
- Territories are taken from the sheet Level rows of IssuerLocation, ToDoLocation and the TargetEnd row, plus duty/quest-battle territories listed separately.
- A quest is registered only if: no closed capability, every Level-row territory served, no special reward column, the hook-chain dispatch solves exactly (see 67531) and every actor has a standing or quest-gated-for-this-quest row in npcs/<t>.json.
- Quests with only talk/report steps and served territories that still fail: **67167 甦醒** (Lv54, cutscene): 4 IsAcceptEvent branches vs 6 non-offer scenes (scenes 6 and 7 unmatched; seq 255 has no branch although scene 7 holds the QuestReward). **67178 追尋新蠻神** (Lv57, cutscene): scene 4 is a cutscene without talk, no branch can own it. Both stay OPEN as scene-dispatch. The shortest live measurement is to play their first interaction in the client and log the EventStart scene ids.
- Count equality alone was not trusted: 67169 and 67172 look exact by count (19 and 4 branches/scenes) but are OPEN anyway (territory 433, 400); their scene 2 of 67172 is a post-accept cutscene, so a count-based map would be wrong.

## Territories not served (once per slice; TerritoryType row, bg name, PlaceName verbatim from the sheets)

| TerritoryType | bg | PlaceName | served | quests by Level row | quests by duty / quest battle |
|---|---|---|---|---|---|
| 131 | w1t2 | 烏爾達哈來生回廊 | yes | 67167, 67168 | - |
| 133 | f1t2 | 格里達尼亞舊街 | yes | 67155 | - |
| 140 | w1f1 | 西薩納蘭 | yes | 67166, 67167 | - |
| 212 | w1e6 | 砂之家 | yes | 67166 | - |
| 351 | l1e1 | 石之家 | yes | 67168, 67169 | - |
| 398 | d2f1 | 德拉瓦尼亞山麓地 | **no** | 67150, 67151, 67152, 67153 | - |
| 400 | d2f3 | 德拉瓦尼亞雲海 | **no** | 67153, 67154, 67155, 67156, 67157, 67158, 67159, 67160, 67161, 67162, 67163, 67164, 67165, 67170, 67171, 67172 | - |
| 401 | a2f1 | 阿巴拉提亞雲海 | **no** | 67179, 67180 | - |
| 418 | r2t1 | 伊修加爾德下層 | yes | 67165, 67166, 67169, 67170, 67172, 67173, 67174, 67529, 67530, 67531, 67532, 67175, 67176, 67178, 67179 | - |
| 419 | r2t2 | 伊修加爾德上層 | **no** | 67165, 67529, 67530, 67176, 67177, 67179 | - |
| 428 | r2e3 | 神殿騎士團總騎士長室 | **no** | 67177 | - |
| 432 | d2fa | 武神鬥技場 | **no** | 67152 | 67152 |
| 433 | r2e4 | 福爾唐伯爵府 | **no** | 67165, 67169, 67173, 67174 | - |
| 458 | e0108 | 伊修加爾德下層 | **no** | - | 67175 |
| 461 | e0111 | 阿巴拉提亞雲海 | **no** | - | 67180 |
| 462 | d2e2 | 供奉洞 | **no** | 67152 | - |
| 1064 | d2d1_re | 索姆阿爾靈峰 | **no** | 67153 | 67153 |
| 1065 | d2d2_re | 龍巢神殿 | **no** | 67170 | 67170 |
| 1066 | r2d2_re | 伊修加爾德教皇廳 | **no** | 67176 | 67176 |

Territories 458 (伊修加爾德下層 quest-battle map of QB109), 461 (阿巴拉提亞雲海, QB107), 432, 462, 1064, 1065, 1066 are duty or quest-battle instances; the six duties and two quest battles have no duty/quest-battle data file in the project (duties/index.json holds only CFC 1,2,3,4,56,66; no data/original-client/quest-battles/ file for 107 or 109).

## Per-quest inventory (stations 35-69)

Columns: station, quest id, TC name (verbatim, Quest sheet), level, issuer -> receiver (ENpcResident/EObjName), step kinds per sequence (255 = report), required capabilities, closed capabilities, Level-row territories (`*` = not served), duties / quest battles (CFC id, InstanceContent id, territory), cutscene count, status. NPC names of the ToDo targets are in `register.json` `inventory[].targets`.

| st | id | TC name | Lv | issuer -> receiver | steps | caps | closed | territories (* = not served) | duties / QB / cutscenes | status |
|---|---|---|---|---|---|---|---|---|---|---|
| 35 | 67150 | 骨頜族蠻神 | 53 | 伊塞勒 -> 阿爾菲諾 | 1:talk; 2:talk; 3:kill; 4:talk; 255:report | hand-over | event-enemies | 398* | ; cut 0 | OPEN: capability event-enemies; territory [398] |
| 36 | 67151 | 危險的賭注 | 53 | 阿爾菲諾 -> EObj 指定地點 | 1:kill+talk; 2:talk; 3:kill; 255:enter-area | - | event-enemies,enter-area | 398* | ; cut 0 | OPEN: capability event-enemies; capability enter-area; territory [398] |
| 37 | 67152 | 武神降臨 | 53 | 伊塞勒 -> 阿爾菲諾 | 1:content-result+enter-area; 2:enter-area+kill; 3:content-entry+enter-area; 4:content-result; 5:talk; 255:report | cutscene | instance-duty,event-enemies,enter-area | 398*,432*,462* | 真 羅波那殲滅戰 (CFC 86, IC 20031, t432, no duty file); cut 3 | OPEN: capability instance-duty; capability event-enemies; capability enter-area; territory [398, 432, 462] |
| 38 | 67153 | 翻越靈峰 | 53 | 阿爾菲諾 -> 阿爾菲諾 | 1:talk; 2:enter-area; 3:content-entry; 4:content-result; 255:report | cutscene | instance-duty,enter-area | 398*,400*,1064* | 天山絕頂索姆阿爾靈峰 (CFC 37, IC 37, t1064, no duty file); cut 4 | OPEN: capability instance-duty; capability enter-area; territory [398, 400, 1064] |
| 39 | 67154 | 雲間身影 | 53 | 阿爾菲諾 -> 阿爾菲諾 | 1:talk; 2:enter-area; 255:report | - | enter-area | 400* | ; cut 0 | OPEN: capability enter-area; territory [400] |
| 40 | 67155 | 雲海莫古利族 | 54 | 阿爾菲諾 -> 莫古靈 | 1:talk; 2:talk; 3:talk; 4:talk; 255:report | cutscene | - | 133,400* | ; cut 2 | OPEN: territory [400] |
| 41 | 67156 | 莫古唐的試煉 | 54 | 莫古唐 -> 莫古唐 | 1:enter-area; 255:report | hand-over | enter-area | 400* | ; cut 0 | OPEN: capability enter-area; territory [400] |
| 42 | 67157 | 莫古慕古的試煉 | 54 | 莫古慕古 -> 莫古慕古 | 1:kill; 255:report | - | event-enemies | 400* | ; cut 0 | OPEN: capability event-enemies; territory [400] |
| 43 | 67158 | 莫古嘭的試煉 | 54 | 莫古嘭 -> 莫古嘭 | 1:talk; 2:talk; 3:enter-area; 255:report | hand-over | enter-area | 400* | ; cut 0 | OPEN: capability enter-area; territory [400] |
| 44 | 67159 | 莫古靈的答覆 | 54 | 莫古靈 -> 莫古唐 | 1:talk; 2:talk; 255:report | cutscene | - | 400* | ; cut 1 | OPEN: territory [400] |
| 45 | 67160 | 嘉恩・艾・神納的疑慮 | 54 | 莫古唐 -> 莫古唐 | 1:talk; 2:talk; 255:report | - | - | 400* | ; cut 0 | OPEN: territory [400] |
| 46 | 67161 | 架在雲海的橋樑 | 54 | 莫古唐 -> 莫古唐 | 1:kill; 2:kill; 255:report | - | event-enemies | 400* | ; cut 0 | OPEN: capability event-enemies; territory [400] |
| 47 | 67162 | 各自的思緒 | 54 | 莫古唐 -> 艾斯蒂尼安 | 1:talk; 2:kill; 255:report | cutscene | event-enemies | 400* | ; cut 2 | OPEN: capability event-enemies; territory [400] |
| 48 | 67163 | 殘酷的真相 | 54 | 莫古唐 -> 阿爾菲諾 | 1:enter-area; 255:report | cutscene | enter-area | 400* | ; cut 3 | OPEN: capability enter-area; territory [400] |
| 49 | 67164 | 龍的巢穴 | 54 | 阿爾菲諾 -> 艾斯蒂尼安 | 1:kill; 2:kill; 3:kill; 255:report | cutscene | event-enemies | 400* | ; cut 2 | OPEN: capability event-enemies; territory [400] |
| 50 | 67165 | 老朋友與新翅膀 | 54 | 艾斯蒂尼安 -> 畢格斯 | 1:talk; 2:talk; 3:enter-area; 255:report | cutscene | enter-area | 400*,418,419*,433* | ; cut 1 | OPEN: capability enter-area; territory [400, 419, 433] |
| 51 | 67166 | 來自沙都的消息 | 54 | 塔塔露 -> 阿爾菲諾 | 1:content-result; 2:talk; 3:talk; 4:enter-area; 255:report | cutscene | enter-area | 140,212,418 | ; cut 2 | OPEN: capability enter-area |
| 52 | 67167 | 甦醒 | 54 | 阿爾菲諾 -> 阿爾菲諾 | 1:talk; 255:report | cutscene | - | 131,140 | ; cut 3 | OPEN: scene-dispatch unmatched scenes [6, 7] (branches 4, scenes [2, 3, 4, 5, 6, 7]) |
| 53 | 67168 | 真正的朋友 | 54 | 阿爾菲諾 -> 阿爾菲諾 | 1:content-result; 255:report | cutscene | enter-area | 131,351 | ; cut 1 | OPEN: capability enter-area |
| 54 | 67169 | 血戰前夕 | 55 | 阿爾菲諾 -> 艾斯蒂尼安 | 1:talk; 2:talk; 3:talk; 255:report | cutscene | - | 351,418,433* | ; cut 1 | OPEN: territory [433] |
| 55 | 67170 | 狩獵邪龍 | 55 | 艾斯蒂尼安 -> 艾斯蒂尼安 | 1:talk; 2:content-entry; 3:content-result; 255:report | cutscene | instance-duty | 400*,418,1065* | 邪龍王座龍巢神殿 (CFC 39, IC 39, t1065, no duty file); cut 6 | OPEN: capability instance-duty; territory [400, 1065] |
| 56 | 67171 | 龍詩之始 | 55 | 艾斯蒂尼安 -> 伊塞勒 | 255:report | cutscene | - | 400* | ; cut 3 | OPEN: territory [400] |
| 57 | 67172 | 皇都騷動 | 56 | 艾斯蒂尼安 -> 奧爾什方 | 255:report | cutscene | - | 400*,418 | ; cut 5 | OPEN: territory [400] |
| 58 | 67173 | 艾默里克的決心 | 56 | 奧爾什方 -> 露琪亞 | 1:content-result; 255:report | cutscene | enter-area | 418,433* | ; cut 2 | OPEN: capability enter-area; territory [433] |
| 59 | 67174 | 接觸反抗組織 | 56 | 阿爾菲諾 -> 阿爾菲諾 | 1:talk; 2:talk; 255:report | - | - | 418,433* | ; cut 0 | OPEN: territory [433] |
| 60 | 67529 | 珍貴的香草 | 56 | 阿爾菲諾 -> 吉布里隆 | 1:talk; 2:talk; 255:report | hand-over | - | 418,419* | ; cut 0 | OPEN: territory [419] |
| 61 | 67530 | 悲傷往事 | 56 | 吉布里隆 -> 吉布里隆 | 1:talk; 255:report | hand-over | - | 418,419* | ; cut 0 | OPEN: territory [419] |
| 62 | 67531 | 令人懷念的香氣 | 56 | 吉布里隆 -> 吉布里隆 | 1:talk; 255:report | hand-over | - | 418 | ; cut 0 | REGISTERED |
| 63 | 67532 | 長耳的去向 | 56 | 吉布里隆 -> 阿爾菲諾 | 1:enter-area; 255:report | - | enter-area | 418 | ; cut 0 | OPEN: capability enter-area |
| 64 | 67175 | 邁向變革的步伐 | 57 | 阿爾菲諾 -> 希爾妲 | 1:enter-area; 2:enter-area; 3:talk; 4:talk; 255:report | cutscene | quest-battle,enter-area | 418 | QB109 t[458] no qb file; cut 3 | OPEN: capability quest-battle; capability enter-area |
| 65 | 67176 | 為了盟友 | 57 | 希爾妲 -> 阿爾菲諾 | 1:talk; 2:talk; 3:content-entry; 4:content-result; 5:talk; 6:talk; 255:report | cutscene | instance-duty | 418,419*,1066* | 聖教中樞伊修加爾德教皇廳 (CFC 34, IC 34, t1066, no duty file); cut 2 | OPEN: capability instance-duty; territory [419, 1066] |
| 66 | 67177 | 真正的變革 | 57 | 阿爾菲諾 -> 艾默里克 | 255:report | cutscene | - | 419*,428* | ; cut 4 | OPEN: territory [419, 428] |
| 67 | 67178 | 追尋新蠻神 | 57 | 露琪亞 -> 希德 | 255:report | cutscene | - | 418 | ; cut 1 | OPEN: scene-dispatch scene 4 has no talk step (cutscene only) |
| 68 | 67179 | 前往高空層 | 57 | 阿爾菲諾 -> 阿爾菲諾 | 1:talk; 2:talk; 3:content-result+enter-area; 255:report | cutscene | enter-area | 401*,418,419* | ; cut 1 | OPEN: capability enter-area; territory [401, 419] |
| 69 | 67180 | 教皇的行蹤 | 57 | 阿爾菲諾 -> 羅努瓦努 | 1:content-entry; 2:content-entry; 255:report | - | quest-battle | 401* | QB107 t[461] no qb file; cut 0 | OPEN: capability quest-battle; territory [401] |

Duties/trials in the slice (names verbatim from ContentFinderCondition): 67152 真 羅波那殲滅戰 (CFC 86, trial), 67153 天山絕頂索姆阿爾靈峰 (CFC 37, dungeon), 67170 邪龍王座龍巢神殿 (CFC 39, dungeon), 67176 聖教中樞伊修加爾德教皇廳 (CFC 34, dungeon). Quest battles: 67175 QB109, 67180 QB107. No solo instance (InstanceContent type) appears in the slice.

## OPEN, by exact blocker (generated from register.json)

- capability enter-area: 67151, 67152, 67153, 67154, 67156, 67158, 67163, 67165, 67166, 67168, 67173, 67532, 67175, 67179
- capability event-enemies: 67150, 67151, 67152, 67157, 67161, 67162, 67164
- capability instance-duty: 67152, 67153, 67170, 67176
- capability quest-battle: 67175, 67180
- territory only (no closed capability): 67155, 67159, 67160, 67169, 67171, 67172, 67174, 67529, 67530, 67177
- scene-dispatch only: 67167, 67178
- territory blockers (any quest, unserved territory ids): 67150: [398]; 67151: [398]; 67152: [398, 432, 462]; 67153: [398, 400, 1064]; 67154: [400]; 67155: [400]; 67156: [400]; 67157: [400]; 67158: [400]; 67159: [400]; 67160: [400]; 67161: [400]; 67162: [400]; 67163: [400]; 67164: [400]; 67165: [400, 419, 433]; 67169: [433]; 67170: [400, 1065]; 67171: [400]; 67172: [400]; 67173: [433]; 67174: [433]; 67529: [419]; 67530: [419]; 67176: [419, 1066]; 67177: [419, 428]; 67179: [401, 419]; 67180: [401]


- 67172 皇都騷動 has the known unreachable pattern: scene 1 ends with FadeOut and scene 2 is a cutscene after the accept (fadeOutWithoutFadeIn, work/e26/specs/cutscene-flags-arrival.md); plus its issuer 艾斯蒂尼安 stands in territory 400.
- 67532 長耳的去向: Codex's lane (work/codex/hw-base/67532-inquiry, CLUE only) reports no explicit IsAcceptEvent for the area listener; here the step is an ENpc `area-target` and stays OPEN (enter-area).

## Codex clues compared (work/codex/hw-base, not trusted, every value re-derived)

- routes/report.md: 138 main quests, first release 67116-67205 (94) + 44 -> same population as here; 67156-67158 parallel under 67155 and 67159 joining all three -> confirmed by the Quest sheet PreviousQuest[] (MEASURED).
- roadmap.md says 0 stations are currently continuous on the original front; consistent with 1 registered quest whose predecessor 67530 is blocked.
- 67175 / 67180 quest-battle ids (109, 107) and the duties (CFC 86, 37, 39, 34) were re-read from the sheets (data/story record content links built from InstanceContent / ContentFinderCondition / QuestBattle).

## What I ran

All with `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`, repo read-only, output in the lane stage and in scratch:
1. `build_x_hw_2.py --repo-root D:/Download/remake --out work/e27/lanes/x-hw-2/stage --md work/e27/lanes/x-hw-2/inventory-table.md` -> `slice stations 35-69: 35 quests, 1 registered, 34 open`.
2. `check_x_hw_2.py --defs work/e27/lanes/x-hw-2/stage/data/original-client/quests/e27-x-hw-2 --repo-root D:/Download/remake --selftest` -> 1 registered, 34 open, 35 inventory rows, 0 errors; selftest mutations (rename, blocker kind, served flag, scene id) all detected.
3. `git apply --check -v work/e27/lanes/x-hw-2/0001-e27-x-hw-2.patch` from the repo root -> passes (6 files).
No .NET build was run (no source change). The patch was generated from `stage/` by a throw-away script kept in the session scratchpad.

## Shortest live measurement for what stays unresolved

1. 67531: with OF_SCENES_NEW=1, OF_QUEST_ALLOW_HANDOVER=1, a Lv56 character (or a lowered gate) and `questgrant 67530`, talk to 吉布里隆 (accept), to 熱拉迪厄 (hand-over; expect scenes 2 then 3), back to 吉布里隆 (expect scene 5). One run settles the INFERRED hook-chain dispatch and the hand-over answer carrier.
2. 67167 / 67178: first talk to the step target; log the EventStart scene ids to replace the failed hook-chain alignment.
3. For all territory blockers: the first need is zone data for 398, 400, 401, 419, 433 (and the instance maps); without them the 10 territory-only quests cannot even be offered.
