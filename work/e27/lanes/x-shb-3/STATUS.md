# E27 lane x-shb-3: Shadowbringers main story 5.0-5.55, slice 3 of 4 (positions 80-118)

Engineering data only. Nothing was played in the original client; no game, server or listener was started, nothing built, no git write. Labels: MEASURED (file or sheet row, command output), INFERRED, OPEN.

## Result

- Slice 3 = **39 quests, 69157 我在這裡沉睡 (position 80) to 69298 回家的路 (position 118)** of the 157-quest Shadowbringers main story (slices 40/39/39/39; slice 2 ends at 69156, slice 4 starts after 69298).
- **0 registered, 39 OPEN** (each with exact blockers in `register.json` `notRegistered`, re-derived by the checker). **0 draft definitions**: every quest touches a territory with no NPC data.
  - 39/39 touch a territory without `data/original-client/npcs/<id>.json` (22 TerritoryType rows below; only 156 摩杜納 and 351 石之家 have data).
  - 30 need a closed capability (eobj-interact 29, event-enemies 3, quest-battle 3, instance-duty 4, emote 1; counts overlap).
  - 31 have a scene dispatch that scene-map.json does not determine (22 complete=false, 9 inferred-order only).
  - **9 quests need only served capabilities** (talk / hand-over / cutscene): 69158, 69172, 69173, 69180, 69182, 69209, 69217, 69297, 69298. 69158 (speaker-join) and 69298 (structure) have a complete, non-inferred scene map, so **only territory data blocks them** (`onlyTerritoryBlocked`): 69158 needs 815 安穆・艾蘭 + 819 水晶都; 69298 needs 621 基拉巴尼亞湖區 + 844 觀星室. The other 7 also have scene-dispatch gaps.
- Duties/battles (MEASURED, quest projection): IC 69 避暑離宮馬利卡大井 (69157), IC 70 偽造天界格魯格火山 + IC 20064 無瑕靈君殲滅戰 (69179), IC 67 終末幻想亞馬烏羅提 + IC 20066 黑迪斯殲滅戰 (69190), IC 73 魔法宮殿宇宙宮 (69210); QB 191 (69167, t863), QB 192 (69174, t864), QB 5035 (69218, **no QuestBattle sheet row with that id**; OPEN).
- Overlap with other lanes: none (checker scans every other lane register.json for slice ids; slices are disjoint by construction). Codex `work/codex/shb-base` used only as a clue (listed quest ids appear in quest-status.json; no value taken from it).

## Order and slice

- Order (MEASURED): Quest sheet rows with Expansion=3 and JournalGenre 8/9/10 that have a ScenarioTree row, sorted by (ScenarioTree.Column6, row id); 157 quests (checker asserts the count and the Quest.exh hash pinned in tools/story/tc-layout.json). Same method as work/e26/plan/msq-c.md and the other x-* lanes. Split `divmod(157,4)` = 40,39,39,39 (INFERRED convention shared with x-shb-2). Each quest's previous list, name, level, issuer/receiver names and order key are re-read from the sheets by the checker.

## Delivered

`0001-e27-x-shb-3.patch` (NEW files only, `git apply --check` from repo root at HEAD f353b0fe: OK):
- `data/original-client/quests/e27-x-shb-3/register.json` (inert) and `inventory.json` (per quest: id, TC name, level, previous, issuer/receiver placements, step kinds and targets, territories, script kinds, cutscene ids, items, rewards, scene-map facts, capabilities, blockers).
- `tools/original-client/quests/e27_x_shb_3/check.py` (read-only, exit 0 = ok) and `test_check.py` (28 checks, 18 negative mutations on temp copies).
- Lane folder extra (not in patch): `build_xshb3.py <repo> <out>` regenerates everything from repo data.

Switches: none. No hooks, no HOOKS.md. The folder is inert until an integrator reads it; checker verifies no code under src/, tools/ or work/original-client-run names `e27-x-shb-3`. Flags registered/enabled/live = false.

## Ran (all read-only, scratch outside repo)

`build_xshb3.py` -> scratch; patch built there; `git apply --check` on repo (OK); applied to an empty scratch repo and ran `check.py` (0 problems) and `test_check.py` (28 passed) against the real repo. Python = venv -I -B -X utf8.

## Capability / rule used

Served set (MEASURED, src/Reimagined.Runs/ClientQuests.cs FrontServedCapabilities): guild-join, scene-zone-move, hand-over, cutscene. A quest is registrable only if every touched territory has NPC data, all capabilities are served, and scene-map.json is complete with a basis other than inferred-order. Capabilities are INFERRED from script facts (kill todo -> event-enemies, EObj/area target -> eobj-interact, ToDo text 情感動作 -> emote, QB/IC entries, trade step -> hand-over).

## OPEN / shortest live measurement

- Territory NPC data for the 20 unserved rows below (placements, Level rows). Shortest: server-side extraction of ENpc/EObj instances for 815 + 819 unlocks 69158 immediately (then needs a live run to confirm the scene plays).
- Scene dispatch for 22 quests (scene-map complete=false) and 9 inferred-order: needs one live play of the quest with scene logging per actor/seq.
- Closed capabilities (eobj-interact, event-enemies, quest-battle, instance-duty, emote) per quest in the table.
- QB 5035 (69218) missing from the QuestBattle sheet.

## Per-quest inventory (`*` = territory has no NPC data; seq 255 = report; `area` = Level type 51 marker counted as eobj-interact)

| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 80 | 69157 | 我在這裡沉睡 | 77 | 69156 | 琳 -> 阿莉塞; 指定地點(EObj) / 阿莉塞 | 815*,836* | 1:interact-eobj 2:area 3:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 69 | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 81 | 69158 | 痛在拯救之後 | 77 | 69157 | 琳 -> 懸掛公館的管理員; 雅・修朵拉 / 懸掛公館的管理員 | 815*,819* | 1:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 82 | 69166 | 決戰珂露西亞島 | 77 | 69158 | 懸掛公館的管理員 -> 桑克瑞德; 阿爾菲諾 / (BNpcBase) / (BNpcBase) / 桑克瑞德 | 814*,819*,844* | 1:area 2:talk 3:area+kill 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 83 | 69167 | 謊言的泡沫 | 77 | 69166 | 尤里安傑 -> 桑克瑞德; 阿爾菲諾 / 阿爾菲諾 / 桑克瑞德 | 814*,820*,863* | 1:talk 2:area+talk 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 191 | complete/speaker-join | territory-not-served,unserved-capability |
| 84 | 69168 | 樂園之夢已成昨日 | 77 | 69167 | 桑克瑞德 -> 琳; 索里奇 / 美麗的自由民 / 紳士的自由民 / 琳 | 820* | 1:area 2:talk 3:area 4:talk 5:area 6:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 85 | 69169 | 大升降機 | 78 | 69168 | 阿爾菲諾 -> 尤里安傑; 尤里安傑 / 歐比斯 / 歐比斯 / 尤里安傑 | 814*,820* | 1:talk 2:talk 3:area 4:talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 86 | 69170 | 高處所見之景 | 78 | 69169 | 尤里安傑 -> 阿爾菲諾; 指定地點(EObj) / 阿爾菲諾 / 阿莉塞 / 指定地點(EObj) / 阿爾菲諾 | 814* | 1:interact-eobj 2:talk 3:talk 4:interact-eobj 5:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 87 | 69171 | 迅速通行 | 78 | 69170 | 阿莉塞 -> 阿莉塞; 阿莉塞 / (BNpcBase) / (BNpcBase) / (BNpcBase) / 阿莉塞 / 阿莉塞 | 814* | 1:talk 2:area+kill 3:area+kill 4:talk 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 88 | 69172 | 理想終將鑿穿難題 | 78 | 69171 | 阿莉塞 -> 特里斯特爾; 采・努茲 / 杜麗雅・采 / 特里斯特爾 | 814* | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 89 | 69173 | 特爾找碴大作戰 | 78 | 69172 | 特里斯特爾 -> 扎莫特; 水晶公 / 扎莫特 / 負責見證的矮人 / 負責見證的矮人 / 扎莫特 | 814* | 1:talk 2:talk 3:talk 4:talk 255:talk | - (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 90 | 69174 | 前往採礦之路 | 78 | 69173 | 扎莫特 -> 扣魯特; 扣魯特 / 扣魯特 | 814*,864* | 1:talk 255:talk | quest-battle (quest-battle) | QB 192 | complete/speaker-join | territory-not-served,unserved-capability |
| 91 | 69175 | 侏儒煙囪 | 78 | 69174 | 扣魯特 -> 水晶公; 水晶公 / 水晶公 / 水晶公 / 水晶公 | 814* | 1:talk 2:talk 3:area+standby+talk 255:talk | eobj-interact (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 92 | 69176 | 希望萌芽 | 78 | 69175 | 水晶公 -> 阿莉塞; 扎莫特 / 阿莉塞 / 阿莉塞 | 814* | 1:talk 2:talk 3:area 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 93 | 69177 | 最後的準備 | 78 | 69176 | 阿爾菲諾 -> 采・努茲; 雅・修朵拉 / 雅・修朵拉 / 似曾相識的翡翠(EObj) / 采・努茲 | 814* | 1:talk 2:talk 3:interact-eobj 255:talk | eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 94 | 69178 | 覺醒時分 | 78 | 69177 | 采・努茲 -> 水晶公; 杜麗雅・采 / 水晶公 | 814* | 1:talk 2:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 95 | 69179 | 熄滅最後的光 | 79 | 69178 | 采・努茲 -> 琳; 水晶公 / 雅・修朵拉 / 琳 | 814*,819*,822*,846*,880* | 1:talk 2:talk 3:area 4:area 5:area 255:standby+talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 70; IC 20064 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 96 | 69180 | 舞臺上最悲慘的演員 | 79 | 69179 | 懸掛公館的管理員 -> 卡特莉絲; 布拉基 / 謝薩米爾 / 莫倫 / 卡特莉絲 | 819* | 1:talk 2:talk 3:talk 255:talk | - (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 97 | 69181 | 在他的庭院中 | 79 | 69180 | 卡特莉絲 -> 萊楠; 指定地點(EObj) / 萊楠 | 813*,819* | 1:interact-eobj 2:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 98 | 69182 | 永不消失的希望之歌 | 79 | 69181 | 萊楠 -> 尤里安傑; 衛兵團的守衛 / 萊楠 / 新手阿馬羅馴養人 / 尤里安傑 | 813*,819* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 99 | 69183 | 前往狂風呼嘯的大海 | 79 | 69182 | 尤里安傑 -> 尤里安傑; 尤里安傑 / 尤里安傑 / 尤里安傑 | 813*,818*,819* | 1:talk 2:area 3:talk 4:area 255:standby+talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 100 | 69184 | 海底之人 | 79 | 69183 | 桑克瑞德 -> 帕烏嘶・澳恩; 鰭人族的青年 / 阿爾菲諾 / (BNpcBase) / 帕烏嘶・澳恩 | 818* | 1:area 2:talk 3:talk 4:area 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 101 | 69185 | 他們的都城 | 79 | 69184 | 雅・修朵拉 -> 雅・修朵拉; 雅・修朵拉 / 指定地點(EObj) / 遺跡外牆(EObj) / 雅・修朵拉 / 雅・修朵拉 | 818* | 1:talk 2:interact-eobj 3:talk 4:area 255:talk | eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 102 | 69186 | 光輝不滅 | 79 | 69185 | 雅・修朵拉 -> 蓋雷諾爾特; 帕烏嘶・澳恩 / 蓋雷諾爾特 / 蓋雷諾爾特 | 818* | 1:talk 2:area 3:talk 255:talk | emote,eobj-interact (emote,eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 103 | 69187 | 點燈之地 | 80 | 69186 | 蓋雷諾爾特 -> 雅・修朵拉; 托爾嘶・淵斯 / 負責指路的鰭人族 / 負責指路的鰭人族 / 尤里安傑 / 阿爾菲諾 / 阿莉塞 / 阿莉塞 / 雅・修朵拉 | 818* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:talk 7:talk 8:area 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 104 | 69188 | 一個世界的末日 | 80 | 69187 | 阿莉塞 -> 阿爾菲諾; 阿莉塞 / 移動到一層(EObj) / 移動到一層(EObj) / 阿爾菲諾 / 移動到一層(EObj) | 818* | 1:area 2:interact-eobj+talk 3:area+interact-eobj+standby 255:interact-eobj+talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 105 | 69189 | 那個人的結局 | 80 | 69188 | 阿爾菲諾 -> 桑克瑞德; 人民行政局接待員 / 指定地點(EObj) / 人民行政局接待員 / 人民秘書局接待員 / 空座位(EObj) / 人民秘書局接待員 / 桑克瑞德 | 818* | 1:talk 2:interact-eobj 3:talk 4:talk 5:interact-eobj 6:talk 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 106 | 69190 | 漆黑反叛者 | 80 | 69189 | 阿莉塞 -> 塔塔露; 阿爾菲諾 / 尤里安傑 / 雅・修朵拉 / 桑克瑞德 / 琳 / 水晶公 / 塔塔露 | 351,818*,838*,842*,844*,847*,881* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:area 7:area 8:area 9:area 10:area 11:talk 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 67; IC 20066 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 107 | 69209 | 生命力的波動 | 80 | 69190 | 塔塔露 -> 水晶公; 芙・拉敏 / 塔塔露 / 水晶公 | 156,351,844* | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 108 | 69210 | 住在宮殿的隱者 | 80 | 69209 | 水晶公 -> 阿爾菲諾; 水晶公 / 阿爾菲諾 | 813*,844*,884* | 1:talk 2:area 3:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 73 | complete/speaker-join | territory-not-served,unserved-capability |
| 109 | 69211 | 拜克・拉各的見解 | 80 | 69210 | 阿爾菲諾 -> 拜克・拉各; 拜克・拉各 / 拜克・拉各 / 波因 / 托登 / 帕尼爾 / 拜克・拉各 | 813*,815*,844* | 1:area 2:talk 3:talk 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 110 | 69212 | 治癒靈魂 | 80 | 69211 | 拜克・拉各 -> 阿莉塞; 拜克・拉各 / 瑪格努斯 / (BNpcBase) / 拜克・拉各 / 阿莉塞 | 815* | 1:talk 2:talk 3:area+kill 4:talk 255:talk | cutscene,eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 111 | 69213 | 杜麗雅夫人的請求 | 80 | 69212 | 凱・希爾 -> 杜麗雅・采; 阿爾菲諾 | 815*,820* | 1:talk 255:area | cutscene,eobj-interact (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 112 | 69214 | 尋找采・努茲 | 80 | 69213 | 阿爾菲諾 -> 阿爾菲諾; 阿爾菲諾 | 820* | 1:area 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 113 | 69215 | 為了人們 | 80 | 69214 | 阿爾菲諾 -> 采・努茲; 阿爾菲諾 / 特里斯特爾 / 采・努茲 | 814*,820* | 1:area 2:talk 3:area 4:talk 5:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 114 | 69216 | 獲取塔羅斯 | 80 | 69215 | 采・努茲 -> 萊恩登; 采・努茲 / 指定地點(EObj) / 采・努茲 / 萊恩登 | 814* | 1:talk 2:interact-eobj 3:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 115 | 69217 | 邁向未來 | 80 | 69216 | 采・努茲 -> 凱・希爾; 查登 / 阿爾菲諾 / 凱・希爾 | 814*,820* | 1:talk 2:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 116 | 69218 | 純白誓約、漆黑密約 | 80 | 69217 | 阿爾菲諾 -> 塔塔露; 水晶公 / 塔塔露 / 塔塔露 | 351,820*,844*,893* | 1:talk 2:talk 3:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5035 | complete/speaker-join | territory-not-served,unserved-capability |
| 117 | 69297 | 新的威脅 | 80 | 69218 | 可露兒 -> 可露兒; 馬克西馬 / 可露兒 | 351,621* | 1:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 118 | 69298 | 回家的路 | 80 | 69297 | 可露兒 -> 水晶公; 水晶公 | 621*,844* | 255:talk | cutscene (none) | - | complete/structure | territory-not-served |

## Territories (TerritoryType rows touched; all rows marked NO are the server-not-serving blocker for this slice)

| TerritoryType | bg | place name (TerritoryType Column5 -> PlaceName) | NPC data | authority serves | used by |
|---|---|---|---|---|---|
| 156 | l1f1 | 摩杜納 | yes | field | 69209 |
| 351 | l1e1 | 石之家 | yes | indoor | 69190,69209,69218,69297 |
| 621 | g3f3 | 基拉巴尼亞湖區 | NO | None | 69297,69298 |
| 813 | n4f1 | 雷克蘭德 | NO | None | 69181,69182,69183,69210,69211 |
| 814 | n4f2 | 珂露西亞島 | NO | None | 69166,69167,69169,69170,69171,69172,69173,69174,69175,69176,69177,69178,69179,69215,69216,69217 |
| 815 | n4f3 | 安穆・艾蘭 | NO | None | 69157,69158,69211,69212,69213 |
| 818 | n4f6 | 黑風海 | NO | None | 69183,69184,69185,69186,69187,69188,69189,69190 |
| 819 | n4t1 | 水晶都 | NO | None | 69158,69166,69179,69180,69181,69182,69183 |
| 820 | n4t2 | 遊末邦 | NO | None | 69167,69168,69169,69213,69214,69215,69217,69218 |
| 822 | n4d5 | 格魯格火山 | NO | None | 69179 |
| 836 | n4d4 | 馬利卡大井 | NO | None | 69157 |
| 838 | n4d6 | 亞馬烏羅提 | NO | None | 69190 |
| 842 | l1e5 | 希爾科斯峽谷 | NO | None | 69190 |
| 844 | n4e1 | 觀星室 | NO | None | 69166,69190,69209,69210,69211,69218,69298 |
| 846 | n4fb | 完璧王座 | NO | None | 69179 |
| 847 | n4fc | 末日亞馬烏羅提 | NO | None | 69190 |
| 863 | e0203 | 遊末邦 | NO | None | 69167 |
| 864 | e0204 | 珂露西亞島 | NO | None | 69174 |
| 880 | n4fb_event | 完璧王座 | NO | None | 69179 |
| 881 | n4fc_event | 末日亞馬烏羅提 | NO | None | 69190 |
| 884 | n4d9 | 宇宙宮 | NO | None | 69210 |
| 893 | ec018 | 帝都魔導城 | NO | None | 69218 |
