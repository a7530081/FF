# E27 lane x-shb-2: Shadowbringers main story 5.0-5.55, slice 2 of 4 (positions 41-79)

Engineering data only. Nothing was played in the original client. No game, server or listener was started, nothing was built, no git write was made. Labels: MEASURED (file or sheet row, command output), INFERRED, OPEN.

## Result in four lines

- Slice 2 = **39 quests, 68855 賽特的朋友 (position 41) to 69156 光之巫女 (position 79)** of the 157-quest Shadowbringers main story (Lv73-77; all tagged version 500 in Codex routes/main.json).
- **0 quests registered, 39 OPEN**, each with an exact blocker in `register.json` `notRegistered`, re-derived by the checker. No definition draft was written because none qualifies (drafts need served territory data).
- **All 39 need NPC data of a territory that is not installed** (11 TerritoryType rows, section 3). 35 also need a closed capability (eobj-interact 34, event-enemies 6, quest-battle 3, instance-duty 2, emote 2). 29 have an undetermined scene dispatch (`complete=false`), 6 only `inferred-order`; only 4 are complete with `speaker-join`.
- **Only one quest waits for territories alone**: 68857 命運再次轉動 (816 伊爾美格, 819 水晶都; scene map complete, no closed capability; it also uses the served cutscene capability).

## 1. Order and slice

- **Order (MEASURED):** Quest sheet rows with Expansion=3 and JournalGenre 8 (漆黑反叛者, 106), 9 (拂曉回歸, 32), 10 (末日序曲, 19) that have a ScenarioTree row, sorted by (ScenarioTree.Column6, row id): 157 quests. Same method as work/e26/plan/msq-c.md and the other expansion lanes (x-hw-3). The checker reads the Quest.exh hash pinned in `tools/story/tc-layout.json`. The list is identical in id order to Codex `work/codex/shb-base/routes/main.json` (157 rows, compared by script; Codex used only as a clue).
- **Split (INFERRED convention, as x-hw-3):** `divmod(157, 4)` gives sizes 40, 39, 39, 39. Slice 2 = positions 41-79, previous slice last = 68854 (position 40), next quest after the slice = 69157 (position 80, which starts the 馬利卡大井 duty chain; slice 3 begins there).
- The chain is linear within the slice (each quest's PreviousQuest is checked against the sheet by check.py).

## 2. Files

| file | purpose |
|---|---|
| `0001-e27-x-shb-2.patch` | new files only; `git apply --check` from repo root passes |
| `data/original-client/quests/e27-x-shb-2/register.json` | inert register (registered/enabled/live = false), quests[] empty, notRegistered with blockers, territories table |
| `data/original-client/quests/e27-x-shb-2/inventory.json` | full per-quest inventory (steps, targets, placements, scene map, rewards, cutscenes, items) |
| `tools/original-client/quests/e27_x_shb_2/check.py`, `test_check.py` | read-only checker and mutation tests |
| `build_xshb2.py` (lane folder, not in the patch) | generator (adapted from x-hw-3's, Expansion=3, genres 8/9/10); `python -I -B -X utf8 build_xshb2.py <repo> <out>` |

**Switches / inertness:** no switch; nothing reads `e27-x-shb-2` (checker verifies no src/*.cs, tools or work/original-client-run code names it). No hooks, so no HOOKS.md. No definition files in the `definitions-e25d` schema were produced: every quest has an unmet precondition, so registering would break the "only already-served" rule.

## 3. Territories not served by our server (TerritoryType rows; no file in data/original-client/npcs, no row in data/territories/served-index.json)

| TerritoryType | bg | place name (TerritoryType Column5 -> PlaceName) | NPC data | authority serves | used by |
|---|---|---|---|---|---|
| 813 | n4f1 | 雷克蘭德 | NO | None | 68858,68859,68860,69142,69143,69144,69145 |
| 815 | n4f3 | 安穆・艾蘭 | NO | None | 69145,69146,69147,69148,69149,69150,69151,69152,69153,69154,69155,69156 |
| 816 | n4f4 | 伊爾美格 | NO | None | 68855,68856,68857 |
| 817 | n4f5 | 拉凱提卡大森林 | NO | None | 68860,68861,68862,68863,68864,68865,68866,68867,68868,68869,68870,68871,68872,68873,68874,68875,68876,68877,68878 |
| 819 | n4t1 | 水晶都 | NO | None | 68857,68858,68878,69142,69144,69145 |
| 823 | n4d3 | 奇坦那神影洞 | NO | None | 68876 |
| 844 | n4e1 | 觀星室 | NO | None | 68858,69145 |
| 845 | n4fa | 妖精王舞場 | NO | None | 68856 |
| 859 | ec012 | 大圖帕薩禮拜堂 | NO | None | 68873 |
| 860 | ec013 | 安穆・艾蘭 | NO | None | 69155 |
| 862 | e0202 | 雷克蘭德 | NO | None | 69142 |

place names via TerritoryType Column5 -> PlaceName (MEASURED, checker re-reads them). Note 815/860 and 813/862 share a place name (field vs. instanced variant).

## 4. Duties, quest battles, instances (MEASURED from Quest sheet instruction columns / QuestBattle / ContentFinderCondition via the projection; same ids as Codex routes/duties.json)

| quest | what | detail |
|---|---|---|
| 68856 美餐一頓 | instance duty IC 20062 = CFC 657 緹坦妮雅殲滅戰 (討伐殲滅戰, Lv73, territory 845 妖精王舞場) | instance-duty closed |
| 68876 奇坦那神影洞 | instance duty IC 66 = CFC 651 文明古跡奇坦那神影洞 (迷宮挑戰, Lv75, territory 823, boss BNpcBase 8233) | instance-duty closed |
| 69142 震動雷克蘭德 | quest battle QB 186 (territory 862 雷克蘭德, linked quest 69142) | quest-battle closed |
| 68873 機關、詛咒、劇毒與…… | quest battle id 5032: **no QuestBattle sheet row with that id** | OPEN: id unresolved (not invented) |
| 69155 廢都拿巴示艾蘭 | quest battle id 5031: **no QuestBattle sheet row with that id** | OPEN: id unresolved |

No solo-instance/trial entries other than those. (Slice-3 start 69157 triggers CFC 656 馬利卡大井: outside this slice.)

## 5. Per-quest inventory

Columns: position, quest id, TC name (Quest sheet), level, previous quest, NPCs (issuer -> receiver; step targets, EObj/BNpc marked), territories (* = no NPC data), steps (seq:kinds), capabilities (closed ones in brackets), duties/QB, scene map (complete/basis; "open" = complete=false), blocker kinds. Full detail (todo texts, placements, rewards, cutscene ids, speaker/scene data) is in `inventory.json`.

| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 41 | 68855 | 賽特的朋友 | 73 | 68854 | 賽特 -> 賽特; 賽特 | 816* | 1:area 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 42 | 68856 | 美餐一頓 | 73 | 68855 | 賽特 -> 尤里安傑; 夢羽城大門(EObj) / 尤里安傑 | 816*,845* | 1:interact-eobj 2:area 3:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 20062 | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 43 | 68857 | 命運再次轉動 | 73 | 68856 | 桑克瑞德 -> 懸掛公館的管理員; 阿莉塞 / 阿莉塞 / 懸掛公館的管理員 | 816*,819* | 1:talk 2:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 44 | 68858 | 各自前行 | 74 | 68857 | 懸掛公館的管理員 -> 尤里安傑; 水晶公 / 尤里安傑 | 813*,819*,844* | 1:area 2:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 45 | 68859 | 光耀之影 | 74 | 68858 | 尤里安傑 -> 尤里安傑; 指定地點(EObj) / 尤里安傑 | 813* | 1:area 2:interact-eobj 255:talk | eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 46 | 68860 | 拉凱提卡大森林 | 74 | 68859 | 尤里安傑 -> 雅・修朵拉; 米爾坎特 / 尤里安傑 / 指定地點(EObj) / 雅・修朵拉 / 雅・修朵拉 / 雅・修朵拉 | 813*,817* | 1:talk 2:area 3:talk 4:interact-eobj 5:talk 6:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 47 | 68861 | 蛇行枝的生活 | 74 | 68860 | 雅・修朵拉 -> 敏菲利亞; 魯納爾 / 魯納爾 / 魯納爾 / 安靜的老婆婆 / 沃恩迪雅 / 奧斯吉爾 / 敏菲利亞 | 817* | 1:talk 2:talk 3:talk 4:talk 255:talk | emote (emote) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 48 | 68862 | 生存之糧 | 74 | 68861 | 魯納爾 -> 艾爾莎貝爾; 敏菲利亞 / 指定地點(EObj) / 敏菲利亞 / 敏菲利亞 / 指定地點(EObj) / 敏菲利亞 / 艾爾莎貝爾 | 817* | 1:talk 2:interact-eobj+talk 3:talk 4:interact-eobj+talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 49 | 68863 | 遺失不遺忘 | 74 | 68862 | 魯納爾 -> 魯納爾; 指定地點(EObj) / (BNpcBase) / 敏菲利亞 / 敏菲利亞 / 魯納爾 | 817* | 1:interact-eobj 2:area+kill 3:talk 4:area 5:talk 255:talk | eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 50 | 68864 | 天上的無光之海 | 74 | 68863 | 魯納爾 -> 雅・修朵拉; 敏菲利亞 / 安靜的老婆婆 / 指定地點(EObj) / 指定地點(EObj) / 雅・修朵拉 | 817* | 1:talk 2:talk 3:interact-eobj 4:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 51 | 68865 | 潛入永暗 | 74 | 68864 | 雅・修朵拉 -> 雅・修朵拉; 雅・修朵拉 / (BNpcBase) / 夜之民的監視員 / 倉儲區(EObj) / (BNpcBase) / 巨型蜂巢(EObj) / (BNpcBase) / (BNpcBase) / 巨型蜂巢(EObj) / 雅・修朵拉 | 817* | 1:talk 2:area+kill 3:talk 4:interact-eobj 5:area+kill 6:interact-eobj 7:area+kill 8:interact-eobj 255:talk | eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 52 | 68866 | 對話往日 | 74 | 68865 | 雅・修朵拉 -> 雅・修朵拉; 雅・修朵拉 / 雅・修朵拉 / 雅・修朵拉 / 指定地點(EObj) / 雅・修朵拉 | 817* | 1:talk 2:talk 3:talk 4:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 53 | 68867 | 問與答 | 74 | 68866 | 雅・修朵拉 -> 尤里安傑; 魯納爾 / 指定地點(EObj) / 尤里安傑 | 817* | 1:talk 2:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 54 | 68868 | 蛇的飲水地 | 74 | 68867 | 尤里安傑 -> 雅・修朵拉; 雅・修朵拉 / 雅・修朵拉 / 雅・修朵拉 / 雅・修朵拉 / 雅・修朵拉 / 雅・修朵拉 | 817* | 1:talk 2:area+standby+talk 3:area+standby+talk 4:area+standby+talk 5:area+standby+talk 255:talk | eobj-interact,hand-over (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 55 | 68869 | 伊奇絲瑪雅艾禁林 | 75 | 68868 | 雅・修朵拉 -> 持弓的守護者; 雅・修朵拉 / 指定地點(EObj) / 持弓的守護者 | 817* | 1:talk 2:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 56 | 68870 | 守護者的村子 | 75 | 68869 | 夏梅 -> 奧梅; 奧梅 / 奧梅 | 817* | 1:talk 2:area 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 57 | 68871 | 晨星的引導 | 75 | 68870 | 奧梅 -> 奧梅; 奧梅 / 雅・修朵拉 / 雅・修朵拉 / 雅・修朵拉 / 水蛇的石像(EObj) / 貓的石像(EObj) / 鸚鵡的石像(EObj) / 貓頭鷹的石像(EObj) / 狼犬的石像(EObj) / 猿猴的石像(EObj) / 奧梅 | 817* | 1:talk 2:talk 3:area 4:talk 5:interact-eobj+talk 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 58 | 68872 | 眾神之殿 | 75 | 68871 | 奧梅 -> 奧梅; 奧梅 / 神獸底座(EObj) / 貓頭鷹的石像(EObj) / 奧梅 | 817* | 1:talk 2:area 3:interact-eobj 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 59 | 68873 | 機關、詛咒、劇毒與…… | 75 | 68872 | 奧梅 -> 桑克瑞德; 雅・修朵拉 / 桑克瑞德 | 817*,859* | 1:talk 2:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5032 | complete/speaker-join | territory-not-served,unserved-capability |
| 60 | 68874 | 被魔女保護之物 | 75 | 68873 | 奧梅 -> 尤里安傑; 尤里安傑 / 魯納爾 / 魯納爾 / 魯納爾 / 尤里安傑 | 817* | 1:talk 2:talk 3:talk 4:talk 255:talk | - (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 61 | 68875 | 搖曳的燈火 | 75 | 68874 | 尤里安傑 -> 雅・修朵拉; 愛梅特賽爾克 / 地脈本流(EObj) / 愛梅特賽爾克 / 雅・修朵拉 | 817* | 1:talk 2:area 3:interact-eobj 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 62 | 68876 | 奇坦那神影洞 | 75 | 68875 | 奧梅 -> 雅・修朵拉; 奇坦那神影洞大門(EObj) / 雅・修朵拉 | 817*,823* | 1:interact-eobj 2:area 3:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 66 | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 63 | 68877 | 寧靜 | 75 | 68876 | 雅・修朵拉 -> 魯納爾; 奧梅 / 魯納爾 | 817* | 1:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 64 | 68878 | 向著遠方祈禱 | 76 | 68877 | 雅・修朵拉 -> 懸掛公館的管理員; 雅・修朵拉 / 指定地點(EObj) / 雅・修朵拉 / 懸掛公館的管理員 | 817*,819* | 1:talk 2:interact-eobj 3:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 65 | 69142 | 震動雷克蘭德 | 76 | 68878 | 懸掛公館的管理員 -> 阿莉塞; 指定地點(EObj) / 防衛機關控制裝置(EObj) / 防衛機關控制裝置(EObj) / 阿爾菲諾 / 阿莉塞 | 813*,819*,862* | 1:interact-eobj 2:interact-eobj 3:interact-eobj 4:talk 5:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 186 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 66 | 69143 | 地面冷若冰霜，天空遙不可及 | 76 | 69142 | 阿莉塞 -> 萊楠; - | 813* | 1:area 255:area | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 67 | 69144 | 我能做到的事 | 76 | 69143 | 萊楠 -> 謝薩米爾; 桑克瑞德 / 敏菲利亞 / 謝薩米爾 | 813*,819* | 1:talk 2:area 3:talk 4:area 255:talk | emote,eobj-interact,hand-over (emote,eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 68 | 69145 | 決心藏於心中 | 76 | 69144 | 桑克瑞德 -> 敏菲利亞; 水晶公 / 敏菲利亞 / 指定地點(EObj) / 桑克瑞德 / 哈爾蒂絲 / 敏菲利亞 | 813*,815*,819*,844* | 1:talk 2:talk 3:interact-eobj 4:talk 5:talk 6:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 69 | 69146 | 繁華的痕跡 | 76 | 69145 | 桑克瑞德 -> 桑克瑞德; 桑克瑞德 | 815* | 1:area 2:area 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 70 | 69147 | 重啟礦車 | 76 | 69146 | 稚恩真 -> 桑克瑞德; 桑克瑞德 / 桑克瑞德 / 尤里安傑 / (BNpcBase) / 桑克瑞德 | 815* | 1:talk 2:talk 3:area 4:talk 5:area+kill 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 71 | 69148 | 前往絡尾部落 | 76 | 69147 | 薩夫 -> 敏菲利亞; 薩夫 / 薩夫 / (BNpcBase) / (BNpcBase) / (BNpcBase) / 薩夫 / 薩夫 / 瑪格努斯 / 敏菲利亞 | 815* | 1:talk 2:kill+talk 3:area+kill 4:talk 5:talk 6:talk 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 72 | 69149 | 躍動於枕木之上 | 76 | 69148 | 敏菲利亞 -> 傑瑞克; (BNpcBase) / (BNpcBase) / (BNpcBase) / 傑瑞克 / 傑瑞克 | 815* | 1:area 2:area 3:area 4:area+kill 5:talk 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 73 | 69150 | 如今的塔羅斯 | 76 | 69149 | 傑瑞克 -> 尤里安傑; 修理中的塔羅斯 / (BNpcBase) / 尤里安傑 | 815* | 1:talk 2:area 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 74 | 69151 | 背負著家人的背影 | 76 | 69150 | 傑瑞克 -> 桑克瑞德; 薩夫 / 尤里安傑 | 815* | 1:talk 2:talk 255:area | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 75 | 69152 | 暗中試運 | 77 | 69151 | 桑克瑞德 -> 古斯約恩; 桑克瑞德 / 桑克瑞德 / 桑克瑞德 / 桑克瑞德 / 古斯約恩 | 815* | 1:talk 2:area 3:talk 4:area+standby+talk 5:talk 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 76 | 69153 | 請一定要找到 | 77 | 69152 | 古斯約恩 -> 古斯約恩; 古斯約恩 / 物資存放處(EObj) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 古斯約恩 | 815* | 1:talk 2:interact-eobj 3:area 4:area+kill 255:talk | cutscene,eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 77 | 69154 | 活下去的理由 | 77 | 69153 | 古斯約恩 -> 尤里安傑; 瑪格努斯 / 尤里安傑 / 尤里安傑 | 815* | 1:talk 2:talk 255:talk | cutscene,hand-over (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 78 | 69155 | 廢都拿巴示艾蘭 | 77 | 69154 | 瑪格努斯 -> 敏菲利亞; 敏菲利亞 / 瑪格努斯 / 敏菲利亞 / 瑪格努斯 | 815*,860* | 1:talk 2:talk 3:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5031 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 79 | 69156 | 光之巫女 | 77 | 69155 | 敏菲利亞 -> 桑克瑞德; 指定地點(EObj) | 815* | 1:interact-eobj 2:area 255:area | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |

## 6. What was run

- `build_xshb2.py` on HEAD f353b0fe (output to scratch outside the repo): "slice 39 registered [] drafts []".
- `check.py` on the generated tree and again on the patch applied into an empty scratch repo: **0 problems**. `test_check.py`: **27 checks passed** (mutation tests on a temp copy). Order cross-check against Codex routes/main.json by script: identical.
- Patch built in a scratch `git init` (core.autocrlf=false, LF); `git apply --check work/e27/lanes/x-shb-2/0001-e27-x-shb-2.patch` from the repo root: passes.
- Not run: .NET (no code added), anything touching the game, servers or ports 54994-54996/17480/17431.

## 7. Overlaps

- No register.json under work/e27/lanes or data/original-client/quests/e27-* names any slice quest id (checker info line). The review lane xrev-漆黑-a (REVIEW-FOR-CODEX.md) is about Codex's patches (all `enabled:false`); it was read as a clue only, no value taken. Codex `work/codex/shb-base/routes/{main,duties}.json` were compared (order and duty rows identical); `definitions` proposals were not used (no scene dispatch, untracked).

## 8. OPEN items and the shortest live measurement

1. **No ShB territory is served.** Run the existing territory/NPC pipeline for 816, 819, 817, 813, 815, 862, 860, 844, 845, 859 (823 only for the dungeon) to produce data/original-client/npcs/<id>.json. Order of value: 817 (19 quests), 813 (7), 815 (12), 819 (6), 816 (3, which with 819 unlocks 68857).
2. **Scene dispatch** is open for 29 quests and inferred-order only for 6. Shortest: with the previous quest granted as a test grant on the local server, play each accept NPC / target in the client and record which scene id plays per (actor, sequence).
3. **Closed capabilities:** eobj-interact (34 quests), event-enemies (6), quest-battle (QB 186; ids 5031 and 5032 not in the sheet, so unresolved), instance-duty (CFC 657, 651), emote (2 quests: ToDo text names an emote).
4. **Previous-quest reachability:** nothing in positions 1-40 is served either; any trial needs test grants.
5. **Patch boundary** (5.0 vs 5.1-5.55) is INFERRED only: the local data has no patch field and every slice quest is tagged 500 by Codex.
6. Codex's `clueCandidateClass` per quest is recorded in inventory.json (not used in decisions).
