# E27 lane x-dt-2: Dawntrail (金曦 7.0-7.3) main story, slice 2 of 3 (positions 43-84, quests 70438 .. 70479)

ENGINEERING DATA AND CHECKS ONLY. Nothing here was played in the original client or run against a server; no row is a client result. Patch checked against HEAD 31931bf2 plus the dirty working tree.

## 1. Result

| item | count |
|---|---|
| quests in the slice | 42 (125 MSQ quests, sizes 42/42/41; slice 1 ends with 70437 at position 42, slice 3 starts after 70479) |
| resolved = registered in `register.json` `quests[]` | **0** |
| definition drafts (served capabilities only: no closed capability, no QB, no duty) | 11: 70440, 70441, 70446, 70447, 70453, 70454, 70464, 70468, 70471, 70473, 70477 (all OPEN: territory not served, scene dispatch not measured) |
| open | 42 (every quest has the territory blocker, section 4) |
| closed capabilities of the other 31 | eobj-interact 31 (10 are arrival/area-only targets: 70443, 70448, 70458, 70459, 70460, 70463, 70469, 70470, 70476, 70479), event-enemies 5, quest-battle 3 (70438 QB 5070, 70444 QB 5069, 70478 QB 5075), instance-duty 2 (70445, 70462), emote 1 |

Why zero: every quest of the slice happens in territories (1185, 1189, 1190, 1191, ...) that have no `data/original-client/npcs/<id>.json` and are not served per `data/territories/served-index.json`. The 11 drafts only need served capabilities, yet stay `registered:false, enabled:false`.

## 2. Method (MEASURED unless marked)

- Order: Quest sheet (named_tables exd, layout `tools/story/tc-layout.json`, header sha256 checked) rows with `Expansion = 5` and `JournalGenre` 13 or 14 (journal names in inventory.json) that have a ScenarioTree row, sorted by (ScenarioTree.Column6, row id): 125 quests. Asserted by builder and checker: no quest precedes one of its own PreviousQuest rows; the set equals the projection's `inMsq` set for expansion 5 (`data/story/quests/quests/*.json`). Only external prerequisite: 70289. Split `divmod(125, 3)` = 42, 42, 41 (same rule as x-hw-3 / x-sb-2); boundary quests 70437 / 70438 and 70479 / next recorded in register `previousSliceLast`.
- Names, levels, previous chains, issuer/receiver/step-target ENpc names asserted against Quest and ENpcResident sheets (builder asserts, checker re-derives). Names TC verbatim.
- Clue only: `work/codex/dt-base/routes/main.json` (125 ids, order equal: `orderCheck.equalsCodexMainJson` true); `work/codex/dt-base/quest-status.json` abilities kept as `clueCodex` (Codex status OPEN for all 42), never used as a value. `work/e27/lanes/xrev-黃金-*` reviews are about Codex patches, not used for values. No overlap with any other lane's register (grep of ids 70438-70479 over work/e27/lanes/*/register.json and data/original-client/quests: none).
- Capability derivation: repo rule (work/e25d/tools/build_playable_e25d.py): interact-eobj / wait / investigate / PopRange arrival = `eobj-interact`; BNpcBase listeners = `event-enemies`; `trade` scene steps = `hand-over`; cutscenes = `cutscene`. Served set (ClientQuests.cs FrontServedCapabilities, asserted): guild-join, scene-zone-move, hand-over (needs OF_QUEST_ALLOW_HANDOVER=1 and M2 carrier), cutscene (OF_SCENES_NEW=1). `talk` needs none.
- Scene dispatch from `data/story/msq/scene-map.json`: 27 quests complete=false; others 10 inferred-order, 4 speaker-join, 1 structure. None played.

## 3. Switches and what the patch does

One patch `x-dt-2-e27-definitions.patch`, new files only under `data/original-client/quests/e27-x-dt-2/`: `register.json` (inert: registered/enabled/live false), `inventory.json` (all 42), 11 draft files `<id>.json` (schema `e27-x-dt-2-definition-draft/1`, not the definitions-e25d schema: no scene map because dispatch is undetermined), `inventory.md`, `territories.md`, `build_xdt2.py` (regenerates read-only: `python -I -B -X utf8 build_xdt2.py <repo root> <out dir>`), `check_xdt2.py`. Copies of inventory.md / territories.md / builder / checker also sit in the lane folder.

Switches: none; nothing reads `e27-x-dt-2/`, inert until an integrator registers something. No HOOKS needed.

Checker: `python -I -B -X utf8 data/original-client/quests/e27-x-dt-2/check_xdt2.py --selftest` (after apply; env XDT2_ROOT / XDT2_DIR). Re-derives slice from sheets, checks names/levels/previous/NPC names, inertness, unserved-territory claim = missing npcs file, drafts have no closed capability, nothing already in playable.json, 8 planted mistakes caught. Ran: 0 failures, 8 selftests caught (staged tree and after apply into an empty git dir).

## 4. Territories not served (list once for the slice; TerritoryType rows)

None has an NPC data file. bg = TerritoryType.Column0, name = PlaceName of Column5.

| TerritoryType | bg | place name (TerritoryType Column5 -> PlaceName) | NPC data | authority serves | used by |
|---|---|---|---|---|---|
| 1170 | y6e1 | 金凰大堂 | NO | None | 70455,70456,70457,70458 |
| 1171 | x6e1 | 地中天道秘密基地 | NO | None | 70466,70467,70468,70469 |
| 1185 | y6t1 | 圖萊尤拉 | NO | None | 70445,70446,70447,70448,70456,70457,70458,70459 |
| 1186 | x6t1 | 九號解決方案 | NO | None | 70469,70470,70471,70472,70473,70478,70479 |
| 1189 | y6f3 | 亞克特爾樹海 | NO | None | 70438,70439,70440,70441,70442,70443,70444,70445 |
| 1190 | x6f1 | 夏勞尼荒野 | NO | None | 70448,70449,70450,70451,70452,70453,70454,70455,70459,70460,70461,70462 |
| 1191 | x6f2 | 遺產之地 | NO | None | 70462,70463,70464,70465,70466,70467,70468,70469,70474,70475,70476,70477,70478 |
| 1194 | y6d3 | 深空天坑 | NO | None | 70445 |
| 1198 | x6d1 | 先鋒營 | NO | None | 70462 |
| 1207 | x6e2 | 後室 | NO | None | 70473,70474,70479 |
| 1211 | ec051 | 亞克特爾樹海 | NO | None | 70438 |
| 1212 | ec052 | 亞克特爾樹海 | NO | None | 70444 |
| 1213 | ec053 | 九號解決方案 | NO | None | 70478 |
| 1219 | x6d1_event | 先鋒營 | NO | None | 70462 |

Instance/duty content: IC 96 神聖禁地深空天坑 (CFC 829, t1194, Lv95 迷宮挑戰, quest 70445); IC 97 前哨基地先鋒營 (CFC 831, t1198, Lv97 迷宮挑戰, quest 70462; t1219 x6d1_event is its event territory). Quest battles 5069 (70444), 5070 (70438), 5075 (70478): NO QuestBattle sheet row with that id (projection note), territory unknown: OPEN. Territories 1211/1212/1213 (ec051-053) are the event/battle territories of these three. Kill targets shown as `(BNpcBase)` have no BNpcName binding yet; check_enemy_names.py not run (no definitions).

## 5. Per-quest inventory

Columns: position in the 125 order; id; TC name; level; previous; issuer -> receiver and step targets (`(EObj)` interactable, `(BNpcBase)` kill target without BNpcName binding); territories (* = no NPC data); steps `seq:kinds` (`area` = arrival at PopRange target, 255 = report); capabilities (closed); duties/QB; scene-map basis; blocker kinds.

| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 43 | 70438 | 為守護笑容而戰 | 94 | 70437 | 洪姆・魯可 -> 烏克・拉瑪特; 烏克・拉瑪特 / 烏克・拉瑪特 | 1189*,1211* | 1:talk 2:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5070 | complete/speaker-join | territory-not-served,unserved-capability |
| 44 | 70439 | 穿越冥境隧路 | 94 | 70438 | 烏克・拉瑪特 -> 艾倫維爾; 艾倫維爾 / 可露兒 / 阿爾菲諾 / 艾倫維爾 / 散發光芒的岩石(EObj) / 艾倫維爾 | 1189* | 1:talk 2:talk 3:talk 4:talk 5:interact-eobj 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 45 | 70440 | 樹海之民——輝鱗族 | 94 | 70439 | 烏克・拉瑪特 -> 霍比格族女性; 粗魯的布涅瓦族 / 冷淡的朵普羅族 / 烏克・拉瑪特 / 烏克・拉瑪特 / 阿爾菲諾 / 霍比格族女性 | 1189* | 1:talk 2:talk 3:talk 4:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 46 | 70441 | 雙血教 | 94 | 70440 | 米拉加 -> 烏克・拉瑪特; 烏克・拉瑪特 / 阿莉塞 / 烏克・拉瑪特 / 烏克・拉瑪特 / 烏克・拉瑪特 | 1189* | 1:talk 2:talk 3:talk 4:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 47 | 70442 | 託付的情誼 | 94 | 70441 | 阿爾菲諾 -> 烏克・拉瑪特; 粗魯的布涅瓦族 / 霍比格族商人 / 烏克・拉瑪特 / 蜜園的布涅瓦族 / 指定地點(EObj) / 烏克・拉瑪特 | 1189* | 1:talk 2:talk 3:talk 4:interact-eobj 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 48 | 70443 | 收集星星的碎片 | 95 | 70442 | 烏克・拉瑪特 -> 烏克・拉瑪特; 蜜園的布涅瓦族 / 霍比格族商人 / 困惑的布涅瓦族 / 粗魯的布涅瓦族 / 烏克・拉瑪特 / 烏克・拉瑪特 / 柯納 / 烏克・拉瑪特 | 1189* | 1:talk 2:talk 3:talk 4:area 5:talk 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 49 | 70444 | 友之試煉 | 95 | 70443 | 烏克・拉瑪特 -> 烏克・拉瑪特; 指定地點(EObj) / 艾倫維爾 / 烏克・拉瑪特 / 烏克・拉瑪特 | 1189*,1212* | 1:interact-eobj 2:talk 3:talk 4:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5069 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 50 | 70445 | 通往黃金鄉的道路 | 95 | 70444 | 柯坦拉姆 -> 阿爾菲諾; 烏克・拉瑪特 / 艾倫維爾 / 指定地點(EObj) / 剽悍的飛獸 / 剽悍的飛獸 / 剽悍的飛獸 / 阿爾菲諾 | 1185*,1189*,1194* | 1:talk 2:talk 3:interact-eobj 4:talk 5:area+talk 6:area+standby+talk 255:standby+talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 96 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 51 | 70446 | 新的黎明 | 95 | 70445 | 佩謝夸 -> 可露兒; 可露兒 | 1185* | 255:talk | cutscene (none) | - | complete/structure | territory-not-served |
| 52 | 70447 | 前路皆光明 | 95 | 70446 | 可露兒 -> 艾倫維爾; 烏克・拉瑪特 / 烏克・耶伏 / 烏克・拉瑪特 / 豐讓丹 / 烏克・拉瑪特 / 洪姆・魯可 / 烏克・拉瑪特 / 可露兒 / 烏克・拉瑪特 / 艾倫維爾 | 1185* | 1:talk 2:talk 3:talk 4:talk 5:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 53 | 70448 | 一路向北 | 95 | 70447 | 艾倫維爾 -> 艾倫維爾; 勇連隊的守門人 / 艾倫維爾 / 艾倫維爾 / 艾倫維爾 | 1185*,1190* | 1:talk 2:area 3:talk 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 54 | 70449 | 於犎牛背上顛簸 | 95 | 70448 | 艾倫維爾 -> 伊亞台; 親切的犎牛馴養人 / 親切的犎牛馴養人 / 艾倫維爾 / (BNpcBase) / (BNpcBase) / 伊亞台 | 1190* | 1:talk 2:talk 3:area 4:talk 5:kill 6:area 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 55 | 70450 | 奪回手鐲！ | 95 | 70449 | 艾倫維爾 -> 艾倫維爾; 艾倫維爾 / 指定地點(EObj) / 指定地點(EObj) / 指定地點(EObj) / 艾倫維爾 / 艾倫維爾 / 艾倫維爾 / 艾倫維爾 | 1190* | 1:talk 2:interact-eobj 3:talk 4:talk 5:area 6:talk 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 56 | 70451 | 舞翼飛龍大作戰 | 95 | 70450 | 艾倫維爾 -> 澤寇瓦; 指定地點(EObj) / 艾倫維爾 / 澤寇瓦 | 1190* | 1:interact-eobj 2:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 57 | 70452 | 荒野上的老規矩 | 95 | 70451 | 艾倫維爾 -> 艾倫維爾; 維胡特 / 維胡特 / 指定地點(EObj) / 維胡特 / 指定地點(EObj) / 維胡特 / 指定地點(EObj) / 維胡特 / 維胡特 / 艾倫維爾 | 1190* | 1:talk 2:talk 3:interact-eobj+talk 4:interact-eobj+talk 5:interact-eobj+talk 6:area+talk 255:talk | cutscene,emote,eobj-interact (emote,eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 58 | 70453 | 薩卡圖拉爾鐵路公司 | 95 | 70452 | 艾倫維爾 -> 艾倫維爾; 納米卡 / 艾倫維爾 / 艾倫維爾 | 1190* | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 59 | 70454 | 尊崇自然的崇靈之民 | 96 | 70453 | 艾倫維爾 -> 瓦里卡; 艾倫維爾 / 瓦里卡 / 花特 / 瓦里卡 | 1190* | 1:talk 2:talk 3:talk 255:talk | - (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 60 | 70455 | 大地轟鳴之日 | 96 | 70454 | 艾倫維爾 -> 烏克・拉瑪特; 用於枕木的木材(EObj) / 指定地點(EObj) / 用於枕木的木材(EObj) / 艾倫維爾 / 烏克・拉瑪特 | 1170*,1190* | 1:interact-eobj 2:interact-eobj 3:talk 4:area 255:standby+talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 61 | 70456 | 拭去血淚 | 96 | 70455 | 烏克・拉瑪特 -> 阿莉塞; 烏克・拉瑪特 / 烏克・拉瑪特 / 調查石塔周圍(EObj) / 調查道路(EObj) / 調查港口周圍(EObj) / 調查燒焦的地面(EObj) / 阿莉塞 / 烏克・拉瑪特 / 阿莉塞 | 1170*,1185* | 1:standby+talk 2:area 3:talk 4:interact-eobj 5:talk 6:area 7:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 62 | 70457 | 與夥伴們 | 96 | 70456 | 阿莉塞 -> 烏克・拉瑪特; 躺著的士兵(EObj) / 阿莉塞 / 烏克・拉瑪特 | 1170*,1185* | 1:interact-eobj 2:talk 3:area 255:standby+talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 63 | 70458 | 心連心 | 96 | 70457 | 烏克・拉瑪特 -> 古・拉哈・提亞; 烏克・拉瑪特 / 古・拉哈・提亞 | 1170*,1185* | 1:area 2:area 3:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 64 | 70459 | 覆蓋荒野的黑影 | 96 | 70458 | 阿爾菲諾 -> 烏克・拉瑪特; 烏克・拉瑪特 / 切瑪卡 / 烏克・拉瑪特 / 機器兵 / 伊亞台 / 鐵路公司的辦事員 / 烏克・拉瑪特 / 雅・修朵拉 / 烏克・拉瑪特 | 1185*,1190* | 1:talk 2:area 3:talk 4:talk 5:talk 6:talk 7:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 65 | 70460 | 開拓前路 | 96 | 70459 | 古・拉哈・提亞 -> 伊亞台; 瓦里卡 / 烏克・拉瑪特 / 伊亞台 | 1190* | 1:talk 2:talk 3:area 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 66 | 70461 | 因為我喜歡圖萊尤拉 | 96 | 70460 | 伊亞台 -> 瓦里卡; 伊亞台 / 指定地點(EObj) / 指定地點(EObj) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 伊亞台 / 烏克・拉瑪特 / 瓦里卡 | 1190* | 1:talk 2:interact-eobj 3:interact-eobj+kill 4:talk 5:talk 255:talk | cutscene,eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 67 | 70462 | 黃金晨輝 | 97 | 70461 | 瓦里卡 -> 烏克・拉瑪特; 指定地點(EObj) / 烏克・拉瑪特 | 1190*,1191*,1198*,1219* | 1:interact-eobj 2:area 3:area 4:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 97 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 68 | 70463 | 雷雲之下的大地 | 97 | 70462 | 艾倫維爾 -> 阿莉塞; 阿莉塞 / 烏克・拉瑪特 / 烏克・拉瑪特 / 古・拉哈・提亞 / 古・拉哈・提亞 / 艾倫維爾 / 阿莉塞 | 1191* | 1:talk 2:talk 3:area 4:talk 5:talk 6:talk 7:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 69 | 70464 | 理王斯菲茵 | 97 | 70463 | 阿莉塞 -> 斯菲茵; 斯菲茵 / 斯菲茵 / 斯菲茵 | 1191* | 1:talk 2:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 70 | 70465 | 穹頂裡的一天 | 97 | 70464 | 斯菲茵 -> 斯菲茵; 瑪胡薩 / 艾利亞斯 / 奇佩灰 / 希涅酷 / 斯菲茵 / 指定地點(EObj) / (BNpcBase) / 指定地點(EObj) / (BNpcBase) / 斯菲茵 | 1191* | 1:talk 2:talk 3:talk 4:interact-eobj+kill 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 71 | 70466 | 雲端 | 97 | 70465 | 斯菲茵 -> 艾倫維爾; 烏克・拉瑪特 / 烏克・拉瑪特 / 正在工作的居民 / 繁忙的居民 / 參與了護理的居民 / 指定地點(EObj) / 指定地點(EObj) / 艾倫維爾 / 艾倫維爾 / 艾倫維爾 | 1171*,1191* | 1:talk 2:talk 3:talk 4:interact-eobj 5:interact-eobj 6:talk 7:talk 8:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 72 | 70467 | 調節靈魂之人 | 97 | 70466 | 艾倫維爾 -> 烏克・拉瑪特; 卡赫奇瓦 / 斯特利卡 / 指定地點(EObj) / (BNpcBase) / (BNpcBase) / 指定地點(EObj) / 烏克・拉瑪特 | 1171*,1191* | 1:talk 2:talk 3:interact-eobj+kill 4:interact-eobj 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 73 | 70468 | 攜手之路 | 97 | 70467 | 卡赫奇瓦 -> 吉奧德; 烏克・拉瑪特 / 卡赫奇瓦 / 吉奧德 | 1171*,1191* | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 74 | 70469 | 九號解決方案 | 97 | 70468 | 烏克・拉瑪特 -> 烏克・拉瑪特; 卡赫奇瓦 / 烏克・拉瑪特 / 烏克・拉瑪特 / 烏克・拉瑪特 | 1171*,1186*,1191* | 1:talk 2:area 3:talk 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 75 | 70470 | 導遊理王 | 97 | 70469 | 斯菲茵 -> 斯菲茵; 斯菲茵 / 烏克・拉瑪特 / 斯菲茵 / 斯菲茵 / 烏克・拉瑪特 / 斯菲茵 / 烏克・拉瑪特 / 斯菲茵 / 烏克・拉瑪特 / 斯菲茵 | 1186* | 1:talk 2:talk 3:talk 4:area+talk 5:area+talk 6:area+talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 76 | 70471 | 必須守護的家人 | 98 | 70470 | 斯菲茵 -> 烏克・拉瑪特; 斯菲茵 / 斯菲茵 / 烏克・拉瑪特 / 烏克・拉瑪特 | 1186* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 77 | 70472 | 藍色鱗片的霍比格族 | 98 | 70471 | 烏克・拉瑪特 -> 烏克・拉瑪特; 烏克・拉瑪特 / 指定地點(EObj) / 藍色鱗片的霍比格族孩子 / 藍色鱗片的霍比格族孩子 / 藍色鱗片的霍比格族孩子 / 烏克・拉瑪特 / 烏克・拉瑪特 | 1186* | 1:talk 2:interact-eobj 3:talk 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 78 | 70473 | 嗷嗷有勁能量特飲 | 98 | 70472 | 塔索斯 -> 烏克・拉瑪特; 蓋諾爾特 / 菲洛蒙 / 菲洛蒙 / 菲洛蒙 / 蓋諾爾特 / 烏克・拉瑪特 | 1186*,1207* | 1:talk 2:talk 3:talk 4:talk 5:talk 255:talk | cutscene,hand-over (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 79 | 70474 | 尋找年幼的你 | 98 | 70473 | 烏克・拉瑪特 -> 烏克・拉瑪特; 烏克・拉瑪特 / 指定地點(EObj) / 烏克・拉瑪特 / 烏克・拉瑪特 | 1191*,1207* | 1:talk 2:interact-eobj 3:talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 80 | 70475 | 水下的街巷 | 98 | 70474 | 烏克・拉瑪特 -> 歐提斯; 烏克・拉瑪特 / 指定地點(EObj) / 指定地點(EObj) / 指定地點(EObj) / 歐提斯 / 指定地點(EObj) / (BNpcBase) / 歐提斯 | 1191* | 1:talk 2:interact-eobj 3:area+interact-eobj+standby 4:talk 5:interact-eobj+kill 255:talk | cutscene,eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 81 | 70476 | 知曉舊事的騎士 | 98 | 70475 | 歐提斯 -> 烏克・拉瑪特; 古魯加 / 歐提斯 / 烏克・拉瑪特 | 1191* | 1:area 2:talk 3:talk 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 82 | 70477 | 不同的路 | 98 | 70476 | 歐提斯 -> 烏克・拉瑪特; 烏克・拉瑪特 / 塔普 / 歐提斯 / 烏克・拉瑪特 | 1191* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 83 | 70478 | 守護者還是毀滅者 | 98 | 70477 | 烏克・拉瑪特 -> 烏克・拉瑪特; 烏克・拉瑪特 / 烏克・拉瑪特 / 烏克・拉瑪特 | 1186*,1191*,1213* | 1:talk 2:talk 3:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5075 | complete/speaker-join | territory-not-served,unserved-capability |
| 84 | 70479 | 以手撫痛 | 99 | 70478 | 烏克・拉瑪特 -> 卡赫奇瓦; 烏克・拉瑪特 / 古魯加 / 烏克・拉瑪特 / 卡赫奇瓦 | 1186*,1207* | 1:area 2:talk 3:talk 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |

## 6. Evidence labels

- MEASURED: ids, names, levels, previous chains, order keys, issuer/receiver/step ENpc names, territory rows, duty/QB links (sheets and sheet-derived projection; asserted by `check_xdt2.py`). Territory-not-served = absence of `data/original-client/npcs/<id>.json` and of any served-index row.
- INFERRED: capability tags, scene dispatch (scene-map basis), that arrival steps only need an arrival rule, that the 11 drafts become registrable once territory is served and dispatch measured.
- OPEN: all client behaviour; whether the client enters Dawntrail zones through the local server; EXP/level ramp 94 -> 99 (Lv99 start unverified); hand-over answer carrier (M2); cutscene flags; QB 5069/5070/5075 definitions; BNpcName bindings of kill targets.

## 7. Shortest live measurement

1. Produce `data/original-client/npcs/1189.json` (亞克特爾樹海) with the existing npcs tool and serve it; place a Lv94 character with 70437 done in 1189. Pass: the client shows the zone and 洪姆・魯可 (issuer of 70438) without the front refusing.
2. Then 70441 (basis speaker-join, talk + cutscene only) and 70464 (speaker-join, t1191): grant predecessor, talk through, record the scenes the client asks for and whether the report completes. 70446 and 70468 need t1185 / t1191+1171.
3. One arrival measurement (walk into a PopRange target, e.g. 70448 step 2) covers the 10 area-only quests.
