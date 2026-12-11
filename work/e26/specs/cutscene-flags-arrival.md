# cutscene-flags-arrival

switch: OF_QUEST_SCENE_FLAGS (part A: unset/0 off, 1 = cutscene scenes, 2 = also reference-backed non-cutscene scenes; acts only with OF_SCENES_NEW=1) and OF_OPENING_EXIT=1 (part B: requires OF_OPENING=1; scene 50 also requires OF_SCENES_NEW=1)

# Spec: (A) per-scene quest cutscene flags, (B) opening exit at measured arrival points after the scene

Read-only investigation of the working tree (Codex layers 05-16 applied, uncommitted). Nothing was edited, built or run except short read-only Python. Labels: MEASURED-static (file:line), INFERRED, OPEN (needs the client).

---
## A. Per-scene cutscene flags

### A1. Goal
Replace the single global flag (`OF_QUEST_CUTSCENE_FLAGS`, 0 or 0xC01) with a per-(quest, scene) table, behind a new default-off switch, without touching `scene_flow.py`.

### A2. Evidence
- MEASURED-static: the flag is chosen in one place. `work/original-client-run/event_flow.py:548-552` (`cutscene_flags()`, whitelist 0 / 0xC01) feeds `event_flow.py:626` (`sf.SceneRun(..., cutscene_flags=cutscene_flags())`).
- MEASURED-static: `scene_flow.py:139,143,159` already accepts a per-scene dict `scene_flags` that takes precedence (`flags = self.scene_flags.get(scene, self.cutscene_flags if sd['isCutscene'] else 0)`), but `event_flow.py:626` never passes it. So `scene_flow.py` needs no edit.
- MEASURED-static: the flat (non-SceneRun) path sends `flags=0` (`event_flow.py:939,958`, `:690`). Quests with the `cutscene` capability are offered only when SceneDocs are attached, i.e. `OF_SCENES_NEW=1` (`event_flow.py:388-390`). The table therefore only has effect with `OF_SCENES_NEW=1`.
- MEASURED-static: nothing at runtime reads `suggestedSceneFlags` (3073 = 0xC01 in every scenes doc); only the builders write it (`work/lane-scenes/build_scenes.py:287`, `work/e25c/tools/scene_event_order.py:374`).
- MEASURED-static: bit names to values for TC 7.3 come from the local exe copy (`work/e26/ref/cutscene.md` section 3; tools `work/e26/ref/tools/cutscene_sceneflags_peek.py`, `_peek2.py`). FADE_OUT 0x2, CONDITION_CUTSCENE 0x400, HIDE_UI 0x800, HIDE_HOTBAR 0x2000, DISABLE_SKIP 0x80000, SET_BASE 0xF8400EFB, SET_EOBJ_BASE 0xF8400EF3.
- MEASURED-static: scene numbers, `isCutscene`, cutscene ids and `hasFade` come from `data/original-client/quests/scenes/<quest>.json` (client Lua).
- **No per-scene flag value is measured on TC.** Which flags the server sends is not in client data. The only per-scene source is the project's local copy of Sapphire 3.3 scripts: `work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized/sapphire_quest_methods_all.jsonl` (439 quests, commit 620aed10, `official_tw_7_3_rule: False`). Every value below is INFERRED; only the name-to-bit conversion is measured.
- Counts (computed this session): 29 quests in `playable.json` carry capability `cutscene`; 30 quests have an `isCutscene` scene (the extra one is 66079, which has cutscene scene 4 at seq 2 but no `cutscene` capability). Total 36 cutscene scenes: 11 have a Sapphire script value, 25 have no script.

### A3. Table content (inline; regenerate with the recipe in A5)
Source tags: `ref-sapphire-3.3` = flag names from the local Sapphire jsonl, converted with the TC exe values (INFERRED). `ref-majority-default` = no script for that quest; 0xC02 is the value Sapphire uses on 10 of the 11 scripted cutscene scenes here and about 250 of 272 overall per cutscene.md (INFERRED, weaker).

Cutscene scenes (class `cutscene`), 36 rows as quest/scene (cutscene ids) = value:
- ref-sapphire-3.3: 65575/4 (29) = 0x2C02 (FADE_OUT|HIDE_HOTBAR|CONDITION_CUTSCENE|HIDE_UI); 66130/4 (188) = 0xC02; 66079/4 (134,56,135) = 0xC02; 66045/2 (80) = 0xC02; 66045/4 (81,161) = 0xC02; 66219/1 (220) = 0xC02; 66219/4 (391) = 0xC02; 66049/1 (150) = 0xC02; 66052/1 (97) = 0xC02; 66489/1 (251) = 0xC02; 66056/4 (109-112) = 0xC02.
- ref-majority-default, all 0xC02: 66220/1, 66220/4, 66221/1, 66221/4, 66711/1, 66711/8, 69412/2, 66725/2, 69418/17, 66896/2, 66899/4, 66978/6, 69420/3, 66982/3, 66984/6, 66989/2, 66989/14, 65590/8, 69422/1, 69423/5, 65622/9, 69424/9, 65908/4, 65961/1, 65964/1.
- Not reachable today (MEASURED-static, `event_flow.py:352-353`: an interaction with a `fadeOutWithoutFadeIn` scene never becomes a SceneRun): 66056/4, 66989/14, 69418/17. Keep the rows, mark `reachable: false`.

Non-cutscene scenes where Sapphire uses CONDITION_CUTSCENE (class `other`; applied only with the second switch value, see A4):
- Among the 29 capability quests plus 66079: 66130/1 = 0x80C02 (adds DISABLE_SKIP); 66079/1 = 0xC02; 66079/6 = 0xC02; 66052/2 = 0xC02.
- Opening second quests (relevant to part B): 66104/2, /8, /50 = 0xC02; 66105/2, /8, /50 = 0xC02; 66106/2, /8 = 0xC02; 65621/5, /50 = 0xC02; 65659/50 = 0xC02; 65660/5, /50 = 0xC02; 65644/1, /3, /7 = 0xC02.
- Other playable quests seen with the same pattern: 65638/2, 65789/1, 65821/1, 65880/2, 65988/2, 65989/2 = 0x80C02; 65998/2, 65712/1, 65982/100, 66261/4, 66293/3, 66319/1, 66347/5, 66347/90, 66460/6, 66474/6, 66511/3, 66514/3, 66520/2, 66573/2, 66620/1 = 0xC02.
- Observation (MEASURED-static correlation, INFERRED meaning): every one of these non-cutscene rows has `hasFade: true` in the TC scene doc.
- Keep out of the applied set, tagged `ref-literal-or-composite`: 65575/1 (`DISABLE_SKIP|HIDE_HOTBAR|SET_BASE`; 0xF8482EFB with TC's SET_BASE, but a 3.3 composite imports bits the script never named), 65621/1 and /100 (literal `0x0EFB`), 65659 and 65660 rows using `SET_EOBJ_BASE`, and 65660/4 (two conflicting calls).
- For the other scripted non-cutscene scenes Sapphire mostly uses HIDE_HOTBAR 0x2000 (34 rows) or NONE. Record them as information only; never apply.

### A4. Exact changes
New switch: **`OF_QUEST_SCENE_FLAGS`**. Unset or `0` = off: the hook passes `scene_flags=None`, so every EventPlay is byte-identical to today and `OF_QUEST_CUTSCENE_FLAGS` behaves as before. `1` = apply rows of class `cutscene` only. `2` = also apply class `other` rows tagged `ref-sapphire-3.3`. Rows tagged `ref-literal-or-composite` or `reachable: false` are never applied.

1. NEW data file `data/original-client/quests/scene-flags.json`: schema, the exe-measured name table, and rows `{quest, scene, class, value, names, source, label: "INFERRED", cutscenes, hasFade, reachable}`.
2. NEW generator `tools/original-client/quests/build_scene_flags.py` (recipe in A5).
3. NEW loader `work/original-client-run/scene_flag_table.py`: `mode()` reads the env on each call (never cached at import); `for_interaction(quest_id, interaction)` returns `None` when the mode is 0, the file is missing or unreadable, or no row matches; otherwise `{scene: value}` for the scenes of that interaction.
4. HOOK (one hunk) in `work/original-client-run/event_flow.py`: a guarded `try: import scene_flag_table as sft / except ImportError: sft = None` next to the existing `scene_flow` import (about line 46), and in `EventFlow._scene_begin` (line 626) add the argument `scene_flags=(sft.for_interaction(s.ctx['quest'], it) if sft else None)`.
5. Do not change `cutscene_flags()` or its whitelist: `test_codex_cutscene.py:29-33` asserts other values are rejected.
6. No edit to `scene_flow.py`, `ClientQuests.cs`, `test_event_flow.py` or `test_scene_flow.py`.

Optional, separate and not required for the switch: `work/original-client-run/event_packets.py:36-38` `SCENE_FLAGS` could be completed from the exe table (comment currently says REFERENCE Kawari). The loader can carry its own name table instead, so leave it out of this change.

### A5. Regeneration recipe
For each quest in `playable.json` with a scenes doc: read the Sapphire methods of that `quest_id` from the local jsonl; take calls `playQuestScene(player, getId(), <scene>, <flags>, ...)`; resolve `<scene>` when numeric or through `data/story/scenes/<quest>.json` `defines` (e.g. `SEQ_0_ACTOR0_LQ` = 50); drop the row when the symbol is unresolved or two calls disagree; convert names with the exe table; tag literals and composites separately. For `isCutscene` scenes with no script write 0xC02 with tag `ref-majority-default`.

### A6. New checks (new file `work/original-client-run/test_scene_flag_table.py`)
- Switch unset: `for_interaction` is None for every interaction; for all 36 cutscene scenes the EventPlay payload from `_scene_begin` equals the payload produced today (compare against `ep.event_play(..., flags=cutscene_flags())`).
- Mode 1: 65575/4 sends 0x2C02; 66130/4 sends 0xC02; 66130/1 still sends 0; a talk scene of a non-listed quest sends 0.
- Mode 2: 66130/1 sends 0x80C02.
- Every applied value is a subset of the exe-measured single bits; no applied row carries `ref-literal-or-composite`.
- Coverage: every `isCutscene` scene of every `playable.json` quest has a row; the 66079 capability mismatch is reported, not failed.
- Missing or corrupt file: returns None and does not raise.
- `OF_QUEST_CUTSCENE_FLAGS=0xC01` with the new switch off still sends 0xC01 (unchanged).

### A7. Risks
- All values are 3.3 reference, never accepted by the TC client. FADE_OUT (0x2) is new compared with the 0xC01 candidate; on scenes without a later FadeIn the screen may stay black after EventFinish (E24 precedent).
- World pause and watchdog key on `isCutscene`, not on flags (`event_flow.py:699-713`, `bridge_front.py:837-850`). Mode 2 puts CONDITION_CUTSCENE on scenes with no world pause and no long watchdog.
- A Conditions 792 sent during a 0x400 scene rebuilds the server bits without condition 35 (`bridge_front.py:800-817`; cutscene.md item 9 says `COND_HELD_MASK` lacks that bit). Out of scope here; listed for live observation.
- The table only acts with `OF_SCENES_NEW=1`.

---
## B. Opening: arrival points and moving after the scene

### B1. Goal
With a new default-off switch, leaving the opening territory (a) happens after the accept interaction's EventFinish instead of at quest-op accept, (b) plays scene 50 after the offer scene for Ul'dah and Gridania, and (c) arrives at the quest's own PopRange instead of the player's current coordinates.

### B2. Evidence
- MEASURED-static, current behaviour: `src/Reimagined.OriginalFront/Program.cs:723-727` emits the quest-result and immediately calls `OpeningExitOnAccept` (`:2365-2375`), which calls `ArriveTravel(city, townFeet.X, townFeet.Y, townFeet.Z, townFacing, "opening exit")`, i.e. the same coordinates in the city. `OpeningRules.ExitCity` (`OpeningData.cs:56-61`) picks the quest by issuer and receiver territory. Login repair uses the same point (`Program.cs:2350-2356`).
- MEASURED-static, why it does not collide today: the accept interaction of 66104/5/6 and 65621/65659/65660 plays scene 0 only (`playable.json` step 0 `playPlan` = [0]; scenes doc seq 0 the same). The front sends accept when the offer scene returns 1 (`scene_flow.py:208-212`); the quest-result releases the held EventFinish (`event_flow.py:666-680`); the `zone` message follows.
- MEASURED-static, why adding scene 50 alone would break: on a `zone` message the front sets `zoning`, deletes actors and calls `_events_reset()`, which drops the event flow without sending EventFinish (`bridge_front.py:4252-4263`, `:913-914`). A move at accept time would cut off a playing scene 50 and leave its event unclosed.
- MEASURED-static: scene 50 is unreachable today. It sits in a seq 1 interaction of the opening-zone issuer (actor 1003988 or 1001140, confidence `join`, role `accepted`), but step 1's `targetEnpc` does not contain that NPC, so `_route_Quest` drops it (`event_flow.py:946-955`).
- MEASURED-static: `data/story/scenes/66104.json`, 66105, 66106 define `SEQ_0_ACTOR0_LQ=50`, `TERRITORYTYPE0=130`, `POPRANGE0=4110794`; 65621, 65659, 65660 define `SEQ_0_ACTOR0_LQ=50`, `TERRITORYTYPE0=132`, `POPRANGE0=2280858`. 65644 has no such defines.
- MEASURED-static: scene 50 of 66104 runs FadeIn ... FadeOut, WaitForFade, LookAt, Wait, QuestAccepted, HowTo, return. It ends faded out. The scenes doc says `fadeOutWithoutFadeIn: false` only because a FadeIn exists earlier in the same scene (classifier gap in the builder). So the screen is expected to be black between EventFinish and the zone-in.
- MEASURED-static, PopRange positions (`state/conversion-cache/territories/<bg>/scene/markers.json`, also `data/original-client/territories-supplement.json:359,1315,3083`):
  - 4110794: w1t1, layer `QST_ENPC_001`, layerSets [10], (22.201, 7.000, -82.878), 4.2 m from Momodi.
  - 2280858: f1t1, layer `LVD_zone_01`, layerSets [21], (28.854, -8.000, 115.084), 5.1 m from Mother Miounne.
  - 4127823: s1t1, layer `QST_ManSea002_001`, layerSets [1], (14.826, 40.145, -4.458), 5.7 m from Baderon. It is the only instance on layer id 89364. 65644's nativeId is `ManSea002_00108`.
  - In s1t1 the opening-only layers (`EVT_OP_ONLY_ENPC`, `EVT_OP_ONLY_BOX`) use layer sets 32 and 21; 4127823 is in set 1.
- MEASURED-static: no new extraction is needed. `Territories.ReadMap` (`src/Reimagined.Server/Territories.cs:286-292`) loads every PopRange of the pack into `Maps[territory].Pops` keyed by InstanceId, with position and matrix-derived facing; the test aid already uses `pop.Position` and `pop.Facing` (`Program.cs:2010-2013`). The opening map shares the city's Pops (`Territories.cs:231-232`).
- INFERRED: "the server moves to POPRANGE0 after scene 50 returns". The defines are referenced by no scene step, so they are server constants; Sapphire 3.3 does scene 0 then scene 50 then a territory change, but without a PopRange (opening.md section 4).
- INFERRED: 4127823 is Limsa's arrival point. The layer name ties it to ManSea002 and the layer set suggests the city side, but nothing says which step uses it or that it is used on accept. Sapphire has no zone change for ManSea002 (opening.md A13).

### B3. Exact changes
New switch: **`OF_OPENING_EXIT=1`**, read by front and host, effective only with `OF_OPENING=1`; scene 50 additionally needs `OF_SCENES_NEW=1` (the live steps already set it). Do not reuse `OF_OPENING`: the existing self-test block at `Program.cs:3933` asserts "quest-result, then one zone" at accept time and must stay untouched. With the new switch off, both sides are byte-identical to commit 04f6a82 behaviour.

Data
1. NEW `data/original-client/opening/exits.json`, built by NEW `tools/original-client/opening/build_opening_exits.py` from `data/story/scenes/<quest>.json` defines. Rows: `{quest, openingTerritory, cityTerritory, popRange, afterAcceptScene, label, source}`. Ids only: no coordinates and no facing in the file (PopRange 4127823 has rotation [pi, 1.2349, pi], so yaw is not `rotation[1]`; the host must resolve position and facing from `Maps[city].Pops[id]`).
   - 66104, 66105, 66106: 182 to 130, popRange 4110794, afterAcceptScene 50.
   - 65621, 65659, 65660: 183 to 132, popRange 2280858, afterAcceptScene 50.
   - 65644: 181 to 128, popRange 4127823 with `label: "INFERRED candidate (layer QST_ManSea002_001)"`, no afterAcceptScene (scene 1 is already in its accept plan). 65645 is not in `playable.json`; add it when it becomes playable.

Rules host (.NET)
2. NEW `src/Reimagined.OriginalFront/OpeningExit.cs`: `OpeningExitData.Load(projectRoot, issues)`, `SwitchOn` (env `OF_OPENING_EXIT`), and `Resolve(questId, city, territories)` returning position and facing from `territories.Maps[city].Pops[popRange]`, or null when the row or the PopRange is missing (the caller then falls back to the same-point rule). No field is added to `QuestDef` (`ClientQuests.cs` stays untouched).
3. HOOKS in `src/Reimagined.OriginalFront/Program.cs`:
   - field next to `openingOn` (line 100): `openingExitOn = openingOn && OpeningExitData.SwitchOn`, a nullable `pendingOpeningExit` (quest id, city), and the loaded rows.
   - line 727: when `openingExitOn`, store the pending exit after an accepted accept if `OpeningRules.ExitCity` gives a city (same test as today), and log it; otherwise call `OpeningExitOnAccept` exactly as now.
   - command switch near line 845 (next to `scene on` / `scene off`): new case `opening exit ready`. If a pending exit exists and the character is still in that opening territory (`territory` is in `territories.OpeningCities` and not in a field), call `ArriveTravel(city, pop.X, pop.Y, pop.Z, pop.Facing, "opening exit")`, falling back to `townFeet` and `townFacing` when `Resolve` is null; then clear the pending exit. With no pending exit the command is a no-op.
   - `OpeningSelect` login repair (`:2350-2356`): when `openingExitOn`, save the resolved PopRange point instead of `at with { TerritoryId = city }`. This is the never-stuck fallback when the front never reports (disconnect, aborted scene).
   - `ZoneChanged` or `SelectCharacter`: clear `pendingOpeningExit`.

Front (Python)
4. NEW `work/original-client-run/opening_exit.py`:
   - `on()`: `OF_OPENING=1` and `OF_OPENING_EXIT=1`, read per call.
   - `augment(quest_id, interaction, docs)`: when on, the quest has `afterAcceptScene`, and the interaction is the seq 0 offer, return a copy whose `scenes` gains the scene-50 record taken from the quest's scenes doc (the seq 1 `join` interaction) and whose `playPlan` gains `{scene: 50, playAfter: 0, when: {returnIndex: 0, op: '==', value: 1}}`. This is the same shape 65644 already has (scene 1 after scene 0 when return[0] == 1). Otherwise return the interaction object unchanged. The data files generated by Codex's builders are not edited.
   - `after_step(step)`: when on, return the command name `opening exit ready` if `step.finished` contains a handler that is a quest id listed in `exits.json`; otherwise None.
5. HOOKS:
   - `event_flow.py` `_scene_begin` (line 623-626, the same hunk as A): `it = oex.augment(s.ctx['quest'], it, self.scene_docs) if oex else it` before building the SceneRun. Existing behaviour then carries the sequence: the offer return queues the accept, the EventPlay of scene 50 is held until the rules accept (`event_flow.py:641-653`), and a refusal ends the event with result 0.
   - `bridge_front.py` `_events_apply`, after the packets and the conditions release (after line 848): `if oex is not None: name = oex.after_step(step); if name: self.link.send(type='command', name=name)`. The EventFinish is on the wire before the host sends `zone`.
6. No change to `scene_flow.py`, `ClientQuests.cs`, `playable.json`, the scenes docs or `test_event_flow.py`.

Sequence with the switch on (Ul'dah): Talk, EventStart, EventPlay 0; return [1], quest-op accept; quest-result (UpdateQuest), EventPlay 50; return; EventFinish and 792; front sends `opening exit ready`; host `ArriveTravel(130, PopRange 4110794)`; `zone`; PrepareZoning and InitZone. Without `OF_SCENES_NEW=1` the flat path plays scene 0 only (`event_flow.py:939`); `after_step` still fires after that EventFinish, so the move is deferred and uses the PopRange point, just without scene 50.

Scene 50 flag: the reference value is 0xC02 (INFERRED). It is a non-cutscene row in part A's table, sent only with `OF_QUEST_SCENE_FLAGS=2`. The two switches are independent; compare live.

InitZone pop_range: `bridge_front.py:4278` passes 0 to `p_init_zone`; `travel_flow.py:81-99` supports `pop_range`. Leave it at 0 in this change (OPEN whether the client needs it); a later step can add `popRange` to the `zone` message.

### B4. Local lookups still to do for Limsa (existing tools and caches only)
- Level sheet territory column for rows 4127823, 4110794 and 2280858, if such rows exist: `tools/story/build_opening_flow.py:52-56` resolves Level rows through its `level` dict (`rows("Level")`, territory in column 10). This tells whether each point is recorded under the city or the opening TerritoryType. I did not locate the sheet cache itself.
- Which layer-set index belongs to TerritoryType 128 and which to 181. The cache does not evaluate layer sets (`docs/gap-ledger.md:29`, T03); look for an lvb or layer-set table among the existing territory tools.
- `data/story/scenes/65644.json` and 65645: confirmed no `POPRANGE` or `TERRITORYTYPE` define; check the Lua hooks for any territory-change or PopRange call that could use 4127823.
- 65643 `POPRANGE0=4127803` (elevator point inside 181) is a different point and not an exit.

### B5. New checks
- NEW `work/original-client-run/test_opening_exit.py`:
  - switch off: `augment` returns the same object, `after_step` returns None, and the packet list of a 66104 accept equals today's;
  - switch on with SceneDocs: 66104 accept yields EventPlay 0; after return [1] a quest-op accept and no EventPlay 50 until the quest-result; then EventPlay 50; after its return exactly one EventFinish; `after_step` returns the command only for that final step;
  - decline (return [0]): no scene 50, no command;
  - rules refusal: EventFinish result 0, no command;
  - 65644 plan unchanged (0 then 1);
  - a non-opening quest: no command.
- NEW `src/Reimagined.OriginalFront/OpeningExitChecks.cs` with a static `Run(...)` called by one added line in the self-test after the existing E26-opening block (do not alter that block):
  - `OF_OPENING_EXIT` unset: existing assertions unchanged;
  - set: accept emits quest-result and no `zone`; `opening exit ready` emits exactly one `zone` to 130 at (22.201, 7.000, -82.878) with the Pops facing; a second command is a no-op;
  - same for 132 at (28.854, -8.000, 115.084);
  - relog with a pending exit enters the city at the PopRange point;
  - a missing PopRange id falls back to the same-point move;
  - the command while already in the city does nothing.
- Generator check in `build_opening_exits.py --check`: every popRange id exists in `markers.json` of the city's bg pack; defines match the file.

### B6. Risks
- Front and host must both have the switch. If only the host has it, the move never happens until relog (login repair). If only the front has it, the host moves at accept time and receives an unknown command; confirm the `command` default branch ignores unknown names before relying on that.
- If scene 50 never returns (client abort, status non-zero, hard limit), the event finishes with result 0; `after_step` still fires because the handler is in `step.finished`. Decide whether an aborted scene should still move; the proposal moves, because the quest is already accepted and the screen is faded out.
- Scene 50 ends faded out: any delay between EventFinish and InitZone is a black screen.
- Limsa's point is a candidate; the row is labelled and the same-point rule is the fallback if the id is removed from the file.
- The augment copies a scene record from a `join`-confidence interaction; scene 50's place after scene 0 rests on the define name `SEQ_0_ACTOR0_LQ` and the Sapphire order, not on a TC measurement.

## files_to_touch
- D:/Download/remake/work/original-client-run/event_flow.py (guarded imports near line 46; EventFlow._scene_begin line 623-626: augment the interaction and pass scene_flags=)
- D:/Download/remake/work/original-client-run/bridge_front.py (_events_apply, after line 848: send 'opening exit ready' when opening_exit.after_step(step) says so)
- D:/Download/remake/src/Reimagined.OriginalFront/Program.cs (fields near line 100; line 727 defer instead of OpeningExitOnAccept when the new switch is on; new command case near line 845; OpeningSelect login repair near 2350-2356; clear pending in ZoneChanged/SelectCharacter; one line in the self-test calling OpeningExitChecks.Run)

## new_files
- D:/Download/remake/data/original-client/quests/scene-flags.json
- D:/Download/remake/tools/original-client/quests/build_scene_flags.py
- D:/Download/remake/work/original-client-run/scene_flag_table.py
- D:/Download/remake/work/original-client-run/test_scene_flag_table.py
- D:/Download/remake/data/original-client/opening/exits.json
- D:/Download/remake/tools/original-client/opening/build_opening_exits.py
- D:/Download/remake/work/original-client-run/opening_exit.py
- D:/Download/remake/work/original-client-run/test_opening_exit.py
- D:/Download/remake/src/Reimagined.OriginalFront/OpeningExit.cs
- D:/Download/remake/src/Reimagined.OriginalFront/OpeningExitChecks.cs

## live_observations
- A: on one cutscene scene (e.g. 66130 scene 4, cutscene 188) compare OF_QUEST_SCENE_FLAGS off vs 1 (0xC02): does the cutscene play, is the UI hidden, can the character move or act, can it be skipped, EventReturn status and elapsed time, and is the screen normal afterwards (watch for staying black because of FADE_OUT).
- A: 65575 scene 4 with 0x2C02: same observations, plus whether the hotbar is hidden.
- A: mode 2 on 66130 scene 1 (0x80C02): does the talk scene still play and return normally, and is skipping disabled.
- A: during a 0x400 scene, does a Conditions 792 (cast end, combat start/end) make the character movable again.
- B: with OF_OPENING=1, OF_OPENING_EXIT=1, OF_SCENES_NEW=1, accept 66104 from Momodi in 182: does scene 50 play after the accept prompt, does it end on a black screen, how long until the zone-in, and does the screen fade in normally in 130.
- B: arrival position in 130 (expected near 22.2, 7.0, -82.9, about 4 m from Momodi) and facing; same for 132 (28.9, -8.0, 115.1) with 65621.
- B: is the quest shown as accepted with the right journal step after arriving, and is the opening-zone NPC version gone.
- B: Limsa 65644: after scene 0 and scene 1, does the move to 128 at PopRange 4127823 (14.8, 40.1, -4.5) look right, or does the client expect something else (stay in 181, elevator).
- B: whether InitZone needs the PopRange id at +0xC (currently 0) for the arrival to look correct.
- B: whether scene 50 needs flags 0xC02 (OF_QUEST_SCENE_FLAGS=2) to look right, compared with flags 0.

## open_items
- No per-scene flag value is measured on TC 7.3; all table values are INFERRED from the local Sapphire 3.3 copy, and 25 of 36 cutscene rows are only the reference-majority default 0xC02.
- 66079 has a cutscene scene (scene 4, seq 2) but no 'cutscene' capability in playable.json (30 quests with cutscene scenes vs 29 with the capability); decide whether the capability builder should add it.
- Three cutscene rows are unreachable today because their interaction has a fadeOutWithoutFadeIn scene (event_flow.py:352-353): 66056/4, 66989/14, 69418/17.
- The scenes builder marks 66104 scene 50 as fadeOutWithoutFadeIn false although it ends FadeOut without a later FadeIn (a FadeIn exists earlier in the scene); the classifier should look at the last fade. The builder is work/lane-scenes/build_scenes.py, which Codex touches, so not proposed here.
- Limsa arrival: PopRange 4127823 (layer QST_ManSea002_001, layer set 1) is a candidate only; which step uses it and whether Limsa changes territory on accept at all is unknown.
- Level sheet territory for rows 4127823, 4110794, 2280858 not checked: the Level cache was not located; resolve through the level dict in tools/story/build_opening_flow.py:52-56.
- Layer-set index to TerritoryType mapping (128 vs 181, 130 vs 182, 132 vs 183) is not evaluated in the cache (docs/gap-ledger.md T03).
- Whether the host's command switch ignores unknown command names was not read; needed for the mixed-switch risk in B6.
- Whether an aborted or timed-out scene 50 should still trigger the move is a design decision (proposal: yes).
- Whether the opening handler scene 30 (0x13000x) must be played on first-quest accept is outside this spec (opening.md section 5).
- COND_HELD_MASK lacks condition 35, so a 792 during a 0x400 scene clears it (cutscene.md item 9); not changed by this spec.
- 65645 (Limsa variant) is not in playable.json; add its exits.json row when it becomes playable.

# CRITIQUE

verdict: Mostly sound, with four real defects to fix before implementation. I re-derived the counts and opened the cited lines in the working tree; file names, functions and line numbers are right, and part A's switch-off path is byte-identical. The defects: (1) the part B hook in _scene_begin breaks the existing test_codex_cutscene.py even with the switch off; (2) reachability is overstated: 7 of the 36 cutscene rows cannot be played today, not 3, and the headline example 65575/4 = 0x2C02 is one of them; (3) the Limsa quest 65644 already collides with the accept-time zone change today, which the spec missed; (4) the mixed-switch case (front on, host off) reproduces the exact cut-off-scene failure the spec set out to avoid, and B6 understates it. Nothing was edited, built or run beyond short read-only Python. The advisor tool was rate-limited, so this had no second review.

## wrong_or_unsupported
- B3 step 5 hook is not safe when off. MEASURED-static: work/original-client-run/test_codex_cutscene.py:19-21 builds the flow with EventFlow.__new__ and sets only `open` and `_ctx`, then calls `_scene_begin`. The proposed line `oex.augment(s.ctx['quest'], it, self.scene_docs)` evaluates `self.scene_docs` before the call and raises AttributeError, so an existing Codex check fails regardless of the switch.
- A3 'Not reachable today' lists 3 rows; my static recount gives 7. Besides the three fadeOutWithoutFadeIn rows, four more never reach `_scene_begin` because their interaction's actor is not in the step's targetEnpc and completesStep is false (event_flow.py:344-349, :946-951): 65575/4 (seq 255, EObj 2001659, order-dp), 66899/4 (seq 0, NPC 1008695; step target is 1008696), 66978/6 (seq 255, NPC 1009239; step target is 1008623), 66079/4 (seq 2, duty actor 5020000; the quest is also not offered because of eobj-interact and quest-battle). So 29 of 36 are reachable.
- A6 check 'Mode 1: 65575/4 sends 0x2C02' and the live observation '65575 scene 4 with 0x2C02' cannot run through the real route, for the reason above. They only work as a hand-built SceneRun unit test.
- B2 'why it does not collide today' holds only for the six Ul'dah and Gridania quests. MEASURED-static: 65644's accept plan is already scene 0 then scene 1 (scenes/65644.json seq 0 playPlan; playable.json step 0 scenes [0, 1]). Accept is sent at the scene 0 return on both paths (scene_flow.py:204-208; event_flow.py:980-984), scene 1 is released by the quest-result, and Program.cs:727 emits `zone` right after. So with OF_OPENING=1 Limsa's scene 1 is cut by the zone change today (engineering reading; never run live).
- B2 says playable.json step 0 has `playPlan` = [0]. MEASURED-static: playable.json steps have no playPlan key; the step carries `scenes` [0], and the playPlan lives only in the scenes doc. Conclusion unchanged, citation wrong.
- B5 checks 'decline: no command' and 'rules refusal: no command' contradict B3's own definition of `after_step` (fires when a listed quest's handler is in step.finished). A decline (event_flow.py:985-987) and a refusal both finish that handler, as does every later event of the same quest in the city (report, attune talk).
- B6 mixed-switch risk is understated. Front on and host off: the front appends scene 50, the host still emits quest-result then `zone` at accept (Program.cs:725-727), so EventPlay 50 is released and immediately dropped by `_events_reset` (bridge_front.py:4263). The unknown command is also not silent: Program.cs:929-930 does `Say("unknown command ...")`, which reaches the player, followed by a `mode` message.
- A5 recipe is presented as mechanical, but resolving Sapphire 3.3 symbols (e.g. SEQ_2_ACTOR4) through TC 7.3 defines is a cross-version join. cutscene.md row G already shows only 3 of 5 sampled scenes agree in kind (66130/1 and 65643/1 are plain talk scenes on TC). Each row's scene-number match is INFERRED too, not only the flag value.
- B2's Limsa paragraph says nothing indicates a move on accept. MEASURED-static evidence the spec did not cite: data/story/scenes/65644.json scene 1 runs FadeIn (i16), QuestAccepted (i84), FadeOut (i92), HowTo, return. It ends faded out exactly like scene 50 of 66104 and 65621, which supports a transition after scene 1. The scenes doc marks it fadeOutWithoutFadeIn false for the same classifier reason.

## missing
- A guard so the front only appends scene 50 when the host will defer the move. Both sides reading the same env var is not enough if they are started from different shells. Options: the host announces the deferral (extra field on its `hello` answer or on the accept quest-result) and the front augments only after seeing it; or the host, when its switch is off, is left untouched and the front refuses to augment without the announcement.
- Front-side state for the 'ready' command: nothing in Step carries the outcome, so `after_step` cannot tell accept from decline. The spec needs to say where the armed flag is set and cleared.
- Mode 2 applies 0xC02 (includes HIDE_UI and CONDITION_CUTSCENE) to scenes whose TC role is reward or offer-adjacent: 66104/8, 66105/8, 66106/8, 66079/6, 65644/7 are role `reward`; 66079/1 and 65644/1 are `accepted`. Whether the reward window still shows under HIDE_UI is OPEN and should be a named live observation before mode 2 is used on a completing step.
- Precedence statement: a table row overrides OF_QUEST_CUTSCENE_FLAGS for that scene (scene_flow.py:159). The spec implies it but the checks do not cover 'both switches set'.
- The world pause and the 150 s watchdog note / 1800 s hard limit apply only to isCutscene scenes. Scene 50 is 80 to 140 script steps long and not a cutscene, so it has no long watchdog; the spec should state which timeout governs a scene 50 that never returns and confirm the event then finishes so the move still happens.
- Program.cs is touched in five places (field, line 727, new command case, OpeningSelect, clear on zone/select) plus the self-test line. That is more than a minimal hook, and Codex layer 11 already edits this file (work/codex/arr-base/apply-order.md:16). The pending-exit state, the command handler body and the login-repair point lookup should live in OpeningExit.cs, leaving one-line calls.
- tools/original-client/quests/ does not exist yet (only tools/original-client/opening/); the spec should say the directory is new.
- A reachable flag per row should be computed by the generator from the same rules as `scene_interaction` (actor in step targetEnpc, completesStep or seq 0, no fadeOutWithoutFadeIn, no startsQuestBattle, hand-over), not listed by hand, and the coverage check should report reachable versus unreachable counts.
- The existing Limsa collision needs its own entry in open_items and in the live notes (work/e26/opening-live-steps.md), since it affects the already-committed OF_OPENING=1 behaviour independent of this spec.

## corrected_points
- Verified as stated (MEASURED-static): 29 quests with capability `cutscene`, 30 quests with an isCutscene scene (extra one 66079), 36 cutscene scenes; flag chosen only at event_flow.py:548-552 and passed at :626; scene_flow.py:139-143,159 already takes a per-scene dict, so scene_flow.py needs no edit; flat path sends flags 0 (:690, :939, :958); the 11 Sapphire rows and the 66130/1 = 0x80C02, 65575/1 composite and 65621 literal 0x0EFB rows match the local jsonl (9821 records, 439 quests, official_tw_7_3_rule False).
- Part A off-path is byte-identical: `scene_flags=None` becomes `{}` at scene_flow.py:143 and the lookup at :159 falls through to today's value. The guarded import next to event_flow.py:45-48 is fine.
- Fix for the test break: write the hook as `it = oex.augment(s.ctx['quest'], it, getattr(self, 'scene_docs', None)) if (oex is not None and oex.on()) else it`, or have `augment` load the scene-50 record itself from the scenes folder so no EventFlow attribute is read. Add test_codex_cutscene.py to the list of existing checks that must still pass with both switches unset and set.
- Reachability: mark 65575/4, 66899/4, 66978/6, 66079/4, 66056/4, 66989/14, 69418/17 as `reachable: false`. Use 66130/4 (0xC02, seq 255 report, reachable) as the mode 1 live case and drop 65575/4 from the live list until EObj-triggered scenes are routed.
- Arm/fire design for the exit: arm in the front when a `quest-result` with op accept and accepted true arrives for a quest listed in exits.json (the handler in bridge_front around line 905, or inside opening_exit via a small `on_rules(msg)` call); fire `opening exit ready` in `_events_apply` only when armed and that handler is in step.finished; clear on fire and on zone change. This makes the B5 decline and refusal checks true and stops stray commands from later talks.
- 65644 belongs in the same deferral: with the new switch on, its move must also wait for the EventFinish after scene 1 (no augment needed, the plan already has scene 1). State that this fixes an existing collision; with the switch off the collision remains as committed in 04f6a82.
- Arrival data confirmed (MEASURED-static, state/conversion-cache/territories/<bg>/scene/markers.json under `markers.popRanges`, which is what Territories.cs:262,287-292 reads): 4110794 at (22.201, 7.000, -82.878), layer QST_ENPC_001, layer set 10, host facing atan2(m8,m10) = -0.2569; 2280858 at (28.854, -8.000, 115.084), layer LVD_zone_01 (7 PopRanges on that layer), layer set 21, facing -1.5686; 4127823 at (14.826, 40.145, -4.458), layer QST_ManSea002_001 (only instance), layer set 1, facing 1.9067 (not rotation[1] = 1.2349, so the spec's 'ids only, resolve in the host' choice is right). The opening map shares the city's Pops (Territories.cs:231-232).
- Defines confirmed: 66104/66105/66106 POPRANGE0 4110794, TERRITORYTYPE0 130, SEQ_0_ACTOR0_LQ 50; 65621/65659/65660 POPRANGE0 2280858, TERRITORYTYPE0 132, SEQ_0_ACTOR0_LQ 50; 65644 and 65645 none; 65643 POPRANGE0 4127803 / 181. POPRANGE0 and TERRITORYTYPE0 occur only in defines. Scene 50 of 66104 and 65621 ends FadeOut, QuestAccepted, HowTo, return. 'Server moves to POPRANGE0 after scene 50' stays INFERRED; Limsa's 4127823 stays an INFERRED candidate, now with the scene 1 fade-out as added support for 'a transition follows'.
- The augment sequence works with existing code: scene 0 return appends the accept rule and `_next` queues scene 50; `_scene_apply` (event_flow.py:641-653) holds EventPlay 50 until the quest-result; refusal finishes with result 0 (:666-672); after scene 50 (role `accepted`, sequence 0 in the copied interaction) no talk op is sent and exactly one EventFinish closes the event (scene_flow.py:268-270).
- The .NET checks file is feasible without touching private members: Bridge is public with Load, Handle and Drain (Program.cs:63; existing block at :3937-3990 uses only those). Keep the existing E26-opening block unchanged as the spec says; it sets and restores OF_OPENING itself, so the new checks must likewise save and restore OF_OPENING_EXIT.
- Collision with Codex: the spec touches none of the five files on the avoid list. event_flow.py and bridge_front.py are unmodified in the working tree; OriginalFront/Program.cs has a 3-line Codex diff and is named in apply-order.md for layer 11, so keep the Program.cs hunks small and away from the death-handling area.