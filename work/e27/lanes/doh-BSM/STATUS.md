# e27 lane doh-BSM (crafter class quests to Lv50, plus a check of Codex's crafting/gathering packs)

Patch lane: nothing in the main tree was touched except this folder. ENGINEERING CHECK ONLY: nothing was run in the client, no server or listener was started, no .NET was needed (no src change).
Labels: MEASURED (file:line / sheet row / decoded client Lua), INFERRED (rule stated), OPEN (nothing local settles it).

Name: ClassJob row 9 is **鍛造師** (TC name, MEASURED); the lane label 鍛鐵匠 does not occur in the local data, so every file uses 鍛造師.

## Result in one line
`register.json` -> `register: []` on purpose. 13 definition files are delivered inert (65721 guild join + the 12 chain quests 65827-65838), each with the item requirements decoded from the client Lua. Only 65721 and 65827 need served capabilities alone; the other ten need real-item hand-over, HQ, materia or order-dp measurements that nothing local provides.

## Patch
`doh-BSM.patch` (plain `git apply`; `git apply --check` from the repo root passes at HEAD b0fb1bd with the writer's uncommitted edits present; ADDS 35 new files, edits none; applied into an empty scratch dir the 17 tests pass there too):
- `data/original-client/quests/e27-doh-BSM/`: `<id>.json` x13 (the plan() definition of `work/e25d/tools/build_playable_e25d.py` in the installed definitions-e25d shape + an extra `e27` block: flags, requiredCapabilities, itemRequirements, corrections, blockers, open), `scenes/<id>.json` x13 (scene maps in the installed `quests/scenes` shape, work/lane-scenes `build_one`), `requirements.json` (item -> recipes, material availability), `codex-compare.json` (14 checks), `register.json`.
- `tools/e27-doh-bsm/`: `doh_bsm_common.py`, `gen_inputs.py` (regenerates records/scenes/definitions in a scratch dir with the project's own tools, copied and string-patched with asserted anchors; deterministic: two runs byte-identical), `build_doh_bsm.py`, `codex_compare.py`, `check_doh_bsm.py`, `test_doh_bsm.py` (17 tests).
Switches: none. Nothing loads `e27-doh-BSM` (no loader; every `e27.enabled/registered/live` = false). Not edited: playable.json, definitions, QuestCatalog, bridge_front, scenes/.

## The quests (MEASURED: data/story/jobquests/BSM.json, data/story/quests/quests/<id>.json, data/story/scenes/<id>.json hooks)
All issued by 布瑞賽爾 (1000997, territory 128 上層甲板, placed in npcs/128.json at the Level-row position; checker confirms name/id/position within 0.01) unless noted. NpcTrade items below are REAL inventory items (client Lua RITEM, `GetNpcTradeItemInfo` / `NpcTrade`), not event items.

| id | name | Lv | hand-over (item, count, quality filter) | recipe (BSM, CraftType 1) | scene map | register |
|---|---|---|---|---|---|---|
| 65721 | 如何加入鍛造師行會 | 1 | none (guild-join, issuer 蘭多沃夫 1000995) | - | order-dp (single scene) | eligible (guild-join) |
| 65827 | 鍛造師布瑞賽爾 | 1 | none (talk 蘭多沃夫 -> 布瑞賽爾), reward 風化橫頭錘 2340 | - | structure | eligible (talk only) |
| 65828 | 鍛鐵與煉人 | 1 | 青銅錠 5056 x1, NQ_OR_HQ | recipe 1 (Lv1): 2 銅礦 + 1 錫礦 + 1 火之碎晶 | structure | held |
| 65829 | 製品與精度的關係 | 5 | 青銅橫頭錘 2341 x3, NQ_AND_HQ | recipe 11 (Lv5) | structure | held |
| 65830 | 重要的小零件 | 10 | 青銅鉚釘 5091 x12, NQ_OR_HQ (count from `NpcTrade(...,RITEM0,12,false)`) | recipe 5 (Lv3) | structure | held |
| 65831 | 布瑞賽爾的野心 | 15 | 青銅騎兵劍 1605 + 青銅刺柄雙刃斧 1753, to 費茲阿爾 1001005 | recipes 38 (Lv13), 39 (Lv14) | structure + join | held |
| 65832 | 職業工具與鍛造技術 | 20 | 黑鐵橫頭錘 2344 x1 with 1 melded materia | recipe 52 (Lv18) | structure | held |
| 65833 | 提高品質的目標 | 25 | 白鋼錠 5058, **HQ only**, to 費茲阿爾 | recipe 87 (Lv26 > quest Lv25) | structure | held |
| 65834 | 大富豪的訂單 | 30 | 黑鐵陸行鳥手斧 2551 HQ to 庫斯維布 1000971 | recipe 100 (Lv29) | **order-dp (seq 2)** | blocked |
| 65835 | 費茲阿爾的愛好 | 35 | 白鋼長刃斧 1778 HQ to 費茲阿爾 | recipe 127 (Lv35) | structure + join | held |
| 65836 | 令人憧憬的鐵錘 | 40 | 革柄白鋼鳥嘴錘 2350 HQ | recipe 1186 (Lv38; ingredient 白鋼鳥嘴錘 2349 = reward of 65835) | structure | held |
| 65837 | 送給美女劍士的禮物 | 45 | 鈷鐵指虎 1723 + 海盜巨斧 1796 + 鈷鐵賽施爾長刀 1659, all HQ, handed TWICE (費茲阿爾 seq 2, then 繆麗爾 1001539 in territory 129 seq 255) | recipes 157 (Lv42), 159 (Lv43), 158 (Lv43) | structure + join | held |
| 65838 | 鑄入利劍中的心意 | 50 | 鈷鐵翼劍 1663 HQ with melded materia (args 16, 2) to 費茲阿爾 | recipe 168 (Lv49) | **order-dp (seq 2, 4)** | blocked |
| 67543 | 鍛造師與管家 | 50 | not authored | - | - | blocked: 蒼天 quest, previous 65838 + MSQ 65964 希望的燈火, territory 419 |

Each recipe row, the full ingredient trees to leaves and the per-item availability (vendor rows in shops.json, GatheringItem/Base/Point rows, community mob drops, other crafters' recipes) are in `requirements.json`. Examples: 銅礦/錫礦 sold by 斯密德海穆爾 (1000996, territory 128; the quest text says the same); 野豬革 (LTW recipe 406), 鈷鐵錠 (BSM 153 / ARM 273), 鬼膠 (ALC 1150), 蛋殼磨刀石 (GSM 826), 紅木木材 (CRP 1083) are craft-only; shards have no vendor row.

## Corrections to what the tools generated (all recorded in each file's `e27.corrections` and re-derived by the checker)
1. 65837 seq 2: plan() types it `investigate` (from the ToDo text 查看) and tags `eobj-interact`; the Lua hands items to ENpc 1001005 at SEQ_2 (GetNpcTradeItemInfo + NpcTrade scene 3) and targetEobj is empty -> typed `deliver-item`, capability `hand-over`.
2. 65834/65838: the scene mapper's `tradeItems` placeholder `ITEM0` (eventItemId null) is dropped; the real items are the RITEM rows.
3. Every quest whose report step hands items over carries `hand-over` in `capabilities` (plan() only tags `deliver-item` steps; 26 installed quests have the same untagged shape, not changed here).
4. 65721 is rewritten into the E21 guild-join shape (confidence `join`, same as the nine installed guild quests; its YesNo is gated by `GetClassLevel(CLASS_JOB_BLACKSMITH)`, client Lua scene 0).

## Why `register` stays empty (MEASURED)
- No BSM job in the rules: `QuestCatalog.ClassJobIds` has no BSM, `QuestRules.CategoryJobs` has no 鍛造師 key (ClientQuests.cs:89-91, 367-373) so the category does not restrict, and `AcceptBlock` reads the level of the SELECTED combat job (:347-358): any combat character could take every BSM quest.
- `QuestRules.HandOver` neither reads nor removes inventory (:548-563), so any RITEM quest would complete without the item.
- The NpcTrade answer carrier is unmeasured (M2) and hand-over quests are only offered with OF_QUEST_ALLOW_HANDOVER=1 (event_flow.py:349-362, 398).
- `RunService.GuildJoin` records 65721 but unlocks no class (no BSM id), so it only satisfies the prerequisite of 65827.
`register.json`: `eligibleIfIntegratorAccepts` = 65721 (guild-join), 65827 (talk only); `heldRealItemHandOver` = 65828-65833, 65835-65837; `blocked` = 65834, 65838 (order-dp), 67543. Served capability lists are equal (ClientQuests.cs:105 = event_flow.py:374), checker enforced.

## Codex packs vs local sheets (`codex-compare.json`: 7 ok, 1 mismatch, 2 gap, 4 open; packs = work/codex/systems/handoff/apply-order.md rows 6 and 8)
- ok: crafting sample (recipes 1, 2, 3, all CraftType 1) and gathering sample (points 30012, 30013, 32843) regenerate byte-for-byte equal from the sheets; ClassJob 9 -> DohDolJobIndex 1 -> CraftType 1 (the host must supply it; the pack leaves it to the host); Items 2-19 are all crystals so slot = item-2 holds; the 14 BSM quest recipes carry no gate column so the pack's `simple` accepts them; multi-piece asks (65829 x3, 65830 x12) are just repeated crafts.
- MISMATCH: 6 quests (65833-65838) require HQ items (Lua FILTER_HQ / slot field 3 = true) but `CompleteNormal` settles NQ only and `TakeMaterials` refuses HQ inputs; with the pack as is they cannot be satisfied by crafting.
- GAP: materia (65832, 65838) cannot be represented (`ItemStack` = ItemId/Quantity/Hq/Condition); the gathering sample contains none of the BSM materials (銅礦 5106 = GatheringItem 75 -> bases 153/154 Lv5 -> 10 point rows; 錫礦 -> bases 155/156; 鐵礦 -> 158).
- OPEN: reward-as-ingredient (65835 gives 2349, recipe 1186 consumes it NQ-only from bags); GatheringPoint.TerritoryType 1 beside 140/141 on copper/tin rows (placeholder, INFERRED); MIN/BTN tool class not exercised; crystal supply for a crafter (no vendor row); `Recipe.IsSecondary` (true for 11 of the 14, not in the pack's gate list).

## Ran / could not run
Ran (scratch dir outside the repo, data read from the repo, Python = work/original-client-study/venv `-I -B -X utf8`): `gen_inputs.py` (13 records/scenes/definitions, twice, identical), `build_doh_bsm.py`, `check_doh_bsm.py` (issues 0 with sheets and with `--no-sheet`), `test_doh_bsm.py` 17/17 (with sheets; 13 run, 4 skipped when `E27_BSM_INSTALL` points nowhere), `git apply --check` OK, patch applied to an empty scratch dir and the tests run there. Needs `E27_BSM_ROOT` (repo root, when the tools are not inside it) and the install tables for the sheet checks (read-only D:/Download/FINAL FANTASY XIV TC/...named_tables/exd + the R10 catalog schema as column NAMES only, EXH sha256 and column offsets verified like Codex's extract.py).
Not run: .NET, front tests, any live session, work/e14/run-suites.sh.
If the quest/scene/definition generators change, regenerate: `gen_inputs.py --out <scratch>` then `build_doh_bsm.py --gen <scratch> --out <scratch2>` and copy over `e27-doh-BSM/` (tests recompute from the Lua and the sheets and fail on a stale file).

## Questions only a live session can answer
1. NpcTrade with a real item: what does the client send as the answer (M2), and does it take quantity/HQ from `GetNpcTradeItemInfo` itself or does the server check?
2. 65837: does the first hand-over (費茲阿爾 "查看") consume the three items or return them? The Lua uses the same NpcTrade for both NPCs.
3. What are the `16, 2` arguments of 65838 and the trailing `1` of 65832/65838 (Materia row / BaseParam / count)? INFERRED only.
4. Reward window (optionalItems on 65829-65838) and EXP amount (only ExpFactor is a sheet value).
5. Is the HQ requirement reachable in the original at the quest's level (recipe level vs quest level, e.g. 65833 asks HQ 白鋼錠 of recipe Lv26 at quest Lv25)?
