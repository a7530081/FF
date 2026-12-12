# Lane doh-CUL (烹調師 Culinarian class quests Lv1-50) - STATUS

Labels: MEASURED = read by the lane tool from a TC sheet / project dataset / Lua static decode; INFERRED = derived, not stated by a source; OPEN = no local source decides it. Nothing was played in a client or run against a server; all checks are engineering checks of data. HEAD a5c5cda (read-only git).

## Result
**0 quests registered, 13 held with exact gates.** The front serves {cutscene, guild-join, hand-over, scene-zone-move} (MEASURED `ClientQuests.cs:105`, re-read by the checker), and 12 of the 13 quests only need names in that set, but none is gate-free: the rules have no CUL class at all, and the served `hand-over` does not cover real crafted Items. A register entry would let CUL quests be accepted by any job and finished without the dish, so `register.json` has `registered: []` and a per-quest `allCapabilitiesServed` flag kept apart from `gateFree`.

## Patch (`doh-CUL.patch`, 16 NEW files, no shared file edited; `git apply --check` from the repo root: OK; also applied to an empty repo and `check` run there: 181 passed)
- `data/original-client/quests/e27-doh-CUL/{65727,65807,65790,65791,65793,65794,65795,65796,65802,65803,65804,65805,65806}.json` + `register.json`: every file `enabled:false, registered:false, live:false`; nothing reads the folder (inert). Each quest file holds names, issuer/receiver (Level row, position), actors with dataset cross-check, todos, scene kinds + scene-map row, rewards, `handOver` (NPC, sequence, items with count/HQ flag/filter, recipe, full ingredient tree with sources), `capabilitiesNeeded`, `missingCapabilities`, `gates`.
- `tools/e27-doh-cul/doh_cul.py` (`build`, `check`, `codex`), `tools/e27-doh-cul/test_doh_cul.py` (14 tests: positive, determinism, 7 negatives on a copy of the data, served-set parser).
- Run: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/e27-doh-cul/doh_cul.py check` (181 passed, 0 failed, 6 open) and `.../test_doh_cul.py` (14 passed, ~3 min; each negative rebuilds from the sheets). Sheets read through `tools/job_audit/local_excel.read_sheet` with the R10 schema JSON accepted only when EXH sha256 and every column offset/type match (same guard as Codex `extract.py`).
- Switches: none; to use, a writer moves a quest into `registered` only when its file has `gateFree:true` (no gate), and `check` must pass.

## The 13 quests (class file order; ids/names verbatim TC, MEASURED Quest sheet + data/story)
Chain: 65727 如何加入烹調師行會 (no previous) -> 65807 林格薩斯總廚師長 Lv1 -> 65790 Lv1 -> 65791 Lv5 -> 65793 Lv10 -> 65794 Lv15 -> 65795 Lv20 -> 65796 Lv25 -> 65802 Lv30 -> 65803 Lv35 -> 65804 Lv40 -> 65805 Lv45 -> 65806 Lv50 (each requires the one before; Quest sheet `ClassJobRequired` 15, category 烹調師 id 16). All NPCs are in `npcs/128.json` (查里斯 1000946 at the guild, 林格薩斯 1000947, 英厄姆 1000950, 梅提瑪伽 1000965, 黛文・達芙 1000956, 諾諾佩薩 1000973, 拉蒂莎 1001537, 濟濟瓦茲 1002079, 可可拉瑪 1000962) or `129.json` (羅絲 1003277, 茹布・艾波卡恩 1000899, 贊特海爾 1001029); names and positions equal the story data. Out of scope: 67579 來自領班的委託 (Lv50 but 蒼天, needs 65964).

| quest | Lv | hand-over item(s) at NPC (sequence) | recipe (CraftType 7) / recipe Lv | HQ |
|---|---|---|---|---|
| 65727 | 1 | - (YesNo join dialogue, no steps) | | |
| 65807 | 1 | - (turn-in 林格薩斯; YesNo + class unlock image in scene 1) | | |
| 65790 | 1 | 楓糖漿 4849 x1 -> 林格薩斯 (255) | 902 / 1 | no |
| 65791 | 5 | 鹽烤公主鱒 4660 x1 -> 英厄姆 (255) | 911 / 5 | no |
| 65793 | 10 | 渡渡鳥烤肉 4640 x2 -> 英厄姆 (255) | 926 / **11** | no |
| 65794 | 15 | 貓魅風味山珍烤串 4642 x1 -> 梅提瑪伽 (seq 3) | 940 / **16** | no |
| 65795 | 20 | 梅乾 4730 x1 -> 黛文・達芙 (255) | 954 / **22** | no |
| 65796 | 25 | 山羊肉排 4644 x1 -> 黛文・達芙 (255) | 964 / **26** | no |
| 65802 | 30 | 盜龍燻肉 4645 x1 -> 諾諾佩薩 (seq 3) | 977 / **32** | yes |
| 65803 | 35 | 香燴時蔬 4677 x1 -> 拉蒂莎 (255) | 986 / **37** | yes |
| 65804 | 40 | 血紅奇異果塔 4712, 魚糕 4733, 甘菊茶 4749 (x1 each) -> 拉蒂莎 (255) | 978 / 992 / 960 (Lv 33 / 40 / 24) | flag true |
| 65805 | 45 | 澤梅爾家風味焗菜 4679 x1 -> 拉蒂莎 (255) | 1503 / 44 | yes |
| 65806 | 50 | 水蜥肉排 4647, 清燉牛肉 4678, 獵人風味水蜥餅 4715, 王冠蛋糕 4713 (x1 each) -> 贊特海爾 (seq 5) | 1005 / 1006 / 1007 / 1003 (Lv 50 / 50 / 50 / 48) | flag true |

How read: counts and HQ flag from the Lua `GetNpcTradeItemInfo` rows `{RITEMk, count, flag}` (MEASURED, client-lua-static); the item filter from `GetTodoArgs`/`IsQualified` (`NUM_OF_ITEMS_FILTER_NQ_OR_HQ` for 65790-65796, `..._HQ` for 65802-65806 RITEM0). So 65802-65806 want HQ dishes (the meaning of the row flag and filter is INFERRED, the window text was not seen). Each of the 16 items has exactly one Recipe row, all CraftType 7 and all without special gates (Quest/ItemRequired/Secret book etc. all 0; checker asserts it). Ingredient trees (up to 3 levels) are in each file; every leaf is classified Recipe / GatheringItem->GatheringPointBase->GatheringPoint (territories, place names) / FishingSpot / GilShopItem (project `items/shops.json`) / MobDrop (reference tier `items/loot.json`, not TC-verified, no probability). Leaves with no source in any of these: none after the MobDrop edges; the five drop-only leaves are 山羊肩肉 4766, 盜龍腿肉 4767, 水蜥尾肉 4769, 水牛里肌 4768, 碧企鵝蛋 4775 (reference-tier only: where and at what rate they drop is OPEN).

## Gates (why nothing is registered)
1. `cul-class-not-modelled` (all 13; MEASURED, checker re-reads the C#): `QuestCatalog.ClassJobIds` has no ClassJob 15, no `progression/CUL.json`, and `QuestRules.CategoryJobs` does not list 烹調師 (the code comment says unlisted names do not restrict), so `AcceptBlock` would compare the SELECTED combat job's level and let any job take a CUL quest. There is no CUL level or exp.
2. `guild-join-admits-no-class` (65727): Quest sheet `ClassJobUnlock` = 0 (ARC/CNJ/THM are 5/6/7), so `GuildJoin` would complete the quest and unlock nothing. The scene text gate "complete the Lv10 class quest of your first combat class" (system talk 17, MEASURED) is not in the Quest sheet columns read; how it is enforced is OPEN. `guild-join-results.json` has no CUL entry. 65727 scene-map: incomplete (no basis).
3. `class-unlock-in-reward-scene` (65807): the actual "learned a new class" (UNLOCK_IMAGE_CLASS_CUL, HOW_TO_CLASS_CHANGE, recipe-book image) is in the reward scene 1 behind a second YesNo, not the single-step guild-join shape the front serves.
4. `hand-over-ignores-items` (65790-65806): `QuestRules.HandOver` checks step and NPC only, removes nothing and was written for EventItems (its own doc comment); these are normal Item rows that must be crafted, and crafting has no front entry (Codex README: not mounted). Never put these ids in `eventItemId`; the files use `itemId`.
5. `hq-dish-required` (65802-65806): see above; Codex `CompleteNormal` only makes normal quality and `TakeMaterials` refuses HQ stacks.
6. `scene-map-inferred-order` (65794, 65802, 65806): scene-map basis `inferred-order` for some steps. Others are `structure` / `speaker-join`. 65806 also has a cutscene (served) and 9 todos, three of them unnamed visiting 烏爾達哈 NPCs (商人/士兵/旅行者; ids not in the script defines: OPEN) in the lower decks.

## Codex crafting/gathering packs vs local sheets (`doh_cul.py codex`)
- No value mismatches: recipes 1, 2, 3 (CraftType 1 鍛造) and gathering points 30012, 30013, 32843 equal a fresh sheet read (6 agreements, 0 mismatches).
- Coverage gap, not a mismatch: the packs sample no CUL data. CraftType 7 (烹調) has 1003 Recipe rows, 0 in the pack; the gathering sample has no fishing (FishingSpot sheet lists items directly, 493 rows) and its items (3, 4, 5050, 5380, 5396, 5509, 28766) are not CUL quest ingredients.
- CraftType -> job: the pack never maps CraftType to a ClassJob (the caller passes `craftType`). MEASURED name pairing CraftType 0-7 = ClassJob 8-15 (木工..烹調 = 木工師..烹調師; CUL = CraftType 7 = ClassJob 15, abbreviation CUL); the check asserts all eight pairs. Mapping offset 8 is INFERRED from names only.
- Crystals: items 2-19 map to Crystals slot item-2 (`CraftingRules.cs`); sheet names confirm 2-7 shards (火冰風土雷水之碎晶), 8-13 crystals, 14-19 clusters. All 16 quest recipes use 火之碎晶 (2) and 水之碎晶 (7) (65790 only 火之碎晶).
- `simple` gate: all 16 quest recipes are simple (supported). 343 of the 1003 CUL recipe rows carry a gate and would return `unsupported-recipe`; no CUL row would make `extract.py` raise (no ingredient id <= 1 or negative amount).
- Level rule: `Start` refuses `level < recipe level`. Six quests (65793, 65794, 65795, 65796, 65802, 65803) need a dish whose recipe level is 1-2 above the quest level (the 6 OPEN lines of `check`), so at the quest's minimum level the player could not craft it under that rule. Whether the original game allows it is OPEN (the sheet cannot say).
- Normal quality only (Codex own statement); quality/progress/CP/exp are OPEN there. Real-game synthesis, gathering and the class's level source are not in the pack.

## Could not run / only a live session can answer
Not run: dotnet (no C# touched), the front tests, any client or server, `tools/job_audit/check_enemy_names.py` (no enemy). Questions: does the trade window show the HQ requirement and accept NQ for 65802-65806; the 65727 acceptance gate (first-class Lv10 quest) and what grants the class; whether a recipe above the quest level can be crafted; the 65806 visiting NPCs and the real scene numbers for 65794 / 65802 / 65806; where the five drop-only ingredients drop.

## Housekeeping disclosure
The session scratchpad is shared between lanes. While making my patch I ran `git init` / `rm -rf .git` inside `<scratchpad>/repo`, which held another lane's scratch tree (class-CNJ files), so that lane's scratch `.git` history is gone (their files remain; I re-initialised an index with them staged and removed my own files from it). Nothing in the repository tree was touched.
