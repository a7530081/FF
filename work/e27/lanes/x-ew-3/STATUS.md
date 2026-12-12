# E27 lane x-ew-3: Endwalker main story 6.0-6.55, slice 3 of 4 (positions 79-117)

Engineering data only. Nothing was played in the original client. No game, server, listener or build was started; no git write; repo read-only except this folder. Labels: MEASURED (sheet row / file), INFERRED, OPEN.

## Result

- Slice 3 = **39 quests, 69971 話語無聲 (position 79) to 70070 雅・修朵拉的實驗 (position 117)** of the 155-quest Endwalker main story (30 of 曉月之終途 genre 11, ending at 70000 曉月之終途; 9 of 嶄新的冒險 genre 12, from 70062).
- **1 resolved (70062 嶄新的冒險, listed in `register.json` quests[]), 38 OPEN** with exact blockers in `register.json` `notRegistered`. 8 draft definition files (`<id>.json`: 69977, 69987, 69994, 69997, 70062, 70064, 70066, 70067) exist for quests whose capabilities are all served; 70062 is the only one with served territories and complete scene dispatch.
- Blockers (quest counts, overlapping): territory without NPC data 38; closed capability 31 (eobj-interact 31, instance-duty 4, event-enemies 4, quest-battle 2); scene dispatch open 26 (scene-map complete=false) plus inferred-order only 6.
- Only-territory-blocked (would pass once NPC data exists): 69987 (962), 70064 (956, 957, 962). Only-area-blocked (closed capability eobj-interact is a PopRange/area marker, no EObj): 69971, 69972, 69974, 69978, 69980, 69988, 70063, 70068.
- **0 of the 39 quests is in playable.json** (checker verifies). 70062 requires 70000, which needs duty 終結之戰 and QB 5047, so it is unreachable in play today.

## 1. Order and slice

- **Order (MEASURED):** Quest rows with Expansion=4, JournalGenre 11 or 12, with a ScenarioTree row, sorted by (ScenarioTree.Column6, row id); Quest.exh hash pinned by `tools/story/tc-layout.json`. 155 quests; equals the `data/story/quests/quests` inMsq set of Expansion 4 (asserted in the builder) and equals Codex `work/codex/ew-base/routes/main.json` id order (`equalsCodexMainJson` true; Codex used only as clue). No quest has a previous quest later in the order. One prerequisite lies outside the main order: **69602** (`externalPrerequisites`), required by a quest of the 155 (not one proven in this slice; see register).
- **Split (INFERRED convention, same as x-ew-2 / x-hw-3):** `divmod(155, 4)` gives sizes 39, 39, 39, 38; slice 3 = positions 79-117; previous slice ends at 69970, next slice starts at the quest after 70070.
- Patch boundary (6.0 / 6.1 ... ) is INFERRED only: the sheets carry no patch field.

## 2. Delivered files

`0001-e27-x-ew-3.patch`: 11 NEW files, modifies nothing; `git apply --check` from the repo root passes at HEAD c9870430 (MEASURED).

| File | Content |
|---|---|
| `data/original-client/quests/e27-x-ew-3/register.json` | inert register (registered/enabled/live false), slice facts, quests[] = [70062], draftsOnly, onlyAreaBlocked, onlyTerritoryBlocked, notRegistered (38), territories (25 rows) |
| `.../inventory.json` | per-quest inventory (id, TC name, level, previous, issuer/receiver with placement, steps/targets, scene kinds, cutscene ids, items, rewards, duty/QB rows, scene-map facts, capabilities, blockers) |
| `.../<id>.json` x8 | draft definitions (steps, placements, per-scene speaker keys/cutscene ids, speaker joins, blockers); `registered:false`, `enabled:false`, not in the definitions-e25d schema, do not load |
| `tools/original-client/quests/e27_x_ew_3/check.py` | checker; `[--selftest]`; env XEW3_ROOT, XEW3_DIR |

Lane folder extras (not in the patch): `build_xew3.py <repo> <out>` regenerates all data and tables from repo data (derived from x-ew-2's builder with SLICE_NO=3), `check.py` (copy), `make_patch.py`.

**Switches:** none; folder is inert until an integrator reads it. No hooks, so no HOOKS.md. Registration rule: every territory has `data/original-client/npcs/<id>.json`, every capability is in FrontServedCapabilities (guild-join, scene-zone-move, hand-over, cutscene; read from `src/Reimagined.Runs/ClientQuests.cs`), and scene-map.json says complete=true with non-inferred basis.

## 3. Quest inventory (MEASURED from the Quest sheet, ENpcResident/EObjName names verbatim, data/story projections; `*` = no NPC data; seq 255 = report; area = Level type 51 marker, counted as eobj-interact)

| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 79 | 69971 | 話語無聲 | 87 | 69970 | 愛梅特賽爾克 -> 赫密士; 赫密士 | 961* | 1:area 2:area 3:area 4:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 80 | 69972 | 隨同，彷徨，蹣跚，聆聽 | 87 | 69971 | 希斯拉德 -> 愛梅特賽爾克; 愛梅特賽爾克 / 愛梅特賽爾克 / 愛梅特賽爾克 / 愛梅特賽爾克 / 愛梅特賽爾克 | 961* | 1:area+standby+talk 2:area+standby+talk 3:area+standby+talk 4:area+standby+talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 81 | 69973 | 帶來幸福的鳥 | 87 | 69972 | 希斯拉德 -> 維涅斯; 維涅斯 / 維涅斯 | 961*,974* | 1:talk 2:area 3:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 82 | complete/speaker-join | territory-not-served,unserved-capability |
| 82 | 69974 | 獲得生與死的答案 | 87 | 69973 | 維涅斯 -> 可露兒; 維涅斯 / 可露兒 | 844*,961*,987* | 1:talk 2:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 83 | 69975 | 擴散的末日 | 88 | 69974 | 可露兒 -> 阿莉塞; 露琪亞 / 阿莉塞 | 958*,987*,1012* | 1:talk 2:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5049 | complete/speaker-join | territory-not-served,unserved-capability |
| 84 | 69976 | 契機與提案 | 88 | 69975 | 露琪亞 -> 阿爾菲諾; 尤里安傑 / 哲學家議會的聯絡官 / 指定地點(EObj) / 阿爾菲諾 | 958*,962*,987* | 1:talk 2:area 3:talk 4:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 85 | 69977 | 我們集聚在入口前 | 88 | 69976 | 富爾什諾 -> 可露兒; 富爾什諾 / 富爾什諾 / 奧菲琳 / 阿爾菲諾 / 奧菲琳 / 赫絲特 / 奧菲琳 / 富爾什諾 / 赫絲特 / 奧菲琳 / 可可羅・丹可羅 / 赫絲特 / 奧菲琳 / 可露兒 / 赫絲特 / 奧菲琳 | 956*,962* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:talk 255:talk | - (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 86 | 69978 | 為大撤退做準備的人們 | 88 | 69977 | 阿爾菲諾 -> 生命威; 阿莉塞 | 956* | 1:talk 2:area 255:area | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 87 | 69979 | 在這不安定的宇宙 | 88 | 69978 | 尤里安傑 -> 歌鳴威; 歌鳴威 / 指定地點(EObj) / 指定地點(EObj) / (BNpcBase) / 成長威 / 尤里安傑 / 歌鳴威 | 956* | 1:talk 2:interact-eobj 3:interact-eobj+kill 4:talk 5:talk 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 88 | 69980 | 完美胡蘿蔔 | 88 | 69979 | 烹飪威 -> 烹飪威; 烹飪威 / 傑普克 / 烹飪威 / 烹飪威 / 烹飪威 / 烹飪威 / 烹飪威 / 傑普克 / 烹飪威 / 烹飪威 | 956* | 1:talk 2:talk 3:area+talk 4:area+talk 5:area+talk 6:area+talk 7:talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 89 | 69981 | 連繫在一起 | 88 | 69980 | 尤里安傑 -> 尤里安傑; 成長威 / 正在煩惱的研究員 / 尤里安傑 / 指定地點(EObj) / 尤里安傑 | 956* | 1:talk 2:talk 3:area 4:talk 5:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 90 | 69982 | 著急然後…… | 88 | 69981 | 尤里安傑 -> 泰奧波丹; 裝有生物樣本的木箱(EObj) / 阿爾菲諾 / 裝有生物樣本的木箱(EObj) / 泰奧波丹 / 泰奧波丹 | 956* | 1:area 2:interact-eobj 3:interact-eobj+talk 4:talk 5:area 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 91 | 69983 | 特級堅鋼 | 88 | 69982 | 古・拉哈・提亞 -> 可可羅・丹可羅; 古・拉哈・提亞 / 指定地點(EObj) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 指定地點(EObj) / 可可羅・丹可羅 | 956* | 1:talk 2:interact-eobj+kill 3:interact-eobj 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 92 | 69984 | 刻印的足跡 | 88 | 69983 | 可可羅・丹可羅 -> 富爾什諾; 指定地點(EObj) / 阿爾菲諾 / 富爾什諾 / 克拉里萊娜 / 富爾什諾 / 克拉里萊娜 / 克拉里萊娜 / 富爾什諾 / 克拉里萊娜 | 956*,962* | 1:interact-eobj 2:talk 3:talk 4:talk 5:talk 6:area+talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 93 | 69985 | 所有的孩子們 | 89 | 69984 | 富爾什諾 -> 歐吉卡・岑吉卡; 富爾什諾 / 富爾什諾 / 歐吉卡・岑吉卡 | 956*,962*,978*,995*,1030* | 1:talk 2:area 3:area 4:area 5:area 6:talk 255:talk | eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 81; IC 20077 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 94 | 69986 | 流星與太陽的軌跡 | 89 | 69985 | 可露兒 -> 瓦爾薩如德; 富爾什諾 / 阿爾菲諾 / 塔塔露 / 指定地點(EObj) / 瓦爾薩如德 | 962* | 1:talk 2:talk 3:talk 4:interact-eobj 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 95 | 69987 | 最後的小憩 | 89 | 69986 | 塔塔露 -> 歐吉卡・岑吉卡; 可露兒 / 桑克瑞德 / 雅・修朵拉 / 阿莉塞 / 阿爾菲諾 / 歐吉卡・岑吉卡 | 962* | 1:talk 2:talk 3:talk 4:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 96 | 69988 | 前往天外 | 89 | 69987 | 歐吉卡・岑吉卡 -> 生命威; 富爾什諾 / 艾格利菲 / 生命威 | 956*,960*,962* | 1:talk 2:talk 3:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 97 | 69989 | 被■■與戰敗侵■■星球 | 89 | 69988 | 阿爾菲諾 -> 阿莉塞; 阿爾菲諾 / 熔化的建築物(EObj) / 古・拉哈・提亞 / 艾斯蒂尼安 / 阿爾菲諾 / 艾斯蒂尼安 / 阿莉塞 | 960* | 1:talk 2:interact-eobj+talk 3:talk 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 98 | 69990 | 萬■皆陳腐 | 89 | 69989 | 尤里安傑 -> 空虛的龍族; 維・菲斯科 / 塞伊・羅斯克 / 科姆・諾斯克 / 碎裂的蛋(EObj) / 碎裂的蛋(EObj) / 碎裂的蛋(EObj) / 碎裂的蛋(EObj) / (BNpcBase) / 空虛的龍族 | 960* | 1:talk 2:area 3:interact-eobj 4:interact-eobj 5:area+kill 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 99 | 69991 | 尊嚴與和平 | 89 | 69990 | 艾斯蒂尼安 -> 指定地點; 阿爾菲諾 / 阿爾菲諾 / 指定地點(EObj) / (EObj) | 960* | 1:talk 2:area 3:talk 255:interact-eobj | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 100 | 69992 | ●明●●極限●星球 | 89 | 69991 | 阿爾菲諾 -> 空・空嘎; 尤里安傑 / 阿莉塞 / 空・空嘎 / 異亞的家(EObj) / 異亞的家(EObj) / 異亞的家(EObj) / 異亞的家(EObj) / 空・空嘎 | 960* | 1:talk 2:talk 3:area 4:talk 5:interact-eobj 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 101 | 69993 | 捨棄●●的漫長歲月 | 89 | 69992 | 空・空嘎 -> 雅・修朵拉; 空・空嘎 / 指定地點(EObj) / 指定地點(EObj) / 雅・修朵拉 | 960* | 1:talk 2:interact-eobj 3:interact-eobj 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 102 | 69994 | 文明的發展 | 89 | 69993 | 尤里安傑 -> 雅・修朵拉; 尤里安傑 / 古・拉哈・提亞 / 雅・修朵拉 | 960* | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 103 | 69995 | ＊＊戰爭＊＊的星球 | 90 | 69994 | 古・拉哈・提亞 -> 古・拉哈・提亞; 阿爾菲諾 / 指定地點(EObj) / (BNpcBase) / (BNpcBase) / 賢識的傳送陣(EObj) / 指定地點(EObj) / 賢識的傳送陣(EObj) / 古・拉哈・提亞 / 賢識的傳送陣(EObj) / 指定地點(EObj) / 賢識的傳送陣(EObj) / 指定地點(EObj) / (BNpcBase) / (BNpcBase) / 賢識的傳送陣(EObj) / 古・拉哈・提亞 / 賢識的傳送陣(EObj) / N-0055 / M-097 / N-0253 / 賢識的傳送陣(EObj) / 古・拉哈・提亞 / 賢識的傳送陣(EObj) | 960* | 1:talk 2:interact-eobj+kill 3:interact-eobj 4:interact-eobj+talk 5:interact-eobj 6:interact-eobj+kill 7:interact-eobj+talk 8:interact-eobj+talk 255:interact-eobj+talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 104 | 69996 | 迷失的＊＊ | 90 | 69995 | 古・拉哈・提亞 -> M-017; 古・拉哈・提亞 / 無線存取點(EObj) / 阿爾菲諾 / 指定地點(EObj) / 古・拉哈・提亞 / 凋零的傳送門(EObj) | 960* | 1:talk 2:interact-eobj 3:talk 4:interact-eobj 5:talk 255:area+interact-eobj+standby | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 105 | 69997 | Hello, World | 90 | 69996 | 古・拉哈・提亞 -> 阿莉塞; 阿莉塞 / 古・拉哈・提亞 / M-017 / 阿莉塞 | 960* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 106 | 69998 | 繼續前進吧 | 90 | 69997 | 阿爾菲諾 -> 阿爾菲諾; 阿爾菲諾 / 阿爾菲諾 / 殘光的傳送門(EObj) / 阿莉塞 / 阿爾菲諾 / 殘光的傳送門(EObj) / 阿爾菲諾 / 阿莉塞 / 殘光的傳送門(EObj) / 阿爾菲諾 / 殘光的傳送門(EObj) | 960* | 1:talk 2:interact-eobj+talk 3:interact-eobj+talk 4:area+interact-eobj+talk 255:interact-eobj+talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 107 | 69999 | 你不是孤獨一人 | 90 | 69998 | 阿莉塞 -> 阿莉塞; 阿莉塞 / 阿爾菲諾 / 阿莉塞 / 繼續通往終點的旅途(EObj) | 960*,1027* | 1:area 2:talk 3:talk 4:area 255:interact-eobj+talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 108 | 70000 | 曉月之終途 | 90 | 69999 | 阿爾菲諾 -> 塔塔露; 芝諾斯・維托爾・加爾烏斯 / 阿爾菲諾 / 阿莉塞 / 桑克瑞德 / 尤里安傑 / 雅・修朵拉 / 古・拉哈・提亞 / 艾斯蒂尼安 / 可露兒 / 塔塔露 | 156,351,960*,973*,997*,1013*,1026*,1029* | 1:area 2:area 3:area 4:area 5:standby+talk 6:area 7:talk 255:talk | cutscene,eobj-interact,instance-duty,quest-battle (eobj-interact,instance-duty,quest-battle) | QB 5047; IC 84; IC 20079 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 109 | 70062 | 嶄新的冒險 | 90 | 70000 | 塔塔露 -> 塔塔露; 塔塔露 | 156,351 | 255:talk | cutscene (none) | - | complete/structure | none |
| 110 | 70063 | 沉睡在豐饒海的秘密 | 90 | 70062 | 塔塔露 -> 摩提夏; 彌利爾 / 加爾辛 / 艾斯蒂尼安 / 摩提夏 | 156,957*,963* | 1:talk 2:talk 3:area 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 111 | 70064 | 尋找冒險的同伴 | 90 | 70063 | 艾斯蒂尼安 -> 艾斯蒂尼安; 歐吉卡・岑吉卡 / 雅・修朵拉 / 尤里安傑 / 艾斯蒂尼安 | 956*,957*,962* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 112 | 70065 | 阿爾扎達爾海底遺跡群 | 90 | 70064 | 雅・修朵拉 -> 古・拉哈・提亞; 古・拉哈・提亞 | 957*,1050*,1056* | 1:area 2:area 255:standby+talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 87 | complete/speaker-join | territory-not-served,unserved-capability |
| 113 | 70066 | 姐與弟 | 90 | 70065 | 雅・修朵拉 -> 瓦爾桑; 雅・修朵拉 / 瓦爾桑 / 瓦爾桑 | 963*,1056* | 1:standby+talk 2:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 114 | 70067 | 薩維奈島的現狀 | 90 | 70066 | 瓦爾桑 -> 瓦爾桑; 摩提夏 / 雜用商人 / 港灣行會的職員 / 瓦爾桑 | 957*,963* | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 115 | 70068 | 穿越世界的方法 | 90 | 70067 | 壯年星戰士 -> 雅・修朵拉; 雅・修朵拉 / 雅・修朵拉 / 蒙蒂謝涅 / 雅・修朵拉 / 萊韋耶勒爾府的管家 / 雅・修朵拉 / 雅・修朵拉 / 雅・修朵拉 | 962*,963* | 1:talk 2:talk 3:talk 4:talk 5:area+talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 116 | 70069 | 禁忌之門 | 90 | 70068 | 蒙蒂謝涅 -> 雅・修朵拉; 導覽員魔法人偶 / 雅・修朵拉 / 雅・修朵拉 / 雅・修朵拉 / 尼答娜 / 指定地點(EObj) / 雅・修朵拉 | 957*,962*,1057* | 1:talk 2:area 3:standby+talk 4:talk 5:talk 6:interact-eobj 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 117 | 70070 | 雅・修朵拉的實驗 | 90 | 70069 | 雅・修朵拉 -> 指定地點; 壯年星戰士 / 尼答娜 / 指定地點(EObj) | 957*,1056* | 1:talk 2:standby+talk 255:interact-eobj+standby | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |

Duties and quest battles (MEASURED from the quest's script instructions and sheets): 69973 創造環境極北造物院 (CFC 787, IC 82, t974, Lv87); 69985 星海深幽尋因星晶鏡 (CFC 786, IC 81, t978, Lv89) and 海德林殲滅戰 (CFC 790, IC 20077, t995, Lv89); 70000 最終幻想末世終跡 (CFC 792, IC 84, t973, Lv90) and 終結之戰 (CFC 796, IC 20079, t997, Lv90); 70065 近東秘寶阿爾扎達爾海底遺跡群 (CFC 844, IC 87, t1050, Lv90). Quest battles: 69975 QB 5049 and 70000 QB 5047; **neither id has a QuestBattle sheet row** (inventory note "no QuestBattle sheet row with this id"), so territory/enemies are OPEN. No enemy or boss is bound to a BNpcName here (kill steps list BNpcBase only).
Hand-over (a `trade` step in the Lua): 69982, 70069. Cutscene declared: 25 quests. Reward unlock 風脈泉 (otherReward): 69973, 69984, 69999.

## 4. Territories (list once for the slice; 25 rows, 23 without NPC data)

| TerritoryType | bg | place name (TerritoryType Column5 -> PlaceName) | NPC data | authority serves | used by |
|---|---|---|---|---|---|
| 156 | l1f1 | 摩杜納 | yes | field | 70000,70062,70063 |
| 351 | l1e1 | 石之家 | yes | indoor | 70000,70062 |
| 844 | n4e1 | 觀星室 | NO | None | 69974 |
| 956 | k5f1 | 迷津 | NO | None | 69977,69978,69979,69980,69981,69982,69983,69984,69985,69988,70064 |
| 957 | m5f1 | 薩維奈島 | NO | None | 70063,70064,70065,70067,70069,70070 |
| 958 | m5f2 | 加雷馬 | NO | None | 69975,69976 |
| 960 | u5f2 | 天外天垓 | NO | None | 69988,69989,69990,69991,69992,69993,69994,69995,69996,69997,69998,69999,70000 |
| 961 | n5f1 | 厄爾庇斯 | NO | None | 69971,69972,69973,69974 |
| 962 | k5t1 | 舊薩雷安 | NO | None | 69976,69977,69984,69985,69986,69987,69988,70064,70068,70069 |
| 963 | m5t1 | 拉札漢 | NO | None | 70063,70066,70067,70068 |
| 973 | u5d1 | 末世終跡 | NO | None | 70000 |
| 974 | n5d1 | 極北造物院 | NO | None | 69973 |
| 978 | k5d1 | 尋因星晶鏡 | NO | None | 69985 |
| 987 | k5e1 | 正廳 | NO | None | 69974,69975,69976 |
| 995 | k5fa | 母水晶 | NO | None | 69985 |
| 997 | u5fb | 盡頭的終點 | NO | None | 70000 |
| 1012 | ec030 | 偉大冰原 | NO | None | 69975 |
| 1013 | ec031 | 天際 | NO | None | 70000 |
| 1026 | u5e1 | 天際 | NO | None | 70000 |
| 1027 | u5f2_event | 天外天垓 | NO | None | 69999 |
| 1029 | u5fb_event | 盡頭的終點 | NO | None | 70000 |
| 1030 | k5fa_event | 母水晶 | NO | None | 69985 |
| 1050 | m5d4 | 阿爾扎達爾海底遺跡群 | NO | None | 70065 |
| 1056 | m5d4_event | 阿爾扎達爾海底遺跡群 | NO | None | 70065,70066,70070 |
| 1057 | k5e4 | 所思大書院禁書庫 | NO | None | 70069 |

"authority serves" = `data/territories/served-index.json`; it is None (not served) for all 23 rows without NPC data; only 156 (field) and 351 (indoor) are served and have NPC data. Place names are TerritoryType Column5 -> PlaceName. 1056 and 1027/1029/1030 are `_event` variants of 1050 / 960 / 997 / 995 rows (same names, separate TerritoryType rows). Unblocking value, by quests released: 962 舊薩雷安 (10 quests incl. 69987), 956 迷津 (11), 960 天外天垓 (13), 957 薩維奈島, 961 厄爾庇斯.

## 5. Exactly what was run

- Builder: `build_xew3.py D:/Download/remake <scratch>` with `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`; asserts name, level, previous quests, order key, issuer/target names against the Quest/ENpcResident sheets, the inMsq equality and the served capability set.
- Checker on the staged tree (XEW3_ROOT = repo, XEW3_DIR = scratch stage): `check_x_ew_3: 0 failures, 8 selftests caught` (8 planted mutations: name, level, inertness, blocked quest registered, slice ids, issuer name, unserved-territory claim, draft inertness).
- Patch from the stage tree via `make_patch.py` (LF, no BOM); `git apply --check` passed.
- Not run: .NET (no code), game, servers, ports.

## 6. Overlaps

No `register.json` under work/e27/lanes or data/original-client/quests/e27-* names a slice-3 id (grep for 69971, 70070, 69990: none). x-ew-2 (slice 2) uses the same convention and builder; x-ew-1 has only a builder. Codex `work/codex/ew-base/definitions` etc. were not consumed as values.

## 7. OPEN items and the shortest live measurement

1. Scene dispatch (26 quests complete=false, 6 inferred-order, incl. every draft except 70062): in the client on the local server with the previous quest granted as a test grant, record which scene id plays for each (actor, sequence), including cutscene scenes.
2. NPC data for 23 territories (section 4). Needs the existing territory/NPC pipeline; not run.
3. Closed capabilities: eobj-interact (31 quests, many area markers only), event-enemies (4), quest-battle (69975 QB 5049, 70000 QB 5047, ids missing from the QuestBattle sheet), instance-duty (CFC 787, 786, 790, 792, 796, 844).
4. 70062 reachability: needs 70000 first (duty + QB), so a trial needs a test grant of 70000. External prerequisite 69602 is recorded in `register.json` orderCheck.
5. 70062 draft scene dispatch was `structure` basis only; client behaviour unmeasured.
6. The checker verifies EObj-type issuer/receiver ids only by id range and non-empty name (EObj name sheet not cross-read).
