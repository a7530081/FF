# E27 lane c5-hw-optional: named non-main Heavensward quests (Expansion=1), definitions and blockers

Engineering data only. Nothing was played, no game / server / listener was started, nothing was built with dotnet, nothing in the main tree was touched (only `work/e27/lanes/c5-hw-optional/`). Labels: MEASURED (sheet row, data file, command output), INFERRED, OPEN.
Deliverable: `c5-hw-optional.patch` (136 NEW files, all under `data/original-client/quests/e27-hw-optional/`: 131 quest definitions, `register.json`, `inventory.json`, `build_hw_optional.py`, `check_hw_optional.py`, `test_check_hw_optional.py`; `git apply --check` from the repo root: exit 0 at HEAD 7f38cdb8). `register.json` (copy of the one in the patch). `stage/` = the same tree unpacked (for review).

## Result

- **131 quests, decisions: 接 0, 要改 36, 先留 95.** `register[]` is empty on purpose (strict rules below); 5 quests are blocked by scene dispatch only (`candidatesSceneOnly`: 69493, 67924, 67633, 67739, 67825).
- Decision words: 接 = registrable now. 要改 = the quest needs only a data or rule change of a known kind (territory NPC data, scene dispatch evidence) and has no closed capability, duty / quest battle, non-NPC endpoint, unresolved step, unbound enemy, missing placement or unmodelled job. 先留 = a missing capability / system / evidence (reasons in each file's `e27hwo.blockers`).
- Switches: none. The folder is inert: nothing reads `data/original-client/quests/e27-hw-optional` (MEASURED by the checker: no `.cs`/`.py`/`.json`/`.md` under `src/`, `tools/`, `work/original-client-run/` mentions it). No HOOKS.md (data lane).

## Which list, and which version

- "Codex's optional-quests list for this expansion" = `work/codex/hw-base/optional-quests` plus `routes/side.json` (MEASURED: inventory.json `new` holds 621 = 108 job + 513 other, `excluded` holds 3 other quests that already have definitions; together the 516 `other` rows of side.json = Expansion=1, named, neither main nor job / craft / gather). The selection here is re-derived from the Quest sheet (every taken id is in side.json: `register.json` `codexClue.idsHereNotInClue` = [], `rowsTakenHere` 131 of 516). Codex gave only the list: its optional-quests definitions exist only as a `verify.py --export` (no patch) and were NOT used; every value here is read from the sheets and `data/story/*` (a clue, never a value source).
- **One rule set**: lane x-hw-3's registration rule (territory NPC data + served capabilities + `scene-map.json` not inferred-order) plus gap-unlock-1's conventions (an `INSTANCEDUNGEON#` param without an instance-entry step is a duty-unlock effect, not the token `instance-duty`; unlock effects are recorded as `pendingEffects`, they do not block). Added strictness (decision, not measurement): `scene-map.json` `noUnassignedContent` must be true (a content scene with no known trigger is an open dispatch) and no two ToDo steps may share the identical scene list. Also xrev-蒼天-b correction 1: an EObj issuer / receiver stays kind `EObj` and is never filed as an NPC. The Codex hw-300 shape was not used; the shape is the `playable.json` record shape (questId, name, nativeId, level, requirements, issuer, receiver, steps, rewards, capabilities, sceneMapFile null, enabled false) plus `e27hwo`.
- Scene map: `data/story/quests/scene-map.json` (all quests; the x-hw lanes use the MSQ-only `data/story/msq/scene-map.json`, same rules).

## Scope (selection rule)

Taken: JournalGenre 0 (feature / job intro / misc), 18 亞歷山大, 19 上古眾神, 20 瑪哈之影, 74 各族盟友：蒼天之章, 77 龍詩戰爭外傳, 81 非著名調查員：蒼天之章, 87 聖靈武器, 93 聖恩達利姆神學院記, 96 多瑪冒險者團, 98 / 99 重建伊修加爾德, 101 死者宮殿, 110 / 111 duty-unlock side quests, 114 支線任務：摩杜納 (grouping label INFERRED from the sheet's genre name). Not taken, and why:
- Beast tribe genres 49-54 (102 quests) -> owner lane c5-sys-beast-tribes. Levequest unlock 67642 -> c5-sys-leves. The 修復團 genre-53 chain is part of the former.
- Zone side quests, genres 113 and 115-121 (282 quests): counted only (`register.json` `notDefinedElsewhere`), no definitions. Question for the owner.
- Job / craft / gather chains (genres 154-195, 166 quests) -> job-* / doh-* / class-* lanes.
- **Role quests and custom deliveries do not exist in this expansion**: of the 820 named Expansion=1 quests (MEASURED, Quest + JournalGenre sheets) no JournalGenre name contains 職責 / 委託 / 顧客. Nothing to define for them.
- The 3 `excluded` ids of Codex's inventory are exactly 67645, 67646, 67659 (already defined by Codex's job-quests layer, `expansion-handoff/job-quests`, which xrev-蒼天-b reviewed). Their files here are data-only mirrors with the blockers; if the integrator takes the job-quests definition for them, drop these three files (one version: the job-quests one wins, because it owns the job chain).
- Quests for the three new jobs (67645 如何成為機工士, 67646 暗黑騎士的傳言, 67659 如何成為占星術師) are here as intro quests; their job chains belong to the job lanes. `QuestCatalog.ClassJobIds` has no ids 31 / 32 / 33 (MEASURED, ClientQuests.cs), so they are 先留 (job tie is INFERRED from the quest names).

| JournalGenre | name (sheet) | quests | 要改 | 先留 |
|---|---|---|---|---|
| 0 | (無名) | 13 | 0 | 13 |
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
| 114 | 支線任務：摩杜納 | 9 | 8 | 1 |

## Blockers (exact, per quest in `e27hwo.blockers`; counts over the 131 quests, kinds overlap)

territory-not-served 117, unserved-capability 78, unresolved-step 77, scene-dispatch-open 65, scene-unassigned 52, scene-dispatch-inferred 20, scene-shared 16, npc-placement-missing 14, reward-unexpanded 8, enemy-name-unbound 5, non-npc-endpoint 5, npc-name-empty 3, job-not-modelled 3.
- `territory-not-served`: no `data/original-client/npcs/<t>.json` for a territory the steps touch (64 distinct territories block steps; `register.json` `territories` lists 90 incl. area-marker territories; the 17 that have NPC data are 128-135, 138, 141, 146, 153, 155, 156, 198, 351, 418). Most wanted unserved territories (quests using it): see table below. MEASURED.
- `unserved-capability`: tokens derived from the steps: eobj-interact 77 quests (object or area marker or final EObj report), cutscene 47 (served), instance-duty 34 (an instance-entry step), hand-over 37 (served, needs `OF_QUEST_ALLOW_HANDOVER=1`), event-enemies 5, emote 3, quest-battle 1 (67824, QuestBattle id 5002 has no sheet row: OPEN). `FrontServedCapabilities` = guild-join, scene-zone-move, hand-over, cutscene (MEASURED, read from ClientQuests.cs by the builder).
- `scene-*`: the dispatch (which scene plays for which actor at which step) is server logic, not in the client scripts (rule text of scene-map.json). 66 of 131 have `complete=true`; `frontScenePlan` (a file `data/original-client/quests/scenes/<id>.json`, the front's own plan) exists for 0 of 131 (MEASURED).
- `enemy-name-unbound` (5): kills keep `bnpcNameId: null`; no BNpcName is bound (project rule: placement evidence is separate; none exists in the quest layer, "unknown: ... BNpcName lives in the quest LGB layer"). No name is invented.
- `non-npc-endpoint` (5), `npc-placement-missing` (14: accept / report NPC without a Level row), `npc-name-empty` (3: ENpcResident row with an empty name in the sheet; the name stays empty, OPEN), `reward-unexpanded` (8: relic quests, reward slot is a QuestClassJobReward link).
- Pending effects recorded, none applied by anything: 139 unlock-param (instruction names such as `UNLOCK_IMAGE_DUNGEON`, `SCREENIMAGE#`; meaning from the name only, OPEN), 14 duty-unlock (8 from the sheet `InstanceContentUnlock` via `data/story`, MEASURED; 6 INFERRED from an `INSTANCEDUNGEON#` param without an instance-entry step), 3 emote, 1 `otherReward` (專家技能), 1 general-action (精選).
- Prerequisites: 150 links in `previousStatus`: 107 inside this lane, 26 into the Heavensward main story (x-hw-1..4 lanes, none registered), 11 other unlisted, 3 defined in e25, 3 playable-listed. Only 67645, 67646, 67659, 67918 need no test grant. Raid chains (18 / 19 / 20) chain from 67205 (main story finale), so every one needs the main-story test grant.

| unserved TerritoryType | bg | place | quests using it |
|---|---|---|---|
| 419 | r2t2 | 伊修加爾德上層 | 27 |
| 886 | r1hx | 蒼天街 | 27 |
| 402 | a2f2 | 魔大陸阿濟茲拉 | 20 |
| 399 | d2f2 | 德拉瓦尼亞河谷地 | 19 |
| 478 | d2t1 | 田園郡 | 18 |
| 397 | r2f1 | 庫爾札斯西部高地 | 9 |
| 401 | a2f1 | 阿巴拉提亞雲海 | 9 |
| 398 | d2f1 | 德拉瓦尼亞山麓地 | 9 |
| 427 | r2e1 | 聖恩達利姆神學院 | 9 |
| 400 | d2f3 | 德拉瓦尼亞雲海 | 5 |
| 567 | a2e3 | 帕洛克繫留基地 | 4 |
| 568 | a2e4 | 利奧法德的房間 | 4 |

## The 36 要改 quests

| id | name | Lv | genre | capabilities | blocker kinds |
|---|---|---|---|---|---|
| 67012 | 踏雪而行 | 60 | 龍詩戰爭外傳 | hand-over | scene-dispatch-open,territory-not-served |
| 67630 | 她的寶物 | 60 | 亞歷山大 | cutscene | scene-unassigned,territory-not-served |
| 67632 | 專家之路 | 55 | 支線任務：摩杜納 | hand-over | scene-unassigned,territory-not-served |
| 67633 | 生命、精選，另一個答案 | 56 | 支線任務：摩杜納 | hand-over | scene-unassigned |
| 67634 | 打開新世界的大門 | 60 | 支線任務：摩杜納 | hand-over | scene-unassigned,territory-not-served |
| 67644 | 英雄敘事詩：機神城之章 | 60 | 支線任務：摩杜納 | - | scene-unassigned,territory-not-served |
| 67739 | 英雄敘事詩：蒼天之章 | 60 | 支線任務：摩杜納 | - | scene-unassigned |
| 67745 | 慈愛的神學生 | 60 | 聖恩達利姆神學院記 | hand-over | scene-dispatch-open,territory-not-served |
| 67747 | 其名聖靈武器 | 60 | 聖靈武器 | - | scene-unassigned,territory-not-served |
| 67764 | 神奇的能力 | 60 | 非著名調查員：蒼天之章 | cutscene | scene-dispatch-inferred,scene-shared,territory-not-served |
| 67790 | 英雄夢想詩：機神城之章 | 60 | 支線任務：摩杜納 | - | scene-unassigned,territory-not-served |
| 67817 | 登峰造極的魔神賽菲羅特 | 60 | 上古眾神 | hand-over | scene-unassigned,territory-not-served |
| 67822 | 維護天空的和平 | 60 | 瑪哈之影 | cutscene | scene-unassigned,territory-not-served |
| 67825 | 英雄敘事詩：雲廊之章 | 60 | 支線任務：摩杜納 | - | scene-unassigned |
| 67869 | 登峰造極的女神索菲亞 | 60 | 上古眾神 | hand-over | scene-unassigned,territory-not-served |
| 67876 | 英雄幻想詩：機神城之章 | 60 | 支線任務：摩杜納 | - | scene-unassigned,territory-not-served |
| 67900 | 戰神引領的聖戰 | 60 | 聖恩達利姆神學院記 | cutscene | scene-dispatch-open,territory-not-served |
| 67905 | 第一個家 | 60 | 非著名調查員：蒼天之章 | cutscene | scene-dispatch-inferred,scene-shared,scene-unassigned,territory-not-served |
| 67908 | 理想的每一天 | 60 | 非著名調查員：蒼天之章 | cutscene | scene-shared,scene-unassigned,territory-not-served |
| 67910 | 一段冒險的結束 | 60 | 瑪哈之影 | cutscene | scene-dispatch-open,territory-not-served |
| 67924 | 安息吧死者 | 60 | 死者宮殿 | cutscene | scene-unassigned |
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

Only 69262 is blocked by the territory alone (886 蒼天街, which also needs its own NPC data). The 5 `candidatesSceneOnly` quests are blocked by `scene-unassigned` (4) or `scene-shared` (1) alone. Everything else needs territory NPC data and scene evidence.

## What was checked, exactly what was run

- `python -I -B -X utf8 build_hw_optional.py --repo-root . --out <dir> --head 7f38cdb8`: 131 quests. Run twice into different dirs: byte-identical (determinism). It asserts the Quest.exh hash against `tools/story/tc-layout.json`. The sheet path is an argument (`--exd`), the default is derived from the repo root's parent; no user path in any data file.
- `check_hw_optional.py --repo-root . --defs <stage tree>` and again on the tree unpacked from the patch: **131 quests, 0 errors**. It re-reads the Quest sheet (Name byte exact incl. the private-use glyphs U+E0BE / U+E0BF, Id, ClassJobLevel, PreviousQuest, JournalGenre id and name, Expansion, ScenarioTree absence, IssuerStart, TargetEnd), ENpcResident names, Level rows (Object, Territory, X / Y / Z) for every recorded placement, EObjName, Item names (rewards), EventItem names, ContentFinderCondition names; rebuilds the folder and compares bytes; checks the set of files against the sheet-derived id set, register / blocker consistency, inertness, no private path text.
- `test_check_hw_optional.py --repo-root .`: 17 cases (clean copy passes + 16 mutations, each reported with the expected message: glyph stripped, level, previous, file removed, extra file, NPC name, enemy name bound, blocked quest flagged registrable, reward item name, duty name, private path, definition enabled, blockers emptied, blocked quest in register[], issuer id, hand edit via rebuild). About 55 s.
- Not run: `work/e14/run-suites.sh`, the game, any server, `tools/job_audit/check_enemy_names.py` (no enemy name is bound here), any .NET build or front test.

## Evidence labels

MEASURED: everything the checker re-reads (see above); the capability set and `ClassJobIds` read from ClientQuests.cs; scene-map facts; territory NPC-data presence; 820 / 516 / 131 counts; no role-quest or custom-delivery genre. INFERRED: genre grouping labels; duty-unlock from `INSTANCEDUNGEON#` without an instance-entry step; job tie of the three intro quests; the capability tokens (derived from ToDo target kinds, Lua trade / cutscene calls, QuestParams and the quest text "情感動作"); that `special` ToDo targets are instance entries. OPEN: any client behaviour; where the client stores unlocks; the meaning of `UNLOCK_*` / `HOW_TO_*` / `SCREENIMAGE#`; which scene plays when (all 131); BNpcName of every kill; the empty NPC names; QuestBattle 5002.

## Shortest live measurement for the top open item

The scene dispatch for the simplest quests, 67924 (accept at 鬼哭隊調查隊員 -> report at 調查隊員, both territory 153, cutscene in scene 2, scene-map `unassignedScenes` [2, 4]): grant 67093, accept and report; record every packet and which scene numbers the client plays at report time (does scene 2 play before turn-in scene 3?). Same for 67633 (trade scene 2 with 給酷酷薩姆的介紹信, event item 2001786; needs `OF_QUEST_ALLOW_HANDOVER=1`). That settles whether the `scene-unassigned` class (52 quests) blocks anything in the client. Without a front scene plan file the quest cannot be started at all (producer: the lane-scenes scene mapper, not part of this lane).

## Decisions that belong to the owner (conservative default taken)

1. Take the 282 zone side quests (genres 113, 115-121)? Default: no (counted only). 
2. Register candidates before the unlock systems exist? Default: register nothing (the unlock effects are pending and nothing applies them).
3. Relax `noUnassignedContent` / `scene-shared`? Default: strict (this keeps `register[]` empty; the 5 `candidatesSceneOnly` quests become 接 if relaxed, each still needing its test grant and a front scene plan).
4. Model MCH / DRK / AST (ClassJob 31-33) first? Default: the three intro quests stay 先留.
5. Systems that own these quests and do not exist: raid / alliance unlock and duty finder (genres 18-20, 110, 111), relic weapon chain (87, 14 quests, links unexpanded), 重建伊修加爾德 (98 / 99, territory 886), 專家 / 專家技能 (114).
