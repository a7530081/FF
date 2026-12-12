# E27 lane x-hw-1: Heavensward main story 3.0-3.56, slice 1 of 4 (positions 1-35)

Engineering data only. Nothing was played in the original client, no game/server/listener was started, no git write was made, nothing in the main tree was written outside this lane folder. Labels: MEASURED (file:line, sheet row, command output), INFERRED, OPEN.

## Result

| item | value |
|---|---|
| slice | 35 quests, positions 1-35 of 138: 67116 前往伊修加爾德 ... 67150 骨頜族蠻神; next slice starts at 67151 危險的賭注 |
| registered (new definition + scene map) | **1**: 67136 尋找勞班 (Lv51, talk-only, 156 -> 145) |
| OPEN (exact blocker in register.json `notRegistered`) | **34** |
| would pass once NPC data exists for their territory (`onlyNpcDataBlocked`) | 67118 (433), 67125 (397, 433), 67132 (401, 419, 433) |
| `git apply --check` (repo root, HEAD c8be4ac6 and again at 73e5d7ef) | passes; 6 new files, nothing modified |
| check.py / test_check.py | 0 problems / 20 cases (19 negative mutations), 0 failures |
| rules probe (`smoke-dotnet`, HEAD src via git archive, scratch build) | 0 warnings, 0 errors; see section 4 |

Top open item: **NPC placement tables are missing for 419 伊修加爾德上層, 433 福爾唐伯爵府, 397 庫爾札斯西部高地 and 401 阿巴拉提亞雲海** (served in data/territories/served-index.json, but no data/original-client/npcs/<t>.json, so the front spawns no NPC and builds no event flow there: work/original-client-run/bridge_front.py:816-821). 33 of the 34 OPEN quests have an actor in one of them.

## 1. Order and slice (MEASURED)

- Source: data/story/msq/chain.json (tools/story/build_msq.py; "ScenarioTree Column6 order key, verified monotone over all PreviousQuest links"), quests with `expansion` 蒼天伊修加爾德: 138 = journal categories 蒼天伊修加爾德主線任務 94 + 龍詩戰爭終章主線任務 25 + 龍詩戰爭尾聲主線任務 19 (counted over data/story/quests/quests/*.json). Same method as work/e26/plan/msq-c.md section 0 (chain order, checked against the PreviousQuest links).
- check.py re-reads every slice row from the TC Quest sheet (Name, ClassJobLevel[0], PreviousQuest[0..2], IssuerStart, TargetEnd, Expansion=1, JournalGenre 3/4/5) and asserts every in-expansion previous quest is earlier in the order.
- Two joins (MEASURED Quest sheet): 67133 蒼天騎士 requires 67125 AND 67132 (the 67119-67125 and 67126-67132 arms both start after 67118); 67159 requires 67156, 67157, 67158 (slice 2). Inside slice 1 the order puts 67119-67125 before 67126-67132 (order key 10040-10100 vs 10110-10170).
- Split (INFERRED convention): sizes 35/35/34/34 (`divmod(138,4)`, first slices take the remainder), the same as x-hw-3 (STATUS.md section 1) and x-hw-4. Slice 1 = positions 1-35.
- Overlaps: no register.json under work/e27/lanes names any id 67116-67150 (Grep `671(1[6-9]|[2-4][0-9]|50)` over `**/register.json`). Codex work/codex/hw-base/quest-status.json station numbers agree (67136 = station 21) and Codex also marks 67136 as the only fully placed quest of these ("等實機"); its proposal hw-300-definitions.json has empty scenes/interactions, so nothing was taken from it.

## 2. Patch `0001-e27-x-hw-1.patch` (6 new files, all under data/original-client/quests/e27-x-hw-1/)

| file | content |
|---|---|
| `67136.json` | playable.json entry shape (key set checked against the installed entries): steps 0 accept 緋桐 (156, Level 5852797), 1 talk 胴割 (145, 5852813), 255 report 寶山 (145, 5852835); `capabilities []`, tier A, `needsTestGrant [67135]`, `prerequisitesInList false`, `order null` (integrator sets it), journal text by sequence ordinal, `e27` notes |
| `scenes/67136.json` | quests/scenes map shape (`original-client-quest-scenes/1`), 11 interactions, scenes 0-11 all assigned |
| `inventory.json` | per-quest inventory of the 35 quests (fields in section 3) + the 17 territories |
| `register.json` | slice facts, served capability set, `quests` (1), `notRegistered` (34, blockerKinds + blockers), `onlyNpcDataBlocked`, `alignedButBlocked`, `territoriesNotServed`, `territoriesServedWithoutNpcData`, `merge` |
| `check.py` | read-only checker: `python -I -B -X utf8 data/original-client/quests/e27-x-hw-1/check.py [repo] [--merged]`, exit 0 = no problem |
| `test_check.py` | real data must pass; 19 in-memory mutations must each be reported |

Switches / inertness: no switch is added; the folder is inert until merged. MEASURED: no `.cs`/`.py` under src/ or work/original-client-run names `e27-x-hw-1` (checked by check.py); QuestCatalog reads playable.json only (ClientQuests.cs:171-176), SceneDocs reads quests/scenes/<id>.json (scene_flow.py:83-87), no recursive reader of data/original-client/quests (Grep). After merge 67136 is still hidden by the front until the character is Lv51 and 67135 is completed (event_flow.py:387 level gate; prerequisites).

Merge steps (register.json `merge`): append 67136.json to playable.json `quests` and set `order`; copy scenes/67136.json to data/original-client/quests/scenes/67136.json (new file; no existing map); run `check.py --merged` (it fails until both are in place, MEASURED: 2 problems before merge).

Lane-folder extras (not in the patch): `build_x_hw_1.py <repo> <stage outside repo>` regenerates every data file read-only; `make_patch.py <stage> <patch>` writes the LF patch; `src/` holds check.py/test_check.py; `smoke-dotnet/` the rules probe.

## 3. Evidence for 67136 尋找勞班 (the one registration)

- Sheet (MEASURED, Quest row 67136): Name 尋找勞班, ClassJobLevel 51, PreviousQuest [67135], IssuerStart 1013018, TargetEnd 1013028, JournalGenre 3, Expansion 1; ENpcResident 1013018 緋桐, 1013020 胴割, 1013028 寶山.
- Placement (MEASURED): npcs/156.json 1013018 instance 5852797 quest-gated [67135, 67136]; npcs/145.json 1013020 instance 5852813 [67136], 1013028 instance 5852835 [67136, 67137]; positions equal the Quest Level rows (check.py, tolerance 0.01). 145 and 156 are served fields with spawn files.
- Capabilities (MEASURED Lua): no PlayCutScene, NpcTrade, FadeOut, YesNoQuestBattle in any of the 12 scenes; no EObj, BNpcBase, area or content-result target in the ToDos; Quest has no cutscene, QB or IC entry. Capability set = {} (all served).
- Scene dispatch (INFERRED, order-exact): the client Lua hook IsAcceptEvent lists the true-returning listeners in this order: SEQ_0 ACTOR0 緋桐, ACTOR1 阿爾菲諾; SEQ_1 ACTOR2 胴割, ACTOR3 阿爾菲諾, ACTOR4 緋桐, ACTOR1, ACTOR0; SEQ_FINISH ACTOR5 寶山, ACTOR6, ACTOR7 (unnamed ENpc), ACTOR8 阿爾菲諾 (data/story/scenes/67136.json hooks). The quest has exactly 12 OnScene handlers: 0 QuestOffer + 1 QuestAccepted, then 10 single scenes. 11 listeners vs 11 units, no skip (the lane-scenes "order-exact" rule; scene_flow.py:94 ranks it 2, the installed gate admits it, playable.json `selection.sceneGate`). Anchors: scene 0/1 offer/accepted (structure), scene 8 QuestReward+QuestCompleted bound to 寶山 at SEQ_FINISH (structure). Speaker cross-check: 13 'target' Talk lines agree with the mapped actor, 0 contradictions; key HIGIRI resolved to 緋桐 because the issuer speaks it in accepted scene 1; scene 3 key DOUWARE has no data join (neutral, 4 lines) - it is the only scene with that key and maps to 胴割. Scenes 9 and 10 are empty handlers for the unnamed ACTOR6/7.
- data/story/msq/scene-map.json leaves step 1 unassigned (complete=false, DOUWARE not joined); this lane's map is the only source for seq 1 scene 3 (INFERRED).
- Journal text: SEQ_00/01/02 by sequence ordinal (0, 1, 255), same rule as work/quest-data/build_quest_steps.py journal_rows (INFERRED).
- `groups ["msq:heavensward"]` is a label only (no consumer found; INFERRED).

## 4. Rules probe (MEASURED engineering output, not client behaviour)

`git archive HEAD src/Reimagined.Runs src/Reimagined.Combat src/Reimagined.Server` into scratch, `smoke-dotnet` built with work/engine_route/dotnet (private --artifacts-path, -m:1): 0 warnings, 0 errors. Input: HEAD playable.json + 67136.json.
```
== 67136 尋找勞班 lv=51 steps=0:accept,1:talk,255:report caps=[] reachable=False
  accept before 67135: prerequisite
  accept lv50: level
  accept lv51: ok
  accepted seq=1
  talk 1013028 寶山 too early: ok=False reason=wrong-npc seq=1
  talk 1013022 阿爾菲諾 non-target: ok=False reason=wrong-npc seq=1
  talk 1013020 胴割: ok=True reason= seq=255
  complete at 1013029 (non-receiver): wrong-npc
  complete at 1013028 寶山: ok
```
`reachable=False` because 67135 is not listed (needsTestGrant). RunService.QuestGrant marks any id completed (RunService.Quests.cs:271-277).

## 5. Per-quest inventory (all 35; data in inventory.json)

Territory marks: `*` = TerritoryType not in data/territories/served-index.json; `†` = served but no data/original-client/npcs/<t>.json. Step kinds from the ToDo targets: talk (ENpcResident), interact-eobj (EObj), kill (BNpcBase / enemy group), zone-arrival (content-result pseudo listener 5020000, counted as scene-zone-move), emote (ToDo text 情感動作). Capabilities INFERRED from those kinds and Lua calls (PlayCutScene/cutscene list -> cutscene, NpcTrade -> hand-over); closed = not in event_flow.py:376 SUPPORTED_CAPABILITIES = ClientQuests.cs:105 FrontServedCapabilities {cutscene, guild-join, hand-over, scene-zone-move}. Blocker kinds: no-npc-data, territory-not-served, actor-not-placed (no Level row or not in the NPC table for this quest), unserved-capability, hand-over-not-authored (item source per step not authored), no-spawn-data, scene-dispatch-open (IsAcceptEvent listener order unreadable or not equal to the scene units). Full blocker texts: register.json `notRegistered`.

| # | id | TC name | Lv | issuer -> receiver | step NPCs | territories | steps (seq:kinds) | capabilities (*closed) | QB / IC / cutscenes | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 67116 | 前往伊修加爾德 | 50 | 阿爾菲諾 -> 奧爾什方 | 奧爾什方 / 大審門衛兵 / 福爾唐家的管家 | 155,395,418,419† | 1:talk 2:talk 3:talk+zone-arrival 4:talk R:talk | cutscene,scene-zone-move | cut 4 | actor-not-placed,no-npc-data,scene-dispatch-open |
| 2 | 67117 | 壯麗的皇都 | 50 | 阿爾菲諾 -> 福爾唐家的管家 | 福爾唐家的管家 / 艾蕾茲 | 418,419†,433† | 1:talk 2:talk 3:talk R:talk | cutscene | cut 1 | no-npc-data,scene-dispatch-open |
| 3 | 67118 | 雲霧繚繞 | 50 | 福爾唐家的管家 -> 阿爾菲諾 | 吉布里隆 / 艾德蒙・德・福爾唐伯爵 | 418,433† | 1:talk 2:talk R:talk | cutscene | cut 1 | no-npc-data |
| 4 | 67119 | 隼巢 | 50 | 阿圖瓦雷爾 -> 雷德沃爾德 | 羅德里克 / 阿圖瓦雷爾 | 397†,418,433† | 1:talk 2:talk+zone-arrival 3:talk R:talk | cutscene,scene-zone-move | cut 1 | actor-not-placed,no-npc-data,scene-dispatch-open |
| 5 | 67120 | 澤梅爾家的木匠 | 50 | 雷德沃爾德 -> 羅思 | 羅思 | 397† | 1:talk 2:interact-eobj+kill R:talk | eobj-interact*,event-enemies* | - | actor-not-placed,no-npc-data,scene-dispatch-open,unserved-capability |
| 6 | 67121 | 征龍將軍的雕像 | 50 | 羅思 -> 蒂耶蒙 | 蒂耶蒙 | 397† | 1:talk 2:kill R:talk | event-enemies*,hand-over | items 黯淡硬毛 | hand-over-not-authored,no-npc-data,scene-dispatch-open,unserved-capability |
| 7 | 67122 | 無法傳達的心意 | 50 | 蒂耶蒙 -> 雷德沃爾德 | 伊索多爾 | 397† | 1:talk R:talk | hand-over | items 暖和的包裹 | hand-over-not-authored,no-npc-data,scene-dispatch-open |
| 8 | 67123 | 搜索巡邏部隊！ | 50 | 雷德沃爾德 -> 巡邏部隊的騎兵 | 阿圖瓦雷爾 | 397† | 1:talk 2:talk 3:talk 4:kill R:talk | event-enemies* | - | no-npc-data,scene-dispatch-open,unserved-capability |
| 9 | 67124 | 尋蹤再會 | 50 | 阿圖瓦雷爾 -> 阿圖瓦雷爾 | - | 397†,479* | 1:interact-eobj 2:zone-arrival R:talk | cutscene,eobj-interact*,quest-battle*,scene-zone-move | QB111@479; cut 1 | no-npc-data,scene-dispatch-open,territory-not-served,unserved-capability |
| 10 | 67125 | 敞開心扉 | 50 | 阿圖瓦雷爾 -> 阿圖瓦雷爾 | 雷德沃爾德 | 397†,433† | 1:talk R:talk | - | - | no-npc-data |
| 11 | 67126 | 雲上的騎兵團 | 50 | 艾馬內蘭 -> 拉妮艾特 | 登艇接待員 / 艾馬內蘭 | 401†,419†,433† | 1:talk 2:talk+zone-arrival 3:talk R:talk | cutscene,scene-zone-move | cut 1 | actor-not-placed,no-npc-data,scene-dispatch-open |
| 12 | 67127 | 問題兒童應對法 | 50 | 拉妮艾特 -> 拉妮艾特 | 艾馬內蘭 / 奧諾魯瓦 | 401† | 1:talk 2:talk R:talk | - | - | no-npc-data,scene-dispatch-open |
| 13 | 67128 | 瓦努族鄰居 | 50 | 拉妮艾特 -> 瑪麗艾勒 | 瑪麗艾勒 | 401† | 1:talk 2:interact-eobj+kill R:talk | eobj-interact*,event-enemies* | - | no-npc-data,no-spawn-data,scene-dispatch-open,unserved-capability |
| 14 | 67129 | 瑪麗艾勒的憂鬱 | 50 | 瑪麗艾勒 -> 瑪麗艾勒 | 艾馬內蘭 / 艾因哈特家的騎兵 | 401† | 1:emote+talk R:talk | emote* | - | no-npc-data,scene-dispatch-open,unserved-capability |
| 15 | 67130 | 泉水之晶 | 50 | 瑪麗艾勒 -> 奧諾魯瓦 | 拉妮艾特 / 艾馬內蘭 | 401† | 1:talk 2:talk 3:talk 4:interact-eobj R:talk | eobj-interact*,hand-over | items 泉水水晶 | hand-over-not-authored,no-npc-data,scene-dispatch-open,unserved-capability |
| 16 | 67131 | 自雲中來 | 50 | 奧諾魯瓦 -> 希德 | 奧諾魯瓦 | 401†,455* | 1:interact-eobj 2:interact-eobj 3:talk 4:zone-arrival R:talk | cutscene,eobj-interact*,quest-battle*,scene-zone-move | QB104@455; cut 1 | no-npc-data,scene-dispatch-open,territory-not-served,unserved-capability |
| 17 | 67132 | 問題兒童表揚法 | 50 | 艾馬內蘭 -> 艾馬內蘭 | 拉妮艾特 / 奧爾什方 | 401†,419†,433† | 1:talk 2:talk R:talk | - | - | no-npc-data |
| 18 | 67133 | 蒼天騎士 | 50 | 福爾唐家的總管 -> 奧爾什方 | 艾德蒙・德・福爾唐伯爵 / 艾默里克 / 奧爾什方 | 418,419†,433†,456* | 1:talk 2:talk 3:talk R:talk | cutscene,quest-battle* | QB105@456; cut 2 | no-npc-data,scene-dispatch-open,territory-not-served,unserved-capability |
| 19 | 67134 | 教皇托爾丹七世 | 50 | 奧爾什方 -> 阿爾菲諾 | 艾德蒙・德・福爾唐伯爵 / 教皇廳的祭司 | 419†,433† | 1:talk 2:talk R:talk | cutscene | cut 2 | no-npc-data,scene-dispatch-open |
| 20 | 67135 | 烏爾達哈的現狀 | 51 | 阿爾菲諾 -> 緋桐 | 贊特海爾 | 156,198,433† | 1:talk+zone-arrival R:talk | cutscene,scene-zone-move | - | actor-not-placed,no-npc-data,scene-dispatch-open |
| 21 | 67136 | 尋找勞班 | 51 | 緋桐 -> 寶山 | 胴割 | 145,156 | 1:talk R:talk | - | - | none (registered) |
| 22 | 67137 | 永恆的光輝 | 51 | 寶山 -> 阿爾菲諾 | 寶山 / 胴割 / 阿爾菲諾 | 145,212,460* | 1:talk 2:zone-arrival 3:talk 4:talk 5:zone-arrival R:talk | cutscene,quest-battle*,scene-zone-move | QB106@460; cut 4 | scene-dispatch-open,territory-not-served,unserved-capability |
| 23 | 67138 | 冒險者的決意 | 51 | 阿爾菲諾 -> 阿爾菲諾 | 塔塔露 | 212,419†,433† | 1:talk 2:zone-arrival R:talk | scene-zone-move | - | no-npc-data,scene-dispatch-open |
| 24 | 67139 | 阿爾菲諾的計策 | 51 | 阿爾菲諾 -> 阿爾菲諾 | 阿爾菲諾 / 神殿騎士團的衛兵 | 418,419†,433† | 1:talk 2:talk R:talk | cutscene | cut 3 | no-npc-data,scene-dispatch-open |
| 25 | 67140 | 搜尋伊塞勒 | 51 | 阿爾菲諾 -> 調查隊的騎兵隊長 | 艾斯蒂尼安 / 雷德沃爾德 / 調查隊的騎兵隊長 | 397†,418,433† | 1:zone-arrival 2:talk 3:talk 4:talk 5:kill R:talk | event-enemies*,scene-zone-move | - | no-npc-data,scene-dispatch-open,unserved-capability |
| 26 | 67141 | 異端者的信 | 51 | 調查隊的騎兵隊長 -> 調查隊的騎兵隊長 | - | 397† | 1:interact-eobj R:talk | eobj-interact*,hand-over | items 異端者的信 | hand-over-not-authored,no-npc-data,scene-dispatch-open,unserved-capability |
| 27 | 67142 | 無盡輪迴劇場的激鬥 | 51 | 阿爾菲諾 -> 讓泰洛 | 特里斯特尚貝爾 / 艾斯蒂尼安 | 397†,457* | 1:talk 2:talk R:talk | quest-battle* | QB108@457 | no-npc-data,territory-not-served,unserved-capability |
| 28 | 67143 | 聖菲內雅連隊 | 51 | 阿爾菲諾 -> 皮艾里凱 | 呂西艾 / 粗魯的槍兵 / 粗魯的弓兵 | 397† | 1:talk R:talk | - | - | no-npc-data,scene-dispatch-open |
| 29 | 67144 | 千年的背叛 | 51 | 艾斯蒂尼安 -> 艾斯蒂尼安 | - | 397† | 1:kill R:talk | cutscene,event-enemies*,hand-over | cut 5; items 犛牛毛皮 | hand-over-not-authored,no-npc-data,scene-dispatch-open,unserved-capability |
| 30 | 67145 | 融冰之旅 | 52 | 伊塞勒 -> 馬塞尚 | 伊塞勒 | 397†,398* | 1:zone-arrival 2:talk R:talk | cutscene,scene-zone-move | cut 1 | no-npc-data,scene-dispatch-open,territory-not-served |
| 31 | 67146 | 骨頜族來襲 | 52 | 馬塞尚 -> 指定地點 | 伊塞勒 | 398* | 1:talk 2:kill 3:kill R:interact-eobj | eobj-interact*,event-enemies* | - | no-npc-data,scene-dispatch-open,territory-not-served,unserved-capability |
| 32 | 67147 | 臥龍之塔 | 52 | 伊塞勒 -> 伊塞勒 | 伊塞勒 | 398* | 1:talk 2:kill 3:kill R:talk | cutscene,event-enemies* | cut 1 | no-npc-data,scene-dispatch-open,territory-not-served,unserved-capability |
| 33 | 67148 | 準備見面禮 | 52 | 伊塞勒 -> 阿爾菲諾 | 馬塞尚 | 398* | 1:talk 2:kill R:talk | event-enemies*,hand-over | items 南加幼獸的肉 | hand-over-not-authored,no-npc-data,scene-dispatch-open,territory-not-served,unserved-capability |
| 34 | 67149 | 離群一族 | 52 | 阿爾菲諾 -> 講故事 | 跑得快 | 398* | 1:talk R:talk | - | - | no-npc-data,territory-not-served |
| 35 | 67150 | 骨頜族蠻神 | 53 | 伊塞勒 -> 阿爾菲諾 | 講故事 / 跑得快 / 西布勒魯瓦 / 啥都吃 | 398* | 1:talk 2:talk 3:kill 4:talk R:talk | event-enemies*,hand-over | items 南加幼獸的肉 | hand-over-not-authored,no-npc-data,scene-dispatch-open,territory-not-served,unserved-capability |

Counts (MEASURED from inventory.json): no-npc-data 33, scene-dispatch-open 29, unserved-capability 18 (event-enemies 10, eobj-interact 7, quest-battle 5, emote 1), territory-not-served 11, hand-over-not-authored 7, actor-not-placed 5, no-spawn-data 1. Order-exact alignment found for 6 quests (67118, 67125, 67132, 67136, 67142, 67149); the other 29 stay OPEN (not order-exact or the hook is not in the simple form).

Duties / trials / solo instances in the slice: quest battles QB111 (67124, t479), QB104 (67131, t455), QB105 (67133, t456), QB106 (67137, t460), QB108 (67142, t457); no InstanceContent / CFC duty in slice 1. None has a QB data file or BNpcName binding in this lane (not authored; OPEN).

## 6. Territories used by the slice (TerritoryType rows, listed once)

Names from the TC TerritoryType (Name) and PlaceName sheets (check.py re-reads both).

| TerritoryType | bg | PlaceName | IntendedUse | served-index | npcs/ file | spawns/ file | slice quests |
|---|---|---|---|---|---|---|---|
| 145 | w1f3 | 東薩納蘭 | 1 | field | yes | yes | 67136,67137 |
| 155 | r1f1 | 庫爾札斯中央高地 | 1 | field | yes | yes | 67116 |
| 156 | l1f1 | 摩杜納 | 1 | field | yes | yes | 67135,67136 |
| 198 | s1e4 | 提督室 | 15 | indoor | yes | no | 67135 |
| 212 | w1e6 | 砂之家 | 15 | indoor | yes | no | 67137,67138 |
| 395 | r1e2 | 接待室 | 15 | indoor | yes | no | 67116 |
| 397 | r2f1 | 庫爾札斯西部高地 | 1 | field | NO | no | 67119,67120,67121,67122,67123,67124,67125,67140,67141,67142,67143,67144,67145 |
| 398 | d2f1 | 德拉瓦尼亞山麓地 | 1 | NO | NO | no | 67145,67146,67147,67148,67149,67150 |
| 401 | a2f1 | 阿巴拉提亞雲海 | 1 | field | NO | no | 67126,67127,67128,67129,67130,67131,67132 |
| 418 | r2t1 | 伊修加爾德下層 | 0 | town | yes | no | 67116,67117,67118,67119,67133,67139,67140 |
| 419 | r2t2 | 伊修加爾德上層 | 0 | town | NO | no | 67116,67117,67126,67132,67133,67134,67138,67139 |
| 433 | r2e4 | 福爾唐伯爵府 | 15 | indoor | NO | no | 67117,67118,67119,67125,67126,67132,67133,67134,67135,67138,67139,67140 |
| 455 | e0105 | 阿巴拉提亞雲海 | 9 | NO | NO | no | 67131 |
| 456 | e0106 | 決鬥裁判場 | 9 | NO | NO | no | 67133 |
| 457 | e0107 | 無盡輪迴劇場 | 9 | NO | NO | no | 67142 |
| 460 | e0110 | 日影地修練所 | 9 | NO | NO | no | 67137 |
| 479 | e0126 | 庫爾札斯西部高地 | 9 | NO | NO | no | 67124 |

Not served (served-index has no `served`): 398 d2f1 德拉瓦尼亞山麓地, 455 e0105, 456 e0106, 457 e0107, 460 e0110, 479 e0126 (the five e01xx rows are the quest-battle instances, IntendedUse 9). Served but without NPC data: 397 r2f1, 401 a2f1, 419 r2t2, 433 r2e4 (also no spawn files for 397/401).

## 7. What was run

- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/x-hw-1/build_x_hw_1.py D:/Download/remake <scratch>/stage` (asserts the 138-quest topological order, the front/rules capability sets agree, and that exactly 67136 passes).
- `make_patch.py <scratch>/stage work/e27/lanes/x-hw-1/0001-e27-x-hw-1.patch`; `git apply --check -v` from the repo root at HEAD c8be4ac6: OK; the patch applied into an empty scratch git dir equals the stage (modulo CR); the patch file has LF only.
- check.py (0 problems), test_check.py (0 failures), `check.py --merged` before merge (2 expected problems) - all from the scratch-applied copy with repo root D:/Download/remake.
- smoke-dotnet probe (section 4). Read-only sheet reads via tools/story/_msq_schema.py with the existing schemas (state/test-work/story-schemas, tools/engine_route/town_schemas; read in place).
- Not run: the game, any server, work/e14/run-suites.sh, any repo test suite.

## 8. OPEN and the shortest live measurements

1. 67136 in the client (after merge; `--test-career-level 51`, `OF_QUEST_TEST_AID=1`, `questgrant 67135`, optional `OF_SCENES_NEW=1`): talk to 緋桐 in 摩杜納 (Level 5852797) -> scenes 0/1 offer/accept; talk to 胴割 at 東薩納蘭 跨天橋 (5852813) -> does the client play scene 3 (DOUWARE lines, walk-out and fade of 阿爾菲諾/緋桐) and the journal move to seq 255; talk to 寶山 (5852835) -> scene 8 reward. Also: do the present-only listeners (阿爾菲諾 1013021/1013022/1013029, 緋桐 1013023) need spawning for the scenes (they are quest-layer actors, not in the NPC tables as targets).
2. NPC placement tables for 419/433/397/401 (data task for the world-data lane: work/lane-world-data/tools/build_npcs_world.py writes npcs/<t>.json); after that 67118, 67125, 67132 are the next candidates (aligned, no closed capability).
3. Scene dispatch for 29 quests (IsAcceptEvent listener count != scene units, or hook form not parsed); quest battles QB104/105/106/108/111 and territories 398/455-460/479.
4. 67116 step 2/3 target 大審門衛兵 1012309 has no Level row; zone-arrival steps (content-result 5020000) in 67116, 67119, 67124, 67126, 67131, 67135, 67137, 67138, 67140, 67145 need the warp/arrival route to be measured.
