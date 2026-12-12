# Lane doh-GSM: 金工師 (GSM) class quests to Lv50 + Codex crafting/gathering pack check

Date 2026-12-12. Patch lane: nothing in the main tree was edited; everything is in this folder. No game, server, listener or .NET was run. Python only, read-only on the repo and on the TC install.
Labels: MEASURED = read from a project data file (file) or an installed TC sheet row (sheet) in this session; INFERRED = reading of text/structure; OPEN = unknown.
Name note (MEASURED): ClassJob row 11 = 金工師 / GSM, CraftType row 3 = 金工, DohDolJobIndex 3. The lane brief's "雕金匠" is not the installed TC name; every file uses 金工師.

## Result
Nothing is registerable. `register.json` has `register: []`. 14 closed definitions are delivered (inert). Two of them (65723 join dialogue, 66144 first quest) are talk-only and structurally within the served capabilities (guild-join, cutscene), so playable-shape candidates + hand-authored scene maps are shipped for them, but they are not in the project's typed set (class GSM is outside `work/quest-data/scope.py` FAMILIES, `records.json` has 521 quests and none is a crafter quest), the front has no crafter row (`ClassJobIds` ClientQuests.cs:89, `CategoryJobs` :367) and the real client behaviour is unmeasured. Every later quest needs crafting, which no front serves.

## Files (all NEW; `git apply --check work/e27/lanes/doh-GSM/doh-GSM.patch` from the repo root = OK, 22 files)
- `data/original-client/quests/e27-doh-GSM/register.json` - served capabilities (must equal event_flow.py), per-quest requirements/recipes/blockers, sheet EXH sha256.
- `.../<id>.json` x14 (65723, 66144, 66146, 66147, 66149, 66150, 66151, 66152, 66153, 66191, 66192, 66193, 66194, 67606) - closed definition: ids, TC names, previous, NPC placements (Level rows), todos, journal text, reward, Lua scene kinds, required items (QuestParams RITEM) with the full recipe tree down to raw materials and where each is gathered/sold/dropped, needed vs unserved capabilities, blockers.
- `.../65723.playable.json`, `.../66144.playable.json` + `.../scenes/65723.json`, `.../scenes/66144.json` - playable.json-shape candidates (modelled on definitions-e25d.json 65719 / 65882; scene alignment hand-set = INFERRED).
- `.../recipes-gsm.json` - 24 Recipe rows (GSM + the LTW leather rows the chain needs) in the row shape of work/codex/systems/crafting/out/recipes.json, EXH sha256 included.
- `tools/e27/check_doh_gsm.py` (+ `test_check_doh_gsm.py`, 8 tests).
Not in the patch: `gen_lane.py` (rebuilds everything from sheet dumps + project data; this folder), `mkpatch.py`, `stage/`.
Switches: none. Nothing reads the folder; it stays inert until the integrator registers a quest (the checker then requires it to be unblocked and fully served).

## Chain (MEASURED: data/story/jobquests/GSM.json + data/story/quests/quests/<id>.json = local Quest sheet; items/names from Item/Recipe sheets)
All issuer/target NPCs are in 131 烏爾達哈來生回廊 (served territory per the record); Lv1-50 NPCs: 傑麥姆 1002280 (join/offer), 賽倫蒂碧提 1004093 (guild master), 羅伯特 1004097, 羅羅特恩 1004098.
| id | name | Lv | prev | required item (RITEM) -> recipe (CraftType 3 = GSM unless noted) | raw materials found locally |
|---|---|---|---|---|---|
| 65723 | 如何加入金工師行會 | 1 | - | none (YesNo join dialogue, scene 0) | - |
| 66144 | 金工少女賽倫蒂碧提 | 1 | 65723 | none (offer by 傑麥姆 scene 0, report by 賽倫蒂碧提 scene 1); gives 風化金工錘 2391, gil 115, unlock params (recipe book etc.) | - |
| 66146 | 打銅要趁熱 | 1 | 66144 | 紅銅錠 5062 <- r663 L1 (銅礦 x3, 風之碎晶) | 銅礦 5106: gather 採掘 Lv5 (base 153 -> 141 無刺盆地 4 pts; base 154 -> 140 金錘台地 4 pts) + NPC shops (弗里德烏里希 @131 price 2) |
| 66147 | 向衝鋒項環衝鋒 | 5 | 66146 | 紅銅衝鋒項環 4305 <- r668 L5 (紅銅錠 x2, 鞣革 x1 [LTW r302], 風碎晶, 火碎晶); text: make 3 | as above + 柔軟的粗皮 5291 (NPC shops, drops) |
| 66149 | 銀胄團的請求 | 10 | 66147 | 紅銅環 5086 <- r666 L4 (text says 製作12箱: item vs text wording OPEN) | 銅礦 |
| 66150 | 獸牙與黃銅 | 15 | 66149 | 獸牙耳墜 4204 <- r695 L15; 黃銅衝鋒項環 4309 <- r696 L15 (黃銅錠 r688 L14 = 銅礦 + 鋅礦 5110; 硬革 [LTW r322]; 蝙蝠牙 5442) | 鋅礦 gather Lv10 (141 黑塵 4-5 pts, 140), 蝙蝠牙 shop + drops |
| 66151 | 來把咒杖怎麼樣？ | 20 | 66150 | 羚羊角長杖 2111 <- r710 L19 (花紋眼 5197, 羚羊角 x2 5435); text: materia must be melded | 羚羊角: MobDrop only (雄羚羊, 傷痕羚羊, no probability/spawn binding) |
| 66152 | 白銀的特殊光輝 | 25 | 66151 | 白銀錠 5064 <- r725 L23 (銀礦 5113 x3); text: 優質 (HQ) | 銀礦: gather 採掘 Lv25, 153 高徑 4 pts only; not sold |
| 66153 | 孔雀石的希望之光 | 30 | 66152 | 孔雀石耳墜 4218 <- r766 L30 (孔雀石 r690 L14 <- 孔雀石原石 5130; 白銀錠); text: 最高級 (HQ); event item 2000509 羅羅特恩的名片 | 孔雀石原石: gather Lv20 145 枯骨 4 pts + NPC shops |
| 66191 | 怒火人偶 | 35 | 66153 | 火華咒角 2078 <- r796 L35 (白銀錠, 山羊角 5436, 火眼石 5198 <- r724 L23 <- 火性岩 5152) | 火性岩: gather 碎石 Lv25, 139 橡樹原 4 pts; 山羊角 shop 180 (price 238) + drops |
| 66192 | 不祥的咒杖 | 40 | 66191 | 獸角長杖 2125 <- r838 L41 (火眼石, 狼之牙 x2 5444, 山羊角) | 狼之牙: MobDrop only (守衛軍狼 ...) |
| 66193 | 色彩繽紛的王冠 | 45 | 66192 | 綠金頭冠 (鋯石) 2872 r866 / (琥珀) 2876 r865 / (尖晶石) 2878 r867, all L45; 綠金錠 5066 r842 L42 x3 (綠金礦 5115 x4: 採掘 Lv45, 139 石綠湖 4 pts); gems r833/r832/r834 L41 | 鋯石原石 (155 巨龍首), 琥珀原石 (145), 尖晶石原石 (153) all gather 採掘 Lv40-45 |
| 66194 | 起源的珍珠 | 50 | 66193 | 黑珍珠戒指 4514 <- r891 L49 (黑珍珠 5194 <- r861 L45 <- 黑蝶貝 5466; 綠金錠) | **黑蝶貝 5466: no GatheringItem, no NPC shop, no MobDrop row = unresolved (OPEN)** |
| 67606 | 無形之物 | 50 | 66194 + 65964 | none (talk 馬塞爾 1012528 / 賽倫蒂碧提 / 莫莫蒂, report); 65964 is an MSQ quest outside this lane | - |
Beyond Lv50 (not delivered as definitions; register only lists the facts above): 67607-67610 (Lv53-60: r2504, r2529, r2542, r31087/31088 with SecretRecipeBook 35, hidden-node 硬銀礦 12535) and the Lv60-70 Heavensward-era quests 68135-68139 (territory 635 not built).
Territory-1 rows: several GatheringPoint rows of base 153/154 carry TerritoryType 1 and no PlaceName (1 point each); I treat them as placeholders, not field nodes (INFERRED).

## What blocks each quest (details in each definition's `blockers`)
- craft-item (all 66146-66194): no crafting UI/synthesis is served; `FrontServedCapabilities` = guild-join, scene-zone-move, hand-over, cutscene (ClientQuests.cs:105 = event_flow.py:374). "craft-item", "gather-nodes", "hq-item", "materia-meld", "real-item-hand-over" are my proposed tags, not existing capability names.
- real-item-hand-over: the Lua uses NpcTrade with `GetNpcTradeItemInfo(...)` (items from the Quest sheet RITEM rows, MEASURED data/story/scenes/66146.json scene 1), but `HandOver` neither reads nor consumes inventory (ClientQuests.cs:548-552), so a served hand-over would accept an uncrafted item. Quantities (3 / 12 / 1 each) are only in the journal text; HQ and meld requirements are only wording (INFERRED), the sheet/Lua columns holding them were not found.
- gather-nodes: ore is needed for 66146-66150, 66152-66153, 66191, 66193, 66194; most are also NPC-sold (銅/鋅/孔雀石原石) but silver and green-gold ores and the gems are gather-only.
- unresolved/drop-only materials: 黑蝶貝 (66194), 羚羊角 (66151), 狼之牙 (66192).
- scene order: scenes of 66146+ (offer, NpcTrade, reward cutscene with 25+ camera/fade ops) are order-dp only; no scene map exists.
- 65723: the Lua also shows SYSTEM_000_23 "finish the Lv10 class quest of your first combat class" when `IsQuestAcceptQualified` is false; what that checks for the crafter guild is OPEN (no src reference to IsQuestAcceptQualified). There is no `ClassJobUnlock` in the local sheet for 65723 (65719 has one = 7), so joining would not change class.
- 66144 system rewards (UNLOCK_RECIPE_BOOK 17, GEARSET_UNLOCK 1905, ... ) are names only; no server effect modelled.

## Codex crafting / gathering rule packs vs local sheets (work/codex/systems/handoff/apply-order.md packs 6 and 8)
Re-read Recipe/RecipeLevelTable/GatheringPoint/GatheringPointBase/GatheringItem/GatheringType/Item with local_excel (EXH sha256 + offsets validated, same method as the packs' extract.py).
MEASURED agreements: recipes 1-3 (craftType, result, quantity, level, materials) and GatheringPoint 30012/30013/32843 (base, territory, type, level, PlaceName, all member slots incl. hidden flags) match the local sheets exactly; crystal handling (item-2 slot for Item 2..19) fits `CrystalSlots = 18` (ClientInventory.cs:19).
Mismatches / gaps for GSM (the pack is not wrong, it just does not cover this class):
1. Coverage: the crafting sample is BSM only (CraftType 1); no GSM (CraftType 3) row exists in the pack. `recipes-gsm.json` here supplies the 24 rows the chain needs (all simple: no gate flags; 2 are LTW). The ingredients also include LTW rows (302 鞣革, 322 硬革), i.e. the player needs 皮革 skill or the NPC-sold leather.
2. No class mapping: `CraftingRules.Start(..., craftType, level)` takes the CraftType row from the caller; the pack never links ClassJob 11 (GSM) to CraftType 3 (MEASURED: ClassJob row 11 DohDolJobIndex 3, CraftType row 3 = 金工). The host must supply it.
3. NQ-only: `CompleteNormal` grants a normal-quality result; 66152 and 66153 ask for 優質/最高級 (HQ) and 66151 for melded materia. The pack cannot produce them, and `Simple` rows with CanHq=true (r663 etc.) have no HQ model.
4. Gated recipes return unsupported-recipe: the Lv60 music boxes r31087/r31088 carry SecretRecipeBook 35 (needs 金工秘笈第三卷 per quest text); some GSM rows <=Lv50 have RequiredCraftsmanship/RequiredControl (e.g. r1470-r1481, not in this chain).
5. Gathering pack nodes (採伐 148, 採掘 134) contain no GSM material: the GSM leaves are 採掘 (type 0) bases 153/154/155/156/47/160/180/185/186/49 and 碎石 (type 1) base 167. The pack's `Open` compares `node.Type` with the caller's tool type; the type numbers match the local GatheringType rows (0 採掘, 1 碎石, 2 採伐, 3 割草) so no code change is needed, only node data.
6. Hidden items: 硬銀礦 12535 (needed from Lv55-56, 67608) is IsHidden in every node; the pack's Select refuses hidden slots, so it cannot yield it without a visibility rule (OPEN).
7. Territory-1 point rows (above) would be accepted by `Open` only if a host passes territory 1; they should be excluded from any generated node list.
Real synthesis maths (progress/quality/durability, CP) and node yield/respawn stay OPEN as the packs already say; nothing in this lane tests them.

## What I ran
- `gen_lane.py` (this folder) -> stage -> `mkpatch.py` -> `doh-GSM.patch`.
- `git apply --check work/e27/lanes/doh-GSM/doh-GSM.patch` from the repo root: OK.
- In a scratch git root outside the repo (patch applied with `git apply`, plus copies of event_flow.py, definitions-e25d.json, the 15 story quest records, GSM.json, local_excel.py): `tools/e27/check_doh_gsm.py --sheets --tc "D:/Download/FINAL FANTASY XIV TC"` = PASS (0 failures; recipes re-read from the installed sheets); `unittest` 8 tests OK (negative cases: blocked quest registered, stale served set, dropped blocker, wrong RITEM, missing recipe row, candidate key loss).
Not run: any .NET build/test, the front, a server, the writer's suites; no loader test of the two candidate files in QuestCatalog (their key sets are only compared with definitions-e25d.json 65719/65882). After applying, rerun `check_doh_gsm.py` without --sheets from the repo root (needs data/story, which is git-ignored and local).

## Questions only a live session can answer
1. Does the client send a join answer for 65723 (YesNo, result 1) and show the 金工師 job change/gear-set prompts, and what does the front need to stay consistent with an unmodelled crafter class?
2. How does the client run the crafting log and the NpcTrade window for RITEM hand-ins (which carrier returns the selected item, quantity and HQ flag)? Which scene index plays on the report of each crafting quest (scene 1 trade vs scene 2 reward cutscene)?
3. Where is 黑蝶貝 obtained in the TC build (fishing/diving rows were not part of the local gathering sheets read here)?
4. Whether the 66144 reward 風化金工錘 and the recipe-book unlock appear without server help.
