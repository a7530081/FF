# Lane doh-ARM: 甲冑師 (ARM) class quests Lv1-50 + Codex crafting/gathering check

Result: inventory + closed per-quest definitions + checker. **Nothing is registerable**: `register` is `[]`. ENGINEERING CHECK ONLY: nothing was run in a client or server.
Name note: the task says 鑄甲匠; local TC ClassJob row 10 is 甲冑師 (Abbreviation ARM, journal genre 甲冑師任務, CraftType row 2 = 甲冑). The local name is used everywhere.

## Patch
`doh-ARM.patch` (plain `git apply`; `git apply --check` from the repo root = OK at the current HEAD with the writer's uncommitted edits present; 23 NEW files, no existing file edited):
- `data/original-client/quests/e27-doh-ARM/{65722,65809..65820,67574}.json`: 14 definitions in the playable.json key shape (questId, name, nativeId, level, requirements, steps, rewards, capabilities) + an `e27` block (item requirements, Lua scene kinds, actors with placement, unserved capabilities, labelled blockers). `tier: closed`, `sceneDispatch: OPEN`.
- `.../register.json`: `register: []`, `conditional` (65722), `closed` (13), `servedCapabilities`. `.../items.json`: per quest deliverables with recipe/ingredient tree. `.../codex-compare.json`: Codex check.
- `tools/e27-doh-arm/`: `_sheets.py` (own hash + offset/type verified reader), `_arm_data.py`, `build_arm.py` (writes ONLY to `--out`), `codex_compare.py`, `check_doh_arm.py`, `test_check_doh_arm.py` (6 tests).
Switches: none. Files are inert; nothing loads the folder. Do not merge anything into playable.json / definitions.

## Chain (MEASURED: data/story/jobquests/ARM.json, data/story/quests, local sheets)
65722 如何加入甲冑師行會 (guild join, 古・瓦娜蔻 128) -> 65809 赫・納恩薩首席造船師 (Lv1, class unlock) -> 65810 甲冑師的心得 (1) -> 65811 互相協助 (5) -> 65812 基礎中的基礎 (10) -> 65813 孤高的甲冑師 (15) -> 65814 甲冑師的驕傲 (20) -> 65815 優秀甲冑師的義務 (25) -> 65816 各自的前程 (30) -> 65817 動心的廚具 (35) -> 65818 挑戰再來 (40) -> 65819 個人勝負與行會危機 (45) -> 65820 甲冑師的信念 (50; follow-up gate: 希望的燈火 65964). 67574 魯莽的男子漢 is Lv50 but expansion 1 (蒼天), prerequisites 65820 + 65964, out of the 2.0 line: included as an OPEN note only. All NPCs of the 2.0 part are placed in npcs/128.json (67574: 5 unplaced actors incl. 貝納泰爾, 布蘭修提爾 variant).

## Required items (MEASURED: quest Lua GetNumOfItems / NpcTrade tables + Item/Recipe sheets; Item names verbatim from the TC Item sheet)
| quest | deliverable (count) | HQ | ARM recipe (row, Lv) |
|---|---|---|---|
| 65810 | 青銅錠 5056 (1) | no | 170 (1) (also BSM recipe 1) |
| 65811 | 青銅重盾 2226 (3) | no | 176 (5) |
| 65812 | 青銅板 5071 (12) | no | 173 (3) |
| 65813 | 黃銅開面盔 2680 + 青銅小圓盾 2231 (1 each) | no | 198 (16), 195 (15) |
| 65814 | 黑鐵重盾 2236 (1) + melded materia (Lua arg tail `...,1`; type unnamed in data = OPEN) | no | 200 (17) |
| 65815 | 白鋼錠 5058 (1) | yes | 225 (26) |
| 65816 | 白鋼鏈甲 3096 (1) | yes | 233 (28) |
| 65817 | 白鋼煎鍋 2502 (1) | yes | 261 (36) |
| 65818 | 秘銀胸甲 3149 (1) | yes | 1235 (39) |
| 65819 | 秘銀戰靴 3861 + 加固騎兵頭盔 2830 + 秘銀鎖甲靴 3868 (1 each) | yes | 271 (42), 283 (44), 275 (42) |
| 65820 | 鈷鐵鎖子鎧 3203 (1) with melded materia (Lua args `14,2,...,1`, meaning INFERRED) | yes | 295 (50) |
Counts: 65811 shows `< 3` in the check and `2=1` in the trade slot (INFERRED: slot quantity per row, 3 rows/units; OPEN); 65812 has no trade table in the Lua, count 12 from the `< 12` check and journal. Placeholder-only todo text 〔…〕 hides the items; ids came from `questParams RITEM*`.
Availability (items.json, depth 4): all 14 ARM recipes exist, all are Codex-"simple" (no Quest/secret-book/specialist gate), crystals 2..19 are shard/crystal/cluster names. Raw materials: ores/logs/etc. have GatheringPoint rows (16 gatherable items: 銅礦 5106, 錫礦 5107, 鋅礦 5110, 鐵礦 5111, 秘銀礦 5114, 綠金礦 5115, 鈷鐵礦 5116, 楓木原木 5380, 榆木原木 5385, 橡木原木 5390, ...) and/or shop rows (shops.json). Seven leaves have neither (only community MobDrop edges, not TC-verified, no probability): 蛛網 5345, 毒蜥蜴的粗皮 5306, 駿鷹筋腱 5321, 疣豬的粗皮 5303, 山羊的粗皮 5296, 綿羊毛 5347, 白鬃毛 5349 (needed for 65816, 65819, 65820 sub-recipes). Crystal sources not traced (OPEN). Market-board-only items: OPEN.

## Why closed (all MEASURED from code/data unless tagged)
1. **craft-item**: the served `hand-over` is the event-item shape (65839; QuestTradeMulti.cs:10, "event items are quest-variable nibbles"). ARM hands over inventory Items with quantity + HQ filter (+ materia args). No crafting/gathering front exists (Codex packs are unmounted offline rules). Obtaining the deliverable is impossible on this route, so every 65810-65820 stays closed.
2. **class-unlock** (65809): `CLASSJOB 10`, UNLOCK_IMAGE_CLASS_ARM, GEARSET_UNLOCK, recipe-book unlock; ARM is not in `ClientQuests.ClassJobIds`, `CategoryJobs` has no 甲冑師 entry (so no class restriction either), no DoH class state.
3. **65722**: only served capability (`guild-join`) but conditional, not registered: absent from playable.json and guild-join-results.json (nine DoW/DoM classes only), the state after joining is undefined and it would offer a quest chain that cannot continue. Its Lua condition is `0 <= GetClassLevel(CLASS_JOB_ARMOURER)` (same shape as 65717).
4. Scene order of every hand-over scene unmeasured (NpcTrade answer carrier M2); `sceneDispatch` OPEN. 65813/65820 also contain cutscene/camera scenes (65820 scene 4 cutscene, NCUT_EVENT_001 32).
5. Not touched: 65813 迪爾斯特威達 detour etc. are plain talks and would be served, but sit behind 65812.

## Codex packs vs local sheets (codex-compare.json; work/codex untouched)
VALUE MISMATCHES: **0**. Re-read from the sheets: crafting recipes 1, 2, 3 (CraftType, level, result, amount, materials) and gathering points 30012, 30013, 32843 (base, territory, type, level, slot rows) equal the Codex `out/*.json`.
COVERAGE GAPS (not errors):
- no ARM recipe in the sample (recipes 1-3 are CraftType 1 = 鍛造); ARM has 1473 recipes, 914 pass the pack's `Simple` gate, all 14 quest recipes pass.
- `CraftingRules.Start(…, craftType, level)` has no ClassJob -> CraftType mapping; ARM 10 -> CraftType 2 is INFERRED (names 木工師/木工 ... 烹調師/烹調 share order; CraftType sheet has no link column).
- `CompleteNormal` produces NQ only; quests 65815-65820 require HQ deliverables.
- no materia meld state (65814, 65820); hand-over of inventory items not served.
- gathering sample covers 1 of 16 gatherable quest materials (楓木原木 5380); `GatheringRules.Open` needs a host-verified instance, none exists.
- Not checked (OPEN): recipe-book unlocks, crafting EXP, skill rows of ARM actions.

## Ran / could not run
Ran (scratch outside the repo, Python = work/original-client-study/venv, `-I -B -X utf8`): `build_arm.py` (14 closed/conditional, 0 registered), `check_doh_arm.py` issues 0 (also after `git apply` into an empty scratch git repo with `E27_ARM_ROOT` pointing at the repo), `test_check_doh_arm.py` 6/6 (incl. negative: forced registration of 65812 and a tampered name both fail), `git apply --check` OK. Reads only: install EXD (read-only), data/, work/codex/systems.
Could not / did not run: .NET, run-suites, game, server, client; no scene/hand-over behaviour was observed.
Test env: `E27_ARM_ROOT` (repo root, default parents[2]), `E27_ARM_DATA` (generated folder). After `definitions`/sheets change regenerate: `python tools/e27-doh-arm/build_arm.py --out data/original-client/quests/e27-doh-ARM`.

## Questions only a live session can answer
- Does the client accept an NpcTrade of crafted inventory items (HQ filter, count 12, materia args) and what answer does it send; does `GetNumOfItems` need the item in the bag at talk time?
- What does 65722/65809 do client-side for a class with no server class state (class-change prompt, recipe book, UNLOCK_IMAGE)?
- Which materia (types for 65814 and `14,2` for 65820) is meant; does 65811 want 3 or 1 per trade row?
