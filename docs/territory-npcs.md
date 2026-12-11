# Territory NPCs: original EventNPC placement and appearance source rows (WP04, data half)

Scope: Ul'dah and Thanalan, territories 130 w1t1, 131 w1t2, 140 w1f1, 141 w1f2. Data only: nothing was converted, no model or texture was read, `src/` and the shared store were not touched. Everything here is engineering evidence from the installed TC sheets and cached scene layers; none of it has been seen in the client.

Outputs (generated, `tools/territory/npcs/`):

* `data/territories/npcs/<bg>.json`: `npcs` (one entry per EventNPC marker) and `bases` (one entry per distinct ENpcBase: name, title, function links, appearance, behaviour rows). `index.json` has the counts, `model-paths.json` the distinct resolved model paths (`model-paths-base-layers.json` for generic and quest placements only), `station-proposals.json` the proposals below.
* Tools: `build_npcs.py` (builder), `propose_stations.py`, `check_npcs.py` (writes `evidence/territories/npcs-check.json`, 21 checks, all pass), `schemas_src/` (EXDSchema yml, branch `latest`, head a1e24a0c dated 2026-10-17, retrieved 2026-12-05; 22 files were copied from `tools/territory/transport/schemas_src` and 33 were downloaded in this package; `PROVENANCE.json` lists sha256 and origin per file; no upstream licence file was found; only field names are used). The whole build runs in about 3 s.
* Run: `python -I -X utf8 tools/territory/npcs/build_npcs.py`, then `propose_stations.py`, then `check_npcs.py`.

## Method

1. Markers: `state/conversion-cache/territories/<bg>/scene/markers.json` `eventNpcs` (both `planevent` and `planmap` layer files). Each entry gives instance id, layer, layer id, root layer id, layer-set ids, festival id, position, transform (rotation Euler radians, scale; the Euler Y alone is wrong when X and Z are plus or minus pi, so `yaw` is taken from the matrix as `atan2(-m[0][2], m[0][0])`, which equals `Level.Yaw` on all 1,418 instance-matched rows, max difference 0.0002 rad; `rotation` is kept raw) and `nativeData` (BaseId, PopWeather, PopTimeStart/End, MoveAi, WanderingRange, Route, EventGroup, Behavior). Layer attributes (`layerSetReferenceType`, `versionMask`, festival phase, `obSet*`) come from `scene/layers/{planevent,planmap}.json`.
2. Counts equal the ledger: planevent markers are 1,202 / 637 / 550 / 401. `planmap` adds 16 in w1t2 (`LVD_E0168_ENPC`, `LVD_E0169_ENPC`) and 20 in w1f2 (`LVD_benchmark_01` 12, `LVD_ANNIVERSARY_5TH` 8); they are included and tagged by `layerFile`, giving 1,202 / 653 / 550 / 421 = 2,826 placements and 2,722 distinct ENpcBase ids.
3. Names: `ENpcResident.Singular` and `.Title` read with `local_excel` (macros removed, text otherwise verbatim). Empty `Singular` (553 placements in w1t1, 255 in w1t2, 329 in w1f1, 225 in w1f2) is emitted as `null`: those are unnamed actors (opening and quest actors, test layers, crowd); nothing is invented for them. Check: every name and title equals the sheet row.
4. Level row: in the original, the Level row id of an ENpc equals the LGB `InstanceId` (560 + 415 + 212 + 231 matches by instance id with Type 8 and the same ENpcBase). 15 further w1t1 markers match a Level row of the same ENpcBase by position within 0.5 m (`match: position`). All others have none (`levelRow: null`): 627 / 238 / 338 / 190, mostly festival and quest-only actors.
5. Function: the 32 `ENpcBase.ENpcData` slots hold handler row ids. The id spaces of the 25 link-target sheets are disjoint (high word of the id: 0x1 Quest, 0x2 Warp, 0x4 GilShop, 0x6 GuildleveAssignment, 0x9 DefaultTalk, 0xB CustomTalk, 0xE CraftLeve, 0x12 ChocoboTaxiStand, 0x16 GCShop, 0x1A Story, 0x1B SpecialShop, 0x1F SwitchTalk, 0x23 TripleTriad, 0x2A FccShop, 0x32 TopicSelect, 0x34 LotteryExchangeShop, 0x35 DisposalShop, 0x36 PreHandler, 0x3A InclusionShop, 0x3B CollectablesShop and others), so each id resolves by sheet membership (over the whole sheet 12 nonzero values fall in no read sheet: high words 0x25-0x2D, 0x37 (4 values; the exported page `Description_3604480` is in that space); none of them is linked from the 2,722 ENpcBase of these four territories, so every link here resolves). Resolved per link: the TC label (shop name, Warp name and question, CustomTalk script name, GuildleveAssignment type, TopicSelect/PreHandler targets one or two levels deep). Quest links carry the role (issuer when `Quest.IssuerStart` equals the NPC, target when `TargetEnd` does, otherwise involved), level, festival id, an `msq` block (branch, order from `data/story/msq/chain.json`) and a `jobQuest` block (from `data/jobs/job-quests.json`). The join also runs from the issuer side: every (NPC, quest) pair whose NPC is a `Quest.IssuerStart`/`TargetEnd`, a main-scenario `issuer`/`target` in `chain.json` or a job-quest `issuer`/`receiver` is checked against the ENpcData links. Hits and misses (over the 2,722 bases of these four scenes): `IssuerStart` 389 hit / 1 miss, `TargetEnd` 368 / 17, msq chain 93 / 0, job quests 72 / 0. The 18 sheet-side misses are added to `links` with `viaJoin` (their quest ids are not in the NPC's ENpcData); the check requires 208 of 208 chain and job-quest pairs to be present. Shops list their items (`GilShopItem` subrows, `Item.Name`, `Item.LevelEquip`).
6. Appearance rules are below. Cross-checks: reachability comes from the existing `collision/gate-report.json` (per LGB marker, union flood of all PopRange starts, no re-flood); the nearest `ChairMarker` within 0.8 m is recorded as a hint.

### Layer class (how a marker is classified)

Reuses the scene build rule (`effectiveFestivalId` non-zero means festival, `effectiveTemporary` means temporary; this includes festival groups reached through a root layer) and adds a name-based split of the remaining base layers (no sheet defines it; marked as a convention of this tool):

| Class | Rule | Meaning |
|---|---|---|
| festival | `effectiveFestivalId != 0` | seasonal event layers (`QST_PrincessDay*`, `QST_Anniversary*`, `QST_Xmas*` ...) |
| temporary | `effectiveTemporary` | none occur |
| test | layer name contains TEST or benchmark | developer layers (`QST_ENPC_TEST`, `LVD_benchmark_*`): 9 / 28 / 66 / 12 placements; do not place them |
| opening-only | `EVT_OP_ONLY_*`, `QST_OP_ONLY_*` | the new-character opening of w1t1 (territory 182 variant) |
| generic | `QST_ENPC_nnn`, `QST_OP_AND_PUB_ENPC_nnn`, `PUB_ENPC_nnn_HANDLER`, `Guild_order`, `PostMogry`, `QST_SpecialShop_Wil*`, `QST_STMBDR_PUB` | the shared NPC layers: residents, shop and service NPCs and the quest givers that stand permanently (`QST_ENPC_nnn` is named like a quest layer but holds the town's standing NPCs) |
| quest | other `QST_*`, `QB_*`, `QBCls*`, `LVD_E*`, `Behest*`, ... | layers named for one quest or quest chain (`QST_ChrHdb*`, `QST_JobAoz*`, `QB_ManFst*` ...) |

Layer sets (`layerSets`, `layerSetReferenceType`, `versionMask`) are carried raw in `popConditions`: which set is enabled is server or quest state and is not interpreted here (WP10 owns that). Treat `generic` plus `quest` as base layers whose visibility is gated by those raw rows; only `festival` is excluded by the existing scene rule.

## Column identification

No nj4h96 table JSON was used (it has no column names). Names come from EXDSchema field order, which equals the physical-offset order that `local_excel` and `_msq_schema` use; a name set was accepted only when the field count equals the TC column count (ENpcBase 110, ENpcResident 11, NpcEquip 40, ModelChara 23, Level 10, GilShop 8, TopicSelect 14, PreHandler 8, Item 91, Warp 12 ...). Sheets whose count differs are read by position (`ColumnN`): SpecialShop (name = Column0), Story (Column0 string), DisposalShop (Column0), Stain, ContentNpc, DpsChallengeOfficer; Quest uses the pinned schema of `tools/story/build_msq.py` (names verified there). Subrow sheets (GilShopItem, SwitchTalkVariation, Behavior) are read with a small subrow reader in `build_npcs.py`.

| Column(s) | How identified |
|---|---|
| `ENpcBase.ENpcData0..31` | handler ids; every nonzero value falls in exactly one link-target sheet id range; Warp, quest and shop labels agree with `territory-transports.md` (艾麗艾諾拉 carries Warp 131101, 131102, 131229, 131180, 131430). |
| `ENpcBase.Race/Gender/Tribe/BodyType/Face/HairStyle/ExtraFeature1`, `NpcEquip`, `ModelMainHand..ModelFeet` | rule of `tools/engine_route/prepare_town_npcs.py` and `town_residents.py`; every derived equipment, hair, face and tail path exists in the game index (below), which is independent evidence that the columns and the packing are right. |
| `ENpcBase.ModelChara` and `ModelChara.Type/Model/Base` | Type 1 (8 bases) is a human customise row, Type 2 (67 bases) resolves as `chara/demihuman/d{Model}/obj/equipment/e{Base}`, Type 3 as `chara/monster/m{Model}/obj/body/b{Base}`; all such paths found (27 demihuman, 21 monster distinct paths); the one base with ModelChara Type 4 is not handled. |
| `ENpcBase.Invisibility` | value 0 or 7 only, on 550/377/236/208 bases and on named quest NPCs too; the meaning of 7 is not established (not used to hide anything). |
| `ENpcBase.Behavior` | row id into `Behavior` (subrow sheet, ids 30000 up); columns unnamed in the emitted raw rows (schema names Condition0Target/Type, Balloon ... assume the same physical order, unchecked). |
| `GilShopItem` Column0 | the Item id (all 1,995 distinct ids in the shops of these territories resolve to `Item.Name`). |
| `SwitchTalkVariation` Column0/1/2 | Quest0, Quest1, DefaultTalk; all 52 Quest0 ids in w1t1 resolve to quest names. |
| `DefaultTalk.DefaultTalkParams*_ActionTimelinePose` | talk pose ActionTimeline ids (present on most rows, e.g. 764); not resolved to clips. |
| `Level` | row id equals the LGB InstanceId for ENpcs (see method 4). |

## Counts

Placements by layer class and by function role (role is a summary of the NPC's link list: `service` has shop, warp, guild, retainer, GC, repair, porter, ...; `quest-or-story` has quest or Story links but no service; `talk-only` has only Default/Custom/Switch talk or a PreHandler; `no-handler` has no link).

| bg | markers | festival | generic | quest | opening-only | test | named | Level row | reachable (of base-layer markers) |
|---|---|---|---|---|---|---|---|---|---|
| w1t1 130 | 1,202 | 658 | 206 | 311 | 18 | 9 | 649 | 575 | 448 / 544 |
| w1t2 131 | 653 | 70 | 227 | 328 | 0 | 28 | 398 | 415 | 452 / 583 |
| w1f1 140 | 550 | 5 | 259 | 220 | 0 | 66 | 221 | 212 | 450 / 545 |
| w1f2 141 | 421 | 29 | 198 | 182 | 0 | 12 | 196 | 231 | 336 / 392 |
| total | 2,826 | 762 | 890 | 1,041 | 18 | 115 | 1,464 | 1,433 | 1,686 / 2,064 |

"Residents" (generic layers) versus quest and festival: 890 generic placements of which 206 sit in w1t1; of the generic ones only 33 / 28 / 18 / 9 are services and 42 / 48 / 47 / 46 are quest or story givers, 2 / 2 / 5 / 10 only talk, and 129 / 149 / 189 / 133 have no handler link (unnamed actors: 125 / 147 / 187 / 133 of them have no ENpcResident name). So the Steps of Nald has 206 generic placements, 311 quest-layer placements and 658 festival placements; the named town population in generic layers is small (77 named placements in w1t1, 73 of them with a handler link; 70 / 58 / 51 in the other territories). By role over all non-festival placements: w1t1 service 36, quest-or-story 278, talk-only 9, no-handler 221 (`byClassAndRole` in `index.json`).

Function counts (placements with at least one link of that function; one NPC can have several):

| function | w1t1 | w1t2 | w1f1 | w1f2 |
|---|---|---|---|---|
| quest-involved / issuer / target | 359 / 93 / 71 | 361 / 49 / 55 | 228 / 34 / 34 | 210 / 21 / 23 |
| msq (a main-scenario quest in the chain) | 54 | 54 | 109 | 53 |
| job-quest (class or job quest) | 48 | 25 | 27 | 22 |
| story (Story handler) | 180 | 30 | 26 | 9 |
| shop (any) / gil-shop / special-shop | 54 / 39 / 15 | 17 / 14 / 4 | 9 / 9 / 1 | 4 / 3 / 1 |
| warp (lift, fare, inn, area) | 7 | 6 | 3 | 0 |
| chocobo-porter | 1 | 0 | 3 | 1 |
| guild / adventurers-guild / guildleve | 3 / 1 / 1 | 5 / 0 / 0 | 0 / 0 / 2 | 0 |
| grand-company / gc-shop / free-company | 3 / 1 / 3 | 0 | 0 | 0 |
| repair / materia / retainer / linkshell | 2 / 0 / 0 / 1 | 1 / 1 / 1 / 0 | 5 / 0 / 0 / 0 | 1 / 2 / 0 / 0 |
| default-talk / custom-talk / switch-talk | 90 / 211 / 29 | 36 / 23 / 14 | 55 / 14 / 3 | 28 / 9 / 8 |

(`index.json` has the full table including triple-triad, mog-letter, weather, aetheryte-guide, aoz, notorious-monster-hint and others. Inn doors are Warp rows with subtype `inn-room-entry` or `enter-area`.)

## Appearance (data only)

Rules, copied from the verified resident pipeline (`tools/engine_route/prepare_town_npcs.py`, `town_residents.py`):

* Equipment source: `NpcEquip` row when `ENpcBase.NpcEquip != 0` and `ModelBody == 0` and `ModelLegs == 0`, otherwise the inline `ENpcBase.Model*` columns (`equipmentSource` says which). Dyes are `Dye*` / `Dye2*` (Stain ids, not resolved to colours).
* Packing: equipment value `set = v & 0xFFFF`, `variant = (v >> 16) & 0xFF`; weapon `weapon = v & 0xFFFF`, `body = (v >> 16) & 0xFFFF`, `variant = (v >> 32) & 0xFFFF`. Set 0xFFFF means the slot is explicitly empty (emitted as `hidden`).
* Race code: `race_code()`: family (Hyur Midlander 1, Highlander 3, Elezen 5, Miqo'te 7, Roegadyn 9, Lalafell 11, Au Ra 13, Hrothgar 15, Viera 17) plus gender (0 male, 1 female), times 100, plus 1 (so Miqo'te male is c0701 and Lalafell female c1201; these match the equipment files found); BodyType 4 uses the child code (`xx04`, falling to `9104/9204` when the hair file is missing).
* Paths (game paths, nothing converted):
  * body base: `chara/equipment/e0000/model/c{race}e0000_{top|glv|dwn|sho}.mdl` first, then `chara/human/c{race}/obj/body/b0001/model/c{race}b0001_{slot}.mdl`, over the race fallback list. **Inferred**: the existing pipeline skips empty slots, so the e0000 naked-body rule is checked only for file existence.
  * face `chara/human/c{race}/obj/face/f{idx:04}/model/c{race}f{idx:04}_fac.mdl` (idx = Face + 100 when Tribe is even and Face < 100; Viera idx = Face % 100, **inferred** from the existing files f0001-f0004), hair `.../hair/h{HairStyle:04}/model/c{race}h{HairStyle:04}_hir.mdl`, tail `.../tail/t{ExtraFeature1:04}/model/c{race}t{...}_til.mdl` for Race 4, 6, 7.
  * worn: `chara/equipment/e{set:04}/model/c{race}e{set:04}_{met|top|glv|dwn|sho}.mdl`, accessories `chara/accessory/a{set:04}/model/c{race}a{set:04}_{ear|nek|wrs|ril|rir}.mdl`, over the fallback list [race, 1101 when the code is 1201, 201 for females, 101]; for child codes [race, 104, 204, 201 for females, 101] (child file first, then adult). The child chain is **inferred**: the reference pipeline walks the pbd deformer parents, which was not read. Of 82 child bases, 229 worn-slot paths exist only as adult files, 33 only as c0104 and 3 as both (the child file wins). First existing path wins.
  * weapons: `chara/weapon/w{id:04}/obj/body/b{body:04}/model/w{id:04}b{body:04}.mdl`.
  * non-human: ModelChara Type 3 `chara/monster/m{Model:04}/obj/body/b{Base:04}/model/m{Model:04}b{Base:04}.mdl`, Type 2 `chara/demihuman/d{Model:04}/obj/equipment/e{Base:04}/model/d{Model:04}e{Base:04}_{slot}.mdl` (slots found).
* Verification: each path was tested against `D:/Download/nj4h96/index/assets.sqlite` (indexed `game_path` lookup) and against the installation's `040000.win32.index2` (CRC32 hash of the full path, one file read, as `Source.packed` does). Of 2,996 candidate paths, 1,952 exist in index2 and 1,951 in the sqlite; the one difference is `chara/weapon/w0698/obj/body/b0012/model/w0698b0012.mdl`, present in the game index and absent from the nj4h96 sqlite. A random sample of 200 resolved paths: 200/200 in both; two invented paths: absent from both.
* `customize.raceName` and `tribeName` are the TC `Race` and `Tribe` sheet names (Masculine/Feminine by gender).
* Not covered: skin, hair, eye and lip colour ids and the customize palette are emitted as the raw sheet values; skeleton, `imc` material variants, `eqp` flags, extra/partial skeletons, hair attribute hiding and Viera ears are the conversion round's job.

Coverage ("complete" = ENpcBase and ENpcResident rows exist, and every required mdl path of the human body, face, hair, tail, each worn slot and each weapon, or the ModelChara model, resolves in the index; hidden slots count as resolved):

| bg | distinct ENpcBase | complete | not complete | model kind (human / demihuman / monster / none) | placements with complete appearance |
|---|---|---|---|---|---|
| w1t1 | 1,111 | 1,103 | 8 | 1,073 / 15 / 15 / 7 + 1 type-4 | 1,194 of 1,202 |
| w1t2 | 653 | 653 | 0 | 635 / 3 / 15 / 0 | 653 of 653 |
| w1f1 | 548 | 548 | 0 | 489 / 42 / 17 / 0 | 550 of 550 |
| w1f2 | 412 | 408 | 4 | 389 / 7 / 12 / 4 | 408 of 421 |

The 12 incomplete bases are 11 with Race 0 and no ModelChara (no model at all: event actors, all unnamed; `modelKind` none) and 1 with ModelChara Type 4 (`modelKind` modelchara-type-4, not handled). The 11 + 1 incomplete bases are listed with their reason in `appearance.missing`. Complete only means the data is there: nothing was rendered.

## Distinct models a conversion round would need

Distinct mdl game paths (union of all four territories; `model-paths.json`; skeleton, material and texture files come on top):

| kind | w1t1 | w1t2 | w1f1 | w1f2 | union |
|---|---|---|---|---|---|
| worn equipment (head/body/hands/legs/feet) | 889 | 589 | 439 | 441 | 1,221 |
| hair | 235 | 189 | 129 | 139 | 310 |
| weapons (main and off hand) | 109 | 86 | 72 | 74 | 165 |
| face | 102 | 89 | 69 | 72 | 118 |
| accessories (ear/neck/wrist/rings) | 50 | 30 | 13 | 20 | 63 |
| demihuman | 15 | 1 | 21 | 9 | 27 |
| monster-type NPC bodies | 9 | 4 | 9 | 9 | 21 |
| body base (4 slots per race fallback code) | 19 | 19 | 19 | 19 | 19 |
| tail | 13 | 11 | 4 | 5 | 13 |
| total | | | | | 1,957 |

Restricted to placements of layer class generic or quest (no festival, test or opening-only; `model-paths-base-layers.json`): 1,538 distinct paths in the union (equipment 922, hair 248, weapons 153, face 107, accessories 41, demihuman 25, monster 14, body 19, tail 9), and per territory 934 (w1t1, 517 placements), 901 (w1t2, 555), 746 (w1f1, 479), 757 (w1f2, 380). A first round limited to w1t1 + w1t2 base layers needs the union of the first two columns of the same files (count it from `model-paths-base-layers.json` filtered by the per-territory JSON; the index holds per-territory counts only).

## Behaviour hints present in the data

Raw only. `behaviorHints`: `moveAi` (1 on every marker but 3 in w1f1), `wanderingRange` (6), `route`, `eventGroup`, the marker `Behavior` field, and `chairMarkerWithin0_8m` (the nearest `ChairMarker` of the scene inside 0.8 m: 30 / 6 / 21 / 22 placements; **inferred** sitting candidate, the ChairMarker `nativeData` is carried). Base-level: `ENpcBase.Behavior` row id with the raw `Behavior` subrows (426 / 285 / 279 / 154 bases have one; columns are unnamed; no idle or pose clip is resolved), `Balloon` and `DefaultBalloon` ids with their text (104 / 96 / 151 / 94 bases), `Scale` (all placements have scale 1), `Invisibility` (raw 0 or 7), `Important`, `Visor`, `NotRewriteHeight`, and per DefaultTalk link `talkPoseActionTimelines`. Pop conditions: `PopWeather`, `PopTimeStart/End` are 0 on every marker; the layer-set rows and festival phase ids are raw (see Method). Quest-gated visibility is therefore carried only by layer sets and `SwitchTalk`/`PreHandler`/shop `questGate` rows; none of these is interpreted.

## Reachability cross-check

`reachable` is the per-marker result in `collision/gate-report.json` (union flood of the PopRange starts under the final mover rule, `levelPoints` type 1008): w1t1 448 of 544 base-layer markers, w1t2 452 / 583, w1f1 450 / 545 (flood capped at 3,000,000 nodes), w1f2 336 / 392 (capped). Festival-layer markers are excluded from the collision pack and the gate, so they carry `evaluated: false`; every non-festival marker (generic, quest, test and opening-only layers) is evaluated. The unreachable ones are the known interior, counter and isolated-landing placements (`territory-pipeline.md`, "Unreachable NPCs"); this is not a rendered or walked result. Notably 莫莫蒂, 奧托巴・珀托巴 (inn), 冒險者指導教官, 尤斯塔斯 (levequest issuer) and the airship ticket and landing agents are flagged unreachable.

## Proposals for the town stations (PROPOSALS, not applied)

Current client points (`TerritoryTown.gd STATION_NATIVE`, world metres): quest (-138.7, -3.3, -162.8), gear (-149.0, -3.3, -161.9), route (-135.3, -3.3, -167.2), all on the sunken aetheryte plaza; spawn (-47, 4, -136). None is an original placement. `station-proposals.json` has the full cards (Level row ids, layer, layer sets, distances to the invented points and the spawn).

| Station | Proposed original | Position (x, y, z) | Evidence | Flood |
|---|---|---|---|---|
| quest (冒險委託) | ENpc 1001353 莫莫蒂 (流沙屋總管), Level row 3146810, layer `QST_ENPC_001`, set [10]; opening variant 1003988 on `EVT_OP_ONLY_ENPC` (3969632) at (21.08, 7.45, -78.81) | (21.07, 7.45, -78.78), 89 m from the spawn | issuer or target of 15 of her 17 linked main-scenario quests (66131, 66159, 66087, 66088, 66045, 66196, 65963, ...); the opening quests 66130 to 66106 hand over to her; CustomTalk RegWilTheQuicksand | no (counter/interior) |
| quest, alternative | ENpc 1001310 帕帕斯, Level row 2453765 | (36.06, 7.98, -101.58) | the only `adventurers-guild` CustomTalk (RegWikAdvGuild_00059) in 130 | yes |
| gear (裝備整備) | ENpc 1004417 勞力士 (阿修迦納貿易公司), Level row 4067692, layer `QST_ENPC_008`, set [24] | (-33.61, 9.11, -84.26), 54 m from the spawn | GilShop 262671-262676, 263007, 263008 (Lv 1 clothing per race, 12 items each), 262640 (4 accessories), 262164 (17 general items); the only reachable gear-selling GilShop NPC in 130 | yes |
| gear, class gear | ENpc 1001975 扎吉爾斯維爾德 (weapons Lv 7-31, 4 items) at (-163.26, 12.59, 3.18); ENpc 1001974 里安妮 (armour Lv 21-35) at (-67.61, 4.59, -107.47); in 131: 捷勒斯・加格諾特 (weapons Lv 1-9 to 40-49, Level row 3642874) at (135.06, 3.98, -9.60) and 格瓦爾特 (armour Lv 1-8 to 40-49) at (122.39, 3.98, -58.21) | | the Lv 1-9 starter weapon and armour shops are in the Steps of Thal (131), not in 130; items from `GilShopItem`/`Item.LevelEquip` | no |
| route (出發) | ENpc 1001978 米米古恩 (陸行鳥廄), Level row 3643138, layer `QST_ENPC_007`, set [1] | (55.36, 4.12, -143.90), 103 m from the spawn | ChocoboTaxiStand 烏爾達哈 plus Warp fare-transport to 141 中薩納蘭 (80 Gil, class Lv 10) | yes |
| route, walking | ExitRange 2377075 to 140 西薩納蘭 at (-185.7, 17.3, -14.8), return PopRange 2377077; nearest NPC 米米秀 at (-175.6, 14.0, -8.4); ExitRange 2377056 to 141 at (47.2, 4.6, -168.6) | | the original has no NPC for walking out; MSQ 66159 (前往地平關) sends the player to the 140 gate | n/a |
| route, previous choice | ENpc 1004433 艾麗艾諾拉 (登艇接待員) | (-23.59, 83.2, -2.27) | airship fares to 132/128/419/144/963 (120-300 Gil, MSQ 66043, 66064, 66082 required): an airship ticket, not a field route; on the isolated landing | no |
| aetheryte | EObj Aetheryte row 9 (乙太之光廣場（格鬥士行會/不滅隊）, PlaceName 烏爾達哈現世回廊), marker 3885037, layer `LVD_aetheryte_01`; shards row 33 冒險者行會前 (64.24, 4.56, -115.30) and row 34 咒術士行會前 (-154.82, 14.65, 73.08) | (-144.51, -1.35, -169.66) | the crystal the client already opens at; Aetheryte sheet group 3 | n/a |

The nearest reachable service or quest NPC to the invented points is 奈奈巴露 (aetheryte guide) at (-143.05, -2.0, -153.52), 10 to 16 m away: the plaza has no gear, quest or route NPC in the original. The old station residents (1001353 quest, 1001975 gear, 1004433 route) were therefore distant, mostly unreachable people; the proposal keeps 莫莫蒂 for quest and replaces the other two.

## Gaps and what was not verified

* Nothing was seen in the client; positions and `yaw` are LGB values (yaw radians about Y from the matrix, equal to `Level.Yaw` where a Level row exists; `rotation` is the raw Euler triple). No walk or render check of any NPC.
* Layer-set semantics (which set is on for which quest state) and the festival schedule are not interpreted; `generic` versus `quest` is a name convention of this tool. WP10 owns the filter.
* 553 / 255 / 329 / 225 placements have no ENpcResident name; whether they should show at all is open (most are quest actors, crowd and test layers). Names are never invented.
* `ENpcBase.Invisibility` raw 7, `Behavior` row columns, `Balloon` timing, `Unknown0/1`, talk pose clips and Stain colours are carried raw. Idle, sit or lean clips are not resolved.
* The e0000 body rule and Viera face index are inferred (existence-verified only); skin, hair, eye and lip colours, skeletons, materials (`imc`), `eqp` hiding flags and Viera ears are not touched.
* SpecialShop, InclusionShop, DisposalShop, CollectablesShop contents are labelled by name only; no item lists, no prices (GilShop lists items, no prices read).
* Dialogue is a 30-character preview only (`DefaultTalk`); full speech wiring is the P03 package. Voice is absent.
* Reachability uses the union flood; fields are flood-capped (w1f1, w1f2), so unreachable there can mean "not reached before the cap".
* The nj4h96 sqlite lacks one existing weapon path (w0698b0012), so it is not a complete mirror of the game index; the index2 test is the stronger one.
* "Reachable" means reached by the union flood from any PopRange start of the scene (not from the player spawn, and not through any door, lift or counter event); equipment `variant` and the `imc` material and attribute mask were not read, so a variant that does not exist is not detected; whether `ENpcBase.Invisibility` 7 means hidden is open.
* The schema files marked "downloaded" in `schemas_src/PROVENANCE.json` come from a public GitHub raw URL (field names only); the project's pinned schema commit (83e965d) was not used for them, so a field-order difference between that commit and `latest` is possible; it was guarded by the field-count equality test and, for Item, by names resolving to the right data.

## Appearance conversion (WP04 conversion half, 2026-12-05)

Tool: `tools/engine_route/prepare_territory_npcs.py` (extends `prepare_town_npcs.build()`; run `--shard i/n`, max 3 shards used), manifests by `tools/territory/npcs/build_appearance_manifest.py`, stills by `tools/engine_route/render_town_npc_stills.gd`.

**Result.** 447 placements in scope (tier 1: 91 stations/chain/named w1t1; tier 2: 129 rest of w1t1; tier 3: 227 w1t2 generic; plus w1f1 7, w1f2 6 inside those tiers by class). 437 placements have an appearance, 432 distinct appearances converted (hash of customize + equipment + Scale), each `state/conversion-cache/town-npcs/<key>/npc.scn` (~10 MB, geometry embedded) + `npc.json` + `npc-build.json`. 10 placements have none: 5 monster + 4 demihuman ModelChara (1001345/46, 1001645, 1005989 郵差莫古利, 1009435 旅行莫古利, 1001728/29, 1001910/11, listed with skipReason; not routed through the monster converter this round) and 1 human appearance that did not convert (1001612 神色不安的婦人, see status*.json). `status-*of3.json` also holds 122 stale "failed KeyError ModelHead" entries from an earlier broken run (sheet-rewrite race, fixed by `_prepare_once`); their keys were hashed from empty equipment and match no placement.
Disk: town-npcs about 4.9 GB (432 x ~11 MB). The shared part store (towns/npc-assets: 2400 parts, 22 rigs, 24 weapons) was only appended to, its size was not measured (du times out).

**Manifest** `data/territories/npcs/<bg>.appearance.json` (bg w1t1 w1t2 w1f1 w1f2): `{tool,bg,territoryId,assetRoot:"state/conversion-cache",format,appearances:{key:{scene,recipe,root,heightScale,raceModel,idle,bones,weaponGap,skeletonGaps,partCount}},placements:[{instanceId,baseId,name,title,tier,layerClass,layer,layerSets,position,yaw,scale,functions,role,levelRow,behaviorHints,popConditions,pose:"standing",poseNote,modelKind,appearance:key|null,skipReason}]}`. Client: load `<assetRoot>/<scene>`, instantiate, read metas `animation_player_path` and `skeleton_path`, play clip `idle`, scale uniformly by `heightScale * placement.scale`, place feet at `position` (metres), rotate about Y by `yaw`; `appearance:null` means do not draw. Names/titles are already the TC strings.

**Gap table.**
| Item | Status |
|---|---|
| imc material variants | implemented (existing `source.material()` path); stills show correct variant colours, no untextured body parts seen |
| eqp hide flags | implemented for hair/head (hat NPCs show no hair clipping in stills); other slot flags not separately verified |
| extra skeletons | partial: hair/face use est tables; 68 appearances have no hair extra skeleton (hair0001 for race 101 x25, 301 x19, 1101 x13, 901 x8, 201 x3), recorded in `skeletonGaps`; those hairs are drawn without hair physics bones (static) |
| skin/hair/eye/lip colours | implemented via human.cmp palette; skin, hair (white, pink, green, red, black) and eye colours visibly differ in stills |
| child bodies | xx04 code path unchanged; no child NPC was in the still set, unverified visually |
| weapons | gap: unsupported weapon model families (201, 301, 901, 5601, 7001, 5301, 5501, 1708 etc.) fail attachment; NPC is drawn without it (`weaponGap`, about 210 appearances); axes/staves did show for supported families |
| sit/lean | not applied; all standing, `chairMarkerWithin0_8m` kept as hint |
| non-human | 9 placements skipped (see above) |

**Stills** `evidence/territories/town-npcs/*.png` (38, 420x700) and contact sheets `sheet0-4.png`. Covers 莫莫蒂, 帕帕斯, 勞力士, 米米古恩, 奈奈巴露, 阿爾菲諾 and 3-5 per race code (101,201,301,401,501,601,801,901,1001,1101,1201). Seen: full bodies, textured clothing, visible skin/hair/eye colours, Lalafell proportions and ears, Miqo'te ears and tail, headgear and an axe/staff on the back. Defects: weapons missing for most (see gap); NPC 奈奈巴露 face is covered by a mesh visor/helm (may be the original headgear, not checked against source); several NPCs share an outfit and differ only in hair (e.g. the two Highlander-type women on sheet2); no Au Ra, Hrothgar or Viera in this scope; an Elezen-type staff stands above the head height in one still (framing only). No missing body parts or white untextured surfaces seen in 38 stills. Engineering plus stills only; not seen in the game client.

## Applied in the server (2026-12-05, engineering evidence)

The invented SafeTown station points are replaced in the authority (`TownPresence.UldahStations`, `TerritoryNpcs`). Station positions come from the placement file and are not copied into code. No original placement is used, there is no fallback point, and a missing file means no station.

| Station id | Original | Radius (planar) | Reach evidence (walk graph from the spawn) |
|---|---|---|---|
| quest | ENpc 1001353 莫莫蒂, instance/Level 3146810 | 4.0 m `TownPresence.CounterRange`: she stands behind the Quicksand counter, so interaction is from the customer side | nearest reachable floor 1.77 m directly in front of her (0.25 m mover-grid flood from 帕帕斯's spot; 184 reachable cells within 4 m); nearest cell of the spawn walk graph 1.98 m |
| guild | ENpc 1001310 帕帕斯, 2453765 (adventurers' guild CustomTalk) | 2.5 m | checked in `town_stations_...` |
| gear | ENpc 1004417 勞力士, 4067692 | 2.5 m | checked |
| route | ENpc 1001978 米米古恩, 3643138 | 2.5 m | checked |
| aetheryte | Aetheryte row 9, marker 3885037 (plaza crystal) | 8.0 m (the crystal stands on a raised base; its own arrival PopRange 3693863 is 6.6 m from the marker) | checked |

`state.territory.stations[]` now carries `npcId`, `instanceId`, `name`, `title`, `yaw`, `functions` and `source` besides the position, range and `inRange`. **Client effect:** `TerritoryTown.gd` already takes the quest/gear/route positions and `inRange` from the server's `stations` (lines 250-256, `station_position`), so the existing client now moves those three stations to the original NPCs, 55-100 m from the old plaza points (the aetheryte stays at the crystal it already used). Its own station props will then stand on top of the original NPC spots, and `tests/client/TerritoryTownCheck.gd` walks to station points and may need its expectations updated. The new `guild` id is ignored by the current client (not in its `STATIONS`).

**Fast travel:** the original Ul'dah aethernet. Command `town-aethernet {aetheryteId}`: standing within 8 m of the plaza crystal (row 9) or 4 m of a shard (row 33 冒險者行會前, row 34 咒術士行會前), the player moves to the destination's original PopRange (3693863, 4168380, 4168385). All points of the served town can be used without attuning them first. `state.territory.aethernet[]` lists each point with its range, `inRange` and distance. Measured: the spawn is 88.9 m from 莫莫蒂 (planar); shard 33's arrival point is 59.5 m from her; the plaza crystal is about 100 m from the spawn in the other direction, so the aethernet does not shorten the first walk to 莫莫蒂. A journal "go to" was not added (open for the coordinator).

**Nearby NPCs:** `state.territory.npcs[]` in town and `state.field.npcs[]` in the field list the original placements within 40 m (nearest first, at most 32). Each entry has `id` (ENpcBase), `instanceId`, `name`, `title`, position, `yaw`, `functions`, `layerClass`, `levelRow` and `distance`. Festival, test and opening-only layers are not shown. Visibility of the remaining layer sets is not interpreted (WP10). Nothing here has been seen in the client.

### Appearance conversion, phase 3 (2026-12-05; supersedes the numbers above where they differ)

Engineering checks plus standalone stills (Godot, no server); nothing here was seen in the game client.

**Result now.** 447 placements, 447 with an appearance (human 438, non-human 9), distinct appearances per manifest: w1t1 202, w1t2 224, w1f1 7, w1f2 6 (human scenes plus 4 non-human models; the two posed NPCs have their own keys), 0 failed. Every human scene was rebuilt (textures now shared, hair fix, weapons). The earlier 122 stale `KeyError ModelHead` status entries were removed from `status*.json` (121 left after the last rerun, all removed; no entry is `failed` any more).

**1. Weapons** (`prepare_town_npcs.Source.WEAPON_KEYS` / `WEAPON_EVIDENCE`, `sheathed()`). The old code failed because its family -> atch key table only knew 401/403/501/801/1001/5001/5201. The key is not stored in any sheet; families were tied to categories through `Item.ModelMain` x `Item.ItemUICategory` (TC sheets) and the key chosen as below. Result per family (appearance counts, 211 attached, 14 hidden by design, 6 unresolved):

| Family (category) | atch key | Result | Evidence level |
|---|---|---|---|
| 201 single-hand sword | swd | fixed, 78 | confirmed (prepare_class_playback GLA `swd`) |
| 301 fist | 2ff | fixed, 18 | inferred (2ff = fist key; ItemUICategory 1) |
| 901 one-hand rod | rod | fixed, 22 | confirmed (prepare_player_races THM `rod`) |
| 1708 grimoire | 2bk | fixed, 3 | confirmed (prepare_class_playback ACN `2bk`) |
| 601 bow | 2bw | fixed, 3 | confirmed (prepare_race_gear) |
| 7001 pickaxe | pic | fixed, 27 | inferred |
| 7201 fishing rod | fsh | fixed, 1 | inferred |
| 5601 alembic | alm | fixed, 24 | inferred |
| 5101, 5301 hammers | mlt (same offsets as hmm) | fixed, 3 + 12 | inferred |
| 5501 needle, 5401 head knife | ndl, let | hidden by design: the atch scale is 0 (needle bone `j_ude_b_l`, 5401 `n_buki_r`), so nothing is drawn; 12 + 1 appearances | inferred |
| 401, 501, 801, 1001, 5001, 5201 | existing | still attached (4+2+3+9+1+1) | confirmed |
| 1703, 5121, 9001 (3), 697 | none | still failing: no Item row ties these model sets to a category (NPC-only models; 697 is a head item used in the main-hand slot), so no atch key can be named; 6 appearances stay without a weapon | unresolved |
| 65535 | n/a | slot empty, no weapon | n/a |

Where an attachment bone is missing in a skeleton the build is retried without the weapon and `weaponGap` says so (none occurred). Off-hand (shield, 101) is not attached. Stills: `evidence/territories/town-npcs/weapons/sheet-weapons-before-after-full.png` (8 NPCs, top row before, bottom after). Seen: a sword at the hip of the armoured 201 NPC, a pickaxe on the back of the 7001 NPC, an alembic/small tool at the hip of the 5601 NPC, a bow on the back of an Elezen archer (sheet4). Small hip items (fist 301, rod 901) and the grimoire are hard to read at this size, the 5301 hammer is hidden under the coat in the front view, the 5501 NPC shows nothing by design. Whether 'mlt', 'alm', 'pic', 'fsh', '2ff' are the keys the original client uses is not proven.

**2. Failed human (1001612 神色不安的婦人).** Cause: hair h0010 for c0401 weights the legacy name `e_kao`, which only exists in a hair extra skeleton that is absent from the index; the builder maps `e_*`/`c_*` to `j_*` only for parts with `kind == "hair"`, and `prepare_town_npcs.build()` never set `kind`. Fix: `part["kind"] = kind`. Still: `evidence/territories/town-npcs/401_1001612_fixed.png` (textured, hair and headcloth present). The "68 skeleton gaps" (hair0001 etc.) are not defects: those hairs have no extra skeleton in the index and their weights resolve on the base skeleton; they are recorded as `skeletonGaps` only.

**3. Non-human (9 placements).** `tools/engine_route/prepare_territory_npcs_nonhuman.py` calls the territory-monster tools unchanged (`w1f1/convert.py convert()` for the monster, `convert_territory.build_demihuman()` for demihumans, with the ENpcBase equipment passed as a synthetic NpcEquip row and `DEMI_CLIPS` replaced by the common `bt_common/resident/idle.pap` take `cbnm_id0`, because these models have no `bt_swd_sld` combat PAPs). Output `state/conversion-cache/town-npcs/_nonhuman/<label>/enemy.scn` + `index.json`. Converted: monster ModelChara 221 (m0059b0001, 5 placements: 1001645, 1001728, 1001729, 1001910, 1001911; idle `cbbm_id0`), demihuman d0001 (chocobo, 1001345 and 1001346, idle `cbnm_id0`), d1013 (1005989 郵差莫古利) and d1006 (1009435 旅行莫古利). The route's own `ok` flag is false for all of them because they lack attack/death clips; the scenes and idle exist. These scenes keep the native clip name (no clip called `idle`): the manifest `clip` field names it. Weapons/dyes are not applied. Textures stay embedded. Stills: `nonhuman/sheet-nonhuman.png`: the chocobos are textured with harness; the m0059 monster is a red hooded creature, textured; the moogles are textured but the framing of the small postman moogle is off (it hovers; the still frames from the root bone height).

**4. Poses.** Behavior rows (`ENpcBase.Behavior`, columns 2 and 5 resolve to ActionTimeline ids) were scanned for sit/chair/ground/lean/doze/lie/rest/kneel/sleep keys. Only 2 of 447 placements name one: 1001678 `emote/s_doze` (seated doze pose, clip `chara/human/cXXXX/animation/a0001/bt_common/emote/s_doze.pap` take `cbem_s_doze`) and 1001658 `event_base/event_base_lie_suffering` (lying on the ground). They are built under the clip name `idle`, their appearance key includes the timeline, and the placement `pose` carries the key. 20 placements have a chair marker within 0.8 m but no clip named by the data: unresolved, standing (`poseNote` says so). Other Behavior rows name alternative standing idles (`event_base_idle1-4`, `rookie` ...), not applied. Still: `poses/sheet-poses.png` (4 chair-marker NPCs standing, then lie then doze): the doze NPC sits with arms on the lap; the lying NPC is curled on the ground and is hard to read from the front; ground height and root offsets of both clips are unchecked.

**5. Disk.** Textures are written once per distinct image to `state/conversion-cache/towns/npc-assets/textures/<sha256[:24]>.res` and referenced from the scene by absolute path (`build_actor.gd externalize_textures`, enabled by `shared_textures` in the build config; other callers unchanged). Load steps for the client are unchanged (instantiate the `.scn`); the scene only needs the textures folder at the same absolute location, so moving the repository requires rebuilding. Result: scenes dropped from ~10 MB to ~0.3-1 MB; `town-npcs` 4.9 GB -> 1.3 GB (including `_nonhuman`, whose textures are still embedded) plus 3220 shared textures (~0.95 GB, shared with later builds) = about 2.3 GB total. Meshes remain embedded (0.85 MB per scene). Rendered check: the rebuilt scenes looked the same as the embedded ones in the 39 re-rendered stills (`evidence/territories/town-npcs/sheet0-4.png`).

**Manifest additions.** `appearances[key]` now has `clip` (clip to play, `idle` for humans, native take name for non-human), `pose`, `weaponAttach {entry,bone,family,nativePath,evidence}`, `weaponGap {kind: hidden-by-design|unresolved, detail}`, `externalTextures`, `sceneBytes`; non-human appearances have `route`, `modelChara`, `slots`; placements keep `pose` / `poseNote` (`standing` unless a clip is named). Final scale = `heightScale * placement.scale`.


## Phase 2: placements and appearances for the next 20 packs (2026-12-05)

Packs, in main-story order: w1e4, s1t1, s1t2, f1t1, f1t2, s1f4, f1f1, w1e6, w1f3, w1f4, f1f2, f1f3, s1f5, f1f4, s1f2, s1f3, r1f1, l1f1, w1f5, s1f1 (territory id = first TerritoryType of the scene). Same pipeline as the first four, extended, not redesigned. Engineering checks and standalone Godot stills only (`render_town_npc_stills.gd`, no server); nothing was seen in the game client and nothing here is human playtesting.

**Tools and options added.**

* `tools/territory/npcs/build_npcs.py --bgs a,b,c`: builds only those `<bg>.json`, merges their entries into `index.json` and leaves `model-paths*.json` of the first four alone (`EXTRA_BGS` has the territory ids). `aetherytes` is optional in `markers.json` (w1e4 has none). The nj4h96 sqlite connection is opened `mode=ro` and closed after the path checks (access rule).
* `tools/territory/npcs/export_planner_layer.py`: writes `scene/layers/planner.json` for the packs that have `level/planner.lgb` (s1t1 s1t2 f1t1 f1t2 f1f1 w1f3 w1f4 f1f2 f1f3 f1f4 s1f3 s1f1). **Pipeline gap found and closed:** the scene cache never read `planner.lgb` (`build_scene.py LAYER_FILES = bg, planevent, planmap, planlive`). In the Limsa, Gridania and Black Shroud scenes it holds the 2.x quest and resident actors: without it 12 of 12 main-scenario NPCs with a Level row in f1f1 (e.g. 加爾弗里德, MSQ 65737), 5 of 7 in f1t2, 5 of 12 in f1t1 and 2 to 7 in each other planner pack were not placed at all. `build_npcs.py` now reads it as layer file `planner` (EventNPC and ChairMarker only). Cross-check with the nj4h96 pack (`scenes` table, read-only): the planner.lgb EventNPC counts of f1f1 (180), s1t1 (195) and f1t2 (210) equal ours. The scene cache itself, `markers.json` and the collision gate are unchanged, so planner placements have `reachable.evaluated: false`. Planner chair markers feed the chair hint only. w1f3, w1f4, s1f3 and s1f1 have a planner.lgb without EventNPCs.
* `layer_class` additions (same meaning, permanent service/handler layers): `PUB_ENPC(_*)`, `CHOCOBO_nn`/`CHOCOB_nn`, `GRAND_COMPANY_LEVE`, `GUILDORDER`, `QST_SPECIALSHOP_xxx`, `QST_WARP_n` are `generic`; `SUBxxxnnn` without prefix is `quest`. Checked: zero layer-class changes in the 2,826 placements of the first four. Left in `other`: `FATE_006` (f1f1, one placement; FATE actor, not converted).
* `check_npcs.py --bgs a,b,c` (writes `evidence/territories/npcs-check-phase2.json`): ledger = planevent + planner EventNPC counts, model paths from the new files' bases, plus a check per pack that every main-scenario issuer/target with a Level row in that territory is placed. 89 checks, 0 failed (the first-four run still has 0 failures). Two check rules changed: the yaw-versus-Level.Yaw tolerance is applied to non-festival rows (festival rows differ by up to 0.0117 rad, never placed), and a path missing from the nj4h96 sqlite passes if it is in the installation's index2 (3 such paths: `chara/equipment/e5031/model/c0101e5031_met.mdl`, `chara/equipment/e6009/model/c0201e6009_dwn.mdl`, `chara/weapon/w9001/obj/body/b0453/model/w9001b0453.mdl`).
* Unplaced Level rows that remain (Type 8 rows of the territory whose ENpcBase is no marker): w1e4 0, s1t1 26, s1t2 1, f1t1 4, f1t2 30, f1f1 5, f1f4 4, s1f2 2, others 0 (w1t1 has 23); none of them is a main-scenario issuer/target.
* `prepare_territory_npcs.py --bgs ... [--shard i/n] [--force --only-weapon-gap | --only-empty-slots]`, `tiers_new()`: **scope of phase 2** (differs from the first four, whose tiers are unchanged): placements of base layers only (festival, test, opening-only, temporary are never converted). Tier 1 = any issuer/target of any main-scenario route in `chain.json` (1,192 ENpc ids, all three routes), every `service`-role NPC and every named generic-layer NPC; tier 2 = the remaining generic-layer placements; tier 3 = in the four towns (s1t1 s1t2 f1t1 f1t2, where the residents sit in quest-named layers) the remaining named quest-layer NPCs. Fields leave unnamed and non-chain quest-layer NPCs out (they only stand there during their quest).
* `build_appearance_manifest.py --bgs ...` and `prepare_territory_npcs_nonhuman.py --bgs ...` (keeps existing index entries, one conversion per monster ModelChara, index written after each base).
* `tools/territory/npcs/render_pack_sheet.py <bg>` (contact sheet of up to 16 chosen by cover of race model, new race first, non-human, pose, weapon family and gap), `report_phase2.py` (per-pack accounting, `evidence/territories/town-npcs/phase2-report.json`). Schema-file race: not hit again (the builder is run once before the shards, shards use `_prepare_once`).

**Placements** (`data/territories/npcs/<bg>.json`; class by the rules above; tiers by `tiers_new`):

| bg | territory | markers (planevent / planner / planmap) | festival | test | opening | generic | quest | other | tier 1 / 2 / 3 |
|---|---|---|---|---|---|---|---|---|---|
| w1e4 | 210 | 9 (9 / 0 / 0) | 0 | 0 | 0 | 9 | 0 | 0 | 2 / 7 / 0 |
| s1t1 | 128 | 904 (709 / 195 / 0) | 542 | 0 | 31 | 3 | 328 | 0 | 44 / 0 / 145 |
| s1t2 | 129 | 384 (211 / 173 / 0) | 42 | 0 | 0 | 4 | 338 | 0 | 38 / 0 / 178 |
| f1t1 | 132 | 360 (188 / 172 / 0) | 83 | 0 | 28 | 135 | 114 | 0 | 76 / 71 / 95 |
| f1t2 | 133 | 1315 (1105 / 210 / 0) | 1026 | 0 | 0 | 171 | 118 | 0 | 92 / 88 / 87 |
| s1f4 | 138 | 438 (438 / 0 / 0) | 3 | 0 | 0 | 170 | 265 | 0 | 74 / 97 / 0 |
| f1f1 | 148 | 313 (121 / 180 / 12) | 74 | 12 | 0 | 127 | 99 | 1 | 65 / 64 / 0 |
| w1e6 | 212 | 261 (261 / 0 / 0) | 0 | 0 | 0 | 251 | 10 | 0 | 181 / 73 / 0 |
| w1f3 | 145 | 366 (366 / 0 / 0) | 9 | 0 | 0 | 139 | 218 | 0 | 57 / 85 / 0 |
| w1f4 | 146 | 376 (376 / 0 / 0) | 0 | 0 | 0 | 140 | 236 | 0 | 58 / 89 / 0 |
| f1f2 | 152 | 382 (264 / 118 / 0) | 5 | 0 | 0 | 101 | 276 | 0 | 55 / 51 / 0 |
| f1f3 | 153 | 358 (194 / 164 / 0) | 0 | 0 | 0 | 123 | 235 | 0 | 72 / 54 / 0 |
| s1f5 | 139 | 182 (182 / 0 / 0) | 0 | 0 | 0 | 44 | 138 | 0 | 22 / 26 / 0 |
| f1f4 | 154 | 326 (153 / 173 / 0) | 20 | 0 | 0 | 178 | 128 | 0 | 92 / 87 / 0 |
| s1f2 | 135 | 552 (552 / 0 / 0) | 52 | 0 | 0 | 7 | 493 | 0 | 21 / 4 / 0 |
| s1f3 | 137 | 1097 (1097 / 0 / 0) | 735 | 0 | 0 | 116 | 246 | 0 | 50 / 67 / 0 |
| r1f1 | 155 | 685 (685 / 0 / 0) | 0 | 0 | 0 | 262 | 423 | 0 | 128 / 147 / 0 |
| l1f1 | 156 | 528 (528 / 0 / 0) | 0 | 0 | 0 | 148 | 380 | 0 | 91 / 69 / 0 |
| w1f5 | 147 | 240 (240 / 0 / 0) | 0 | 0 | 0 | 124 | 116 | 0 | 24 / 101 / 0 |
| s1f1 | 134 | 205 (205 / 0 / 0) | 42 | 0 | 0 | 2 | 161 | 0 | 8 / 1 / 0 |

**Appearances** (`<bg>.appearance.json`, format unchanged; "new" = first appearance key in list order, "reused" = already used by the first four packs or an earlier pack; the scene MB are the sums of `sceneBytes` of the new keys, textures excluded):

| bg | placements | with appearance | distinct | new | reused | new race models | non-human | posed | no appearance | new scene MB |
|---|---|---|---|---|---|---|---|---|---|---|
| w1e4 | 9 | 9 | 7 | 5 | 2 | - | 0 / 0 | 0 | 0 | 14.5 |
| s1t1 | 189 | 189 | 167 | 164 | 3 | 604, 701, 1501, 1801 | 6 / 6 | 0 | 0 | 675.9 |
| s1t2 | 216 | 216 | 172 | 140 | 32 | 1401 | 11 / 11 | 0 | 0 | 598.4 |
| f1t1 | 242 | 237 | 208 | 187 | 21 | - | 13 / 13 | 3 | 5 | 575.7 |
| f1t2 | 267 | 265 | 244 | 216 | 28 | - | 9 / 9 | 1 | 2 | 694.8 |
| s1f4 | 171 | 171 | 169 | 164 | 5 | - | 18 / 18 | 0 | 0 | 579.0 |
| f1f1 | 129 | 129 | 125 | 122 | 3 | - | 12 / 12 | 0 | 0 | 276.3 |
| w1e6 | 254 | 254 | 89 | 78 | 11 | - | 2 / 2 | 0 | 0 | 339.4 |
| w1f3 | 142 | 142 | 138 | 132 | 6 | - | 9 / 9 | 0 | 0 | 435.1 |
| w1f4 | 147 | 147 | 144 | 142 | 2 | - | 18 / 18 | 0 | 0 | 458.9 |
| f1f2 | 106 | 106 | 105 | 99 | 6 | - | 14 / 14 | 0 | 0 | 255.5 |
| f1f3 | 126 | 126 | 122 | 109 | 13 | 9204 | 9 / 9 | 1 | 0 | 350.2 |
| s1f5 | 48 | 48 | 48 | 44 | 4 | - | 8 / 8 | 0 | 0 | 363.4 |
| f1f4 | 179 | 179 | 173 | 164 | 9 | - | 26 / 26 | 1 | 0 | 519.7 |
| s1f2 | 25 | 25 | 24 | 19 | 5 | - | 6 / 6 | 0 | 0 | 73.0 |
| s1f3 | 117 | 117 | 115 | 108 | 7 | - | 7 / 7 | 0 | 0 | 600.3 |
| r1f1 | 275 | 275 | 260 | 251 | 9 | - | 11 / 11 | 3 | 0 | 366.2 |
| l1f1 | 160 | 160 | 145 | 129 | 16 | 804 | 11 / 11 | 3 | 0 | 366.6 |
| w1f5 | 125 | 125 | 123 | 120 | 3 | - | 12 / 12 | 0 | 0 | 298.3 |
| s1f1 | 9 | 9 | 9 | 7 | 2 | - | 2 / 2 | 0 | 0 | 31.2 |

Totals: 2,936 placements, 2,929 with an appearance, 2,587 distinct appearances in the manifests (2,400 new, 187 reused), 204 non-human placements drawn, 12 posed NPCs from Behavior data, 0 failed human builds. 2,240 distinct human keys were built for the packs (all exist); about 9.3 GB of `npc.scn` (average 3.5 MB: embedded mesh plus references to the shared textures) and 5.2 GB in `_nonhuman` (textures embedded), `town-npcs` is now about 14 GB; the shared texture store `towns/npc-assets/textures` grew by about 1.8 GB (files newer than the last shard start; the first start was not measured). D: has 330 GB free.

**No appearance (7 placements).** f1t1 1000804, 1000805, 1000806 (no race and no ModelChara: event actors, unnamed), 1015042 and 1015066 希德勒格, f1t2 1028418 and 1028427 阿拉嘉: Au Ra Xaela (Tribe 12) with `Face` 103; the index has face files f0001-f0004 and f0201-f0202 only for c1301/c1401, so no file matches the stored value and no face is guessed (open question: how Face 101-104 of Xaela maps to f0201-f0204). Everything else in scope has a scene.

**New race / body types met, and what was new in code.**

* Hrothgar male (c1501, s1t1): converted through the existing human path (tail t0001). Tails t0002-t0004 of c1501 have a model but no material folder (the mdl names `mt_c1501t0001_a.mtrl`, found only under t0001): `build()` now catches the bridge failure and builds the NPC without the tail, recording it in `skeletonGaps` (one appearance, 1029130/1029131 拉德萬; not guessed).
* Viera female (c1801, s1t1 s1t2 ...) and Au Ra female (c1401, s1t2): the Viera face index rule of `build_npcs.py` (f0001-f0004, no +100) was not in `prepare_town_npcs.build()`, which asked for f0102 and failed 3 appearances; fixed (`base["Race"] == 8`, `index %= 100`). Viera ears and Au Ra horns are not separately checked; the Viera in the s1t1 sheet shows a flower crown and no ears (ears are accessory-slot geometry, the known open gap).
* Child codes seen: 604 (child body code, Alisaie in s1f3/w1f5, s1t1 first), 804 (Miqo'te female child, l1f1), 9204 (generic child fallback, f1f3); 504 and 104/204 already existed. Miqo'te male c0701 is new as an adult code. Alphinaud/Alisaie (504, 604) show white patches on the leg pieces in the stills (s1f3 sheet, f1t1, w1f5); the cause is not examined (outfit texture or alpha), flagged.
* Beast tribes as ENpc: ModelChara Type 2/3 NPCs are converted through the existing route (below); seen in the stills: chocobo, moogle, sylph, bird-like and lizard-like beast folk, a goblin-like pot dweller, small monsters, and Primal/god event models (identification by look only; names come from the ENpcResident rows).
* **Bare slots (shared rule changed).** `build()` skipped every slot whose Model value is 0, so a quest NPC with no Legs/Hands/Body/Feet row was drawn without those parts (seen: 克・莉霞 1005199, floating boots and no legs). An unset Body/Hands/Legs/Feet slot is now the default equipment e0000 (the bare body part; Head stays empty, 0xFFFF stays hidden). All 227 appearances with such a slot were rebuilt (190 in the new packs, 37 in the first four; keys unchanged because the hash is of the sheet rows); first-four manifests regenerated, counts unchanged. Still: `evidence/territories/town-npcs/_fix/801_1005199_naked_slot_fix.png`. Consequence seen in the sheets: some NPCs now appear in bare-body smallclothes (e.g. 1005325, 1003536, 1003539, 1005341), as the rows say; in the original some of these may receive equipment from quest scripts (not checked).
* **Non-human** (`prepare_territory_npcs_nonhuman.py`): 204 placements, 206 ENpcBase entries in `_nonhuman/index.json` (164 demihuman, 42 monster), all with a scene and an idle clip. Five god/event monster models (m8067, m8153, m8177, m8277, m8325: 月亮神梅茵菲娜, 戰爭神哈羅妮, 大地神諾菲卡, 奧猴寶寶 and others) have only the resident clips (`cbnm_id0`, `cbnm_idact1`); the route picked `idle: null`, the Godot build failed at `build.gd:9` and each attempt hung until its 300 s timeout (4 min per base). They now get `cbnm_id0` (the NPC idle the demihumans use). Labels: monsters are per ModelChara, demihumans per `npcequip<ENpcBase>` so equipment variants do not overwrite each other. The still renderer frames very large or wide models too tightly (m0197 object in f1t2, the black spider in f1f1 and s1f2, the chocobo chick): framing only.
* Posed NPCs resolved from Behavior rows (clip named, played as `idle`): f1t1 3, f1t2 1, f1f3 1, f1f4 1, r1f1 3, l1f1 3 (12; sit and doze poses are legible, one lying actor in r1f1 renders as a small curled fragment, 1006480). Chair-marker NPCs without a named clip stay standing, as in the first four.

**Weapon gaps (new families).** Final attach keys of `WEAPON_KEYS` (`confirmed` = used by a project converter; everything else is labelled `inferred` in `WEAPON_EVIDENCE` and the manifest `weaponAttach.evidence`). Added as **inferred** by the same `Item.ModelMain x ItemUICategory` join as in phase 3, because they share the category of a confirmed family: 202 -> `swd` (ItemUICategory 2 like 201; 203 appearances), 814 -> `rod` (category 9 like 901), 603 -> `2bw` (4 like 601), 302 -> `2ff` (1 like 301), 1709, 1710, 1701 -> `2bk` (10 like 1708). Stills show them attached (swords at the hip in w1e4/s1t1, grimoires in s1t2).

Unresolved (no key named; the NPC is drawn without the weapon; appearance counts after the rebuild; ItemUICategory of the Item rows that use the model in brackets):

| Family | Appearances | Item evidence |
|---|---|---|
| 7101 | 78 | category 30 (96 items) |
| 9001 | 49 | no Item row |
| 5701 | 24 | category 26 (98 items) |
| 1703 | 19 | no Item row |
| 1801 | 14 | category 84 |
| 2301 | 8 | category 97 |
| 1302, 1704 | 6 each | no Item row |
| 2505 | 5 | category 106 (1 item) |
| 697 | 5 | head items (as in the first four) |
| 2601 | 4 | category 107 |
| 2001, 5121 | 3 each | category 88, none |
| 9901 | 2 | category 46/45 (food items) |
| single: 9029, 2401 (cat 105), 2104 (cat 89), 8037, 9019, 3101 (cat 110), 803, 351, 1201, 1101, 5041 (cat 13) | 1 each | mostly armour set ids in the weapon slot or no Item row |

`let`/`ndl` families stay hidden by design (scale 0 in the atch; 18 appearances in these packs). Off-hand is still not attached. The atch entries for dagger, gun, chakram, hatchet and skillet types were not chosen by guess.

**Stills** `evidence/territories/town-npcs/<bg>/sheet.png` (16 each, 7 for w1e4, 9 for s1f1; `selection.json` and `jobs.json` beside it; picked by cover of race model, new race first, non-human, pose, weapon family and gap). Looked at with the image viewer after the last rebuild: no missing body parts, no untextured (white or untextured) surfaces and no detached weapons except the following. Defects/flags: (1) the legs of the bare-slot case, fixed (above); (2) white patches on the leggings of Alphinaud/Alisaie bodies (504/604); (3) a light lattice patch at the skirt hem of one 301 NPC in w1e4 (1005168); (4) detached parts floating above the monster 1045993 奧猴寶寶 (s1t2 sheet; props of the model, not examined); (5) tight framing of large non-human models; (6) the lying pose in r1f1; (7) Viera ears absent; (8) smallclothes NPCs as above. The previous round's "no Au Ra, Hrothgar, Viera" statement is now outdated: Hrothgar male, Viera female and Au Ra female appear in s1t1 and s1t2.

**Open for the coordinator.** (a) the Xaela face index (2 NPCs); (b) the unresolved weapon families above need atch keys from an original source; (c) whether smallclothes NPCs get equipment from scripts; (d) Limsa residents are quest-named layers, so the "generic" class is small there and the town tier 3 rule carries them; layer-set gating is still not interpreted (WP10); (e) planner placements are not in the collision gate (`reachable.evaluated: false`); (f) `markers.json` of the scene cache does not contain planner NPCs, so a consumer that reads only `markers.json` misses them: use `data/territories/npcs/<bg>.json`.
