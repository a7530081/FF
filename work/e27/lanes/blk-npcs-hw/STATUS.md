# blk-npcs-hw STATUS (2026-12-12, repo HEAD 54c880c4 plus the live working tree)

Blocker lane for the x-hw-1..4 lanes: NPC placement tables, zone lines and aetherytes for the Heavensward territories they list as unserved.
Tags: MEASURED = read from a file/sheet and re-checked by `check.py`; INFERRED = rule or reading; OPEN = unknown. Nothing here was seen in the client.

## What the patch adds (0001-e27-blk-npcs-hw.patch, 27 NEW files, modifies nothing; sha256 b45b64bb...e4739)
- 19 x `data/original-client/npcs/<T>.json` (schema original-client-npcs/1, same keys as 418.json): 397 398 399 400 401 402 419 428 433 455 456 460 462 463 478 507 513 569 636.
- `data/original-client/e27-blk-npcs-hw/` zone-lines.json (26 lines, 13 bgs incl. r2t1 for 418), aetherytes.json (21 rows), register.json (one row per listed territory), unblocks.json.
- `tools/original-client/e27_blk_npcs_hw/` build_blk_npcs_hw.py, check.py, test_check.py, make_patch.py.
- Every path is absent at HEAD and in the working tree (check.py runs `git ls-tree HEAD`); `git apply --check` from the repo root: OK; applied in a scratch `git init` dir outside the repo: check.py 0 problems, test_check.py 0 failures.

## Generator chain (the existing ones, run through text-patched copies; nothing written into the repo by the final run)
1. `tools/territory/npcs/build_npcs.py` (territory-npcs/2026-12-05.1) -> bg source files. Patches (asserted, one occurrence each): output dir and schema-expansion dir to scratch; extra bg->territory entries; `m["markers"]["chairMarkers"]` -> `.get("chairMarkers", [])` (a2f1, a2f2, d2f2, l1e3 markers.json have no chairMarkers key, the original raised KeyError). MEASURED: regenerated r2t2 source is byte-identical (sha256 f0233371...) to work/lane-world-data/build/npc-src/r2t2.json, so the chain is deterministic.
2. `work/lane-world-data/tools/build_npcs_world.py` (the generator of 418.json) -> original-client-npcs/1. Patches: output/build dirs to scratch, schema expansion to scratch, source-path helper for scratch, a `DROPPED` counter (markers dropped as not a member, previously uncounted), and a new mode `canonical`: a multi-territory bg gives its first TerritoryType every marker of the bg plus the bg's aetherytes and event objects, exactly like the 2.0 files made by work/lane-events/tools/build_enpc_data.py (130.json has territoryTypes [130,182,...] and 260 NPCs). `single` = bg holds one TerritoryType (428, 433, 463, 478, 636). Mode `level` (only markers whose Level row has Territory=T) is used for sibling ids on a cached bg (455).
3. Stage 2b (this lane, same rule as the lane-world-data promoted/level-only branch): territories with no marker cache get Level-sheet type 8 (NPC) and type 45 (EObj) rows, name from ENpcResident / EObjName, appearance and handlers from the same ENpcBase when any bg source holds it (else `appearance: null`, recorded in counts.appearanceMissing).
4. Zone lines / aetherytes: logic of tools/original-client/travel/build_travel_data.py (ARR only: `bg/ffxiv/` and `t in ARR`), here for the non-ARR bgs; NEW supplement files, the ARR files are not touched.
- Side effect of the exploratory runs before the final one: the first two probe runs of build_npcs.py rewrote byte-identical yml files in tools/territory/npcs/schemas_expanded (mtime only; `git status` clean for tools/, data/, work/lane-world-data, work/lane-travel). Later runs redirect it to scratch.

## Per-territory result (MEASURED from the generated files; names = ENpcResident verbatim)
| T | place (PlaceName) | bg | mode | NPC rows (standing / quest-gated) | source markers -> skipped (reason) | aetherytes / eobjs |
|---|---|---|---|---|---|---|
| 397 | 庫爾札斯西部高地 | r2f1 | canonical | 300 (32 / 265; 137 of the rows are Level-row-only promotions) | 512 -> 215 (202 unnamed, 13 quest layer without link) | 1 / 144 |
| 398 | 德拉瓦尼亞山麓地 | d2f1 | canonical | 331 (43 / 286) | 449 -> 120 | 2 / 273 |
| 399 | 德拉瓦尼亞河谷地 | d2f2 | canonical | 185 (12 / 165) | 227 -> 50 | 0 / 118 |
| 400 | 德拉瓦尼亞雲海 | d2f3 | canonical | 378 (37 / 335) | 517 -> 145 | 2 / 239 |
| 401 | 阿巴拉提亞雲海 | a2f1 | canonical | 255 (39 / 211) | 375 -> 125 | 2 / 204 |
| 402 | 魔大陸阿濟茲拉 | a2f2 | canonical | 153 (21 / 114) | 183 -> 48 | 1 / 85 |
| 419 | 伊修加爾德上層 | r2t2 | canonical | 293 (55 / 234) | 417 -> 128 | 5 / 46 |
| 428 | 神殿騎士團總騎士長室 | r2e3 | single | 10 (0 / 9) | 10 -> 1 | 0 / 1 |
| 433 | 福爾唐伯爵府 | r2e4 | single | 45 (1 / 41) | 45 -> 3 | 0 / 1 |
| 463 | 瑪托雅的洞穴 | d2e3 | single | 20 (7 / 11) | 22 -> 4 | 0 / 3 |
| 478 | 田園郡 | d2t1 | single | 144 (50 / 92) | 214 -> 72 | 2 / 12 |
| 636 | 歐米茄控制室 | l1e3 | single | 3 (0 / 3) | 4 -> 1 | 0 / 1 |
| 455 | 阿巴拉提亞雲海 (QB copy) | a2f1 | level | 1 standing; markers 375 of which 373 are another territory (droppedNotMember) | - | 0 / 1 |
| 456 | 決鬥裁判場 | r2e6 | level-only | 1 standing; 18 of 19 Level type 8 rows have no ENpcResident name | - | 0 / 0 |
| 460 | 日影地修練所 | w1d7 | level-only | 0 NPC; 11 EObj rows (2 named) | - | 0 / 11 |
| 462 | 供奉洞 | d2e2 | level-only | 7 standing | - | 0 / 2 |
| 507 | 魔大陸中樞 | a2e2 | level-only | 7 standing | - | 0 / 4 |
| 513 | 伊修加爾德教皇廳 | r2d2 | level-only | 1 standing | - | 0 / 9 |
| 569 | 雲廊 | r1e3 | level-only | 0 NPC; 2 EObj | - | 0 / 2 |
(`standing` + `quest-gated` + `decor` = npcs; decor is 0 everywhere. The "+N level-only" are Level type 8 rows with no marker, promoted like the 2.0 generator does; their appearance comes from the same base in a bg source: appearance block present for all rows of the 12 cached territories, null for 456/462/507/513.)
- Counting identity (checker, per file): kept + skippedByReason + droppedNotMember == markers in markers.json. MEASURED, holds for all 13 marker-based files (the 12 above and 455).

## Relation to existing files
- 419: work/lane-world-data/out/npcs/419.json (level mode, never merged; data/original-client/npcs has no 419) is a subset: its 285 instanceIds are all in this lane's 293, +8 canonical extras (3 standing, 5 quest-gated). 26 shared generic-layer NPCs with a Quest handler are `standing` here (the 2.0 rule: generic layer + handler) and `quest-gated` there (level-mode rule); the 5 aetherytes and 10 eobjs are new (level mode emitted none). Position differs in 2 level-only rows by 1e-4 (marker vs sheet rounding). INFERRED choice: canonical (2.0) semantics for field/town ids because the front spawns by territory id and the 2.0 files work that way. The integrator can pick the other file; they do not both go in.
- 418 (HEAD, level mode): 483 markers -> 311 NPCs, 57 skipped, the rest (not in a Level row of 418) are not listed anywhere. This lane does NOT touch 418; OPEN whether the 115 unlisted markers matter (not measured further).
- ARR zone-lines.json / aetherytes.json contain none of the 13 bgs (counts.bgsAlreadyInArrFile = []), so the supplements do not duplicate them.

## Territories listed by the x-hw lanes and NOT generated (register.json has one row each; layout lgb exists in the nj4h96 index, `scenes` table, 6 files per bg)
- No marker cache (state/conversion-cache/territories/<bg> absent, so build_npcs.py cannot run; converting needs SceneBridge on sqpack = a scan/convert step that is outside this lane's rules): 432 d2fa, 436 a2fa, 437 a2fb, 457 r1fc, 559 r1fe, 633 l1p1, 1064 d2d1, 1065 d2d2, 1066 r2d2, 1109 d2d3, 1110 a2d1, 1111 d2d5, 1112 d2d6, 1113 r2d3, 1114 f1da (and 456 r2e6, 460 w1d7, 462 d2e2, 507 a2e2, 513 r2d2, 569 r1e3, which only got Level-sheet tables). Their Level sheet has no type 8 rows (only type 51 = 432 436 437 559 1064-1114, or none = 633), so there is no sheet-side NPC placement either. The nj4h96 reduced scene JSON does hold EventNPC rows (planevent/planmap, type/id/pos/rot/scale/baseId only, no layerSets, no exit destinations): e.g. 456: 19, 462: 14, 513: 7 (+4), 507: 8, 633: 9, 1112: 3, 1114: 20, 460 (planmap): 26. An adapter from that JSON into the generator is possible but not built (OPEN; it would give positions without layerSets, which this repository treats as raw anyway).
- Sibling ids on a cached bg with no type 8 Level row, hence nothing to place from the sheet: 458 (r2t1, 3 type 8 rows all unnamed), 459 (a2f2), 461 (a2f1), 479 (r2f1), 485 (d2f2); 533 (r1f1), 592 (w1fa), 293 (s1fa_2) have no type 8/45 rows at all. Their markers belong to the canonical territory file (397/401/402/399/418/...).
- Not NPC-table territories: 436/437 (a2fa/a2fb, field events), duty bgs 1064-1114.

## Not done / OPEN
- Whether the front, the field authority and the client accept these files: never run (no game, no server). `data/territories/served-index.json` has no entry for 398/399/400/402 etc. (x-hw-3 STATUS section 4); an NPC file does not make a territory served. OPEN.
- layerSets are raw (as in the 2.0 files): which layer set is active for which story phase is unknown, so quest-gated rows from phase layers may over- or under-spawn. OPEN.
- 456/462/507/513 NPCs have appearance null; the front tolerance for a missing appearance block is untested (same remark as lane-world-data MERGE.md).
- `aetherytes[]` inside npcs/<T>.json is the marker list (handlerId = 0x50000|id is a REFERENCE label, as in the 2.0 files); the travel facts (teleport order, arrival positions) are in the supplements.

## Ran (all outside the repo; scratch = C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad)
- `python -I -B -X utf8 build_blk_npcs_hw.py <stage> <scratch work>` (about 10 s, read-only on D: and repo).
- `check.py <stage> --write-unblocks`, then again on the scratch tree where the patch was applied: 0 problems. `test_check.py`: 11 cases (3 clean, 8 mutations: rename, unknown policy, missing territory key, wrong territory id, shifted position, dropped NPC, gated without quest ids, missing spawn): all behave. `git apply --check`: OK. No game, server, .NET, listener or install of software.
- Codex check: work/codex/takeover2 has no blk-npcs-hw folder (x-hw-2 and x-hw-4 alternatives exist but are other lanes); nothing taken.
