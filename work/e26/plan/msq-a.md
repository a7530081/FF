# msq-a: 2.0 main story inventory, stations 17-46

Read-only study, 2026-12-12. Nothing was built, started or run; no game archive was rescanned. Every row is derived from local data (`data/original-client/quests/msq-arr.json`, `definitions-e25d.json`, `playable.json`, `data/original-client/{npcs,quest-battles,duties}/`) and from reading the code gates named in section 1.
Labels: MEASURED (file:line or file + questId) = read from a local file; INFERRED = reasoning from data/code; OPEN = needs the client. Nothing in this file is client behaviour. Names of quests, NPCs, EObjs, monsters and places are copied verbatim from the local TC data (msq-arr.json / definitions-e25d.json).

## 0. Numbering rule, scope and sources

- **Station** follows `work/e26/specs/stations-5-16.md`: one main-scenario quest per position in a player's route, counted so that station 16 is Gridania 65920, Limsa 65951, Ul'dah 65868 (MEASURED, spec section 3; route lists in `msq-arr.json` `routes`). Station n = (station-16 quest) + (n-16) in that city's route list, where mutually exclusive variants count once.
- First and last quest per city (MEASURED, msq-arr.json routes): Gridania 17 = 65923 .. 24 = 66210; Limsa 17 = 65949 .. 24 = 66210; Ul'dah 17 = 65869 .. 25 = 66209. 66210 (海都的工作, Gridania/Limsa) and 66209 (same name, Ul'dah) are the three-city-specific closers; 66210 is listed once.
- The three routes merge (`msq-arr.json convergenceSuffix`, first quest = convergence point) at **65781 挑戰沙斯塔夏之人**: Gridania index 26, Limsa 25, Ul'dah 27. Because Ul'dah has one extra city quest (66209), every merged quest has a Ul'dah station number **+1** (shown in brackets, e.g. `25 (U26)`). The merged list is therefore stations 25-46 for Gridania/Limsa; Ul'dah's station 46 is 66245 and 66246 is its station 47. 66246 is included and flagged so a sibling range can dedupe.
- **Variant groups** (collapsed like stations 2-4 of the spec): 66216/66217/66218 (前行之路; the three names are the three Grand Companies, INFERRED; `questLock` makes them mutually exclusive, all need 66047) are one station (41); 66219/66220/66221 (each requires its own 前行之路) are one station (42); 66049 requires any one of them. The route lists in msq-arr.json put all six in sequence; a single playthrough does 1 of 3 then its follow-up. If a reader counts every route-list entry as a station, the range ends at 66221 (stations 41-46 = 66216..66221) and 66049/69392/66245/66246 fall outside; both readings are covered by the table.
- **Boundary with `work/e26/plan/msq-b.md`** (read-only look at its section 0): that file covers stations 47-76 = 66246 .. 66318 (66251 is its G/L 47, Ul'dah 48) and states the previous file should end at 66245. This file ends at 66246 because 66246 is G/L 46 / U47: it is the **single overlap** (present in both, dedupe by id); no quest between 66245 and 66251 is missing from either file. The numbering is the same (65781 = G25/L25/U26 in both).
- **Route-list reading** (every entry of the msq-arr route lists counts as a station, so the range ends at 66221): 46 quests, 19 in `playable.json`, 27 not. Tag counts without 66049, 69392, 66245, 66246 (with all 50 in brackets): INSTALL 27 (28), DUTY 4 (4), QB 11 (11), EOBJ 11 (11), K1 1 (2), K2 2 (2), ORDERDP 16 (17), NOSCENE 5 (5), DATA 10 (10), HO 7 (7), HO* 7 (8), GRANT 16 (16), FLATSCENE 5 (6).
- **Counts**: 50 unique quests in the table (24 city quests = 8 Gridania + 7 Limsa-only + 9 Ul'dah, 66210 shared by Gridania and Limsa; 16 merged quests 65781..66047; 6 branch quests; 4 tail quests). Listed in `playable.json`: 22 of 50.
- Sources, all read-only: `tools/story` was not needed (msq-arr.json already carries the route, steps, cutscenes, quest battles and instances); code gates read: `ClientQuests.cs`, `event_flow.py`, `QuestHost.cs`, `Program.cs`.

## 1. Gates in force (MEASURED, current tree)

- Capability sets: front `SUPPORTED_CAPABILITIES = {guild-join, scene-zone-move, hand-over, cutscene}` (`work/original-client-run/event_flow.py:370`; the set subtraction is at `:374`); host `FrontServedCapabilities` same four (`src/Reimagined.Runs/ClientQuests.cs:101`, `Reachable` `:106-113`). Hand-over additionally needs `OF_QUEST_ALLOW_HANDOVER=1` (comment at event_flow.py:370). Closed: `eobj-interact`, `quest-battle`, `event-enemies`, `instance-duty` (also `emote`, `attune`, `use-action`, `event-npc`, none occurring in this range).
- Both sides load only `playable.json` (187 quests). `station-trial.json` and `quests/trial/` hold no id of this range (MEASURED: id search found none; trial files are 65643, 65913, 65915, 65938, 65951, 66003, 69389).
- `AcceptBlock` (`ClientQuests.cs:335`, the file is being edited by other agents: lines read 2026-12-12) enforces: already completed/active, `level < q.Level` ("level"), `Previous` with `any`/`all` join ("prerequisite"), start-class variant, class category, free quest slot. It does **not** read `requirements.acceptChecks` (QST_ACCEPT_CHECK rows 65695, 65692, 65871, 66211, 66244; only 66211 exists in definitions, none are playable) and not `questLock` (grep: no `questLock` use in ClientQuests.cs accept path; MEASURED by reading `AcceptBlock`). The level rule means quests of level 14-20 need the character at that level; how the character reaches it is outside this file (OPEN, nothing was checked about EXP here).
- K1/K2: `IsK1Step` = kill step with an event enemy and no ENpc target (`ClientQuests.cs:487`); K2 (event enemy plus ENpc target) never completes by kills (doc comment `:483-486`). `KillStepDone` ignores event enemies (`:480`).
- EObj, quest-battle and event-enemy front paths: not wired in the always-on code; E26 trial switches exist but are default off and unmeasured (docs/original-client-play.md "E26-stations", spec stations-5-16.md section 4). Instance duties: entry only by test aid `duty start <cfc>` or `OF_DUTY_WIRE=finder` (default off, unmeasured, docs "E26-duty"); the host advances `instance-entry` steps itself when a duty is awarded (`Program.cs:2184-2189`, op `duty-cleared`, `QuestHost.cs:113`); the front never sends it.
- Rooms 198, 204, 205, 210, 212 have npcs tables and `travel/room-warps.json` records (MEASURED); the room warp switch `OF_ROOM_WARP` is default off and unmeasured in the client (room-warps.json status).
- Grand Company enlistment: no occurrence of grand company handling in event_flow.py, scene_flow.py, QuestHost.cs, Program.cs (grep for `grand`); requirements carry `grandCompany: null` for 66216-66221 (MEASURED). OPEN: how the original game gates 66216/17/18 (INFERRED from `questLock` only).
- `needsTestGrant` in playable.json lists prerequisites that are not front-served; a quest is chain-reachable only when its prerequisites are playable and completed, otherwise `questgrant` (`OF_QUEST_TEST_AID=1`) is the only way (spec section 1).

## 2. Station order

| City station | Gridania | Limsa | Ul'dah |
|---|---|---|---|
| 17 | 65923 取回遺留的貨物 | 65949 警惕海盜的目光 | 65869 前往足跡谷 |
| 18 | 65697 蕾亞的遺物 | 65950 烈火中的勝利號 | 65870 下酒還得有魚肉 |
| 19 | 65982 不安的預兆 | 66225 藍色的刺青 | 65872 銅刃之中的正義 |
| 20 | 65983 大樹之蔭下蠢動的黑暗 | 66080 雨燕塔殖民地的黑暗 | 66164 落日下的銀胄團 |
| 21 | 65984 祭典的準備 | 66226 紳士淑女的嗜好 | 66087 至寶的暗影 |
| 22 | 65985 大御靈祭典 | 66081 後桅塔晚餐會 | 66177 籌備晚餐會 |
| 23 | 66043 海都與沙都 | 66082 森都與沙都 | 66088 王宮的晚餐會 |
| 24 | 66210 海都的工作 | 66210 海都的工作 | 66064 海都與森都 |

| Merged (G/L number) | Gridania | Limsa | Ul'dah (own number) |
|---|---|---|---|
| 25 | 65781 挑戰沙斯塔夏之人 (merged) | same | U25: 66209 海都的工作 (Ul'dah only), then U26: 65781 |
| 26 | 66212 森都的工作 (merged) | same | U27: 66212 森都的工作 |
| 27 | 66213 在塔姆塔拉的深處 (merged) | same | U28: 66213 在塔姆塔拉的深處 |
| 28 | 66214 沙都的工作 (merged) | same | U29: 66214 沙都的工作 |
| 29 | 66196 消失在銅鈴中的夢 (merged) | same | U30: 66196 消失在銅鈴中的夢 |
| 30 | 66045 拂曉血盟 (merged) | same | U31: 66045 拂曉血盟 |
| 31 | 66046 前往枯骨營地 (merged) | same | U32: 66046 前往枯骨營地 |
| 32 | 66154 背後的同謀 (merged) | same | U33: 66154 背後的同謀 |
| 33 | 66155 窮人的想法 (merged) | same | U34: 66155 窮人的想法 |
| 34 | 66156 救濟之光 (merged) | same | U35: 66156 救濟之光 |
| 35 | 66157 同謀之影 (merged) | same | U36: 66157 同謀之影 |
| 36 | 66158 空虛的財富 (merged) | same | U37: 66158 空虛的財富 |
| 37 | 66110 消失之人的下落 (merged) | same | U38: 66110 消失之人的下落 |
| 38 | 65808 生命、魔晶石，萬物的答案 (merged) | same | U39: 65808 生命、魔晶石，萬物的答案 |
| 39 | 65879 凶猛火神伊弗利特 (merged) | same | U40: 65879 凶猛火神伊弗利特 |
| 40 | 66047 英雄之卵 (merged) | same | U41: 66047 英雄之卵 |
| 41 (U42) | 66216 / 66217 / 66218 前行之路, pick one by Grand Company | same | same |
| 42 (U43) | 66219 / 66220 / 66221, the follow-up of the chosen one | same | same |
| 43 (U44) | 66049 青葉的思考 | same | same |
| 44 (U45) | 69392 花蜜之路 | same | same |
| 45 (U46) | 66245 另類的招呼 | same | same |
| 46 (U47) | 66246 誘人的特產 | same | same |

(66210 is station 24 for both Gridania and Limsa; Ul'dah's city part ends one station later, so its merged numbers are +1.)

## 3. Summary table

Columns: St = station (G/L/U city stations, merged = G/L number, U in brackets); Step kinds = `seq:type` (acc accept, rep report, deliv deliver-item, wait wait-at-location, inv investigate, inst instance-entry, QB quest-battle, area enter-area); Caps = `capabilities` of definitions-e25d.json; In = in playable.json; Territories = territory ids of issuer, receiver and step targets. Cause tags in section 7; `HO*` = hand-over required but absent from caps; `GRANT` = needsTestGrant non-empty; `FLATSCENE` = a playable step has `scenes: []` and needs OF_SCENES_NEW=1.

| St | id | TC name | Lv | Issuer -> receiver (territory) | Step kinds | Caps | In | Territories | Tags |
|---|---|---|---|---|---|---|---|---|---|
| G17 | 65923 | 取回遺留的貨物 | 10 | 阿梅勒@148 -> 凱夏@148 | 0:acc 1:kill 255:rep | event-enemies | no | 148 | INSTALL EOBJ K1 HO* |
| G18 | 65697 | 蕾亞的遺物 | 14 | 呂凱洛@148 -> 呂凱洛@148 | 0:acc 1:talk 2:talk 3:talk 4:talk 5:deliv 255:rep | hand-over,quest-battle | no | 148 | INSTALL QB ORDERDP NOSCENE HO CHOICE |
| G19 | 65982 | 不安的預兆 | 14 | 呂凱洛@148 -> 繆恩@132 | 0:acc 255:rep | - | yes | 132/148 | GRANT |
| G20 | 65983 | 大樹之蔭下蠢動的黑暗 | 14 | 繆恩@132 -> 盧因@204 | 0:acc 1:deliv 2:area 3:QB 255:rep | cutscene,eobj-interact,hand-over,quest-battle | no | 132/204 | INSTALL QB EOBJ DATA HO CUT |
| G21 | 65984 | 祭典的準備 | 14 | 盧因@204 -> 繆恩@132 | 0:acc 1:talk 2:talk 255:rep | - | yes | 132/204 | HO* GRANT |
| G22 | 65985 | 大御靈祭典 | 14 | 繆恩@132 -> 嘉恩・艾・神納@205 | 0:acc 1:talk 255:rep | - | no | 132/133/205 | INSTALL ORDERDP CUT |
| G23 | 66043 | 海都與沙都 | 14 | 嘉恩・艾・神納@205 -> 巴薩羅繆@131 | 0:acc 1:talk 2:talk 3:wait 4:talk 5:inv 6:talk 7:wait 8:talk 255:rep | cutscene,eobj-interact | no | 128/129/130/131/132/205 | INSTALL EOBJ ORDERDP DATA AIRSHIP CUT |
| G24=L24 | 66210 | 海都的工作 | 14 | 巴薩羅繆@131 -> 巴德龍@128 | 0:acc 255:rep | - | yes | 128/131 | GRANT CHOICE |
| L17 | 65949 | 警惕海盜的目光 | 10 | 阿特比爾姆@135 -> 吉姆托塔@135 | 0:acc 1:talk 2:talk 3:talk 255:rep | - | no | 135 | INSTALL ORDERDP CHOICE |
| L18 | 65950 | 烈火中的勝利號 | 14 | 吉姆托塔@135 -> 吉姆托塔@135 | 0:acc 1:talk 2:inv 3:talk 4:talk 255:rep | eobj-interact,quest-battle | no | 135 | INSTALL QB NOSCENE DATA |
| L19 | 66225 | 藍色的刺青 | 14 | 吉姆托塔@135 -> 巴德龍@128 | 0:acc 255:rep | - | yes | 128/135 | HO* GRANT |
| L20 | 66080 | 雨燕塔殖民地的黑暗 | 14 | 巴德龍@128 -> 雷納@128 | 0:acc 1:deliv 2:talk 3:QB 255:rep | cutscene,hand-over,quest-battle,scene-zone-move | no | 128/138 | INSTALL QB ORDERDP HO CUT |
| L21 | 66226 | 紳士淑女的嗜好 | 14 | 雷納@128 -> 巴德龍@128 | 0:acc 1:talk 2:talk 255:rep | - | yes | 128/129 | HO* GRANT |
| L22 | 66081 | 後桅塔晚餐會 | 14 | 巴德龍@128 -> 梅爾維布@198 | 0:acc 1:talk 255:rep | - | no | 128/129/198 | INSTALL ORDERDP CUT |
| L23 | 66082 | 森都與沙都 | 14 | 梅爾維布@198 -> 巴薩羅繆@131 | 0:acc 1:talk 2:talk 3:wait 4:talk 5:inv 6:talk 7:wait 8:talk 255:rep | cutscene,eobj-interact | no | 128/130/131/132/133/198 | INSTALL EOBJ ORDERDP DATA AIRSHIP CUT |
| U17 | 65869 | 前往足跡谷 | 10 | 弗弗魯帕@140 -> 托托魯納@140 | 0:acc 255:rep | - | yes | 140 | CHOICE |
| U18 | 65870 | 下酒還得有魚肉 | 10 | 努努佐夫@140 -> 拉夫@140 | 0:acc 255:rep | - | yes | 140 | CHOICE |
| U19 | 65872 | 銅刃之中的正義 | 14 | 梅麗爾達@140 -> 弗弗魯帕@140 | 0:acc 1:talk 255:rep | quest-battle | no | 140 | INSTALL QB ORDERDP |
| U20 | 66164 | 落日下的銀胄團 | 14 | 弗弗魯帕@140 -> 莫莫蒂@130 | 0:acc 255:rep | - | yes | 130/140 | HO* GRANT |
| U21 | 66087 | 至寶的暗影 | 14 | 莫莫蒂@130 -> 帕帕夏恩@210 | 0:acc 1:deliv 2:wait 3:QB 255:rep | cutscene,eobj-interact,hand-over,quest-battle,scene-zone-move | no | 130/141/210 | INSTALL QB EOBJ HO CUT |
| U22 | 66177 | 籌備晚餐會 | 14 | 歐文@210 -> 莫莫蒂@130 | 0:acc 1:talk 2:talk 255:rep | - | yes | 130/131/210 | HO* GRANT FLATSCENE |
| U23 | 66088 | 王宮的晚餐會 | 14 | 莫莫蒂@130 -> 勞班@130 | 0:acc 1:talk 255:rep | - | no | 130/131 | INSTALL ORDERDP CUT |
| U24 | 66064 | 海都與森都 | 14 | 勞班@130 -> 寂靜的魔道士@133 | 0:acc 1:talk 2:talk 3:wait 4:talk 5:inv 6:talk 7:wait 8:talk 255:rep | cutscene,eobj-interact | no | 128/129/130/132/133 | INSTALL EOBJ ORDERDP DATA AIRSHIP CUT |
| U25 | 66209 | 海都的工作 | 14 | 雙蛇黨軍官@133 -> 巴德龍@128 | 0:acc 255:rep | - | yes | 128/133 | GRANT FLATSCENE CHOICE |
| 25 (U26) | 65781 | 挑戰沙斯塔夏之人 | 15 | 巴德龍@128 -> 巴德龍@128 | 0:acc 1:talk 2:talk 3:talk 4:inst 255:rep | instance-duty | no | 128/129/138 | INSTALL DUTY |
| 26 (U27) | 66212 | 森都的工作 | 15 | 巴德龍@128 -> 繆恩@132 | 0:acc 255:rep | - | yes | 128/132 | GRANT |
| 27 (U28) | 66213 | 在塔姆塔拉的深處 | 16 | 繆恩@132 -> 繆恩@132 | 0:acc 1:talk 2:inst 255:rep | instance-duty | no | 132/148 | INSTALL DUTY |
| 28 (U29) | 66214 | 沙都的工作 | 16 | 繆恩@132 -> 莫莫蒂@130 | 0:acc 255:rep | - | yes | 130/132 | GRANT |
| 29 (U30) | 66196 | 消失在銅鈴中的夢 | 17 | 莫莫蒂@130 -> 莫莫蒂@130 | 0:acc 1:talk 2:talk 3:inst 4:talk 5:QB 255:rep | instance-duty,quest-battle | no | 130/140 | INSTALL DUTY QB NOSCENE CUT |
| 30 (U31) | 66045 | 拂曉血盟 | 17 | 莫莫蒂@130 -> 拂曉血盟成員@212 | 0:acc 1:talk 255:rep | cutscene | yes | 130/140/212 | GRANT FLATSCENE CHOICE CUT |
| 31 (U32) | 66046 | 前往枯骨營地 | 17 | 敏菲利亞@212 -> 伊桑巴德@145 | 0:acc 1:talk 255:rep | - | yes | 145/212 | FLATSCENE CUT |
| 32 (U33) | 66154 | 背後的同謀 | 17 | 伊桑巴德@145 -> 伊桑巴德@145 | 0:acc 1:kill 255:rep | event-enemies | no | 145 | INSTALL EOBJ K2 DATA HO* |
| 33 (U34) | 66155 | 窮人的想法 | 18 | 伊桑巴德@145 -> 伊桑巴德@145 | 0:acc 1:deliv 2:talk 3:talk 255:rep | hand-over | yes | 145 | HO GRANT FLATSCENE CHOICE |
| 34 (U35) | 66156 | 救濟之光 | 18 | 伊桑巴德@145 -> 伊桑巴德@145 | 0:acc 1:talk 2:eobj 3:eobj 4:talk 5:talk 255:rep | eobj-interact | no | 145 | INSTALL EOBJ ORDERDP DATA CHOICE |
| 35 (U36) | 66157 | 同謀之影 | 19 | 伊桑巴德@145 -> 伊桑巴德@145 | 0:acc 1:talk 2:kill 255:rep | event-enemies | no | 145 | INSTALL K2 ORDERDP DATA CHOICE |
| 36 (U37) | 66158 | 空虛的財富 | 19 | 伊桑巴德@145 -> 伊桑巴德@145 | 0:acc 1:talk 2:eobj 3:deliv 4:deliv 5:talk 255:rep | eobj-interact,hand-over | no | 145 | INSTALL EOBJ ORDERDP HO CHOICE |
| 37 (U38) | 66110 | 消失之人的下落 | 19 | 伊桑巴德@145 -> 敏菲利亞@212 | 0:acc 1:talk 2:talk 3:talk 255:rep | - | no | 145/212 | INSTALL ORDERDP |
| 38 (U39) | 65808 | 生命、魔晶石，萬物的答案 | 19 | 敏菲利亞@212 -> 敏菲利亞@212 | 0:acc 1:deliv 255:rep | hand-over | yes | 141/212 | HO GRANT CUT |
| 39 (U40) | 65879 | 凶猛火神伊弗利特 | 20 | 敏菲利亞@212 -> 拂曉血盟成員@212 | 0:acc 1:talk 2:wait 3:talk 4:QB 5:talk 255:rep | cutscene,eobj-interact,instance-duty,quest-battle,scene-zone-move | no | 145/146/212 | INSTALL DUTY QB EOBJ DATA CUT |
| 40 (U41) | 66047 | 英雄之卵 | 20 | 敏菲利亞@212 -> 敏菲利亞@212 | 0:acc 1:talk 2:eobj 255:rep | cutscene,eobj-interact | no | 129/131/133/140/212 | INSTALL EOBJ NOSCENE DATA CUT |
| 41 (U42) alt A/B/C | 66216 | 前行之路（雙蛇黨） | 20 | 雙蛇黨軍官@212 -> 雙蛇黨人事負責人@132 | 0:acc 1:talk 2:talk 255:rep | quest-battle,scene-zone-move | no | 132/152/212 | INSTALL QB ORDERDP |
| 41 (U42) alt A/B/C | 66217 | 前行之路（黑渦團） | 20 | 黑渦團軍官@212 -> 黑渦團人事負責人@128 | 0:acc 1:talk 2:talk 255:rep | quest-battle,scene-zone-move | no | 128/135/212 | INSTALL QB ORDERDP |
| 41 (U42) alt A/B/C | 66218 | 前行之路（不滅隊） | 20 | 不滅隊軍官@212 -> 不滅隊人事負責人@130 | 0:acc 1:talk 2:talk 255:rep | quest-battle | no | 130/140/212 | INSTALL QB NOSCENE |
| 42 (U43) alt A/B/C | 66219 | 森林的意志給我指引 | 20 | 雙蛇黨人事負責人@132 -> 拂曉血盟成員@212 | 0:acc 255:rep | cutscene | yes | 132/212 | GRANT CUT |
| 42 (U43) alt A/B/C | 66220 | 直至大海吞噬一切 | 20 | 黑渦團人事負責人@128 -> 拂曉血盟成員@212 | 0:acc 255:rep | cutscene | yes | 128/212 | GRANT CUT |
| 42 (U43) alt A/B/C | 66221 | 為了財富為了國家 | 20 | 不滅隊人事負責人@130 -> 拂曉血盟成員@212 | 0:acc 255:rep | cutscene | yes | 130/212 | GRANT CUT |
| 43 (U44) | 66049 | 青葉的思考 | 20 | 敏菲利亞@212 -> 沃爾賽勒@132 | 0:acc 255:rep | cutscene | yes | 132/212 | CUT |
| 44 (U45) | 69392 | 花蜜之路 | 20 | 沃爾賽勒@132 -> 阿姆蘭@152 | 0:acc 1:talk 255:rep | - | yes | 132/133/152 |  |
| 45 (U46) | 66245 | 另類的招呼 | 20 | 羅爾佛・霍桑@152 -> 羅爾佛・霍桑@152 | 0:acc 1:talk 255:rep | - | yes | 152 | FLATSCENE |
| 46 (U47) | 66246 | 誘人的特產 | 20 | 羅爾佛・霍桑@152 -> 羅爾佛・霍桑@152 | 0:acc 1:talk 2:kill 255:rep | event-enemies | no | 152 | INSTALL K1 ORDERDP HO* |

## 4. Per-quest detail

Each block: prerequisites, duties / quest battles / cutscenes, exact blocker, data gaps. QB territory = QuestBattle sheet territory type (`quest-battles/<id>.json`), `served` = the field the adapted (改編) fight would use (survey.servedTerritoryId, MEASURED); duty names and territories are copied from `duties/cfc-*.json`.

### G17: 65923 取回遺留的貨物 (Lv 10)
- Requires: 65920 無聲的警鐘 (join all); acceptChecks [65695]. Place 黑衣森林中央林區. Issuer 阿梅勒@黑衣森林中央林區(148); receiver 凱夏@黑衣森林中央林區(148).
- Steps: 0:acc 1:kill 255:rep. Tier A, sceneDispatch incomplete, in playable.json: no. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 160.
- Exact blocker: Not installed (tier A). Step 1 is typed kill but its ToDo is 取回掉落的貨物 qty 2 (UI8AL): the counted objects are EObj clicks (2001016, 2001018 placed in 148 with questUses 65923 seq 1; 5 more placed without questUses), all order-dp, non-completing, step `scenes: []`. The same step has event enemy 鈍蟾蜍 (K1 by IsK1Step ClientQuests.cs:451, no ENpc target); K1Done (just below IsK1Step) credits only the enemy Level row, not the cargo, so a K1-only trial would pass the step without collecting (INFERRED from code). Report 凱夏 scene 23 is a hand-over (HO) although caps has no hand-over.
- Data gaps: none found beyond the gates above. Tags: INSTALL EOBJ K1 HO*.

### G18: 65697 蕾亞的遺物 (Lv 14)
- Requires: 65923 取回遺留的貨物 (join all); acceptChecks [65692]. Place 黑衣森林中央林區. Issuer 呂凱洛@黑衣森林中央林區(148); receiver 呂凱洛@黑衣森林中央林區(148).
- Steps: 0:acc 1:talk 2:talk 3:talk 4:talk 5:deliv 255:rep. Tier D, sceneDispatch inferred, in playable.json: no. Gates in definitions: quest battle 14: entry only at order-dp (owner check); steps [3] have no scene mapping; steps [1, 2, 4] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: quest battle QB14 (sheet e0004, type 227, served field 148; entry order-dp; 4 enemy rows, 4 with a name candidate; allies named 0/layout 2; start set; 4 waves).
- Rewards (client-sheet): gil 101, items 解毒藥, 2 optional (choice) items.
- Exact blocker: Not installed (tier D). QB14 entry only at order-dp (呂凱洛 scene 4 -> 5, step 2). Step 3 has no scene mapping (EObjs 2000053 蕾亞的蛋, 2001837 clicked, scenes 6/10/14 order-dp, non-completing; NPC 庫普魯・叩波). Steps 1, 2, 4 are order-dp. Step 5 deliver-item to 呂凱洛 (hand-over). No eobj sender, no quest-battle entry/fight on the front.
- Data gaps: choice-reward window: `optionalItems` are loaded by the rules (ClientQuests.cs:235) but no front path was found for the choice (grep, INFERRED gap). Tags: INSTALL QB ORDERDP NOSCENE HO CHOICE.

### G19: 65982 不安的預兆 (Lv 14)
- Requires: 65697 蕾亞的遺物 (join all). Place 黑衣森林中央林區. Issuer 呂凱洛@黑衣森林中央林區(148); receiver 繆恩@格里達尼亞新街(132).
- Steps: 0:acc 255:rep. Tier A, sceneDispatch structure, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 230.
- Exact blocker: Playable (tier A, accept 呂凱洛@148, report 繆恩@132 scene 100). Needs 65697 granted (needsTestGrant [65697]) and the player must walk 148 -> 132. No data gap.
- Data gaps: none found beyond the gates above. Tags: GRANT.

### G20: 65983 大樹之蔭下蠢動的黑暗 (Lv 14)
- Requires: 65982 不安的預兆 (join all). Place 格里達尼亞. Issuer 繆恩@格里達尼亞新街(132); receiver 盧因@神勇隊司令室(204).
- Steps: 0:acc 1:deliv 2:area 3:QB 255:rep. Tier D, sceneDispatch speaker-join, in playable.json: no. Gates in definitions: none.
- Duties / battles / cutscenes: quest battle QB12 (sheet e0003, type 226, served field 148; entry structure; 29 enemy rows, 29 with a name candidate; allies named 0/layout 6; start set; 4 waves); 3 cutscene ids [30, 60, 61].
- Rewards (client-sheet): gil 0, items 密林指環.
- Exact blocker: Not installed (tier D). Step 2 enter-area EObj 2001836 is in no npcs table and the definition has territory/levelRow null; QB12 prompt actors 神勇隊師團長 and ENpc 1000457 (1000457 absent from every npcs table). Step 1 deliver-item to 盧因@204 (hand-over). Step 3 quest-battle QB12 (field 148 adapted fight is the only no-new-packet route, INFERRED). definitions-e25d `questBattles` is [] although msq-arr lists QB12.
- Data gaps: EObj [2001836] not in any npcs table; ENpc ids [1000457] (interaction actors) in no npcs table. Tags: INSTALL QB EOBJ DATA HO CUT.

### G21: 65984 祭典的準備 (Lv 14)
- Requires: 65983 大樹之蔭下蠢動的黑暗 (join all). Place 格里達尼亞. Issuer 盧因@神勇隊司令室(204); receiver 繆恩@格里達尼亞新街(132).
- Steps: 0:acc 1:talk 2:talk 255:rep. Tier A, sceneDispatch inferred, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 230, items 默諾阿面具.
- Exact blocker: Playable (tier A) but needsTestGrant [65983]. Report 繆恩 scene 5 -> 6 is a hand-over (HO) with empty caps (hidden hand-over; the flat/scene path does not read ret#NpcTrade). Step 2 talk 貝亞坦@132, step 1 繆恩@132.
- Data gaps: none found beyond the gates above. Tags: HO* GRANT.

### G22: 65985 大御靈祭典 (Lv 14)
- Requires: 65984 祭典的準備 (join all). Place 格里達尼亞. Issuer 繆恩@格里達尼亞新街(132); receiver 嘉恩・艾・神納@芙蓉圓桌(205).
- Steps: 0:acc 1:talk 255:rep. Tier A, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [1] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: 3 cutscene ids [62, 63, 68].
- Rewards (client-sheet): gil 319.
- Exact blocker: Not installed (tier A, caps empty). Only gate: step 1 order-dp (艾斯塔娜@133 scene 5, `scenes: []`). Cutscenes 62, 63, 68 attach to scene 4 which no step maps (sceneDispatch incomplete). Receiver 嘉恩・艾・神納 is in room 205.
- Data gaps: none found beyond the gates above. Tags: INSTALL ORDERDP CUT.

### G23: 66043 海都與沙都 (Lv 14)
- Requires: 65985 大御靈祭典 (join all). Place 格里達尼亞. Issuer 嘉恩・艾・神納@芙蓉圓桌(205); receiver 巴薩羅繆@烏爾達哈來生回廊(131).
- Steps: 0:acc 1:talk 2:talk 3:wait 4:talk 5:inv 6:talk 7:wait 8:talk 255:rep. Tier B, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [1, 2, 4, 5, 6, 8] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: 13 cutscene ids [64, 65, 66, 67, 74, 75, 154, 155, 158, 228, 229, 230]....
- Rewards (client-sheet): gil 286, items 無敵號模型.
- Exact blocker: Not installed (tier B). Airship chain: 34 order-dp interactions across steps 1,2,4,5,6,8; steps 3 and 7 are wait-at-location EObj clicks (飛空艇跳板 2001666@132, 2001669@128), 4,5,6,8 click the ride EObjs 2001674/2001677/2001687; 20 cutscene entries (airfst/airsea/manfst); five town territories (132, 128, 129, 130, 131) are visited by cutscene, not by zone line (INFERRED). EObjs 2001666, 2001669 have a definition Level row but no npcs-table entry; 2001674, 2001677 have neither. Needs eobj-interact + the whole order-dp map.
- Data gaps: EObj [2001666, 2001669, 2001674, 2001677] not in any npcs table. Tags: INSTALL EOBJ ORDERDP DATA AIRSHIP CUT.

### G24=L24: 66210 海都的工作 (Lv 14)
- Requires: 66043 海都與沙都, 66082 森都與沙都 (join any). Place 烏爾達哈. Issuer 巴薩羅繆@烏爾達哈來生回廊(131); receiver 巴德龍@利姆薩・羅敏薩上層甲板(128).
- Steps: 0:acc 255:rep. Tier A, sceneDispatch structure, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 286, items 鳳凰尾巴, 4 optional (choice) items.
- Exact blocker: Playable (tier A, shared by Gridania and Limsa; join any of 66043/66082). needsTestGrant lists both [66043, 66082]; one grant should suffice because the join is `any` (INFERRED from the builder rule). Accept 巴薩羅繆@131, report 巴德龍@128 scene 1. No data gap.
- Data gaps: choice-reward window: `optionalItems` are loaded by the rules (ClientQuests.cs:235) but no front path was found for the choice (grep, INFERRED gap). Tags: GRANT CHOICE.

### L17: 65949 警惕海盜的目光 (Lv 10)
- Requires: 65951 不見蹤影的造船師 (join all). Place 拉諾西亞低地. Issuer 阿特比爾姆@拉諾西亞低地(135); receiver 吉姆托塔@拉諾西亞低地(135).
- Steps: 0:acc 1:talk 2:talk 3:talk 255:rep. Tier A, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [2, 3] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 220, 4 optional (choice) items.
- Exact blocker: Not installed (tier A, caps empty). Steps 2, 3 are order-dp (卡・南戈 scene 2; 可疑的海盜 scene 3, 海盜手下 4,5 non-completing; EObjs 2000766/2000767 焚火 placed in 135, questUses empty, clicked in scenes 6 and 11, non-completing). Only order-dp measurement plus install; the 焚火 clicks are incidental to the step but their interaction role is unmeasured.
- Data gaps: choice-reward window: `optionalItems` are loaded by the rules (ClientQuests.cs:235) but no front path was found for the choice (grep, INFERRED gap). Tags: INSTALL ORDERDP CHOICE.

### L18: 65950 烈火中的勝利號 (Lv 14)
- Requires: 65949 警惕海盜的目光 (join all). Place 拉諾西亞低地. Issuer 吉姆托塔@拉諾西亞低地(135); receiver 吉姆托塔@拉諾西亞低地(135).
- Steps: 0:acc 1:talk 2:inv 3:talk 4:talk 255:rep. Tier D, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [3] have no scene mapping.
- Duties / battles / cutscenes: quest battle QB24 (sheet e0018, type 249, served field 135; entry order-dp; 13 enemy rows, 13 with a name candidate; allies named 0/layout 3; start set; 3 waves).
- Rewards (client-sheet): gil 212, items 解毒藥.
- Exact blocker: Not installed (tier D). QB24 entry: the quest-battle file records entry confidence order-dp (ACTOR3 可疑的海盜), while definitions-e25d lists the matching interactions (steps 1-3, scenes 1-6) as order-exact, so the two sources disagree (MEASURED, both files); `gates` reports only 'steps [3] have no scene mapping'. Step 2 is typed investigate and its target 可疑的海盜 is UNPLACED (no territory, no Level row); step 3 (EObj 2001730 placed@135, questUses empty, scene 6) has no scene mapping per `gates`. No eobj sender, no quest-battle on the front.
- Data gaps: unplaced step targets ['可疑的海盜@UNPLACED']. Tags: INSTALL QB NOSCENE DATA.

### L19: 66225 藍色的刺青 (Lv 14)
- Requires: 65950 烈火中的勝利號 (join all). Place 拉諾西亞低地. Issuer 吉姆托塔@拉諾西亞低地(135); receiver 巴德龍@利姆薩・羅敏薩上層甲板(128).
- Steps: 0:acc 255:rep. Tier A, sceneDispatch structure, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 239.
- Exact blocker: Playable (tier A) but needsTestGrant [65950]. Report 巴德龍@128 scene 2 -> 3 is a hand-over (HO) with empty caps.
- Data gaps: none found beyond the gates above. Tags: HO* GRANT.

### L20: 66080 雨燕塔殖民地的黑暗 (Lv 14)
- Requires: 66225 藍色的刺青 (join all). Place 利姆薩・羅敏薩. Issuer 巴德龍@利姆薩・羅敏薩上層甲板(128); receiver 雷納@利姆薩・羅敏薩上層甲板(128).
- Steps: 0:acc 1:deliv 2:talk 3:QB 255:rep. Tier D, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [2] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: quest battle QB36 (sheet e0040, type 280, served field 138; entry structure; 26 enemy rows, 16 with a name candidate; allies named 0/layout 5; start set; 4 waves); 4 cutscene ids [136, 207, 210, 211].
- Rewards (client-sheet): gil 220, items 碧海指環.
- Exact blocker: Not installed (tier D). Step 1 deliver-item to 雷納 (hand-over) plus QB36 prompt in the same step (structure scene 4). Step 2 order-dp (利斯弗洛@138, EObj 2001739 placed@138 scene 11). Step 3 quest-battle QB36 (adapted fight in field 138). Four cutscenes (207, 210, 211, 136). definitions-e25d `questBattles` is [].
- Data gaps: none found beyond the gates above. Tags: INSTALL QB ORDERDP HO CUT.

### L21: 66226 紳士淑女的嗜好 (Lv 14)
- Requires: 66080 雨燕塔殖民地的黑暗 (join all). Place 利姆薩・羅敏薩. Issuer 雷納@利姆薩・羅敏薩上層甲板(128); receiver 巴德龍@利姆薩・羅敏薩上層甲板(128).
- Steps: 0:acc 1:talk 2:talk 255:rep. Tier A, sceneDispatch inferred, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 230, items 飄羽靴.
- Exact blocker: Playable (tier A) but needsTestGrant [66080]. Report 巴德龍 scene 4 -> 5 is a hand-over (HO) with empty caps. Step 2 talk 嘉・娜希姆@129.
- Data gaps: none found beyond the gates above. Tags: HO* GRANT.

### L22: 66081 後桅塔晚餐會 (Lv 14)
- Requires: 66226 紳士淑女的嗜好 (join all). Place 利姆薩・羅敏薩. Issuer 巴德龍@利姆薩・羅敏薩上層甲板(128); receiver 梅爾維布@提督室(198).
- Steps: 0:acc 1:talk 255:rep. Tier A, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [1] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: 3 cutscene ids [63, 137, 223].
- Rewards (client-sheet): gil 319.
- Exact blocker: Not installed (tier A, caps empty). Only gate: step 1 order-dp (贊特海爾@129 scene 5, `scenes: []`). Cutscenes 137, 63, 223 attach to scene 4 which no step maps. Receiver 梅爾維布 is in room 198.
- Data gaps: none found beyond the gates above. Tags: INSTALL ORDERDP CUT.

### L23: 66082 森都與沙都 (Lv 14)
- Requires: 66081 後桅塔晚餐會 (join all). Place 利姆薩・羅敏薩. Issuer 梅爾維布@提督室(198); receiver 巴薩羅繆@烏爾達哈來生回廊(131).
- Steps: 0:acc 1:talk 2:talk 3:wait 4:talk 5:inv 6:talk 7:wait 8:talk 255:rep. Tier B, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [1, 2, 4, 5, 6, 8] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: 13 cutscene ids [67, 99, 100, 154, 156, 159, 212, 213, 214, 228, 229, 231]....
- Rewards (client-sheet): gil 286, items 無敵號模型.
- Exact blocker: Not installed (tier B). Same airship chain as 66043 (Limsa departure): 34 order-dp interactions, EObjs 2001668, 2001671 (definition Level row, no npcs entry), 2001675, 2001678 (no placement anywhere), 2001688 placed@130; 20 cutscene entries.
- Data gaps: EObj [2001668, 2001671, 2001675, 2001678] not in any npcs table. Tags: INSTALL EOBJ ORDERDP DATA AIRSHIP CUT.

### U17: 65869 前往足跡谷 (Lv 10)
- Requires: 65868 世代相傳的護身刀 (join all). Place 西薩納蘭. Issuer 弗弗魯帕@西薩納蘭(140); receiver 托托魯納@西薩納蘭(140).
- Steps: 0:acc 255:rep. Tier A, sceneDispatch structure, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 204, 2 optional (choice) items.
- Exact blocker: Playable (tier A); prerequisite 65868 is playable. Accept 弗弗魯帕@140, report 托托魯納@140. No data gap.
- Data gaps: choice-reward window: `optionalItems` are loaded by the rules (ClientQuests.cs:235) but no front path was found for the choice (grep, INFERRED gap). Tags: CHOICE.

### U18: 65870 下酒還得有魚肉 (Lv 10)
- Requires: 65869 前往足跡谷 (join all). Place 西薩納蘭. Issuer 努努佐夫@西薩納蘭(140); receiver 拉夫@西薩納蘭(140).
- Steps: 0:acc 255:rep. Tier A, sceneDispatch structure, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 195, 4 optional (choice) items.
- Exact blocker: Playable (tier A). Accept 努努佐夫@140, report 拉夫@140. No data gap.
- Data gaps: choice-reward window: `optionalItems` are loaded by the rules (ClientQuests.cs:235) but no front path was found for the choice (grep, INFERRED gap). Tags: CHOICE.

### U19: 65872 銅刃之中的正義 (Lv 14)
- Requires: 65870 下酒還得有魚肉 (join all); acceptChecks [65871]. Place 西薩納蘭. Issuer 梅麗爾達@西薩納蘭(140); receiver 弗弗魯帕@西薩納蘭(140).
- Steps: 0:acc 1:talk 255:rep. Tier D, sceneDispatch incomplete, in playable.json: no. Gates in definitions: quest battle 39: entry only at order-dp (owner check); steps [1] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: quest battle QB39 (sheet e0043, type 273, served field 140; entry order-dp; 4 enemy rows, 4 with a name candidate; allies named 5/layout 1; start set; 4 waves).
- Rewards (client-sheet): gil 220, items 解毒藥.
- Exact blocker: Not installed (tier D). QB39 entry only at order-dp on 波德溫 (scene 2 -> 3, step 1, in both the quest-battle file and the interaction list; QB39 has 5 named allies). Step 1 also lists EObj 2001852 (placed@140, questUses empty; scene 8 order-dp, non-completing). Report 弗弗魯帕@140. No quest-battle on the front. acceptChecks 65871 has no row in definitions or msq-arr (AcceptBlock does not read acceptChecks; meaning OPEN).
- Data gaps: none found beyond the gates above. Tags: INSTALL QB ORDERDP.

### U20: 66164 落日下的銀胄團 (Lv 14)
- Requires: 65872 銅刃之中的正義 (join all). Place 西薩納蘭. Issuer 弗弗魯帕@西薩納蘭(140); receiver 莫莫蒂@烏爾達哈現世回廊(130).
- Steps: 0:acc 255:rep. Tier A, sceneDispatch structure, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 220.
- Exact blocker: Playable (tier A) but needsTestGrant [65872]. Report 莫莫蒂@130 scene 1 -> 2 is a hand-over (HO) with empty caps.
- Data gaps: none found beyond the gates above. Tags: HO* GRANT.

### U21: 66087 至寶的暗影 (Lv 14)
- Requires: 66164 落日下的銀胄團 (join all). Place 烏爾達哈. Issuer 莫莫蒂@烏爾達哈現世回廊(130); receiver 帕帕夏恩@銀胄團總長室(210).
- Steps: 0:acc 1:deliv 2:wait 3:QB 255:rep. Tier D, sceneDispatch incomplete, in playable.json: no. Gates in definitions: none.
- Duties / battles / cutscenes: quest battle QB38 (sheet e0042, type 271, served field 141; entry structure; 34 enemy rows, 16 with a name candidate; allies named 0/layout 5; start set; 4 waves); 4 cutscene ids [143, 193, 196, 197].
- Rewards (client-sheet): gil 220, items 黃沙指環.
- Exact blocker: Not installed (tier D). Step 1 deliver-item to 歐文@210 (hand-over) with the QB38 prompt on the same actor (structure scene 4 -> 8); step 2 wait-at-location EObj 2001427@141 (placed, questUses 66087 seq 2; click scene 9 order-dp); step 3 quest-battle QB38 (adapted fight in field 141); scene-zone-move into room 210. Cutscenes 193, 196, 197, 143 plus QB cutscenes 194-196. definitions-e25d `questBattles` is [].
- Data gaps: none found beyond the gates above. Tags: INSTALL QB EOBJ HO CUT.

### U22: 66177 籌備晚餐會 (Lv 14)
- Requires: 66087 至寶的暗影 (join all). Place 烏爾達哈. Issuer 歐文@銀胄團總長室(210); receiver 莫莫蒂@烏爾達哈現世回廊(130).
- Steps: 0:acc 1:talk 2:talk 255:rep. Tier A, sceneDispatch incomplete, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 230, items 義士的耳飾.
- Exact blocker: Playable (tier A) but needsTestGrant [66087]. Step 1 has `scenes: []` (莫莫蒂 scene 3 join, 歐文 scene 4) so it needs OF_SCENES_NEW=1; report 莫莫蒂 scene 6 -> 7 is a hand-over (HO) with empty caps.
- Data gaps: none found beyond the gates above. Tags: HO* GRANT FLATSCENE.

### U23: 66088 王宮的晚餐會 (Lv 14)
- Requires: 66177 籌備晚餐會 (join all). Place 烏爾達哈. Issuer 莫莫蒂@烏爾達哈現世回廊(130); receiver 勞班@烏爾達哈現世回廊(130).
- Steps: 0:acc 1:talk 255:rep. Tier A, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [1] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: 3 cutscene ids [63, 144, 224].
- Rewards (client-sheet): gil 319.
- Exact blocker: Not installed (tier A, caps empty). Only gate: step 1 order-dp (巴薩羅繆@131 scene 5, `scenes: []`). Cutscenes 144, 63, 224 attach to scene 4 which no step maps. Receiver 勞班@130.
- Data gaps: none found beyond the gates above. Tags: INSTALL ORDERDP CUT.

### U24: 66064 海都與森都 (Lv 14)
- Requires: 66088 王宮的晚餐會 (join all). Place 烏爾達哈. Issuer 勞班@烏爾達哈現世回廊(130); receiver 寂靜的魔道士@格里達尼亞舊街(133).
- Steps: 0:acc 1:talk 2:talk 3:wait 4:talk 5:inv 6:talk 7:wait 8:talk 255:rep. Tier B, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [2, 4, 5, 6, 8] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: 13 cutscene ids [67, 101, 102, 154, 157, 160, 198, 199, 225, 227, 229, 230]....
- Rewards (client-sheet): gil 286, items 無敵號模型.
- Exact blocker: Not installed (tier B). Airship chain (Ul'dah departure): 33 order-dp interactions, EObj 2001667@130 placed (questUses 66064 seq 3), 2001673@130 placed (no questUses), 2001670, 2001676, 2001686 have no placement anywhere; 20 cutscene entries; report in 133 (寂靜的魔道士).
- Data gaps: EObj [2001670, 2001676, 2001686] not in any npcs table. Tags: INSTALL EOBJ ORDERDP DATA AIRSHIP CUT.

### U25: 66209 海都的工作 (Lv 14)
- Requires: 66064 海都與森都 (join all). Place 格里達尼亞. Issuer 雙蛇黨軍官@格里達尼亞舊街(133); receiver 巴德龍@利姆薩・羅敏薩上層甲板(128).
- Steps: 0:acc 255:rep. Tier A, sceneDispatch structure, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 286, items 鳳凰尾巴, 4 optional (choice) items.
- Exact blocker: Playable (tier A) but needsTestGrant [66064]. Report step has `scenes: []` (巴德龍 scene 1 structure, 雙蛇黨軍官 scene 2 join non-completing), so it needs OF_SCENES_NEW=1.
- Data gaps: choice-reward window: `optionalItems` are loaded by the rules (ClientQuests.cs:235) but no front path was found for the choice (grep, INFERRED gap). Tags: GRANT FLATSCENE CHOICE.

### 25 (U26): 65781 挑戰沙斯塔夏之人 (Lv 15)
- Requires: 66209 海都的工作, 66210 海都的工作 (join any); acceptChecks [66211]. Place 利姆薩・羅敏薩. Issuer 巴德龍@利姆薩・羅敏薩上層甲板(128); receiver 巴德龍@利姆薩・羅敏薩上層甲板(128).
- Steps: 0:acc 1:talk 2:talk 3:talk 4:inst 255:rep. Tier A, sceneDispatch incomplete, in playable.json: no. Gates in definitions: none.
- Duties / battles / cutscenes: duty cfc 4 天然要害沙斯塔夏溶洞 (territory 1036, level 15, 迷宮挑戰; data duties/cfc-4.json).
- Rewards (client-sheet): gil 668, unlocks 天然要害沙斯塔夏溶洞, UNLOCK_LFG_PARTY.
- Exact blocker: Not installed (tier A, cap instance-duty). Only closed capability: instance-duty. Step 4 instance-entry = 天然要害沙斯塔夏溶洞 (cfc 4, territory 1036, level 15); steps 1-3 are talks with 維・梅爾帕@129, 行會的老練冒險者@138, 黃衫隊警備兵@138 and six NPC party members (阿維爾, 莉亞維娜, 帕伊尤・雷伊尤, 艾妲, 伊西多爾, 阿麗亞娜) as non-completing actors; all 19 interactions are order-exact (no order-dp, `gates` empty). Duty entry exists only as test aid or OF_DUTY_WIRE=finder (default off, unmeasured); a clear advances the step through the host-side duty-cleared (Program.cs:2184-2189). acceptChecks 66211 is a same-named definitions row (previous [66209, 66210] any, group unlock:dungeon-unlock, issuer ENpc 1034221 with no name and no placement), not in msq-arr or playable.json; AcceptBlock does not read acceptChecks; the meaning of the check is OPEN.
- Data gaps: none found beyond the gates above. Tags: INSTALL DUTY.

### 26 (U27): 66212 森都的工作 (Lv 15)
- Requires: 65781 挑戰沙斯塔夏之人 (join all). Place 利姆薩・羅敏薩. Issuer 巴德龍@利姆薩・羅敏薩上層甲板(128); receiver 繆恩@格里達尼亞新街(132).
- Steps: 0:acc 255:rep. Tier A, sceneDispatch structure, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 239, items 高級治療劑, 乙太藥.
- Exact blocker: Playable (tier A) with prerequisite 65781 (not playable): needsTestGrant [65781]. Accept 巴德龍@128, report 繆恩@132 scene 1.
- Data gaps: none found beyond the gates above. Tags: GRANT.

### 27 (U28): 66213 在塔姆塔拉的深處 (Lv 16)
- Requires: 66212 森都的工作 (join all). Place 格里達尼亞. Issuer 繆恩@格里達尼亞新街(132); receiver 繆恩@格里達尼亞新街(132).
- Steps: 0:acc 1:talk 2:inst 255:rep. Tier A, sceneDispatch incomplete, in playable.json: no. Gates in definitions: none.
- Duties / battles / cutscenes: duty cfc 2 地下靈殿塔姆・塔拉墓園 (territory 1037, level 16, 迷宮挑戰; data duties/cfc-2.json).
- Rewards (client-sheet): gil 0, items 高級治療劑, 乙太藥, unlocks 地下靈殿塔姆・塔拉墓園.
- Exact blocker: Not installed (tier A, cap instance-duty). Only closed capability: instance-duty. Step 2 instance-entry = 地下靈殿塔姆・塔拉墓園 (cfc 2, territory 1037, level 16); step 1 talk 神勇隊衛兵@148 plus five NPC party members (伊西多爾, 阿麗亞娜, 多勒拉斯・貝阿, 艾・瑪納琺, 琪琪娜); all 12 interactions are order-exact, `gates` empty. Unlocks the duty. Same duty-entry gap as 65781.
- Data gaps: none found beyond the gates above. Tags: INSTALL DUTY.

### 28 (U29): 66214 沙都的工作 (Lv 16)
- Requires: 66213 在塔姆塔拉的深處 (join all). Place 格里達尼亞. Issuer 繆恩@格里達尼亞新街(132); receiver 莫莫蒂@烏爾達哈現世回廊(130).
- Steps: 0:acc 255:rep. Tier A, sceneDispatch structure, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 197.
- Exact blocker: Playable (tier A) but needsTestGrant [66213]. Accept 繆恩@132, report 莫莫蒂@130.
- Data gaps: none found beyond the gates above. Tags: GRANT.

### 29 (U30): 66196 消失在銅鈴中的夢 (Lv 17)
- Requires: 66214 沙都的工作 (join all). Place 烏爾達哈. Issuer 莫莫蒂@烏爾達哈現世回廊(130); receiver 莫莫蒂@烏爾達哈現世回廊(130).
- Steps: 0:acc 1:talk 2:talk 3:inst 4:talk 5:QB 255:rep. Tier D, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [4] have no scene mapping.
- Duties / battles / cutscenes: duty cfc 3 封鎖坑道銅鈴銅山 (territory 1038, level 17, 迷宮挑戰; data duties/cfc-3.json); quest battle QB44 (sheet e0046, type 274, served town 130; entry order-dp; 3 enemy rows, 3 with a name candidate; allies named 0/layout 0; start null; 3 waves); 3 cutscene ids [79, 215, 216].
- Rewards (client-sheet): gil 848, items 高級治療劑, 乙太藥, unlocks 封鎖坑道銅鈴銅山.
- Exact blocker: Not installed (tier D; caps instance-duty, quest-battle). Step 3 instance-entry = 封鎖坑道銅鈴銅山 (cfc 3, territory 1038); step 5 quest-battle QB44 (territory type 274, served in town 130, `adaptedProposal.start` null, 3 enemies named, no allies) is a different fight from the dungeon. QB44 entry: the quest-battle file says order-dp (鐵燈團衛兵, ACTOR2), while definitions-e25d lists that interaction (scene 9) as order-exact: sources disagree. Step 4 has no scene mapping per `gates` (EObj 2001854@130 placed, questUses empty; scene 12 with cutscenes 215/79/216). definitions lists QB44 with placement INFERRED (afterSeq 5).
- Data gaps: none found beyond the gates above. Tags: INSTALL DUTY QB NOSCENE CUT.

### 30 (U31): 66045 拂曉血盟 (Lv 17)
- Requires: 66196 消失在銅鈴中的夢 (join all). Place 烏爾達哈. Issuer 莫莫蒂@烏爾達哈現世回廊(130); receiver 拂曉血盟成員@砂之家(212).
- Steps: 0:acc 1:talk 255:rep. Tier B, sceneDispatch speaker-join, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: 3 cutscene ids [80, 81, 161].
- Rewards (client-sheet): gil 0, items 黃昏灣傳送網使用券, 4 optional (choice) items.
- Exact blocker: Playable (tier B, cutscene) but needsTestGrant [66196]. Report step has `scenes: []` (拂曉血盟成員 scene 3 cutscene, 塔塔露 scene 5 join non-completing) so it needs OF_SCENES_NEW=1; step 1 talk 塔塔露@140 scene 2 (cutscene 80; 81/161 at scene 4). Rewards: 40 傳送券, 收藏品技能 system reward and 4 optional items (choice window unmeasured).
- Data gaps: choice-reward window: `optionalItems` are loaded by the rules (ClientQuests.cs:235) but no front path was found for the choice (grep, INFERRED gap). Tags: GRANT FLATSCENE CHOICE CUT.

### 31 (U32): 66046 前往枯骨營地 (Lv 17)
- Requires: 66045 拂曉血盟 (join all). Place 砂之家. Issuer 敏菲利亞@砂之家(212); receiver 伊桑巴德@東薩納蘭(145).
- Steps: 0:acc 1:talk 255:rep. Tier A, sceneDispatch speaker-join, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: 1 cutscene ids [82].
- Rewards (client-sheet): gil 203, items 驅幻晶.
- Exact blocker: Playable (tier A); prerequisite 66045 is playable (needsTestGrant []). Step 1 has `scenes: []` (桑克瑞德 scenes 1, 2 join) so it needs OF_SCENES_NEW=1; cutscene 82 at scene 50 is mapped by no step (INFERRED unassigned).
- Data gaps: none found beyond the gates above. Tags: FLATSCENE CUT.

### 32 (U33): 66154 背後的同謀 (Lv 17)
- Requires: 66046 前往枯骨營地 (join all). Place 東薩納蘭. Issuer 伊桑巴德@東薩納蘭(145); receiver 伊桑巴德@東薩納蘭(145).
- Steps: 0:acc 1:kill 255:rep. Tier A, sceneDispatch incomplete, in playable.json: no. Gates in definitions: kill: event enemies + talk target (K2): kill requirement OPEN.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 235.
- Exact blocker: Not installed (tier A, cap event-enemies). K2: step 1 is kill typed with ENpc targets 悽慘的遺體 x3 (UNPLACED) plus event enemy 蜥蜴人破壞者 (BNpcName 1177, BNpcBase 166, Level 4100865@145); IsK1Step is false so the step never completes by kills (ClientQuests.cs:483-487). The ToDo is 回收悽慘的遺體 qty 3 (UI8AH): EObj clicks 2001663/2001664/2001665 (placed@145, questUses empty; 2001866 also). Counter-less kill with qty 0 (OPEN). Report is a hand-over (HO) with empty caps; acceptChecks none. Name evidence is pack-reference.
- Data gaps: unplaced step targets ['悽慘的遺體@UNPLACED']. Tags: INSTALL EOBJ K2 DATA HO*.

### 33 (U34): 66155 窮人的想法 (Lv 18)
- Requires: 66154 背後的同謀 (join all). Place 東薩納蘭. Issuer 伊桑巴德@東薩納蘭(145); receiver 伊桑巴德@東薩納蘭(145).
- Steps: 0:acc 1:deliv 2:talk 3:talk 255:rep. Tier C, sceneDispatch inferred, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 209, 3 optional (choice) items.
- Exact blocker: Playable (tier C, hand-over) but needsTestGrant [66154]. Step 1 deliver-item to 安古斯特 (hand-over, needs OF_QUEST_ALLOW_HANDOVER=1); step 2 has `scenes: []` (three talk targets) so it needs OF_SCENES_NEW=1.
- Data gaps: choice-reward window: `optionalItems` are loaded by the rules (ClientQuests.cs:235) but no front path was found for the choice (grep, INFERRED gap). Tags: HO GRANT FLATSCENE CHOICE.

### 34 (U35): 66156 救濟之光 (Lv 18)
- Requires: 66155 窮人的想法 (join all). Place 東薩納蘭. Issuer 伊桑巴德@東薩納蘭(145); receiver 伊桑巴德@東薩納蘭(145).
- Steps: 0:acc 1:talk 2:eobj 3:eobj 4:talk 5:talk 255:rep. Tier A, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [1, 2, 3, 4, 5] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 0, 3 optional (choice) items.
- Exact blocker: Not installed (tier A, caps eobj-interact). Steps 2, 3 interact-eobj: 下葬地點 2001657 twice (placed@145, questUses 66156 seq 2 roles present+target) and 準備下葬的遺體 2001658 (placed, questUses seq 3); all steps 1-5 order-dp, `scenes: []`; step 3 also lists ENpc 1003968 with no name and no placement; step 4 shows 2001658 with territory/levelRow null. Counter semantic (carry then bury) needs the eobj sender. 4 of 6 steps are EObj or order-dp.
- Data gaps: ENpc ids [1003968] (interaction actors) in no npcs table; choice-reward window: `optionalItems` are loaded by the rules (ClientQuests.cs:235) but no front path was found for the choice (grep, INFERRED gap). Tags: INSTALL EOBJ ORDERDP DATA CHOICE.

### 35 (U36): 66157 同謀之影 (Lv 19)
- Requires: 66156 救濟之光 (join all). Place 東薩納蘭. Issuer 伊桑巴德@東薩納蘭(145); receiver 伊桑巴德@東薩納蘭(145).
- Steps: 0:acc 1:talk 2:kill 255:rep. Tier A, sceneDispatch inferred, in playable.json: no. Gates in definitions: steps [1] are mapped by order alone (order-dp): measure in the client first; kill: event enemies + talk target (K2): kill requirement OPEN.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 250, 3 optional (choice) items.
- Exact blocker: Not installed (tier A, cap event-enemies). K2 on step 2 (kill 腐屍守衛 BNpcName 1218 @Level 4102012 and 腐屍法師 1219 @4102013 in 145, with ENpc target 奧爾森): kills never complete the step (ClientQuests.cs:483-487); EObj 2001868 placed, clicked in scene 16. Step 1 order-dp talk 衣衫襤褸的少年@145 with three unnamed ENpc actors 1003972-1003974 absent from every npcs table. Name evidence is pack-reference.
- Data gaps: ENpc ids [1003972, 1003973, 1003974] (interaction actors) in no npcs table; choice-reward window: `optionalItems` are loaded by the rules (ClientQuests.cs:235) but no front path was found for the choice (grep, INFERRED gap). Tags: INSTALL K2 ORDERDP DATA CHOICE.

### 36 (U37): 66158 空虛的財富 (Lv 19)
- Requires: 66157 同謀之影 (join all). Place 東薩納蘭. Issuer 伊桑巴德@東薩納蘭(145); receiver 伊桑巴德@東薩納蘭(145).
- Steps: 0:acc 1:talk 2:eobj 3:deliv 4:deliv 5:talk 255:rep. Tier C, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [2] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 238, 3 optional (choice) items.
- Exact blocker: Not installed (tier C, caps eobj-interact, hand-over). Step 2 interact-eobj 可疑的傳單 2001410 (placed@145, questUses empty, definition levelRow null; order-dp); steps 3 and 4 deliver-item (hand-over) to 桑克瑞德 and 奧爾森; step 1 talk qty 3 on 桑克瑞德 (join).
- Data gaps: choice-reward window: `optionalItems` are loaded by the rules (ClientQuests.cs:235) but no front path was found for the choice (grep, INFERRED gap). Tags: INSTALL EOBJ ORDERDP HO CHOICE.

### 37 (U38): 66110 消失之人的下落 (Lv 19)
- Requires: 66158 空虛的財富 (join all). Place 東薩納蘭. Issuer 伊桑巴德@東薩納蘭(145); receiver 敏菲利亞@砂之家(212).
- Steps: 0:acc 1:talk 2:talk 3:talk 255:rep. Tier A, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [1] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 453.
- Exact blocker: Not installed (tier A, caps empty). Only gate: step 1 order-dp (five villager targets 內爾, 斯威恩希爾特, 奧里爾迪絲, 艾爾姆嘉德, 阿德爾斯塔恩, scenes 12-16, `scenes: []`). Receiver 敏菲利亞@212.
- Data gaps: none found beyond the gates above. Tags: INSTALL ORDERDP.

### 38 (U39): 65808 生命、魔晶石，萬物的答案 (Lv 19)
- Requires: 66110 消失之人的下落 (join all). Place 砂之家. Issuer 敏菲利亞@砂之家(212); receiver 敏菲利亞@砂之家(212).
- Steps: 0:acc 1:deliv 255:rep. Tier C, sceneDispatch inferred, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: 1 cutscene ids [83].
- Rewards (client-sheet): gil 215, items 武器箱（18～21級）.
- Exact blocker: Playable (tier C, hand-over) but needsTestGrant [66110]. Step 1 deliver-item to 繆塔米克斯@141 (hand-over); report 敏菲利亞 scene 3 -> 4 hand-over. Cutscene 83 at scene 2 (no mapped step). Needs OF_QUEST_ALLOW_HANDOVER=1.
- Data gaps: none found beyond the gates above. Tags: HO GRANT CUT.

### 39 (U40): 65879 凶猛火神伊弗利特 (Lv 20)
- Requires: 65808 生命、魔晶石，萬物的答案 (join all). Place 砂之家. Issuer 敏菲利亞@砂之家(212); receiver 拂曉血盟成員@砂之家(212).
- Steps: 0:acc 1:talk 2:wait 3:talk 4:QB 5:talk 255:rep. Tier D, sceneDispatch incomplete, in playable.json: no. Gates in definitions: none.
- Duties / battles / cutscenes: duty cfc 56 伊弗利特討伐戰 (territory 1045, level 20, 討伐殲滅戰; data duties/cfc-56.json); quest battle QB45 (sheet e0047, type 275, served field 145; entry order-dp; 22 enemy rows, 22 with a name candidate; allies named 0/layout 5; start set; 4 waves); 1 cutscene ids [88].
- Rewards (client-sheet): gil 1245, items 拂曉手環, unlocks 伊弗利特討伐戰.
- Exact blocker: Not installed (tier D; caps cutscene, eobj-interact, instance-duty, quest-battle, scene-zone-move). QB45 prompt is started in step 1 (不滅隊鬥軍曹 scene 2 -> 8, order-exact; ENpc 1005161 order-dp, not in any npcs table); step 2 wait-at-location EObj 2001592@145 (placed, questUses seq 2; scene 3 order-dp; cutscene 88 at scene 52); step 4 is the typed quest-battle step whose target 阿達拉 (1005018) is UNPLACED; QB45 territory type 275, 22 enemies named, 5 layout allies; instance 伊弗利特討伐戰 cfc 56 (territory 1045, level 20). Five more actors (1005141-1005145) in no npcs table. definitions-e25d `questBattles` is [] but `instances` lists cfc 56.
- Data gaps: ENpc ids [1005141, 1005142, 1005143, 1005144, 1005145, 1005161] (interaction actors) in no npcs table; unplaced step targets ['阿達拉@UNPLACED']. Tags: INSTALL DUTY QB EOBJ DATA CUT.

### 40 (U41): 66047 英雄之卵 (Lv 20)
- Requires: 65879 凶猛火神伊弗利特 (join all). Place 砂之家. Issuer 敏菲利亞@砂之家(212); receiver 敏菲利亞@砂之家(212).
- Steps: 0:acc 1:talk 2:eobj 255:rep. Tier B, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [2] have no scene mapping.
- Duties / battles / cutscenes: 8 cutscene ids [89, 90, 91, 92, 93, 151, 152, 153].
- Rewards (client-sheet): gil 968.
- Exact blocker: Not installed (tier B, caps cutscene, eobj-interact). Step 2 interact-eobj: 指定地點 2001690@133 (definition Level row 4106969, no npcs-table entry) and 2001691@131 (placed, questUses seq 2), 10 order-dp interactions in that step (five ENpc ids 1004870-1004872, 1004874, 1006178 absent from every npcs table); step 2 has no scene mapping; eight cutscenes (89-93, 151-153) have cutbPath null in msq-arr but the cutb is resolved in data/story/cutscenes/*.json. Target 贊特海爾@129.
- Data gaps: EObj [2001690] not in any npcs table; ENpc ids [1004870, 1004871, 1004872, 1004874, 1006178] (interaction actors) in no npcs table. Tags: INSTALL EOBJ NOSCENE DATA CUT.

### 41 (U42) alt A/B/C: 66216 前行之路（雙蛇黨） (Lv 20)
- Requires: 66047 英雄之卵 (join all); questLock [66217, 66218]. Place 砂之家. Issuer 雙蛇黨軍官@砂之家(212); receiver 雙蛇黨人事負責人@格里達尼亞新街(132).
- Steps: 0:acc 1:talk 2:talk 255:rep. Tier D, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [2] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: quest battle QB46 (sheet e0048, type 277, served field 152; entry join; 9 enemy rows, 9 with a name candidate; allies named 0/layout 3; start set; 4 waves).
- Rewards (client-sheet): gil 0, items 蜂蜜黃染劑.
- Exact blocker: Not installed (tier D, caps quest-battle, scene-zone-move). One of three mutually locked branches (questLock 66217, 66218). Step 1 talk 雙蛇黨人事負責人@132 with the QB46 prompt on 雙蛇黨軍官 (join scene 4 -> 5/6); step 2 order-dp 飛空艇乘務員@152 (EObjs 2001713, 2001806 placed@152, order-dp). QB46: territory type 277 served in field 152, entry join, 9 enemies named, 3 allies layout. No Grand Company enlistment path found in front or host (grep).
- Data gaps: none found beyond the gates above. Tags: INSTALL QB ORDERDP.

### 41 (U42) alt A/B/C: 66217 前行之路（黑渦團） (Lv 20)
- Requires: 66047 英雄之卵 (join all); questLock [66216, 66218]. Place 砂之家. Issuer 黑渦團軍官@砂之家(212); receiver 黑渦團人事負責人@利姆薩・羅敏薩上層甲板(128).
- Steps: 0:acc 1:talk 2:talk 255:rep. Tier D, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [2] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: quest battle QB48 (sheet e0050, type 279, served field 135; entry join; 9 enemy rows, 9 with a name candidate; allies named 0/layout 3; start set; 4 waves).
- Rewards (client-sheet): gil 0, items 衛月紅染劑.
- Exact blocker: Not installed (tier D). Branch B (黑渦團): QB48 (territory type 279, served in 135), step 2 order-dp 飛空艇乘務員@135, EObjs 2001656/2001807 placed@135. Same gaps as 66216.
- Data gaps: none found beyond the gates above. Tags: INSTALL QB ORDERDP.

### 41 (U42) alt A/B/C: 66218 前行之路（不滅隊） (Lv 20)
- Requires: 66047 英雄之卵 (join all); questLock [66217, 66216]. Place 砂之家. Issuer 不滅隊軍官@砂之家(212); receiver 不滅隊人事負責人@烏爾達哈現世回廊(130).
- Steps: 0:acc 1:talk 2:talk 255:rep. Tier D, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [2] have no scene mapping.
- Duties / battles / cutscenes: quest battle QB47 (sheet e0049, type 278, served field 140; entry join; 9 enemy rows, 9 with a name candidate; allies named 0/layout 3; start set; 4 waves).
- Rewards (client-sheet): gil 0, items 煤煙黑染劑.
- Exact blocker: Not installed (tier D). Branch C (不滅隊): QB47 (territory type 278, served 140); step 2 has no scene mapping per `gates` (飛空艇乘務員@140; EObjs 2001714/2001808 placed@140, non-completing order-dp). The interaction list flags the QB start on 黑渦團軍官 (order-dp) while the QB47 entry actor in the quest-battle file is 不滅隊軍官 (join): mismatch, OPEN.
- Data gaps: none found beyond the gates above. Tags: INSTALL QB NOSCENE.

### 42 (U43) alt A/B/C: 66219 森林的意志給我指引 (Lv 20)
- Requires: 66216 前行之路（雙蛇黨） (join all). Place 格里達尼亞. Issuer 雙蛇黨人事負責人@格里達尼亞新街(132); receiver 拂曉血盟成員@砂之家(212).
- Steps: 0:acc 255:rep. Tier B, sceneDispatch structure, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: 2 cutscene ids [220, 391].
- Rewards (client-sheet): gil 1025.
- Exact blocker: Playable (tier B, cutscene) but needsTestGrant [66216]. Accept 雙蛇黨人事負責人@132 (cutscene 220 at scene 1), report 拂曉血盟成員@212 (cutscene 391 at scene 4). Branch A follow-up; grand-company rank reward items/state not served (OPEN).
- Data gaps: none found beyond the gates above. Tags: GRANT CUT.

### 42 (U43) alt A/B/C: 66220 直至大海吞噬一切 (Lv 20)
- Requires: 66217 前行之路（黑渦團） (join all). Place 利姆薩・羅敏薩. Issuer 黑渦團人事負責人@利姆薩・羅敏薩上層甲板(128); receiver 拂曉血盟成員@砂之家(212).
- Steps: 0:acc 255:rep. Tier B, sceneDispatch structure, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: 2 cutscene ids [221, 391].
- Rewards (client-sheet): gil 1025.
- Exact blocker: Playable (tier B) but needsTestGrant [66217]. Branch B follow-up (cutscenes 221, 222).
- Data gaps: none found beyond the gates above. Tags: GRANT CUT.

### 42 (U43) alt A/B/C: 66221 為了財富為了國家 (Lv 20)
- Requires: 66218 前行之路（不滅隊） (join all). Place 烏爾達哈. Issuer 不滅隊人事負責人@烏爾達哈現世回廊(130); receiver 拂曉血盟成員@砂之家(212).
- Steps: 0:acc 255:rep. Tier B, sceneDispatch structure, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: 2 cutscene ids [222, 391].
- Rewards (client-sheet): gil 1025.
- Exact blocker: Playable (tier B) but needsTestGrant [66218]. Branch C follow-up (cutscene path via data/story/cutscenes).
- Data gaps: none found beyond the gates above. Tags: GRANT CUT.

### 43 (U44): 66049 青葉的思考 (Lv 20)
- Requires: 66219 森林的意志給我指引, 66220 直至大海吞噬一切, 66221 為了財富為了國家 (join any). Place 砂之家. Issuer 敏菲利亞@砂之家(212); receiver 沃爾賽勒@格里達尼亞新街(132).
- Steps: 0:acc 255:rep. Tier B, sceneDispatch structure, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: 1 cutscene ids [150].
- Rewards (client-sheet): gil 1245.
- Exact blocker: Playable (tier B, cutscene 150 at scene 1); join `any` of 66219/66220/66221, needsTestGrant []. Accept 敏菲利亞@212, report 沃爾賽勒@132 scene 2.
- Data gaps: none found beyond the gates above. Tags: CUT.

### 44 (U45): 69392 花蜜之路 (Lv 20)
- Requires: 66049 青葉的思考 (join all); acceptChecks [66244]. Place 格里達尼亞. Issuer 沃爾賽勒@格里達尼亞新街(132); receiver 阿姆蘭@黑衣森林東部林區(152).
- Steps: 0:acc 1:talk 255:rep. Tier A, sceneDispatch inferred, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 1078.
- Exact blocker: Playable (tier A). Step 1 talk 米泰妮@133 (order-exact scene 2); accept 沃爾賽勒@132, report 阿姆蘭@152. acceptChecks 66244 has no row in definitions-e25d or msq-arr (MEASURED); AcceptBlock does not read acceptChecks; meaning OPEN.
- Data gaps: none found beyond the gates above. Tags: .

### 45 (U46): 66245 另類的招呼 (Lv 20)
- Requires: 69392 花蜜之路 (join all). Place 黑衣森林東部林區. Issuer 羅爾佛・霍桑@黑衣森林東部林區(152); receiver 羅爾佛・霍桑@黑衣森林東部林區(152).
- Steps: 0:acc 1:talk 255:rep. Tier A, sceneDispatch inferred, in playable.json: yes. Gates in definitions: none.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 1078.
- Exact blocker: Playable (tier A). Step 1 talk 3 NPCs (伊莎貝爾, 布萊賽特, 蒙娜) in 152 with `scenes: []`: needs OF_SCENES_NEW=1; report 羅爾佛・霍桑 scene 5.
- Data gaps: none found beyond the gates above. Tags: FLATSCENE.

### 46 (U47): 66246 誘人的特產 (Lv 20)
- Requires: 66245 另類的招呼 (join all). Place 黑衣森林東部林區. Issuer 羅爾佛・霍桑@黑衣森林東部林區(152); receiver 羅爾佛・霍桑@黑衣森林東部林區(152).
- Steps: 0:acc 1:talk 2:kill 255:rep. Tier A, sceneDispatch incomplete, in playable.json: no. Gates in definitions: steps [1] are mapped by order alone (order-dp): measure in the client first.
- Duties / battles / cutscenes: none.
- Rewards (client-sheet): gil 1245.
- Exact blocker: Not installed (tier A, cap event-enemies). Step 2 kill is K1 (event enemy 食腐獸 BNpcName 33, no ENpc target, EObj 2001902 指定地點@152 Level 4268415 with two non-completing clicks); step 1 order-dp 羅莎・霍桑@152; report is a hand-over (HO). Not installed and K1 off.
- Data gaps: none found beyond the gates above. Tags: INSTALL K1 ORDERDP HO*.

## 5. First wall per route and chain state

Assumption: stations 5-16 of the route are done (they are not: see stations-5-16.md; the baseline chain is far shorter). Chain = consecutive stations playable without a test grant and without a closed capability.

| Route | Free run from station 17 | First wall | Why (exact) |
|---|---|---|---|
| Gridania | 0 | 17 = 65923 取回遺留的貨物 | not installed; step 1 counts EObj clicks (cargo) and a K1 event enemy (鈍蟾蜍); hidden hand-over at the report; step `scenes: []` order-dp |
| Limsa | 0 | 17 = 65949 警惕海盜的目光 | not installed; only blocker is order-dp scenes 2/3 (measurement item), no closed capability |
| Ul'dah | 2 (65869, 65870, both playable, needsTestGrant []) | 19 = 65872 銅刃之中的正義 | QB39 entry at order-dp, no quest-battle on the front, not installed |
| Merged (all) | 0 | 25 = 65781 挑戰沙斯塔夏之人 | instance-duty: duty entry only by test aid/finder switch, step 4 instance-entry cfc 4 |

The playable quests of the city parts (65982, 65984, 66210, 66225, 66226, 66164, 66177, 66209) all have needsTestGrant naming an unlisted predecessor, so they only run after `questgrant`, and five of them (65984, 66225, 66226, 66164, 66177) carry a hidden hand-over on the report step (flat/scene path does not read the NpcTrade answer; spec stations-5-16 section 3, OPEN whether completion needs the event item). 66212, 66214, 66045, 66219-66221, 65808, 66155 are likewise granted-only. Only 65869, 65870, 66049, 69392 are playable with no flag at all (and 66049/69392 still follow granted predecessors).

**Merged segment dependencies**: 65781 -> 66213 -> 66196 are three dungeon quests (Sastasha cfc 4, Tam-Tara cfc 2, Copperbell cfc 3) each followed by a short non-duty quest; 65879 is a trial (Ifrit cfc 56) preceded by two hand-over quests; 66216/17/18 are quest battles; 66154-66158 are the East Thanalan (145) investigation chain (EObj clicks, K2, hand-overs).

## 6. Findings, data gaps and OPEN items

0. **Cheapest opening in the range: stations 25-28 (65781, 66212, 66213, 66214).** 65781 and 66213 have `gates` empty, 19 and 12 order-exact interactions and no order-dp (MEASURED, definitions-e25d.json); their only closed capability is instance-duty (cfc 4 Sastasha, cfc 2 Tam-Tara; entry by test aid/finder switch, clear credited by the host-side duty-cleared, Program.cs:2184-2189). 66212 and 66214 are playable and need only the grants/clears of their predecessors. The next dungeon quest 66196 is not equally cheap: QB44 and a step with no scene mapping on top of instance-duty.
1. **No quest of the range can be walked to completion today** from a normal start: of 50, 22 are in playable.json and every one of those except 65869, 65870, 66049 and 69392 needs a test grant or a hidden hand-over or OF_SCENES_NEW=1 (section 7). The first genuine front/rules walls are quest-battle (11 quests, QB12, 14, 24, 36, 38, 39, 44, 45, 46, 47, 48), instance-duty (4 quests, cfc 4, 2, 3, 56) and eobj-interact (11 quests, three of them the airship chains).
2. **Quest-battle territories**: the adapted in-field fight (spec stations-5-16 section 4C way 1) is data-supported for QB14, 12, 24, 36, 38, 39, 45, 46, 47, 48 (`survey.served` = field, `servedTerritoryId` 148, 148, 135, 138, 141, 140, 145, 152, 140, 135 in that order) but **not** for QB44 (66196): its survey says `served: town` 130 (bg w1t1), so an in-field fight is not a given there. QB45 and QB44 also have an instance-duty sibling in the same quest.
3. **definitions-e25d `questBattles` is empty** for 65983 (QB12), 66080 (QB36), 66087 (QB38) and 65879 (QB45), while msq-arr.json lists them; any generator reading only definitions loses the battle (MEASURED comparison). 65879 also has `instances` cfc 56.
4. **EObj placement gaps** (MEASURED against all `npcs/*.json`): definition Level row present but no npcs-table entry: 2001666, 2001669 (66043), 2001668, 2001671 (66082), 2001690 (66047); no placement anywhere: 2001674, 2001677 (66043), 2001675, 2001678 (66082), 2001670, 2001676, 2001686 (66064), 2001836 (65983); airship ride objects 2001687, 2001688 are placed in 130 without questUses.
5. **ENpc gaps**: ids absent from every npcs table: 1000457 (65983), 1003968 (66156), 1003972-1003974 (66157), 1005141-1005145 and 1005161 (65879), 1004870-1004872, 1004874, 1006178 (66047); unplaced step targets: 可疑的海盜 (65950 step 2), 悽慘的遺體 x3 (66154), 阿達拉 (65879 step 4).
6. **Order-dp and no-scene gates** (definitions `gates`, MEASURED): order-dp on 65697, 65985, 66043, 65949, 66080, 66081, 66082, 65872, 66088, 66064, 66156, 66157, 66158, 66110, 66216, 66217, 66246 (17 quests; 66154 and 66218 carry order-dp interactions but their `gates` name other causes); quest battle entry confidence order-dp on QB14 (65697), QB24 (65950), QB39 (65872), QB44 (66196), QB45 (65879); no scene mapping on 65697 (step 3), 65950 (step 3), 66196 (step 4), 66047 (step 2), 66218 (step 2). Cutscenes attached to a scene no step maps: 65985, 66081, 66088 (scene 4), 66046 (scene 50), 65808 (scene 2) - INFERRED unassigned.
7. **K1/K2 and counting**: 65923 is K1 by the code but its ToDo counts cargo EObjs, which K1Done does not check (INFERRED); 66154 and 66157 are K2 (never complete by kills); 66246 is K1 with two non-completing EObj clicks. All five kill names are `pack-reference` evidence for BNpcName (592 鈍蟾蜍, 1177 蜥蜴人破壞者, 1218 腐屍守衛, 1219 腐屍法師, 33 食腐獸): the displayed names must be bound with tools/job_audit/check_enemy_names.py before any spawn work (not run here).
8. **acceptChecks** (QST_ACCEPT_CHECK, 65923 -> 65695, 65697 -> 65692, 65872 -> 65871, 65781 -> 66211, 69392 -> 66244) are ignored by `AcceptBlock`. 65695, 65692, 65871, 66244 have no row in definitions-e25d or msq-arr; 66211 has a row with the same name as 65781, the same prerequisites (previous [66209, 66210], join any) and group `unlock:dungeon-unlock`, an unnamed unplaced issuer (ENpc 1034221) and capability instance-duty, so it looks like a variant of 65781 (INFERRED); it is in neither msq-arr routes nor playable.json. OPEN: what the original check enforces.
9. **Airship quests** (66043, 66082, 66064; tier B): 33-34 order-dp interactions each, 20 cutscene entries, five town territories per quest; the largest single piece of Codex-side scene-order work in the range and needs at least eobj-interact + cutscene on the front (everything else unmeasured).
10. **Grand Company branch** 66216/17/18: no enlistment code or data was found; the three are listed in sequence in the route data but exclusive by `questLock` (which `AcceptBlock` does not read, so the rules would presumably offer all three, INFERRED).
11. **Choice rewards** (`optionalItems`, 11 quests): loaded but no front choice path found (grep of event_flow.py and QuestHost.cs, INFERRED gap).
12. **Rewards that unlock content**: 65781 (Sastasha unlock + UNLOCK_LFG_PARTY), 66213 (Tam-Tara), 66196 (Copperbell), 65879 (Ifrit); 66045 grants a system reward (收藏品技能) and 40 傳送券; levels 15-20 of the range need the character at that level (AcceptBlock level rule).
13. **OPEN, needs client**: every capability in this range is unmeasured live (EObj click carrier, QB prompt return value, instance entry from NPC/duty finder, cutscene flags for the airship). Nothing here is a claim about client behaviour.

## 7. Blockers grouped by cause (final section)

Tags are computed from required needs only (step type, completing interaction, ToDo), not from incidental non-completing interactions: EOBJ = a step of type interact-eobj/wait-at-location/investigate/enter-area with EObj targets (plus 65923 and 66154 whose kill-typed step ToDo counts EObj collection); HO = a deliver-item step or a completing hand-over interaction; K1/K2 per IsK1Step; ORDERDP/NOSCENE = the generator's own gate text (`gates`). Counts are unique quests of the 50. Primary cause = first of: DUTY, QB, EOBJ, K2, K1, ORDERDP, NOSCENE, DATA, HO, HO*, INSTALL, GRANT, FLATSCENE.

| Cause tag | Meaning | Quests with the tag | Quests whose primary cause it is |
|---|---|---|---|
| INSTALL | not in playable.json (every tier A-D row outside the 22 listed) | 28 | 0  |
| DUTY | instance-duty (dungeon/trial entry + clear) | 4 | 4 [65781, 66213, 66196, 65879] |
| QB | quest-battle (prompt, fight, result) | 11 | 9 [65697, 65983, 65950, 66080, 65872, 66087, 66216, 66217, 66218] |
| EOBJ | eobj-interact (click an event object, no front sender) | 11 | 8 [65923, 66043, 66082, 66064, 66154, 66156, 66158, 66047] |
| K1 | event-enemies K1 (spawner + credit off) | 2 | 1 [66246] |
| K2 | event-enemies K2 (never completes by kills, OPEN rule) | 2 | 1 [66157] |
| ORDERDP | order-dp scene mapping unmeasured (generator excludes these from the list) | 17 | 5 [65985, 65949, 66081, 66088, 66110] |
| NOSCENE | step without any scene mapping | 5 | 0  |
| DATA | target/EObj/ENpc placement missing in local tables | 10 | 0  |
| HO | hand-over required and cap present (needs OF_QUEST_ALLOW_HANDOVER=1) | 7 | 2 [66155, 65808] |
| HO* | hand-over required but absent from caps (hidden) | 8 | 5 [65984, 66225, 66226, 66164, 66177] |
| AIRSHIP | airship chain (cutscene + EObj + order-dp, 3 quests) | 3 | 0  |
| GRANT | needs prerequisites granted by test aid (needsTestGrant) | 16 | 9 [65982, 66210, 66209, 66212, 66214, 66045, 66219, 66220, 66221] |
| FLATSCENE | playable but a step has scenes [] -> OF_SCENES_NEW=1 | 6 | 2 [66046, 66245] |
| CHOICE | choice reward window with no front path found | 11 | 0  |
| CUT | cutscene scenes (capability served, unmeasured live) | 19 | 0  |
| none (playable, no flag) |  | - | 4 [65869, 65870, 66049, 69392] |

Note: tags overlap; the 'primary' column partitions the 50 quests. The first closed capability is not always the first step to fail: a quest listed under QB or EOBJ also has order-dp scenes that Codex-side data must resolve first (see its block in section 4).
