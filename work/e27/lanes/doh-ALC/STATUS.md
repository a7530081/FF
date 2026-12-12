# Lane doh-ALC (鍊金術師 ALC class quests to Lv50 + Codex crafting/gathering pack check), E27 patch lane

Date 2026-12-12. Patch lane: nothing in the main tree was touched; only this folder was written. No game, server or listener was started; no .NET was run (no C# touched).
Labels: MEASURED = installed TC sheet row (R10 column names used as clues, each field accepted only after EXH sha256 + offset/type check) or decoded client Lua (data/story/scenes) or a repo data file; INFERRED; OPEN. Nothing here is client behaviour.

## Result
`register.json` has `register: []`. None of the 13 ALC quests to Lv50 can be registered, for three reasons that all hold at once (MEASURED, file:line below):
1. No ALC class exists server-side: `QuestCatalog.ClassJobIds` (ClientQuests.cs:89) and `StoryQuests.ClassJobIds` (StoryQuests.cs:142) have no ALC (14); `data/jobs/` has no crafter; `CategoryJobs` (ClientQuests.cs:367) has no 鍊金術師 key (the category would restrict nothing); `guild-join-results.json` has no ALC row; Quest sheet row 65726 `ClassJobUnlock` = 0 (65719 has 7), so `RunService.GuildJoin` would unlock nothing.
2. `QuestRules.HandOver` (ClientQuests.cs:548-560) checks only that the NPC is a step target and removes nothing; ALC hand-overs give real inventory Items (not 2000xxx event items), so a registered copy would complete empty-handed.
3. Crafting, gathering, crafting EXP, class change by equipping the crafter tool are not wired (Codex packs are unapplied proposals).
The definition files are therefore delivered inert and carry a closed tag (`doh-class-alc`, plus `inventory-item-hand-over` on hand-over quests) outside `FrontServedCapabilities`, so even a loaded copy is never offered.

## Patch
`doh-ALC.patch` (14 NEW files, `git apply --check` from the repo root: OK; against HEAD f2baac1 + the writer's uncommitted tree):
- `data/original-client/quests/e27-doh-ALC/{65726,66111,66113,66114,66116,66119,66184,66185}.json`: playable.json-shaped plan() entries (group `doh:ALC`, steps, scenes, playPlan, rewards verbatim from the Quest sheet) + an `e27` block (flags all false, `itemRequirements`, `sceneStructure`, `closedCapabilities`, `blockers`). Item requirements are only in `e27`, never in `tradeItems.eventItemId`.
- `.../register.json`: empty `register`, per-quest status for all 13 quests (5 stay without a definition, with reasons), `codexPackFindings`, `materialAvailability`, `integrationNotes`.
- `.../alc-requirements.json`: per quest the RITEM slots (filter, quantity, positional args verbatim) and per item: every Recipe row (all craft types), gil shops WITH sellers, GatheringItem/Point rows (type, level, points, plain vs bonus/subcategory points), pack-reference mob drops.
- `tools/e27/doh_alc/{alc_lib,build_doh_alc,check_doh_alc,test_check_doh_alc}.py`: builder (writes to `--out`, never in place), checker (`--root`, `--data`, `--no-sheets`, `--json`, `--codex`), 9 unittests.
Switches: none. Nothing reads these files at runtime; inert until someone loads a definition file. Regenerate: `python -I -B -X utf8 tools/e27/doh_alc/build_doh_alc.py --root <repo> --out <dir>`.

## The 13 quests (ids/names verbatim from data/story/quests, = Quest sheet; all at 塞文利安 1002299 Level 3987402, territory 131, unless noted)
| id | name | Lv | what the quest needs (client Lua) | local availability (alc-requirements.json) | status |
|---|---|---|---|---|---|
| 65726 | 如何加入鍊金術師行會 | 1 | YesNo join at 迪特里希 1002281 (Level 3643126, 131); scene branches on `IsQuestAcceptQualified` (refusal text: a 10-level quest of the first battle class) | none | def, closed (no ALC guild row, ClassJobUnlock 0, accept rule not in AcceptBlock) |
| 66111 | 偏執的鍊金術師塞文利安 | 1 | talk 迪特里希 -> 塞文利安; pays 風化蒸餾器 2467, gil 115; text: class changes by equipping it | n/a | def, closed (class change by equip) |
| 66113 | 純水是一切鍊金術的開始 | 1 | 蒸餾水 5487 x1, NQ_OR_HQ | recipe 1101 Lv1 (渾水 5488 + 水之碎晶); sold by 弗里德烏里希 shop 262202 (3 gil); 渾水 sold by 艾絲米奈特 1004418 shop 262177 (14 gil; journal text names her) and mined (採掘 Lv5) | def, closed |
| 66114 | 第二準則 | 5 | 解毒藥 4564 x3, NQ_OR_HQ | recipe 1108 Lv5 (x3 per craft; 岩鹽, 毒蛇, 水/雷碎晶); sold by 拉拉琦亞 shop 262200 (39 gil) | def, closed |
| 66116 | 不務正業的行會會長 | 10 | 蜂蠟 5515 x12, NQ_OR_HQ | recipe 1115 Lv10 (x1 per craft = 12 crafts, 36 蜂巢); no Ul'dah seller (3 shops elsewhere) | def, closed |
| 66117 | 調製的責任人 | 15 | 智力之藥 4597 + 巧力之藥 4595 (journal: 1 each; Lua has a count only for RITEM0), hand-over at 塞文利安 then 阿爾達拉 1003926 (Level 4087358) | recipes 1126 Lv16, 1127 Lv17 (above quest Lv15); both sold by 拉拉琦亞 (108 gil) | closed, no def (second hand-over scene unmapped; count at 2nd NPC OPEN) |
| 66118 | 巴術士與鍊金術 | 20 | 雕花硬革魔導書 2149 x1, filter NQ_AND_HQ + positional arg list ending 1 (a melded materia: INFERRED) | recipe 1131 Lv20 (needs 硬革魔導書 2147, 紫杉原木 5386 only gatherable 採伐 Lv20); also sold by 捷勒斯・加格諾特 shop 262722 | closed, no def |
| 66119 | 無味且危險的追求 | 25 | 泡鹼 5522 x1, **HQ** | recipe 1141 Lv25 (氣泡水 5491 only mined 採掘 Lv25, no shop); not sold | def, closed (HQ) |
| 66120 | 毒藥的愉悅 | 30 | 失明毒藥 4575 x3 **HQ**, hand-over 塞文利安 then 瓦・布莉亞 1003927 (Level 4088040) | recipe 1134 Lv21 (x3/craft); not sold | closed, no def |
| 66183 | 助手的職責 | 35 | talk 迪特里希, talk 塞文利安, 高級乙太藥 4556 x1 **HQ** | recipe 1160 Lv35 (風茄 割草 Lv35, 諾菲卡槲寄生 採伐 Lv25: gather only); NQ sold by 拉拉琦亞 (432) | closed, no def |
| 66184 | 更深一步的線索 | 40 | 剛力之妙藥 4599 x3 **HQ** | recipe 1157 Lv33 (x3/craft); not sold in 131 | def, closed (HQ) |
| 66185 | 禁忌的研究 | 45 | 智力之秘藥 4607 / 意力之秘藥 4608 / 耐力之秘藥 4606, journal 1 each, **HQ** (Lua count only for RITEM0) | recipes 1178 Lv45, 1173 Lv44, 1179 Lv46 (above quest Lv45); 布丁的肉 5558: no local source at all | def, closed (HQ, OPEN source) |
| 66186 | 一瞬間的奇蹟 | 50 | 綠葉紫檀幻杖 1987 x1 **HQ** + positional args `25, 2, 0.., 1` (meaning OPEN), 4 NPC steps, cutscene scene 9 | recipe 1547 Lv49 (植物成長劑3型, 紫檀枝, 六識之血 [pack-reference drop only], 意力之秘藥) | closed, no def |
Quantities/filters: MEASURED from `GetTodoArgs`/`IsQualified`/`GetListenItems` in data/story/scenes (filter names only; "HQ"/"NQ_OR_HQ" meaning INFERRED from the name). Sheet ToDo qty is 1 everywhere, so the Lua is the only source for 3 (66114, 66120, 66184) and 12 (66116).

## Codex crafting/gathering packs vs local sheets (work/codex/systems/handoff/apply-order.md items 6 and 8) - mismatches for ALC
1. MEASURED: crafting sample = Recipe 1,2,3, all CraftType 1 (鍛造); `extract.py` hard-codes `{1,2,3}`; ALC coverage 0. Gathering sample = points 30012/30013/32843: no ALC-chain material.
2. MEASURED: `CraftingRules.Start(…, craftType, level)` takes craftType from the caller; the patch never mentions ClassJob. Sheets give the mapping: ClassJob 8..15 -> DohDolJobIndex 0..7 = CraftType 0..7 (ALC 14 -> 6 -> 鍊金).
3. MEASURED: `CompleteNormal` is NQ only; HQ is required by 66119, 66120, 66183, 66184, 66185, 66186 (every needed Recipe has CanHq). No quality/CP model.
4. MEASURED: `Start` refuses `level < Recipe level`; 66117 (recipes Lv16/17 at quest Lv15) and 66185 耐力之秘藥 (Lv46 at Lv45) cannot be crafted at the quest level (66117's items are shop-sold in 131).
5. INFERRED: `GatheringRules.Open` compares `node.Type == toolType` (GatheringPointBase.GatheringType 0 採掘, 1 碎石, 2 採伐, 3 割草); MIN/BTN each own two types and `DohDolJobIndex` is 0/1, so no scalar tool type fits a class and the pack has no class->type table. ALC chain raw materials need 採掘 (氣泡水, 渾水), 碎石 (岩鹽, 朱砂, 鐵沙, 榴彈怪的灰), 採伐 (蜂巢, 榆木原木, 紫杉原木, 諾菲卡槲寄生, 紫檀枝), 割草 (毒蛇, 草棉, 風茄, 金錢蘑, 黑蠍).
6. MEASURED: `Open` refuses any node with a bonus or GatheringSubCategory ("special-node-unverified"); for the ALC-chain items 2-4 of 4-10 nodes per item (about half) are refused (register.json materialAvailability).
7. MEASURED: 布丁的肉 5558 has no local source (OPEN); 六識之血 5494 and 惡精靈的翅膀 5553 only as pack-reference (LuminaSupplemental) mob drops without probability.
Crafting `Recipe` rows needed are in alc-requirements.json (`alcRecipes`); they are all ungated ("simple": no quest/item/status/secret-book/specialization/expert gate), so the pack's `Simple` filter would accept them.

## What I ran
- `build_doh_alc.py --root D:/Download/remake --out <scratch>`: wrote 8 definitions + register + requirements.
- `check_doh_alc.py --root D:/Download/remake --data <staged data> --codex`: 100 checks, 0 failures, registered `[]` (95 without `--codex`). Negative tests (tampered sheet name, quantity, quest name, removed closed tag, force-registered 66113): each fails as intended. `test_check_doh_alc.py`: 9 tests OK (run in a scratch copy with `E27_ROOT=D:/Download/remake E27_DATA=<staged data>`).
- `git apply --check work/e27/lanes/doh-ALC/doh-ALC.patch`: OK.
Not run: .NET, any game/server, the writer's suites. After applying, rerun the checker with no `--data`.

## Questions only a live session can answer
1. Is the NpcTrade answer for an inventory item (ret#4 == 1 carrying item slot/quantity) different from the event-item trade (M2 still unmeasured)? Which fields name the traded stack (HQ flag, quantity)?
2. Does the original client refuse the trade itself when the HQ filter is not satisfied, or only the Lua `IsQualified` (UI "QUALIFICATION_ITEM")?
3. Meaning of the positional args after the filter (`..., 1` in 66118/66186, `25, 2` in 66186): OPEN.
4. Count needed at the second hand-over NPC (阿爾達拉 66117, 瓦・布莉亞 66120) and whether the first hand-over consumes the items.
5. How crafter class change by equipping the tool is announced on the wire; what `IsQuestAcceptQualified` of 65726 evaluates.
