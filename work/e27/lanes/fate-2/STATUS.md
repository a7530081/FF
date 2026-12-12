# fate-2 (危命任務: Thanalan 140/141/145/146/147, Coerthas Central Highlands 155, Mor Dhona 156) - status

Patch lane. Nothing in the main tree was changed. Deliverable: `fate-2-0001.patch` (3 NEW files, all under `data/original-client/e27-fate-2/`),
lane tools `build_fate2.py` (regenerates the data from sources) and `make_patch.py`. No runtime code in this lane, so there is no HOOKS.md and nothing to register.

## Result
| Item | Count |
|---|---|
| FATE rows resolved to a territory range (name, level, range centre/size, layer) | 182 (140: 22, 141: 21, 145: 27, 146: 34, 147: 18, 155: 42, 156: 18) |
| monster binding grade A (legacy-layer monster also observed for that Fate id, all points within 2x range radius) | 44 |
| grade B (legacy layer only, INFERRED, within 2x radius, nothing to cross-check) | 72 |
| grade M (observed names only, no placement) | 8 |
| grade C (no usable binding: no evidence 27, conflict 5, out of range/other) | 58 |
| rows with empty TC Name (461, 636, 640), excluded | 3 |
| rows sharing one range with another row (seasonal / special variants, e.g. 星芒祭, 巨型尋蛋趣, 黑色惡魔, 雷光降世, 救世神的活祭) | 24 |
| `FATE_nnn` EventRange objects in these territories with no Fate row pointing at them | 2 (w1f2 FATE_019 #4104686, w1f4 FATE_010 #4106752) |
| goal / duration / rewards / packets | all OPEN, every entry `open:false` |

Everything is closed: `register.json` has `enabled:false`, `openFates:[]`. Nothing was run in the client.

## Overlap with other lanes
- `c5-sys-fates` (data `e27-sys-fates/fates-2x.json`, host `FateSession.cs`, switch OF_E27_FATES): 151 Mappy-observed Fate ids in 17 spawn territories; 71 of my 182 are in it. Its OPEN item "Fate.Location = LGB instance id, not a Level row; resolve through the layout index (M3)" is solved here: see key finding. Its catalogue is still the right place for the per-kill session rules; this lane only adds range + layer-bound monsters. The two data files do not collide (different folders). No other lane defines FATEs (c5-sys-hunts/leves/open-levequest are different systems).

## Key finding (MEASURED)
`Fate.Location` (EXH col 9, e.g. 121 -> 3841494) is the `InstanceId` of an **EventRange** object in the territory's `planevent.lgb`, inside a layer named `FATE_nnn`
(e.g. Fate 345 -> 4098811 -> w1f1 planevent layer `FATE_006` id 86870, centre (-158.14, 39.93, 357.93), scale 50x30x1, TriggerBoxShapeCylinder).
`check_fate2.py` re-reads sheet and layer files: all 182 Location ids found with equal layer, layerId and centre. 167 distinct ranges for 182 rows.
Some layers also carry a `FateRange` object (37 in all ARR territories; 12 of my rows) with `FateLayoutLabelId`, recorded verbatim in `position.fateRangeMarkersInLayer`; its meaning is not decoded (OPEN).

## Per-entry data (`fates.json`)
territory (type, bg, place name), name and description (verbatim TC sheet text; SeString line-break bytes replaced by `\n`), TC level min/max, Rule / FateRuleEx / TypeToDoValue / EventItem columns (labels only),
range centre, scale, shape, yaw, radius, layer, layer id, range instance id, monsters (BNpcName id + TC name read from the BNpcName sheet, BNpcBase, level, count, points with distance to the range centre),
Mappy-observed monsters, binding grade and reason, `sharedRangeWithFateIds`, seasonal flags, rewards/objectives = OPEN.

## Evidence labels
- MEASURED: Fate sheet rows (`work/world-evidence-pack/v2/FFXIV_TW_7_3_Official_Client_Audit/client_tables/sheets/fate_tc.jsonl.gz`, 2051 rows, sha in fates.json; names equal the sheet, 3 empty); columns by EXH index, labels cross-read from the TC candidate CSV header (`.../rewards_scripts/sources/tw_candidate_tables/Fate.csv`, repo thewakingsands/ffxiv-datamining-tc 8adc04c, key column shifts the index by one; the labels are community, not official). Range objects: `state/conversion-cache/territories/<bg>/scene/layers/planevent.json` (SceneBridge parse of the installed planevent.lgb, sha per file in fates.json; read only). Monster names: BNpcName TC sheet, checked per row by the checker.
- MEASURED (inherited): docs/original-client-spawns.md:68 "Sapphire group id equals client layer id (names too)" for these maps.
- INFERRED: monsters of a FATE = Sapphire legacy layer of the same `FATE_nnn` name (tier legacy_layout_candidate, README targets 3.3, not verified for 7.3). Contradicted for 5 rows (grade C, "conflict": 447, 483, 553, 638, 641 - legacy layer shows a different monster than the Mappy observation) and out of range for others, so layer names alone are not proof.
- INFERRED: range radius = scale.x / 2 (cylinder). Scale 1 = 1 m diameter is an assumption.
- OBSERVATION: Mappy fate id -> BNpcName pairs (community, no version).
- OPEN: Rule values (1: 146, 4: 18, 2: 9, 3: 7, 5: 2 rows; community says kill / collect / boss / defend-type, not verified), TypeToDoValue (mostly 0,0,0; 8,0,0 for 12 rows; 1,0,0 for 9; 9,10,0 for 2), goal counts, durations, boss BNpcName, rewards, FATE EXP.
  Rewards: no ARR-level source. ParamGrow has no FATE column; the only local EXP table is the 400-cell Global matrix for levels 80-99 (`v3-rules/research_continuation/stats_rewards/FATE_EXPERIENCE_LOOKUP_MODEL.json`, not 7.3-verified, out of scope).
- OPEN: 505, 506 (傳說的魔獸/受傷的魔獸 - 凶惡巨獸, level 50-70, Coerthas) are not plain ARR FATEs; not designed here.

## Rules-side design (no code)
1. Trigger: the player enters the `position` cylinder (centre, radius) of an eligible Fate row while the row's monsters are up; server starts a session keyed by fateId (reuse `c5-sys-fates` FateSession: Start/Running/Succeeded/Failed, event counted once, settle once per actor).
2. Eligibility: only rows with `open:true` after a human decision, grade A first, then B; C and `excluded` never. Seasonal/shared-range rows stay out of the base set until the shared range is split by a rule (INFERRED from names).
3. Monsters: spawn only rows bound to a BNpcName via grade A/B points; names verbatim from the BNpcName sheet; wave modifiers go in encounter metadata (AGENTS rule). Run `tools/job_audit/check_enemy_names.py` after wiring.
4. Level: TC min/max is available; level sync / solo scaling not defined (OPEN, owner decision).
5. Rewards/goal/time limit: must come from a verified source before any row is opened; shortest measurement is to read the client script `game_script/fate/fatedirector.luab` (logical path exists in the TC index, build 2026.11.05, `client_lua/tw_7_3_2026_11_05/logical_path_resolution_additional.jsonl`, raw sha 34f923ac...; not decoded in this lane) and the wiki detail page of 5-10 sample FATEs.

## Packets (no runtime code; do our packet docs know them?)
| Need | Known in our docs? |
|---|---|
| FATE start / progress / end / list (client FateManager) | NO. `data/original-client/opcodes-tc-7.3.json` has no FATE name; no packet doc has one. |
| ObjectSpawn fate id (+0x24 u16) for monsters/NPCs of a FATE | YES (docs/original-client-event-packets.md:126; `event_packets.py` writes `fate=`), meaning of non-zero value unverified. |
| ClientTrigger 1009 OpenSharedFATEWindow | named in docs/original-client-features.md:105 (community); effect unknown, answer expectation "ignore, check no hang" (features.md:234). |
| Map marker for FATE (icons from Fate cols 16/17: Icon{Objective}, Icon{Map}) | not implemented (features.md:200 UNTESTED). |
| Code | Confirmed: `grep -ril fate src` finds nothing; only tools (spawn builders, lgb_probe, check_enemy_names) mention FATE layers. Server has no FATE, no hunting log. |
Shortest live measurement: standing in a FATE range in the unmodified client against our server cannot show anything (no packet); instead dump the handler for FateManager in the client (FFXIVClientStructs `FateContext` is a REFERENCE in the evidence pack) to find the opcode and field offsets.

## What I ran
- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/fate-2/build_fate2.py` (reads only) -> 182 entries, problems 0.
- `... data/original-client/e27-fate-2/check_fate2.py <repo root>` (from the stage copy and from a scratch `git init` + applied patch) -> 182 fates, 182 range markers re-found, problems 0.
- `git apply --check work/e27/lanes/fate-2/fate-2-0001.patch` from the repo root -> OK. Scratch (`/tmp`, deleted): applied with `core.autocrlf=false`, the three files are byte-identical to stage.
- Not run: any .NET build, any suite, the game, any listener. No client behaviour is claimed.

## Owner decisions (conservative default taken)
- Include seasonal/event variants? Default: no (rows listed, flagged by shared range).
- Companions in FATEs, level sync, rewards: default none (same as c5-sys-fates).
