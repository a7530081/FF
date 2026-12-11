# Original client: item, equipment, shop, quest-reward and loot tables

Date 2026-12-06. Data-only work for Stage 1 of `docs/original-client-features.md` (items become real). Nothing here was run in, or checked against, the original client. Every statement is an engineering check against the TC sheet export and the evidence packs.

Rebuild and check (Python `-I -B -X utf8`, interpreter `work/original-client-study/venv/Scripts/python.exe`):

```
work/item-data/build_all.py        # writes data/original-client/items/*.json except the comparison
work/item-data/compare_rules.py    # rules-equipment-comparison.json
work/item-data/check_all.py        # 38 checks, re-reads the sheets itself; results in work/item-data/check-results.json
```

`_lib.py` reads sheets through `tools/job_audit/local_excel.py` and indexes every column by its EXH **source column**, not by physical order (the ClassJob/BaseParam dumps show the two differ). It does not write under `tools/` and does not run any pack script.

## 1. Files (data/original-client/items/)

| File | Size | Content |
|---|---:|---|
| `items.json` | 7.9 MB | 32,337 Item rows (see 2), one per line, plus lookup tables: 206 ClassJobCategory decodes, ClassJob (abbr, TC and English name, starting weapon), ItemUICategory, BaseParam, EquipSlotCategory |
| `shops.json` | 2.0 MB | all 1,107 GilShop rows, 16,282 GilShopItem entries, seller ENpcs (947 shops have one), territories |
| `quest-rewards.json` | 0.4 MB | 1,563 ARR (Expansion 0) quests with a gil or item reward, fixed and optional items with counts and HQ flags |
| `loot.json` | 1.9 MB | 2,637 BNpcName to Item relations (39 unresolved), 28 official enemy statements, dungeon chest/boss candidates for dungeons of required level 1-50, default drop-chance table |
| `starter-and-progression.json` | 2.9 MB | per class (GLA PGL MRD LNC ARC CNJ THM ACN ROG) and its job: starter weapon, soul crystal, quest rewards, shop gear, dungeon candidates, recommended gear at levels 1,5,10..50 |
| `rules-equipment-comparison.json` | 0.1 MB | the .NET rules equipment table against the TC sheet (section 7) |

## 2. items.json

Selection: every named row that is not equipment (19.5k rows), every equipment row with item level <= 130 or equip level 1-50 (equip level > 50 only when item level <= 130), plus every id referenced by the shops, quest rewards, MobDrop, dungeon sources, ClassJob starting weapons and the rules table. 2,130 sheet rows have an empty name and are skipped; one is referenced (Item 48004, a reward of quest 70858, name empty in the TC sheet). Names are `Item.Name` (source column 9) verbatim.

Row fields (zero, false and empty values are omitted): `id name ui slotCat slots blocked cjc lvEquip ilvl stack sell buy mainModel subModel params hq setBonus phys mag delayMs blockRate block defPhys defMag materia advMeld unique untradable indisposable canHq icon rarity action series gc restrict pvpRank pvp glam classJobUse repairJob desynth baseParamModifier`.

- **Slots.** `slots` are the EquipSlotCategory columns equal to 1, using the index numbering of `original-client-inventory-packets.md` (0 MainHand, 1 OffHand, 2 Head, 3 Body, 4 Hands, 5 Waist, 6 Legs, 7 Feet, 8 Ears, 9 Neck, 10 Wrists, 11 RingRight, 12 RingLeft, 13 SoulCrystal). Rings list both 11 and 12. `blocked` are the columns equal to -1 (the slot the item empties, for example the off hand for the Rogue dagger 7952 and for two-handed weapons). `rulesSlotNames` gives the rules-side slot strings.
- **Jobs.** `cjc` is the ClassJobCategory id; `classJobCategories[cjc].jobs` lists abbreviations (ClassJobCategory source column c+1 is ClassJob row c). 風化小刀 7952 decodes to NIN and ROG.
- **Prices.** `buy` is `PriceMid`, `sell` is `PriceLow` as named by the sheet export. Whether the client treats them that way is not verified.
- **HQ.** `hq` holds the BaseParamSpecial pairs (the "HQ" bonus columns); `setBonus` is `[ItemSpecialBonus, ItemSpecialBonusParam]` (the ItemSpecialBonus sheet row names are text such as the set-effect label). Their semantics are the sheet's, not confirmed in play.
- **Models.** `mainModel`/`subModel` are the raw u64 `Item.ModelMain/ModelSub` as decimal strings. For the ModelEquip 420 weapon fields use the raw u64. For armour and accessories the packet takes a u32 (u16 set id, u8 variant, u8 stain): `raw & 0xFFFF | ((raw >> 16) & 0xFF) << 16` is INFERRED from the packet doc and unconfirmed.

## 3. Sources and labels

| Data | Source | Label |
|---|---|---|
| Items, slots, classes, prices, shop stock, quest rewards, starting weapons | TC sheets under `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` | TC sheet data (engineering-checked, not client-verified) |
| Shop seller ENpc and territory | `ENpcBase.ENpcData0-31` -> `GilShop` direct, via `TopicSelect.Shop0-9`, or via `PreHandler.Target`; territory from `Level` (Type 8, Object = ENpc base id) and, separately labelled `sceneTerritories`, from the project's LGB scene placements `data/territories/npcs` | The path used is stored per seller. Level and scene placements are different sources and are not merged |
| MobDrop relations | LuminaSupplemental `MobDrop.csv`, commit `a0acea07`, sha256 in `loot.json` | community-merged (Lodestone and Gubal), Global data, not TW-verified. The v4 `all_mob_drop_edges_field_candidate_audit.jsonl` repeats the same 2,676 edges with candidate Base/territory context, so it is not a second source |
| Official enemy statements | `v5-runtime/official_enemy_statements` (28 Global NA Lodestone pages, patch 7.58) | official, English names only, never probabilities. 17 list items, 11 are `explicit_no_direct_item_drops` (a negative statement, not a zero rate). Item ids resolved only where a unique Sapphire loot-table label gives one (Global 3.3 emulator data) |
| Dungeon chests/boss drops | LuminaSupplemental `DungeonChestItem`, `DungeonBossChest`, `DungeonBossDrop`, `DungeonDrop` | community Global data. `probabilityPercent` is the community-reported value, not a TC rule. Kept only where `ContentFinderCondition.ClassJobLevelRequired` is 1-50 (99 dungeons) |

## 4. loot.json

- `mobDropRelations`: 2,637 rows with `bnpcName` (BNpcName id), `bnpcNameTc`, `item`, `itemTc`, `probability: null`, source line. 982 BNpcName ids, 342 items. 43 relations are equipment, most are materia (ItemUICategory 58, 1,386 rows).
- `mobDropUnresolved`: 39 rows whose BNpcName rows (ids 14378 and following) have an empty name in the TC sheet (names newer than this client).
- BNpcName ids are names, not placements. Binding a spawn to a drop still needs the BNpcName of the encounter (`tools/job_audit/check_enemy_names.py` rule).
- `defaultDropChance` is **implementation_choice, rule IC-DROP-1**: per-kill chance by item class (material/ingredient 0.35, consumable 0.10, materia 0.03, currency 0.20, card 0.05, white equipment 0.03, other equipment 0.02, other 0.15), classification by explicit `ItemUICategory` lists, at most 1 equipment and 2 drops per kill. Replace the numbers whenever a real source exists.

## 5. starter-and-progression.json

Per track: `starterWeapon` (ClassJob.ItemStartingWeapon), `soulCrystal` (from `data/jobs/job-quests.json`), `classQuestAndJobQuestRewards` (ARR quests of level <= 50 with reward type 1, festival quests excluded, equipment usable by the class or its job; generic all-class items only from MSQ-chain and class/job quests), `shopGear` (equipment in any gil shop with equip level <= 50), `otherSources` (dungeon candidates, community data), `recommended`.

`recommended` is **implementation_choice, rule IC-GEAR-1** and is not original data. At level L (1, 5, 10, ..., 50) the class applies below level 30 and the job from 30. Each slot takes the eligible item with LevelEquip <= L usable by that abbreviation from (a) a gil shop whose seller has a Level or scene placement, not a festival shop and not a seasonal-reward repurchase shop, (b) an MSQ-chain or class/job quest reward, or (c) the starter weapon; ordered by item level, equip level, summed damage and defence, lower price. Gender-restricted, PvP and Grand Company items are excluded. A two-handed main hand drops the off hand. Rings take two distinct items. The tie-break among equal item levels is arbitrary, so level-1 and low-band entries can pick fashion pieces; treat the low bands as placeholders.

## 6. Coverage and gaps

Per track, 11 level bands, 11-12 filled slots per band (no Waist item exists in the sheets' ARR gear; soul crystal listed separately). Counts (class and job quest reward entries / shop gear / dungeon candidates): GLA 196/706/508, PGL 150/614/452, MRD 192/671/521, LNC 169/642/499, ARC 150/609/452, CNJ 124/559/450, THM 123/559/447, ACN 125/547/494, ROG 150/609/452. Shop placements: 711 of 1,107 shops have a seller with a Level or scene placement (418 by Level, 445 by scene), 947 have a seller at all, 160 have no ENpc link in `ENpcBase` (event, mini-game or unlinked shops). 

What the sheets and packs do not tell us:

1. **Drop probabilities, quantities, gil per kill, Base/territory binding of drops.** All null in every source.
2. **Starter outfits given at character creation** (and the first-quest gear): not in Item/Quest reward columns. `data/original-client/charamake-tc.json` is the nearer source; not merged here.
3. **ROG has no ClassJob.ItemStartingWeapon (0).** 風化小刀 7952 appears as a quest reward and in shops only.
4. Quest reward types 3 and 5 (26 seasonal quests) are kept raw and unused; their `Reward[]` meaning was not verified. One referenced Item (48004) has an empty name.
5. GilShopItem columns 1-9 (requirements such as quest or achievement ids) are stored as `rawCols` without interpretation; availability gating is therefore not modelled. `GilShop.Quest` gating is stored as `questGate`.
6. Shop purchase tax, HQ pricing and sell-back rules are not modelled.
7. Dungeon chest data is community Global data, version unknown relative to TW 7.3; boss coffers and chest probabilities are candidates only.
8. Special shops (tomestones, Grand Company, scrip, FATE, GC) are not in `shops.json`; only GilShop.
9. English official drop pages cover 28 enemies; 11 state no drops.

## 7. Comparison with the .NET rules equipment table

Rules table = `data/jobs/quest-rewards.json` `nativeItems` (415 entries, 283 distinct TC item ids), job starter ids, and dungeon equipment lists.

- 415 of 415 native items match the TC sheet on name (after removing the " HQ" suffix), slot (first slot, rules naming), allowed jobs, required level, item level, icon, main/sub model and defence. 0 name mismatches, 0 ids missing from the sheet. Note the match is partly structural: both sides decode the same sheet columns; the independent hand checks are in section 8.
- Rules entries have no container/stack model, no buy/sell price, no BaseParam stats (only `bonusHealth`, weapon power and defence), no materia slots, no unique/untradable flags. `items.json` carries all of these.
- Synthetic ids with no TC row: `starter.cnj.cane` and `starter.mrd.axe` (job starter ids; the sheet starting weapons are 1995 and 1749), and six dungeon `equipment` entries (`starter.thm.staff`, which has a same-name TC row 2055, `field.nightwatch-band`, `field.woven-vest`, `field.trail-boots`, `field.quarry-guardcoat`, `field.ironridge-band`; no TC row of those names). ROG's `companionWeaponId` is `item.7952` (the sheet starting weapon is 0).
- Dungeon `nativeEquipment` ids (totorak-study 7, windcut-quarry 7) are all in `nativeItems` and in the TC sheet.
- Rules slot strings (`weapon offhand head body hands waist legs boots ears neck wrists ring soul`) map one-to-one onto the 14 slot indices; the rules model has one `ring` slot string for indices 11 and 12 and an `accessory` string in the dungeon JSON that is not a TC slot.
- Missing for the client route: inventory containers (ids above), stack/slot positions, HQ flag per slot, quantity, currency containers. `OwnedEquipment` (a set of ids) and `Inventory` (`id -> count`) cannot yet express them (Stage 1 step 1).

## 8. Checks (all 38 pass; engineering only)

Re-read independently of the generator: every `items.json` id exists in the sheet with the identical name; numeric and flag fields, params and HQ params equal the schema-named sheet; slot/blocked decode equals EquipSlotCategory (columns only hold -1/0/1); ten hand-picked decodes (7952 -> ROG+NIN, 1601 GLA+PLD, 2055 THM+BLM, 1995 CNJ+WHM, 2142 ACN+SMN+SCH, 1680 PGL+MNK, 1749 MRD+WAR, 1819 LNC+DRG, 1889 ARC+BRD, 15130 all 42 abbreviations) and slot examples (7952 main hand blocking off hand, ring 15133 [11,12], neck 15130 [9], body 6107 [3]); ClassJob starting weapons; 415 rules items match; shop item count equals the GilShopItem subrow total (16,282), names and prices equal the sheet, sellers exist; MobDrop 2,676 = 2,637 + 39, names verbatim from TC, no probability anywhere; every recommended item has the right name, level, class and no off hand beside a two-hander.

**Not verified in the client.** No item packet, equipment model, price or drop here has been shown to work in the original client; U4-U6 of `original-client-features.md` still apply.
