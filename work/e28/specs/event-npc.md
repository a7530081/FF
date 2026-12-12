# E28 spec: event-npc (quest NPCs that only a Level row places: 65883 法法弗諾, 66391 雅・修朵拉)

Date 2026-12-13. Written by a read-only spec writer. Nothing was built, run or played for this file. The only commands run were read-only:
- Python lookups over repository data and logs;
- the installed TC ENpcResident and EventItem sheets, read through `tools/job_audit/local_excel.read_sheet`;
- a grep of two Sapphire scripts in the reference folder (clue only).

**Labels**
- **MEASURED-live** (file:line): a line of a client trace. `B:<n>` is line n of `work/original-client-run/logs/play-1797112684-front.log` (live3 session B). B:n is the same line live3.md calls F n.
- **MEASURED-static** (file:line): code, data or a sheet, or a computation over repository data done now.
- **REFERENCE**: a clue from the reference folder (Sapphire). Never used as truth.
- **INFERRED**: the best-evidenced reading. Not seen in the client.
- **OPEN**: unknown.

Code base: the working tree at HEAD d416723e.

## 0. What the capability really is

**Where the token comes from.** The playable generator sets `event-npc` when the only placement of a quest's issuer, receiver or talk target in that territory is marked `source: level-row` in `npc-placements-e25d.json` (MEASURED-static `work/e25d/tools/build_playable_e25d.py:210-214,290-291,299-300`; `work/e25d/tools/small_gaps_e25d.py:7-9`). Exactly two ENpcs carry that mark: `placements[]` with `source == 'level-row'` in `data/original-client/quests/npc-placements-e25d.json` (MEASURED-static).

| ENpcBase | Name (ENpcResident, verbatim) | Territory | Level row | Position | Quest use |
|---|---|---|---|---|---|
| 1002027 | 法法弗諾 | 140 | 2826866 | (-255.229, 33.234, 407.295) | 65883 seq 4: hand-over target (ToDo 3) |
| 1006676 | 雅・修朵拉 | 137 | 4258769 | (559.005, 20.722, 451.142) | 66391 issuer (seq 0) and receiver (seq 255) |

**Names, re-read now from the installed sheets (MEASURED-static, `local_excel.read_sheet`):**
- ENpcResident 1006676 = 雅・修朵拉, 1002027 = 法法弗諾, 1006314 = 盛夏的舞者.
- EventItem 2000414 = 魚乾, 2000415 = 兀鷲胸肉.

**Reframing (MEASURED-static).** Neither NPC is "Level-row-only". Both are in the client's own layout. They are missing from `data/original-client/npcs/<T>.json` only because of builder filters:

| NPC | Layout record (data/territories/npcs/<bg>.json) | Why the front table lacks it |
|---|---|---|
| 雅・修朵拉 | `s1f3.json`: instance **4258769**, `bg/ffxiv/sea_s1/fld/s1f3/level/planevent.lgb/92303/4258769`, layer `QST_SubXX2`, layerSets [8], layerClass `quest`. Level row match `instanceId`, distance 0.0004 | The lane-events role test accepts only the roles `issuer`, `target` and `involved`. Her link role is `issuer+target`, so she was skipped as "quest layer without a quest link" (`work/lane-world-data/tools/build_npcs_world.py:294-316`). `npcs/137.json` counts 14 rows under `quest layer without a quest link` |
| 法法弗諾 | `w1f1.json`: instance **2826866**, `…/w1f1/level/planevent.lgb/79704/2826866`, layer `QST_ENPC_TEST2`, layerSets [32], layerClass `test`. Level row match `instanceId` | layerClass `test` is skipped. `npcs/140.json` counts 66 rows under `layer class test` |

- **Same layer as the other 66391 actors.** `QST_SubXX2` also holds 66391's other actors, and those are in `npcs/137.json` as `quest-gated [66391]` (MEASURED-static): 1006314 盛夏的舞者 4258484, 1006316 4258500, 1006317 4258521, 1006318 4258524 and 1006319 4258525.
- **Instance id = Level row id.** For both NPCs the layout instance id equals the Level row id. A click on a client-placed ENpc sends that instance id as the Talk target (§1.1).
- **The rescue rows already exist.**
  - They are in `work/lane-world-data/out/npcs-additions/{137,140}.json`. Byte-identical copies are in the blk-territories-arr stage at `work/e27/lanes/blk-territories-arr/stage/data/original-client/npcs-additions/{137,140}.json` (MEASURED-static, `cmp` equal).
  - Each row has handlers, appearance and the policy `quest-gated`. 雅・修朵拉 has questIds [66391]; 法法弗諾 has [65761, 65763, 65883].
  - INTEGRATION-MANIFEST §81 applies `blk-territories-arr.patch` (`work/e27/lanes/INTEGRATION-MANIFEST.md:721-730`), which places them in `data/original-client/npcs-additions/<T>.json`.
  - The lane's READY step 2 says the host cannot load them (`work/e27/lanes/blk-territories-arr/READY.md`). This spec closes that gap for event-npc.

**Why it fails today (MEASURED-static).**
1. A Talk 766 on the client-placed NPC arrives with target (4258769 | 1<<32) or (2826866 | 1<<32).
2. `NpcTable.resolve_target` (event_flow.py:335-346) misses because the instance is not in `by_instance`. `stn.resolve_eobj` (station_flow.py:250-271) knows only EObjs. So `base = None` (event_flow.py:814-820).
3. `_route_Quest` then fails:
   - **seq 0:** the accept SceneRun still plays, because `scene_interaction(..., base=None)` falls back to every target (event_flow.py:359). The rules op `accept {npc: None}` is then refused with `wrong-npc` because `q.IssuerNpc != npc` (src/Reimagined.Runs/RunService.Quests.cs:69).
   - **seq > 0:** `base not in who` gives `nothing to do with NPC None` (event_flow.py:1034-1043).
   - **talk, hand-over, complete:** refused with `wrong-npc` (ClientQuests.cs:543, :560, :599).
4. The generator gate keeps both quests off the offer list in any case: `unsupported_capabilities`, event_flow.py:376-380 and :404.

**So event-npc is a capability of the front placement table.** The default variant needs no packet the front does not already build. The rules host needs only the served-set entry (§4).

Among the definitions-e25d actors (issuer, receiver, `targetEnpc`) of the 521 quests in `arr-quest-status-v2.json`, these two NPCs are the only ones with no row in their territory's `npcs/<T>.json` (MEASURED-static join, computed now). After the merge in §3.2 E2 both resolve through `layout` rows. No quest of the list resolves only through the E3 fallback or the `spawn` variant.

## 1. Evidence

### 1.1 The client places quest-layer ENpcs itself and talks to them by layout instance (MEASURED-live)

- **The NPC.** 66207 guard 認真的銀胄團衛兵 1004600 sits in layer `QST_SUBWIL_025`, layerClass `quest`, policy `quest-gated [66207]` (`npcs/141.json`, instance 4092919 = 0x3e73f7).
- **The click** (first talk to this guard, the cancelled one):
  - B:38085: CT 3 select `03000000 f7733e00 01000000 …`.
  - B:38091: Talk 766 `f7733e00 01000000 9f020100 00000000`.
  - B:38092: `SCENEPROBE start kind=Talk op=766 handler=0x1029f target=0x1003e73f7 = npc 1004600`.
  - B:38093–B:38094: the EventStart 721 echo and the EventPlay.
- **No server spawn.** Session B has 0 lines `SPAWN npc`. OF_NPC_SPAWN is not among its switches (live3.md:11), and the default is off (bridge_front.py:854-857). B:1359 `EVENTS flow for territory 141: 172 placed NPCs` describes the table only.
- **Conclusion.** For an **active** quest, the client draws a quest-gated NPC of a quest layer by itself and the player clicks it by layout instance. No server packet is involved.
- **Background (earlier sessions):**
  - U1: the client places standing ENpcs itself (docs/original-client-event-packets.md:395).
  - U2: NpcSpawn kind 3 is accepted and rendered, and it exactly duplicates a client-placed NPC (docs/original-client-event-packets.md:396).

### 1.2 What is NOT measured

**雅・修朵拉 before accept (seq 0): INFERRED.**
- No session has shown an NPC of a quest-class layer while its quest was only offerable.
- Every issuer clicked live sits in a generic resident layer (MEASURED-static, npcs/141, 134 and 130): 利奧弗里克 `QST_ENPC_006`, 帕帕夏恩 `QST_ENPC_007`, 加肯特 `QST_ENPC03`, 哈蒙 `QST_ENPC_003`.
- So whether the client draws `QST_SubXX2` before 66391 is accepted is INFERRED.

**The `QST_ENPC_TEST2` layer (法法弗諾): OPEN.**
- I searched all 96 logs in work/original-client-run/logs for a CT 3 or Talk target id in any of the 127 instances of `test`-class layers (data/territories/npcs/*.json). There are 0 hits (MEASURED-static).
- Supporting clue: in 140, `QST_ENPC_TEST` / `QST_ENPC_TEST2` hold 12 named ENpcs with Quest handlers for 65758-65767 (奧斯韋爾, 伊玫, 琪琪普 …; `npcs-additions/140.json`). INFERRED: this is a live resident layer, and the upstream classifier put it in class `test` because of its name string.

**Sapphire (REFERENCE).** Neither reference-folder script spawns these NPCs from the server:
- `modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoM/THM/ClsThm050.cpp:51,114-120` only handles `ActorFafafono = 1002027` in `onTalk` at Seq4.
- `…/subquest/lanoscea_east/GaiUsb314.cpp:14-15,48`: "Start NPC / End NPC 1006676".
- Both treat the NPCs as client-layout actors (clue only).

### 1.3 Quest listener rows are (sequence, ToDo index), not a spawn window (MEASURED-static correlation; meaning INFERRED)

**The question.** `npc-placements-e25d.json questConditional[]` names two Quest-sheet listener columns `spawnAtSeq` / `despawnAtSeq`, after the schema names `ActorSpawnSeq` / `ActorDespawnSeq` (tools/territory/npcs/schemas_expanded/Quest.yml:105-106). The relevant rows are 65883 / 1002027 = (4, 3) and 66391 / 1006676 = (255, 3). The Codex audit (`work/codex/arr-base/14-event-npc/spec.md`) read them as intervals, found that neither row holds as one, and left the question OPEN.

**The test (computed now).** For every row whose second value is not 255, check whether the quest step with seq = first value has a ToDo with index = second value (definitions-e25d.json):
- **1588 of 1589 rows match.** The only miss is 66412 (255, 7); its step has ToDo [5].
- 2064 rows carry 255 in the second column and cannot be tested this way.
- 16 rows have no definition.

**Reading.**
- (4, 3) is the listener at seq 4 for ToDo 3, 將兀鷲胸肉交給法法弗諾.
- (255, 3) is the listener at seq 255 for ToDo 3, 和雅・修朵拉對話.
- The scene maps agree: `listenerRow` 6 and `listenerRow` 44 sit on exactly those interactions (data/original-client/quests/scenes/65883.json seq 4; 66391.json seq 255).

**Consequence.**
- The sheet gives the server no spawn or despawn window, which supports the client-placed design.
- The VisibleBool / ConditionBool values that the Codex audit read (65883 row 6: false/false; 66391 row 44: true/true) remain **OPEN** in meaning and are not used.

### 1.4 Codex versions compared

| Version | Content | Choice |
|---|---|---|
| `work/codex/arr-base/14-event-npc/` (spec, audit, checklist, for 2.0) | Keeps the capability OPEN. No spawn, despawn or visibility rule. Reason given: the listener values do not form intervals | Not used for the design. §1.3 explains the listener values. §0 shows the NPCs are client-layout rows that the builders filtered out, which Codex did not check. Its audit rows (quest, seq, NPC, territory, Level) match §0 exactly and are kept as a cross-check |
| `work/codex/{hw,sb,shb,ew,dt}-base/**/10-event-npc.patch` | Observation files (`tools/<exp>-quest-observations/event-npc.json`) for expansion quests 67982+, all `enabled: false` | Out of 2.0 scope. Same "no wiring" stance |
| `tools/quest-trials/event_npc.{json,py}` (Codex round2, already applied) | 3 inert rows plus an evaluator that matches a visible client instance to (quest, seq, territory, actor, Level) | Kept as the test oracle (§6, test 6). Do not enable it |

## 2. Packets (payload after the 0x10 IPC header)

### 2.1 Default mode `resolve`: no new packet

**C->S** (layouts MEASURED-live; the predicted bytes are INFERRED, computed now):

| Op | Size | Layout | Predicted bytes here |
|---|---|---|---|
| 119 ClientTrigger cmd 3 | 32 | +0 u32 3, +4 u32 layout instance, +8 u32 type 1, rest 0 (B:38085) | 法法弗諾 `03000000 72222b00 01000000 00…`; 雅・修朵拉 `03000000 d1fb4000 01000000 00…` (logged only) |
| 766 Talk | 16 | +0 u64 target (low u32 = layout instance, byte 4 = type 1), +8 u32 handler (quest id), +0xc u32 (0 for NPCs; B:38091) | 65883 at 法法弗諾: `72222b00 01000000 5b010100 00000000`. 66391 at 雅・修朵拉: `d1fb4000 01000000 57030100 00000000` |
| 486 / 710 / 702 EventReturn | 24 / 16 / 40 | +0 handler, +4 scene u16, +6 status u8 (non-zero = aborted), +7 count u8, +8 params u32[]. Quest handlers append a 2-dword tail, which is stripped (event_flow.py:859-863) | 65883 scene 8 trade confirm, in the MEASURED-live 66003 shape (live3.md:60-61): `5b010100 0800 00 06 01000000 1f861e00 01000000 …` = [1, 2000415 (0x1e861f) 兀鷲胸肉, 1]. Cancel = 710 with byte +7 = 0x02 and no params (live3.md:59) |

**S->C** (all built by existing code, event_packets.py:75-99):

| Op | Size | Layout | When |
|---|---|---|---|
| 721 EventStart | 24 | `<QIBBxxI`: target (echo of the 766 target), handler, type 1, flags 0, arg 0 | At once. Predicted for 法法弗諾: `72222b00 01000000 5b010100 01 00 0000 00000000` (24 B) |
| 502-family EventPlay | per count | target, handler, scene u16, flags u64 @+0x10, count @+0x18, params @+0x1c | Each scene of the interaction's playPlan |
| 718 UpdateQuest | 24 | slot u8, then a 16-byte entry: quest u16, seq, flags, accept job, markers, 6 var bytes @+0xa | After the accepted rules op |
| 177 EventFinish | 16 | `<IBBxxI`: handler, type, result, arg (echo) | Last |
| 792 Conditions | 16 | release | Existing, after EventFinish |

### 2.2 Mode `spawn` (fallback, default off)

The existing ENpc batch builds these packets (event_flow.py:434-455, e3_exp.py:71-96). Offsets are relative to the packet (common = +0x10).

| Op | Size | Field (packet offset) | Value |
|---|---|---|---|
| 198 NpcSpawn | 656 | +0x10 u32 target | 0xE0000000, as in both Kawari captures |
| | | +0x20 / +0x28 u64 main / off weapon | additions `appearance.main` / `off` (0 for both NPCs) |
| | | +0x40 u32 base id, +0x44 u32 name id | enpcBaseId (1002027 / 1006676) in both fields |
| | | +0x50 u32 EventId (name from ClientStructs, REFERENCE) | 0 by default; the quest id with `OF_ENPC_EVENTID=1` |
| | | +0x54 u32 owner | 0xE0000000 |
| | | +0x70 u16 ModelChara, +0x72 u16 rotation | 0 (human); `quant_rot(yaw)` |
| | | +0x7e u8 spawn index (MEASURED) | from the front allocator (lowest free) |
| | | +0x81 u8 kind, +0x82 u8 subkind (MEASURED) | 3 (EventNpc), 0 |
| | | +0x200 f32 x, y, z | additions `position` |
| | | +0x20c 10 × u32 gear | additions `appearance.gear10` |
| | | +0x242 32-byte UTF-8 name | the ENpcResident name, verbatim |
| | | +0x262 26-byte customize | additions `appearance.customize26` |
| 706 DeleteActor | 8 | `<BxxxI`: spawn index, actor id | When the spawn window closes |

- **Click target.** With a spawned copy, the click target is INFERRED to be (entity id, type 0). `resolve_target` already maps that through `table.spawned` (event_flow.py:340-341).
- **Handler (OPEN).** It is unknown whether the client attaches the quest handler to a server-spawned ENpc, that is, whether it sends 766 with handler 65883 / 66391 at all. The base id is the key the client uses for ENpcData. `OF_ENPC_EVENTID=1` writes +0x50.

## 3. Front design (work/original-client-run)

### 3.1 Switches

| Switch | Values | Play-Trial.cmd default | Meaning |
|---|---|---|---|
| `OF_QUEST_EVENT_NPC` | unset / `1` | `1` | `event-npc` joins the effective served set on both ends. It uses the plain `== "1"` map shape of eobj-interact.md §3.2 F1 / §4.1. Unset leaves today's behaviour byte for byte |
| `OF_QUEST_EVENT_NPC_MODE` | `resolve` / `spawn` (unset = `resolve`) | unset (`resolve`) | Read only when `OF_QUEST_EVENT_NPC=1`. `resolve` merges the layout-backed rescue rows into the NPC table (E2) and adds the definition fallback (E3); it adds no packet. `spawn` does everything `resolve` does, plus NpcSpawn kind 3 / DeleteActor for the event-npc rows only (E5) |
| `OF_QUEST_EVENT_NPC_ROWS` | `layout` / `all` (unset = `layout`) | unset | Selects which `npcs-additions` rows E2 merges. `layout`: only rows with `evidence.position == 'client-layout'` (`layerClassSource` `rescued` or `upstream`). `all`: also the `sheet(Level)` stubs, which have no appearance and may have a null name (in 130, 131, 148). No 521-list quest needs `all` (§0 join) |

- Read the environment on every call; never cache it.
- Play-Original.cmd sets none of these switches.

### 3.2 Hook points

**E1. Effective served set.**
- Add `'event-npc': 'OF_QUEST_EVENT_NPC'` to the `SWITCHED_CAPABILITIES` map of eobj-interact.md §3.2 F1. If that map does not exist yet, create it here in the same shape.
- Keep the literal `SUPPORTED_CAPABILITIES` (event_flow.py:376) unchanged, so the regex at `tools/claude/check_capabilities.py:20` stays valid. F9 of the eobj spec extends that checker to the maps.
- Do **not** add `event-npc` to `station_flow.CAP_TOKEN` (station_flow.py:66). The capability is served, not waived, so `waived()` (:191-196) never sees it as closed.
- Without E1, an allow-list waiver cannot open these quests either: `waived()` returns None whenever any closed token has no `CAP_TOKEN` entry.

**E2. Merge the rescue rows at table load.**
- **Where and when:** in `bridge_front._events_build`, directly after `evf.NpcTable.load(path)` (bridge_front.py:832), only with `OF_QUEST_EVENT_NPC=1`.
- **Source:** `data/original-client/npcs-additions/<terr>.json`, when the file exists (it does after the blk-territories-arr patch).
- **Rows:** append each row of `npcs[]` that passes `OF_QUEST_EVENT_NPC_ROWS` and whose `instanceId` is not already in the table. Ignore `levelOnlyNpcs`, `eobjs` and `levelOnlyEobjs`; other capabilities own them.
- **Code:** a new `NpcTable.extend(rows, why)` that updates `npcs`, `by_base` and `by_instance` the same way `__init__` does (event_flow.py:303-314), and tags each row `addedBy='event-npc'`.
- **Log:** one line, `EVENTS event-npc: +N rows from npcs-additions/<T>.json (mode <m>, rows <layout|all>)`.
- **`visible()` is unchanged.** The rows carry `spawn.policy` `quest-gated` or `standing`. Spawning stays behind OF_NPC_SPAWN (default off) or E5.

**E3. Definition fallback when the table lookup misses** (switch on only).
- **Pattern:** the same as rule 2 of `stn.resolve_eobj` (station_flow.py:262-267).
- **Rule:** the 766 handler is a quest id `q` present in the plans and the target type is 1. Look for an actor whose `levelRow` equals the low dword of the target. Search the `issuer`, the `receiver` and every step's `targetEnpc[]` of `q`.
- **On a hit:** return `('npc', {enpcBaseId, name, instanceId: oid, position, resolvedBy: 'quest q definition Level row'})`.
- **Why:** it keeps the capability working before the integrator applies the blk patch, and it covers an NPC that no additions file holds.
- **Label:** INFERRED. It relies on layout instance == Level row, which holds for both NPCs (§0).
- **Code:** a new module `event_npc.py` with `resolve_quest_actor(flow, target, handler)`, called beside `stn.resolve_eobj` at event_flow.py:815. `on_talk` already has the handler there.

**E4. Nothing else on the talk path.**
- Once `base` is the right ENpcBase id, `_route_Quest` (event_flow.py:997-1050) and the SceneRun already send the right `npc`: accept at scene_flow.py:215, hand-over at :226, complete at :235, talk at :279. The rules already check it.
- 65883 seq 4 is a `talk` interaction with playPlan [8, 9], and scene 8 has `handsOverItems` (data/original-client/quests/scenes/65883.json). It takes the existing hand-over route, which needs `OF_QUEST_ALLOW_HANDOVER=1` (event_flow.py:349-350).

**E5. `spawn` mode only.** A new `event_npc.sync(front)`.
- **Called from:**
  - `bridge_front._events_spawn`, after the OF_QUEST_EOBJ_SPAWN call (bridge_front.py:852-853);
  - every quest-update or quest-result that changes the mirror.
  - On a zone change the territory unloads, so `release_all` sends no DeleteActor; only the bookkeeping is dropped.
- **Desired set:** rows with `addedBy == 'event-npc'` (or rows found by E3) whose base is an actor of a quest `q` in the plans, where one of these holds:
  - `q` is `_available` and base == issuer;
  - `q` is active and base is in `targetEnpc` of the mirror seq;
  - `q` is active at seq 255 and base == receiver.
- **Spawning:** when a row enters the set, send NpcSpawn through `npc_spawn_payload(entry, idx, aid, event_id=q if OF_ENPC_EVENTID == '1' else 0)` (event_flow.py:434-455), using the front's `_SpawnAlloc`. Register it in `table.spawned` / `entity_of` the same way as event_flow.py:498-502.
- **Despawning:** when a spawned row leaves the set, send DeleteActor 706 and drop it from both maps.
- **Never call the general `spawn_batch` from here.** Only these rows are spawned; the U2 duplicate risk is per row.
- **TEST AID:** the existing `OF_NPC_TEST_OFFSET` (event_flow.py:441-443) can show a spawned copy beside a client-placed original.

### 3.3 State machine (per zone connection; mode `resolve`)

```
table built ──(OF_QUEST_EVENT_NPC=1)──> rows merged (E2)
766 Talk(target, handler)
  ├─ table/instance hit ──────────────────────────> base = enpcBaseId
  ├─ miss, eobj route (OF_QUEST_EOBJ) ────────────> eobj path (unchanged)
  ├─ miss, E3 definition Level row == target ─────> base = actor id
  └─ miss ────────────────────────────────────────> base None (today: scene or finish; rules refuse wrong-npc)
base set -> _route_Quest -> SceneRun (scene_flow.py:200-280):
  seq0 + _available: EventStart, EventPlay(offer) -> return [1..] -> rules accept{npc} -> accepted -> 718 seq1,
                     then the remaining plan scenes -> last return -> EventFinish(1)
  active seq, base in targetEnpc, hand-over scene: return [1,item,qty] -> rules hand-over{npc} -> accepted -> 718,
                     then the next plan scene -> return -> EventFinish(1)   (no extra talk op: handOverConfirmed)
  seq255, base == receiver: reward scene return [1,choice] -> rules complete{npc} -> 718 clear, 419, loot, 820 -> EventFinish(1)
  refusal or cancel (status != 0, or a cancelled window): EventFinish(0) + 792 (existing)
```

`spawn` mode adds a per-row cycle: absent -(desired)-> NpcSpawn sent -(no longer desired)-> DeleteActor -> absent. On a zone change the row is dropped.

## 4. Rules host (src/)

**No protocol addition.**
- The ops `accept`, `talk`, `hand-over` and `complete` already carry `npc` (QuestHost.cs:11, 96-118).
- The host checks ENpcBase ids only: RunService.Quests.cs:69 (`IssuerNpc`) and ClientQuests.cs:543, :560, :599 (`TargetNpcs`).
- No rules code reads placements.

**Effective served set.**
- Add `["event-npc"] = "OF_QUEST_EVENT_NPC"` to the `SwitchedCapabilities` map of eobj-interact.md §4.1, using its `== "1"` test.
- `Reachable` (ClientQuests.cs:116) uses `Served`.
- The literal `FrontServedCapabilities` (:105) stays unchanged.

**Side effect** (by design, and only under the switch). Quests that become Reachable lock their class actions until they are completed (RunService.cs:927-934). For event-npc that can only be 65883 (THM Lv5 class quest), and only when its other capabilities are served as well. Run the skill-lock checks with the switch on and with it off.

**Registration.**
- The quests enter through the eobj-interact I2 serve set, `data/original-client/quests/serve/<cap>.json`, merged the same way as QuestTrial.Resolve (eobj-interact.md §5).
- Admission is "every closed capability is served". Neither quest has event-npc as its only closed capability.
- So the serve-set builder must also test `OF_QUEST_EVENT_NPC` when deciding admission. Do not create a separate event-npc serve file.

## 5. Quest-definition fields and data

**Fields used as they are:**
- `issuer` / `receiver` `{enpcBaseId, territoryId, levelRow, position}`;
- `steps[].targetEnpc[]` (same keys);
- `steps[].interactions[]`;
- `capabilities`.

E3 reads `levelRow`; both records carry it.

**Placement data.**
- Source: `data/original-client/npcs-additions/{137,140}.json` from the blk-territories-arr patch (manifest §81).
- Required keys per row: `enpcBaseId`, `name`, `instanceId`, `position`, `yaw`, `spawn`, `handlers`, `appearance`, `evidence.position`.
- Do not copy the rows into `npcs/<T>.json`: that would change Play-Original with no switch.

**65883: definition source and notes for its owner.**
- Source: `definitions-e25d.json`. There is no lane file: the class-THM FINAL ships `register = []` (work/e27/lanes/class-THM/FINAL/READY.md:12,21).
- The serve-set builder must handle three points. None of them is event-npc work, but 65883 cannot finish without them.
  1. **Event-item vars (INFERRED; owner: quest-var-sync).**
     - The hand-over window lists ITEM1 2000415 兀鷲胸肉 with count `UI8BL` at seq 3/4 (MEASURED-static: `eventItemVars` in scenes/65883.json; `GetEventItems` in data/story/scenes/65883.json). If UI8BL stays 0, the window has nothing to confirm.
     - Sapphire sets UI8BL = 1 on the vulture kill and clears it after scene 9 (REFERENCE ClsThm050.cpp:139-148, 304-308).
     - UI8BH carries ITEM0 2000414 魚乾 for seq 1-3 and is cleared when seq 2 completes (REFERENCE :129-136).
  2. **Seq 2 carrier (OPEN).**
     - Seq 2 「將魚乾放在指定地點」 is an event-item use: Lua scene 2 calls `Inventory(True)`, the hooks include `IsEventItemUsable`, and Sapphire uses `onEventItem` (ClsThm050.cpp:129-136).
     - eobj-interact.md §10 Q2 lists 65883 as C1 (Talk 766).
     - Which carrier the client sends is unmeasured. The conflict is recorded here and not resolved.
  3. **Report scenes (OPEN, no switch here).**
     - Today the seq 255 report plays [11] only, and scene 10 is listed under `unusedScenes` with role `cutscene` (scenes/65883.json).
     - Lua scene 10 is `BeginCutScene / PlayCutScene CUT_CLSTHM05010` (MEASURED-static, data/story/scenes/65883.json).
     - The scene map's own `sapphireReferenceChain` is {"8": [6, 9], "10": [11]}, and Sapphire plays 10, then 11 (REFERENCE ClsThm050.cpp:90, 319-321).
     - Recommendation to the 65883 serve-record owner: playPlan [10, 11]. Adding scene 10 also adds the `cutscene` capability to the quest; it is served with OF_SCENES_NEW=1.

**66391: definition source.**
- The gap-data-3 FINAL (`work/e27/lanes/gap-data-3/FINAL/gap-data-3.patch`), which writes `data/original-client/quests/e27-gap-data-3/66391.json`. Its READY says "66391 needs eobj-interact, event-npc".
- Codex's `work/codex/takeover2/gap-data-3/` was merged into that FINAL by the lane itself, and it has no event-npc content. There is no choice to make.
- The record keeps the gates `steps [3] have no scene mapping` and `steps [2] … order-dp`. The e27 block remaps seq 2 and seq 3 (INFERRED).

**Do not edit `tools/quest-trials/event_npc.json`.** Do not flip `enabled` either: tests/ArrRound2/check.py:38 counts its 3 rows as false.

## 6. Offline tests (no client; fake connections or ephemeral loopback ports; temp save dirs)

**Front:** a new `work/original-client-run/test_event_npc.py`, plus a fast-tier entry.

1. **Switch-off identity.**
   - With `OF_QUEST_EVENT_NPC` unset, the tables for 137 and 140 have the same `npcs`, `by_instance` and `by_base` as today, and `served_capabilities()` equals the literal.
   - A synthetic Talk `d1fb4000 01000000 57030100 00000000` produces packets byte-identical to a golden recorded before the change.
2. **E2 merge.**
   - With the switch on, the 140 table gains exactly the 12 layout rows of npcs-additions/140.json, and `by_instance[2826866]` is 法法弗諾 1002027.
   - The 137 table gains 1 row (4258769 雅・修朵拉).
   - No instanceId that was already present is duplicated.
   - With `ROWS=all`, the 130 stub 1002304 (name null) is added; with `layout` it is not.
3. **Names verbatim.** Every merged row's `name` equals ENpcResident Column0 for its base, read through local_excel. Skip with a message when the install is absent.
4. **66391 accept and report.** Fake 137 flow; 66391 installed from the gap-data-3 record; mirror has 66386 complete. Order taken from SceneRun.on_return (scene_flow.py:200-280), as MEASURED-live on 65643 (live3.md:142):
   - The Talk produces EventStart (target echo 0x10040fbd1, type 1) and EventPlay scene 0.
   - The return `[1, 0, 0]` + tail produces exactly one rules message, `accept {questId 66391, npc 1006676}`, and no EventPlay yet.
   - The accepted answer produces UpdateQuest seq 1, then EventPlay scene 1. Scene 1 returns, then scene 2 plays and returns, then EventFinish(1).
   - With the mirror at seq 255, the Talk plays scene 75. Its return `[1, 0]` produces `complete {npc 1006676}`. The accepted answer gives 718 clear + 419 + 820, then EventFinish(1).
   - With the switch off, the same flow sends `npc: None` (today's refusal path).
5. **65883 seq 4 hand-over.** Mirror 65883 at seq 4, `OF_QUEST_ALLOW_HANDOVER=1`:
   - Talk `72222b00 01000000 5b010100 00000000` produces EventStart + EventPlay scene 8.
   - The 702 return `5b010100 0800 00 06 01000000 1f861e00 01000000 00000000 00000000 00000000` (+ tail) produces exactly one `hand-over {questId 65883, seq 4, npc 1002027, items [2000415]}` and no EventPlay yet.
   - The accepted answer produces UpdateQuest, then EventPlay scene 9. The scene 9 return produces EventFinish(1) with no extra `talk` op.
   - A 710 cancel (byte +7 = 0x02, no params) produces EventFinish with no rules op.
6. **E3 fallback** (no additions file present).
   - The same Talks resolve through the definition `levelRow`, and `resolvedBy` names the quest.
   - A type-0 target, or a handler of another quest, does not resolve.
   - Cross-check with the oracle `tools/quest-trials/event_npc.py evaluate()`: copy its three rows into a temp file with `enabled: true` and check that both give the same actor for each (quest, seq, territory, instance). The tracked file stays unchanged.
7. **`spawn` mode.**
   - With 66391 available, `sync` sends exactly one NpcSpawn: kind byte +0x81 = 3, subkind 0, base and name id 1006676, name bytes = 雅・修朵拉 in UTF-8, position at +0x200. No other ENpc is spawned.
   - After `accept` to seq 1, it sends one DeleteActor 706 for her spawn index. At seq 255 she is spawned again.
   - `spawn_batch` is never called. The 65883 row spawns only at seq 4.
8. **Gate.** Both quests are offered (`_available`) only when every other closed capability is served too:
   - with only `OF_QUEST_EVENT_NPC=1`: not offered;
   - also with eobj serve and event-enemies on, as the sibling specs define them (65883 also needs `OF_QUEST_ALLOW_HANDOVER=1`): offered.

**Rules** (Server.Checks or the ClientQuests tests):

9. `Served("event-npc")` is true only for `1`. `Reachable(66391)` follows the switch, given the other capabilities and the prerequisite chain.
10. `QuestAccept(66391, npc 1006676)` is accepted, and npc 0 gives `wrong-npc`. `QuestHandOver(65883, npc 1002027)` at seq 4 is accepted, and npc 1001709 gives `wrong-npc`.

**Then run:**
- `sh work/original-front-build.sh`
- `sh work/e14/run-suites.sh work/e28/w-event-npc fast`

`tools/job_audit/check_enemy_names.py` is not needed for this capability, because no spawn source changes. Run it if the 65883 serve record is built together with the event-enemies serve set.

## 7. Variants where the evidence is ambiguous

| Question | Chosen (why) | Alternative (switch value) |
|---|---|---|
| Who draws the NPC | The client, from its planevent layer. A quest-layer NPC was MEASURED-live at B:38085-38094 with 0 server spawns; Sapphire has no spawn (REFERENCE) | `OF_QUEST_EVENT_NPC_MODE=spawn` (kind 3 is MEASURED accepted; copies overlap the originals, U2) |
| How the front learns the NPC | Additions rows (layout, handlers, appearance), plus the definition Level-row fallback | `OF_QUEST_EVENT_NPC_ROWS=all` adds the Level stubs (no 2.0 list quest needs them) |
| Spawn window (spawn mode only) | Issuer while the quest is available; `targetEnpc` at the mirror seq; receiver at 255. The listener rows are (seq, ToDo), §1.3 | none (in `resolve` mode the client decides) |
| Off | `OF_QUEST_EVENT_NPC` unset: today's behaviour, byte for byte | - |

## 8. Quests it unblocks (2.0) and their definition source

The token is the only closed capability for **0** quests (capabilities.json order 24: blocks 2, no `sole`). After this capability, both quests still wait on others.

**65883 迫近之危** (Lv5, THM class quest)
- **event-npc role:** the seq 4 hand-over at 法法弗諾 in 140.
- **Definition source:** definitions-e25d.json. There is no lane file; the class-THM FINAL has register = [].
- **Still needed after event-npc:**
  - eobj-interact: the seq 2/3 objects 2001468 / 2001469; the seq 2 carrier is OPEN (§5).
  - event-enemies: 盤旋兀鷲, BNpcName 1216, at Level 4002289.
  - hand-over: `OF_QUEST_ALLOW_HANDOVER=1`.
  - quest-var-sync: the UI8BL / UI8BH event-item vars.
  - the report scene 10 decision (§5).
- **Prerequisites:** 65881 or 65882 (any); both are `playable-untested`.

**66391 永遠的海雄旅團** (Lv33, main quest in all three cities)
- **event-npc role:** 雅・修朵拉 in 137 is the issuer and the receiver.
- **Definition source:** the gap-data-3 FINAL patch, which writes e27-gap-data-3/66391.json.
- **Still needed after event-npc:**
  - eobj-interact: seq 2 三大美味 2002598, instance 4331560.
  - qty0-multi-talk: seq 3 has five targets and ToDo qty 0 (work/e28/specs/qty0-multi-talk.md §7).
  - cutscene: already served.
  - the prerequisite 66386, which waits on eobj-interact and event-enemies.

**Side effect.** The E2 merge also makes the other 12 rows of 140 and the row of 137 resolvable.
- 法法弗諾 issues 65761 and 65763; 奧斯韋爾, 伊玫 and the others issue 65758-65767. None of these is in the 521 list, and none has a plan.
- If the client offers one of them, the click now reaches `_route_Quest` with a base. It prints the existing "no plan" line and SystemLogMessage 5784 (event_flow.py:1000-1003), the same thing 66090 did live (live3.md:33).
- This is expected and is not a defect.

## 9. Live checklist lines (the implementer appends them to work/e28/live-checklist.md)

- **INFERRED event-npc 66391 (`OF_QUEST_EVENT_NPC=1`).**
  - Where: in 137 at (559.0, 20.7, 451.1), after 66386 is done.
  - Look for: 雅・修朵拉 stands there with the MSQ marker before accept.
  - Click her: the log should show Talk 766 `d1fb4000 01000000 57030100`, and the accept should be taken (no `wrong-npc`).
  - If she is missing: try `OF_QUEST_EVENT_NPC_MODE=spawn`, with `OF_NPC_TEST_OFFSET=1.5` to spot a duplicate.
- **INFERRED event-npc 65883 (`OF_QUEST_EVENT_NPC=1`).**
  - Where: in 140 at (-255.2, 33.2, 407.3), at seq 3 and seq 4.
  - Look for: whether 法法弗諾 is drawn.
  - At seq 4, his click should open the hand-over window with 兀鷲胸肉 ×1.
  - If he is missing at seq 4: try `OF_QUEST_EVENT_NPC_MODE=spawn`.
  - If the window is empty: the cause is UI8BL (quest-var-sync), not this switch.
- **OPEN, spawn mode only.**
  - Does a click on a server-spawned 雅・修朵拉 send Talk 766 with handler 0x10357 at all (target type 0)?
  - If nothing is sent: also try `OF_ENPC_EVENTID=1`.

Play-Trial.cmd line (one line; delete it to turn the capability off):

```
if not defined OF_QUEST_EVENT_NPC set OF_QUEST_EVENT_NPC=1
```

## 10. OPEN

1. Whether the client draws `QST_SubXX2` before accept, and whether it draws `QST_ENPC_TEST2` at all (§1.2).
2. What the listener values VisibleBool / ConditionBool mean (§1.3). They are not used here.
3. Whether the client attaches quest handlers to a server-spawned ENpc (`spawn` mode).
4. The 65883 seq 2 carrier: event-item use or Talk 766 (§5). This conflicts with eobj-interact.md §10 Q2.
5. The 65883 report order, [10, 11] or [11] (§5, for the definition owner).
6. Whether the client keeps 雅・修朵拉 visible from seq 1 to seq 3. Nothing in `resolve` mode depends on it.
