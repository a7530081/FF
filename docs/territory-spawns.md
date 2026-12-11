# Territory monster spawns

Owner: `tools/territory/build_spawns.py` and its `_spawn_*.py` helpers. First territory: Western Thanalan (TerritoryType 140, `bg/ffxiv/wil_w1/fld/w1f1`), built 2026-12-04.

Every result on this page is an engineering check of data files. No monster has been spawned, rendered, heard or played in the client.

## What the local client does and does not contain

| Question | Local TC data | Consequence |
|---|---|---|
| Where ambient monsters stand | Not in the client. The planmap LGB has empty layers named `LVD_BNPC_01`–`06`, `LVD_BNPC_05_boss` and `LVD_NM_01`. Its PopRanges carry no monster ids. | Placement must come from an external reference. Its layer ids are checked against these empty layers. |
| Quest-only monsters | Level rows of type 9 (`Object` = BNpcBase). | Used to cross-check the reference's coordinates. |
| Names | BNpcName column 0. | Copied verbatim. This is the only name source. |
| Appearance | BNpcBase column 3 → ModelChara (model 3, SEPack 4, type 5, base 6, variant 7). BNpcBase column 0 = scale. | The model, skeleton, PAP and IMC paths are derived and checked in the index. |
| Which hunting-log monsters belong to the zone | MonsterNoteTarget: column 1 = BNpcName; columns 2–4 = zone PlaceNames; columns 5–7 = the matching location PlaceNames. | The column pairing was read from the PlaceName text, not taken from a modern schema. |
| Sub-areas | planmap MapRange markers with `PlaceNameBlock` (area) and `PlaceNameSpot` (landmark). | Each spawn point is placed in an area and spot. |
| Floor | `state/conversion-cache/territories/<bg>/collision/collision.rcol` (collision section of territory-pipeline.md). | The floor under each point is checked. |

## Source chosen: Sapphire `data/bnpcs/<bg>/<bg>.json`

- **Source.** This is the dataset and commit the project already pinned for Toto-Rak, Bard 35 and the job trials: [SapphireServer/Sapphire@620aed1](https://github.com/SapphireServer/Sapphire/tree/620aed104d06943b229c1dd2d18e60fd5088d76d).
- **Files.** `data/bnpcs/w1f1/w1f1.json` (730,682 bytes, SHA-256 `05e26128…c8e7`) was retrieved 2026-12-04. Saved beside it in `work/spawn_refs/sapphire-620aed1/`: `LICENSE.md` (AGPL-3.0), `README.md`, a retrieval log, and the unused `w1f1_paths.json`.
- **Version caveat.** The README at this commit says the branch targets client 3.3. The installed TC client is 7.3. The repository does not document how the data was captured.
- **Content.** Each entry gives:
  - instance id, BNpcName id and BNpcBase id;
  - level, position and rotation;
  - `activeType`, `Sense[2]` and `SenseRange[2]`;
  - `popInterval`, `nonpop`, `wanderingRange` and link data.
- **Why this source:**
  - It is the only open per-instance dataset found that covers open-world fields.
  - It is the source already accepted in this project.
  - It passed every local cross-check below.
  - No other dataset was downloaded.
- **Field semantics.** These are Sapphire's code reading at the same commit, not TC facts:
  - `SenseType`: 1 vision, 2 hearing, 3 presence. Source: `src/common/Common.h`.
  - `activeType == 1` means passive. Source: `BNpc.cpp` L84/L884.
  - Sense range shrinks with level difference and is 0 at a 10-level gap.
  - Vision uses a 75° cone.
  - `WanderingRange 0` means immobile.

### Cross-checks against local evidence (Western Thanalan)

| Check | Result |
|---|---|
| Reference layer `groupId`/name vs TC planmap/planevent `LayerId`/name | 35/35 identical |
| Level type 9 rows of TerritoryType 140 that are also reference instance ids | 51 of 60. All 51 have the same BNpcBase. 50 are within 1 mm; `QST_GaiUse208` row 4622373 is 9.37 m off. |
| TerritoryType 140 type-9 rows missing from the reference | 9 rows with instance ids ≥ 6.8 M (bases 7218, 7495, 9838–9840, 11441–11442). They are post-3.3 content. |
| Type-9 rows of the other TerritoryType rows that share this bg (255, 267, 269, 273, 278) | 60 rows, none in the reference. These are quest-instance copies of the map; the field file does not cover them. |
| Spawn points on the baked collision pack (`collision.rcol` SHA-256 `b0d7d0e4…7039`, baked 2026-12-04 23:04 by the collision owner) | 456/457 have a standable floor within 0.5 m. 435 are within 5 cm, median gap 0.000 m. The one failure is quest point 4068766 (`QST_CLSPGL_050`), 1.38 m above the floor. Reachability over the derived walk graph and body clearance (`CanStandAt`) were **not** checked. |
| Sub-area containment | 457/457 points fall in a MapRange area. 86 also fall in a landmark spot, e.g. 28 Garlean points in 帝國軍前哨基地 and 21 in 豐饒神井. |
| Hunting log (MonsterNoteTarget with zone 西薩納蘭) | 37 rows, 32 distinct monsters. 28 are in this territory's ambient set and their areas agree. 2 have Copperbell Mines locations and 2 have no reference spawn. |

Low drift between 3.3 and 7.3 is supported by the 51 Level-row joins and by the floor fit. It is not proven for the ambient layers, because the client has no rows for those layers.

### Disagreements, reported rather than resolved

1. **Spot never reached.** The hunting log places 花甲蟲, 擬仙人掌怪 and 巨龜 at the spot 薩薩莫八十罪梯. All their reference points are inside its area 金錘台地, but none falls inside that spot's MapRange boxes. Over all points, the nearest come to 1.35 (ladybug, 17 m from the range centre), 1.38 (cactuar, 13 m) and 3.05 (tortoise, 50 m) in the range's unit shape, where 1.0 is the boundary. The log's spot is probably a nearby landmark label. This is not proven.
2. **Missing NM/boss data.** 長腿老爹 (BNpcName 869, at 西風岬) and 伐木巨人 (785, whole zone) are in the hunting log but have no reference spawn. The TC LGB has layers that are empty in the reference: `LVD_BNPC_05_boss`, `LVD_NM_01`, planlive `RARE_POP` and `LVD_ec043_boss`. Both monsters are probably in those layers. This is unresolved.
3. **Outside this map.** 復仇者 烏拉諾斯 and 強腕的居格斯 have Copperbell Mines locations (instance PlaceNames). They are not part of this territory.
4. **FATE layers without reference data.** FATE_003/006/011/016/022/027/028, ANNIVERSARY_2015 and EASTER_2014 have no reference entries.
5. **Quest row moved.** Level row 4622373 is 9.37 m from the reference position. The TC row wins for that quest spawn.
6. **Uniformity.** Every group has one `activeType` and one `Sense` pair, so the derived aggro needs no majority choice. Each point also keeps its raw reference record (`points[].reference`). `horizontalPopRange` is non-zero only on three quest entries (2 m and 4 m); ambient points have none.
7. **Unlinked FATEs.** No integer column of the TC Fate sheet points at a Level row in this territory. FATE layers are therefore not linked to Fate rows.

## Western Thanalan ambient table

Groups come from the 33 `LVD_BNPC_*` (BNpcName, BNpcBase) pairs, 384 points in total.

**How to read the columns:**
- **Count, level and aggro** are reference-derived.
- **Respawn** is the raw `popInterval`. Its unit is assumed to be seconds.
- **Area** is local-derived.
- **Model status** comes from the conversion caches (see below).
- **Sound** columns:
  - **SE bank** is `sound/battle/mon/<SEPack>.scd`. All 28 monster and demihuman banks in the file are present in the index.
  - **Death** is the C053 sound id in the resident death clip (`cbbm_ded`, or `cbbm_ft_ded_3` marked "(ft)").
  - **Skills** is the number of model-family skill timelines and the C063 SCDs found in the index.

| Monster (TC) | Name/Base | Lv | Count | Area | Aggro | Respawn | Model | SE bank | Death | Skills (families / SCD in index) |
|---|---|---|---|---|---|---|---|---|---|---|
| 花甲蟲 | 49/49 | 1–4 | 31 | 金錘台地 | passive | 15 | scene exists (m0013 v2) | 3035 | 27 | 3 / 2 of 2 |
| 星點栗鼠 | 262/351 | 1–2 | 26 | 金錘台地 | passive | 15 | scene exists (m0002b0002 v2) | 3036 | 27 | 5 / 5 of 5 |
| 擬仙人掌怪 | 287/175 | 3–4 | 28 | 金錘台地 | passive | 15 | needs conversion | 3008 | none | 7 / 16 of 16 |
| 土元精 | 113/131 | 5–9 | 29 | 金錘台地 | passive | 30 | needs conversion | 3113 | 27 (ft) | 5 / 2 of 2 |
| 錘喙魔鳥 | 282/431 | 5–7 | 22 | 金錘台地 | passive | 30 | needs conversion | 3102 | 27 | 8 / 8 of 8 |
| 嗜食盲頭蟹 | 284/42 | 5 | 9 | 金錘台地 | hearing 10 m | 60 | needs conversion | 3040 | 27 | 5 / 4 of 4 |
| 鏽蝕礦爬蟲 | 276/187 | 6–8 | 36 | 金錘台地 | passive | 30 | needs conversion | 3019 | 27 | 4 / 4 of 4 |
| 築巢禿鷲 | 299/12 | 6 | 8 | 金錘台地 | passive | 30 | needs conversion | 3050 | 27 (ft) | 7 / 7 of 7 |
| 哥布林劫匪 | 283/769 | 8 | 8 | 金錘台地 | passive | 30 | needs conversion (demihuman d1004) | 3072 | none | 14 / 22 of 22 |
| 沙蟾蜍 | 265/313 | 9 | 14 | 金錘台地 | passive | 30 | needs conversion | 3028 | 27 | 14 / 20 of 20 |
| 巨龜 | 244/1445 | 12–17 | 5 | 金錘台地 | passive | 15 | scene exists (m0023 v2) | 3090 | 27 | 10 / 12 of 12 |
| 土狗 | 302/138 | 10 | 9 | 地平 | vision 14 m | 120 | needs conversion | 3013 | 27 | 10 / 13 of 13 |
| 沙漠毒蜥蜴 | 305/172 | 10 | 11 | 地平 | vision 14 m | 120 | needs conversion | 3006 | 27 | 11 / 21 of 21 |
| 光蚊群 | 298/136 | 10–14 | 27 | 地平 15, 足跡谷 12 | passive | 60 | needs conversion | 3056 | 27 (ft) | 3 / 0 of 0 |
| 銅礦爬蟲 | 277/187 | 11 | 8 | 地平 | passive | 60 | needs conversion | 3019 | 27 | 4 / 4 of 4 |
| 炸彈 | 316/17 | 11 | 7 | 地平 | passive | 60 | needs conversion | 3051 | 27 (ft) | 12 / 11 of 11 |
| 歐羅彭 | 308/302 | 12 | 12 | 足跡谷 | passive | 60 | needs conversion | 3039 | 27 | 5 / 6 of 6 |
| 禿鷲 | 13/12 | 13 | 8 | 足跡谷 | vision 14 m | 120 | needs conversion | 3050 | 27 (ft) | 7 / 7 of 7 |
| 薄殼蟹 | 636/382 | 13 | 9 | 足跡谷 | passive | 60 | needs conversion | 3173 | 27 | 5 / 6 of 6 |
| 船菊石 | 635/389 | 14 | 9 | 足跡谷 | passive | 60 | needs conversion | 3181 | 27 | 4 / 4 of 4 |
| 膨脹妖魂 | 309/342 | 20 | 8 | 足跡谷 | passive | 60 | needs conversion | 3054 | 27 (ft) | 2 / 4 of 4 |
| 鉛礦爬蟲 | 278/187 | 21 | 8 | 足跡谷 | passive | 60 | needs conversion | 3019 | 27 | 4 / 4 of 4 |
| 清道盲頭蟹 | 227/42 | 22 | 8 | 足跡谷 | hearing 10 m | 120 | needs conversion | 3040 | 27 | 5 / 4 of 4 |
| 笑蟾蜍 | 217/26 | 23 | 8 | 足跡谷 | vision 14 m | 120 | needs conversion | 3028 | 27 | 14 / 20 of 20 |
| 月滴運石巨人 | 310/109 | 24 | 2 | 足跡谷 | vision 14 m | 120 | needs conversion (demihuman d1009) | 3096 | none | 19 / 26 of 26 |
| 月滴暴衝巨人 | 312/111 | 24 | 2 | 足跡谷 | vision 14 m | 120 | needs conversion (demihuman d1009) | 3096 | none | 19 / 26 of 26 |
| 月滴打樁巨人 | 314/110 | 24 | 3 | 足跡谷 | vision 14 m | 120 | needs conversion (demihuman d1009) | 3096 | none | 19 / 26 of 26 |
| 第四大隊劍鬥士 | 1815/55 | 48 | 4 | 西風岬 | vision | 120 | human pipeline | n/a | n/a | n/a |
| 第四大隊繩鬥士 | 1816/61 | 48 | 4 | 西風岬 | vision | 120 | human pipeline | n/a | n/a | n/a |
| 第四大隊騎士 | 1817/62 | 48 | 7 | 西風岬 6, 足跡谷 1 | vision | 120 | human pipeline | n/a | n/a | n/a |
| 第四大隊拳鬥士 | 1818/63 | 48 | 4 | 西風岬 | vision | 120 | human pipeline | n/a | n/a | n/a |
| 第四大隊旗手 | 1819/64 | 48 | 4 | 西風岬 | vision | 120 | human pipeline | n/a | n/a | n/a |
| 第四大隊魔導先鋒 | 1820/201 | 49 | 6 | 西風岬 | vision 14 m | 120 | needs conversion (m0056) | 3082 | 27 | 13 / 19 of 19 |

Vision and hearing ranges are the reference's `SenseRange[0]`. 1815 is the only group whose secondary range is 0.

**Groups kept separately:**
- **FATE:** 15 groups, 17 points, all `nonpop=1`.
- **Quest:** 24 groups, 43 points, including the BLM job quest's 惡精靈 ×2 at Lv40 (`QST_JobBlm400`).
- **City-gate guards:** 6 groups, 8 points.
- **Striking dummies:** 木人 ×5.

None of these may be spawned as ambient. They exist so quest and FATE work can reuse the same verified rows.

`tools/job_audit/check_enemy_names.py` now also reads every `territories/*/spawns/spawns.json`. After this build it reports 171 names checked with 0 issues. Monster-type groups also pass the ModelChara/model-path/variant check under route `field-spawn.140`.

## Model worklist (`evidence/territories/w1f1/spawns-models.json`)

**Status counts:**
- **Ambient groups.** They use 22 ModelChara/variant pairs:
  - 3 already have an animated native scene: m0013 v2, m0002b0002 v2 and m0023 v2, all in the job-trials cache.
  - 18 monster/demihuman pairs need conversion.
  - 1 human pair (the Garlean soldiers) needs the human/customize pipeline.
- **Whole file, including FATE and quest groups.** 32 entries: 3 exist, 25 need conversion and 4 need the human pipeline (ModelChara 0, 480, 488, 2449).
- **Variant-only rebuild.** m0080 v1 (膨脹妖魂) differs only in material variant from the cached v2 build.

**Per-entry content.** Each entry lists the `.mdl`, `.imc`, `.sklb` and resident `monster.pap` paths with index hits, the groups using it, and existing scenes.

**Notes:**
- **Shared skeletons.** Bodies b0002 (m0021, m0034, m0082, m0153) have no body-specific skeleton in the index. Their b0001 skeleton is present and is listed with a note. This is the same convention as the existing m0002b0002 build.
- **Demihuman equipment.** Demihuman equipment is split per slot. Only `_top.mdl` was probed. The goblin and giant builds need the demihuman slot assembly.
- **Skill PAPs.** Every skill family's `…/bt_common/<timeline key>.pap` was checked: 250/250 are in the index.
- **Material set unconfirmed.** `variant` is the ModelChara/IMC variant. The IMC file was located but not read, so the material set is not confirmed here.
- **No conversion was run in this task.**

## Sounds (`evidence/territories/w1f1/spawns-sounds.json`)

### What plays when a monster attacks

- **Auto-attack.** Action 7 has AnimationEnd −1. The monster timelines are `battle/auto_attack{1,2,3}_mon_{a,b}` and `auto_attack_shot{1,2,3}_mon` (ActionTimeline 121–129). They play the attacker's own `cbbm_atk*`/`cbbm_sht*` clip and C053 events with bind 31:

  | Timeline | C053 events |
  |---|---|
  | `_mon_a` | sound 28 at frame 5, sound 17 at frame 8 |
  | `_mon_b` | sound 28 at frame 5, sound 17 at frame 16 |
  | `shot*_mon` | sound 17 at frame 12 only |

  Ids 17 and 28 fall inside every bank's sound-entry table.
- **Skills.**
  - **Candidates.** The skill candidates are the Action rows whose AnimationEnd key starts with `mon_sp/m<model>/` (`mon_sp/d<model>/` for demihumans).
  - **Decoding.** For each candidate the end TMB is decoded, including nested C002 timelines. The dedicated `*_hit` TMB is decoded when one exists.
  - **Event types.** C063 events give an SCD path plus sound index. C012 AVFX files are scanned for emitter sound strings. C053 ids use the SE bank.
  - **Index check.** The C042/C053 layouts match VFXEditor at the pinned commit 4901210 (re-fetched 2026-12-04). All 212 C063 references and 171 AVFX emitter sound strings found for the ambient monsters exist in the index.
- **Death.** The resident PAP embeds one TMB per clip. For 18 of the 21 ambient monster/demihuman ModelChara, the death clip carries C053 sound id 27 (bind 31). The clip is `cbbm_ded`, or `cbbm_ft_ded_3` for floating and flying types, marked "(ft)" in the table.
- **Death sound unresolved.** 擬仙人掌怪 (m0036), the goblin (d1004) and the giants (d1009) have no sound event in any resident clip. The demihuman `demihuman.pap` files exist but carry no C053/C063.
- **Idle cries.** The vulture PAP (m0007) also has idle/move/attack C053 sound id 13.

**SE bank status:**
- **Rule (inferred).** The SE bank rule is ModelChara SEPack → `sound/battle/mon/<SEPack>.scd`. EXDSchema names column 4 `SEPack`, and the TC ModelChara has the same 23 columns.
- **Proven locally:**
  - The bank file exists in the index for every monster and demihuman.
  - The C053 ids fall inside each bank's sound-entry table.
  - The SCD header parse agrees with AudioBridge on 7 existing reports.
- **Not proven:**
  - That the client resolves C053 against this bank.
  - Which slot means what.
  - How the `_mon_a`, `_mon_b` or shot auto-attack variant is chosen.

### What plays when a monster is hit by the player

- **No sound in the shared hit timeline.** `normal_hit/normal_hit.tmb` is the hit timeline of most actions, including Action 7 and Blizzard/Thunder. It contains only C006 (fly text) and plays no sound.
- **The impact sound belongs to the attacker's action.** It is a C063 at the impact frame in the end TMB, or a C063 in a dedicated hit TMB:

  | Action | Where the impact sound is |
  |---|---|
  | Fire 141 | End TMB: `SE_VFX_Magic_Fire_Lv1t.scd` at frame 26. Hit TMB `fire_hit.tmb`: `SE_VFX_Magic_Fire_Lv1c2.scd` at frame 0. |
  | Thunder 144 | End TMB: `SE_VFX_Magic_Thunder_Lv1_t.scd` at frame 27 |
  | Fast Blade 9 | End TMB: `SE_VFX_Wep_FastBlade_t.scd` at frame 9 |

  The client should therefore play the attacker's resolved action sounds at the target. The struck monster adds nothing per type.
- **No damage cry found.** The struck monster's own reaction clip (`cbba_add_dmg_f` in the resident PAP) has no sound event. No local file links a damage cry to the SE bank. A damage voice would be client code and is unresolved.
- **Player auto-attack.** `battle/auto_attack1.tmb` carries C053 bind 31, sound 17 for the attacker. The bank a player character resolves it against is not established. Player swing/impact sound therefore stays unresolved.
- **Other places checked, with no hit or monster sound found:**
  - **SE sheet**, 409 rows: event 351, voice 38, zingle 11, battle/etc 7, vfx 1. It has no `sound/battle/mon` bank and no hit SE.
  - **SEBattle sheet**, 1 row: `SE_Bt_Etc_underwater_launch`.
  - **All 399 WeaponTimeline TMBs:** only C010/C107 events, no C042, C053 or C063.

### Unresolved sound items

- Which skills each BNpc uses. The candidates are model-family only; the actual set is server data.
- The meaning of C053 bind 31 and of C042 footstep sound 0. Footsteps use binds 34–37 with sound id 0, presumably material-dependent.
- Death sounds for 擬仙人掌怪, the goblin and the giants.
- Player auto-attack impact and the struck-monster damage voice.
- Spatial mix and volume.

## Integration contract for server and client

- **Spawning.**
  - Spawn only `category == "ambient"` groups, at `points[].position`/`rotation` and level.
  - Respawn after the raw `popInterval` (assumed seconds: 15/30/60/120).
  - Wander inside `wanderingRange` (6 m for every w1f1 entry) using the shared movement rule and collision pack.
- **Aggro.**
  - `activeType 1` is passive: it never initiates.
  - Otherwise use `Sense[0]` with `SenseRange[0]`: vision 14 m in a 75° cone, or hearing 10 m all around.
  - Reduce the range by level difference and disable it at a 10-level gap.
  - All of this is Sapphire's interpretation and must be labelled reference-derived in encounter metadata.
- **Linking.** Link data is all zero in this file. Use the project's yellow-link-line rules, not reference data.
- **Activation radius.** Not in any source. Proposed: activate AI for groups within about 60 m of any player, enough to cover the 14 m vision plus pursuit. Load models by area so all 384 points need not be live. This is a design choice.
- **Pursuit and leash.** Every entry carries `territoryRange 40` in SenseInfo. Sapphire's use of it is not traced, so the value is recorded only.
- **Bindings.** Identity, model path and variant come from `identitySource`. Names come from `bnpcName.tcName`. Rerun `check_enemy_names.py` after any change.

## Open questions

- **Licensing.** `spawns.json` embeds coordinates and parameters taken from an AGPL-3.0 project. Whether redistributing them (rather than regenerating them locally) is acceptable is an open licensing question. The data stays local under `state/` and `work/`.
- **Drift.** Possible 3.3 → 7.3 drift in ambient levels or counts. Compare against a current-version source such as the supplied 灰機 Wiki monster pages for a few species.
- **Missing layers.** NM, boss and RARE_POP spawns need another source.
- **Reachability.** Spawn points are not yet checked against the derived walk graph. Only floor and standability are checked.

## Repeating for another territory

```
python tools/territory/build_spawns.py <TerritoryType id>      # downloads <bg>.json + LICENSE once; --no-download to stay offline
python tools/job_audit/check_enemy_names.py
```

**Prerequisites and behaviour:**
- **Scene layers.** The scene layers must exist (`tools/territory/build_scene.py`).
- **Collision.** The floor check runs only when `collision/collision.rcol` exists. Otherwise it is marked pending.
- **Missing reference.** If the reference has no file for the bg name, the tool stops and names the gap. Sapphire lists 192 entries under `data/bnpcs` at this commit, covering ARR fields, dungeons, trials and raids.

**Review the evidence file's:**
- `layerJoin` (all layers must match);
- `levelType9Join` (distance and base agreement);
- `localLayersWithoutReference`;
- hunting-log agreement;
- floor failures.

Then add the territory's row to this page.

## Monster models (conversion run 2026-12-04)

Owner: `state/conversion-cache/territory-monsters/w1f1/` (`convert.py`, `demihuman.py`, `decode_banks.py`, `capture_monsters.gd`, per-model `log.json`). Nothing here is wired into the client or server. Every item is an engineering check or a standalone Godot still frame; no monster has been seen in the game, and no presentation is complete.

### How the existing animated enemy scenes are produced

- **Job-trial / field-hunt scenes.** `tools/engine_route/prepare_job_trials.py:enemy()` (also used by `prepare_field_hunts.py actor`) runs AssetBridge for the model (`--material-variant`), reads `skl_<m>b0001.sklb` and `…/bt_common/resident/monster.pap`, exports one FBX per clip through XAT (`tools/asset_formats/export_native_clip.export`) and builds the scene with `export_enemy_animation.BUILDER` (headless Godot, bone-motion check per clip). Clip names are the native PAP take names: `cbbm_id0` idle, `cbbm_atk1` attack, `cbbm_ded` (or `cbbm_ft_ded_1` for flying types) death, `cbbm_02f_lp0` move, `cbnm_01f_lp0` walk.
- **Totorak scenes.** `export_enemy_animation.py` plus `refresh_enemy_materials.py` (material-v2). The `model-lookup.json` entries of the four Totorak scenes already point at material-v2 and `tools/engine_route/evidence/material-fidelity/enemies/promotion.json` exists, so that correction was completed for those four.
- **Material state.** The current AssetBridge (`tools/engine_route/AssetBridge/bin/Release/net10.0/AssetBridge.dll`, SHA-256 in every `log.json`) bakes characterlegacy colorset, normal, ORM and emissive maps for monster materials. Re-converting m0013 v2 with it reproduced the cached job-trials `model.gltf`, `model.bin`, `skin-data.json`, albedo and normal files byte for byte. All 16 new monsters therefore have `material-000-*` maps. The runtime still uses a baked approximation, not the characterlegacy shader. No shader work was attempted.
- **Tool bug, not fixed.** `export_enemy_animation.py` and `prepare_town_npcs.py` resolve XAT to `<project>/work/asset_formats/XAT/XATHavokInterop.exe`, which does not exist in this checkout. The binary was found at `C:/Users/a7530081/Documents/Codex/2026-12-03/d-download-final-fantasy-xiv-tc/work/asset_formats/XAT/`. `convert.py` uses that absolute path. The project tools would fail until the path is restored.
- **Client lookup.** `EncounterView.gd` merges `state/conversion-cache/enemies/model-lookup.json` and `state/conversion-cache/<folder>/enemies.json` for the folders `job-trials`, `story-battles`, `field-hunts`, `totorak-gimmicks` and `sastasha`. The key is `nativeModelPath` plus `@v%04d` when `nativeMaterialVariant != 1`. The binding is read from `animations` (`idle`, `death`, `defaultRelease`, `move`, `walk`, `attacks`). The new index `state/conversion-cache/territory-monsters/w1f1/enemies.json` (16 keys) uses this schema, but the folder `territory-monsters/w1f1` is **not** in the client's folder list. A later wiring step has to add it (or merge the file). The client does not read a `hit` binding; this run records `animations.hit = cbba_add_dmg_f` and `deathChain` for later use.

### Results

Variant is ModelChara column 7. For all 16 models the IMC entry for that variant gives the material id that AssetBridge resolved (`log.json` → `imcEntry`, `imc-check.json`). The IMC attribute masks are applied through the builder's `attribute_mask`/`atr_bv_` option: m0030 mask 1021, m0036 1020 and m0056 1022 hide the `atr_bv_*` parts the mask clears. The `atr_lod` part of m0030 is hidden by this run's choice. All 16 scenes load headless. Every listed clip changes bones at 45 % of its length. Exceptions: the one-frame hold `cbbm_ft_ded_2lp` of m0026 and m0153 (zero change expected), and m0153 `cbbm_02f_lp0` (one root track) and `cbbm_ft_ded_1` (two bones). Conversion took 1.2–2.5 s per model with 4 workers.

| TC name(s) | ModelChara / model / variant | Scene clips (all native names) | Missing | Bank | Stills (`evidence/territories/w1f1/monsters/<label>-<state>.png`) |
|---|---|---|---|---|---|
| 築巢禿鷲, 禿鷲 | 39 / m0007b0001 / 1 | idle, atk1, move, hit, death `cbbm_ft_ded_1` + chain `_2lp`, `_3` | walk | 3050 | m0007b0001-v0001 |
| 光蚊群 | 58 / m0014b0001 / 1 | same set as m0007 | walk | 3056 | m0014b0001-v0001 |
| 嗜食盲頭蟹, 清道盲頭蟹 | 75 / m0019b0001 / 1 | idle, atk1, move, hit, death `cbbm_ded` | walk | 3040 | m0019b0001-v0001 |
| 炸彈 | 100 / m0026b0001 / 1 | flying set (death chain) | walk | 3051 | m0026b0001-v0001 |
| 沙蟾蜍, 笑蟾蜍 | 126 / m0030b0001 / 1 | idle, atk1, move, walk, hit, death | none | 3028 | m0030b0001-v0001 |
| 沙漠毒蜥蜴 | 136 / m0034b0002 / 1 | full set, walk included | none | 3006 | m0034b0002-v0001 |
| 擬仙人掌怪 | 141 / m0036b0001 / 1 | full set | none | 3008 | m0036b0001-v0001 |
| 錘喙魔鳥 | 156 / m0040b0001 / 3 | full set | none | 3102 | m0040b0001-v0003 |
| 土狗 | 160 / m0041b0001 / 2 | full set | none | 3013 | m0041b0001-v0002 |
| 鏽蝕, 銅礦, 鉛礦爬蟲 | 176 / m0045b0001 / 1 | full set | none | 3019 | m0045b0001-v0001 |
| 第四大隊魔導先鋒 | 214 / m0056b0001 / 2 | full set | none | 3082 | m0056b0001-v0002 |
| 膨脹妖魂 | 264 / m0080b0001 / 1 | full set, flying death chain | none | 3054 | m0080b0001-v0001 |
| 歐羅彭 | 270 / m0082b0002 / 1 | idle, atk1, move, hit, death | walk | 3039 | m0082b0002-v0001 |
| 薄殼蟹 | 355 / m0133b0001 / 1 | full set | none | 3173 | m0133b0001-v0001 |
| 船菊石 | 364 / m0142b0001 / 1 | idle, atk1, move, hit, death | walk | 3181 | m0142b0001-v0001 |
| 土元精 | 386 / m0153b0002 / 1 | flying set (death chain) | walk | 3113 | m0153b0002-v0001 |

- **Stills.** Each model has idle (t = 0), attack (45 % of `cbbm_atk1`), hit (30 % of `cbba_add_dmg_f`) and death (95 % of the death clip) PNGs, 960×720. The capture list is `capture-results.json`. The camera is framed on the posed skeleton and the lighting is a simple default. m0014 is a swarm of many small bodies, so its attack and hit frames are sparse.
- **Walk.** No `cbnm_01f_lp0` exists in the resident PAP of the models marked "walk", so only `move` is bound.
- **Hit clip.** `cbba_add_dmg_f` is named like an additive layer. Its exported frame-0 pose stays near the rest pose, as the idle clip does (checked on m0007, m0030 and m0036 only), so it is played as a full pose. Whether the client should treat it as additive is unverified.
- **m0080 variant 1.** This is a separate scene with the `v0001` material set, written beside the cached v2 (`job-trials/enemies/m0080b0001-v0002`), which was not touched. It serves BNpcName 309 / BNpcBase 342 (膨脹妖魂, Lv 20) in the spawn table.
- **FBX hashes.** The XAT FBX of `cbbm_atk1` for m0013 re-exported here differs from the cached file by 192 bytes (text paths in the container). Model and material outputs were identical, as stated above. Clip identity was not compared curve by curve.

### Demihumans (partial)

TC `BNpcBase.Column5` → `NpcEquip` gives the slot models (Head col 2, Body col 3, Hands col 4, Legs col 5, Feet col 6; set id in the low 16 bits, variant in the high 16 bits). The existing Sastasha build (d1007) assembles only `_top`. `demihuman.py` assembles per slot with the same AssetBridge and `NativeActor/build_actor.gd`, with the slot IMC resolving each material id.

| TC name(s) | BNpcBase / NpcEquip | Parts built | Scene clips | Bank | Stills |
|---|---|---|---|---|---|
| 哥布林劫匪 | 769 / 632 | d1004 e0001 met v1, top v1 | `idle` (`cbnm_id0`), `move` (`cbnm_01f_lp0`) | 3072 | d1004-goblin-npcequip632 (idle, move) |
| 月滴運石巨人, 月滴打樁巨人 | 109, 110 / 357, 356 | d1009 e0005 met v1, e0001 top v5, e0005 glv v1, dwn v1 | `idle`, `move` | 3096 | d1009-giant-npcequip356-357 |
| 月滴暴衝巨人 | 111 / 358 | e0005 met v2, e0001 top v6, e0005 glv v2, dwn v2 | `idle`, `move` | 3096 | d1009-giant-npcequip358 |

- **Missing, with reasons.**
  - **Attack, hit and death clips.** `demihuman.pap` holds only `cbnm_01f_lp0` and the skill takes. `idle.pap` holds only `cbnm_id0`. No resident PAP of d1004, d1009 or d1007 carries `cbbm_atk1`, `cbba_add_dmg_f` or a death take. The source of these clips was not found.
  - **Weapons.** NpcEquip col 0 (goblin 0x1002800c9, giants 0x100011f53/48/54) is not attached. The weapon type → attachment mount rule for these models is unverified (Sastasha d1007 used a mount from `d1007.atch`).
  - **Giant identity.** The ModelChara index key `…d1009e0001_top.mdl@v0005` cannot tell the three giants apart: BNpcBase 111 uses body variant 6 and variant 2 for the other slots, so it is a separate scene that has no key. `enemies.json` deliberately excludes the demihumans because they would lack `death` and `defaultRelease`. `enemies-partial-demihuman.json` lists the goblin and the 109/110 giant.
- **Checks.** Both clips change bones in the headless load check (`headless-load-check.json`). The still frames show the assembled body (see `d1004-goblin-npcequip632-idle.png` and the giants' stills).

### Garlean soldiers (第四大隊 1815–1819)

ModelChara 0 (human). They need customize and equipment from BNpcBase/NpcEquip with the player-character pipeline. Not converted; recorded as a gap. The 第四大隊魔導先鋒 (m0056) is a monster model and is converted.

### Sound banks (`state/conversion-cache/enemies/audio-banks/`)

`audio-banks.json` is the manifest (per bank: sound entry index → type, loop, volume → tracks → audio section → output WAV, duration, SHA-256, source section SHA-256). Banks are the `sound/battle/mon/<SEPack>.scd` of the 18 converted pairs plus the three already-built models (3035, 3036, 3090): 21 banks, 435 audio sections decoded, 38 MB. All are MS-ADPCM and were decoded to PCM16 WAV by the installed Windows ACM codec (the same `decode_acm` as `decode_enemy_audio.py`). The sound-entry → track → audio-section table comes from Lumina `ScdFile.GetSound`. The 924 `Empty` sections are placeholders and have no output. The bank for 13/17/27/28 is the inferred SEPack rule; whether the client uses it is still unproven.

| Entry | Finding across the 21 banks |
|---|---|
| 27 (death) | `GroupRandom` with 2–3 tracks, 0.35–2.2 s, in 19 banks. **Empty** in 3056 (光蚊群) and 3113 (土元精), so those two have no audible death sound from this id. |
| 28 (auto-attack, first event) | `GroupRandom` with 2–4 tracks in the same 19 banks. Empty in 3056 and 3113. |
| 17 (auto-attack, second event) | **Empty in all 21 banks.** |
| 13 (idle cry) | Only 3035 (花甲蟲, 4.67 s), 3051 (炸彈, 4.19 s) and 3056 (光蚊群, 17.14 s) hold a track. In bank 3050 (vulture, which the m0007 PAP calls with id 13) it is Empty. |

Ids 13/17/27/28 are exposed as `keyEntries` in each bank record. Entries 0–11 are the ordinary entries and are not interpreted here.

### Not verified

- No client or server run; the scene paths are absolute and the folder is not in the client lookup.
- Hit clip semantics (additive or not), whether `atr_lod` should be hidden, and the effect of dropping hidden `atr_bv_` parts on the look were not compared with the original game.
- The animation-to-skill mapping of skill PAPs (`mon_sp`) was not exported in this run: only resident clips are in the scenes.
- Scale (BNpcBase column 0) is applied by the client at spawn, not baked into the scenes.

## Central Shroud (148) and Middle La Noscea (134), built 2026-12-05

Same source and commit as Western Thanalan (`work/spawn_refs/sapphire-620aed1/`, files `f1f1.json` 1,158,449 bytes and `s1f1.json` 690,498 bytes were fetched by the tool's own single-file download; nothing else was downloaded). Engineering checks of data only: nothing was spawned or rendered. Evidence: `evidence/territories/f1f1/spawns*.json`, `evidence/territories/s1f1/spawns*.json`.

| | f1f1 (148) | s1f1 (134) |
|---|---|---|
| Groups by category | ambient 36, FATE 29, quest 19, guard 4, dummy 1 | ambient 18, FATE 26, quest 8, guard 1, dummy 1 |
| Points | ambient 631, FATE 33, quest 43, guard 9, dummy 9 | ambient 369, FATE 31, quest 26, guard 1, dummy 5 |
| Points with a standable floor (0.5 m rule) | 718/725; 7 fail (1 ambient 0.60 m, 3 quest, 3 dummy 0.56-0.66 m) | 431/432; 1 fail (training dummy 0.78 m) |
| Points in a MapRange area / spot | 725 / 216 | 432 / 55 |
| Reachable over the derived walk graph (spawn points as test points, final rule) | ambient 630/631; the unreached point belongs to 沙蚤 (BNpcName 43, 1 of 54 points). The flood hit the 3,000,000-node cap, so this is a lower bound | ambient 369/369, flood complete (1,957,866 nodes) |
| Hunting log (MonsterNoteTarget) | 38 rows, 31 distinct monsters, 26 found in the reference, 31 rows agree on the area, 7 do not | 14 rows, 14 monsters, 13 found, 13 same area |
| Hunting-log disagreements | 死亡凝視 (the log area 酸模避風港 is not among its reference areas); 主宰者 加爾梵斯, 哈利卡納蘇斯, 阿芒迪娜女士 are in other maps (Tam-Tara etc.); 瑪塔丐丐 and 伐木巨人 have no reference spawn | 伐木巨人 has no reference spawn |
| Local layers vs reference layers | 35 of 45 reference layers have a local twin (the 10 without are QST/FATE_CNY layers). 20 local layers have no reference entry, among them `LVD_NM_01`, `RARE_POP`, `RARE_POP245` | 30 of 31; 14 local layers without reference including `LVD_NM_01`, `RARE_POP`, `RARE_POP24` |
| Level type 9 joins | 51 of 61 BNpc rows joined, same base 51; max 7.64 m (`QST_SubFst073`) | 26 of 29 joined, same base 26; max 3.70 m (`QST_SubSea054_001`) |
| Model status | 4 scenes exist, 39 need conversion, 3 human | 2 exist, 23 need conversion, 5 human |

- **Names.** `tools/job_audit/check_enemy_names.py` reports 314 names checked, 4 issues, all in FATE-category groups: BNpcName 0 and 1 (`f1f1.fate.0.439.FATE_001`, `f1f1.fate.1.781.FATE_027`) and BNpcName 2908 (`FATE_CNY_2015_01`, in both territories). The TC sheet has no displayed name for these rows, so there is no name to copy. They are not ambient and must not spawn until a verified name or a different binding exists.
- **Unlinked / missing.** NM, rare-pop and boss layers are empty in the reference as in Western Thanalan. The FATE layers without reference data are listed in `checks.localLayersWithoutReference` of each evidence file.
- **Not done:** model conversion, spawning, the activity radius and respawn timing in the client, and drift checks against a 7.3 source.

## Batch 2026-12-05 (second)

| Territory | groups | points | floor pass | hunting log (found / location agrees / rows) |
|---|---|---|---|---|
| 145 w1f3 | 112 | 504 | 500/504 | 20 / 20 / 29 |
| 135 s1f2 | 76 | 480 | 473/480 | 12 / 12 / 13 |
| 153 f1f3 | 105 | 518 | 518/518 | 37 / 37 / 41 |
| 154 f1f4 | 80 | 533 | 528/533 | 27 / 27 / 28 |
| 137 s1f3 | 77 | 321 | 321/321 | 41 / 41 / 44 |

- `check_enemy_names.py`: 1,059 names checked, 14 issues, all FATE or quest groups whose BNpcName is 0, 1 or 2908 (no displayed name in the TC sheet), for example `f1f4.quest.0.3121.QST_ClsCnj511_001`. They must not spawn until a verified name exists.
- Not done: model conversion, client spawning, activity radius, respawn timing.

## Monster models, batch 2 (2026-12-05)

Converter: `state/conversion-cache/territory-monsters/convert_territory.py <bg>` (reuses `w1f1/convert.py`, shared append-only index `territory-monsters/index.json`, outputs `<bg>/<label>/`, `<bg>/enemies.json`, `<bg>/report.json`, `clip-coverage-all.json`). Demihumans are assembled per NpcEquip row; combat clips come from the `bt_swd_sld` resident PAPs (idle.pap: `cbbm_id0`, `cbba_add_dmg_f`; demihuman.pap: `cbbm_02f_lp0`, `cbbm_ded`; attack.pap: `cbbm_atk1`; bt_common demihuman.pap: `cbnm_01f_lp0`). The weapon-class choice (sword and shield) is an assumption, not read from a record. Stills come from `capture_monsters.gd` (headless-free Godot render, idle / mid-attack / hit / death, plus move for demihumans) under `evidence/territories/<bg>/monsters/`. Engineering checks only: loaded in Godot with per-clip bone motion; nobody has played any of it.

### Central Thanalan (141) `w1f2`

23 distinct models (model path + variant, demihumans per NpcEquip): built in this territory 15, reused from another territory 3, reused existing scene 2, failed 2. Stills: 62 PNG in `evidence/territories/w1f2/monsters/`. Disk in `territory-monsters/w1f2`: 319 MB.

| TC name | ModelChara / key | result | clips idle/atk/move/walk/hit/death | hit hdr byte | SE bank | attack sound (28 / 17) |
|---|---|---|---|---|---|---|
| 飛蠅雲 | m0014b0001.mdl@v0002 (mc 59) | built here | Y/Y/Y/-/Y/Y | 78 | 3056 | Empty / Empty |
| 毒蟾蜍 | m0030b0001.mdl (mc 126) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3028 | GroupRandom / Empty |
| 巨龜 | m0023b0001.mdl@v0002 (mc 95) | reused existing scene (clips per its own log) | n/a | - | 3090 | GroupRandom / Empty |
| 蜥蜴人刺殺者 / 蜥蜴人強擊手 (NpcEquip 602) | d1001e0001_top.mdl (mc 3) | reused | Y/Y/Y/Y/Y/Y | 78 | 3070 | GroupRandom / Empty |
| 蜥蜴人刺殺者 / 蜥蜴人強擊手 (NpcEquip 603) | d1001e0001_top.mdl (mc 3) | reused | Y/Y/Y/Y/Y/Y | 78 | 3070 | GroupRandom / Empty |
| 星點栗鼠 | m0002b0002.mdl@v0002 (mc 26) | reused existing scene (clips per its own log) | n/a | - | 3036 | GroupRandom / Empty |
| 盧恩族護甲手 / 酒豪 谷谷盧恩 / 半熟甲 巴巴盧恩 (NpcEquip 360) | d1012e0001_top.mdl (mc 14) | failed | n/a | - | 3074 | GroupRandom / Empty |
| 烈陽蝙蝠 | m0025b0001.mdl (mc 98) | built here | Y/Y/Y/-/Y/Y | 78 | 3053 | GroupRandom / Empty |
| 錘喙魔鳥 | m0040b0001.mdl@v0003 (mc 156) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3102 | GroupRandom / Empty |
| 洋紅擬仙人掌怪 | m0036b0001.mdl (mc 141) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3008 | GroupRandom / Empty |
| 水蜥 | m0039b0002.mdl (mc 152) | built here | Y/Y/Y/Y/Y/Y | 78 | 3046 | GroupRandom / Empty |
| 靈蟻兵蟻 / 靈蟻警衛 / 蟻巢指揮官 | m0051b0001.mdl@v0002 (mc 193) | built here | Y/Y/Y/Y/Y/Y | 78 | 3027 | GroupRandom / Empty |
| 靈蟻工蟻 | m0051b0001.mdl (mc 192) | built here | Y/Y/Y/Y/Y/Y | 78 | 3027 | GroupRandom / Empty |
| 歐羅彭 | m0082b0002.mdl (mc 270) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3039 | GroupRandom / Empty |
| 盜墓魔石精 / 啃石魔石精 / 爆發石火精 | m0028b0001.mdl@v0004 (mc 110) | built here | Y/Y/Y/Y/Y/Y | 78 | 3045 | GroupRandom / Empty |
| 盜墓魔石精 | m0028b0001.mdl@v0003 (mc 109) | built here | Y/Y/Y/Y/Y/Y | 78 | 3045 | GroupRandom / Empty |
| 猛烈鼩鼱 / 利剪鼩鼱 / 野生鼩鼱 / 鼴鼠母親 | m0085b0001.mdl (mc 282) | built here | Y/Y/Y/Y/Y/Y | 78 | 3042 | GroupRandom / Empty |
| 銀礦爬蟲 | m0045b0001.mdl (mc 176) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3019 | GroupRandom / Empty |
| 大黃蜂 | m0137b0001.mdl (mc 359) | built here | Y/Y/Y/-/Y/Y | 78 | 3176 | GroupRandom / Empty |
| 伏賈諾 | m0030b0001.mdl@v0002 (mc 127) | built here | Y/Y/Y/Y/Y/Y | 78 | 3028 | GroupRandom / Empty |
| 轟擊王 | m0026b0001.mdl@v0004 (mc 103) | built here | Y/Y/Y/-/Y/Y | 78 | 3051 | GroupRandom / Empty |
| 石頭人 | m0178b0001.mdl@v0002 (mc 589) | built here | Y/Y/Y/-/Y/Y | 78 | 3364 | GroupRandom / Empty |
| 雪人 | m0186b0001.mdl (mc 617) | failed | Y/-/-/-/-/- | - | 3380 | Empty / Empty |
| 星芒樹妖 | m0027b0002.mdl (mc 628) | converted | Y/Y/Y/Y/Y/Y | 78 | 3025 | GroupRandom / Empty |

### Eastern Thanalan (145) `w1f3`

32 distinct models (model path + variant, demihumans per NpcEquip): built in this territory 22, reused from another territory 5, reused existing scene 1, failed 3. Stills: 110 PNG in `evidence/territories/w1f3/monsters/`. Disk in `territory-monsters/w1f3`: 539 MB.

| TC name | ModelChara / key | result | clips idle/atk/move/walk/hit/death | hit hdr byte | SE bank | attack sound (28 / 17) |
|---|---|---|---|---|---|---|
| 蜥蜴人投槍兵 / 蜥蜴人狩獵兵 / 蜥蜴人遊獵兵 / 蜥蜴人攻鬥兵 / 石英爪 納札古・夏 / 蜥蜴人破壞者 / 人口販子 納約克・秋 (NpcEquip 300) | d1001e0001_top.mdl (mc 3) | reused | Y/Y/Y/Y/Y/Y | 78 | 3070 | GroupRandom / Empty |
| 蜥蜴人投槍兵 / 蜥蜴人狩獵兵 / 蜥蜴人遊獵兵 / 蜥蜴人攻鬥兵 / 石英爪 納札古・夏 / 蜥蜴人破壞者 / 人口販子 納約克・秋 (NpcEquip 301) | d1001e0001_top.mdl (mc 3) | reused | Y/Y/Y/Y/Y/Y | 78 | 3070 | GroupRandom / Empty |
| 蜥蜴人投槍兵 / 蜥蜴人狩獵兵 / 蜥蜴人遊獵兵 / 蜥蜴人攻鬥兵 / 石英爪 納札古・夏 / 蜥蜴人破壞者 / 人口販子 納約克・秋 (NpcEquip 302) | d1001e0001_top.mdl (mc 3) | reused | Y/Y/Y/Y/Y/Y | 78 | 3070 | GroupRandom / Empty |
| 蜥蜴人投槍兵 / 蜥蜴人狩獵兵 / 蜥蜴人遊獵兵 / 蜥蜴人攻鬥兵 / 石英爪 納札古・夏 / 蜥蜴人破壞者 / 人口販子 納約克・秋 (NpcEquip 602) | d1001e0001_top.mdl (mc 3) | reused | Y/Y/Y/Y/Y/Y | 78 | 3070 | GroupRandom / Empty |
| 蜥蜴人投槍兵 / 蜥蜴人狩獵兵 / 蜥蜴人遊獵兵 / 蜥蜴人攻鬥兵 / 石英爪 納札古・夏 / 蜥蜴人破壞者 / 人口販子 納約克・秋 (NpcEquip 604) | d1001e0001_top.mdl (mc 3) | reused | Y/Y/Y/Y/Y/Y | 78 | 3070 | GroupRandom / Empty |
| 蜥蜴人投槍兵 / 蜥蜴人狩獵兵 / 蜥蜴人遊獵兵 / 蜥蜴人攻鬥兵 / 石英爪 納札古・夏 / 蜥蜴人破壞者 / 人口販子 納約克・秋 (NpcEquip 304) | d1001e0001_top.mdl (mc 3) | reused | Y/Y/Y/Y/Y/Y | 78 | 3070 | GroupRandom / Empty |
| 蜥蜴人投槍兵 / 蜥蜴人狩獵兵 / 蜥蜴人遊獵兵 / 蜥蜴人攻鬥兵 / 石英爪 納札古・夏 / 蜥蜴人破壞者 / 人口販子 納約克・秋 (NpcEquip 303) | d1001e0001_top.mdl (mc 3) | reused | Y/Y/Y/Y/Y/Y | 78 | 3070 | GroupRandom / Empty |
| 盧恩族跑獐手 / 守財奴 茲茲盧恩 / 盧恩族黑商販 (NpcEquip 360) | d1012e0001_top.mdl (mc 14) | failed | n/a | - | 3074 | GroupRandom / Empty |
| 盧恩族跑獐手 / 守財奴 茲茲盧恩 / 盧恩族黑商販 (NpcEquip 361) | d1012e0001_top.mdl (mc 14) | failed | n/a | - | 3074 | GroupRandom / Empty |
| 峽谷禿鷲 | m0007b0001.mdl (mc 39) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3050 | GroupRandom / Empty |
| 蜂甲蟲 | m0013b0001.mdl (mc 56) | built here | Y/Y/Y/Y/Y/Y | 78 | 3035 | GroupRandom / Empty |
| 黃蜂雲 | m0014b0001.mdl (mc 58) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3056 | Empty / Empty |
| 飛蠅雲 / 麗蠅群 | m0014b0001.mdl@v0002 (mc 59) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3056 | Empty / Empty |
| 黃蜂雲 | m0014b0001.mdl@v0003 (mc 60) | built here | Y/Y/Y/-/Y/Y | 78 | 3056 | Empty / Empty |
| 破壞小頑童 | m0016b0001.mdl (mc 63) | built here | Y/Y/Y/-/Y/Y | 78 | 3052 | GroupRandom / Empty |
| 螢火蟲 | m0020b0001.mdl (mc 78) | converted | Y/Y/Y/-/Y/Y | 78 | 3048 | GroupRandom / Empty |
| 轟擊王 | m0026b0001.mdl@v0004 (mc 103) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3051 | GroupRandom / Empty |
| 小丑魔蛋精 | m0028b0003.mdl (mc 120) | built here | Y/Y/Y/Y/Y/Y | 78 | 3045 | GroupRandom / Empty |
| 無頭教練 | m0029b0001.mdl (mc 121) | built here | Y/Y/Y/Y/Y/Y | 78 | 3091 | GroupRandom / Empty |
| 太陽仙人掌怪 | m0036b0001.mdl@v0003 (mc 143) | built here | Y/Y/Y/Y/Y/Y | 78 | 3008 | GroupRandom / Empty |
| 毒水蜥 | m0039b0001.mdl (mc 151) | built here | Y/Y/Y/Y/Y/Y | 78 | 3046 | GroupRandom / Empty |
| 斧喙魔鳥 | m0040b0001.mdl@v0004 (mc 157) | built here | Y/Y/Y/Y/Y/Y | 78 | 3102 | GroupRandom / Empty |
| 土狗 / 狂熱土狗 | m0041b0001.mdl@v0002 (mc 160) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3013 | GroupRandom / Empty |
| 石英礦妖蟲 | m0045b0001.mdl@v0002 (mc 177) | built here | Y/Y/Y/Y/Y/Y | 78 | 3019 | GroupRandom / Empty |
| 公洞山羊 / 公巨角山羊 / 悲痛公山羊 | m0047b0001.mdl (mc 183) | built here | Y/Y/Y/Y/Y/Y | 78 | 3021 | GroupRandom / Empty |
| 母洞山羊 / 母巨角山羊 / 悲痛母山羊 | m0047b0001.mdl@v0002 (mc 184) | built here | Y/Y/Y/Y/Y/Y | 78 | 3021 | GroupRandom / Empty |
| 巨角元老 | m0047b0002.mdl (mc 185) | built here | Y/Y/Y/Y/Y/Y | 78 | 3021 | GroupRandom / Empty |
| 深空之魂 | m0080b0001.mdl@v0002 (mc 265) | reused existing scene (clips per its own log) | n/a | - | 3054 | GroupRandom / Empty |
| 毛球 | m0081b0001.mdl (mc 266) | built here | Y/Y/Y/Y/Y/Y | 78 | 3038 | GroupRandom / Empty |
| 金羊毛球 / 遊絲毛球 | m0081b0001.mdl@v0002 (mc 267) | built here | Y/Y/Y/Y/Y/Y | 78 | 3038 | GroupRandom / Empty |
| 土針鼴 / 鐵刺土針鼴 | m0085b0002.mdl (mc 283) | built here | Y/Y/Y/Y/Y/Y | 78 | 3042 | GroupRandom / Empty |
| 黑衣曼德拉草 | m0088b0001.mdl (mc 297) | built here | Y/Y/Y/Y/Y/Y | 78 | 3075 | GroupRandom / Empty |
| 未知的巨獸 | m0120b0002.mdl (mc 341) | built here | Y/Y/Y/Y/Y/Y | - | 3337 | GroupRandom / Empty |
| 鱗齒陸魚 | m0134b0001.mdl (mc 356) | built here | Y/Y/Y/-/Y/Y | 78 | 3174 | GroupRandom / Empty |
| 魔鏡騎士 / 巴杜梟 | m0151b0001.mdl (mc 378) | built here | Y/Y/Y/-/Y/Y | 78 | 3190 | GroupRandom / Empty |
| 土元精 | m0153b0002.mdl (mc 386) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3113 | Empty / Empty |
| 雷光 | m9993b0001.mdl (mc 520) | failed | Y/-/Y/Y/Y/Y | - | 3363 | Empty / Empty |
| 雪人 | m0186b0001.mdl (mc 617) | failed | Y/-/-/-/-/- | - | 3380 | Empty / Empty |
| 星芒樹妖 | m0027b0002.mdl (mc 628) | reused (built in w1f2) | Y/Y/Y/Y/Y/Y | 78 | 3025 | GroupRandom / Empty |

### Central Shroud (148) `f1f1`

43 distinct models (model path + variant, demihumans per NpcEquip): built in this territory 21, reused from another territory 15, reused existing scene 4, failed 2. Stills: 81 PNG in `evidence/territories/f1f1/monsters/`. Disk in `territory-monsters/f1f1`: 462 MB.

| TC name | ModelChara / key | result | clips idle/atk/move/walk/hit/death | hit hdr byte | SE bank | attack sound (28 / 17) |
|---|---|---|---|---|---|---|
| 盧恩族搗亂者 (NpcEquip 360) | d1012e0001_top.mdl (mc 14) | failed | n/a | - | 3074 | GroupRandom / Empty |
| 屍鬼 (NpcEquip 416) | d1015e0001_top.mdl (mc 17) | reused | Y/Y/Y/Y/Y/Y | 78 | 3017 | GroupRandom / Empty |
| 凶蛛蠍 / 矮凶蛛蠍 | m0001b0002.mdl (mc 21) | built here | Y/Y/Y/Y/Y/Y | - | 3012 | GroupRandom / Empty |
| 松鼠 | m0002b0002.mdl (mc 25) | reused existing scene (clips per its own log) | n/a | - | 3036 | GroupRandom / Empty |
| 叢林魔菇 / 寄生魔菇 | m0003b0001.mdl (mc 28) | built here | Y/Y/Y/Y/Y/Y | 78 | 3043 | GroupRandom / Empty |
| 毒蟾魔餌 | m0003b0001.mdl@v0002 (mc 29) | built here | Y/Y/Y/Y/Y/Y | 78 | 3043 | GroupRandom / Empty |
| 小食腐獸 | m0005b0001.mdl@v0002 (mc 35) | reused existing scene (clips per its own log) | n/a | - | 3087 | GroupRandom / Empty |
| 沙蚤 | m0006b0001.mdl (mc 36) | built here | Y/Y/Y/Y/Y/Y | 78 | 3041 | GroupRandom / Empty |
| 禿鷲 / 北方兀鷲 | m0007b0001.mdl (mc 39) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3050 | GroupRandom / Empty |
| 野豬幼獸 | m0008b0001.mdl@v0003 (mc 46) | built here | Y/Y/Y/Y/Y/Y | 78 | 3014 | GroupRandom / Empty |
| 小紅花 / 瑪塔丐丐 | m0009b0001.mdl (mc 48) | built here | Y/Y/Y/Y/Y/Y | 78 | 3024 | GroupRandom / Empty |
| 樹生蛞蝓 / 腐生蛞蝓 / 盧卡寇 | m0010b0001.mdl (mc 50) | built here | Y/Y/Y/-/Y/Y | 78 | 3037 | GroupRandom / Empty |
| 森林兔蝓 | m0010b0001.mdl@v0002 (mc 51) | built here | Y/Y/Y/-/Y/Y | 78 | 3037 | GroupRandom / Empty |
| 花甲蟲 | m0013b0001.mdl@v0002 (mc 57) | reused existing scene (clips per its own log) | n/a | - | 3035 | GroupRandom / Empty |
| 飛蠅群 / 飛蠅雲 | m0014b0001.mdl@v0002 (mc 59) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3056 | Empty / Empty |
| 黃蜂群 | m0014b0001.mdl@v0003 (mc 60) | reused (built in w1f3) | Y/Y/Y/-/Y/Y | 78 | 3056 | Empty / Empty |
| 小頑童 / 阿路修 / 碎鎖小頑童 | m0016b0001.mdl (mc 63) | reused (built in w1f3) | Y/Y/Y/-/Y/Y | 78 | 3052 | GroupRandom / Empty |
| 河堤盲頭蟹 | m0019b0001.mdl (mc 75) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3040 | GroupRandom / Empty |
| 沼澤盲頭蟹 | m0019b0001.mdl@v0002 (mc 76) | built here | Y/Y/Y/-/Y/Y | 78 | 3040 | GroupRandom / Empty |
| 螢火蟲 / 怒視螢光蟲 | m0020b0001.mdl (mc 78) | reused (built in w1f3) | Y/Y/Y/-/Y/Y | 78 | 3048 | GroupRandom / Empty |
| 沼火 | m0020b0001.mdl@v0002 (mc 79) | converted | Y/Y/Y/-/Y/Y | 78 | 3048 | GroupRandom / Empty |
| 隕坑魔像 / 努紐努維 | m0021b0001.mdl (mc 81) | built here | Y/Y/Y/Y/Y/Y | 78 | 3097 | GroupRandom / Empty |
| 首領安樂蜥 / 安樂蜥 / 森疾龍 / 幼年安樂蜥 | m0024b0001.mdl@v0002 (mc 97) | built here | Y/Y/Y/Y/Y/Y | 78 | 3002 | GroupRandom / Empty |
| 轟擊王 | m0026b0001.mdl@v0004 (mc 103) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3051 | GroupRandom / Empty |
| 幼體樹妖 | m0027b0001.mdl (mc 104) | built here | Y/Y/Y/Y/Y/Y | 78 | 3025 | GroupRandom / Empty |
| 魔石精 | m0028b0001.mdl (mc 107) | built here | Y/Y/Y/Y/Y/Y | 78 | 3045 | GroupRandom / Empty |
| 魔石精 | m0028b0001.mdl@v0002 (mc 108) | built here | Y/Y/Y/Y/Y/Y | 78 | 3045 | GroupRandom / Empty |
| 魔石精 | m0028b0001.mdl@v0003 (mc 109) | reused (built in w1f2) | Y/Y/Y/Y/Y/Y | 78 | 3045 | GroupRandom / Empty |
| 魔石精 / 憎恨惡石 / 水晶守護者 | m0028b0001.mdl@v0004 (mc 110) | reused (built in w1f2) | Y/Y/Y/Y/Y/Y | 78 | 3045 | GroupRandom / Empty |
| 鈍蟾蜍 | m0030b0001.mdl (mc 126) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3028 | GroupRandom / Empty |
| 套索花 / 遲鈍魔花喬迪 / 臭套索花 | m0037b0001.mdl (mc 145) | built here | Y/Y/Y/-/Y/Y | 78 | 3009 | GroupRandom / Empty |
| 深黑水蜥 | m0039b0002.mdl (mc 152) | reused (built in w1f2) | Y/Y/Y/Y/Y/Y | 78 | 3046 | GroupRandom / Empty |
| 護巢席茲 | m0040b0001.mdl (mc 154) | built here | Y/Y/Y/Y/Y/Y | 78 | 3102 | GroupRandom / Empty |
| 浮游之眼 | m0043b0001.mdl (mc 167) | built here | Y/Y/Y/Y/Y/Y | 78 | 3015 | GroupRandom / Empty |
| 死亡凝視 / 阿希派特拉 | m0064b0001.mdl (mc 233) | built here | Y/Y/Y/-/Y/Y | 78 | 3093 | GroupRandom / Empty |
| 亡魂 | m0080b0001.mdl@v0002 (mc 265) | reused existing scene (clips per its own log) | n/a | - | 3054 | GroupRandom / Empty |
| 污濁的風元精 | m0153b0001.mdl@v0003 (mc 383) | reused (built in s1f3) | Y/Y/Y/-/Y/Y | 78 | 3110 | Empty / Empty |
| 雷元精 / 雷火花 | m0153b0001.mdl@v0004 (mc 384) | reused (built in s1f4) | Y/Y/Y/-/Y/Y | 78 | 3111 | Empty / Empty |
| 水元精 / 污濁的水元精 / 停滯水元精 / 慍怒元精 | m0153b0001.mdl@v0005 (mc 385) | reused (built in s1f4) | Y/Y/Y/-/Y/Y | 78 | 3112 | Empty / Empty |
| 污濁的土元精 | m0153b0002.mdl (mc 386) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3113 | Empty / Empty |
| 石頭人 | m0178b0001.mdl@v0002 (mc 589) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3364 | GroupRandom / Empty |
| 雪人 | m0186b0001.mdl (mc 617) | failed | Y/-/-/-/-/- | - | 3380 | Empty / Empty |
| 星芒樹妖 | m0027b0002.mdl (mc 628) | reused (built in w1f2) | Y/Y/Y/Y/Y/Y | 78 | 3025 | GroupRandom / Empty |

### Middle La Noscea (134) `s1f1`

25 distinct models (model path + variant, demihumans per NpcEquip): built in this territory 8, reused from another territory 12, reused existing scene 2, failed 3. Stills: 38 PNG in `evidence/territories/s1f1/monsters/`. Disk in `territory-monsters/s1f1`: 313 MB.

| TC name | ModelChara / key | result | clips idle/atk/move/walk/hit/death | hit hdr byte | SE bank | attack sound (28 / 17) |
|---|---|---|---|---|---|---|
| 哥布林劫匪 / 哥布林漁師 (NpcEquip 319) | d1004e0001_top.mdl (mc 6) | reused | Y/Y/Y/Y/Y/Y | 78 | 3072 | GroupRandom / Empty |
| 哥布林劫匪 / 哥布林漁師 (NpcEquip 632) | d1004e0001_top.mdl (mc 6) | reused | Y/Y/Y/Y/Y/Y | 78 | 3072 | GroupRandom / Empty |
| 碼頭溝鼠 | m0002b0001.mdl (mc 24) | reused existing scene (clips per its own log) | n/a | - | 3036 | GroupRandom / Empty |
| 禿鷲 | m0007b0001.mdl (mc 39) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3050 | GroupRandom / Empty |
| 樹生蛞蝓 / 海岸蛞蝓 | m0010b0001.mdl (mc 50) | reused (built in f1f1) | Y/Y/Y/-/Y/Y | 78 | 3037 | GroupRandom / Empty |
| 花甲蟲 | m0013b0001.mdl@v0002 (mc 57) | reused existing scene (clips per its own log) | n/a | - | 3035 | GroupRandom / Empty |
| 蜜蜂雲 | m0014b0001.mdl@v0003 (mc 60) | reused (built in w1f3) | Y/Y/Y/-/Y/Y | 78 | 3056 | Empty / Empty |
| 嗜食盲頭蟹 | m0019b0001.mdl (mc 75) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3040 | GroupRandom / Empty |
| 魔法魔石精 | m0021b0002.mdl (mc 88) | built here | Y/Y/Y/Y/Y/Y | 78 | 3097 | GroupRandom / Empty |
| 平原闊步龍 | m0024b0001.mdl (mc 96) | built here | Y/Y/Y/Y/Y/Y | 78 | 3002 | GroupRandom / Empty |
| 轟擊王 | m0026b0001.mdl@v0004 (mc 103) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3051 | GroupRandom / Empty |
| 跳蜥幼體 | m0032b0001.mdl (mc 130) | built here | Y/Y/Y/-/Y/Y | 78 | 3001 | GroupRandom / Empty |
| 負傷原牛 / 梅努伊斯 | m0035b0001.mdl (mc 138) | built here | Y/Y/Y/-/Y/Y | 78 | 3007 | GroupRandom / Empty |
| 巨型陸蟹 / 剪刀手謝里登 | m0038b0001.mdl (mc 148) | built here | Y/Y/Y/Y/Y/Y | 78 | 3010 | GroupRandom / Empty |
| 狂野黑豺 / 卓伯卡布拉 | m0041b0001.mdl@v0002 (mc 160) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3013 | GroupRandom / Empty |
| 無苔古卜 | m0054b0001.mdl (mc 198) | built here | Y/Y/Y/Y/Y/Y | 78 | 3030 | GroupRandom / Empty |
| 妖魂 | m0080b0001.mdl (mc 264) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3054 | GroupRandom / Empty |
| 迷途羔羊 | m0086b0001.mdl@v0004 (mc 287) | built here | Y/Y/Y/Y/Y/Y | 78 | 3044 | GroupRandom / Empty |
| 小曼德拉草 | m0088b0001.mdl (mc 297) | reused (built in w1f3) | Y/Y/Y/Y/Y/Y | 78 | 3075 | GroupRandom / Empty |
| 陸魚 | m0134b0001.mdl (mc 356) | reused (built in w1f3) | Y/Y/Y/-/Y/Y | 78 | 3174 | GroupRandom / Empty |
| 胡蜂 / 鮮花胡蜂 | m0137b0001.mdl (mc 359) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3176 | GroupRandom / Empty |
| 水元精 | m0153b0001.mdl@v0005 (mc 385) | reused (built in s1f4) | Y/Y/Y/-/Y/Y | 78 | 3112 | Empty / Empty |
| 黑色惡魔 | m0166b0001.mdl (mc 406) | failed | Y/-/Y/Y/Y/- | - | 3361 | Empty / Empty |
| 雷光 | m9993b0001.mdl (mc 520) | failed | Y/-/Y/Y/Y/Y | - | 3363 | Empty / Empty |
| 雪人 | m0186b0001.mdl (mc 617) | failed | Y/-/-/-/-/- | - | 3380 | Empty / Empty |
| 星芒樹妖 | m0027b0002.mdl (mc 628) | reused (built in w1f2) | Y/Y/Y/Y/Y/Y | 78 | 3025 | GroupRandom / Empty |

### East Shroud (152) `f1f2`

38 distinct models (model path + variant, demihumans per NpcEquip): built in this territory 13, reused from another territory 17, reused existing scene 3, failed 5. Stills: 44 PNG in `evidence/territories/f1f2/monsters/`. Disk in `territory-monsters/f1f2`: 487 MB.

| TC name | ModelChara / key | result | clips idle/atk/move/walk/hit/death | hit hdr byte | SE bank | attack sound (28 / 17) |
|---|---|---|---|---|---|---|
| 哥布林獵手 (NpcEquip 632) | d1004e0001_top.mdl (mc 6) | reused | Y/Y/Y/Y/Y/Y | 78 | 3072 | GroupRandom / Empty |
| 嚎叫之妖精 / 嘆息之妖精 / 咆哮之妖精 / 嚎叫之風精靈 / 嘆息之風精靈 / 咆哮之風精靈 / 尖叫之森精 / 清颯之森精 / 呻吟之森精 / 暫留地的風精靈 / 精煉風精靈 / 睡蕾之森精 / 黎明藥 達奇希奧 / 柳葉刀 伏爾奇希亞 / 疾走風 普爾希奧 / 新葉 法納克希奧 / 酩酊大醉的風精靈 / 輕笑之風精靈 / 嘆息紫妖精 / 咆哮紫妖精 / 嚎叫紫妖精 / 痛哭之森精 / 尖笑之森精 / 迪露希奧的小弟 / 迪露希奧的手下 / 可疑的迪露希奧 / 變裝過的風精靈 (NpcEquip 323) | d1005e0001_top.mdl (mc 7) | failed | Y/Y/Y/Y/Y/- | 78 | 3058 | GroupRandom / Empty |
| 嚎叫之妖精 / 嘆息之妖精 / 咆哮之妖精 / 嚎叫之風精靈 / 嘆息之風精靈 / 咆哮之風精靈 / 尖叫之森精 / 清颯之森精 / 呻吟之森精 / 暫留地的風精靈 / 精煉風精靈 / 睡蕾之森精 / 黎明藥 達奇希奧 / 柳葉刀 伏爾奇希亞 / 疾走風 普爾希奧 / 新葉 法納克希奧 / 酩酊大醉的風精靈 / 輕笑之風精靈 / 嘆息紫妖精 / 咆哮紫妖精 / 嚎叫紫妖精 / 痛哭之森精 / 尖笑之森精 / 迪露希奧的小弟 / 迪露希奧的手下 / 可疑的迪露希奧 / 變裝過的風精靈 (NpcEquip 324) | d1005e0001_top.mdl (mc 7) | failed | Y/Y/Y/Y/Y/- | 78 | 3058 | GroupRandom / Empty |
| 嚎叫之妖精 / 嘆息之妖精 / 咆哮之妖精 / 嚎叫之風精靈 / 嘆息之風精靈 / 咆哮之風精靈 / 尖叫之森精 / 清颯之森精 / 呻吟之森精 / 暫留地的風精靈 / 精煉風精靈 / 睡蕾之森精 / 黎明藥 達奇希奧 / 柳葉刀 伏爾奇希亞 / 疾走風 普爾希奧 / 新葉 法納克希奧 / 酩酊大醉的風精靈 / 輕笑之風精靈 / 嘆息紫妖精 / 咆哮紫妖精 / 嚎叫紫妖精 / 痛哭之森精 / 尖笑之森精 / 迪露希奧的小弟 / 迪露希奧的手下 / 可疑的迪露希奧 / 變裝過的風精靈 (NpcEquip 325) | d1005e0001_top.mdl (mc 7) | failed | Y/Y/Y/Y/Y/- | 78 | 3058 | GroupRandom / Empty |
| 嚎叫之妖精 / 嘆息之妖精 / 咆哮之妖精 / 嚎叫之風精靈 / 嘆息之風精靈 / 咆哮之風精靈 / 尖叫之森精 / 清颯之森精 / 呻吟之森精 / 暫留地的風精靈 / 精煉風精靈 / 睡蕾之森精 / 黎明藥 達奇希奧 / 柳葉刀 伏爾奇希亞 / 疾走風 普爾希奧 / 新葉 法納克希奧 / 酩酊大醉的風精靈 / 輕笑之風精靈 / 嘆息紫妖精 / 咆哮紫妖精 / 嚎叫紫妖精 / 痛哭之森精 / 尖笑之森精 / 迪露希奧的小弟 / 迪露希奧的手下 / 可疑的迪露希奧 / 變裝過的風精靈 (NpcEquip 326) | d1005e0001_top.mdl (mc 7) | failed | Y/Y/Y/Y/Y/- | 78 | 3058 | GroupRandom / Empty |
| 嚎叫之妖精 / 嘆息之妖精 / 咆哮之妖精 / 嚎叫之風精靈 / 嘆息之風精靈 / 咆哮之風精靈 / 尖叫之森精 / 清颯之森精 / 呻吟之森精 / 暫留地的風精靈 / 精煉風精靈 / 睡蕾之森精 / 黎明藥 達奇希奧 / 柳葉刀 伏爾奇希亞 / 疾走風 普爾希奧 / 新葉 法納克希奧 / 酩酊大醉的風精靈 / 輕笑之風精靈 / 嘆息紫妖精 / 咆哮紫妖精 / 嚎叫紫妖精 / 痛哭之森精 / 尖笑之森精 / 迪露希奧的小弟 / 迪露希奧的手下 / 可疑的迪露希奧 / 變裝過的風精靈 (NpcEquip 321) | d1005e0001_top.mdl (mc 7) | failed | Y/Y/Y/Y/Y/- | 78 | 3058 | GroupRandom / Empty |
| 嚎叫之妖精 / 嘆息之妖精 / 咆哮之妖精 / 嚎叫之風精靈 / 嘆息之風精靈 / 咆哮之風精靈 / 尖叫之森精 / 清颯之森精 / 呻吟之森精 / 暫留地的風精靈 / 精煉風精靈 / 睡蕾之森精 / 黎明藥 達奇希奧 / 柳葉刀 伏爾奇希亞 / 疾走風 普爾希奧 / 新葉 法納克希奧 / 酩酊大醉的風精靈 / 輕笑之風精靈 / 嘆息紫妖精 / 咆哮紫妖精 / 嚎叫紫妖精 / 痛哭之森精 / 尖笑之森精 / 迪露希奧的小弟 / 迪露希奧的手下 / 可疑的迪露希奧 / 變裝過的風精靈 (NpcEquip 629) | d1005e0001_top.mdl (mc 7) | failed | Y/Y/Y/Y/Y/- | 78 | 3058 | GroupRandom / Empty |
| 嚎叫之妖精 / 嘆息之妖精 / 咆哮之妖精 / 嚎叫之風精靈 / 嘆息之風精靈 / 咆哮之風精靈 / 尖叫之森精 / 清颯之森精 / 呻吟之森精 / 暫留地的風精靈 / 精煉風精靈 / 睡蕾之森精 / 黎明藥 達奇希奧 / 柳葉刀 伏爾奇希亞 / 疾走風 普爾希奧 / 新葉 法納克希奧 / 酩酊大醉的風精靈 / 輕笑之風精靈 / 嘆息紫妖精 / 咆哮紫妖精 / 嚎叫紫妖精 / 痛哭之森精 / 尖笑之森精 / 迪露希奧的小弟 / 迪露希奧的手下 / 可疑的迪露希奧 / 變裝過的風精靈 (NpcEquip 630) | d1005e0001_top.mdl (mc 7) | failed | Y/Y/Y/Y/Y/- | 78 | 3058 | GroupRandom / Empty |
| 嚎叫之妖精 / 嘆息之妖精 / 咆哮之妖精 / 嚎叫之風精靈 / 嘆息之風精靈 / 咆哮之風精靈 / 尖叫之森精 / 清颯之森精 / 呻吟之森精 / 暫留地的風精靈 / 精煉風精靈 / 睡蕾之森精 / 黎明藥 達奇希奧 / 柳葉刀 伏爾奇希亞 / 疾走風 普爾希奧 / 新葉 法納克希奧 / 酩酊大醉的風精靈 / 輕笑之風精靈 / 嘆息紫妖精 / 咆哮紫妖精 / 嚎叫紫妖精 / 痛哭之森精 / 尖笑之森精 / 迪露希奧的小弟 / 迪露希奧的手下 / 可疑的迪露希奧 / 變裝過的風精靈 (NpcEquip 631) | d1005e0001_top.mdl (mc 7) | failed | Y/Y/Y/Y/Y/- | 78 | 3058 | GroupRandom / Empty |
| 嚎叫之妖精 / 嘆息之妖精 / 咆哮之妖精 / 嚎叫之風精靈 / 嘆息之風精靈 / 咆哮之風精靈 / 尖叫之森精 / 清颯之森精 / 呻吟之森精 / 暫留地的風精靈 / 精煉風精靈 / 睡蕾之森精 / 黎明藥 達奇希奧 / 柳葉刀 伏爾奇希亞 / 疾走風 普爾希奧 / 新葉 法納克希奧 / 酩酊大醉的風精靈 / 輕笑之風精靈 / 嘆息紫妖精 / 咆哮紫妖精 / 嚎叫紫妖精 / 痛哭之森精 / 尖笑之森精 / 迪露希奧的小弟 / 迪露希奧的手下 / 可疑的迪露希奧 / 變裝過的風精靈 (NpcEquip 322) | d1005e0001_top.mdl (mc 7) | failed | Y/Y/Y/Y/Y/- | 78 | 3058 | GroupRandom / Empty |
| 嚎叫之妖精 / 嘆息之妖精 / 咆哮之妖精 / 嚎叫之風精靈 / 嘆息之風精靈 / 咆哮之風精靈 / 尖叫之森精 / 清颯之森精 / 呻吟之森精 / 暫留地的風精靈 / 精煉風精靈 / 睡蕾之森精 / 黎明藥 達奇希奧 / 柳葉刀 伏爾奇希亞 / 疾走風 普爾希奧 / 新葉 法納克希奧 / 酩酊大醉的風精靈 / 輕笑之風精靈 / 嘆息紫妖精 / 咆哮紫妖精 / 嚎叫紫妖精 / 痛哭之森精 / 尖笑之森精 / 迪露希奧的小弟 / 迪露希奧的手下 / 可疑的迪露希奧 / 變裝過的風精靈 (NpcEquip 761) | d1005e0001_top.mdl (mc 7) | failed | Y/Y/Y/Y/Y/- | 78 | 3058 | GroupRandom / Empty |
| 瑟瑟發抖的莫古利 (NpcEquip 466) | d1006e0001_top.mdl (mc 8) | failed | n/a | - | 3060 | GroupRandom / Empty |
| 惡毒松鼠 | m0002b0002.mdl (mc 25) | reused existing scene (clips per its own log) | n/a | - | 3036 | GroupRandom / Empty |
| 仙境魔菇 / 惡毒魔菇 | m0003b0001.mdl (mc 28) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3043 | GroupRandom / Empty |
| 風精靈菌帽 | m0003b0001.mdl@v0002 (mc 29) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3043 | GroupRandom / Empty |
| 惡毒嬰猴 | m0004b0001.mdl (mc 31) | built here | Y/Y/Y/Y/Y/Y | 78 | 3005 | GroupRandom / Empty |
| 狐猴 / 頑猴傑克 / 頑猴傑克的手下 / 姆恩・圖伊狐猴 | m0004b0001.mdl@v0002 (mc 32) | built here | Y/Y/Y/Y/Y/Y | 78 | 3005 | GroupRandom / Empty |
| 食腐獸 / 乳根花簇 / 群蔓食腐獸 | m0005b0001.mdl (mc 34) | reused existing scene (clips per its own log) | n/a | - | 3087 | GroupRandom / Empty |
| 惡毒食腐獸 | m0005b0001.mdl@v0002 (mc 35) | reused existing scene (clips per its own log) | n/a | - | 3087 | GroupRandom / Empty |
| 血蚤 / 嗡嗡血蚤 / 腫脹血蚤 | m0006b0001.mdl@v0002 (mc 37) | built here | Y/Y/Y/Y/Y/Y | 78 | 3041 | GroupRandom / Empty |
| 兀鷲 / 飢餓禿鷲 | m0007b0001.mdl (mc 39) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3050 | GroupRandom / Empty |
| 風精靈領禿鷹 | m0007b0001.mdl@v0003 (mc 41) | built here | Y/Y/Y/-/Y/Y | 78 | 3050 | GroupRandom / Empty |
| 狂野野豬 / 狂野疣豬 | m0008b0001.mdl (mc 44) | built here | Y/Y/Y/Y/Y/Y | 78 | 3014 | GroupRandom / Empty |
| 獠牙野豬 / 卡夫拉 | m0008b0001.mdl@v0002 (mc 45) | built here | Y/Y/Y/Y/Y/Y | 78 | 3014 | GroupRandom / Empty |
| 狂野仔豬 | m0008b0001.mdl@v0003 (mc 46) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3014 | GroupRandom / Empty |
| 乳根花苗 | m0009b0001.mdl@v0002 (mc 49) | built here | Y/Y/Y/Y/Y/Y | 78 | 3024 | GroupRandom / Empty |
| 樹生蛞蝓 | m0010b0001.mdl (mc 50) | reused (built in f1f1) | Y/Y/Y/-/Y/Y | 78 | 3037 | GroupRandom / Empty |
| 巨蠅 / 瘟疫王子 / 凝血巨蠅 | m0011b0001.mdl (mc 53) | built here | Y/Y/Y/-/Y/Y | 78 | 3049 | GroupRandom / Empty |
| 惡毒巨虻 | m0011b0001.mdl@v0002 (mc 54) | built here | Y/Y/Y/-/Y/Y | 78 | 3049 | GroupRandom / Empty |
| 圓甲蟲 | m0013b0001.mdl (mc 56) | reused (built in w1f3) | Y/Y/Y/Y/Y/Y | 78 | 3035 | GroupRandom / Empty |
| 黃蜂群 / 蜜蜂群 / 殺人蜂雲 | m0014b0001.mdl@v0003 (mc 60) | reused (built in w1f3) | Y/Y/Y/-/Y/Y | 78 | 3056 | Empty / Empty |
| 螢光蟲 | m0020b0001.mdl (mc 78) | reused (built in w1f3) | Y/Y/Y/-/Y/Y | 78 | 3048 | GroupRandom / Empty |
| 角岩魔像 | m0021b0001.mdl@v0002 (mc 82) | built here | Y/Y/Y/Y/Y/Y | 78 | 3097 | GroupRandom / Empty |
| 魔法魔石精 | m0021b0002.mdl (mc 88) | reused (built in s1f1) | Y/Y/Y/Y/Y/Y | 78 | 3097 | GroupRandom / Empty |
| 黑蝙蝠 / 血蝙蝠 | m0025b0001.mdl (mc 98) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3053 | GroupRandom / Empty |
| 幼體樹妖 / 風精靈哨兵 / 病害樹妖 / 老齡樹妖 / 狂怒樹妖 / 巨大樹妖 | m0027b0001.mdl (mc 104) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3025 | GroupRandom / Empty |
| 夢蟾蜍 | m0030b0001.mdl@v0002 (mc 127) | reused (built in w1f2) | Y/Y/Y/Y/Y/Y | 78 | 3028 | GroupRandom / Empty |
| 毛爾波爾 / 惡毒套索花 / 無常魔花凱西 | m0037b0001.mdl (mc 145) | reused (built in f1f1) | Y/Y/Y/-/Y/Y | 78 | 3009 | GroupRandom / Empty |
| 換羽席茲 | m0040b0001.mdl (mc 154) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3102 | GroupRandom / Empty |
| 席茲雛鳥 | m0040b0001.mdl@v0002 (mc 155) | built here | Y/Y/Y/Y/Y/Y | 78 | 3102 | GroupRandom / Empty |
| 曼德拉草 | m0088b0001.mdl (mc 297) | reused (built in w1f3) | Y/Y/Y/Y/Y/Y | 78 | 3075 | GroupRandom / Empty |
| 惡毒幼苗 | m0111b0001.mdl (mc 328) | failed | Y/Y/-/Y/Y/Y | - | 3208 | GroupRandom / Empty |
| 風元精 / 慍怒元精 | m0153b0001.mdl@v0003 (mc 383) | reused (built in s1f3) | Y/Y/Y/-/Y/Y | 78 | 3110 | Empty / Empty |
| 慍怒元精 | m0153b0001.mdl@v0004 (mc 384) | reused (built in s1f4) | Y/Y/Y/-/Y/Y | 78 | 3111 | Empty / Empty |
| 污濁的水元精 | m0153b0001.mdl@v0005 (mc 385) | reused (built in s1f4) | Y/Y/Y/-/Y/Y | 78 | 3112 | Empty / Empty |
| 黑色惡魔 | m0166b0001.mdl (mc 406) | failed | Y/-/Y/Y/Y/- | - | 3361 | Empty / Empty |
| 毒瑚菌 / 大號毒瑚菌 / 特大號毒瑚菌 | m0185b0001.mdl (mc 616) | failed | Y/-/-/-/Y/Y | - | 3376 | GroupRandom / Empty |

### South Shroud (153) `f1f3`

32 distinct models (model path + variant, demihumans per NpcEquip): built in this territory 9, reused from another territory 17, reused existing scene 2, failed 4. Stills: 28 PNG in `evidence/territories/f1f3/monsters/`. Disk in `territory-monsters/f1f3`: 149 MB.

| TC name | ModelChara / key | result | clips idle/atk/move/walk/hit/death | hit hdr byte | SE bank | attack sound (28 / 17) |
|---|---|---|---|---|---|---|
| 哥布林暴徒 / 哥布林伏兵 (NpcEquip 319) | d1004e0001_top.mdl (mc 6) | reused | Y/Y/Y/Y/Y/Y | 78 | 3072 | GroupRandom / Empty |
|  (NpcEquip 320) | d1005e0001_top.mdl (mc 7) | failed | Y/Y/Y/Y/Y/- | 78 | 3058 | GroupRandom / Empty |
|  / 盧恩族助獵者 (NpcEquip 360) | d1012e0001_top.mdl (mc 14) | failed | n/a | - | 3074 | GroupRandom / Empty |
| 靈蛛蠍 | m0001b0001.mdl (mc 20) | built here | Y/Y/Y/Y/Y/Y | - | 3011 | GroupRandom / Empty |
| 深空山鼠 | m0002b0002.mdl@v0003 (mc 27) | built here | Y/Y/Y/Y/Y/Y | - | 3036 | GroupRandom / Empty |
| 群祭食腐獸 | m0005b0001.mdl (mc 34) | reused existing scene (clips per its own log) | n/a | - | 3087 | GroupRandom / Empty |
| 沙蚤 / 大沙蚤 / 更大的沙蚤 | m0006b0001.mdl (mc 36) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3041 | GroupRandom / Empty |
| 中原禿鷹 | m0007b0001.mdl@v0002 (mc 40) | built here | Y/Y/Y/-/Y/Y | 78 | 3050 | GroupRandom / Empty |
| 狂野野豬 / 派亞 | m0008b0001.mdl@v0002 (mc 45) | reused (built in f1f2) | Y/Y/Y/Y/Y/Y | 78 | 3014 | GroupRandom / Empty |
| 飛虻陷阱草 | m0009b0001.mdl@v0002 (mc 49) | reused (built in f1f2) | Y/Y/Y/Y/Y/Y | 78 | 3024 | GroupRandom / Empty |
| 乙太纏繞的巨蠅 | m0011b0001.mdl (mc 53) | reused (built in f1f2) | Y/Y/Y/-/Y/Y | 78 | 3049 | GroupRandom / Empty |
| 巨虻 | m0011b0001.mdl@v0002 (mc 54) | reused (built in f1f2) | Y/Y/Y/-/Y/Y | 78 | 3049 | GroupRandom / Empty |
| 花蠅群 / 菌蠅群 | m0014b0001.mdl@v0002 (mc 59) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3056 | Empty / Empty |
| 雌羚羊 / 西洛可 / 傷痕羚羊 | m0015b0001.mdl (mc 61) | built here | Y/Y/Y/Y/Y/Y | 78 | 3003 | GroupRandom / Empty |
|  / 雄羚羊 | m0015b0002.mdl (mc 62) | built here | Y/Y/Y/Y/Y/Y | 78 | 3003 | GroupRandom / Empty |
| 河畔盲頭蟹 | m0019b0001.mdl@v0002 (mc 76) | reused (built in f1f1) | Y/Y/Y/-/Y/Y | 78 | 3040 | GroupRandom / Empty |
| 妖火 | m0020b0001.mdl@v0002 (mc 79) | reused (built in f1f1) | Y/Y/Y/-/Y/Y | 78 | 3048 | GroupRandom / Empty |
| 努紐努維 | m0021b0001.mdl (mc 81) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3097 | GroupRandom / Empty |
| 魔法魔石精 | m0021b0002.mdl (mc 88) | reused (built in s1f1) | Y/Y/Y/Y/Y/Y | 78 | 3097 | GroupRandom / Empty |
| 堅鋼龜 / 破碎金龜 | m0023b0001.mdl (mc 94) | built here | Y/Y/Y/Y/Y/Y | 78 | 3090 | GroupRandom / Empty |
| 狐蝠 / 小狐蝠 | m0025b0001.mdl@v0002 (mc 99) | built here | Y/Y/Y/-/Y/Y | 78 | 3053 | GroupRandom / Empty |
| 樹妖 | m0027b0001.mdl (mc 104) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3025 | GroupRandom / Empty |
| 套索花 | m0037b0001.mdl (mc 145) | reused (built in f1f1) | Y/Y/Y/-/Y/Y | 78 | 3009 | GroupRandom / Empty |
| 翡翠火焰蜥蜴 | m0039b0001.mdl (mc 151) | reused (built in w1f3) | Y/Y/Y/Y/Y/Y | 78 | 3046 | GroupRandom / Empty |
| 吼叫水蜥 | m0039b0002.mdl (mc 152) | reused (built in w1f2) | Y/Y/Y/Y/Y/Y | 78 | 3046 | GroupRandom / Empty |
| 亡魂 / 亞拉戈遺魂 | m0080b0001.mdl@v0002 (mc 265) | reused existing scene (clips per its own log) | n/a | - | 3054 | GroupRandom / Empty |
| 小口歐羅彭 / 大口歐羅彭 | m0082b0002.mdl (mc 270) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3039 | GroupRandom / Empty |
| 風元精 | m0153b0001.mdl@v0003 (mc 383) | reused (built in s1f3) | Y/Y/Y/-/Y/Y | 78 | 3110 | Empty / Empty |
| 水元精 | m0153b0001.mdl@v0005 (mc 385) | reused (built in s1f4) | Y/Y/Y/-/Y/Y | 78 | 3112 | Empty / Empty |
| 污濁的土元精 | m0153b0002.mdl (mc 386) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3113 | Empty / Empty |
| 黑色惡魔 | m0166b0001.mdl (mc 406) | failed | Y/-/Y/Y/Y/- | - | 3361 | Empty / Empty |
| 紅腹蜂巢大門 | m9994b0001.mdl (mc 476) | failed | Y/-/-/-/-/- | - | 3200 | Empty / Empty |

### North Shroud (154) `f1f4`

31 distinct models (model path + variant, demihumans per NpcEquip): built in this territory 8, reused from another territory 15, reused existing scene 5, failed 2. Stills: 69 PNG in `evidence/territories/f1f4/monsters/`. Disk in `territory-monsters/f1f4`: 469 MB.

| TC name | ModelChara / key | result | clips idle/atk/move/walk/hit/death | hit hdr byte | SE bank | attack sound (28 / 17) |
|---|---|---|---|---|---|---|
| 鳥人豪放猛士 / 鳥人斥候 / 鳥人鈍爪劍士 / 鳥人折翼勇士 / 鳥人緩喙戰士 / 鳥人輕翼勇士 / 鳥人靈爪劍士 / 鳥人直槍戰士 / 鳥人風爪劍士 / 鳥人野爪劍士 / 鳥人斬枝劍士 / 鳥人培土術士 / 鳥人伐木勇士 / 鳥人斷枝劍士 (NpcEquip 306) | d1002e0001_top.mdl (mc 4) | reused | Y/Y/Y/Y/Y/Y | 78 | 3069 | GroupRandom / Empty |
| 鳥人豪放猛士 / 鳥人斥候 / 鳥人鈍爪劍士 / 鳥人折翼勇士 / 鳥人緩喙戰士 / 鳥人輕翼勇士 / 鳥人靈爪劍士 / 鳥人直槍戰士 / 鳥人風爪劍士 / 鳥人野爪劍士 / 鳥人斬枝劍士 / 鳥人培土術士 / 鳥人伐木勇士 / 鳥人斷枝劍士 (NpcEquip 307) | d1002e0001_top.mdl (mc 4) | reused | Y/Y/Y/Y/Y/Y | 78 | 3069 | GroupRandom / Empty |
| 鳥人豪放猛士 / 鳥人斥候 / 鳥人鈍爪劍士 / 鳥人折翼勇士 / 鳥人緩喙戰士 / 鳥人輕翼勇士 / 鳥人靈爪劍士 / 鳥人直槍戰士 / 鳥人風爪劍士 / 鳥人野爪劍士 / 鳥人斬枝劍士 / 鳥人培土術士 / 鳥人伐木勇士 / 鳥人斷枝劍士 (NpcEquip 308) | d1002e0001_top.mdl (mc 4) | reused | Y/Y/Y/Y/Y/Y | 78 | 3069 | GroupRandom / Empty |
| 鳥人豪放猛士 / 鳥人斥候 / 鳥人鈍爪劍士 / 鳥人折翼勇士 / 鳥人緩喙戰士 / 鳥人輕翼勇士 / 鳥人靈爪劍士 / 鳥人直槍戰士 / 鳥人風爪劍士 / 鳥人野爪劍士 / 鳥人斬枝劍士 / 鳥人培土術士 / 鳥人伐木勇士 / 鳥人斷枝劍士 (NpcEquip 610) | d1002e0001_top.mdl (mc 4) | reused | Y/Y/Y/Y/Y/Y | 78 | 3069 | GroupRandom / Empty |
| 鳥人豪放猛士 / 鳥人斥候 / 鳥人鈍爪劍士 / 鳥人折翼勇士 / 鳥人緩喙戰士 / 鳥人輕翼勇士 / 鳥人靈爪劍士 / 鳥人直槍戰士 / 鳥人風爪劍士 / 鳥人野爪劍士 / 鳥人斬枝劍士 / 鳥人培土術士 / 鳥人伐木勇士 / 鳥人斷枝劍士 (NpcEquip 611) | d1002e0001_top.mdl (mc 4) | reused | Y/Y/Y/Y/Y/Y | 78 | 3069 | GroupRandom / Empty |
| 鳥人豪放猛士 / 鳥人斥候 / 鳥人鈍爪劍士 / 鳥人折翼勇士 / 鳥人緩喙戰士 / 鳥人輕翼勇士 / 鳥人靈爪劍士 / 鳥人直槍戰士 / 鳥人風爪劍士 / 鳥人野爪劍士 / 鳥人斬枝劍士 / 鳥人培土術士 / 鳥人伐木勇士 / 鳥人斷枝劍士 (NpcEquip 612) | d1002e0001_top.mdl (mc 4) | reused | Y/Y/Y/Y/Y/Y | 78 | 3069 | GroupRandom / Empty |
| 鳥人豪放猛士 / 鳥人斥候 / 鳥人鈍爪劍士 / 鳥人折翼勇士 / 鳥人緩喙戰士 / 鳥人輕翼勇士 / 鳥人靈爪劍士 / 鳥人直槍戰士 / 鳥人風爪劍士 / 鳥人野爪劍士 / 鳥人斬枝劍士 / 鳥人培土術士 / 鳥人伐木勇士 / 鳥人斷枝劍士 (NpcEquip 614) | d1002e0001_top.mdl (mc 4) | reused | Y/Y/Y/Y/Y/Y | 78 | 3069 | GroupRandom / Empty |
| 鳥人豪放猛士 / 鳥人斥候 / 鳥人鈍爪劍士 / 鳥人折翼勇士 / 鳥人緩喙戰士 / 鳥人輕翼勇士 / 鳥人靈爪劍士 / 鳥人直槍戰士 / 鳥人風爪劍士 / 鳥人野爪劍士 / 鳥人斬枝劍士 / 鳥人培土術士 / 鳥人伐木勇士 / 鳥人斷枝劍士 (NpcEquip 615) | d1002e0001_top.mdl (mc 4) | reused | Y/Y/Y/Y/Y/Y | 78 | 3069 | GroupRandom / Empty |
| 鳥人豪放猛士 / 鳥人斥候 / 鳥人鈍爪劍士 / 鳥人折翼勇士 / 鳥人緩喙戰士 / 鳥人輕翼勇士 / 鳥人靈爪劍士 / 鳥人直槍戰士 / 鳥人風爪劍士 / 鳥人野爪劍士 / 鳥人斬枝劍士 / 鳥人培土術士 / 鳥人伐木勇士 / 鳥人斷枝劍士 (NpcEquip 617) | d1002e0001_top.mdl (mc 4) | reused | Y/Y/Y/Y/Y/Y | 78 | 3069 | GroupRandom / Empty |
| 盧恩族助獵者 / 桑克瑞德 (NpcEquip 360) | d1012e0001_top.mdl (mc 14) | failed | n/a | - | 3074 | GroupRandom / Empty |
| 靈蛛蠍 / 額星蛛蠍 | m0001b0001.mdl (mc 20) | reused (built in f1f3) | Y/Y/Y/Y/Y/Y | - | 3011 | GroupRandom / Empty |
| 禍蛛蠍 / 加重禍蛛蠍 | m0001b0003.mdl (mc 22) | reused existing scene (clips per its own log) | n/a | - | 3012 | GroupRandom / Empty |
| 松鼠 | m0002b0002.mdl (mc 25) | reused existing scene (clips per its own log) | n/a | - | 3036 | GroupRandom / Empty |
| 奧猴 | m0004b0001.mdl (mc 31) | reused (built in f1f2) | Y/Y/Y/Y/Y/Y | 78 | 3005 | GroupRandom / Empty |
| 庫魯皮拉 | m0005b0001.mdl (mc 34) | reused existing scene (clips per its own log) | n/a | - | 3087 | GroupRandom / Empty |
| 小食腐獸 | m0005b0001.mdl@v0002 (mc 35) | reused existing scene (clips per its own log) | n/a | - | 3087 | GroupRandom / Empty |
| 森林兔蝓 | m0010b0001.mdl@v0002 (mc 51) | reused (built in f1f1) | Y/Y/Y/-/Y/Y | 78 | 3037 | GroupRandom / Empty |
| 花甲蟲 / 飲露花甲蟲 | m0013b0001.mdl@v0002 (mc 57) | reused existing scene (clips per its own log) | n/a | - | 3035 | GroupRandom / Empty |
| 飛蚊群 | m0014b0001.mdl (mc 58) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3056 | Empty / Empty |
| 清道盲頭蟹 | m0019b0001.mdl (mc 75) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3040 | GroupRandom / Empty |
| 離子電 | m0020b0001.mdl@v0003 (mc 80) | converted | Y/Y/Y/-/Y/Y | 78 | 3048 | GroupRandom / Empty |
| 泥土魔像 / 浮岩魔像 | m0021b0001.mdl (mc 81) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3097 | GroupRandom / Empty |
| 狐蝠 / 小狐蝠 | m0025b0001.mdl@v0002 (mc 99) | reused (built in f1f3) | Y/Y/Y/-/Y/Y | 78 | 3053 | GroupRandom / Empty |
| 氣球怪 / 紅氣球怪 / 明亮氣球怪 | m0026b0001.mdl (mc 100) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3051 | GroupRandom / Empty |
| 桑克瑞德 | m0026b0001.mdl@v0003 (mc 102) | built here | Y/Y/Y/-/Y/Y | 78 | 3051 | GroupRandom / Empty |
| 轟擊王 | m0026b0001.mdl@v0004 (mc 103) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3051 | GroupRandom / Empty |
| 幼體樹妖 | m0027b0001.mdl (mc 104) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3025 | GroupRandom / Empty |
| 德律亞得 / 大橡樹妖 | m0027b0001.mdl@v0005 (mc 106) | built here | Y/Y/Y/Y/Y/Y | 78 | 3025 | GroupRandom / Empty |
| 代達羅斯 | m0029b0001.mdl (mc 121) | reused (built in w1f3) | Y/Y/Y/Y/Y/Y | 78 | 3091 | GroupRandom / Empty |
| 無頭騎士 | m0029b0001.mdl@v0005 (mc 125) | built here | Y/Y/Y/Y/Y/Y | 78 | 3091 | GroupRandom / Empty |
| 席茲 | m0040b0001.mdl@v0002 (mc 155) | reused (built in f1f2) | Y/Y/Y/Y/Y/Y | 78 | 3102 | GroupRandom / Empty |
| 狂野黑豺 | m0041b0001.mdl@v0002 (mc 160) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3013 | GroupRandom / Empty |
| 守衛軍狼 | m0041b0003.mdl (mc 163) | built here | Y/Y/Y/Y/Y/Y | 78 | 3013 | GroupRandom / Empty |
| 浮游之眼 | m0043b0001.mdl (mc 167) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3015 | GroupRandom / Empty |
| 污濁的土元精 | m0153b0002.mdl (mc 386) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3113 | Empty / Empty |
| 石頭人 | m0178b0001.mdl@v0002 (mc 589) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3364 | GroupRandom / Empty |
| 黃金人 | m0178b0001.mdl@v0003 (mc 590) | built here | Y/Y/Y/-/Y/Y | 78 | 3364 | GroupRandom / Empty |
| 雪人 | m0186b0001.mdl (mc 617) | failed | Y/-/-/-/-/- | - | 3380 | Empty / Empty |
| 星芒樹妖 | m0027b0002.mdl (mc 628) | reused (built in w1f2) | Y/Y/Y/Y/Y/Y | 78 | 3025 | GroupRandom / Empty |

### Lower La Noscea (135) `s1f2`

30 distinct models (model path + variant, demihumans per NpcEquip): built in this territory 6, reused from another territory 20, reused existing scene 2, failed 2. Stills: 42 PNG in `evidence/territories/s1f2/monsters/`. Disk in `territory-monsters/s1f2`: 349 MB.

| TC name | ModelChara / key | result | clips idle/atk/move/walk/hit/death | hit hdr byte | SE bank | attack sound (28 / 17) |
|---|---|---|---|---|---|---|
| 地靈清潔工 / 地靈信徒 / 地靈侍者 / 第426團採集員 埠伽 (NpcEquip 313) | d1003e0001_top.mdl (mc 5) | reused | Y/Y/Y/Y/Y/Y | 78 | 3071 | GroupRandom / Empty |
| 地靈清潔工 / 地靈信徒 / 地靈侍者 / 第426團採集員 埠伽 (NpcEquip 314) | d1003e0001_top.mdl (mc 5) | reused | Y/Y/Y/Y/Y/Y | 78 | 3071 | GroupRandom / Empty |
| 地靈清潔工 / 地靈信徒 / 地靈侍者 / 第426團採集員 埠伽 (NpcEquip 618) | d1003e0001_top.mdl (mc 5) | reused | Y/Y/Y/Y/Y/Y | 78 | 3071 | GroupRandom / Empty |
| 地靈清潔工 / 地靈信徒 / 地靈侍者 / 第426團採集員 埠伽 (NpcEquip 619) | d1003e0001_top.mdl (mc 5) | reused | Y/Y/Y/Y/Y/Y | 78 | 3071 | GroupRandom / Empty |
| 地靈清潔工 / 地靈信徒 / 地靈侍者 / 第426團採集員 埠伽 (NpcEquip 621) | d1003e0001_top.mdl (mc 5) | reused | Y/Y/Y/Y/Y/Y | 78 | 3071 | GroupRandom / Empty |
| 輝鱗人傭兵 (NpcEquip 344) | d1008e0001_top.mdl (mc 10) | reused | Y/Y/Y/Y/Y/Y | 78 | 3120 | GroupRandom / Empty |
| 盧恩族拍岸手 (NpcEquip 360) | d1012e0001_top.mdl (mc 14) | failed | n/a | - | 3074 | GroupRandom / Empty |
| 薩維奈靈蛛蠍 | m0001b0001.mdl (mc 20) | reused (built in f1f3) | Y/Y/Y/Y/Y/Y | - | 3011 | GroupRandom / Empty |
| 薩維奈蛛蠍 | m0001b0002.mdl (mc 21) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | - | 3012 | GroupRandom / Empty |
| 碼頭溝鼠 / 溝鼠王 | m0002b0001.mdl (mc 24) | reused existing scene (clips per its own log) | n/a | - | 3036 | GroupRandom / Empty |
| 嬰猴 | m0004b0001.mdl (mc 31) | reused (built in f1f2) | Y/Y/Y/Y/Y/Y | 78 | 3005 | GroupRandom / Empty |
| 築巢禿鷲 / 牲畜暴君 | m0007b0001.mdl (mc 39) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3050 | GroupRandom / Empty |
| 尋香陷阱草 | m0009b0001.mdl (mc 48) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3024 | GroupRandom / Empty |
| 花甲蟲 | m0013b0001.mdl@v0002 (mc 57) | reused existing scene (clips per its own log) | n/a | - | 3035 | GroupRandom / Empty |
| 飛蠅雲 | m0014b0001.mdl@v0003 (mc 60) | reused (built in w1f3) | Y/Y/Y/-/Y/Y | 78 | 3056 | Empty / Empty |
| 螢火蟲 | m0020b0001.mdl (mc 78) | reused (built in w1f3) | Y/Y/Y/-/Y/Y | 78 | 3048 | GroupRandom / Empty |
| 平原闊步龍 | m0024b0001.mdl (mc 96) | reused (built in s1f1) | Y/Y/Y/Y/Y/Y | 78 | 3002 | GroupRandom / Empty |
| 洞穴蝙蝠 | m0025b0001.mdl (mc 98) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3053 | GroupRandom / Empty |
| 轟擊王 | m0026b0001.mdl@v0004 (mc 103) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3051 | GroupRandom / Empty |
| 河蟾蜍 | m0030b0001.mdl (mc 126) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3028 | GroupRandom / Empty |
| 巨型陸蟹 | m0038b0001.mdl (mc 148) | reused (built in s1f1) | Y/Y/Y/Y/Y/Y | 78 | 3010 | GroupRandom / Empty |
| 巨型啄牛魔鳥 | m0040b0001.mdl@v0002 (mc 155) | reused (built in f1f2) | Y/Y/Y/Y/Y/Y | 78 | 3102 | GroupRandom / Empty |
| 狂野黑豺 / 大腳魔犬 | m0041b0001.mdl@v0002 (mc 160) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3013 | GroupRandom / Empty |
| 渡渡鳥 | m0044b0001.mdl (mc 173) | built here | Y/Y/Y/Y/Y/Y | - | 3018 | GroupRandom / Empty |
| 無苔古卜 / 農場古卜 | m0054b0001.mdl (mc 198) | reused (built in s1f1) | Y/Y/Y/Y/Y/Y | 78 | 3030 | GroupRandom / Empty |
| 海月水母 | m0084b0001.mdl (mc 279) | built here | Y/Y/Y/Y/Y/Y | 78 | 3057 | GroupRandom / Empty |
| 丘哈克 | m0084b0002.mdl (mc 280) | built here | Y/Y/Y/Y/Y/Y | 78 | 3057 | GroupRandom / Empty |
| 莫拉比鼴鼠 / 機敏針鼴 | m0085b0001.mdl (mc 282) | reused (built in w1f2) | Y/Y/Y/Y/Y/Y | 78 | 3042 | GroupRandom / Empty |
| 小曼德拉草 / 曼德拉王子 | m0088b0001.mdl (mc 297) | reused (built in w1f3) | Y/Y/Y/Y/Y/Y | 78 | 3075 | GroupRandom / Empty |
| 風元精 | m0153b0001.mdl@v0003 (mc 383) | reused (built in s1f3) | Y/Y/Y/-/Y/Y | 78 | 3110 | Empty / Empty |
| 雷元精 | m0153b0001.mdl@v0004 (mc 384) | reused (built in s1f4) | Y/Y/Y/-/Y/Y | 78 | 3111 | Empty / Empty |
| 石頭人 | m0178b0001.mdl@v0002 (mc 589) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3364 | GroupRandom / Empty |
| 雪人 | m0186b0001.mdl (mc 617) | failed | Y/-/-/-/-/- | - | 3380 | Empty / Empty |
| 星芒樹妖 | m0027b0002.mdl (mc 628) | reused (built in w1f2) | Y/Y/Y/Y/Y/Y | 78 | 3025 | GroupRandom / Empty |

### Western La Noscea (137) `s1f3`

27 distinct models (model path + variant, demihumans per NpcEquip): built in this territory 9, reused from another territory 13, reused existing scene 2, failed 3. Stills: 29 PNG in `evidence/territories/s1f3/monsters/`. Disk in `territory-monsters/s1f3`: 133 MB.

| TC name | ModelChara / key | result | clips idle/atk/move/walk/hit/death | hit hdr byte | SE bank | attack sound (28 / 17) |
|---|---|---|---|---|---|---|
| 運貨陸行鳥 (NpcEquip 434) | d0001e0001_top.mdl (mc 1) | failed | n/a | - | 3073 | GroupRandom / Empty |
| 地靈採礦員 / 地靈傳教士 / 地靈巡視員 (NpcEquip 312) | d1003e0001_top.mdl (mc 5) | reused | Y/Y/Y/Y/Y/Y | 78 | 3071 | GroupRandom / Empty |
| 地靈採礦員 / 地靈傳教士 / 地靈巡視員 (NpcEquip 313) | d1003e0001_top.mdl (mc 5) | reused | Y/Y/Y/Y/Y/Y | 78 | 3071 | GroupRandom / Empty |
| 地靈採礦員 / 地靈傳教士 / 地靈巡視員 (NpcEquip 314) | d1003e0001_top.mdl (mc 5) | reused | Y/Y/Y/Y/Y/Y | 78 | 3071 | GroupRandom / Empty |
| 盧恩族烘鷗手 / 彈指通 柯柯盧恩 / 白銀蛋 吉吉盧恩 (NpcEquip 360) | d1012e0001_top.mdl (mc 14) | failed | n/a | - | 3074 | GroupRandom / Empty |
| 興奮的鷂鷹 | m0007b0001.mdl (mc 39) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3050 | GroupRandom / Empty |
| 糞蚊群 | m0014b0001.mdl (mc 58) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3056 | Empty / Empty |
| 叢林夸爾 / 賽克邁特 | m0017b0001.mdl (mc 65) | reused existing scene (clips per its own log) | n/a | - | 3029 | GroupRandom / Empty |
| 魔法魔石精 | m0021b0002.mdl (mc 88) | reused (built in s1f1) | Y/Y/Y/Y/Y/Y | 78 | 3097 | GroupRandom / Empty |
| 草速龍 / 興奮的盜龍 | m0024b0001.mdl (mc 96) | reused (built in s1f1) | Y/Y/Y/Y/Y/Y | 78 | 3002 | GroupRandom / Empty |
| 榴彈怪 | m0026b0001.mdl (mc 100) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3051 | GroupRandom / Empty |
| 轟擊王 | m0026b0001.mdl@v0004 (mc 103) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3051 | GroupRandom / Empty |
| 巨蟾蜍 | m0030b0001.mdl (mc 126) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3028 | GroupRandom / Empty |
| 膨脹夜蟾蜍 | m0030b0001.mdl@v0002 (mc 127) | reused (built in w1f2) | Y/Y/Y/Y/Y/Y | 78 | 3028 | GroupRandom / Empty |
| 發情水牛 / 大水牛 / 衝撞水牛 | m0035b0001.mdl (mc 138) | reused (built in s1f1) | Y/Y/Y/-/Y/Y | 78 | 3007 | GroupRandom / Empty |
| 利螯陸蟹 / 黃道巨蟹 / 尖螯陸蟹 | m0038b0001.mdl@v0002 (mc 149) | built here | Y/Y/Y/Y/Y/Y | 78 | 3010 | GroupRandom / Empty |
| 巨型鵜鶘 | m0040b0001.mdl (mc 154) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3102 | GroupRandom / Empty |
| 碧企鵝 | m0050b0001.mdl (mc 190) | built here | Y/Y/Y/Y/Y/Y | 78 | 3026 | GroupRandom / Empty |
| 古卜 / 霉變古卜 / 灰白古卜 / 綠巨古卜 / 謝茲姆 | m0054b0001.mdl (mc 198) | reused (built in s1f1) | Y/Y/Y/Y/Y/Y | 78 | 3030 | GroupRandom / Empty |
| 第二大隊魔導先鋒 | m0056b0001.mdl@v0002 (mc 214) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3082 | GroupRandom / Empty |
| 徘徊之魂 | m0080b0001.mdl@v0002 (mc 265) | reused existing scene (clips per its own log) | n/a | - | 3054 | GroupRandom / Empty |
| 鮮血濱鈴水母 / 乙太纏繞的水母 | m0084b0002.mdl (mc 280) | reused (built in s1f2) | Y/Y/Y/Y/Y/Y | 78 | 3057 | GroupRandom / Empty |
| 泥沼陸魚 | m0134b0001.mdl (mc 356) | reused (built in w1f3) | Y/Y/Y/-/Y/Y | 78 | 3174 | GroupRandom / Empty |
| 軟木球莖 / 邁馳哈爾加斯 | m0135b0001.mdl (mc 358) | built here | Y/Y/Y/Y/Y/Y | 78 | 3175 | GroupRandom / Empty |
| 蜂鳥 | m0138b0001.mdl (mc 360) | built here | Y/Y/Y/Y/Y/Y | 78 | 3177 | GroupRandom / Empty |
| 烏菊石 | m0142b0001.mdl (mc 364) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3181 | GroupRandom / Empty |
| 紅螳螂 | m0148b0002.mdl (mc 376) | built here | Y/Y/Y/-/Y/Y | 78 | 3187 | GroupRandom / Empty |
| 風元精 / 暴風元精 | m0153b0001.mdl@v0003 (mc 383) | built here | Y/Y/Y/-/Y/Y | 78 | 3110 | Empty / Empty |
| 黑色惡魔 | m0166b0001.mdl (mc 406) | failed | Y/-/Y/Y/Y/- | - | 3361 | Empty / Empty |

### Upper La Noscea (138) `s1f4`

40 distinct models (model path + variant, demihumans per NpcEquip): built in this territory 13, reused from another territory 24, reused existing scene 1, failed 2. Stills: 73 PNG in `evidence/territories/s1f4/monsters/`. Disk in `territory-monsters/s1f4`: 261 MB.

| TC name | ModelChara / key | result | clips idle/atk/move/walk/hit/death | hit hdr byte | SE bank | attack sound (28 / 17) |
|---|---|---|---|---|---|---|
| 哥布林獵手 / 遲鈍的崔普提克斯 (NpcEquip 632) | d1004e0001_top.mdl (mc 6) | reused | Y/Y/Y/Y/Y/Y | 78 | 3072 | GroupRandom / Empty |
| 哥布林獵手 / 遲鈍的崔普提克斯 (NpcEquip 319) | d1004e0001_top.mdl (mc 6) | reused | Y/Y/Y/Y/Y/Y | 78 | 3072 | GroupRandom / Empty |
| 礁爪魚人 / 礁鱗魚人 / 礁棘魚人 / 壕齒魚人 / 蒼鯊肌 伏爾 / 漲潮劍 梅武 / 落潮盾 莫武 / 薩普沙礁鱗魚人 / 薩普沙礁爪魚人 / 薩普沙礁棘魚人 / 薩普沙礁齒魚人 / 水魔鬼 涯爾 / 灘棘魚人 / 灘爪魚人 / 灘鱗魚人 / 灘齒魚人 / 浪鱗魚人 / 浪棘魚人 / 浪爪魚人 / 浪齒魚人 / 海盜船海魔兵 / 浪鱗哨兵 / 礁爪哨兵 / 礁齒哨兵 / 礁鱗護衛 / 礁爪護衛 / 礁棘護衛 / 礁齒護衛 / 二分石地灘鱗魚人 / 二分石地灘爪魚人 / 二分石地灘棘魚人 / 紅珊瑚魚人 / 魚人哨兵 / 浪爪隊長 / 浪齒哨兵 / 魚人滲透者 / 礁鱗隊長 / 礁爪隊長 / 礁齒隊長 (NpcEquip 337) | d1007e0001_top.mdl (mc 9) | reused | Y/Y/Y/Y/Y/Y | 78 | 3119 | GroupRandom / Empty |
| 礁爪魚人 / 礁鱗魚人 / 礁棘魚人 / 壕齒魚人 / 蒼鯊肌 伏爾 / 漲潮劍 梅武 / 落潮盾 莫武 / 薩普沙礁鱗魚人 / 薩普沙礁爪魚人 / 薩普沙礁棘魚人 / 薩普沙礁齒魚人 / 水魔鬼 涯爾 / 灘棘魚人 / 灘爪魚人 / 灘鱗魚人 / 灘齒魚人 / 浪鱗魚人 / 浪棘魚人 / 浪爪魚人 / 浪齒魚人 / 海盜船海魔兵 / 浪鱗哨兵 / 礁爪哨兵 / 礁齒哨兵 / 礁鱗護衛 / 礁爪護衛 / 礁棘護衛 / 礁齒護衛 / 二分石地灘鱗魚人 / 二分石地灘爪魚人 / 二分石地灘棘魚人 / 紅珊瑚魚人 / 魚人哨兵 / 浪爪隊長 / 浪齒哨兵 / 魚人滲透者 / 礁鱗隊長 / 礁爪隊長 / 礁齒隊長 (NpcEquip 341) | d1007e0001_top.mdl (mc 9) | reused | Y/Y/Y/Y/Y/Y | 78 | 3119 | GroupRandom / Empty |
| 礁爪魚人 / 礁鱗魚人 / 礁棘魚人 / 壕齒魚人 / 蒼鯊肌 伏爾 / 漲潮劍 梅武 / 落潮盾 莫武 / 薩普沙礁鱗魚人 / 薩普沙礁爪魚人 / 薩普沙礁棘魚人 / 薩普沙礁齒魚人 / 水魔鬼 涯爾 / 灘棘魚人 / 灘爪魚人 / 灘鱗魚人 / 灘齒魚人 / 浪鱗魚人 / 浪棘魚人 / 浪爪魚人 / 浪齒魚人 / 海盜船海魔兵 / 浪鱗哨兵 / 礁爪哨兵 / 礁齒哨兵 / 礁鱗護衛 / 礁爪護衛 / 礁棘護衛 / 礁齒護衛 / 二分石地灘鱗魚人 / 二分石地灘爪魚人 / 二分石地灘棘魚人 / 紅珊瑚魚人 / 魚人哨兵 / 浪爪隊長 / 浪齒哨兵 / 魚人滲透者 / 礁鱗隊長 / 礁爪隊長 / 礁齒隊長 (NpcEquip 339) | d1007e0001_top.mdl (mc 9) | reused | Y/Y/Y/Y/Y/Y | 78 | 3119 | GroupRandom / Empty |
| 礁爪魚人 / 礁鱗魚人 / 礁棘魚人 / 壕齒魚人 / 蒼鯊肌 伏爾 / 漲潮劍 梅武 / 落潮盾 莫武 / 薩普沙礁鱗魚人 / 薩普沙礁爪魚人 / 薩普沙礁棘魚人 / 薩普沙礁齒魚人 / 水魔鬼 涯爾 / 灘棘魚人 / 灘爪魚人 / 灘鱗魚人 / 灘齒魚人 / 浪鱗魚人 / 浪棘魚人 / 浪爪魚人 / 浪齒魚人 / 海盜船海魔兵 / 浪鱗哨兵 / 礁爪哨兵 / 礁齒哨兵 / 礁鱗護衛 / 礁爪護衛 / 礁棘護衛 / 礁齒護衛 / 二分石地灘鱗魚人 / 二分石地灘爪魚人 / 二分石地灘棘魚人 / 紅珊瑚魚人 / 魚人哨兵 / 浪爪隊長 / 浪齒哨兵 / 魚人滲透者 / 礁鱗隊長 / 礁爪隊長 / 礁齒隊長 (NpcEquip 340) | d1007e0001_top.mdl (mc 9) | reused | Y/Y/Y/Y/Y/Y | 78 | 3119 | GroupRandom / Empty |
| 礁爪魚人 / 礁鱗魚人 / 礁棘魚人 / 壕齒魚人 / 蒼鯊肌 伏爾 / 漲潮劍 梅武 / 落潮盾 莫武 / 薩普沙礁鱗魚人 / 薩普沙礁爪魚人 / 薩普沙礁棘魚人 / 薩普沙礁齒魚人 / 水魔鬼 涯爾 / 灘棘魚人 / 灘爪魚人 / 灘鱗魚人 / 灘齒魚人 / 浪鱗魚人 / 浪棘魚人 / 浪爪魚人 / 浪齒魚人 / 海盜船海魔兵 / 浪鱗哨兵 / 礁爪哨兵 / 礁齒哨兵 / 礁鱗護衛 / 礁爪護衛 / 礁棘護衛 / 礁齒護衛 / 二分石地灘鱗魚人 / 二分石地灘爪魚人 / 二分石地灘棘魚人 / 紅珊瑚魚人 / 魚人哨兵 / 浪爪隊長 / 浪齒哨兵 / 魚人滲透者 / 礁鱗隊長 / 礁爪隊長 / 礁齒隊長 (NpcEquip 752) | d1007e0001_top.mdl (mc 9) | reused | Y/Y/Y/Y/Y/Y | 78 | 3119 | GroupRandom / Empty |
| 亡者的嘆息 (NpcEquip 416) | d1015e0001_top.mdl (mc 17) | reused | Y/Y/Y/Y/Y/Y | 78 | 3017 | GroupRandom / Empty |
| 禿鷲 / 牲畜暴君 | m0007b0001.mdl (mc 39) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3050 | GroupRandom / Empty |
| 胡鷲 | m0007b0001.mdl@v0003 (mc 41) | reused (built in f1f2) | Y/Y/Y/-/Y/Y | 78 | 3050 | GroupRandom / Empty |
| 妖紅花 | m0009b0001.mdl (mc 48) | reused (built in f1f1) | Y/Y/Y/Y/Y/Y | 78 | 3024 | GroupRandom / Empty |
| 巴羅梅茲 | m0009b0001.mdl@v0002 (mc 49) | reused (built in f1f2) | Y/Y/Y/Y/Y/Y | 78 | 3024 | GroupRandom / Empty |
| 帕崔帕坦豹 | m0017b0002.mdl (mc 69) | built here | Y/Y/Y/Y/Y/Y | 78 | 3029 | GroupRandom / Empty |
| 螢火蟲 | m0020b0001.mdl (mc 78) | reused (built in w1f3) | Y/Y/Y/-/Y/Y | 78 | 3048 | GroupRandom / Empty |
| 離子電 | m0020b0001.mdl@v0003 (mc 80) | reused (built in f1f4) | Y/Y/Y/-/Y/Y | 78 | 3048 | GroupRandom / Empty |
| 黃昏蝙蝠 | m0025b0001.mdl (mc 98) | reused (built in w1f2) | Y/Y/Y/-/Y/Y | 78 | 3053 | GroupRandom / Empty |
| 炬光炸彈 | m0026b0001.mdl (mc 100) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3051 | GroupRandom / Empty |
| 小丑魔蛋精 | m0028b0003.mdl (mc 120) | reused (built in w1f3) | Y/Y/Y/Y/Y/Y | 78 | 3045 | GroupRandom / Empty |
| 跳蜥 | m0032b0001.mdl (mc 130) | reused (built in s1f1) | Y/Y/Y/-/Y/Y | 78 | 3001 | GroupRandom / Empty |
| 六爪長老 | m0038b0001.mdl (mc 148) | reused (built in s1f1) | Y/Y/Y/Y/Y/Y | 78 | 3010 | GroupRandom / Empty |
| 飢餓利螯陸蟹 | m0038b0001.mdl@v0002 (mc 149) | reused (built in s1f3) | Y/Y/Y/Y/Y/Y | 78 | 3010 | GroupRandom / Empty |
| 鈍口螈 | m0039b0001.mdl (mc 151) | reused (built in w1f3) | Y/Y/Y/Y/Y/Y | 78 | 3046 | GroupRandom / Empty |
| 羅斯利特鵜鶘 | m0040b0001.mdl@v0004 (mc 157) | reused (built in w1f3) | Y/Y/Y/Y/Y/Y | 78 | 3102 | GroupRandom / Empty |
| 狂野黑豺 | m0041b0001.mdl@v0002 (mc 160) | reused (built in w1f1) | Y/Y/Y/Y/Y/Y | - | 3013 | GroupRandom / Empty |
| 壞血野狗 | m0041b0004.mdl (mc 164) | built here | Y/Y/Y/Y/Y/Y | 78 | 3013 | GroupRandom / Empty |
| 渡渡鳥 / 暴食格特魯德 | m0044b0001.mdl (mc 173) | reused (built in s1f2) | Y/Y/Y/Y/Y/Y | - | 3018 | GroupRandom / Empty |
| 胖渡渡鳥 | m0044b0001.mdl@v0002 (mc 174) | built here | Y/Y/Y/Y/Y/Y | - | 3018 | GroupRandom / Empty |
| 薩普沙水龍蜥 / 碎浪水龍蜥 / 大蹼水龍蜥 | m0046b0003.mdl (mc 182) | built here | Y/Y/Y/Y/Y/Y | 78 | 3020 | GroupRandom / Empty |
| 亡魂 | m0080b0001.mdl@v0002 (mc 265) | reused existing scene (clips per its own log) | n/a | - | 3054 | GroupRandom / Empty |
| 海蜂水母 | m0084b0002.mdl (mc 280) | reused (built in s1f2) | Y/Y/Y/Y/Y/Y | 78 | 3057 | GroupRandom / Empty |
| 陰溝鼴鼠 | m0085b0001.mdl (mc 282) | reused (built in w1f2) | Y/Y/Y/Y/Y/Y | 78 | 3042 | GroupRandom / Empty |
| 針鼴 | m0085b0002.mdl (mc 283) | reused (built in w1f3) | Y/Y/Y/Y/Y/Y | 78 | 3042 | GroupRandom / Empty |
| 月影陸魚 / 薩普沙陸魚 | m0134b0001.mdl (mc 356) | reused (built in w1f3) | Y/Y/Y/-/Y/Y | 78 | 3174 | GroupRandom / Empty |
| 月影烏菊石 | m0142b0001.mdl (mc 364) | reused (built in w1f1) | Y/Y/Y/-/Y/Y | - | 3181 | GroupRandom / Empty |
| 螳螂殺手 / 凶殘螳螂 | m0148b0001.mdl (mc 374) | built here | Y/Y/Y/-/Y/Y | 78 | 3187 | GroupRandom / Empty |
| 螳螂帝王 / 螳螂惡魔 | m0148b0002.mdl (mc 376) | reused (built in s1f3) | Y/Y/Y/-/Y/Y | 78 | 3187 | GroupRandom / Empty |
| 雷元精 | m0153b0001.mdl@v0004 (mc 384) | built here | Y/Y/Y/-/Y/Y | 78 | 3111 | Empty / Empty |
| 水元精 | m0153b0001.mdl@v0005 (mc 385) | built here | Y/Y/Y/-/Y/Y | 78 | 3112 | Empty / Empty |
| 雷光 | m9993b0001.mdl (mc 520) | failed | Y/-/Y/Y/Y/Y | - | 3363 | Empty / Empty |
| 尤彌爾弩砲 / 新鮮尤彌爾弩砲 / 強化尤彌爾弩砲 | m0201b0001.mdl (mc 679) | failed | Y/-/-/-/Y/Y | - | 3417 | Empty / Empty |
| 洋蔥王子 | m0088b0002.mdl (mc 757) | built here | Y/Y/Y/Y/Y/Y | 78 | 3075 | GroupRandom / Empty |
| 茄子騎士 | m0088b0003.mdl (mc 758) | built here | Y/Y/Y/Y/Y/Y | 78 | 3075 | GroupRandom / Empty |
| 蒜頭明星 | m0088b0004.mdl (mc 759) | built here | Y/Y/Y/Y/Y/Y | 78 | 3075 | GroupRandom / Empty |
| 番茄國王 | m0088b0005.mdl (mc 760) | built here | Y/Y/Y/Y/Y/Y | 78 | 3075 | GroupRandom / Empty |
| 曼德拉王后 | m0088b0006.mdl (mc 761) | built here | Y/Y/Y/Y/Y/Y | 78 | 3075 | GroupRandom / Empty |

### Batch 2 findings (2026-12-05, updated after the follow-up)

- **Fixes to `w1f1/convert.py`** (shared converter; w1f1 outputs unchanged): the bridge gets the IMC material id (minimum 1) instead of the model variant (m0026 v4); the bridge runs from its own folder (ShaderHelpers opens `./Resources/DB/shader_info.db` relatively); `evidence.json` dependencies without `path` are tolerated; `MONSTER_BRIDGE_DLL` env var selects a different bridge dll.
- **AssetBridge fixes** (`tools/engine_route/AssetBridge/NativeMaterialAdapter.cs`): (1) a texture slot whose path is empty or starts `_EMPTY_SAMPLER` is skipped, no file lookup (m0020 v1-3, m0153 v3-5); (2) the framework shader mapper is probed with one sample pixel, and on NullReference/ArgumentException/IndexOutOfRange/InvalidOperation a recorded fallback is used (diffuse and normal passthrough, roughness 0.6, metalness 0, occlusion 1) with `mapperFallback` written into the material evidence (m0027b0002, whose mapper dereferences a missing colorset row). Built with `work/engine_route/dotnet10/dotnet.exe build -c Release -o state/side-bridge-build`. Byte-identity check on m0030b0001 v1 with the old and new bridge: every output file is identical (glTF, textures, material maps) except `evidence.json`, which gains the new `mapperFallback: null` field. All previously failed bridge models (m0027b0002, m0020 v1-3, m0153 v3-5) now convert with the new dll via `MONSTER_BRIDGE_DLL`.
- **Binary swap done at 03:52:45 (2026-12-05).** An earlier attempt (03:48) failed because the territory bake held the dll. A later single-file copy of `AssetBridge.dll` (and `.pdb`) from `state/side-bridge-build/` into `bin/Release/net10.0/` succeeded, verified with cmp. The old dll is backed up as `state/AssetBridge.dll.pre-emptysampler`. A bridge process started before 03:52:45 keeps the old code until it exits.
- **Remaining failures.** m0186 雪人 (mc 617), m0185 毒瑚菌/大號/特大號 (mc 616), m0201 尤彌爾弩砲 (mc 679, ballista), m9994 紅腹蜂巢大門 (mc 476, gate): the only exported clip `cbbm_id0` has zero bone motion and no other clip resolves. By name rows these read as stationary objects (a gate, a ballista, a fungus); the snowman m0186 is the doubtful one, so no other clips are claimed. Partial clip sets: m0166 黑色惡魔 (no attack/death), m9993 雷光 (no attack), m0111 惡毒幼苗 (no move; a sprout, plausibly stationary).
- **d1012 (盧恩族搗亂者, mc 14, NpcEquip 360):** the NpcEquip main-hand and off-hand columns are 0 (no weapon, so no weapon class can be derived). The index holds no `resident` PAP of any class for `d1012/animation/*`; only `bt_common` emote and event PAPs exist (a0001) plus facial `f0000` PAPs. Probed `bt_common`, `bt_swd_sld`, `bt_2sw_emp`, `bt_2ax_emp`, `bt_bow_emp`, `bt_stf_emp`, `bt_gnb_emp`, `bt_2kt_emp`, `bt_dgr_emp`, `bt_hmm_emp`, `bt_clw_emp`, `bt_cls_emp` resident idle/demihuman/attack/battle/move: none exist. d1012 therefore has no combat clips in the local data; remains unresolved (a possible borrow from another demihuman skeleton is not verified).
- **Skeletons m0002/m0013 (EID layout):** recorded only.
- **Demihumans.** attack/hit/death/move exist (sources in the section header; sword-and-shield class assumed for d1001-d1009, d1015 and others that have a resident `bt_swd_sld`). Giants d1009 v5 NpcEquip 356/357/358 rebuilt with all six roles (`w1f1/d1009e0001-v0005-npcequip35x`, `report-demihuman-retry.json`, `enemies-demihuman-retry.json`; `w1f1/enemies.json` unchanged). Goblin d1004 NpcEquip 632 reused from `s1f1/d1004e0001-v0001-npcequip632` (full clip set). Weapons not attached.
- **Additive hit clip `cbba_add_dmg_f`.** XAT exposes neither the Havok blend hint nor a delta flag. Empirically the tagfile binding header byte is 0x4e for the hit clip in 140 of 140 logged models and 0x0e for the other 279 logged clips (no exceptions), and the hit clip has one track fewer (54 vs 55 on m0014). Byte to blend-hint mapping unproven. 32 w1f1 logs predate the capture.
- **Sound.** Per model SE pack and entry 13/17/27/28 types are in `report.json` `sound`; banks decode into `state/conversion-cache/enemies/audio-banks*`.
- **Stills (rendered 2026-12-05 with other Godot sessions running; images only, no timing).** `capture_monsters.gd` per territory into `evidence/territories/<bg>/monsters/` (idle, attack, hit, death, plus move for demihumans; 4-5 PNG per scene, `capture-results.json`, and `sheet-N.png` contact sheets of idle/attack/death/move). Counts above. Reviewed by eye: every model built in its own territory folder (all contact sheets, the hit pose ignored). Findings:
  - Textured, correct-colour, plausible poses for all monsters and demihumans shown, including newly converted m0026 v4 (orange pumpkin), m0027b0002 (star-topped tree, baked with the recorded mapper fallback: diffuse colours look right, specular/roughness are generic) and all d1001/d1002/d1003/d1007/d1008/d1015 builds; no exploded poses or missing parts seen.
  - **m0153 (元精, v3/v4/v5) renders as a flat bright-green unit cube** and **m0020 (螢火蟲/螢光蟲/沼火/妖火/離子電, v1-3) as a black cube filling the frame**. The meshes really are placeholders (m0153: 24 vertices / 12 triangles, 256 px flat green diffuse; m0020: 51 vertices / 21 triangles, 4 px black textures; bounds 1 m). They are not conversion errors; the visible look presumably comes from effects/VFX that are not bound. Not a presentable model as is.
  - **Framing crops:** m0028 (all variants: tall black furry creature) idle frame is cut at the top, so it reads as upside-down; m0016 (white imp with long tail) are clipped at the top edge; m0085 attack is tiny (probably a curled or distant pose). The camera frames from posed bone origins and misses long ears/tails/wings; the model data is not suspected.
  - m0134 (dragon-headed eel) shows only a head and fins, no body, in all three poses; unverified whether the model is head-only.
  - Death poses lie on the side as expected; the hit pose was skipped as agreed.
  - Scale was not judged (each shot is auto-framed to the model).
- **Disk use:** `territory-monsters` 3.7 GB total (per-territory sizes above), `state/side-bridge-build` about 60 MB, stills under `evidence/territories/<bg>/monsters/`. Nothing here is verified in the client; no presentation is complete. The territory-monsters folders are not yet in the client's EncounterView lookup list.

## Batch 2026-12-05 (third)

| Territory | groups | points | floor pass | hunting log rows / found / location agrees |
|---|---|---|---|---|
| 138 s1f4 | 155 | 574 | 571/574 | 53 / 50 / not recorded here |
| 146 w1f4 | 163 | 638 | 636/638 | 66 / 59 / 59 |
| 139 s1f5 | 58 | 188 | 188/188 | 27 / 19 / 18 |
| 155 r1f1 | 139 | 528 | 526/528 | 69 / 66 / 64 |
| 147 w1f5 | 43 | 131 | 131/131 | 8 / 7 / 7 |
| 156 l1f1 | 68 | 244 | 243/244 | 45 / 43 / 43 |

- `check_enemy_names.py` after these builds: 1,569 names checked, 0 issues (the second batch reported 14 FATE and quest rows with empty names; the count is now 0 for this run, cause not investigated).
- Not done: model conversion, client spawning, activity radius, respawn timing.

## Batch 2026-12-05 (fourth, main-story order)

Placement reference is the pinned Sapphire `bnpcs` dataset (commit 620aed1), which only contains ARR bg ids. Territories with no row of that dataset exit `build_spawns.py` with exit 1 and "No placement reference ... HTTP Error 404"; that is the expected gap, confirmed against the pinned repository listing, not a tool failure.

| Territory | groups | points | floor pass |
|---|---|---|---|
| 331 r1fa | 5 | 8 | 8/8 |
| 1053 w1d5 | 58 | 112 | 108/112 |
| 180 s1f6 | 95 | 365 | 360/365 |
| 1042 r1d1 | 14 | 74 | 67/74 |
| 1043 w1d4 | 64 | 180 | 169/180 |

- No reference (gap, no spawn file written): 205 f1e5, 351 l1e1, 198 s1e4, 395 r1e2, 204 f1e4, 136 s1h1 (housing), the inns 177/178/179, and every Heavensward id (418, 419, 433, 397, 401, 398, 400, 428, 478, 399, 463, 402) and 636 l1e3. Heavensward monster placement needs another source (the Level sheet BNpc rows are already counted by the Level gate, but they are not grouped into encounters here).
- Shared bgs: spawns were built for the id named in the table. 1044/1048/1052 (w1d5) and 1047 (r1fa) have their own territory ids and were not run separately.
- `check_enemy_names.py` after these builds: 1,813 names checked, 0 issues.
- Not done: model conversion, client spawning, activity radius, respawn timing.
