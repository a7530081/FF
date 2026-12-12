# fate-1 (FATE / 危命任務, La Noscea and The Black Shroud) - status

Patch lane. Nothing in the main tree was changed. HEAD at run: 95e2d89a. No runtime code in this lane.
Deliverables: `fate-1-0001.patch` (4 NEW files under `data/original-client/e27-fate-1/`), `build_fate_1.py` (lane tool, regenerates the data; not in the patch), this file.
No HOOKS.md: the lane is data only, `register.json` has `enabled:false`, `playable:[]`.

## Overlap with another lane (read this first)
`work/e27/lanes/c5-sys-fates` (Fate catalogue `e27-sys-fates/fates-2x.json`, 151 rows, FateSession.cs, wire stub) covers the same Fate sheet.
It states that `Fate.Location` "is not a Level row ... INFERRED an LGB instance id" and that centre/radius, goal, duration, placement are OPEN.
This lane resolves that part (below) and adds description text, per-monster spawn points and the packet list. It does not touch that lane's files.
Integrator: when both land, prefer `e27-fate-1/fates.json` for position/monsters of the 10 territories and keep c5-sys-fates `FateSession.cs` as the rule host; the Fate ids are the shared key.
No other lane under work/e27/lanes defines a FATE (grep `fate` over register.json: only c5-sys-fates; STATUS.md mentions of 危命: only c5-sys-fates).

## Confirmed in code: not implemented
- `grep -ril fate src` (all .cs) -> no hit. `work/original-client-run/*.py`: only `event_packets.py` (`spawn_object(..., fate=0)` writes the u16 at ObjectSpawn +0x24). `e3_exp.py` (NpcSpawn builder) contains no "fate".
- `docs/original-client-features.md:200,219,234,293`: FATE markers UNTESTED, FATE window "ignore". `docs/gap-ledger.md` N07: FATE spawn layouts "not local" (now partly superseded by the measurement below).

## Result
| Item | Count |
|---|---|
| FATE entries (name, territory, position, level, description, ClassJobLevel range) | 207 (La Noscea 103: 134:18 135:12 137:20 138:25 139:13 180:15; Black Shroud 104: 148:26 152:32 153:29 154:17) |
| of those with at least one placed BNpc (BNpcName-bound, has spawn points). NOT a count of playable or resolved FATEs: the field is `bnpcs`, every `role` is OPEN (allies, gates, crates and farmers are bound too, e.g. 222, 249, 278, 332 place only the guard 黃衫隊陸戰兵) | 139 (La Noscea 79, Black Shroud 60) |
| entries with no BNpc (37) or no BNpc spawn point (31) | 68 |
| entries with a placed BNpc AND a further observation-only BNpc (enemy possibly unplaced) | 25 |
| FATE rows sharing one EventRange (variants such as 668-671, 679-682, 233/238) | 21 entries |
| `FATE_ODIN_nn` layers (Fate 196-207, all named 上古鬥神——奧汀, one per Black Shroud site) | 12 (inside the 207) |
| excluded: event/collaboration layers (FATE_EASTER_*, NEWYEAR_*, Firefall_*, DQX, FFXI, XMAS, HAMLET, NEWYEAR_2016_06 ...) | 65, listed with reason in `seasonalExcluded` |
| orphan numbered layers (EventRange on a FATE_nnn layer whose InstanceId is no Fate.Location) | 9, listed, OPEN |
| distinct BNpcName ids bound | 222; 3 BNpc rows have an empty BNpcName and stay unbound |
| community-observed fate ids (observedFateRows) of the 10 territories missing from catalogue/excluded list | 0 (`observedNotCatalogued` empty) |
| c5-sys-fates rows observed in these territories | 80, all present here (in `fates` or `seasonalExcluded`) |
| entries opened for play | 0 (resolved = 207 located and named, 0 playable) |

## Evidence
MEASURED
- Fate.Location -> planevent EventRange. `Fate_0_tc` column 9 (EXH index; sheet export `.../client_tables/sheets/fate_tc.jsonl.gz`, row values[9]) equals the `InstanceId` of an `EventRange` marker in the installed client's `planevent.lgb` (cached SceneBridge output `state/conversion-cache/territories/<bg>/scene/markers.json`, `markers.eventRanges[]`, layer `FATE_nnn`, `trigger.shape = TriggerBoxShapeCylinder`, `transform.scale`, `position`). Example: Fate 121 `遏制魔菇的生長` Location 3841494 = f1f1 planevent layer FATE_014, position [193.9778, -4.0077, -141.5535], scale [60.38, 32.38, 60.38]. Over the 10 territories: 207 entries kept, 65 excluded entries (any EventRange layer, not only FATE-prefixed, whose InstanceId is a Fate.Location), 9 orphan FATE_nnn markers. Fate.Location is in no Level row (0 of 1342 non-zero Locations in level.jsonl.gz). This closes c5-sys-fates open item M3 "centre" and also gives the territory per FATE.
- Names: every `name` is Fate sheet column 0 verbatim and occurs byte-exact in the raw `Fate_0_tc.exd` (checker, when the read-only archive path exists). Every monster `tcName` is BNpcName column 0 re-read from the sheet.
- Texts: column 1 (Description) is present for all 207; column 2 (Objective text) is non-empty for exactly the 10 entries with Rule==2 (168, 172, 180, 272, 279, 297, 562, 601, 603, 607) - all are "bring X to NPC" sentences. SeString payloads decoded: only type 0x10 (line break); the checker/ builder abort on any other. Columns 3-5 (StatusText) are empty in all 207.
- Level: columns 10/11 (ClassJobLevel / {Max}); range over the 207 is 3 .. 70.
- Rule column 7 over the 207: 1:178, 2:10, 3:3, 4:16. Columns 39/40 (the c5-sys-fates "TurnInEventItem") are 0 for all 207, so the turn-in item of the Rule==2 FATEs is not in those columns (OPEN).
- Join check by id: for all 153 entries whose layer has legacy points, the Sapphire point `groupId` (state spawns.json `points[].reference.baseInfo.groupId`) equals the client EventRange `layerId` (e.g. FATE_001 134: 89403). That is a stronger join than the layer-name equality; it ties legacy points to the layer, not to one Fate row when the EventRange is shared.
- Horizontal extent. Of 285 legacy points (non-shared layers) 237 (83%) lie within `scale[0]` of the EventRange centre and 149 (52%) within `scale[0]/2`. So `scale[0]` is the likelier circle radius, but the convention is not proven.
- Opcodes (our file `data/original-client/opcodes-tc-7.3.json`): ActorControlSelf 522 (32 B), ActorControl 921 (24 B), ActorControlTarget 791, NpcSpawn 198 (656 B), ObjectSpawn 786 (64 B), client opcode 119 (docs call it ClientTrigger). ObjectSpawn +0x24 fate u16: docs/original-client-event-packets.md:126.

INFERRED
- Layer join. The BNpc set of a FATE comes from the legacy Sapphire layout groups whose `layer` equals the client EventRange layer name (`FATE_014` ...), plus the community Mappy `observedFateRows` (fate id <-> BNpcName). Join validated by agreement: where both exist, 38 entries have observation a subset of the layer set, 25 have extra observed pairs (extra wave monsters or add-ons without a legacy point). Agreement here means set containment only; it does not prove the layer belongs to that Fate. 90 entries are layer-only, 17 observation-only. Tier of the points: `legacy_layout_candidate` (Sapphire 620aed1, README targets 3.3), not the 7.3 client.
- Objective kind: Rule==2 = gather-and-turn-in (Kawari `FateRule::Gathering`, Global build; plus the 10/10 match with Objective text above). Rule 1/3/4 meaning: unnamed everywhere (Kawari "Unk1/3/4"); kinds stay `unresolved`.
- Shared EventRange: when several Fate rows share one Location (21 entries) the layer BNpcs cannot be told apart; they are flagged `layer-shared-UNRESOLVED` unless the observation names that BNpc for this fate. 15 entries carry such a flag.
- MISMATCHES recorded in the data (they weaken the legacy join; do not hide them): 102 of 236 BNpc groups with a level (67 entries) have a level range that does not intersect the FATE's ClassJobLevel band (`levelOutsideFateBand`; legacy data targets 3.3 and FATEs may sync); 52 of 320 legacy points (27 entries) lie farther than `scale[0]` from the centre (`beyondScaleX`).

REFERENCE (never used as value)
- Kawari (`work/world-evidence-pack/v2/research_completion/combat_stats/repositories/redstrate__Kawari/source`, commit eaac3f41): FATE time limit constant 900 s (`common/game.rs:88`), max 5 FATEs active per zone instance (`:91`), FateState enum (Preparing 3, Running 4, Ending 5, Ended 7, Failed 8), the ActorControl categories and ClientTrigger commands in `packets.json`. Global-build emulator, not TC 7.3.
- Rewards: `itemCandidates` come from the community Teamcraft relation (`stats_fate_item_edges_community.jsonl.gz`, item name re-read from the Item sheet and equal in all cases); medal condition, quantity, probability UNVERIFIED. 143 of the 207 have at least one.
- EXP: the only local FATE EXP table (`stats_rewards/FATE_EXPERIENCE_LOOKUP_MODEL.json`, 400 cells) covers levels 80-99 of a Global Dawntrail test. Nothing for levels 3-70, so EXP and gil stay null.

## Rules-side design (for the host; no code here)
Single player + recruited companions, one FATE session per placed EventRange.
1. Occurrence. A FATE is available when the player stands in its territory. Start choice (random pick among entries with `openItems` cleared, as Kawari does with a pool and a cap of 5) is a design decision, OPEN until duration/goal are known. Rows sharing an EventRange (`sharedLocationWith`) are mutually exclusive variants; which one runs is OPEN (Odin 196-207: 12 sites, one Fate row each).
2. Spawn. Candidate BNpc set = `bnpcs[]` bound by BNpcName id; which of them are the enemies (versus allies, gates, crates, NPCs) is OPEN (`role`). Positions = `points[]` (position, level, wandering range raw, pop interval raw); BNpcs without points need a position source first (31 entries have none at all). Names displayed verbatim from `tcName`; wave modifiers go in encounter metadata (AGENTS rule).
3. Objective. `objectiveText` / `description` verbatim for the journal-style banner. Goal count and progress per kill/turn-in: no local column (OPEN, M2). Rule 2: a motivation NPC takes the items; NPC and item identity OPEN.
4. Level. Level sync to `level.max` on entering the cylinder is a design intent; the client Level Sync button and its packet (FateLevelSync, FateLevelSynced) are REFERENCE from Kawari comments, not observed in the TC client. Solo scaling is a design choice, default none.
5. Completion/failure. Timer duration OPEN. Companions (recruited only for content; AGENTS 2026-12-06) count as contributors with the same rules; the c5-sys-fates `FateSession` already has the once-per-actor settlement.
6. Rewards. Items: candidates only. EXP/gil/seals: none until a TC-era source is found.

## Other systems on the task line
- Hunting log: `grep -ril "MonsterNote\|HuntingLog" src work/original-client-run/*.py` -> only hits are `HuntingGround` (field travel, unrelated) and ParamGrow column names in `level_packets.py`; the hunting log (MonsterNote) is not implemented. Not part of this lane.
- Level sheet: checked only to confirm Fate.Location is not a Level row (0 of 1342). Leve sheets (BattleLeve, CraftLeve ...) were not used: levequests are a different system (lanes c5-sys-leves, open-levequest).

## Packets needed (details in `packets.json`)
| Need | Carrier | Do our docs know it? |
|---|---|---|
| FATE init / state, context, progress, level-synced, motivation NPC, collection NPC, targetable update | ActorControlSelf 522, categories 2351..2370 (Kawari) | opcode yes; categories NO (REFERENCE only, TC numbers unmeasured) |
| FATE start time + time limit | Global opcode 340 "UnkFate" | NO, no TC opcode of that name |
| FATE id on monsters | NpcSpawn 198 CommonSpawn.fate_id u16 + display flag 0x004 | opcode yes, field offset NO (our NpcSpawn builder writes none) |
| FATE id on objects | ObjectSpawn 786 +0x24 | YES, MEASURED |
| Client: start prepared FATE, entered running FATE, level sync, request FATE NPC | ClientTrigger (client opcode 119) commands 809, 812, 813, 814 | opcode yes, commands NO |
| Shared FATE window | ClientTrigger 1009 / opcode 647 | listed as ignore; not needed for single player |

## What I ran
- Scratch only (`C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/{fate1,apply}`): `git init` + `git add` + `git diff --cached` to make the patch; second scratch repo: `git apply fate-1-0001.patch` then the checker.
- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/fate-1/build_fate_1.py` -> entries 207, problems [], observedNotCatalogued 0 (output goes to `work/e27/lanes/fate-1/stage/...` inside the lane folder).
- Checker (in the patch) `FATE1_ROOT=<repo> python -I -B -X utf8 data/original-client/e27-fate-1/check_fate_1.py` (from the repo root after applying; `FATE1_ROOT` only needed outside the repo) -> `fates 207 raw exd checked markers checked 207 mutations 8 errors 0`. It re-reads Fate and BNpcName sheets and the opcode file, compares every location block (layer, layerId, position, scale) to the cached client marker when `state/` exists, and proves the mutations are rejected (8 counted in the output, plus marker position; rename, opened, invented EXP, wrong Location, duplicate, wrong BNpc name, wrong territory, register enabled, marker position).
- `git apply --check work/e27/lanes/fate-1/fate-1-0001.patch` from the repo root -> OK, writes nothing.
- Not run: any .NET build, any suite, the game, any listener. Nothing claimed about client behaviour.

## Switches
`OF_E27_FATE1` is named in `register.json` only; no code reads it. Inert until an integrator registers the catalogue and wiring.

## OPEN and the shortest live measurement
1. (top) Packet categories: read the TC ActorControlSelf (522) dispatcher for categories 2351..2370 as was done for 203/509, send FateInit + CreateFateContext + FateUpdate for one entry (suggest Fate 121, territory 148, centre known) and look at the client FATE circle, progress bar and timer. Also whether the client creates the circle from its own EventRange or needs the server.
2. Goal and duration: no local column; compare the Description/Objective of 3-4 Rule 1 entries with 灰機 Wiki detail pages (research-sources.md) for kill counts and timers before choosing any value.
3. Which BNpcs are the enemies (`role`), and BNpc placement for the 68 incomplete entries and the 15 shared-layer flags: needs a position source other than Sapphire 3.3 (the client BNpc layer is empty per docs/gap-ledger.md N07).
4. Circle radius convention (scale[0] vs scale[0]/2) and cylinder height (scale[1]).
5. Rule 2 turn-in: motivation NPC and item (columns 39/40 are 0); Rule 3/4 meaning.
6. 9 orphan numbered layers and the 64 event layers (purposes unknown).
7. EXP/gil/seal rewards for levels 3-70.
