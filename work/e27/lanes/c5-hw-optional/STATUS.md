# E27 lane c5-hw-optional: named non-main Heavensward quests (Expansion=1), definitions and blockers

Engineering data only. Nothing was played, no game / server / listener was started, nothing was built with dotnet, nothing in the main tree was touched (only `work/e27/lanes/c5-hw-optional/`). Labels: MEASURED (sheet row, data file, command output), INFERRED, OPEN.
Deliverable: `c5-hw-optional.patch` (149 NEW files, all under `data/original-client/quests/e27-hw-optional/`: 144 quest definitions, `register.json`, `inventory.json`, `build_hw_optional.py`, `check_hw_optional.py`, `test_check_hw_optional.py`; `git apply --check` from the repo root: exit 0 at HEAD 883b2545; the data was built at HEAD 70f05aac, the patch only adds new files). `register.json` = copy of the one in the patch. `stage/` = the same tree unpacked, `make_status.py` = how this file is generated (not in the patch).

## Result

- **144 quests, decisions: 接 0, 要改 35, 先留 109.** `register[]` is empty on purpose (strict rules below). 2 quests are blocked by scene dispatch only (`candidatesSceneOnly`: 69493, 67924).
- Decision words: 接 = registrable now. 要改 = the quest needs only a data or rule change of a known kind (territory NPC data, scene dispatch evidence): no closed capability, quest battle, non-NPC endpoint, unresolved step, unbound enemy, missing placement, unexpanded reward, duty-clear gate, unmodelled class or job. 先留 = a missing capability / system / evidence (the reasons are in each file's `e27hwo.blockers`).
- Switches: none. The folder is inert: nothing reads `data/original-client/quests/e27-hw-optional` (MEASURED by the checker: no `.cs` / `.py` / `.json` / `.md` under `src/`, `tools/`, `work/original-client-run/` mentions it). No HOOKS.md (data lane). A mismatch of the checker's rebuild comparison after `npcs/`, `playable.json` or `ClientQuests.cs` moves only means "rerun the builder".

## Which list, and which version

- "Codex's optional-quests list for this expansion" = `work/codex/hw-base/optional-quests` plus `routes/side.json` (MEASURED: inventory.json `new` holds 621 = 108 job + 513 other, `excluded` holds 3 other quests that already have definitions (67645, 67646, 67659); side.json holds the 516 other rows = Expansion=1, named, neither main nor job / craft / gather). The selection here is re-derived from the Quest sheet; every taken id is in side.json (`register.json` `codexClue`: idsHereNotInClue = [], rowsTakenHere 144 of 516). Codex's optional-quests definitions exist only as a `verify.py --export` (no patch) and were NOT used; every value here is read from the sheets and `data/story/*` (the Codex files are a clue, never a value source).
- **One rule set**: lane x-hw-3's registration rule (territory NPC data for every touched territory incl. area markers, served capabilities, `scene-map.json` not inferred-order) plus gap-unlock-1's conventions (`InstanceContentUnlock` = pending duty-unlock effect; an `INSTANCEDUNGEON#` param without an instance-entry step is also a unlock reference, not the token `instance-duty`; `Quest.InstanceContent[]` = duty-clear gate, a blocker; unlock effects are `pendingEffects`, they do not block). Added strictness (decision, not measurement): `scene-map.json` `noUnassignedContent` must be true and no two ToDo steps may share the identical scene list. xrev-蒼天-b correction 1 applied: an EObj issuer / receiver stays kind `EObj`, never an NPC. Pseudo listeners `special` are read by role: `enemy-group` = kill group (unbound enemies), `content-result` = an instance entry when the quest has an INSTANCEDUNGEON param, otherwise token `content-result` (meaning OPEN). The shape is the `playable.json` record shape plus `e27hwo`; the Codex hw-300 shape was not used.
- Scene map: `data/story/quests/scene-map.json` (all quests; the x-hw lanes use the MSQ-only `data/story/msq/scene-map.json`, same rules).

## Scope (selection rule)

Taken: JournalGenre 0, 18, 19, 20, 74, 77, 81, 87, 93, 96, 98, 99, 101, 110, 111, 114 (0 feature / job intro / misc, 18 亞歷山大, 19 上古眾神, 20 瑪哈之影, 74, 77, 81, 87 聖靈武器, 93, 96, 98 / 99 重建伊修加爾德, 101 死者宮殿, 110 / 111 duty unlock, 114; grouping label INFERRED from the sheet's genre name) plus **13 zone side quests (genres 113, 115-121) that carry an unlock signal** (MEASURED fields of the story projection: `InstanceContentUnlock`, INSTANCEDUNGEON param, `unlockParams`, system / emote / action / currency reward, `otherReward` other than 風脈泉): 67087, 67631, 67647, 67648, 67649, 67654, 67655, 67658, 67738, 67922, 67928, 67938, 69708. Not taken:
- Beast tribe genres 49-54 (102 quests) -> owner lane c5-sys-beast-tribes; levequest unlock 67642 -> c5-sys-leves.
- Zone side quests whose only signal is the aether-current reward 風脈泉 (19: 67280, 67284, 67295, 67296, 67307, 67326, 67333, 67338, 67355, 67359, 67364, 67371, 67410, 67445, 67446, 67472, 67481, 67499, 67502) -> owner lane c5-hw-currents. Zone side quests with no signal (250): counted only (`register.json` `notDefinedElsewhere`); 67086 鳳鳴朝陽 (level 1, genre 120) is among them: nothing in the data marks a feature unlock (OPEN).
- Hunting-log quests among the zone hits (67655, 67658) are defined here as data; their system is open-hunting-log / c5-sys-hunts.
- Job / craft / gather chains (genres 154-195, 166 quests) -> job-* / doh-* / class-* lanes.
- **Role quests and custom deliveries do not exist in this expansion**: scan of all 820 named Expansion=1 quests (MEASURED, Quest + JournalGenre sheets) for 職責 / 委託 / 顧客 / 老主顧: genre names hit []; quest names hit [(67087, '熙洛・阿里亞珀的老主顧'), (67579, '來自領班的委託'), (67584, '連載第零回《來自雲海的委託》'), (67801, '\ue0be 收集任務：危險的委託'), (67916, '安費莉絲的委託'), (67917, '安格萊特的委託')]. Of these only [(67087, '熙洛・阿里亞珀的老主顧'), (67916, '安費莉絲的委託'), (67917, '安格萊特的委託')] are in this lane. The quest-name hits are ordinary story titles (e.g. 熙洛・阿里亞珀的老主顧 in genre 120, 安費莉絲的委託 / 安格萊特的委託 in the relic chain), not a delivery system (INFERRED from the titles and genres); whether any of them relates to later custom deliveries is OPEN.
- The 3 `excluded` ids of Codex's inventory (67645, 67646, 67659) are already defined by Codex's job-quests layer (`expansion-handoff/job-quests`, reviewed by xrev-蒼天-b). Their files here are data-only mirrors with blockers; if the integrator takes the job-quests definition for them, drop these three files (one version: job-quests wins, it owns the job chain). `QuestCatalog.ClassJobIds` has no ids 31 / 32 / 33 (MEASURED), so they are 先留 (the job tie is INFERRED from the quest names).

| JournalGenre | name (sheet) | quests | 要改 | 先留 |
|---|---|---|---|---|
| 0 | (no name) | 13 | 0 | 13 |
| 18 | 亞歷山大 | 15 | 1 | 14 |
| 19 | 上古眾神 | 10 | 3 | 7 |
| 20 | 瑪哈之影 | 7 | 2 | 5 |
| 74 | 各族盟友：蒼天之章 | 4 | 0 | 4 |
| 77 | 龍詩戰爭外傳 | 5 | 1 | 4 |
| 81 | 非著名調查員：蒼天之章 | 8 | 3 | 5 |
| 87 | 聖靈武器 | 14 | 4 | 10 |
| 93 | 聖恩達利姆神學院記 | 13 | 2 | 11 |
| 96 | 多瑪冒險者團 | 3 | 0 | 3 |
| 98 | 重建伊修加爾德：劇情任務 | 13 | 7 | 6 |
| 99 | 重建伊修加爾德：支線任務 | 12 | 4 | 8 |
| 101 | 死者宮殿 | 2 | 1 | 1 |
| 110 | 支線任務：拉諾西亞 | 2 | 0 | 2 |
| 111 | 支線任務：黑衣森林 | 1 | 0 | 1 |
| 114 | 支線任務：摩杜納 | 9 | 5 | 4 |
| 113 | 支線任務：庫爾札斯 | 1 | 0 | 1 |
| 115 | 支線任務：伊修加爾德 | 5 | 0 | 5 |
| 116 | 支線任務：阿巴拉提亞雲海 | 1 | 0 | 1 |
| 118 | 支線任務：德拉瓦尼亞河谷地 | 1 | 0 | 1 |
| 120 | 支線任務：田園郡 | 5 | 2 | 3 |

## Blockers (exact text per quest in `e27hwo.blockers`; counts over the 144 quests, kinds overlap)

territory-not-served 129, unserved-capability 87, unresolved-step 86, scene-dispatch-open 66, scene-unassigned 60, scene-dispatch-inferred 22, scene-shared 17, npc-placement-missing 14, reward-unexpanded 8, non-npc-endpoint 7, class-not-modelled 6, enemy-name-unbound 5, content-result-open 4, npc-name-empty 3, job-not-modelled 3.
- `territory-not-served`: no `data/original-client/npcs/<t>.json` for a territory the quest touches (placements, area markers, territory params, pop ranges: the x-hw-3 set); 77 distinct territories block; the 17 with NPC data are 128, 129, 130, 131, 132, 133, 134, 135, 138, 141, 146, 153, 155, 156, 198, 351, 418. MEASURED.
- `unserved-capability`: tokens derived from the steps: eobj-interact 84, cutscene 49, hand-over 42, instance-duty 35, event-enemies 5, content-result 4, emote 3, quest-battle 1 (quests per token). `FrontServedCapabilities` = guild-join, scene-zone-move, hand-over, cutscene (MEASURED, read from ClientQuests.cs by the builder); hand-over also needs `OF_QUEST_ALLOW_HANDOVER=1`. quest-battle: 67824 (QuestBattle id 5002 has no sheet row: OPEN).
- `class-not-modelled` (6): ClassJobCategory is a crafter / gatherer category (能工巧匠, 大地使者), no job modelled in `ClassJobIds` (MEASURED list; category membership INFERRED from the category name; WAVE2 summary 0.3 says the crafter / gatherer model is absent). `job-not-modelled` (3): the three new-job intro quests.
- `scene-*`: the dispatch (which scene plays for which actor at which step) is server logic, not in the client scripts (rule text of scene-map.json). 78 of 144 have `complete=true`; a front scene plan (`data/original-client/quests/scenes/<id>.json`) exists for 0 of 144 (MEASURED).
- `enemy-name-unbound` (5): kills keep `bnpcNameId: null`; no BNpcName is bound (project rule: placement evidence is separate and none exists in the quest layer). No name is invented. `non-npc-endpoint` (7), `npc-placement-missing` (14: accept / report NPC without a Level row), `npc-name-empty` (3: empty name in the sheet, stays empty, OPEN), `reward-unexpanded` (8: relic quests, QuestClassJobReward link), `content-result-open` (4), `duty-clear-gate` (0: no quest of this set has a `Quest.InstanceContent[]` requirement, MEASURED by the checker re-read).
- Pending effects recorded, none applied by anything: {'unlock-param': 168, 'emote': 3, 'otherReward': 4, 'general-action': 1, 'duty-unlock': 9}. The `duty-unlock` effects: sheet `InstanceContentUnlock` (MEASURED, re-read through the Quest yml) or INFERRED from an `INSTANCEDUNGEON#` param. `unlock-param` = QuestParams instruction names such as `UNLOCK_IMAGE_DUNGEON`, `SCREENIMAGE#` (meaning from the name only, OPEN).
- Prerequisites: 164 links in `previousStatus`: {'hw-main-scenario': 35, 'this-lane': 109, 'defined-e25': 3, 'other-unlisted': 14, 'playable-listed': 3}. `needsTestGrant` empty (= every previous quest is listed in playable.json, which does not mean reachable) for [67645, 67646, 67659, 67918, 67928]. Raid chains (genres 18 / 19 / 20) chain from 67205 (main-story finale), so each needs the main-story test grant.

| unserved TerritoryType | bg | place | quests using it |
|---|---|---|---|
| 419 | r2t2 | 伊修加爾德上層 | 29 |
| 886 | r1hx | 蒼天街 | 27 |
| 478 | d2t1 | 田園郡 | 24 |
| 402 | a2f2 | 魔大陸阿濟茲拉 | 22 |
| 399 | d2f2 | 德拉瓦尼亞河谷地 | 22 |
| 397 | r2f1 | 庫爾札斯西部高地 | 12 |
| 401 | a2f1 | 阿巴拉提亞雲海 | 12 |
| 398 | d2f1 | 德拉瓦尼亞山麓地 | 10 |
| 427 | r2e1 | 聖恩達利姆神學院 | 10 |
| 400 | d2f3 | 德拉瓦尼亞雲海 | 6 |

## The 35 要改 quests

| id | name | Lv | genre | capabilities | blocker kinds |
|---|---|---|---|---|---|
| 67012 | 踏雪而行 | 60 | 龍詩戰爭外傳 | hand-over | scene-dispatch-open,territory-not-served |
| 67630 | 她的寶物 | 60 | 亞歷山大 | cutscene | scene-unassigned,territory-not-served |
| 67644 | 英雄敘事詩：機神城之章 | 60 | 支線任務：摩杜納 | - | scene-unassigned,territory-not-served |
| 67654 | 一二三，木頭人 | 60 | 支線任務：田園郡 | cutscene | scene-unassigned,territory-not-served |
| 67739 | 英雄敘事詩：蒼天之章 | 60 | 支線任務：摩杜納 | - | scene-unassigned,territory-not-served |
| 67745 | 慈愛的神學生 | 60 | 聖恩達利姆神學院記 | hand-over | scene-dispatch-open,territory-not-served |
| 67747 | 其名聖靈武器 | 60 | 聖靈武器 | - | scene-unassigned,territory-not-served |
| 67764 | 神奇的能力 | 60 | 非著名調查員：蒼天之章 | cutscene | scene-dispatch-inferred,scene-shared,territory-not-served |
| 67790 | 英雄夢想詩：機神城之章 | 60 | 支線任務：摩杜納 | - | scene-unassigned,territory-not-served |
| 67817 | 登峰造極的魔神賽菲羅特 | 60 | 上古眾神 | hand-over | scene-unassigned,territory-not-served |
| 67822 | 維護天空的和平 | 60 | 瑪哈之影 | cutscene | scene-unassigned,territory-not-served |
| 67825 | 英雄敘事詩：雲廊之章 | 60 | 支線任務：摩杜納 | - | scene-unassigned,territory-not-served |
| 67869 | 登峰造極的女神索菲亞 | 60 | 上古眾神 | hand-over | scene-unassigned,territory-not-served |
| 67876 | 英雄幻想詩：機神城之章 | 60 | 支線任務：摩杜納 | - | scene-unassigned,territory-not-served |
| 67900 | 戰神引領的聖戰 | 60 | 聖恩達利姆神學院記 | cutscene | scene-dispatch-open,territory-not-served |
| 67905 | 第一個家 | 60 | 非著名調查員：蒼天之章 | cutscene | scene-dispatch-inferred,scene-shared,scene-unassigned,territory-not-served |
| 67908 | 理想的每一天 | 60 | 非著名調查員：蒼天之章 | cutscene | scene-shared,scene-unassigned,territory-not-served |
| 67910 | 一段冒險的結束 | 60 | 瑪哈之影 | cutscene | scene-dispatch-open,territory-not-served |
| 67924 | 安息吧死者 | 60 | 死者宮殿 | cutscene | scene-unassigned |
| 67928 | 天書奇談 | 60 | 支線任務：田園郡 | - | territory-not-served |
| 67931 | 登峰造極的鬼神祖爾宛 | 60 | 上古眾神 | hand-over | scene-unassigned,territory-not-served |
| 67933 | 製造新生魂石 | 60 | 聖靈武器 | hand-over | scene-unassigned,territory-not-served |
| 67934 | 研究結束 | 60 | 聖靈武器 | - | scene-dispatch-inferred,scene-unassigned,territory-not-served |
| 67939 | 一封回信 | 60 | 聖靈武器 | - | scene-dispatch-open,territory-not-served |
| 69261 | 帶給大家溫暖的家 | 60 | 重建伊修加爾德：劇情任務 | hand-over | scene-dispatch-open,territory-not-served |
| 69262 | 編織藍色的緣分 | 60 | 重建伊修加爾德：劇情任務 | - | territory-not-served |
| 69373 | 締造新篇龍詩之翼 | 60 | 重建伊修加爾德：支線任務 | - | scene-shared,territory-not-served |
| 69376 | 羅蘭莓田的大孩子們 | 60 | 重建伊修加爾德：支線任務 | hand-over | scene-dispatch-open,territory-not-served |
| 69493 | 與海都的貿易交涉 | 60 | 重建伊修加爾德：劇情任務 | hand-over | scene-shared |
| 69494 | 為了皇都的繁榮 | 60 | 重建伊修加爾德：劇情任務 | cutscene | scene-dispatch-open,territory-not-served |
| 69495 | 羅蘭莓田的新朋友 | 60 | 重建伊修加爾德：支線任務 | - | scene-dispatch-inferred,territory-not-served |
| 69535 | 富足的生活 | 60 | 重建伊修加爾德：劇情任務 | - | scene-shared,scene-unassigned,territory-not-served |
| 69537 | 私立伊修加爾德樂團 | 60 | 重建伊修加爾德：劇情任務 | cutscene | scene-unassigned,territory-not-served |
| 69538 | 蒼天之下露出笑容 | 60 | 重建伊修加爾德：劇情任務 | - | scene-unassigned,territory-not-served |
| 69540 | 溫泉設施的說明 | 60 | 重建伊修加爾德：支線任務 | - | scene-shared,territory-not-served |

Blocked by the territory alone: [67928, 69262]. Blocked by scene dispatch alone (`candidatesSceneOnly`): [69493, 67924]. The rest need territory NPC data and scene evidence.

## What was checked, exactly what was run

- `python -I -B -X utf8 build_hw_optional.py --repo-root . --out <dir> --head 70f05aac`: 144 quests. Run twice into different dirs: byte-identical (determinism). It asserts the Quest.exh hash against `tools/story/tc-layout.json`. The sheet path is an argument (`--exd`), the default is derived from the repo root's parent; no user path in any data file.
- `check_hw_optional.py --repo-root . --defs <stage tree>` and again on the tree unpacked from the patch: **144 quests, 0 errors**. It re-reads the Quest sheet (Name byte exact incl. the private-use glyphs U+E0BE / U+E0BF, Id, ClassJobLevel, PreviousQuest, JournalGenre id and name, Expansion, ScenarioTree absence, IssuerStart, TargetEnd), ClassJobCategory name, ENpcResident names, Level rows (Object, Territory, X / Y / Z) for every placement, EObjName, Item names (rewards), EventItem names, ContentFinderCondition names (entries, clear requirements, unlock effects); through the Quest / InstanceContent yml (`state/test-work/story-schemas`, local, untracked; the check prints a NOTE and skips if absent) `ClassJobCategory0`, `Quest.InstanceContent[]`, `Quest.InstanceContentUnlock` -> InstanceContent -> CFC; **re-derives every decision and blocker list from the file itself** and compares; rebuilds the folder and compares bytes; checks the file set against the sheet-derived id set, register consistency, inertness, no private path text.
- `test_check_hw_optional.py --repo-root .`: 22 cases (clean copy passes + 21 mutations, each reported with the expected message: glyph stripped, level, previous, file removed, extra file, NPC name, enemy name bound, blocked quest flagged registrable, reward item name, duty name, private path, definition enabled, blockers emptied, blocked quest in register[], issuer id, hand edit via rebuild, class gate dropped, category rewritten, duty-unlock effect removed, zone quest removed, touched-territory list edited). About 60 s.
- Not run: `work/e14/run-suites.sh`, the game, any server, `tools/job_audit/check_enemy_names.py` (no enemy name is bound here), any .NET build or front test.

## Evidence labels

MEASURED: everything the checker re-reads; the capability set and `ClassJobIds` read from ClientQuests.cs; scene-map facts; territory NPC-data presence; the 820 / 516 / 144 counts; the role-quest / custom-delivery scan. INFERRED: genre grouping labels; duty-unlock from an `INSTANCEDUNGEON#` param without an instance-entry step; class gate from the category name; the job tie of the three intro quests; the capability tokens (derived from ToDo target kinds and pseudo-listener roles, Lua trade / cutscene calls, QuestParams and the quest text 情感動作). OPEN: any client behaviour; where the client stores unlocks; the meaning of `UNLOCK_*` / `HOW_TO_*` / `SCREENIMAGE#`; which scene plays when (all 144); BNpcName of every kill; the empty NPC names; QuestBattle 5002; 67086.

## Shortest live measurement for the top open item

The scene dispatch for the simplest quest, 67924 (accept at 鬼哭隊調查隊員 -> report at 調查隊員, both territory 153, cutscene in scene 2, scene-map `unassignedScenes` [2, 4]): grant 67093, accept and report; record every packet and which scene numbers the client plays at report time (does scene 2 play before turn-in scene 3?). That settles whether the `scene-unassigned` class (60 quests) blocks anything in the client. A quest cannot be started at all without a front scene plan file (producer: the lane-scenes scene mapper, not part of this lane).

## Decisions that belong to the owner (conservative default taken)

1. The 250 zone side quests without an unlock signal stay undefined. Take them (ordinary quests, zone by zone)? Default: no.
2. Register candidates before the unlock systems exist? Default: register nothing (unlock effects are pending and nothing applies them).
3. Relax `noUnassignedContent` / `scene-shared`? Default: strict, so `register[]` stays empty; the 2 `candidatesSceneOnly` quests become 接 if relaxed, each still needing its test grant and a front scene plan.
4. Model MCH / DRK / AST (ClassJob 31-33) and the crafter / gatherer jobs first? Default: the quests that need them stay 先留.
5. Systems that own these quests and do not exist: raid / alliance unlock and duty finder (genres 18-20, 110, 111, the zone dungeon unlocks), relic weapon chain (87), 重建伊修加爾德 (98 / 99, territory 886), 專家 / 收藏品技能 (114, 67631).
