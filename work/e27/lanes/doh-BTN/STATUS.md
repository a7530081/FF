# doh-BTN (Botanist, TC 園藝師, ClassJob 17) class quests Lv1-50

Lane folder: work/e27/lanes/doh-BTN/. Patch: `doh-BTN.patch` (18 new files, `git apply --check` from repo root: OK, writes nothing). Nothing was played, no server/game started. Labels: MEASURED (file / sheet row) / INFERRED / OPEN.

## What the patch adds (all NEW files, inert)
- `data/original-client/quests/e27-doh-BTN/<id>.json` x13: per-quest definition (schema `e27-doh-quest/1`): issuer, ToDo list, RITEM requirement (item id, TC name, count, supply), rewards, journal text, lua-static scene roles, capabilities, blockers.
- `.../register.json`: default-off merge list (`registerNow:false` for every quest, 5 gates G1-G5, BTN guild-join return shape). Not read by any host; playable.json, ClientQuests.cs and event_flow.py are untouched.
- `.../codex-gathering-crosscheck.json`: Codex gathering pack vs local sheets.
- `tools/e27-doh-BTN/{build_btn.py,_sheets.py}` (regenerates everything, read-only, validates EXH sha256 + offset/type per field via tools/job_audit/local_excel) and `tests/e27-doh-BTN/check_btn.py` (regeneration byte-compare + 80 consistency checks).
No switches: nothing reads these files until an integrator wires them.

## Chain (MEASURED data/story/quests/quests/<id>.json + data/story/scenes/<id>.json; names verbatim TC)
Order: 65729 -> 65539 -> 65744 -> 65540 -> 65541 -> ... -> 65549 (each previous = the one before). All issued by 弗弗茶 (1000815, 格里達尼亞舊街 territory 133) except 65729 (萊昂索 1000294).

| id | name | Lv | requirement (RITEM; count is text-parsed) | supply in local sheets |
|---|---|---|---|---|
| 65729 | 如何加入園藝師行會 | 1 | guild-join YesNo (scene 0 return = select(GetClassLevel(CLASS_JOB_HARVESTER)) result idx 6) | - |
| 65539 | 首席園藝師弗弗茶 | 1 | talk only; unlocks gather book, class change, gear set | - |
| 65744 | 園藝的恩惠 | 1 | 乳膠 5509 x10 to 弗弗茶 | 採伐 Base lvl5 (148 翡翠湖濱, 154 私語巨木); gil shops 262177, 262462 |
| 65540 | 帶上笑容 | 5 | 楓樹樹汁 5498 x10 to 西塞莉 | 採伐 lvl5 (154 私語巨木); 9 gil shops |
| 65541 | 戰前的準備 | 10 | 烏鴉之羽 5352 x10 to 西塞莉 | 採伐 lvl10 (148 翠淚擇伐區); 3 shops |
| 65542 | 自私自利的下場 | 15 | talk 阿爾巴加斯特, 馬鬱蘭 4832 x10 to him, report 弗弗茶 | 割草 lvl15 (148 彎枝) |
| 65543 | 園藝師的修養 | 20 | 1級碳化黑暗物質 5599 x15 to 桑德雷 | 採伐 lvl20 (138 骷髏谷) (also a 碎石 row, 134) |
| 65544 | 飄上雲海的芳香 | 25 | 甘菊 5542 x15 to 桑德雷 | 割草 lvl25 (139 橡樹原) |
| 65545 | 自然的洗禮 | 30 | talk 索琉斯, 鱷梨 4813 x15 to 弗弗茶 | 採伐 lvl30 (153 沉默花壇) |
| 65546 | 凱旋的晚宴 | 35 | 月桂 4839 x20: show 弗弗茶, hand 亞妮, report (2 trade scenes) | 割草 lvl35 (146 穢水) |
| 65547 | 菜餚中的回憶 | 40 | 櫛瓜 4792 x20: show 弗弗茶, hand 亞妮; event item 特製香燴時蔬 2000569 to 弗弗茶 (2 trades + event item) | 割草 lvl40 (137 接雨草樹林) |
| 65548 | 戰火仍未平息 | 45 | talk 加文, 槲寄生 5536 x20 to 弗弗茶 | 採伐 lvl45 (155 白雲崖) |
| 65549 | 希望的種子 | 50 | talk 亞妮 / 魯瓦泰盧安, 雲杉原木 5395 x3 shown to 魯瓦泰盧安, find 困擾的木工師, EObj 2001899 (name empty), cutscene NCUT_EVENT_001 (cutb clshrv50010) | 採伐 lvl50 (155 神意之地, "unspoiled" stars 1); 3 more Base rows (lvl60) have only placeless territory-1 points (INFERRED: template rows) |

No required item has a Recipe row (0 recipes for all 11): all are gathered, so crafting packs are not involved. Rewards (gil, EXP factor, tools, optional items) are in each file (MEASURED local Quest sheet); EXP amount stays OPEN (needs ParamGrow).

## Register (register.json)
Capability tags use the served vocabulary of ClientQuests.FrontServedCapabilities (MEASURED ClientQuests.cs:105: guild-join, scene-zone-move, hand-over, cutscene; talk/report carry no tag). `servedOnly:true` for 65729, 65539, 65744, 65540-65546, 65548. Not served-only: 65547 (event item grant), 65549 (cutscene + EObj + event item). Even the "served-only" ones are `registerNow:false` because of these blockers:
- G1 ClientQuests.ClassJobIds has no BTN (MEASURED list at ClientQuests.cs ~line 90, combat jobs only), so classJobRequired=17 / ClassJobCategory 18 cannot be evaluated. Code change, not in this patch.
- G2 scene->step mapping is INFERRED (order only). `work/lane-scenes/scene_mapper.py` was not run for these 13 and no `scenes/<id>.json` exists. Reward/cutscene scenes of most quests are in-engine staged scenes (CreateCharacter/PlayCamera); whether the front plays them without the PlayCutScene tag is OPEN.
- G3 hand-over quantity: text-parsed from the TC journal; the Quest-sheet quantity column is unread (OPEN). 65546/65547 have two trade scenes with one RITEM (the "show 弗弗茶" trade is assumed to be the same item: INFERRED); `ClientQuests.HandOver` advances at the first NPC (wp-handover-eobj.md section 0.2).
- G4 no way to obtain the items: gathering pack is default-off and unapplied; no BTN gathering rules in src.
- G5 OF_QUEST_ALLOW_HANDOVER=1 gate.

## Codex pack check (work/codex/systems/gathering/out/points.json vs local sheets; MEASURED by the builder)
- EXH header hashes of all five sheets equal the pack's (headersMatch true). All 3 points (30012, 30013, 32843): base, territory, type, typeName, level, place, pointType, count column, subcategory, and per slot gatherRow / item / itemLevelRow / hidden / name all equal the sheets. No omitted non-empty slot. **Mismatches: 0.**
- Coverage gap (not an error): the pack has only 2 Botanist nodes (30012, 30013, 採伐, 148); of the 11 quest items only 乳膠 5509 (65744) appears in them. The other 10 have no pack node, so the pack cannot supply 65540-65549 as it stands. 32843 is 採掘 (Miner).
- Rule-pack gap: the pack takes the tool category from the host. No local sheet links GatheringType to ClassJob (GatheringType has Name/IconMain/IconOff only), so "採伐/割草 = BTN" is INFERRED; ClassJobCategory 18 (BTN true) / 32 (MIN, BTN, FSH true) and ClassJob 17 (BTN, DohDolJobIndex 1, StartingLevel 1, UnlockQuest 0) are MEASURED. UnlockQuest 0 means the class unlock is purely the 65729/65539 chain (INFERRED).
- Crafting pack: not relevant to BTN except that no BTN quest item is a recipe result; the crafting sample was not otherwise examined.
- Text vs sheet (OPEN, not a proven mismatch): 65744 text puts 乳膠 near 青貉門/黃蛇門, the sheet's places for 5509 are 翡翠湖濱 (148) and 私語巨木 (154) (the pack's 30012/30013 are 148 place row 68). Landmark naming, unresolved.
- 5599 (名: 1級碳化黑暗物質) has gathering rows in sheet; 65543 text says Skull Valley (骷髏谷, 138) matches the 採伐 row.

## Ran / could not run
Ran: build_btn.py (13 quests, 0 mismatches), check_btn.py in a scratch skeleton of the repo (81 PASS lines, ALL PASS), `git apply --check`. Could not / did not: apply the patch to the main tree, run the .NET rules, start the front, or play. Nothing here proves client behavior.

## Questions only a live session can answer
1. Does the original client send NpcTrade with the Lua-side GetNpcTradeItemInfo count taken from the quest sheet (what quantity does the window demand for 5509 etc.)?
2. Are the staged final scenes of 65744-65548 played by the existing scene replay, and do the "show item" (查看) scenes of 65546/65547/65549 consume the item?
3. Do the BTN class-change flow (65539 HOW_TO_CLASS_CHANGE / GEARSET_UNLOCK 1905 / gather-note unlock log 1094) need server packets beyond the quest tail?
