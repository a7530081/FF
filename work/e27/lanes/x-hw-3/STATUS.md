# E27 lane x-hw-3: Heavensward main story 3.0-3.56, slice 3 of 4 (positions 71-104)

Engineering data only. Nothing was played in the original client. No game, server or listener was started, nothing was built, and no git write was made. Labels: MEASURED (file or sheet row, command output), INFERRED, OPEN.

## Result in four lines

- Slice 3 = **34 quests, 67182 白鯨的傳說 (position 71) to 67768 星海的呼喚 (position 104)** of the 138-quest Heavensward main story. 24 are 蒼天伊修加爾德 (genre 3), 10 are 龍詩戰爭終章 (genre 4).
- **0 quests registered, 34 OPEN**, each with an exact blocker in `register.json` `notRegistered`, which the checker re-derives from the data.
  - 31 wait for NPC data of a territory that is not installed (18 TerritoryType rows, table in section 4).
  - 20 need a closed capability (eobj-interact, event-enemies, quest-battle, instance-duty or emote).
  - 26 have a scene dispatch that `data/story/msq/scene-map.json` does not determine (19 `complete=false`, 7 `inferred-order` only).
  - The kinds overlap, and the numbers above are quest counts.
- **3 quests need only served capabilities and served territories**: 67187 追尋乙太, 67188 迷失在地脈, 67189 雅・修朵拉 (cutscene; 67189 also hand-over). Their only blocker is scene dispatch (`complete=false`). They get draft definition files (`registered:false`, `enabled:false`), not a registration.
- **4 quests would pass the lane rule as soon as the missing territory NPC data exists**: 67184 (401), 67185 (401, 419), 67186 (419, 428), 67190 (398). Their scene map is `complete` with `speaker-join` or `structure` basis and no capability is closed (`onlyTerritoryBlocked` in register.json). 67186 also needs the cutscene capability, which is served.

## 1. Order and slice

- **Order (MEASURED):** Quest sheet rows with Expansion=1 and JournalGenre 3, 4 or 5 that have a ScenarioTree row, sorted by (ScenarioTree.Column6, row id). The checker reads the Quest.exh hash pinned in `tools/story/tc-layout.json`. Result: 138 quests, the same list as `work/codex/hw-base/routes/main.json` (identical id order; Codex data used as a CLUE and compared, not as a value source).
  - Genre 3 = 94 (67116..67205), genre 4 = 25, genre 5 = 19.
  - Within slice 3 the chain is strictly linear: every quest has exactly one previous quest, which is the quest before it (MEASURED by script over inventory.json; the checker verifies each previous list against the sheet). The first quest 67182 follows 67181.
- **Split (INFERRED convention):** 4 consecutive slices of sizes 35, 35, 34, 34 (`divmod(138, 4)`, the first slices take the remainder). x-hw-4 uses the same rule, so slice 3 = positions 71-104 and slice 4 starts at 67769.
  - Slice 3 starts after position 70 (67181, last quest of slice 2) and ends at 67768; the next quest of the chain is 67769.
- **Patch split (INFERRED, not used):** the local data has no patch field. 3.0 (positions 1-94) ends at 67205, so slice 3 is 3.0 (positions 71-94) followed by 3.1 onward (positions 95-104).

## 2. Delivered files

`0001-e27-x-hw-3.patch`: 7 NEW files, modifies nothing. `git apply --check` from the repo root passes at HEAD 63e94e35 (MEASURED, last step of the lane).

| File | Content |
|---|---|
| `data/original-client/quests/e27-x-hw-3/register.json` | Inert register: slice facts, `quests` (empty), `draftsOnly`, `onlyTerritoryBlocked`, `notRegistered` (34, with blocker kinds and texts), `territories` (27 rows: bg, place name, NPC-data flag, authority flag, quests using it) |
| `.../inventory.json` | Per-quest inventory (position, id, TC name, level, previous, issuer/receiver with placement and exact-instance flag, steps with kinds, todos and targets, scene kinds, cutscene ids, items, rewards, scene-map facts, capabilities, closed capabilities, blockers) |
| `.../67187.json`, `67188.json`, `67189.json` | Draft definitions: steps, placements, rewards, per-scene speaker keys / cutscene ids / trade scenes, speaker joins, scene-map candidates and blockers. Not in the definitions-e25d schema and not loadable as a catalog (flags `registered:false`, `enabled:false`, note says do not load) |
| `tools/original-client/quests/e27_x_hw_3/check.py` | Read-only checker. `[repo root [lane folder]]`, exit 0 = no problem |
| `tools/original-client/quests/e27_x_hw_3/test_check.py` | 33 plain-assert checks, 21 of them negative mutations on a temporary copy of the lane folder |

Lane-folder extra (not in the patch): `build_xhw3.py <repo> <out>` rebuilds every data file and the two tables below from repo data (read-only).

**Switches / inertness:** no switch. The folder is inert until an integrator uses it. MEASURED by the checker: no `.cs` under `src/` and no `.py` under `work/original-client-run/` or `tools/` names `e27-x-hw-3`. No hooks, so there is no HOOKS.md.

**Why nothing is registered (rule).** A quest is listed only when (a) every territory it touches has NPC data (`data/original-client/npcs/<id>.json`), (b) every capability is in `FrontServedCapabilities` (guild-join, scene-zone-move, hand-over, cutscene; checked against `src/Reimagined.Runs/ClientQuests.cs` at HEAD), and (c) `scene-map.json` says `complete=true` with a basis other than `inferred-order`. Scene dispatch is the server's choice of which scene plays for which actor at which sequence; the client scripts do not contain it (rule text in scene-map.json). Without (c) a definition would be invented, so the three candidates stay drafts.

## 3. Per-quest inventory (MEASURED from the Quest sheet, ENpcResident names verbatim, data/story projections; `*` = territory has no NPC data)

Column notes: steps are `seq:kinds` (`talk`, `area`, `interact-eobj`, `kill`, `standby`; seq 255 = report). A step kind `area` is a Level type 51 area marker or area target; it is counted as `eobj-interact` (closed) because no served capability covers area markers. Capabilities are INFERRED from script facts: cutscene = quest declares cutscenes; hand-over = a `trade` step in the Lua; emote = ToDo text contains 情感動作.

| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 71 | 67182 | 白鯨的傳說 | 57 | 67181 | 阿爾菲諾 -> 阿爾菲諾; 羅努瓦努 / 阿爾菲諾 | 401* | 1:talk 2:area 255:talk | emote,eobj-interact (emote,eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 72 | 67183 | 魔大陸的鑰匙 | 57 | 67182 | 阿爾菲諾 -> 阿爾菲諾; 索努瓦努 / 希德 / 威吉 / 阿爾菲諾 | 401*,436* | 1:talk 2:talk 3:talk 4:area 5:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 20033 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 73 | 67184 | 來自北方之人 | 57 | 67183 | 阿爾菲諾 -> 希德; 阿爾菲諾 / 希德 | 401* | 1:talk 255:talk | - (none) | - | complete/speaker-join | territory-not-served |
| 74 | 67185 | 集信念於胸中 | 57 | 67184 | 希德 -> 希德; 希德 | 401*,419* | 255:talk | - (none) | - | complete/structure | territory-not-served |
| 75 | 67186 | 機工師的見解 | 57 | 67185 | 阿爾菲諾 -> 塔塔露; 艾默里克 / 塔塔露 | 418,419*,428* | 1:standby+talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 76 | 67187 | 追尋乙太 | 57 | 67186 | 塔塔露 -> 阿爾菲諾; 皮平 / 尤里安傑 / 阿爾菲諾 | 130,133,141,418 | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open |
| 77 | 67188 | 迷失在地脈 | 57 | 67187 | 阿爾菲諾 -> 塔塔露; 嘉恩・艾・神納 / 塔塔露 / 雅・蜜朵拉 / 塔塔露 | 132,133,205 | 1:standby+talk 2:talk 3:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open |
| 78 | 67189 | 雅・修朵拉 | 57 | 67188 | 塔塔露 -> 塔塔露; 蓋娃 / 艾・斯密・雅恩 / 塔塔露 | 132,133 | 1:talk 255:talk | cutscene,hand-over (none) | - | open/- | scene-dispatch-open |
| 79 | 67190 | 前往薩雷安 | 57 | 67189 | 雅・修朵拉 -> 雅・修朵拉; 阿爾菲諾 / 雅・修朵拉 | 132,398*,418 | 1:talk 255:talk | - (none) | - | complete/speaker-join | territory-not-served |
| 80 | 67191 | 田園郡 | 58 | 67190 | 雅・修朵拉 -> 斯洛菲克斯; 斯洛菲克斯 | 398*,399*,478* | 1:area 2:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/structure | territory-not-served,unserved-capability |
| 81 | 67192 | 真理已死 | 58 | 67191 | 斯洛菲克斯 -> 斯洛菲克斯; 雅・修朵拉 / 斯洛菲克斯 | 478* | 1:talk 2:area 255:talk | eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 82 | 67193 | 不戰自勝的熟人 | 58 | 67192 | 斯洛菲克斯 -> 斯洛菲克斯; 雅・修朵拉 / 斯洛菲克斯 | 399*,478*,485* | 1:area 2:talk 255:talk | eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 112 | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 83 | 67194 | 瑪托雅的洞穴 | 58 | 67193 | 斯洛菲克斯 -> 雅・修朵拉; 哥布林族監視員 / 雅・修朵拉 | 478* | 1:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 84 | 67195 | 賢者瑪托雅 | 59 | 67194 | 雅・修朵拉 -> 雅・修朵拉; 雅・修朵拉 / 冰冷的岩壁(EObj) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 雅・修朵拉 | 399*,463*,478* | 1:talk 2:interact-eobj+kill 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 85 | 67196 | 沉睡在禁書庫的論文 | 59 | 67195 | 瑪托雅 -> 瑪托雅; 瑪托雅 / 魔法掃把 / 魔法掃把 / 瑪托雅 | 399*,463*,1109* | 1:talk 2:talk 3:talk 4:area 5:area 255:talk | cutscene,eobj-interact,hand-over,instance-duty (eobj-interact,instance-duty) | IC 31 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 86 | 67197 | 製造乙太撞角 | 59 | 67196 | 瑪托雅 -> 希德; 阿爾菲諾 / 艾默里克 / 希德 | 399*,418,419*,463* | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 87 | 67198 | 燃燒的希望 | 59 | 67197 | 阿爾菲諾 -> 阿爾菲諾; 艾默里克 / 露琪亞 / 塔塔露 / 希爾妲 / 艾德蒙・德・福爾唐伯爵 / 阿爾菲諾 | 418,419*,433* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 88 | 67199 | 飛翔吧，企業精進號 | 59 | 67198 | 阿爾菲諾 -> 希德; 雅・修朵拉 / 阿爾菲諾 / 希德 / 希德 | 402*,419* | 1:talk 2:talk 3:area 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 89 | 67200 | 亞拉戈的遺產 | 59 | 67199 | 希德 -> 希德; 指定地點(EObj) / 指定地點(EObj) / 指定地點(EObj) / 希德 / 希德 | 402* | 1:interact-eobj 2:talk 3:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 90 | 67201 | 信賴導航 | 59 | 67200 | 導航系統 -> 導航系統; 阿爾菲諾 / 亞拉戈傳送裝置(EObj) / 導航系統 | 402* | 1:talk 2:area 3:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 91 | 67202 | 合成獸之島 | 59 | 67201 | 導航系統 -> 亞拉戈傳送裝置; (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 導航系統 / 亞拉戈傳送裝置(EObj) | 402* | 1:area 2:area+kill 3:talk 255:interact-eobj | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 92 | 67203 | 藍色鎧甲的猛將 | 59 | 67202 | 導航系統 -> 導航系統; 艾斯蒂尼安 / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 導航系統 / 導航系統 | 402*,459* | 1:talk 2:area+kill 3:talk 255:talk | cutscene,eobj-interact,event-enemies,quest-battle (eobj-interact,event-enemies,quest-battle) | QB 110 | complete/speaker-join | territory-not-served,unserved-capability |
| 93 | 67204 | 振翅高飛 | 59 | 67203 | 導航系統 -> 指定地點; 指定地點(EObj) | 402* | 255:interact-eobj | cutscene,eobj-interact (eobj-interact) | - | complete/structure | territory-not-served,unserved-capability |
| 94 | 67205 | 蒼天伊修加爾德 | 60 | 67204 | 導航系統 -> 阿爾菲諾; (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 導航系統 / 阿爾菲諾 | 402*,433*,437*,507*,1110* | 1:area+kill 2:talk 3:area 4:area 5:area 6:area 255:talk | cutscene,eobj-interact,event-enemies,instance-duty (eobj-interact,event-enemies,instance-duty) | IC 38; IC 20035 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 95 | 67692 | 蒼天之未來 | 60 | 67205 | 阿爾菲諾 -> 露琪亞; 神殿騎士團的衛兵 / 露琪亞 / 塔塔露 / 露琪亞 | 418,419*,433* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 96 | 67693 | 人與龍的再次對話 | 60 | 67692 | 阿爾菲諾 -> 阿爾菲諾; 露琪亞 / 維德弗尼爾 / 阿爾菲諾 | 398*,418 | 1:talk 2:talk 255:talk | - (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 97 | 67694 | 厲害的幫手 | 60 | 67693 | 阿爾菲諾 -> 可露兒; 雅・修朵拉 / 可露兒 | 398*,399*,478* | 1:talk 2:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 98 | 67695 | 水晶之眼 | 60 | 67694 | 可露兒 -> 指定地點; 阿爾菲諾 / 馬塞尚 / 盧帕爾 / 格里莫爾德 / 可露兒 | 398*,399*,463* | 1:area 2:talk 3:talk 4:talk 255:area | cutscene,eobj-interact,hand-over (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 99 | 67696 | 不期而遇 | 60 | 67695 | 阿爾菲諾 -> 桑克瑞德; 講故事 / (BNpcBase) / (BNpcBase) / 指定地點(EObj) / 桑克瑞德 | 398* | 1:talk 2:area+kill 3:interact-eobj 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 100 | 67697 | 迫近的黑暗 | 60 | 67696 | 阿爾菲諾 -> 露琪亞; 維德弗尼爾 / 阿爾菲諾 / 露琪亞 | 398*,418 | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 101 | 67698 | 動盪的皇都 | 60 | 67697 | 露琪亞 -> 露琪亞; 艾馬內蘭 / 美麗的難民 / 瑪艾莉 / 教皇廳的祭司 / 桑克瑞德 / 露琪亞 | 418,419* | 1:talk 2:talk 3:talk 4:area 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 102 | 67699 | 光與暗的分界 | 60 | 67698 | 露琪亞 -> 阿爾菲諾; 艾默里克 / 阿爾菲諾 / 阿爾菲諾 | 418,419*,433*,513* | 1:talk 2:area 3:talk 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 150 | complete/speaker-join | territory-not-served,unserved-capability |
| 103 | 67767 | 彼岸的捷報 | 60 | 67699 | 塔塔露 -> 塔塔露; 芙・拉敏 / 芙・拉敏 / 芙・拉敏 / 艾爾格姆斯 / 赫利・博爾達 / 庫爾特內 / 寶明 / 塔塔露 | 129,156,351,419* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 104 | 67768 | 星海的呼喚 | 60 | 67767 | 阿爾菲諾 -> 阿爾菲諾; 可露兒 / 瑪托雅 / 阿爾菲諾 | 351,463*,478*,1111* | 1:talk 2:talk 3:area 4:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 43 | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |

Counts: closed capability per quest (MEASURED from the table): eobj-interact in 20 quests, event-enemies in 5 (67195, 67202, 67203, 67205, 67696), quest-battle in 3 (67193 QB112, 67203 QB110, 67699 QB150), instance-duty in 4 quests / 5 duty rows (67183 IC20033, 67196 IC31, 67205 IC38 and IC20035, 67768 IC43), emote in 1 (67182). Duty/QB names and results are not authored here (no BNpcName binding is made).

## 4. Territories (list once for the slice)

"NPC data" = `data/original-client/npcs/<id>.json` exists. "authority serves" = `data/territories/served-index.json` (town/field/indoor, None = not served); the authority serving a field or town does not give it NPC data (401 field, 419 town, 433 indoor have NPC data **NO**). Place names: TerritoryType Column5 -> PlaceName (column identified by checking that 401 -> 阿巴拉提亞雲海, 130 -> 烏爾達哈現世回廊, 418 -> 伊修加爾德下層; INFERRED column identity, MEASURED values).

| TerritoryType | bg | place name (TerritoryType Column5 -> PlaceName) | NPC data | authority serves | used by |
|---|---|---|---|---|---|
| 129 | s1t2 | 利姆薩・羅敏薩下層甲板 | yes | town | 67767 |
| 130 | w1t1 | 烏爾達哈現世回廊 | yes | town | 67187 |
| 132 | f1t1 | 格里達尼亞新街 | yes | town | 67188,67189,67190 |
| 133 | f1t2 | 格里達尼亞舊街 | yes | town | 67187,67188,67189 |
| 141 | w1f2 | 中薩納蘭 | yes | field | 67187 |
| 156 | l1f1 | 摩杜納 | yes | field | 67767 |
| 205 | f1e5 | 芙蓉圓桌 | yes | indoor | 67188 |
| 351 | l1e1 | 石之家 | yes | indoor | 67767,67768 |
| 398 | d2f1 | 德拉瓦尼亞山麓地 | NO | None | 67190,67191,67693,67694,67695,67696,67697 |
| 399 | d2f2 | 德拉瓦尼亞河谷地 | NO | None | 67191,67193,67195,67196,67197,67694,67695 |
| 401 | a2f1 | 阿巴拉提亞雲海 | NO | field | 67182,67183,67184,67185 |
| 402 | a2f2 | 魔大陸阿濟茲拉 | NO | None | 67199,67200,67201,67202,67203,67204,67205 |
| 418 | r2t1 | 伊修加爾德下層 | yes | town | 67186,67187,67190,67197,67198,67692,67693,67697,67698,67699 |
| 419 | r2t2 | 伊修加爾德上層 | NO | town | 67185,67186,67197,67198,67199,67692,67698,67699,67767 |
| 428 | r2e3 | 神殿騎士團總騎士長室 | NO | None | 67186 |
| 433 | r2e4 | 福爾唐伯爵府 | NO | indoor | 67198,67205,67692,67699 |
| 436 | a2fa | 無盡蒼空 | NO | None | 67183 |
| 437 | a2fb | 奇點反應堆 | NO | None | 67205 |
| 459 | e0109 | 魔大陸阿濟茲拉 | NO | None | 67203 |
| 463 | d2e3 | 瑪托雅的洞穴 | NO | None | 67195,67196,67197,67695,67768 |
| 478 | d2t1 | 田園郡 | NO | None | 67191,67192,67193,67194,67195,67694,67768 |
| 485 | e0132 | 德拉瓦尼亞河谷地 | NO | None | 67193 |
| 507 | a2e2 | 魔大陸中樞 | NO | None | 67205 |
| 513 | e0151 | 伊修加爾德教皇廳 | NO | None | 67699 |
| 1109 | d2d3_re | 迦巴勒幻想圖書館 | NO | None | 67196 |
| 1110 | a2d1_re | 魔科學研究所 | NO | None | 67205 |
| 1111 | d2d5_re | 顛倒塔 | NO | None | 67768 |

Not served (NO), 18 rows: 398, 399, 401, 402, 419, 428, 433, 436, 437, 459, 463, 478, 485, 507, 513, 1109, 1110, 1111. The 9 served rows are 129, 130, 132, 133, 141, 156, 205, 351 and 418 (Ishgard is covered only by 418 伊修加爾德下層; 伊修加爾德上層 419 has no NPC data).

## 5. The three drafts and their dispatch gaps (MEASURED from scene-map.json and data/story/scenes)

| Quest | Accept / turn-in | Steps with scenes | Steps without | Unassigned scenes |
|---|---|---|---|---|
| 67187 追尋乙太 | 0,1 / 11 | 尤里安傑 (speaker-join): 2,4,5,7,8 (the set joins several roles) | 皮平 (key PIPPIN has no name join, candidates 塔塔露/皮平/尤里安傑) | 3 (cutscene 875), 6 (cutscene 876), 9, 10, 12 |
| 67188 迷失在地脈 | 0,1 / 15 | 嘉恩・艾・神納: 3,6,9,16; 塔塔露: 2,7,8 (both speaker-join) | 雅・蜜朵拉 (key YMHITRA unjoined) | 4 (cutscene 877), 5 (YesNo warp to 芙蓉圓桌), 10-14 (13 is cutscene 878), 17 |
| 67189 雅・修朵拉 | 0,1 / 12 | none | 蓋娃, 艾・斯密・雅恩 (keys GEVA, ESUMIYAN unjoined) | 2-11, 13-17; scene 11 is a trade, 13 a cutscene (879, 969) |

- In each quest the speaker-join step scene sets contain several scenes per actor, so which scene opens at which sequence is not determined, and every cutscene scene is unassigned. Registering would skip those cutscenes or guess.
- Codex's `eleven-talks/STATUS.md` states "0、1 -> 4 和 9 -> 11、12、13" for 67189 but itself says the dispatch order is not confirmed (CLUE only, not adopted).
- 67189's two hand-over items are event items 2001798 皮革師行會的皮袋 and 2001799 幻術士行會的布袋 (MEASURED, itemsUsed). Both go to one NPC (塔塔露, 132), but HEAD `ClientQuests.cs` advances a deliver-item step on the first trade (msq2x-21-23 STATUS), which does not fit two items.
- 67188 scene 5 is a YesNo for an event-area warp (key EVENTAREA_WARP) at 芙蓉圓桌's door: it needs the scene-zone-move path with a target the script data does not carry (OPEN).

## 6. Exactly what was run

- Builder: `build_xhw3.py D:/Download/remake <scratch out>` with `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`, in a scratch directory outside the repo. It asserts the projection fields against the Quest sheet for all 34 quests (name, level, previous quests, order key, issuer/target names) and the served capability set.
- Checker: `check.py` on the built tree and again on the patch applied into an empty scratch repo: **0 problems**.
- Tests: `test_check.py` on the patch applied into an empty scratch repo: **33 checks passed**.
- Patch: built from a scratch `git init` (core.autocrlf=false, LF), `git apply --check work/e27/lanes/x-hw-3/0001-e27-x-hw-3.patch` from the repo root passed.
- Not run: .NET (no code is added), anything touching the game or ports.

## 7. Overlaps with other lanes and with Codex

- No other `register.json` under work/e27/lanes or data/original-client/quests/e27-* names any slice quest id (checker info line). x-hw-4 (slice 4) uses the same slice convention; slices 1-2 have no lane folder yet.
- Codex (`work/codex/hw-base`) clues used: `routes/main.json` order (identical), `abilities/quests.json` candidate class (recorded as `clueCandidateClass` per quest, not used in any decision), `abilities/summary.json` `fullyPlacedActorCandidates` (67187 and 67188 in this slice; both confirmed exact-instance placed by the checker data), `live-batch.md` lines 76-78 (67187 / 67188 accept NPC and stage-1 target agree with the sheet; 67189 "no reproducible server dispatch", agrees). Codex's HW definition proposal `proposals/hw-300-definitions.json` is untracked and covers only positions 1-94; it has no scene dispatch (`sceneDispatch null`), so nothing was taken from it.

## 8. OPEN items and the shortest live measurement

1. **Scene dispatch of 67187-67189 (and every `scene-dispatch-open` quest).** Shortest: with 67186 granted as a test grant, run each draft's accept NPC and every listed target in the client on the local server and record which scene id the client plays for each (actor, sequence), including the cutscene scenes. Without a measurement the dispatch stays a guess.
2. **NPC data for the 18 unserved territories**, in this order of unblocking value: 401 (67184, 67185, 67182, 67183), 419 (67185, 67186, 67197, 67198, 67692, 67698, 67699, 67767), 398 (67190). Producing those data files needs the existing territory/NPC pipeline run for the territory; it was not run here.
3. **Capabilities closed for most of the slice:** area markers / event objects (eobj-interact), event enemies, quest battles (QB 110, 112, 150), instance duties (CFC rows behind IC 31, 38, 43, 20033, 20035), emote (67182: ToDo 「對庫努瓦利做「行禮」的情感動作」).
4. **Previous-quest reachability.** Slice 3 starts after 67181 (slice 2); nothing in positions 1-70 is served either, so any trial of these quests needs test grants of the previous quest.
5. **Patch boundary (3.0 vs 3.1+)** is INFERRED only (no patch field in the sheet).
