# E27 lane x-shb-4: Shadowbringers main story 5.0-5.55, slice 4 of 4 (positions 119-157)

Engineering data only. Nothing was played in the original client. No game, server or listener was started, nothing was built, no git write was made. Labels: MEASURED (file or sheet row, command output), INFERRED, OPEN.

## Result

- Slice 4 = **39 quests, 69299 萊楠的委託 (position 119) to 69602 死鬥至黎明 (position 157)** of the 157-quest Shadowbringers main story (all Lv80; journals: positions 119-138 = 拂曉回歸, JournalGenre 9, 20 quests; positions 139-157 = 末日序曲, JournalGenre 10, 19 quests; no genre 8 in this slice).
- **3 quests resolved (static criteria only): 69546 找回你的心, 69549 代理首領希卡爾多, 69550 子彈穿透激浪**. **36 OPEN**, each with an exact blocker in `register.json` `notRegistered`, re-derived by the checker.
- The 3 resolved quests have NPC data for every territory (128, 129, 135, 198, 351), no closed capability, and a complete non-inferred (speaker-join) scene map. Only served capability needed: cutscene. They carry **caveats** (register.json `caveats`): script kinds beyond the served set (69546 `menu`, 69549 `spawn` plus one step mapped to 5 scenes, 69550 `yes_no`). They are **not reachable through the normal chain**: previous quests 69545 / 69548 are blocked; only 69550 follows a resolved quest (69549). Test grants needed.
- Definition files are in the **e27 draft schema, not the definitions-e25d schema** (same convention as x-hw-3 / x-sb-4 / x-shb-2). The e25d builder is ARR-specific; nothing here was converted to playable.json shape. All flags `registered/enabled/live = false`.
- 35 of 39 quests need a territory without NPC data (26 territories, section 3). Closed capabilities: eobj-interact 23, instance-duty 5, quest-battle 4, event-enemies 2.

## 1. Order and slice

- **Order (MEASURED):** Quest sheet rows with Expansion=3 and JournalGenre 8, 9, 10 that have a ScenarioTree row, sorted by (ScenarioTree.Column6, row id): 157 quests. Same method as work/e26/plan/msq-c.md and lanes x-shb-2 / x-hw-3. Quest.exh hash pinned in `tools/story/tc-layout.json`; checker re-reads the sheets.
- **Split (INFERRED convention, as x-hw-3 / x-shb-2):** `divmod(157, 4)` gives sizes 40, 39, 39, 39; slice 4 = positions 119-157. Previous slice last = 69298 (position 118). Slice 4 ends the 5.55 chain (last quest 69602).
- Codex `work/codex/shb-base` and lanes xrev-漆黑-a/b were read as clues only (candidate class cross-check is stored per quest as `clueCandidateClass` in inventory.json; no value was taken). Every name, level, previous-quest id, NPC name and territory was re-read from the Quest / ENpcResident / TerritoryType / PlaceName sheets by the checker.

## 2. Files

| file | purpose |
|---|---|
| `0001-e27-x-shb-4.patch` | new files only (7), `git apply --check` from repo root passes |
| `data/original-client/quests/e27-x-shb-4/register.json` | inert register: slice, served capabilities, quests (3), caveats, notRegistered (36) with blockers, territories table |
| `data/original-client/quests/e27-x-shb-4/inventory.json` | full per-quest inventory |
| `data/original-client/quests/e27-x-shb-4/{69546,69549,69550}.json` | definition drafts (e27 draft schema) for the 3 resolved quests, with `e27.previousChain` |
| `tools/original-client/quests/e27_x_shb_4/check.py`, `test_check.py` | read-only checker, mutation tests |
| `build_xshb4.py` (lane folder, not in patch) | generator, adapted from x-shb-2: `python -I -B -X utf8 build_xshb4.py <repo> <out>` |

**Switches / inertness:** no switch; nothing reads `e27-x-shb-4` (checker greps src/*.cs, tools, work/original-client-run for the name). No hooks, so no HOOKS.md. To use the 3 quests an integrator would have to convert them to the definitions-e25d schema, register them and add test grants for the chain.

## 3. Territories not served by our server (no file in data/original-client/npcs)

(`territories.md` table: TerritoryType, bg, place name via TerritoryType Column5 -> PlaceName, NPC data yes/NO, authority = data/territories/served-index.json `served`, used by.) 26 of 40 territories have no NPC data; 180 拉諾西亞外地 has NPC data but served-index says None (only 69551/69552 use it).

| TerritoryType | bg | place name (TerritoryType Column5 -> PlaceName) | NPC data | authority serves | used by |
|---|---|---|---|---|---|
| 128 | s1t1 | 利姆薩・羅敏薩上層甲板 | yes | town | 69546,69547,69548 |
| 129 | s1t2 | 利姆薩・羅敏薩下層甲板 | yes | town | 69548,69549,69551 |
| 130 | w1t1 | 烏爾達哈現世回廊 | yes | town | 69598,69599 |
| 131 | w1t2 | 烏爾達哈來生回廊 | yes | town | 69599 |
| 132 | f1t1 | 格里達尼亞新街 | yes | town | 69602 |
| 133 | f1t2 | 格里達尼亞舊街 | yes | town | 69601 |
| 135 | s1f2 | 拉諾西亞低地 | yes | field | 69549,69550 |
| 152 | f1f2 | 黑衣森林東部林區 | yes | field | 69601 |
| 156 | l1f1 | 摩杜納 | yes | field | 69310,69543 |
| 180 | s1f6 | 拉諾西亞外地 | yes | None | 69551,69552 |
| 198 | s1e4 | 提督室 | yes | indoor | 69550,69551 |
| 205 | f1e5 | 芙蓉圓桌 | yes | indoor | 69601,69602 |
| 351 | l1e1 | 石之家 | yes | indoor | 69309,69310,69318,69543,69545,69546,69552,69594,69599,69600,69602 |
| 399 | d2f2 | 德拉瓦尼亞河谷地 | NO | None | 69547,69548 |
| 402 | a2f2 | 魔大陸阿濟茲拉 | NO | None | 69543,69544,69545,69595,69596,69597,69598 |
| 418 | r2t1 | 伊修加爾德下層 | yes | town | 69545,69595 |
| 419 | r2t2 | 伊修加爾德上層 | NO | town | 69545,69595 |
| 463 | d2e3 | 瑪托雅的洞穴 | NO | None | 69547 |
| 612 | g3f1 | 基拉巴尼亞邊區 | NO | None | 69600,69601 |
| 621 | g3f3 | 基拉巴尼亞湖區 | NO | None | 69552,69594,69595,69600 |
| 813 | n4f1 | 雷克蘭德 | NO | None | 69299,69300,69304,69305,69308,69313 |
| 814 | n4f2 | 珂露西亞島 | NO | None | 69305,69306,69311,69312,69313 |
| 815 | n4f3 | 安穆・艾蘭 | NO | None | 69315,69317 |
| 816 | n4f4 | 伊爾美格 | NO | None | 69316,69317 |
| 817 | n4f5 | 拉凱提卡大森林 | NO | None | 69301,69302,69303,69317 |
| 818 | n4f6 | 黑風海 | NO | None | 69303,69304,69311,69312 |
| 819 | n4t1 | 水晶都 | NO | None | 69299,69300,69306,69307,69308,69309,69310,69311,69313,69314,69315,69317,69318 |
| 820 | n4t2 | 遊末邦 | NO | None | 69313,69315,69316 |
| 844 | n4e1 | 觀星室 | NO | None | 69299,69300,69301,69306,69310,69318 |
| 898 | n4da | 阿尼德羅追憶館 | NO | None | 69305 |
| 914 | ec021 | 試煉前室 | NO | None | 69301 |
| 916 | n4db | 漆黑決戰諾弗蘭特 | NO | None | 69313 |
| 918 | n4da_event | 阿尼德羅追憶館 | NO | None | 69305,69311 |
| 922 | n4ff | 始皇寶座 | NO | None | 69314 |
| 931 | n4ff_event | 始皇寶座 | NO | None | 69314 |
| 932 | ec024 | 黑風海 | NO | None | 69311 |
| 933 | d4d1 | 瑪托雅工作室 | NO | None | 69547 |
| 938 | w4d1 | 帕戈爾贊 | NO | None | 69598 |
| 954 | ec025 | 歐・葛莫羅火口神殿 | NO | None | 69551 |
| 977 | ec027 | 加爾提諾平原周邊遺跡群 | NO | None | 69602 |

## 4. Duties, quest battles, instances (MEASURED from Quest sheet instruction columns / ContentFinderCondition / InstanceContent)

| quest | what |
|---|---|
| 69305 潛入更深處 | IC 74 = CFC 714 黑風海底阿尼德羅追憶館 (迷宮挑戰, Lv80, territory 898, boss BNpcBase 9264) |
| 69313 異界強者 | IC 75 = CFC 737 漆黑決戰諾弗蘭特 (迷宮挑戰, Lv80, territory 916) |
| 69314 起始與終結之光 | IC 20071 = CFC 738 光之戰士殲滅戰 (討伐殲滅戰, Lv80, territory 922 始皇寶座) |
| 69547 師徒情深 | IC 76 = CFC 746 魔術工坊瑪托雅工作室 (迷宮挑戰, Lv80, territory 933) |
| 69598 戰火燎原 | IC 77 = CFC 777 黃金平原帕戈爾贊草原 (迷宮挑戰, Lv80, territory 938) |
| 69301 / 69311 / 69551 / 69602 | quest battle ids 5038 / 5041 / 5042 / 5044: **no QuestBattle sheet row with that id** (OPEN, ids unresolved, not invented) |

## 5. Per-quest inventory

Columns: position, quest id, TC name, level, previous, NPCs (issuer -> receiver; step targets), territories (* = no NPC data), steps (seq:kinds; 255 = turn-in), capabilities (closed ones in parentheses), duties/QB, scene map (complete/basis; open = complete=false), blocker kinds. Full detail in `inventory.json`.

| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 119 | 69299 | 萊楠的委託 | 80 | 69298 | 阿爾菲諾 -> 萊楠; 萊楠 / 萊楠 / 衛兵團的斥候 / 萊楠 | 813*,819*,844* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 120 | 69300 | 直面真相 | 80 | 69299 | 萊楠 -> 阿爾菲諾; 阿爾菲諾 / 布拉基 / 謝薩米爾 / 莫倫 / 卡特莉絲 / 格林納德 / 阿爾菲諾 | 813*,819*,844* | 1:talk 2:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 121 | 69301 | 英雄無法安息 | 80 | 69300 | 水晶公 -> 奧梅; 奧梅 / 奧梅 / 奧梅 | 817*,844*,914* | 1:talk 2:talk 3:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5038 | complete/speaker-join | territory-not-served,unserved-capability |
| 122 | 69302 | 一位老朋友 | 80 | 69301 | 雅・修朵拉 -> 桑克瑞德; 魯納爾 / 奧斯吉爾 / 雅・修朵拉 / 桑克瑞德 | 817* | 1:talk 2:talk 3:talk 255:talk | cutscene,hand-over (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 123 | 69303 | 鰨沙派的野心 | 80 | 69302 | 雅・修朵拉 -> 托爾嘶・淵斯; 托爾嘶・淵斯 / 托爾嘶・淵斯 | 817*,818* | 1:talk 2:area 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 124 | 69304 | 賢島的故事 | 80 | 69303 | 尤里安傑 -> 桑克瑞德; 尤里安傑 / 尤里安傑 / 尤里安傑 / 桑克瑞德 / 桑克瑞德 | 813*,818* | 1:talk 2:talk 3:area 4:talk 5:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 125 | 69305 | 潛入更深處 | 80 | 69304 | 尤里安傑 -> 雅・修朵拉; 尤里安傑 / 雅・修朵拉 | 813*,814*,898*,918* | 1:talk 2:area 3:area 255:standby+talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 74 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 126 | 69306 | 追憶的凶星 | 80 | 69305 | 尤里安傑 -> 懸掛公館的管理員; 阿爾菲諾 / 塞勒 / 水晶公 / 懸掛公館的管理員 | 814*,819*,844* | 1:area 2:talk 3:talk 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 127 | 69307 | 光之戰士的起源 | 80 | 69306 | 懸掛公館的管理員 -> 謝薩米爾; 莫倫 / 利琦・佻 / 謝薩米爾 / 格瑞希娜 / 利琦・佻 / 謝薩米爾 | 819* | 1:talk 2:talk 3:talk 4:talk 5:area 6:talk 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 128 | 69308 | 英雄志向 | 80 | 69307 | 艾爾維爾 -> 水晶公; 阿莉塞 / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 琳 / 指定地點(EObj) / 水晶公 | 813*,819* | 1:talk 2:area+kill 3:talk 4:interact-eobj 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 129 | 69309 | 逐漸消逝的生命 | 80 | 69308 | 琳 -> 可露兒; 桑克瑞德 / 塔塔露 / 進入未明之間(EObj) / 可露兒 | 351,819* | 1:talk 2:talk 3:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 130 | 69310 | 此方與彼方 | 80 | 69309 | 塔塔露 -> 尤里安傑; 塔塔露 / 水晶公 / 尤里安傑 | 156,351,819*,844* | 1:talk 2:talk 255:talk | cutscene,hand-over (none) | - | complete/speaker-join | territory-not-served |
| 131 | 69311 | 褪色的記憶 | 80 | 69310 | 桑克瑞德 -> 雅・修朵拉; 空閒造船師 / 乙太奔流(EObj) / 雅・修朵拉 | 814*,818*,819*,918*,932* | 1:talk 2:area 3:interact-eobj+standby 4:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5041 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 132 | 69312 | 黃道航行 | 80 | 69311 | 從未見過的水晶 -> 雅・修朵拉; 刻著星座的水晶(EObj) / 最後的水晶(EObj) / 雅・修朵拉 | 814*,818* | 1:interact-eobj 2:area 3:area 4:area 5:area 6:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 133 | 69313 | 異界強者 | 80 | 69312 | 雅・修朵拉 -> 水晶公; 雅・修朵拉 / 采・努茲 / 水晶公 / 表情緊張的衛兵 / 水晶公 | 813*,814*,819*,820*,916* | 1:talk 2:talk 3:area 4:area 5:talk 6:talk 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 75 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 134 | 69314 | 起始與終結之光 | 80 | 69313 | 水晶公 -> 琳; 琳 | 819*,922*,931* | 1:area 2:area 3:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 20071 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 135 | 69315 | 舞臺落幕之後 | 80 | 69314 | 雅・修朵拉 -> 阿爾菲諾; 阿莉塞 / 阿莉塞 / 阿莉塞 / 阿爾菲諾 | 815*,819*,820* | 1:talk 2:talk 3:area 4:talk 5:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 136 | 69316 | 冒險仍將繼續 | 80 | 69315 | 阿爾菲諾 -> 尤里安傑; 尤里安傑 / 賽特 / 尤里安傑 | 816*,820* | 1:talk 2:talk 255:talk | cutscene,hand-over (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 137 | 69317 | 指引你邁向明天的是 | 80 | 69316 | 尤里安傑 -> 桑克瑞德; 雅・修朵拉 / 雅・修朵拉 / 瑪格努斯 / 琳 / 桑克瑞德 | 815*,816*,817*,819* | 1:talk 2:talk 3:talk 4:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 138 | 69318 | 水晶的殘光 | 80 | 69317 | 琳 -> 古・拉哈・提亞; 拜克・拉各 / 古・拉哈・提亞 | 351,819*,844* | 1:standby+talk 2:area 255:standby+talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 139 | 69543 | 阿莉塞的心願 | 80 | 69318 | 可露兒 -> 阿莉塞; 阿莉塞 / 塔塔露 / 阿莉塞 | 156,351,402* | 1:talk 2:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 140 | 69544 | 亞拉戈文明研究者 | 80 | 69543 | 古・拉哈・提亞 -> 古・拉哈・提亞; 古・拉哈・提亞 / 古・拉哈・提亞 / (BNpcBase) / (BNpcBase) / (BNpcBase) / 雷氣積污(EObj) / 古・拉哈・提亞 | 402* | 1:talk 2:talk 3:area+kill 4:interact-eobj 255:talk | cutscene,eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 141 | 69545 | 諾亞的成員們 | 80 | 69544 | 古・拉哈・提亞 -> 機工坊的技師; 古・拉哈・提亞 / 指定地點(EObj) / 希德 / 弗羅梅洛 / 機工坊的技師 | 351,402*,418,419* | 1:talk 2:interact-eobj 3:talk 4:talk 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 142 | 69546 | 找回你的心 | 80 | 69545 | 阿莉塞 -> 阿爾菲諾; 阿莉塞 / 阿爾菲諾 | 128,351 | 1:talk 255:talk | cutscene (none) | - | complete/speaker-join | none |
| 143 | 69547 | 師徒情深 | 80 | 69546 | 雅・修朵拉 -> 阿爾菲諾; 雅・修朵拉 / 瑪托雅 / 翻土工 珀羅・羅格 / 阿爾菲諾 | 128,399*,463*,933* | 1:talk 2:talk 3:talk 4:area 5:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 76 | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 144 | 69548 | 提督的決意 | 80 | 69547 | 阿爾菲諾 -> 阿爾菲諾; 贊特海爾 / 阿爾菲諾 / 卡爾瓦蘭 / 羅絲溫 / 阿爾菲諾 | 128,129,399* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 145 | 69549 | 代理首領希卡爾多 | 80 | 69548 | 阿爾菲諾 -> 阿爾菲諾; 阿爾菲諾 / 阿爾菲諾 | 129,135 | 1:talk 255:talk | cutscene (none) | - | complete/speaker-join | none |
| 146 | 69550 | 子彈穿透激浪 | 80 | 69549 | 阿爾菲諾 -> 梅爾維布; 梅爾維布 / 梅爾維布 | 135,198 | 1:standby+talk 255:standby+talk | cutscene (none) | - | complete/speaker-join | none |
| 147 | 69551 | 威爾布蘭德揚帆起航 | 80 | 69550 | 梅爾維布 -> 梅爾維布; 阿莉塞 / 梅爾維布 / 梅爾維布 | 129,180,198,954* | 1:talk 2:talk 3:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5042 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 148 | 69552 | 另一個未來 | 80 | 69551 | 阿爾菲諾 -> 可露兒; 莉瑟 / 莉瑟 / 可露兒 | 180,351,621* | 1:talk 2:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 149 | 69594 | 踏上旅途的決心 | 80 | 69552 | 阿莉塞 -> 阿雷恩瓦爾德; 尤里安傑 / 阿雷恩瓦爾德 | 351,621* | 1:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 150 | 69595 | 皇都尋龍 | 80 | 69594 | 阿爾菲諾 -> 阿爾菲諾; 阿爾菲諾 / 露琪亞 / 阿莉塞 / 阿爾菲諾 | 402*,418,419*,621* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 151 | 69596 | 哀嘆的提亞馬特 | 80 | 69595 | 艾斯蒂尼安 -> 發出警告的終端; 指定地點(EObj) / 古・拉哈・提亞 / 阿爾菲諾 / 阿爾菲諾 / 發出警告的終端 | 402* | 1:interact-eobj 2:talk 3:talk 4:area 5:talk 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 152 | 69597 | 再度翱翔 | 80 | 69596 | 拘束系統 -> 古・拉哈・提亞; 旗艦島的情報終端(EObj) / 阿莉塞 / 阿莉塞 / 古・拉哈・提亞 | 402* | 1:interact-eobj 2:talk 3:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 153 | 69598 | 戰火燎原 | 80 | 69597 | 古・拉哈・提亞 -> 阿爾菲諾; 桑克瑞德 / 不滅隊飛行員 / 阿爾菲諾 | 130,402*,938* | 1:talk 2:talk 3:area 4:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 77 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 154 | 69599 | 戰爭與犧牲 | 80 | 69598 | 阿爾菲諾 -> 塔塔露; 藥學院的醫師 / 阿爾菲諾 / 阿莉塞 / 塔塔露 | 130,131,351 | 1:talk 2:talk 3:talk 4:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,unserved-capability |
| 155 | 69600 | 以艾奧傑亞之名 | 80 | 69599 | 阿莉塞 -> 里奧爾; 阿拉米格解放軍衛兵 / 阿爾菲諾 / 阿莉塞 / 里奧爾 | 351,612*,621* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 156 | 69601 | 薩雷安來使 | 80 | 69600 | 阿爾菲諾 -> 阿莉塞; 阿莉塞 / 弗里克希奧 / 寂靜的魔道士 / 嘉恩・艾・神納 / 阿莉塞 | 133,152,205,612* | 1:talk 2:talk 3:talk 4:standby+talk 255:standby+talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 157 | 69602 | 死鬥至黎明 | 80 | 69601 | 嘉恩・艾・神納 -> 艾默里克; 阿爾菲諾 / 阿莉塞 / 艾默里克 | 132,205,351,977* | 1:talk 2:talk 3:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5044 | complete/speaker-join | territory-not-served,unserved-capability |

## 6. What was run

- `build_xshb4.py` on HEAD c8be4ac6 (output to scratch outside the repo): "slice 39 registered [69546, 69549, 69550] drafts [69546, 69549, 69550]".
- `check.py` on the generated tree and again on the patch applied into an empty scratch repo: **0 problems**. `test_check.py`: **33 checks passed**. `git apply --check work/e27/lanes/x-shb-4/0001-e27-x-shb-4.patch` from the repo root: passes.
- Not run: .NET (no code added), anything touching the game, servers or ports.

## 7. Overlaps

No other lane register.json (work/e27/lanes/*, data/original-client/quests/e27-*) names a slice quest id (checker info line). Slice 3 (x-shb-3) was not present at write time; its last quest should be 69298.

## 8. OPEN items and the shortest live measurement

1. **26 ShB territories without NPC data** (section 3). Value order: 819 水晶都 (13 quests), 402 魔大陸阿濟茲拉 (7), 813 雷克蘭德 (6), 844 觀星室 (6), 817 (4), 814 (5), 621 (4), 418/419. Run the existing territory/NPC pipeline for them.
2. **Scene dispatch:** open (complete=false) for 24 quests, inferred-order only for 7; only 8 are complete with speaker-join. Shortest: grant the previous quest on the local server and record, per (actor, sequence), which scene the client plays.
3. **The 3 resolved quests:** never played. Open questions: how the front handles script `menu` (69546), `spawn` (69549; its single step maps to scenes 2,3,4,6,8, so which scene plays when is undetermined) and `yes_no` (69550); whether `standby` (69550 steps 1 and 255) is satisfied by talk. Shortest: test-grant 69545/69548 outcomes, accept 69546 in the client and walk through.
4. **Closed capabilities:** eobj-interact (23), instance-duty (5: CFC 714, 737, 738, 746, 777), quest-battle (4, ids 5038/5041/5042/5044 unresolved), event-enemies (2: 69308, 69544).
5. **Patch boundary** (5.0 vs 5.x) INFERRED only; the local data has no patch field. EXP/level ramp (Lv80 cap) not measured.
