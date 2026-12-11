# stations-5-16

switch: OF_QUEST_TRIAL

# Gate inventory, main-quest stations 5-16 (three city routes) and trial-capability spec

Read-only investigation of the working tree (Codex layers 05-16 applied, uncommitted; `work/e26/apply-stack-log.json` lists 15 patches up to `quest-objects/16-eobj-placement.patch`). Nothing was built, run or edited.
Labels: MS = MEASURED-static (project file / local data), INF = INFERRED, OPEN = needs live measurement. JSON is cited as file + questId/seq where there is no line number.

## 1. Goal

Make stations 5-16 of each city route completable in the owner's client, one capability at a time, behind one default-off switch (`OF_QUEST_TRIAL`), byte-identical when off.

## 2. What actually stops a quest (five gates, not one)

| # | Gate | Where (MS) | Effect |
|---|---|---|---|
| G1 | Capability set, front | `work/original-client-run/event_flow.py:358` `SUPPORTED_CAPABILITIES = {guild-join, scene-zone-move, hand-over, cutscene}`, read in `_available` `:386` | quest never offered |
| G2 | Capability set, host | `src/Reimagined.Runs/ClientQuests.cs:101` (same four); `Reachable` `:106-117` feeds `RunService.QuestPlayable` (`RunService.cs:930`, interim skill lock); `QuestHost.EventEnemiesEnabled` `QuestHost.cs:25-26`. `QuestAccept` (`RunService.Quests.cs:61-74`) does NOT check capabilities | K1 spawn and credit off |
| G3 | Not installed | both sides load only `data/original-client/quests/playable.json` (`Program.cs:148-151`, `bridge_front.py:768`; 187 quests). 18 of the 36 station quests are absent (Gridania 7, Limsa 6, Ul'dah 5) | `_route_Quest` "no plan" (`event_flow.py:916-921`) |
| G4 | Existing switches and the offer check | `OF_SCENES_NEW=1`; `OF_QUEST_ALLOW_HANDOVER=1` (front `:333-346,382`, host `QuestHost.cs:102`). In scenes-new mode a step with empty `scenes`, some `interactions` and no completing interaction of a target NPC gets `scenesBlocked` (`_scenes_from_interactions` `:199-213`) and `_available` `:380` then refuses the whole quest | every EObj-only step with `scenes: []` blocks its quest even after install |
| G5 | Missing code path | section 4 | quest stalls after accept |

Baseline chain is 1/1/0 (`work/codex/arr-base/README.md`), so stations 5+ cannot be reached by play today. Live work needs the existing labelled test aid on an experiment save: `OF_QUEST_TEST_AID=1` + `questgrant <ids>` (`bridge_front.py:717-718`, host `Program.cs:722`).
Cross-check: `roadmap.md:70-77` (counterfactual, all gaps of a class repaired) gives Ul'dah 7 after quest-battle, Gridania 14 after eobj, Limsa 6 until emote/K2. Section 5 agrees, with the difference that roadmap assumes Codex's data repairs are done.

## 3. Per-quest inventory

Definitions: `data/original-client/quests/definitions-e25d.json`. Placements: `data/original-client/npcs/<territory>.json`. "inst" = in playable.json. Hidden needs are derived from the steps, not from `capabilities`.

### Gridania (territory 148 unless noted)

| St | Quest | inst | caps | Steps that need something | Data state | Smallest unblock |
|---|---|---|---|---|---|---|
| 5 | 65981 | no | cutscene, eobj-interact, quest-battle | seq1 EObj 2000953 scene 3 = QB11 prompt (structure); seq2 quest-battle; seq3 EObj 2001194 scene 5 (cutscene, order-dp); report scenes 9->10 gated on NpcTrade | both EObjs are in NO npcs table; Level rows 3802075 / 4202446 and positions are in the definition. QB11 13/13 named, waves 6/6/1, start set, bg f1f1 = field 148 | install + eobj + quest-battle, EObj resolved from the step's Level row |
| 6 | 69390 | yes | none | kill 3x BNpcName 43 (ambient 148.ambient.43.43, 54 points); report scenes 2->3 gated on NpcTrade | complete | none (live check) |
| 7 | 65711 | no | eobj-interact | seq1 four EObjs 2000141/147/148/149, three counters, scenes 1,2,99,100 order-dp, `scenes: []` | all four: territory/levelRow/position null, absent from every npcs table | Codex data first |
| 8 | 69391 | no | none | seq1 kill 3x 120 (ambient 148.ambient.120.142) plus ToDo 0 EObj 2000010 (absent everywhere; `KillStepDone` ignores it); seq2 talk order-dp; report hand-over 5->6 | only gate is order-dp | install |
| 9 | 65665 | no | quest-battle | seq2 talk 5 NPCs qty 5 (1000512 has no interaction); seq3 NPC 1000740 scenes 18->19 = QB15 prompt (structure); seq5 talk order-dp; report in 132 | NPCs placed (quest-gated). QB15: 1 enemy, `adaptedProposal.start` null. EObj 2001232 absent | Codex data, then install + quest-battle |
| 10 | 65712 | yes | none | accept 132, report 148 | complete | none |
| 11 | 65912 | yes | none | kill 4x 218 (ambient 148.ambient.218.771, 11 points) | complete | none |
| 12 | 65913 | no | eobj-interact | seq1 four EObjs 2000748-751, counter UI8AL 4, scenes 1-4 order-exact, `scenes: []` | complete: placed (instances 3800559/562/569/617, questUses [65913]) | install + eobj. Best first EObj measurement quest |
| 13 | 65915 | no | eobj-interact | seq2 EObj 2000689 scene 3 (order-exact), `scenes: []` | placed (3687684) but definition row null, `questUses` empty | install + eobj |
| 14 | 65916 | yes | hand-over | seq1, seq2 deliver-item | complete | `OF_QUEST_ALLOW_HANDOVER=1` |
| 15 | 65917 | no | event-enemies | seq1 kill 2x 590 counted by name; monsters are "quest-placed kill" rows 3838969/3838970 (`spawn-groups-e25d.json`), not event enemies; no ambient 590 in `spawns/148.json`; flat scene [1] | nothing spawns them (`QuestFieldSpawns` serves `IsK1Step` only, `RunService.Quests.cs:29`). Codex's own note: both placements were recorded on the first Level (`09-event-enemy/live-checklist.md` item 4) | install + placed-kill spawner |
| 16 | 65920 | yes | none | report `scenes: []` | needs `OF_SCENES_NEW=1` | none |

### Limsa (territory 134 unless noted)

| St | Quest | inst | caps | Steps that need something | Data state | Smallest unblock |
|---|---|---|---|---|---|---|
| 5 | 66079 | yes | eobj-interact, quest-battle | seq1 EObj 2001582 scene 3 = QB35 prompt; seq2 quest-battle (+ scene 4 cutscene on listener 5020000); report 5->6 hand-over | complete: EObj placed (4081044, questUses [66079]); QB35 7/7 named, waves 2/4/1, start set, bg s1f1 = field 134 | eobj + quest-battle. Pilot |
| 6 | 66001 | yes | none | seq1 talk 5 NPCs qty 5, `scenes: []` | NPCs placed quest-gated (3929252-56) | `OF_SCENES_NEW=1` |
| 7 | 66002 | no | emote, eobj-interact, event-enemies | seq1 emote 12 at 1002640; seq2 K2 (event enemy 283 at 3931777 + talk targets, qty 3) and the only OutsideRange listener in ARR (Level 3929588, `work/e26/ref/eobj-area.md` section 1); seq4 EObj 2001279; seq5 talk with hand-over | placed. K2 never completes by kills (`ClientQuests.cs:447-451`) | Codex K2 rule, then emote + eobj + hand-over |
| 8 | 66003 | no | eobj-interact | seq2 three EObjs 2001237-39, counter UI8AH 3, order-dp, `scenes: []` | placed (3929266-68), definition rows null | install + eobj |
| 9 | 66004 | yes | hand-over | kill 2x 421 / 2x 418 (ambient groups of 4); seq2 deliver-item | complete | `OF_QUEST_ALLOW_HANDOVER=1` |
| 10 | 66005 | no | quest-battle | QB29 prompt on 1002648 scenes 17->19 (order-dp, `completesStep` false) inside seq 3 whose talk target is 1002646; seq4 no scene | 1002649 / 1002650 in no npcs table; QB29 start null | Codex data before any trial |
| 11 | 65933 | yes | none | accept 128, report 134 | complete | none |
| 12 | 65938 | no | event-enemies | seq1 K1: event enemy 962 at Level 3927183 (one distinct row); `scenes: []` with EObj interactions | complete for K1 | install + event-enemies |
| 13 | 65939 | no | eobj-interact, event-enemies, hand-over (138) | seq2 EObj 2001260 (3929792); seq3 quest-placed kill 963 at 3929855; seq4 deliver-item | complete | install + eobj + placed-kill + hand-over |
| 14 | 65942 | yes | none | accept 128, report 135 | complete | none |
| 15 | 65948 | yes | none | report ToDo text is an emote at 1002274 but the step is typed `report` | Codex: check the listener event type | live check |
| 16 | 65951 | no | event-enemies, hand-over (135) | seq2 K1 event enemy 570 at 3781826 (one distinct row), `scenes: []`; seq3 deliver-item | complete for K1 | install + event-enemies + hand-over |

### Ul'dah (territory 141 unless noted)

| St | Quest | inst | caps | Steps that need something | Data state | Smallest unblock |
|---|---|---|---|---|---|---|
| 5 | 66086 | no | cutscene, quest-battle | seq1 typed `talk` with NPC 1003996 and flat `scenes [2]`, but scene 2 is the QB37 prompt and its only interaction is EObj 2001853 (`completesStep` false) | EObj placed (4236105). QB37 7/7 named, waves 2/4/1, start set, bg w1f2 = field 141 | second pilot, see 4C note. As listed it would stall: clicking the NPC plays the prompt on the flat path and a Yes sends `talk`, entering the battle step with no battle |
| 6 | 65839 | yes | hand-over | seq1 deliver-item 1->2; report hand-over | complete | `OF_QUEST_ALLOW_HANDOVER=1` (the M2 measurement quest) |
| 7 | 69388 | yes | none | talk, report | complete | none |
| 8 | 65843 | no | event-enemies | EObj 2000268 + three quest-placed kills 575, no UI8 counter | counter policy OPEN (definition `gates`) | Codex rules/data |
| 9 | 65856 | no | hand-over, quest-battle | seq2 deliver-item to 4 NPCs; seq3 no scene; QB18 prompt on 1002952 (scenes 16->17) in a step whose talk target is 1002955 | placed. QB18 1 enemy, start set, 4 allies | Codex data, then hand-over + quest-battle |
| 10 | 66159 | yes | none | accept 130, report 140 | complete | none |
| 11 | 65864 | yes | none (140) | report 1->2 hand-over | complete | live check |
| 12 | 66039 | no | event-enemies (140) | event enemy BNpcBase 187 at 3952090, `bnpcNameId` null | blocked by the naming rule | Codex name binding |
| 13 | 65865 | yes | none (140) | kill 4x 298 (ambient 140.ambient.298.136) | complete | none |
| 14 | 65866 | yes | none | talk and report with `scenes: []`; report hand-over 3->4 | needs both existing switches although `capabilities` is empty | switches |
| 15 | 69389 | no | event-enemies | seq1 K1: event enemy 328 at 4142933; flat scene [2] | complete | install + event-enemies. K1 pilot |
| 16 | 65868 | yes | none | report in 140, 1->2 hand-over | complete | live check |

Hidden hand-over on the report step (scene gated on "ret#NpcTrade == 1"): 65981, 69390, 69391, 66079, 66002, 65839, 65864, 65866, 65868, 66039. The flat-scene path plays both scenes without reading the trade answer. Neither side grants a quest event item (no match for `eventItem|EventItem` in event_flow.py, inventory_flow.py, QuestHost.cs, RunService.Quests.cs). Whether the turn-in completes without the item is OPEN and touches station 5 of Limsa and Gridania and station 6 of all three.

## 4. Capability groups (one implementer task each)

### A. install (trial listing) — no packet work
- Problem MS: `QuestCatalog.Load` cannot read definitions-e25d.json whole: it throws on a null `bnpcNameId` (66039) and on a kill with neither counter nor event enemy (65843) (`ClientQuests.cs:150-159`); that file also has no `aliases`.
- Change: a new generated file `data/original-client/quests/trial-overlay.json` in playable.json shape, containing only named quests. In each copy the trial capabilities are removed from `capabilities` and kept as `trialCapabilities`. Both sides merge it over playable.json when the switch is on. The two capability sets stay untouched, so no other listed quest (class quests with quest-battle, for example) becomes offered and `Reachable` changes only for overlay quests.
- The front loader clears `scenesBlocked` on overlay steps whose completing interaction is an EObj or whose type is `kill` (gate G4).

### B. eobj (click an event object)
- Quests: 65981, 65711, 65913, 65915 / 66079, 66002, 66003, 65939 / 66086 (prompt), 65843.
- Front: MISSING. `resolve_target` knows NPCs and server-spawned actors only (`event_flow.py:319-330`); `_route_Quest` ends at "nothing to do with NPC None" (`:947-956`). Generic EObj spawn is off (`OF_NPC_SPAWN` + `OF_NPC_EOBJ`, `bridge_front.py:782,792`), skips empty `questUses` (`event_flow.py:501`), sends byte 2 = 1 (`event_packets.py:126-127`; INF that 1 means not selectable) and event id = quest id (`:511`).
- Host: EXISTS. `QuestRules.Interact` `ClientQuests.cs:330` (instance identity for same-base targets), `QuestHost.cs:96`.
- Cast bar: no sender on the front. Lua constants per quest are known (`quest-status.json` coverage `questActionCandidates`, e.g. EVENT_ACTION_SEARCH 1). Behaviour with no server cast is OPEN; not in the first trial.
- OPEN: the 766 target and handler for a client-drawn EObj (INF: layout instance id, type 1, handler = quest id); whether the client draws quest EObjs itself; ObjectSpawn byte 2.

### C. quest-battle (prompt, fight, result)
- Quests: 65981 QB11, 66079 QB35, 66086 QB37, 65665 QB15, 66005 QB29, 65856 QB18.
- Front: prompt half only. `SceneRun` emits `battle-enter` on Yes (`scene_flow.py:230-237`) but `scene_interaction` rejects interactions with `startsQuestBattle` (`event_flow.py:352`); `QuestBattleRun` (`scene_flow.py:287`) is instantiated only in tests; scene travel requests are dropped (`event_flow.py:646-647`); `bridge_front.py` has no `enter-quest-battle`.
- Host: result only. `QuestRules.BattleResult` `ClientQuests.cs:397`, `QuestHost.cs:98`. No `battle-enter` case (`QuestHost.cs:91-105` answers unknown-op). `QuestBattleDef` / `QuestBattleRun` (`QuestBattles.cs:14,106`) are not referenced from `Reimagined.OriginalFront`. Director 0x8006 is researched statically, unimplemented (`docs/original-client-play.md:3022`).
- Way 1, proposed for the trial: adapted fight in the field. MS: all six battle territories use the bg of the field the prompt stands in (`quest-battles/<id>.json` `territory.survey`: 233, 225 -> 148; 252, 272 -> 134; 270, 248 -> 141) and enemy Level positions are beside the prompt object. The host already places quest monsters at Level positions in the current field and reports their deaths (`FieldWorld.QuestSpawns.cs:22`, `Program.cs:2528`). No new packet. Label 改編; to be replaced by way 2.
- Way 2: zone-in to the battle territory with director 0x8006 (InitZone, CT 801, Notice, scenes 60000/60001, leave by CT 808). Every packet OPEN. Codex's checklist expects this (`07-quest-battle/live-checklist.md` item 3: territory 270 loads).
- Not covered by way 1: allies (QB11 2, QB35 1, QB37 1, QB18 4), time limit, the post-battle scene on listener 5020000, Sapphire's "boss first, adds by HP" order (INF, `work/e26/ref/quest-battle-enemies.md` item H).
- 66086 note: the overlay generator must drop the flat `scenes` of a step whose head scene is a quest-battle prompt, so only the EObj click reaches the prompt; on a win the host passes seq 1 with `QuestTalk` on the step's NPC (adaptation). Keep 66086 out of the first allow-list.

### D. event-enemies K1
- Quests: 69389 (pilot, flat scene), 65938, 65951; 66039 (no name), 66002 (K2).
- Host: EXISTS, off. `IsK1Step` `ClientQuests.cs:451`, `QuestFieldSpawns` `RunService.Quests.cs:23-35`, `FieldWorld.QuestSpawns.cs:22`, credit `QuestHost.cs:201-213`. Front: nothing (INF: same lane as ambient monsters; engineering checks only).
- Spawn moment is "step becomes current" (adaptation). Codex's checklist expects spawn after the object succeeds (`09-event-enemy/live-checklist.md` item 2): OPEN.

### E. placed-kill (quest-placed monsters counted by name)
- Quests: 65917, 65939. Credit EXISTS (`QuestRules.Kill` `ClientQuests.cs:516`); spawner MISSING. Placements: `spawn-groups-e25d.json` groups of kind `quest-placed kill`.

### F. deliver-item / hand-over
- 65916, 66004, 65839, 65939, 65951, 65856, 66002 and the hidden report hand-overs. Paths EXIST behind `OF_QUEST_ALLOW_HANDOVER=1` (`scene_flow.py:213-221`, `ClientQuests.cs:503`). No new code. OPEN: answer carrier (M2), event item.

### G. use-emote
- 66002 seq 1 (maybe 65948 report). Host EXISTS (`QuestHost.cs:177-193`, `ClientQuests.cs:384`). Front sends `rules_id(target)` (`bridge_front.py:1926`), not an ENpcBase id for a client-placed NPC; C2S 994 falls into the safety net (`event_flow.py:1178-1183`).

### H. kill with name binding
- 69390, 69391, 65912, 66004, 65865: path exists, ambient groups present (tier legacy_layout_candidate). Live check only.

## 5. Order that lengthens each chain fastest

Prerequisites are linear, so position decides. Length counted from station 5, stations 1-4 done or granted.

| Step | Gridania | Limsa | Ul'dah |
|---|---|---|---|
| A + B + C (way 1), first allow-list 66079, 65981 | 5, 6 -> 2 | 5, 6 -> 2 | 0 |
| + 66086 overlay rule | 2 | 2 | 5 -> 1 |
| + F (existing switch, after M2) | 2 | 2 | 5-7 -> 3 |
| wall | 7: 65711 EObj data (Codex) | 7: 66002 K2 + emote + range | 8: 65843 counter policy (Codex) |
| after the wall | 8 by A; 9 Codex data + C; 10, 11 free | 8 by B; 9 by F; 10 Codex data + C; 11 free | 9 Codex data + F + C; 10, 11 free |
| next | 12, 13 by B; 14 by F; 15 by E; 16 free | 12 by D; 13 by B + E + F; 14, 15 free; 16 by D + F | 12 Codex name; 13, 14 free (14 needs F); 15 by D; 16 free |

Implementation order: A; B and C together (same click route, station 5 in all three cities); F measured in the same live session; D and E (host only; pilots 69389 and 65917 by `questgrant`); G. Limsa 7 and the Codex items decide the rest.

## 6. Exact changes

Switch `OF_QUEST_TRIAL` = comma list of `install, eobj, eobj-spawn, quest-battle, event-enemies, placed-kill, emote` (unset = off), read by both processes. `OF_QUEST_TRIAL_QUESTS` = quest ids taken from the overlay (empty = none). Needs `OF_SCENES_NEW=1`. Measurement helpers: `OF_QUEST_TRIAL_EOBJ_BYTE2`, `OF_QUEST_TRIAL_EOBJ_EVENT`.

New files:
1. `work/e26/tools/build_trial_overlay.py`: writes `data/original-client/quests/trial-overlay.json` from definitions-e25d.json for a fixed list; strips trial capabilities into `trialCapabilities`; drops flat `scenes` on a step whose head scene is a quest-battle prompt; refuses a quest with a null kill name or a kill without counter.
2. `work/original-client-run/quest_trial.py`:
   - `tokens()`, `on(token)`.
   - `load_plans(evf, data_dir)`: playable document + selected overlay quests -> `QuestPlans`; clears `scenesBlocked` as in 4A.
   - `resolve_eobj(table, mirror, plans, target)`: type-1 id -> `table.doc['eobjs']` by `instanceId`; fallback: a `targetEobj.levelRow` of an active quest's current step (covers 65981, whose objects are in no table).
   - `route_quest_eobj(flow, s, step, entry)`: quest = handler, must be active; interaction = `scene_docs.interaction(qid, seq, actor_id=base)`; plays it through `flow._scene_begin`; sets `s.ctx['eobj']`.
   - `allow_battle_prompt(it)`: true only with token `quest-battle` and an overlay quest.
   - `rewrite_rules(s, sst)`: for an EObj session, the run's `talk` op becomes `interact {questId, eobj, instance}`; `battle-enter` gains `eobj` and `instance`.
   - `eobj_spawn(...)`: ObjectSpawn only for the current step's target EObjs, byte 2 and event id from the helper variables.
   - `emote_target(flow, target)`: `resolve_target` -> ENpcBase id string or None.
3. `src/Reimagined.OriginalFront/QuestTrialHost.cs`:
   - `Create(project, ref QuestCatalog quests, runs, op, say)`: null when unset; merges selected overlay quests (`QuestCatalog.Load(trial-overlay.json)`, then `new QuestCatalog(merged, aliases)`, both public: `ClientQuests.cs:91,136`); sets static `EventEnemies` for token `event-enemies`.
   - `BattleEnter(q, questBattleId, npc, eobj, instance)`: quest active; battle belongs to the quest; `QuestBattleDef.Load(...).Complete`; the battle file's `servedTerritoryId` equals the current field; starts `QuestBattleRun`; the quest is not changed.
   - `ExtraSpawns()`: living enemies of the current wave as `StoryQuestSpawn` with `TerritoryId` = the served FIELD id (`SetQuestSpawns` drops any other territory, `FieldWorld.QuestSpawns.cs:25`), plus `quest-placed kill` placements of active overlay quests at their `spawnAtSeq`.
   - `OnDefeated(monsterId)`: `QuestHost.TryEventIdentity` -> wave bookkeeping; after the last wave: pass the prompt step (`runs.QuestInteract` or `runs.QuestTalk` by step type), then `runs.QuestBattleResult(won: true)`; returns `quest-update` messages.
   - `PlayerDown()`: battle lost, spawns cleared, quest unchanged.
4. `work/original-client-run/test_quest_trial.py`, `tests/Reimagined.QuestTrial.Checks/` (new project).

Hooks (each guarded; nothing else changes):

| File | Place | Hook |
|---|---|---|
| `bridge_front.py` | `_events_build` after `:768` | `if qt.on('install'): plans = qt.load_plans(evf, DATA)` |
| `bridge_front.py` | `_events_spawn` before the early return `:782` | `if qt.on('eobj-spawn'):` send `qt.eobj_spawn(...)` |
| `bridge_front.py` | CT 500 `:1926` | target = `qt.emote_target(...)` when `qt.on('emote')`, else the existing expression |
| `event_flow.py` | `on_talk` `:741-747` | when `resolved is None` and `qt.on('eobj')`: `resolved = qt.resolve_eobj(...)`; for `kind == 'Quest'` with an EObj: route = `qt.route_quest_eobj` |
| `event_flow.py` | `scene_interaction` `:352` | the `startsQuestBattle` term gets `and not qt.allow_battle_prompt(it)` |
| `event_flow.py` | `_scene_apply` `:641` first line | `if s.ctx.get('eobj') is not None: sst = qt.rewrite_rules(s, sst)` |
| `Program.cs` | `:151-153` | `trial = QuestTrialHost.Create(...)` before `AttachQuests`; hand it to `QuestHost` |
| `Program.cs` | `PlayerDownAndProgress` `:3023` first KO branch | `trial?.PlayerDown()` then `questHost.RefreshSpawns()` |
| `QuestHost.cs` | `:26` | `EventEnemiesEnabled => ... || QuestTrialHost.EventEnemies` |
| `QuestHost.cs` | `RefreshSpawns` `:27-32` | with a trial, append `Trial.ExtraSpawns()` and do not return early |
| `QuestHost.cs` | `Handle` `:91-105` | `"battle-enter" when Trial is not null => Trial.BattleEnter(...)` |
| `QuestHost.cs` | `OnEnemyDefeated` `:195-216` | add `Trial.OnDefeated(monsterId)` results and refresh |

No edit to `ClientQuests.cs`, `tests/Reimagined.Quests.Checks/Program.cs`, `test_event_flow.py`, `test_scene_flow.py`, `scene_flow.py`. `Program.cs` was touched by Codex layer 11 (death handling), so its two hunks stay one line each.

## 7. New checks (new files; none were run)

Python `test_quest_trial.py`:
- unset: `SUPPORTED_CAPABILITIES` and plans unchanged; an EObj-targeted 766, a CT 500 and the spawn batch give the same packets and rules messages as today.
- overlay: 66079 offered only with its id selected; 65913 seq 1 and 65938 seq 1 carry no `scenesBlocked`; a class quest with quest-battle stays unoffered.
- `resolve_eobj`: 4081044 type 1 in 134 -> 2001582; 3802075 in 148 with 65981 active at seq 1 -> 2000953; an NPC instance still resolves as NPC.
- 66079 seq 1: click -> EventStart + EventPlay scene 3; return [1] -> exactly one rules message `battle-enter` (questBattleId 35, eobj 2001582, instance 4081044), then one EventFinish; return [0] -> EventFinish, no message.
- 65913: four clicks -> four `interact` with four instances.
- 66086: NPC 1003996 click plays no prompt; EObj click does.
- without `quest-battle`: the prompt interaction is still rejected.
- `eobj_spawn` byte 2 follows the variable; `emote_target` maps a layout instance to the ENpcBase string.

.NET `Reimagined.QuestTrial.Checks`:
- unset: `Create` null, catalog 187, `battle-enter` = unknown-op, `EventEnemiesEnabled` false, the capability set has four names.
- loading the overlay never throws; a definition with a null kill name is rejected by the generator check.
- 66079: battle-enter -> wave 1 (2 enemies, TC names, TerritoryId 134) -> wave 2 (4) -> boss -> quest at seq 255; second battle-enter refused.
- KO in wave 2: no spawns, quest at seq 1, battle-enter accepted again.
- 65665 (NPC prompt) and 66086 (talk-typed step): a win passes the prompt step and the battle step.
- incomplete battle (QB53) and a battle whose served territory differs from the current field are refused.
- 65917: two spawns at 3838969/3838970, two deaths of 590 -> seq 255, spawns gone. 69389: one spawn, death -> seq 255.
- battle enemies never produce an `event-enemy-kill` credit.

## 8. Risks

- The field fight is an adaptation with no client evidence: ambient monsters can join, no allies, no time limit, no post-battle scene.
- `install` bypasses Codex's order-dp gate for the named quests; a wrong scene number shows the wrong dialogue or aborts the event (the run finishes with abort, so no lock).
- Token `event-enemies` also enables `abandon` and spawn refresh for every listed quest (`QuestHost.cs:93`).
- The win path advances two steps at once, so the journal shows the pre-battle ToDo during the fight.
- `QuestInteract` / `QuestTalk` call `RequireOutsideRunOrField`; INF that a field session on this route is not a run (talk ops work there today).
- Battle spawns reuse the "qq quest.seq.row" identity, so `QuestEventEnemyKill` is called and refuses them; check it stays silent.
- A later Codex layer may move the hook lines in `Program.cs` and `event_flow.py`.

## 9. Codex-owned gaps (rules/data), separate from front/packet work

1. 65981: EObjs 2000953 / 2001194 missing from npcs/148 (Level rows known).
2. 65711: four EObjs with no placement; binding of three counters.
3. 69391: EObj 2000010 missing; ToDo 0 not enforced.
4. 65665: no interaction for NPC 1000512; QB15 `start` null; EObj 2001232 missing.
5. 66005: QB29 entry at order-dp in a qty-2 talk step; NPCs 1002649 / 1002650 unplaced; QB29 `start` null.
6. 65856: seq 3 without a scene; QB18 prompt on 1002952 in a step targeting 1002955.
7. 66086: seq 1 typed `talk` (NPC 1003996) while the only interaction is EObj 2001853.
8. 65843 counter policy; 66039 BNpcBase 187 without BNpcName; 66002 K2 rule and the OutsideRange listener.
9. 65917 / 65939: quest-placed kill groups have no spawner in the rules (the permanent version of E belongs in `QuestFieldSpawns`); 65917's two placements recorded on one Level.
10. Capability `hand-over` missing on quests whose report step trades an item; 65866 also has empty `scenes`.
11. 65948: report step whose ToDo is an emote.
12. `targetEobj` rows null although the object is in the npcs table with empty `questUses` (65915, 66003, 66086, 65856, 69389, 65917, 65938).
13. `QuestCatalog.Load` throws on definitions with a null kill name or a counterless kill, so definitions-e25d.json cannot be loaded whole.

A copy of the first draft is at C:\Users\a7530081\AppData\Local\Temp\claude\s\190163945200\scratchpad\gate-inventory-5-16.md; this text supersedes it (overlay file instead of mutating the capability sets, territory remap, `scenesBlocked`, 66086).

## files_to_touch
- D:/Download/remake/work/original-client-run/bridge_front.py (_events_build after line 768; _events_spawn before line 782; CT 500 branch line 1926)
- D:/Download/remake/work/original-client-run/event_flow.py (on_talk lines 741-747; scene_interaction line 352; _scene_apply line 641)
- D:/Download/remake/src/Reimagined.OriginalFront/Program.cs (lines 151-153 catalog/QuestHost creation; PlayerDownAndProgress line 3023)
- D:/Download/remake/src/Reimagined.OriginalFront/QuestHost.cs (EventEnemiesEnabled line 26; RefreshSpawns lines 27-32; Handle switch lines 91-105; OnEnemyDefeated lines 195-216)

## new_files
- D:/Download/remake/work/original-client-run/quest_trial.py
- D:/Download/remake/work/original-client-run/test_quest_trial.py
- D:/Download/remake/src/Reimagined.OriginalFront/QuestTrialHost.cs
- D:/Download/remake/tests/Reimagined.QuestTrial.Checks/Program.cs
- D:/Download/remake/tests/Reimagined.QuestTrial.Checks/Reimagined.QuestTrial.Checks.csproj
- D:/Download/remake/work/e26/tools/build_trial_overlay.py
- D:/Download/remake/data/original-client/quests/trial-overlay.json (generated)

## live_observations
- Click a quest object the client drew itself (66079 stone tablet in 134, 65913 mushrooms in 148): is a C2S 766 sent, what are its target (layout instance id with type 1?) and handler id (quest id?), and is the object visible/selectable only while the quest is at that step?
- If the client does not draw the object: with eobj-spawn, which ObjectSpawn byte-2 value makes it selectable, and must the event id be the quest id or 0?
- 66079 scene 3: does the Yes/No quest-battle window appear, and what do Yes and No return?
- After Yes with the in-field fight: do the QB35 enemies appear by the cave with their TC names, does the ToDo move to the report step after the boss, and does a KO leave the quest untouched and re-promptable?
- 66086: which of NPC 1003996 and EObj 2001853 is actually clickable, and which one opens scene 2?
- 65913 mushroom with no cast bar sent: does scene 1 play normally, and does the counter go 1/4 to 4/4 with four different mushrooms?
- 65839 with OF_QUEST_ALLOW_HANDOVER=1: does the trade window show the item, and what comes back on Hand Over and on Cancel (710 family or 512, block content)?
- Report steps with a trade scene (69390, 66079): does the turn-in complete when the server never granted the event item?
- 66002: emote at 1002640 - is a C2S 994 sent, what is in CT 500 +0x18; walking out of the range - is a 364 sent, with which arg?
- Event enemies and quest-placed monsters (69389, 65938, 65917): do they appear with the right name and position, and do the two 65917 vultures stand at two different places?
- 65948 report: does talking finish it or is the emote required?

## open_items
- OPEN: zone-in packets for a real quest battle (director 0x8006, CT 801, Notice, scenes 60000/60001, CT 808 leave) - the trial uses an adapted in-field fight instead and must be labelled as adaptation
- OPEN: event-action cast bar for EObj interaction - no sender exists on the front; not part of the first trial
- OPEN: hand-over answer carrier (M2) and quest event items - nothing on either side grants an event item; affects hidden report hand-overs on 65981, 69390, 69391, 66079, 66002, 65839, 65864, 65866, 65868, 66039
- OPEN: original spawn moment of event enemies (trial spawns when the step becomes current; Codex's checklist expects spawn after the object succeeds)
- INFERRED: RequireOutsideRunOrField does not block QuestInteract/QuestTalk during a field session; quest monsters reach the client through the same lane as ambient monsters
- Stations 5+ are not reachable by play (baseline chain 1/1/0): live trials need OF_QUEST_TEST_AID=1 and questgrant on an experiment save
- Codex data: 65981 EObjs 2000953/2001194 missing from npcs/148; 65711 four EObjs without any placement; 69391 EObj 2000010 missing
- Codex data: 65665 (no interaction for NPC 1000512, QB15 start null), 66005 (QB29 entry order-dp, NPCs 1002649/1002650 unplaced, start null), 65856 (seq 3 no scene, prompt NPC differs from talk target), 66086 (seq 1 typed talk while the prompt is on EObj 2001853)
- Codex rules/data: 65843 counter policy, 66039 BNpcBase 187 without BNpcName, 66002 K2 rule and OutsideRange listener
- Codex rules: quest-placed kill groups (65917, 65939) have no spawner; 65917's two placements recorded on one Level row
- Codex data: hand-over capability missing on quests whose report step trades an item; 65948 report step whose ToDo is an emote; targetEobj rows null for objects that are in the npcs tables
- Codex rules: QuestCatalog.Load throws on a null kill name or a counterless kill, so definitions-e25d.json cannot be loaded whole (the trial uses a filtered overlay file)
- Not read in full: live-batch.md beyond line 136 (stations 5-16 are all within lines 24-59), Codex live checklists for layers 08 and 12, docs/original-client-play.md outside lines 3015-3032
- Limsa cannot pass station 7 (66002) and Ul'dah cannot pass station 8 (65843) with any front-only change; Gridania cannot pass station 7 (65711) without Codex placement data

# CRITIQUE

verdict: The inventory tables are mostly accurate against the working tree, but the implementation design is not ready to build as written. Nothing was built or run; all checks are static reads of the working tree.

Confirmed (MEASURED-static):
- playable.json has 187 quests; 18 of the 36 station quests are absent (Gridania 7, Limsa 6, Ul'dah 5), with exactly the ids the spec lists.
- The four-name capability set is on both sides (event_flow.py:358, ClientQuests.cs FrontServedCapabilities) and QuestAccept has no capability check.
- The scenesBlocked mechanism (event_flow.py:199-213 and the _available check) works as described.
- QuestCatalog.Load throws on 66039 (null bnpcNameId) and 65843 (kill with neither counter nor eventEnemy).
- The ten hidden report hand-overs (ret#NpcTrade gate) match the scenes files exactly.
- K1 placement blocks exist and parse for 69389, 65938 and 65951 (levelId equals the row, levelType 9, territory, bnpcBaseId).
- scene_flow.QuestBattleRun and 'enter-quest-battle' are not referenced by any non-test front file; QuestHost.Handle has no battle-enter case.
- CT 500 sends rules_id(target) (bridge_front.py:1926, 2200); Codex's 13-emote spec says the same.
- The roadmap figures (7/4/4 after quest-battle, 7/14/6 after eobj, order Ul'dah/Gridania/Limsa) match roadmap.md.
- Layers 05-16 did not touch QuestHost.cs, event_flow.py or bridge_front.py. Layer 11's Program.cs hunk is in the enemy-defeated loop near line 2530, not at 151-153 or 3023, so the proposed hook lines do not collide with the applied stack.

Main problems (details in the lists):
- The in-field quest-battle (way 1) rests on unmeasured claims: "beside the prompt", the "named" tier, and enemy level/HP.
- The trial host reads a field QuestBattleDef does not expose.
- The RefreshSpawns hook leaks K1 spawns without the event-enemies token.
- Reachable changes for downstream quests, not only overlay quests.
- route_quest_eobj bypasses the hand-over and fade filters.
- Several per-quest rows are wrong or stale (65917, 66005, 66004, 65948, 66086).

Not checked: Codex live checklists for layers 12-14 beyond their spec headers, quest-status.json coverage fields (questActionCandidates), FieldWorld death/disengage behaviour for quest monsters, and the client-side behaviour of any packet.

## wrong_or_unsupported
- STALE: gap 9 and the live observation say 65917's two placements are recorded on one Level. In the working tree, spawn-groups-e25d.json has two distinct rows with distinct positions: 3838969 at (104.967,-16.465,194.324) and 3838970 at (97.98,-16.865,198.716). The Codex note (09-event-enemy/live-checklist.md item 4) describes layer 09's generation data; layer 10b placement-sync is applied. The spec's own station-15 row already cites both rows, so it contradicts itself.
- WRONG LABEL: 'QB11 13/13 named', 'QB35 7/7 named' and 'QB37 7/7 named' are presented as complete data. Every enemy name in quest-battles/<id>.json is a nameCandidate whose tier reads 'REFERENCE (SapphireServer legacy layout ... not bound as placement evidence)'. docs/original-client-play.md:3255 records the binding question as undecided. QuestBattleDef.Complete is true only because Load accepts nameCandidate. Under the AGENTS.md monster-name rule this is reference tier, not a bound placement.
- NOT MEASURED: way 1 says enemy Level positions are 'beside the prompt object' (labelled MS). From the files: QB35 boss (-58.0,26.7,-122.7) vs EObj 2001582 (-58.6,27.2,-141.8) is about 19 yalms; QB37 boss (163.4,8.1,549.1) vs EObj 2001853 (202.6,14.1,536.9) is about 40; QB11 boss (317.3,-1.1,-356.6) vs EObj 2000953 (323.6,0.4,-309.5) is about 47. Quest monsters notice by hearing at 15 (FieldWorlds.QuestSpawnHearing), so in QB37 and QB11 nothing would engage where the player stands. That the battle-territory coordinates are valid on the field's collision is INFERRED from the shared bg path, not measured; SetQuestSpawns drops a spawn with no standable floor (QuestSpawnIssues).
- WRONG FIELD: BattleEnter checks 'the battle file's servedTerritoryId'. That value is at territory.survey.servedTerritoryId in the JSON; QuestBattleDef.Load does not parse it (TerritoryTypeId is 233/252/270, the instance territory). QuestTrialHost must read the JSON itself, because QuestBattles.cs is a Codex-patched file (layer 07).
- UNSPECIFIED: QuestBattleEnemy has no level field (Param, Wave, Boss, base, name id, name, position, yaw), yet StoryQuestSpawn needs Level and it drives HP and strike. The spec does not say where ExtraSpawns gets it. nameCandidate.level is 12 for the QB35/QB37/QB11 bosses while the quests are level 4-5; the QuestBattle sheet levelSync is not applied in the field.
- TOKEN LEAK (breaks the per-token promise): the RefreshSpawns hook says 'with a trial, append Trial.ExtraSpawns() and do not return early'. As written it still calls runs.QuestFieldSpawns, so K1 event enemies spawn with only the quest-battle or placed-kill token. It must send only the trial's spawns unless EventEnemiesEnabled is true.
- WRONG SCOPE: 'Reachable changes only for overlay quests'. Reachable is recursive over Previous (ClientQuests.cs:106-117). Stripping capabilities from 66079 or 65981 makes every listed downstream quest with served capabilities reachable too (66001, 69390, ...), which moves RunService.QuestPlayable and the interim skill lock for all of them while the switch is on.
- 66086 row is incomplete: scene 2 on EObj 2001853 is flagged startsQuestBattle AND fadeOutWithoutFadeIn (scenes/66086.json), with completesStep false. SceneRun appends a scene-zone-move travel request for a fade scene (scene_flow.py:256-258), which event_flow drops. Playing an in-field fight after a fade-out with no zone-in is an unlisted OPEN (screen may stay black).
- route_quest_eobj calls scene_docs.interaction directly, so it skips scene_interaction's filters (hand-over needs OF_QUEST_ALLOW_HANDOVER; fade-out; non-completing interaction on seq != 0). Example: 65938 seq 1 EObj 2001257 is flagged handsOverItems; 66086's EObj scene is a fade. The spec does not say which filters the EObj route keeps.
- 66005 row: 'seq4 no scene' is wrong. Seq 4 has flat scenes [26], and the scene map assigns scene 26 to EObj 2001734's cutscene (completesStep false), not to the talk target 1002647. The steps with empty scenes are 2, 3 and 6.
- 66004 marked 'complete': both kill rows (421 x2, 418 x2) share counter UI8AL and the step has one ToDo (qty 2, UI8AL). QuestRules.Kill credits per distinct counter, so any two kills of either name finish the step. Whether that is the intended rule is unverified; mark it 'verify', not complete.
- 65948 row: the report step has scenes [] and two competing interactions for NPC 1002274 (plan [100] structure, plan [1] join), so it needs OF_SCENES_NEW=1 like 65920 and 66001. The row gives only 'live check'.
- 65939 'complete': seq 2 lists the same EObj and Level row twice (2001260 / 3929792) with ToDo qty 1 and two completing interactions (plans [2] and [6]). Interact advances on the first click; which scene plays is decided by docs.interaction ranking. This is not verified as complete.
- Section 4A's scenesBlocked clearing rule ('completing interaction is an EObj, or type kill') does not cover 66002 seq 1 (use-emote, scenes [], no completing interaction), nor NPC talk steps whose prompt interaction has a 'when' gate (65665 seq 3; it is rescued only by the :352 hook). The rule should be stated per step type.
- Hook list is incomplete. QuestHost uses a primary constructor (QuestHost.cs:23), so 'hand it to QuestHost' needs a new member there (a fifth QuestHost.cs hunk). event_flow.py needs a guarded import of quest_trial. The _events_spawn hook is placed before the `f is None` guard at bridge_front.py:782 and must test f itself.
- eobj_spawn lifecycle is undefined: _events_spawn is called only at bridge_front.py:907 (after a quest change) and :2292. There is no despawn path (the existing comment at :907 says vanishing NPCs are a gap), so an object spawned for a step stays after the step ends, and nothing is said about re-spawn on zone re-entry.
- 'Stations 5+ need OF_QUEST_TEST_AID + questgrant' is insufficient. Accept is level-gated on both sides (_available mirror.level < q['level']; AcceptBlock 'level'). The pilots are level 4-10 (66086 Lv4, 66079/65981 Lv5, 65665 Lv9, 69389/65917/65913/65951 Lv10), so the experiment save also needs a level aid (setlevel under OF_OWNER_TEST=1, bridge_front.py:713).
- E (placed-kill) spawns when the step becomes current, but 65917 seq 1 and 65939 seq 3 each have an EObj interaction in the same step (2001006; 2001261) and Codex's checklist item 4 expects an object trigger. The spec flags this adaptation for D only; it applies to E as well and must be labelled.
- D says 65938 is 'complete for K1'. The step also has five EObj interactions, one of which hands over an item (2001257). Completing by kill alone with spawn-at-step-start skips them; that is an adaptation to label, not complete data.

## missing
- An existing adapted quest-battle implementation is not mentioned: src/Reimagined.Server/FieldWorld.QuestBattle.cs (rule qb-adapt-v1: private session, waves by param group, forced engage, no leash, script ally or companions, KO loses, stalemate guard, return to launch). Session.Battle exists and SetQuestSpawns returns immediately when s.Battle is not null (FieldWorld.QuestSpawns.cs:24). The spec should decide between reusing it and writing new wave bookkeeping in QuestTrialHost, and state why.
- No statement of how battle enemies engage. Quest monsters idle until the player is within hearing 15; the existing qb-adapt-v1 force-engages. With waves 19-47 yalms from the prompt, the trial needs either a player move to adaptedProposal.start (present for QB11/35/37/18, null for QB15/29) or forced engagement.
- QuestKill(bnpcNameId) runs for every death (QuestHost.OnEnemyDefeated first line), so battle enemies also credit any active name-counted kill quest with the same BNpcName. Not listed in risks.
- Battle spawn identity: SetQuestSpawns builds ids as 'q' + Key + '.' + N with Key = q{QuestId}.{TodoIndex}.{LayoutInstanceId}, and TryEventIdentity needs exactly four dot parts. The spec should fix what TodoIndex carries for battle and placed-kill spawns (seq) so OnDefeated can tell them from K1 members; a row id that collides with a K1 row of the same step would be credited as an event enemy.
- KO path: nothing says what FieldWorlds does to engaged quest monsters when the player dies. Not checked here either; needs a read before PlayerDown() is designed.
- Front mirror after battle-enter: the accepted result carries no entry, so the client journal stays on the prompt step during the fight. The EventFinish is released only after the host answers (_scene_rules_answer), so a slow or throwing BattleEnter holds the event open. Add a check that a refusal ends the event with result 0.
- The EventStart type/arg for an EObj-started quest event is not addressed (Session defaults are used for NPC talk); it belongs in the OPEN list next to target and handler.
- Collision outlook with Codex: layers 12-14 are audit-only today (spec headers say no formal patch). Codex's earlier takeover patches 02-04 did patch QuestHost.cs, Program.cs, event_flow.py and bridge_front.py, and roadmap.md states that enabling a runtime capability means editing both constants (event_flow.py:358, ClientQuests.cs FrontServedCapabilities) in one batch. The spec's hook at event_flow.py:352 sits six lines above that constant; note the likely hunk-context conflict.
- The overlay is generated from definitions-e25d.json, which lacks the playable.json keys order, needsTestGrant and prerequisitesInList (and adds gates). No reader of those keys was found in event_flow.py, bridge_front.py or ClientQuests.cs, but the generator should copy them from playable.json when the quest is already installed (66079), and the checks should assert the overlay loads on both sides.
- A check that tools/claude/check_capabilities.py (front/host capability parity) still passes; the spec's choice to leave both sets untouched makes this hold, but it is not listed.
- Way 2 is described as 'every packet OPEN'. work/e26/ref/duty.md records static findings to reuse (director 0x8006 abandon = CT 808 p2=0x80000000; PlayerSpawn +0x40 must carry the director handler; ordering InitZone, PlayerSpawn, ACS 100), plus the existing duty_director.py/duty_flow.py lane. Cite them as static leads so way 2 is not started from zero.
- Unset-switch check for the host should also assert RefreshSpawns sends nothing and that the catalog object identity/contents equal QuestCatalog.Load(playable.json); the spec only checks the count 187.

## corrected_points
- 65917: two distinct Level rows with different positions are present (3838969, 3838970). Drop the 'recorded on one Level' gap; the remaining OPEN is whether both appear at once or after the object 2001006 is used.
- Quest-battle enemy names: write 'reference-tier nameCandidate (Sapphire legacy layout id, TC sheet name read by id)', not 'named'. Any in-field fight must carry that label and run tools/job_audit/check_enemy_names.py; the binding question stays open per docs/original-client-play.md:3255.
- Way 1 distances: about 19 yalms (QB35), 40 (QB37), 47 (QB11) between prompt object and boss. Label coordinate validity on the field map INFERRED (same bg path) and add a live observation: do the wave positions stand on floor in 134/141/148 (check QuestSpawnIssues).
- servedTerritoryId: read territory.survey.servedTerritoryId from the quest-battle JSON inside QuestTrialHost; do not extend QuestBattleDef.
- RefreshSpawns hook: desired = (EventEnemiesEnabled ? QuestFieldSpawns : empty) + Trial.ExtraSpawns(); call setQuestSpawns only when EventEnemiesEnabled or the trial is non-null. With the switch unset the method body must stay as it is today.
- Reachable: state that every listed quest downstream of an overlay quest becomes reachable while the switch is on, so the interim skill lock list changes. Either accept and log it, or keep the stripped capabilities visible to Reachable (a trial-only flag checked in QuestTrialHost.Create) so QuestPlayable stays as today.
- 66086: record both flags on scene 2 (quest-battle prompt and fade-out without fade-in). Keep it out of the first allow-list, as the spec already says, and add the fade as its own live observation.
- route_quest_eobj: state the filters explicitly. Keep the hand-over gate (OF_QUEST_ALLOW_HANDOVER) and refuse fade-out scenes unless the interaction is an allowed battle prompt; allow non-completing EObj interactions to play without sending a rules op.
- 66005: steps 2, 3 and 6 have empty scenes; seq 4 has flat scene 26, which the scene map attributes to EObj 2001734 (cutscene). The QB29 prompt (NPC 1002648, plan [17,19], order-dp, completesStep false) is in seq 3. NPCs 1002649/1002650 are in no npcs table (confirmed).
- 66004: change 'complete' to 'verify the shared UI8AL counter rule' (two kills of either name finish the step under QuestRules.Kill).
- 65948: needs OF_SCENES_NEW=1; two candidate interactions for 1002274 at the report step.
- Live prerequisites: OF_QUEST_TEST_AID=1 + questgrant for the chain, plus a level aid (OF_OWNER_TEST=1 setlevel) to the quest level: 4 for 66086, 5 for 66079/65981, 9 for 65665, 10 for 69389/65917/65913/65951.
- Hook table additions: QuestHost.cs gains one member to hold the trial (primary constructor at :23); event_flow.py gains one guarded import line; the _events_spawn hook must be `if f is not None and qt.on('eobj-spawn')` placed before :782. Program.cs:3023 is a single-line if-branch, so the KO hook needs braces edited on that line or a separate guarded statement after it.
- Layer 11's Program.cs hunk is at the duty boss-down loop (about lines 2530-2535), adjacent to the quest OnEnemyDefeated call at :2527-2528 and not at PlayerDownAndProgress. The spec's two Program.cs hunks (151-153, 3023) do not overlap it; the OnEnemyDefeated extension is correctly placed inside QuestHost.cs instead of Program.cs.
- ObjectSpawn byte 2: the code parameter is named targetable with default 1 (event_packets.py:126-127). The 'not selectable' reading is INFERRED from Kawari per work/e26/ref/eobj-area.md:84-89, with one supporting owner observation (exit circle not clickable at 1). Keep the measurement switch; do not change the default.
- Placed-kill (E) and K1 (D) spawn timing: both are adaptations of 'after the object succeeds'; label both and list the object trigger (2001006 for 65917, 2001261 for 65939, the five EObjs for 65938) as live observations.
- Verified line references that can be kept as cited: event_flow.py 199-213, 319-330, 352, 358, 501/511, 641-647, 741-747, 916-921, 947-956, 1178-1183; bridge_front.py 717-718, 768, 782, 792, 1926; scene_flow.py 213-221, 230-237, 287; QuestHost.cs 26, 27-32, 91-105, 177-193, 195-216; ClientQuests.cs FrontServedCapabilities, Reachable 106-117, Load throw at the 'kill without counter' line, Interact 330, Emote 384, BattleResult 397, IsK1Step 451; RunService.Quests.cs 23-35 and 61-74; FieldWorld.QuestSpawns.cs 22-25; Program.cs 148-153, 722, 2527-2528, 3023; RunService.cs 930.