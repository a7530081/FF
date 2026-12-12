# E27 lane x-shb-1: Shadowbringers main story 5.0-5.55, slice 1 of 4 (positions 1-40)

This lane is engineering data only. Nothing was played in the original client. No game, server or listener was started, nothing was built, and no git write was made.

Labels:
- **MEASURED:** a file:line, a sheet row, or command output.
- **INFERRED:** a conclusion drawn from the data, not observed.
- **OPEN:** needs data that is not local, or a live measurement.

## Result

- **Slice 1** has **40 quests**, from 68815 預感 (position 1, Lv70) to 68854 咆哮響徹天際 (position 40, Lv73), out of the 157-quest Shadowbringers main story. All 40 are 漆黑反叛者 (JournalGenre 8).
- **0 quests are registered and 40 are OPEN.** Each one has its exact blocker in `register.json` `notRegistered`, and the checker re-derives every blocker from the data.
  - **Territory (all 40):** every quest touches at least one of the 12 first-world or instance TerritoryType rows that have no NPC data in `data/original-client/npcs` and no entry in `data/territories/served-index.json` (section 4).
  - **Closed capability (34 quests):** eobj-interact 33, event-enemies 11, emote 2 (68824, 68853), instance-duty 2 (68836, 68848), quest-battle 1 (68841).
  - **Scene dispatch (34 quests):** 26 have `complete=false` in `data/story/msq/scene-map.json`, and 8 are only `inferred-order`.
  - The blocker kinds overlap; the numbers above count quests.
- **6 draft definitions:** 68817, 68826, 68828, 68833, 68835 and 68837 need only served capabilities (cutscene, hand-over or plain talk). They get draft files with `registered:false` and `enabled:false`. They stay closed because of territory, and five of them also because of scene dispatch.
- **1 quest is blocked only by territory:** 68835 下雨之時天空並不知曉 (talk only, scene map `complete`/`speaker-join`). Its territories are 815, 819 and 844. Even there, 阿莉塞 has five candidate scenes (3, 4, 12, 14, 19) and six scenes are unassigned, so the dispatch per sequence is INFERRED, not determined.

## 1. Order and slice

- **Order (MEASURED):** Quest sheet rows with Expansion=3 that have a ScenarioTree row, sorted by (ScenarioTree.Column6, row id). The rows are JournalGenre 8 漆黑反叛者 (106), 9 拂曉回歸 (32) and 10 末日序曲 (19), 157 in all. The Quest.exh hash is pinned in `tools/story/tc-layout.json`, and both builder and checker assert it.
  - This is the same method as msq-c and x-hw-3.
  - The result is identical to Codex's `work/codex/shb-base/routes/main.json` (157 ids, same order). Codex was used as a CLUE for comparison; `codexRouteOrderIdentical: true` is checked against the file.
- **Split (INFERRED convention):** `divmod(157, 4)` gives sizes 40/39/39/39. The first slice takes the remainder, the same rule as x-hw-3 and x-shb-2. x-shb-2's patch starts at position 41 with `previousSliceLast` 68854, which matches.
- **Entry (MEASURED):** 68815's PreviousQuest.0 = 68721. That quest is not in the Expansion=3 set: Quest row 68721 is 英雄輓歌 (Expansion 2, JournalGenre 7 解放戰爭戰後, Lv70; MEASURED). The register records `previousSliceLast: null` and `enteredFrom: 68721`. The next slice starts at 68855.
- **Branches (MEASURED, PreviousQuestJoin = 1 on every row; projection `previousQuestJoinMeaning`):** the chain is not linear.
  - 68827 尋找阿莉塞 requires 68817: the Amh Araeng arm forks after position 3.
  - 68836 靈光衛 requires 68826 + 68835: the Kholusia/Eulmore arm and the Amh Araeng arm join here.
  - 68844 and 68845 require 68842, as 68843 does.
  - 68846 撥開迷霧 requires 68843 + 68844 + 68845.
  - The checker asserts that every previous quest is earlier in the order.
- **Patch boundary:** the sheet has no patch field. All 40 quests carry genre 8 (5.0 body), which is INFERRED from the genre name.

## 2. Delivered files

`0001-e27-x-shb-1.patch` adds 10 NEW files, all under `data/original-client/quests/e27-x-shb-1/`, and modifies nothing.

| File | Content |
|---|---|
| `register.json` | Inert register with these sections:<br>- `slice` (ids, sizes, entry, next, branches, Codex order flag)<br>- `servedCapabilities`<br>- `quests` (empty) and `draftsOnly`<br>- `onlyTerritoryBlocked`<br>- `notRegistered` (40 entries, with blocker kinds and texts)<br>- `territories` (14 rows: bg, place name, NPC-data flag, authority flag, quests) |
| `inventory.json` | Per-quest inventory:<br>- identity: position, id, TC name, level, previous and join<br>- issuer and receiver, with placement and an exact-instance flag<br>- steps: kinds, ToDo text, targets (ENpc names verbatim; BNpcBase ids with role and name status OPEN)<br>- content: territories, cutscenes, items, rewards<br>- instance content, with the CFC row checked and a duty-data-file flag<br>- quest battles, with the QuestBattle back-link checked and a data-file flag<br>- scene-map facts, the Codex clue, capabilities, closed capabilities and blockers |
| `68817.json`, `68826.json`, `68828.json`, `68833.json`, `68835.json`, `68837.json` | Draft definitions:<br>- steps, placements and rewards<br>- per-scene speaker keys, cutscene ids and trade scenes<br>- speaker joins, scene-map candidates and blockers<br>They are not in the definitions-e25d schema and cannot be loaded as a catalog (`registered:false`, `enabled:false`, plus a note) |
| `checker/check.py` | Read-only checker. Arguments: `[repo root [lane folder]]`. Exit 0 = no problem |
| `checker/test_check.py` | Plain-assert tests. Most are negative mutations on a temporary copy of the lane folder |

The checker sits inside the lane data folder, unlike x-hw-3 and x-shb-2, which use `tools/original-client/quests/<lane>/`. This lane's rule allows new files only under the named folder. The default root is `HERE.parents[4]`, which resolves to the repo root from `checker/` (MEASURED). If the integrator moves the checker elsewhere, pass the repo root and lane folder explicitly. The inertness scan would also have to skip the checker's own new location. Nothing in `src/` or `work/original-client-run/` scans `data/original-client/quests` recursively: there are no AllDirectories, rglob or os.walk hits (MEASURED, grep). StoryQuests.cs:182 enumerates `quests/*.json` at the top level only.

Lane-folder extra, not in the patch: `build_xshb1.py <repo> <out>` rebuilds every data file and the two tables below from repo data. It is read-only on the repo. It is adapted from x-hw-3's builder and adds these checks:
- assertions against ContentFinderCondition (Column43 name, Column1 territory, Column3 InstanceContent) and QuestBattle (Column0 = quest)
- enemy-target classification
- the previous-order assertion
- branch and Codex flags

**Switches / inertness:** there is no switch, and the folder is inert until an integrator wires it in. The checker MEASURES that no `.cs` under `src/` and no `.py` under `work/original-client-run/` or `tools/` names `e27-x-shb-1`. There are no hooks, so there is no HOOKS.md.

**Classification rules (with basis):**
- **A quest is registered only when all three hold:**
  - every territory has NPC data;
  - every capability is in `FrontServedCapabilities` (`src/Reimagined.Runs/ClientQuests.cs:105`: guild-join, scene-zone-move, hand-over, cutscene);
  - `scene-map.json` is `complete=true` with a basis other than `inferred-order`.
- **Area marker or `area-target` steps count as eobj-interact (closed).** Basis: every enter-area step in `definitions-e25d.json` carries the eobj-interact capability (MEASURED, 10 steps). `ClientQuests.Interact` (ClientQuests.cs:375-382) needs an EObj target for enter-area, and no served capability covers it. The task's "arrival" is served only through scene-zone-move. This lane does not derive scene-zone-move (OPEN). The served capability would not change any blocker.
- **event-npc is not derived (OPEN).** The e25d rule (`work/e25d/tools/build_playable_e25d.py:209-214,291,300`) sets event-npc when an actor is placed only by a quest Level row and not by `npcs/<T>.json`. None of the slice territories has an npcs file, so the rule cannot be decided yet. Codex's `quest-status.json` labels every slice quest, including all six drafts, with event-npc (CLUE). The capability would become a closed blocker once NPC data exists, if the actors are still missing from it.
- **`standby`:** a listener with role `present-indexed`, for example the issuer standing by during a sequence (`tools/story/build_msq.py:407,444`). It is not an objective and needs no capability.
- **`enemy-target`:** a BNpcBase listener on the ToDo itself, mapped to event-enemies (closed). There are three cases:
  - 68816 ToDo 「和水晶都的乙太之光共鳴」: the listener BNpcBase 133 is doubtful for an aetheryte attunement (INFERRED).
  - 68847 「削弱〔…〕的體力 使用〔…〕將其捕獲」 (BNpcBase 10258).
  - 68850 「從苔菇身上獲取〔…〕」 (BNpcBase 10255).
  The bnpcName of all three is unknown, OPEN.
- **Capabilities are INFERRED from script facts:** cutscene = the quest declares cutscenes; hand-over = a `trade` step in the Lua scenes; emote = the ToDo text names 情感動作; quest-battle and instance-duty = the quest content params.

## 3. Per-quest inventory

Sources: MEASURED from the Quest sheet; NPC names verbatim from ENpcResident; data/story projections. `*` = the territory has no NPC data. Steps are written `seq:kinds`, and seq 255 is the report step. BNpcBase targets carry the base id only. Every enemy name is OPEN: no BNpcName is bound, a base id is never read as a name (xrev-漆黑-a C4), and BNpcBase 133 has 4 captured name candidates and is unresolved.

| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 68815 | 預感 | 70 | 68721 | 塔塔露 -> 水晶公; 聖寇伊納克財團的導覽員 / 塔塔露 / 水晶公 | 156,351,813*,819*,842*,877* | 1:talk 2:standby+talk 3:area 4:area 5:area 255:standby+talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 2 | 68816 | 第一世界的城市 | 70 | 68815 | 水晶公 -> 水晶公; (BNpcBase 133) / 卡特莉絲 / 莫倫 / 布拉基 / 水晶公 | 813*,819* | 1:area+enemy-target 2:standby+talk 255:standby+talk | eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 3 | 68817 | 奔走在諾弗蘭特的人們 | 70 | 68816 | 水晶公 -> 水晶公; 衛兵團的守衛 / 水晶公 / 水晶公 / 水晶公 / 懸掛公館的管理員 / 水晶公 | 813*,819*,844* | 1:standby+talk 2:standby+talk 3:standby+talk 4:standby+talk 5:standby+talk 255:standby+talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 4 | 68818 | 尋找阿爾菲諾 | 70 | 68817 | 水晶公 -> 柴莫田梅; 柴莫田梅 / 新手阿馬羅馴養人 / 新手阿馬羅馴養人 / 柴莫田梅 / 新手阿馬羅馴養人 | 814*,819*,844* | 1:talk 2:talk 3:area+talk 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 5 | 68819 | 不動之潮 | 70 | 68818 | 柴莫田梅 -> 塞娃; 指定地點(EObj 2009956) / (BNpcBase 10857) / (BNpcBase 10858) / (BNpcBase 10858) / 緊鎖的門(EObj 2009959) / 緊鎖的門(EObj 2009959) / 緊鎖的門(EObj 2009959) / 塞娃 | 814* | 1:area 2:interact-eobj 3:area+kill 4:interact-eobj 5:interact-eobj 6:interact-eobj 255:talk | cutscene,eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 6 | 68820 | 歡迎之門 | 70 | 68819 | 阿爾菲諾 -> 阿爾菲諾; 阿爾菲諾 / (BNpcBase 10859) / 害怕的老婦人 / 指定地點(EObj 2009961) / 阿爾菲諾 / 阿爾菲諾 | 814* | 1:talk 2:area 3:area+kill 4:talk 5:interact-eobj 6:talk 7:area 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 7 | 68821 | 動盪不安的生活 | 70 | 68820 | 阿爾菲諾 -> 特里斯特爾; 莫夏・莫 / 藍髮的貓秘族 / 瀕死的遇難者 / 阿爾菲諾 / 特里斯特爾 | 814* | 1:talk 2:area 3:talk 4:talk 5:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 8 | 68822 | 最後的享樂城市 | 70 | 68821 | 阿爾菲諾 -> 杜麗雅・采; 指定地點(EObj 2009964) / 指定地點(EObj 2009964) / 紅衣小丑 / 入國審查員 / 移民登記員 / 阿爾菲諾 / 科爾內恩 / 杜麗雅・采 | 814*,820* | 1:interact-eobj 2:area+interact-eobj 3:talk 4:talk 5:talk 6:area 7:area 8:talk 9:talk 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 9 | 68823 | 遊末邦見聞 | 70 | 68822 | 阿爾菲諾 -> 美麗的自由民; 美麗的自由民 / 美麗的自由民 | 820* | 1:talk 2:area 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 10 | 68824 | 迫近的誘惑 | 70 | 68823 | 美麗的自由民 -> 杜麗雅・采; 提斯塔・拜 / 提斯塔・拜 / 提斯塔・拜 / 阿薩恩 / 阿薩恩 / 杜麗雅・采 | 820* | 1:talk 2:talk 3:talk 4:talk 5:area 6:talk 255:talk | emote,eobj-interact (emote,eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 11 | 68825 | 滿心歡喜的人們 | 70 | 68824 | 阿爾菲諾 -> 阿爾菲諾; 索里奇 / 華麗的勞動民 / 阿爾菲諾 | 820* | 1:area 2:talk 3:talk 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 12 | 68826 | 照耀樹葉之光 | 70 | 68825 | 阿爾菲諾 -> 阿爾菲諾; 查登 / 阿爾菲諾 / 阿爾菲諾 / 阿爾菲諾 | 814*,819*,820*,844* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 13 | 68827 | 尋找阿莉塞 | 70 | 68817 | 水晶公 -> 卡薩德; 卡薩德 / 卡薩德 / 卡薩德 / 卡薩德 / 卡薩德 / 指定地點(EObj 2009842) / 卡薩德 | 815*,819*,844* | 1:talk 2:talk 3:area+talk 4:talk 5:talk 6:interact-eobj 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 14 | 68828 | 鼴靈族的市場 | 70 | 68827 | 卡薩德 -> 戈恩艮; 戈恩艮 / 勒昂羅 / 戈恩艮 | 815* | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 15 | 68829 | 大概可以吃 | 70 | 68828 | 卡薩德 -> 卡薩德; 卡薩德 | 815* | 1:area 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 16 | 68830 | 前往琥珀般的沙漠 | 70 | 68829 | 泰絲琳 -> 泰絲琳; 泰絲琳 / (BNpcBase 10874) / 泰絲琳 / (BNpcBase 10875) / (BNpcBase 10875) / 泰絲琳 / 泰絲琳 | 815* | 1:talk 2:area+kill 3:talk 4:area+kill 5:talk 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 17 | 68831 | 那個女孩的足跡 | 70 | 68830 | 泰絲琳 -> 阿莉塞; 指定地點(EObj 2009849) / 小小足跡(EObj 2009850) / 阿莉塞 | 815* | 1:interact-eobj 2:interact-eobj 3:area 4:area 5:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 18 | 68832 | 討伐食罪靈 | 70 | 68831 | 阿莉塞 -> 泰絲琳; 指定地點(EObj 2009854) / (BNpcBase 10876) / 指定地點(EObj 2009855) / 指定地點(EObj 2009856) / (BNpcBase 10876) / 阿莉塞 / 泰絲琳 | 815* | 1:interact-eobj+kill 2:talk 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 19 | 68833 | 外出採買 | 70 | 68832 | 泰絲琳 -> 泰絲琳; 帕尼爾 / 托登 / 哈爾里克 / 泰絲琳 / 勒昂羅 / 阿莉塞 / 阿莉塞 / 泰絲琳 | 815* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:talk 7:talk 255:talk | cutscene,hand-over (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 20 | 68834 | 無用之物 | 70 | 68833 | 泰絲琳 -> 哈爾里克; 泰絲琳 / 指定地點(EObj 2009858) / 指定地點(EObj 2009859) / (BNpcBase 10877) / 指定地點(EObj 2009860) / 阿莉塞 / 卡薩娜 / 維爾福特 / 哈爾里克 | 815* | 1:talk 2:interact-eobj 3:interact-eobj+kill 4:interact-eobj 5:talk 6:talk 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 21 | 68835 | 下雨之時天空並不知曉 | 70 | 68834 | 阿莉塞 -> 阿莉塞; 阿莉塞 / 阿莉塞 / 阿莉塞 | 815*,819*,844* | 1:talk 2:talk 255:talk | - (none) | - | complete/speaker-join | territory-not-served |
| 22 | 68836 | 靈光衛 | 71 | 68826,68835 | 水晶公 -> 水晶公; 水晶公 / 水晶公 / 水晶公 / 水晶公 | 813*,837*,844* | 1:talk 2:talk 3:talk 4:area 5:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 72 | complete/speaker-join | territory-not-served,unserved-capability |
| 23 | 68837 | 暗之戰士 | 71 | 68836 | 水晶公 -> 懸掛公館的管理員; 阿爾菲諾 / 布拉基 / 格林納德 / 懸掛公館的管理員 | 813*,819* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 24 | 68838 | 不請自來的客人 | 72 | 68837 | 懸掛公館的管理員 -> 阿爾菲諾; 莫倫 / 莫倫 / 阿爾菲諾 | 819*,844* | 1:area 2:talk 3:area 4:talk 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 25 | 68839 | 水晶都的氣魄 | 72 | 68838 | 水晶公 -> 柴莫田梅; 萊楠 / 卡特莉絲 / 謝薩米爾 / 柴莫田梅 | 819* | 1:talk 2:talk 3:talk 4:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 26 | 68840 | 通過束帶路！ | 72 | 68839 | 柴莫田梅 -> 萊楠; 柴莫田梅 / 柴莫田梅 / 瞭望塔的衛兵 / 柴黎文韶 / 萊楠 | 813*,819* | 1:talk 2:area+talk 3:area+talk 4:talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 27 | 68841 | 敏菲利亞營救作戰 | 72 | 68840 | 萊楠 -> 桑克瑞德; 特製飼料(EObj 2009814) / 充滿活力的阿馬羅 / 愛睏的阿馬羅 / 有點神經質的阿馬羅 / 穩重的阿馬羅 / 萊楠 / 衛兵團的斥候 / 桑克瑞德 | 813*,816*,861* | 1:interact-eobj 2:talk 3:talk 4:talk 5:area 255:talk | cutscene,eobj-interact,hand-over,quest-battle (eobj-interact,quest-battle) | QB 185 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 28 | 68842 | 妖精鄉伊爾美格 | 72 | 68841 | 桑克瑞德 -> 桑克瑞德; 桑克瑞德 / 桑克瑞德 | 816* | 1:talk 2:area 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 29 | 68843 | 蘇兒・烏因的請求 | 72 | 68842 | 蘇兒・烏因 -> 蘇兒・烏因; 指定地點(EObj 2009819) / 指定地點(EObj 2009820) / 指定地點(EObj 2009821) / 蘇兒・烏因 | 816* | 1:interact-eobj 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 30 | 68844 | 伊思・雅拉的呻吟 | 72 | 68842 | 伊思・雅拉 -> 伊思・雅拉; 掛鐘樹(EObj 2009822) / (BNpcBase 10840) / 掛鐘樹(EObj 2009823) / (BNpcBase 10840) / 伊思・雅拉 | 816* | 1:interact-eobj+kill 255:talk | eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 31 | 68845 | 歐兒・希坤的工作 | 72 | 68842 | 歐兒・希坤 -> 歐兒・希坤; 指定地點(EObj 2009824) / (BNpcBase 10885) / (BNpcBase 10885) / 草人(EObj 2009825) / 草人(EObj 2009826) / 歐兒・希坤 | 816* | 1:interact-eobj+kill 2:interact-eobj 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 32 | 68846 | 撥開迷霧 | 72 | 68843,68844,68845 | 桑克瑞德 -> 桑克瑞德; 指定地點(EObj 2009827) / 指定地點(EObj 2009827) / 指定地點(EObj 2009827) / 桑克瑞德 / 桑克瑞德 | 816* | 1:interact-eobj 2:interact-eobj 3:interact-eobj 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 33 | 68847 | 篤學者發問 | 72 | 68846 | 尤里安傑 -> 蘇兒・烏因; (BNpcBase 10258) / 尤里安傑 / 蘇兒・烏因 | 816* | 1:area+enemy-target 2:talk 255:talk | cutscene,eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 34 | 68848 | 封印之匙 | 73 | 68847 | 蘇兒・烏因 -> 尤里安傑; 不可觸碰之門(EObj 2009828) | 816*,821* | 1:interact-eobj 2:area 3:area 255:area | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 65 | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 35 | 68849 | 為了得到第3樣寶物 | 73 | 68848 | 尤里安傑 -> 桑克瑞德; 尤里安傑 / 尤里安傑 / 尤里安傑 / 尤里安傑 / 桑克瑞德 | 816* | 1:talk 2:talk 3:talk 4:area+talk 255:talk | eobj-interact (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 36 | 68850 | 需要等價交換 | 73 | 68849 | 衛德・因克 -> 麻恩・奧瑟; 麻恩・奧瑟 / (BNpcBase 10255) / 麻恩・奧瑟 | 816* | 1:talk 2:area+enemy-target 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 37 | 68851 | 畢竟這裡是茸洞 | 73 | 68850 | 伊思・久付 -> 伊思・久付; 伊思・久付 / 伊思・久付 | 816* | 1:area 2:talk 3:area 4:area 255:talk | eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 38 | 68852 | 逆法派 | 73 | 68851 | 衛德・拉德 -> 衛德・拉德; 敏菲利亞 / 敏菲利亞 / 衛德・拉德 | 816* | 1:talk 2:area 3:talk 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 39 | 68853 | 長老所言 | 73 | 68852 | 衛德・拉德 -> 尤里安傑; 衛德・因克 / 里斯帕 / 艾奧・雅恩 / 寧布斯 / 尤里安傑 | 816* | 1:talk 2:area 3:talk 4:talk 5:talk 255:talk | emote,eobj-interact (emote,eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 40 | 68854 | 咆哮響徹天際 | 73 | 68853 | 尤里安傑 -> 賽特; 賽特 / 賽特 / 賽特 / (BNpcBase 10841) / (BNpcBase 10841) / (BNpcBase 10841) / (BNpcBase 10841) / (BNpcBase 10842) / (BNpcBase 10842) / (BNpcBase 10843) / 賽特 / 賽特 | 816* | 1:talk 2:talk 3:kill+talk 4:talk 255:talk | event-enemies (event-enemies) | - | complete/speaker-join | territory-not-served,unserved-capability |

### Duties, trials and quest battles in the slice (MEASURED from the projection, re-checked against the sheets)

| Quest | Content | Sheet check | Project data |
|---|---|---|---|
| 68836 靈光衛 (pos 22, Lv71) | 殺戮鄉村水灘村: CFC 676, InstanceContent 72, TerritoryType 837 水灘村, 迷宮挑戰, Lv71 | CFC 676: Column43 = name, Column1 = 837, Column3 = 72 | no `data/original-client/duties/cfc-676.json`; Codex proposal duty-results/cfc-676 (CLUE) |
| 68848 封印之匙 (pos 34, Lv73) | 水妖幻園多恩美格禁園: CFC 649, InstanceContent 65, TerritoryType 821 多恩美格禁園, 迷宮挑戰, Lv73 | CFC 649: Column43 = name, Column1 = 821, Column3 = 65 | no `cfc-649.json`. The projection's `bossBNpcBase` is 8146, but the boss name is OPEN: xrev-漆黑-a C1 shows that this InstanceContent column is unreliable |
| 68841 敏菲利亞營救作戰 (pos 27, Lv72) | QuestBattle 185, TerritoryType 861 (bg e0201, place 雷克蘭德) | QuestBattle 185 Column0 = 68841 | no `data/original-client/quest-battles/185.json`. The QuestBattle row's script names (P_BNPC_LYNA, BNPC_ENEMY_RANJIT, …) are labels, not BNpcName rows |

No solo duty other than QB 185 and no trial is in this slice. CFC row 657 is 緹坦妮雅殲滅戰 (TerritoryType 845, InstanceContent 20062; MEASURED). Codex links it to quest 68856, which is in slice 2 (CLUE). Both 4-player dungeons need the NPC-party fill (recruited AI party), which is OPEN.

## 4. Territories (listed once for the slice)

"NPC data" means `data/original-client/npcs/<id>.json` exists. "authority serves" comes from `data/territories/served-index.json`; None means not served. Place names come from TerritoryType Column5 -> PlaceName; the values are MEASURED and the column identity is INFERRED, as in x-hw-3.

| TerritoryType | bg | place name (TerritoryType Column5 -> PlaceName) | NPC data | authority serves | used by |
|---|---|---|---|---|---|
| 156 | l1f1 | 摩杜納 | yes | field | 68815 |
| 351 | l1e1 | 石之家 | yes | indoor | 68815 |
| 813 | n4f1 | 雷克蘭德 | NO | None | 68815,68816,68817,68836,68837,68840,68841 |
| 814 | n4f2 | 珂露西亞島 | NO | None | 68818,68819,68820,68821,68822,68826 |
| 815 | n4f3 | 安穆・艾蘭 | NO | None | 68827,68828,68829,68830,68831,68832,68833,68834,68835 |
| 816 | n4f4 | 伊爾美格 | NO | None | 68841,68842,68843,68844,68845,68846,68847,68848,68849,68850,68851,68852,68853,68854 |
| 819 | n4t1 | 水晶都 | NO | None | 68815,68816,68817,68818,68826,68827,68835,68837,68838,68839,68840 |
| 820 | n4t2 | 遊末邦 | NO | None | 68822,68823,68824,68825,68826 |
| 821 | n4d2 | 多恩美格禁園 | NO | None | 68848 |
| 837 | n4d1 | 水灘村 | NO | None | 68836 |
| 842 | l1e5 | 希爾科斯峽谷 | NO | None | 68815 |
| 844 | n4e1 | 觀星室 | NO | None | 68817,68818,68826,68827,68835,68836,68838 |
| 861 | e0201 | 雷克蘭德 | NO | None | 68841 |
| 877 | n4f1_opening | 雷克蘭德 | NO | None | 68815 |

**Not served (12 TerritoryType rows): 813, 814, 815, 816, 819, 820, 821, 837, 842, 844, 861, 877.** They are the first-world fields and towns this slice uses (雷克蘭德, 珂露西亞島, 安穆・艾蘭, 伊爾美格, 水晶都, 遊末邦), the two dungeons 821 and 837, 觀星室 844, 842 希爾科斯峽谷 (bg l1e5), the opening variant 877 (bg n4f1_opening) and the QB territory 861. Only 156 摩杜納 and 351 石之家 are served, and they are used by 68815 alone.

## 5. Drafts (capability-clean quests) and why each stays closed

| Quest | Capabilities | Territories without NPC data | Scene map | Dispatch gaps (MEASURED scene-map.json) |
|---|---|---|---|---|
| 68817 奔走在諾弗蘭特的人們 | cutscene (1958-1961) | 813, 819, 844 | open | 衛兵團的守衛 has no scene; 水晶公 has scenes 6 and 12 over 3 steps; 15 scenes unassigned |
| 68826 照耀樹葉之光 | cutscene (1968) | 814, 819, 820, 844 | open | 查登 has no scene; 阿爾菲諾 has 11 candidate scenes |
| 68828 鼴靈族的市場 | cutscene (1970) | 815 | open | 勒昂羅 has no scene. Event item 2002543 孚布特金幣 is used, with no trade scene |
| 68833 外出採買 | cutscene (1972), hand-over (event item 2002452 油桃) | 815 | open | 帕尼爾, 托登, 哈爾里克 and 勒昂羅 have no scene; 13 scenes unassigned. The hand-over also needs OF_QUEST_ALLOW_HANDOVER=1 (event_flow.py; msq-c §0) |
| 68835 下雨之時天空並不知曉 | none (talk only) | 815, 819, 844 | complete / speaker-join | 阿莉塞 has 5 candidate scenes over 2 steps; 6 scenes unassigned (INFERRED: still not determined) |
| 68837 暗之戰士 | cutscene (1979-1981) | 813, 819 | open | 布拉基 and 格林納德 have no scene; 18 scenes unassigned |

## 6. Exactly what was run

All Python ran as `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`, in a scratch directory (`<scratch>`) outside the repo.

- **Builder:** `build_xshb1.py D:/Download/remake <scratch>/out`. It asserts the projection fields against the Quest sheet for all 40 quests (name, level, previous quests, order key, issuer and target names). It also asserts the CFC and QuestBattle rows, the previous-order check and the served capability set.
- **Checker:** `check.py` on the built tree: **0 problems**. The checker prints 7 info lines (x-shb-2, c5-shb-jobs register and patch, c5-shb-optional, c5-sys-achievements, c5-shb-duties and c5-shb-currents patches); they are the reference overlaps in section 7.
- **Tests:** `test_check.py` on the built tree: see the count in section 9.
- **Patch:** built from a scratch `git init` with core.autocrlf=false and LF. `git apply --check work/e27/lanes/x-shb-1/0001-e27-x-shb-1.patch` was run from the repo root at the HEAD stated in section 9.
- **Not run:**
  - .NET: no code is added.
  - `tools/job_audit/check_enemy_names.py`: no enemy name is bound.
  - Anything that touches the game or the ports.

## 7. Overlaps with other lanes and with Codex

- **x-shb-2** (slice 2): its patch names 68854 only as its `previousSliceLast` (checker info line). It does not overlap.
- **c5-sys-achievements:** its patch names 68837, as an achievement reference and not a quest definition. It does not overlap.
- **c5-shb-jobs** (68836, 68837) and **c5-shb-optional** (16 ids: 68817, 68819, 68820, 68821, 68822, 68828, 68829, 68832, 68837, 68839, 68840, 68842, 68846, 68847, 68852, 68854): these are prerequisite, blocker-reason or previous-list references, not definitions (re-checked in FINAL review against c5-shb-jobs, c5-shb-duties and c5-shb-optional register files; see FINAL/READY.md). They do not overlap. c5-shb-duties names 68826, 68835, 68836, 68841, 68847, 68848 as duty-entry or previous-quest references (e.g. 68836 靈光衛 entry with previous 68826, 68835); c5-shb-currents names 68840 as the quest field of a currents record. None is a quest definition.
- **xrev-漆黑-a / -b:** reviews only, with no definitions.
- No `register.json` under `work/e27/lanes` or `data/original-client/quests/e27-*` defines a slice quest.
- **Codex clues** (`work/codex/shb-base`, re-checked, never used as values):
  - **`routes/main.json` order:** identical.
  - **`quest-status.json`:** every slice quest is `status OPEN`, with ability labels recorded per quest as `clueCodex`. It agrees with this lane on kill-binding for 68816 and 68847, on instance-duty for CFC 676 and 649, and on quest-battle for 68841. Its event-npc label is not derived here (section 2).
  - **Per-quest journey folders in this slice:**
    - 68819-sites
    - 68822-listeners
    - 68829-choice
    - 68830-branch
    - 68834-watch
    - 68836-intro, 68836-service
    - 68845-event-item
    - 68848-intro, 68848-receiver, 68848-service
  - These folders contain synthetic replays only (xrev-漆黑-a C11). Their enemies are bound by base id, not by BNpcName (C4). 68848-service/amount.patch also depends on QualityDuty.cs (C7).
  - Nothing was taken from the folders.

## 8. OPEN items and the shortest live measurement

1. **NPC data for the 12 unserved territories (blocks all 40).** The 12 rows are 813, 814, 815, 816, 819, 820, 821, 837, 842, 844, 861 and 877. In order of unblocking value:
   - 819 水晶都 (11 quests)
   - 815 安穆・艾蘭 (9; with 819 and 844 it unblocks 68835 completely)
   - 816 伊爾美格 (14)
   - 813 雷克蘭德
   - 844 觀星室
   Making those files needs the existing territory/NPC pipeline run for each territory, from layout and Level rows. It was not run here.
2. **Scene dispatch.** For 68835, the shortest measurement is to grant 68834 as a test grant once 815, 819 and 844 are served. Then talk to 阿莉塞 at each sequence in the client on the local server, and record which scene id the client plays at each (actor, sequence). Do the same for the other drafts.
3. **Closed capabilities:**
   - eobj-interact and area markers (33 quests)
   - event enemies (11 quests; enemy BNpcName binding is OPEN for every BNpcBase target)
   - emote: 68824 「跳舞」, 68853 「撫摸」 ×3
   - quest battle QB 185
   - dungeons CFC 676 and CFC 649, which have no duty data, no boss binding and no NPC-party fill rule
4. **68816 ToDo 0.** Is its BNpcBase 133 listener really an enemy, or is the ToDo an aetheryte attunement? Read the 68816 Lua for the event that completes ToDo 0, or measure it in the client.
5. **Previous-expansion reachability.** 68815 needs 68721 (Stormblood), so any trial needs a test grant of 68721 and Lv70.

## 9. Results

| Item | Result |
|---|---|
| Quests in the slice | 40 (positions 1-40 of 157) |
| Registered | 0 |
| OPEN, with an exact blocker | 40 |
| Draft definitions (capability-clean) | 6: 68817, 68826, 68828, 68833, 68835, 68837 |
| Blocked only by territory | 1 (68835) |
| Unserved TerritoryType rows | 12 |
| checker `check.py` | 0 problems (MEASURED) |
| `test_check.py` | 43 checks passed (MEASURED; the run takes about 30 min because every mutation re-reads the sheets) |
| `check.py` on the patch applied into an empty scratch repo (`git apply` there, then check against D:/Download/remake) | 0 problems (MEASURED) |
| `git apply --check work/e27/lanes/x-shb-1/0001-e27-x-shb-1.patch` from the repo root | passed at HEAD 883b2545 (MEASURED) |
