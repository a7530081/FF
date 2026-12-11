# lane-world-data summary (offline engineering data; nothing run in a client)

Checker: `python -I -B -X utf8 tools/check_world.py` -> 0 failures (independent raw EXH/EXD reader; NPC names vs ENpcResident, BNpcName ids/names, territory keys, schema, collision bounds).

## Counts
- Item 1 opening 181/182/183: out/npcs/{181,182,183}.json = 18/13/16 NPCs, EObjs, territory entries in out/territories.json. Spawn is NOT in the data: entry = inferred POS_SEQ_1_CLOSED_RETURN_1.
- Item 2 砂之家 212: 188 NPCs (136 quest-gated, 52 decor); also 198 (12), 204 (4), 205 (22), 210 (2).
- Item 3 sibling/instance territories: 180 (135), 418 (311), 419 (285), 305/331/335/1053 and 40+ others (0-7 each); 59 territory entries total incl. the 12 not-served instance territories (entry candidates + exit links only, no served pack).
- Item 4 placements: MSQ plan 32/33 npc-placement-missing messages resolved; 29 NPC entries added via out/npcs-additions (130:2, 131:7, 134:1, 137:1, 138:1, 140:12, 146:2, 152:3, incl. 10 issuer+target NPCs and rescued test-layer levemetes 1003888/1003889); later-job/levemete NPCs 628/819/962/971/1185 as level-only files. Need-check: 742 needed (base,territory) pairs, 1 uncovered (2004932 is an EObj).
- Item 5 monsters (out/quest-kills.json, 472 entries): MSQ 93 (names: 14 sheet, 74 reference-bound, 2 candidate, 3 missing; counts 85 with / 8 without), job 327 (79 sheet, 196 ref-bound, 28 candidate, 24 missing; counts 319/8), leve 52 (all sheet-named; counts 38/14). out/spawns: 32 files, 599 Level type-9 rows with name tiers. out/bnpc-models-additions.json: 719 new BNpcBase entries of 830 checked, 0 base rows missing.
- Item 6 travel (out/travel-routes.json): 125 routes (28 airship, 15 ferry, 3 chocobo-rental, 10 lift, 52 warp NPC, 17 warp object; categories inferred); ARR cities excl. festival 133: 17 airship, 4 ferry, 3 chocobo-rental, 10 lift, 7 warp; field camps: 11 airship, 2 ferry, 17 warp, 93 chocobo stands (91 with fare targets, 9 with a placed porter/territory).

## Gaps
- Opening first-login spawn and full opening layer sets unknown; BGM file path not read (id only).
- ENpc 1034221 has no placement; 2004932 is an EObj.
- Kill names missing: 3 MSQ + 24 job; candidate-only (no id): 2+28; kill counts missing 8 MSQ, 8 job, 14 leve slots; leve spawn points missing for 14 entries.
- Sibling NPCs not attributable by Level row are omitted (instance bgs: `unattributed[]`). Test-layer shop/warp NPCs without Level rows not rescued.
- Chocobo stand -> territory known only for 9 stands; teleport fee not a sheet column; column roles of ChocoboTaxi read by position (inferred).
- Bound by reference (Sapphire 3.x capture) is reference data, not placement proof; tiers are labelled per entry.

## Baselines (tools/baselines.py, quests not entries)
- 85 job quests flagged kill-no-bnpcname: all 85 have kill entries; worst name tier per quest: 60 reference-bound, 9 candidate-2-rules, 5 candidate-1-rule, 11 missing.
- 38 MSQ kill-count-missing quests: 33 fully counted now, 5 still missing.
- 49 MSQ npc-placement-missing quests (of the 219): 48 resolved, 1 open (66060, issuer ENpc 1034221 has no placement).
- 17 levemetes outside the layout: 17/17 placed (additions + level-only files). 742 needed (npc, territory) pairs: 741 covered; the one left (2004932) is an EObj.
- "12 not-served territories" = 331 + 1036,1037,1039-1044,1046,1047,1053 (work/lane-msq/territories.md); all have a territory entry and NPC file.
## Server compatibility
- NPC files: new ids only, keys NpcTable needs verified by the checker. Spawn files (levelSheet) are NOT loadable by FieldWorld.OriginalSpawns (needs `ambient`); 180 overlaps the existing file. See MERGE.md.
