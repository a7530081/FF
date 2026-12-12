# Spec: event-enemies (E28, v2 token `event-enemies`, partial today)

Read-only spec writer, 2026-12-12. Nothing was built, run or played for this spec. Marks: **MEASURED-live** (live session 3; `F` = line of
work/original-client-run/logs/play-1797112684-front.log as cited by work/e28/live3.md, `R` = play-1797112684-rules.log), **MEASURED-static**
(code, local TC data or decoded client Lua read now; file:line), **REFERENCE** (reference folder or emulator source, clue only), **INFERRED**,
**OPEN**. Engineering checks never prove client behaviour.

## 0. Problem in one paragraph

The rules host can already spawn the uncredited event enemies of a K1 step (kill step without an ENpc target) at their TC Level row and
credit their deaths by Level row; live3 played this end to end on 69389 with the allow-list switch `OF_QUEST_EVENT_ENEMIES=1`. Four things
keep the other 126 quests closed: (1) the capability is served in neither list (front `event_flow.SUPPORTED_CAPABILITIES`, rules
`QuestCatalog.FrontServedCapabilities`), only waived per allow-listed trial quest; (2) the quests are not in playable.json, and the lane
definitions use three different shapes for event enemies, often with the member list collapsed to one Level row; (3) K2 steps (event enemies
plus an ENpc target, 25 quests) never complete by design; (4) spawn timing is "sequence start" only, while the decoded client Lua shows that
every one of the 127 quests uses the BattleNpc-trigger pattern (range, object or NPC trigger, then enemies owned by the player). This spec
adds general serving behind a switch value, a canonical definition shape with a normaliser, the K2 rule, a trigger state machine with a
selectable spawn mode, the name check, and the tests.

## 1. Evidence

### 1.1 Live session 3 (69389 其名為屈伊伯龍男爵, save B, switches incl. `OF_QUEST_EVENT_ENEMIES=1`, `OF_QUEST_RANGE=1`)

| # | Fact | Source |
|---|---|---|
| L1 | After `questgrant 65866` and accept at 利奧弗里克 (handler 0x10f0d), UpdateQuest seq 1 `01000000 0d0f0100 02000000 00000000`. Front still says `steps unblocked []` (the kill step had no `scenesBlocked`, station_flow.py:236-241); the spawn works anyway | live3.md:91, F63447 |
| L2 | Spawn at step start (TEST AID travel to 141 (120, 29, -18)): `SPAWN enemy qq69389.1.4142933.1 '屈伊伯龍男爵三世' BNpcName 328 BNpcBase 355 ModelChara 0 NpcEquip 398 customize 60 idx 44 id 0x400002f8`, NpcSpawn op 198, 656 B, same bundle as the ambient 屈伊伯龍家侍衛 326 / 傭人 330 | live3.md:92, F64624 |
| L3 | Rendered (owner photo): name plates `10級 屈伊伯龍男爵三世`, `11級 屈伊伯龍家傭人`, `11級 屈伊伯龍家侍衛` x2, AoE circle, journal shows the kill ToDo | live3.md:93 |
| L4 | Client 434 inside the camp: `RANGE client 434 ... arg 8371791 handler 0x10f0d pos (127.23, 28.64, -19.00)`; record quest 69389 seq 1 Level row 8371791, `arg==row True, handler==quest True, packet pos inside True`; `no rules op ... (gate accept-no-counter, step type kill): logged only`. Our answer: EventStart 721 `03000010 00000000 0d0f0100 0a000000 ...` (target 0x10000003 player, handler, type 10) and EventFinish 177 `0d0f0100 0a 01 0000 4fbe7f00` (type 10, result 1, arg 0x7fbe4f = 8371791) and Conditions 792 byte0 0x02; no hang | live3.md:92, F65140-F65146 (log text range_flow.py:236-246) |
| L5 | First attempt the player died; baron not killed, no counter | live3.md:94, F67646-F67702 |
| L6 | After death + return (zone change) the baron is a NEW instance `qq69389.1.4142933.2`, the killed ambient 傭人 back at full HP | live3.md:166, R878, F70357 |
| L7 | Kill with `auto on`: `DEATH qq69389.1.4142933.2 held until its lethal hit lands (0.60 s)`; UpdateQuest 718 `01000000 0d0fff00 02000000 00000000` (seq 255) and QuestTracker 820 sent at the lethal hit, before the death ActorControls; then `DEATH ... killer 0x10000003`. Journal "report" | live3.md:96, F71680-F71718 |
| L8 | Hand-in at 利奧弗里克: return op 486 scene 5 params [1, 3539, 0, 0] (reward item 3539), LEVEL Lv13 | live3.md:97, F85557-F85571 |
| L9 | DEFECT (related): auto-battle kept engaging the camp's ambient mobs after the step was credited, the weakened player died again | live3.md:98, F72736-F83394 |

Verdict: spawn, name plate, kill credit, re-entry reset and hand-in are MEASURED-live for one K1 quest whose group is one member and whose
spawn moment is "sequence start". Nothing about K2, multi-member groups, object or NPC triggers was measured.

### 1.2 Code today (MEASURED-static)

| # | Fact | Source |
|---|---|---|
| C1 | Event enemy = kill entry with `eventEnemy.levelRow` and no counter; one member per distinct row; placement parsed only if `levelId == row`, `levelType == 9`, territory, `bnpcBaseId > 0`, 3 finite coordinates | src/Reimagined.Runs/ClientQuests.cs:11-19, :123-138, :191-203 |
| C2 | K1 = event enemies and `TargetNpcs.Count == 0`; done when every member row is in `Credited` and counted kills are full; K2 never completes by kills | ClientQuests.cs:496-505 |
| C3 | `EventEnemyGroup` = uncredited members of the current step; `EventEnemyKilled` refuses not-active / not-an-event-enemy / wrong-bnpcname / already-credited, sets the step's ToDo counter to the credited count (INFERRED), advances on K1Done | ClientQuests.cs:510-531 |
| C4 | Ordinary `Kill(bnpcName)` never credits an event enemy | ClientQuests.cs:577 |
| C5 | Capability list `{guild-join, scene-zone-move, hand-over, cutscene}`; `Reachable` refuses a quest with any other capability | ClientQuests.cs:105, :112-120 |
| C6 | `QuestFieldSpawns` = station field spawns + members of K1 steps only (with placement), level = quest level | src/Reimagined.Runs/RunService.Quests.cs:22-36 |
| C7 | `QuestEventEnemyKill` receipted op `quest-event-enemy-kill`; `QuestEventEnemies` query | RunService.Quests.cs:101-120 |
| C8 | `EventEnemiesOn = served capability OR StationEventEnemies`; `RefreshSpawns` after sync / accepted quest-op / emote / kill; `OnEnemyDefeated` credits a `qq<quest>.<seq>.<row>.<n>` id only when the active seq equals the spawn's seq; `abandon` only when on | src/Reimagined.OriginalFront/QuestHost.cs:25-46, :99, :123, :223-241 |
| C9 | Switch parse: `OF_QUEST_EVENT_ENEMIES == "1"` only | src/Reimagined.OriginalFront/StationTrial.cs:29, :45-55; Program.cs:30, :183-188 |
| C10 | `SetQuestSpawns(..., originalClientEventEnemies: true)`: territory filter, removes unwanted (disengages an engaged one), new instance id `q<key>.<n>` per spawn, hearing aggro 15 m, no respawn while the step wants it, v3 HP/strike rules | src/Reimagined.Server/FieldWorld.QuestSpawns.cs:17-63 |
| C11 | Kill hook: `questHost.OnEnemyDefeated(corpse.BNpcNameId, key, slainId)` | src/Reimagined.OriginalFront/Program.cs:2771 |
| C12 | Front: event enemies arrive on the ordinary enemy lane (`spawn` / `despawn` messages); NpcSpawn via `e3.p_npc_spawn(aid, idx, 2, 5, ...)` battalion 4, aggression 1, BNpcBase look from bnpc-models.json; DeleteActor 706 on despawn | work/original-client-run/bridge_front.py:3282-3338; e3_exp.py:71-96 |
| C13 | Front capability set and gate | work/original-client-run/event_flow.py:376-380 |
| C14 | Front waiver for allow-listed quests only (`station-trial.json`: 69389, 65938, 65951 carry `eventEnemies`) | station_flow.py:17-18, :191-246; data/original-client/quests/station-trial.json |
| C15 | Quest NPC talk on a `kill` step is finished without a scene (`nothing to do with NPC`); non-completing interactions are never chosen by `scene_interaction` | event_flow.py:366-367, :1035-1043 |
| C16 | Kill-step range record: client 434 is matched and only logged (`no rules op`); a server-position fallback exists for gated records | work/original-client-run/range_flow.py:229-250, :300-320 |
| C17 | `check_enemy_names.py` reads dungeons, field hunts, job trials, battle routes, fields, territory spawn tables and quest-battle adaptations; it does NOT read playable.json, trial/*.json or spawn-groups | tools/job_audit/check_enemy_names.py:64-150 |

### 1.3 Client Lua and TC data (MEASURED-static)

| # | Fact | Source |
|---|---|---|
| S1 | 69389 Lua (game_script/quest/038/xxawil083_03853.luab decoded): defines `ENEMY0 4142933`, `EOBJECT0 2001740`, `EVENTRANGE0 8371791`; `IsAcceptEvent` SEQ_1 accepts `p4 == EVENTRANGE0`, `p4 == ENEMY0`, `p3 == EOBJECT0`; `GetConditionId` for EVENTRANGE0 returns `EVENT_STATE_MOUNT_LIGHT`; scene 2 (EObj) = `LogMessage(LOG_MSG_EVENT_POP_MESSAGE 3240)` when `not IsBattleNpcOwner(player) and not IsBattleNpcTriggerOwner(...)`; `GetGimmickState` returns `IsBattleNpcTriggerOwner` | data/story/scenes/69389.json (defines, hooks, scene 2) |
| S2 | All 127 event-enemy quests' decoded Lua contain `IsBattleNpcTriggerOwner` (69+37+11+10; 48 also `IsBattleNpcOwner`; 106 an `EVENT_ACTION_*`) | data/story/scenes/<id>.json, counted now |
| S3 | Per event-enemy step, the non-enemy event sources the Lua accepts in that sequence (127 quests, 152 steps): K1 eobj 50, K1 eobj+talk 20, K1 eobj+range 17, K1 eobj+range+talk 13, K2 talk 16, K2 eobj+range+talk 7, K2 eobj+talk 3, no ENEMY accepted in that seq number ("lua-seq?", lane seq numbering differs or other hook) K1 14 / K2 12 | appendix A, scratch derivation from `IsAcceptEvent` conditions |
| S4 | Member collapse: in 45 steps the definition has fewer distinct Level rows than the Lua `ENEMYn` defines accepted in that seq (e.g. 65850 seq 3: definition 4 x row 3633023; Lua ENEMY1-4 = 3633023, 4087070, 4087071, 4087072; ToDo "調查貨車 使用斧術打倒隨之出現的魔物"); 74 equal; 3 differ otherwise (65855 s4/s5, 66611 s7) | lane FINAL 65850.json seq 3; data/story/scenes/65850.json defines |
| S5 | Codex independently found the same collapse (65917, 65797, 65977) and recomputed native slots | work/codex/arr-base/09-event-enemy/spec.md (第 10 層更正); work/codex/arr-base/10-kill-binding/native-levels.json |
| S6 | 65584 Lua: SEQ_2 accepts EOBJECT0 2000883 and ENEMY0 2320919; scene defines `SEQ_2_EOBJECT0_EVENTACTIONOK 100` / `..._EVENTACTIONNO 99`; EVENT_ACTION_SEARCH 1 (object cast, then enemy) | data/story/scenes/65584.json defines/hooks |
| S7 | K2 pattern, 66604 戰神之槍: SEQ_1 accepts ACTOR1 1007856 and ENEMY0 4307741; ToDo seq 1 "和布呂斯蒙對話", seq 2 "再次和布呂斯蒙對話"; the seq-1 talk interaction (scene 2) does not complete the step | data/story/scenes/66604.json; job-DRG FINAL 66604.json |
| S8 | Lane definition shapes: (A) `kills[].eventEnemy{levelRow, placement{levelId, territoryId, mapId, position, yaw, radius, levelType 9, object, eventId}}` (590 entries); (B) step `eventEnemies[]{levelRow, bnpcBaseId, bnpcNameId, name, spawnAtSeq, despawnAtSeq, levelSheet{...}}` (class-LNC, gap-cap-3 ...); (C) wrapper `{definition:{steps...}}` (gap-data-6, job-PLD ...); `eventEnemy: true/false` without a row (job-SMN, 9+3) | work/e27/lanes/*/FINAL/*.patch, extracted now |

### 1.4 Reference (clue only)

- REFERENCE Sapphire 3.3 ManFst401 `onBNpcKill`: setUI8 + setSeq per layout enemy (already the basis of K1, ClientQuests.cs:496-499).
- REFERENCE reference folder R10 `modules/quest_dispatch/source/sapphire/.../ClsCnj001.cpp:88` (click goes to the success scene, enemy created
  from the layout id near line 200), as quoted by Codex work/codex/arr-base/09-event-enemy/spec.md (R10 section). Not executed, not followed.
- REFERENCE (from memory of the Sapphire IPC struct, not found locally): NpcSpawn carries a Level/layout id right after BNpcName
  (common +0x38). OPEN: no local trace or TC disassembly confirms the offset; see variant V5.

## 2. Packets

Nothing new is invented on the wire. The capability reuses carriers that live3 measured.

### 2.1 Client -> server

| Op | Size | Layout | Use here | Mark |
|---|---|---|---|---|
| 766 Talk | 16 | +0 u64 target (low dword actor/instance id, +4 u8 type 1), +8 u32 handler (quest id 0x1xxxx), +0xc u32 (0 for NPCs and objects; 0xc3180000 once on a stele) | NPC trigger (K2 / ACTOR) and EObj trigger | MEASURED-live F17046, F23203, F54707 |
| 119 CT 3 | 32 | +0 u32 3, +4 u32 target low | precedes the EObj Talk 0.36-0.66 s | MEASURED-live F23187 |
| 486 / 710 / 702 return | 16/24/40 | +0 handler, +4 u16 scene, +6 u8 status, +7 u8 count, +8 params | end of the trigger scene; status 0x38/0x39 = interrupted | MEASURED-live F17069, F23223, F55756 |
| 434 WithinRange | 24 | +0 u32 arg (= Level row of the quest's EVENTRANGEn), +4 u32 handler (quest), +8 f32 x, y, z | range trigger | MEASURED-live F65140 (layout docs/original-client-event-packets.md:156) |
| 364 OutsideRange | 24 | same | leaving the range (not used for state; logged) | MEASURED layout, never seen live |
| 473 ActionRequest, 119 CT (engage) | - | existing combat path | killing the enemies | MEASURED-live (live3 item 4) |

### 2.2 Server -> client

| Op | Size | Layout | Use here | Mark |
|---|---|---|---|---|
| 198 NpcSpawn | 656 | 16-B head (+8 aggression) + CommonSpawn at +0x10: +0x30 BNpcBase, +0x34 BNpcName, +0x40 director 0, +0x44 owner, +0x4c hp/hpMax, +0x5a mp, +0x60 ModelChara u16 + rot u16, +0x6e spawn index, +0x6f mode 1, +0x71 kind 2, +0x72 subkind 5, +0x75 battalion 4, +0x76 level, +0x1f0 pos f32x3, +0x232 name[32], +0x252 customize[26] (ModelChara 0), NpcEquip via `dress` | member spawn | MEASURED-live F64624 (name plate L3); builder e3_exp.py:71-93, bridge_front.py:3296-3316 |
| 706 DeleteActor | 8 | u8 spawn index, 3 pad, u32 actor id | member removed (step change, abandon, zone) | MEASURED (existing path, bridge_front.py:3328-3333) |
| 872 Effect / 589 UpdateHpMpTp / 921 ActorControl (death set) | - | existing | combat and death | MEASURED-live F71680-F71718 |
| 718 UpdateQuest | 24 | +0 u8 slot, +4 entry16: u16 quest-0x10000, u8 seq, u8 flags, u8 accept class, pad, u16 marker a, u16 marker b, +0xa six UI8 bytes | credit / advance | MEASURED-live F71681; event_packets.py:247-274 |
| 820 QuestTracker | 24 | existing | after UpdateQuest | MEASURED-live F71681 |
| 721 EventStart / 177 EventFinish | 24 / 16 | 721: u64 target, u32 handler, u8 type, u8 flags, u32 arg at +0x10; 177: u32 handler, u8 type, u8 result, u32 arg at +8 | answer to a range trigger: type 10, target player, arg = range row, result 1 | MEASURED-live F65144-F65146 (no hang) |
| 792 Conditions | 16 | byte0 | after EventFinish, unchanged | MEASURED-live F65146 |
| EventPlay family | - | event_packets.py:82-92 | trigger scene of an NPC / EObj (SceneRun) | MEASURED-live for talk and EObj scenes |

New bytes: none in the default variant. Variant V5 writes one u32 into the existing NpcSpawn (INFERRED, off by default).

## 3. Rules-host protocol additions (QuestHost.cs, JSON lines, front <-> rules)

| Message | Fields | Answer | Notes |
|---|---|---|---|
| quest-op `event-enemy-arm` (new) | ctx, questId, seq, trigger (`range` / `eobj` / `talk`), levelRow? (range), eobj? + instance? (eobj), npc? (talk) | quest-result {accepted, reason, entry, armed:[levelRow...]} | refusals: `not-active`, `wrong-seq`, `not-an-event-enemy-step`, `not-a-trigger` (source not in the step's trigger list), `already-armed` (accepted=true, no change: idempotent), `spawn-mode-step` (accepted=true, no change). Accepted -> RefreshSpawns |
| quest-op `event-enemies` (new query) | ctx, questId | {type:"quest-result", accepted:true, members:[{levelRow, bnpcNameId, name, credited, alive, armed}], mode} | tests and TEST AID |
| quest-op `talk` on a K2 step (changed meaning) | unchanged fields | with K2=`kill-after-talk` records the talk (`TalkDone`) without advancing; other modes: unchanged refusal `not-a-talk-step` | |
| quest-op `abandon` | unchanged | | served whenever event enemies are on in any mode (QuestHost.cs:99) |
| internal kill credit | unchanged (QuestHost.OnEnemyDefeated -> QuestEventEnemyKill) | quest-update | same seq check (QuestHost.cs:232) |
| quest-state | unchanged | | no new bytes in the active list |

TEST AID (play-control.txt, labelled TEST AID in the log): `questarm <quest>` (arms the current step with trigger `testaid`) and
`questenemies <quest>` (prints the query).

## 4. Switches (all default off in Play-Original.cmd; read on every call, never cached)

| Switch | Values | Meaning | Play-Trial |
|---|---|---|---|
| `OF_QUEST_EVENT_ENEMIES` | unset/`0` off; `1` = today (allow-list waiver only, byte-identical); `all` = general serving: the token is served in BOTH lists (front `served_capabilities()`, rules `QuestCatalog.Served`), allow-list quests keep working | `all` |
| `OF_QUEST_EVENT_ENEMIES_SPAWN` | `step` (default when unset) = members of the current step spawn when the step becomes current (MEASURED-live mechanism, L2/L7); `trigger` = spawn after the step's first trigger (range 434, EObj scene return, NPC talk scene return), steps without a derivable trigger spawn at step start (INFERRED original, V1) | `step` |
| `OF_QUEST_EVENT_ENEMIES_K2` | `kill` (default) = a K2 step advances when the group is dead; `kill-after-talk` = also needs the step NPC talk; `off` = today (K2 never advances, its quests stay closed) | `kill` (INFERRED, V2) |
| `OF_QUEST_EVENT_ENEMIES_MEMBERS` | `lua` (default) = the step's members are the Lua `ENEMYn` rows accepted in that seq (definition rows plus `luaOnly` rows); `def` = only the definition's distinct rows (today) | `lua` (INFERRED, V3) |
| `OF_QUEST_EVENT_ENEMIES_LEVELID` | unset/`0` = NpcSpawn common +0x38 stays 0 (MEASURED-live bytes); `1` = write the member's Level row there | unset (V5) |

`all` implies the trigger scenes of section 6.3 are routed (front). Only `OF_QUEST_EVENT_ENEMIES=all` changes what is offered; the four
sub-switches change behaviour only when event enemies are on.

## 5. Quest-definition fields (canonical, playable.json and trial/<id>.json)

Keep the existing shape (A) as the only shape the hosts read; the normaliser converts (B), (C) and `eventEnemy:true` into it.

Per kill entry (existing, unchanged keys): `bnpcNameId`, `name` (verbatim TC BNpcName), `qty: 0`, `counter: null`, `bnpcBaseId`,
`eventEnemy: {levelRow, placement:{levelId, territoryId, mapId, position[3], yaw, radius, levelType: 9, object, eventId}, evidence}`,
`nameEvidence`. New optional keys on the kill entry: `luaDefine` ("ENEMY1"), `luaOnly` (true when the row comes only from the Lua accept
list), `nameBinding` (`definition` | `same-base-same-step` INFERRED).

New optional step keys (absent = today's behaviour):

```json
"eventEnemyStep": {
  "kind": "K1" | "K2",
  "triggers": [
    {"kind": "range", "levelRow": 8371791, "luaDefine": "EVENTRANGE0"},
    {"kind": "eobj", "eobjBaseId": 2001740, "luaDefine": "EOBJECT0", "scenes": [2], "battleNpcTrigger": true},
    {"kind": "talk", "enpcBaseId": 1007856, "luaDefine": "ACTOR1", "scenes": [2]}
  ],
  "advance": "group-dead",
  "evidence": "client-lua IsAcceptEvent seq N (data/story/scenes/<id>.json) + Quest listener + Level"
}
```

Normaliser `tools/original-client/quests/event_enemy_groups.py` (new; reads lane FINAL definitions via the integrator's merged tree,
definitions-e25d.json, trial/*.json, data/story/scenes/<id>.json, the TC Level/BNpcName/BNpcBase sheets via tools/job_audit/local_excel):

1. Unwrap (C); convert (B) `eventEnemies[]` + `levelSheet` into (A) kill entries; `eventEnemy: true` without a row -> member `unresolved`.
2. For each kill step with event enemies, read the Lua `IsAcceptEvent` positive terms of that seq: `ENEMYn` -> members, `EVENTRANGEn` ->
   range triggers, `EOBJECTn` -> eobj triggers, `ACTORn` -> talk triggers (K2 if the step has a target ENpc). Defines give the values.
3. Member list = union of definition rows and Lua `ENEMYn` rows with value > 1000 (values like `ENEMY0 5` in 65850 are not Level rows:
   kept in `evidence`, never spawned). Every row must be a Level row of Type 9 in the quest's territory; placement from the Level sheet.
4. Name: a Lua-only row whose Level `Object` (BNpcBase) equals a named member's `bnpcBaseId` in the same step inherits that BNpcName with
   `nameBinding: same-base-same-step` (INFERRED); any other unnamed member keeps `bnpcNameId: null` and the quest stays closed with gate
   `event-enemy-unnamed`. A member without placement -> gate `event-enemy-no-placement`. Never take a name from another quest.
5. Seq-number mismatch (Lua has no ENEMY accepted in that seq: "lua-seq?", 26 steps) -> keep the definition rows, `triggers: []`
   (= step-start spawn in every mode), and log `lua-seq-mismatch` for review.
6. Write `data/original-client/quests/event-enemy-groups.json` (generated; schema `e28-event-enemy-groups/1`, one record per quest/seq with
   members, triggers, gates, sources and sha256 of each input) and merge into playable.json entries at build time. Cross-check against
   Codex native-levels.json (read-only) and report differences; Codex is never the source of a row.
7. A quest is servable for this capability only if every event-enemy member of every step is named and placed. Otherwise the gate is
   written into the quest's `gates` and the v2 status keeps it closed with the exact reason.

## 6. State machine

### 6.1 Rules host (per character, per active quest step with event enemies)

States per step: `Idle` (step not current) -> `Waiting` (current, not armed) -> `Armed` (spawn wanted) -> `Done` (advanced).

- Step becomes current (accept, talk, interact, advance, grant, login sync): mode `step` or no trigger -> `Armed` at once; mode `trigger`
  with triggers -> `Waiting`.
- `event-enemy-arm` (valid trigger of this step) in `Waiting` -> `Armed`; in `Armed` -> no change (`already-armed`).
- `Armed`: `QuestFieldSpawns` returns every uncredited member whose territory is the session's (both K1 and K2; today K1 only, C6).
  `IsK1Step` stays as is; add `IsEventEnemyStep(st) = st.Kills.Any(IsEventEnemy)` and use it in QuestFieldSpawns and EventEnemyKilled.
- Member death (OnEnemyDefeated, same seq): add row to `Credited`, set the step ToDo counter (unchanged rule), then:
  - K1: advance when K1Done (unchanged).
  - K2 `kill`: advance when every member is credited (and counted kills full).
  - K2 `kill-after-talk`: advance when every member is credited AND `TalkDone`; a talk after the group is dead advances.
  - K2 `off`: today's behaviour.
- Advance clears `Credited` (existing), `TalkDone` and the arm. Abandon removes the quest; spawns removed by RefreshSpawns.
- Zone change / logout: the arm is in memory only (QuestHost dictionary keyed by quest+seq), cleared on zone change in mode `trigger`
  (original re-trigger: INFERRED); `Credited` persists (saved; existing). Mode `step` re-arms at once (re-spawn as MEASURED-live L6).
- `TalkDone` is saved inside `QuestProgress` only when K2=`kill-after-talk` sets it (new nullable field, omitted when null, so saves
  without it keep their bytes, as the existing `Credited` rule).
- Monsters: unchanged FieldWorld rules (C10): hearing 15 m, never respawn while wanted, dead stays dead, disengage when unwanted.

### 6.2 Front (Python)

- Offer gate: `served_capabilities()` = `SUPPORTED_CAPABILITIES` plus `event-enemies` when `OF_QUEST_EVENT_ENEMIES=all`; replace the
  direct uses at event_flow.py:376-380 and the `tm.install(..., SUPPORTED_CAPABILITIES)` argument (event_flow.py:668) with the function.
  station_flow.apply keeps waiving for `1`; with `all` the capability is not closed, so nothing to waive.
- Spawn/despawn: no change (rules `spawn` / `despawn` messages, C12).

### 6.3 Trigger routes (front, only when event enemies are on)

1. NPC trigger (K2, or K1 with an ACTOR trigger): in `_route_Quest`, before the `nothing to do with NPC` finish (event_flow.py:1040), if
   the current step has `eventEnemyStep` with a `talk` trigger for `base`, play that interaction's scenes with SceneRun (new mode
   `ee-trigger`; the interaction is the non-completing one of the scene map, so call `docs.interaction(qid, seq, actor_id=base)` directly,
   not `scene_interaction`, which skips non-completing ones, event_flow.py:366). On the last scene's return send
   `quest-op event-enemy-arm {trigger:"talk", npc}` (K2 `kill-after-talk`: also `quest-op talk`), then one EventFinish. In mode `step` the
   scene is still played (so the NPC is not silent) and no arm is sent. Status 0x38/0x39 returns end the session without an arm.
2. EObj trigger: in `station_flow.route_quest_eobj` (station_flow.py:481), a click whose object is an `eobj` trigger of the current
   kill step plays its scene(s) and then sends the arm (mode `trigger`). The object route itself (carrier C1, MEASURED-live) is owned by the
   eobj-interact capability; without that route the step spawns at step start (no stall).
3. Range trigger: in range_flow.py:242-247, a matched record of a kill step whose row is a `range` trigger sends
   `event-enemy-arm {trigger:"range", levelRow}` (mode `trigger`) instead of `no rules op`; the EventStart/EventFinish type 10 answer stays
   byte-identical (L4). The server-position fallback (range_flow.py:300-320) arms too, so a missing 434 cannot stall the step.
4. Safety: mode `trigger` also arms when the player is within the member's Level `radius` + 20 m of any member placement for 2 s
   (implementation_choice; prevents a stall when a trigger route is unserved).

## 7. Alternative variants (each selectable)

| V | Question | Default (why) | Alternative | Switch |
|---|---|---|---|---|
| V1 | Spawn moment | `step`: MEASURED-live to work end to end (L2-L8); never stalls | `trigger`: Lua accept lists (S1-S3, S6) and the BattleNpc-trigger Lua (S1, S2) suggest the original spawns on range / object / NPC trigger. INFERRED | `OF_QUEST_EVENT_ENEMIES_SPAWN` |
| V2 | K2 completion | `kill`: the next seq's ToDo is "talk again" (S7), the Lua accepts ENEMY in the K2 seq; INFERRED | `kill-after-talk` (stricter), `off` (today) | `OF_QUEST_EVENT_ENEMIES_K2` |
| V3 | Group members | `lua`: client-script ENEMYn rows (S4, Codex S5 agrees the definitions collapsed rows); INFERRED that all listed rows spawn and must die | `def` (today's rows) | `OF_QUEST_EVENT_ENEMIES_MEMBERS` |
| V4 | Owner of the spawn | owner field 0 (MEASURED-live bytes) | owner = player actor id (Lua `IsBattleNpcOwner`, S1). OPEN: may change the client's claim colour or make the NPC look friendly; not added as a switch until a capture shows the original owner field | none (documented OPEN) |
| V5 | Level id in NpcSpawn | 0 (MEASURED-live bytes) | member Level row at common +0x38 so the client's `IsAcceptEvent(p4 == ENEMYn)` can match it (quest marker on the name plate). INFERRED / offset OPEN | `OF_QUEST_EVENT_ENEMIES_LEVELID=1` |

## 8. Name and spawn-source checks

- Extend tools/job_audit/check_enemy_names.py: a new block reads data/original-client/quests/playable.json and trial/*.json; for every kill
  entry with `eventEnemy.levelRow`: `check("quest-event-enemy.<quest>.<seq>", levelRow, {"bnpcName": bnpcNameId}, name)`; plus issues when
  `placement.object != bnpcBaseId`, `placement.levelType != 9`, `placement.levelId != levelRow`, or `bnpcNameId` is null on a quest that
  is in playable.json. Record `nameEvidence`/`nameBinding` in the report (questEventEnemyNameStatus) like questBattleNameStatus.
- Run it after every generation of event-enemy-groups.json / playable.json and after any lane merge (AGENTS.md rule).
- Evidence separation (AGENTS.md): placement evidence = Quest listener + Level row (+ Lua define); name evidence = definition
  `nameEvidence` or `same-base-same-step`; BNpcBase/ModelChara from the Level `Object` and bnpc-models.json; kept as separate fields.

## 9. Offline tests to write

Rules (tests/Reimagined.Quests.Checks, temp save dirs only):

1. Switch parse: unset/0/1/all/garbage for each of the five switches; `1` keeps today's served set; `all` adds the token to `Served` and
   `Reachable` turns true for a quest whose only extra capability is event-enemies.
2. K1 multi-member (65850-like fixture, 4 rows): advance only after the 4th distinct row; repeated row `already-credited`; wrong BNpcName
   refused; a field kill of the same BNpcName credits nothing; ToDo counter 1..3 then cleared on advance.
3. K2 `kill` / `kill-after-talk` / `off` on a 66604-like fixture: advance rules as 6.1; `talk` before / after the kills.
4. Spawn modes: `step` -> QuestFieldSpawns lists the members at step start (also K2); `trigger` -> empty until a valid arm, `not-a-trigger`
   for a foreign row/NPC/EObj, `already-armed` idempotent, arm cleared by a zone change, step without triggers spawns at once.
5. Members `lua` vs `def` on the same fixture (luaOnly rows in/out).
6. Save bytes: a career without event enemies and with `def`/`step` keeps identical bytes (extend the existing e25d K1 save check);
   `TalkDone` omitted when null.
7. Abandon removes spawns; seq mismatch in OnEnemyDefeated (`qq<q>.<oldseq>...`) credits nothing (QuestHost.cs:232).
8. FieldWorld: re-entry after death gives a new instance id and full HP (L6 behaviour); a credited member is not re-spawned; an engaged
   member of an ended step is disengaged and removed.

Front (work/original-client-run, new test_event_enemies.py; no sockets, or ephemeral loopback ports only):

9. `served_capabilities()` per switch value; `_available` offers an event-enemies-only quest only with `all`.
10. K2 NPC trigger: Talk 766 fixture `<npc instance> 01000000 <handler> 00000000` on a kill step -> EventStart + SceneRun of the
    non-completing scene -> return op 486/710 -> `event-enemy-arm` sent (mode trigger) / not sent (mode step) -> exactly one EventFinish;
    status 0x38 return -> no arm.
11. Range: 434 fixture `4fbe7f00 0d0f0100 <x y z>` for 69389 seq 1 -> arm sent in mode trigger; the EventStart/EventFinish/792 bytes equal
    the live3 golden (F65144-F65146) in both modes.
12. NpcSpawn golden: the live3 baron spawn payload (F64624 bundle) is byte-identical with LEVELID unset; with `1` only common +0x38 differs.
13. EObj trigger through `route_quest_eobj` with OF_QUEST_EOBJ=1 (fixture from F23187/F23203) -> arm in mode trigger.

Tooling:

14. Normaliser: shapes A/B/C and `eventEnemy:true`; 65850 seq 3 becomes 4 members with Level-sheet placements; ENEMY0=5 ignored; unnamed
    Lua-only member with a different base -> gate `event-enemy-unnamed`; output is deterministic (sha256 stable).
15. check_enemy_names.py: a mutated `name` in a fixture copy of playable.json fails with an issue on route `quest-event-enemy.*`.
16. Replay (ephemeral loopback, temp state): rules host + front self-test bridge, `questgrant 65866` + accept 69389, zone 141, expect a
    `spawn` of `qq69389.1.4142933.*`, kill it, expect UpdateQuest entry bytes `0d0fff00` (L7). Run with each spawn mode.

All of these run in `sh work/e14/run-suites.sh work/e28/w-<stage> fast`. None of them shows client behaviour.

## 10. Quests unblocked (2.0; definition source = lane FINAL, see appendix A)

Lane choice: every lane named below has FINAL/READY.md; use FINAL. Codex takeover2 exists for gap-data-3 (Codex's six names, BNpcName 901
棱柱礦爬蟲 / 3179 第六大隊魔導先鋒, already merged into FINAL: needed by the name rule), gap-data-6 and gap-cap-4 (merged into FINAL; scope and
ids identical), gap-order-4 and gap-order-6 (audit-only, nothing to take). So FINAL is chosen in all five; reason: it already contains the
Codex corrections and keeps the lane checkers.

With `OF_QUEST_EVENT_ENEMIES=all` and the definitions merged (other gates of each quest still apply; status after this capability in brackets):

- Event-enemies is the only closed token and the data is complete, K1 (27): 65850, 65851 (class-MRD), 65904 (gap-data-6), 65938
  (definitions-e25d, +trial), 65951 (gap-order-3, +trial), 65959 (gap-data-2), 66039 (gap-data-3), 66054, 66463, 66616, 66619, 66882, 66888
  (definitions-e25d), 66246, 66518, 66603 (gap-order-4), 66586, 66588, 66589 (job-WAR), 66592, 66593, 66594, 67568 (job-PLD), 66607 (job-DRG),
  66622, 66623 (job-BRD), 66995 (gap-data-5). [-> playable-untested unless an order-dp / scene gate of their own remains]
- Only token, K2 (12, need V2 `kill` or `kill-after-talk`): 66157, 66311, 66314, 66335 (definitions-e25d), 66446 (gap-order-6), 66604,
  66605, 67225 (job-DRG), 66637 (job-SCH), 67249 (job-BRD), 67562 (job-MNK), 69419 (gap-cap-4).
- Only token but still closed (5): 65843 礦石狂 (no event-enemy members in any definition; counter policy OPEN, stations-5-16.md:72),
  66587 / 66617 / 66894 (missing-data gates of their own), 66629 (unnamed + no placement).
- 69389 (gap-cap-3 lists eobj-interact as well; the trial definition played to the end with event enemies only, L1-L8): open with `all`
  through trial/69389.json; the gap-cap-3 definition needs its non-completing EObj 2001740 re-tagged (it is a range/BattleNpc trigger, S1).
- With eobj-interact served as well (its own spec): 60 more quests list exactly eobj-interact + event-enemies; 32 of them use objects only
  as non-completing triggers inside kill steps, so with V1 `step` they need no object route at all (69389 precedent) - the normaliser
  marks such objects `eobjRole: spawn-trigger` so the eobj spec can drop the token for them (3 of the 32 stay closed for data: 65583, 65646, 65917). The other 23 quests need quest-battle, emote,
  use-action, wait-at-location, event-npc or instance-duty too (appendix A).
- Per-member data repairs before opening: 45 steps get Lua-only rows (S4; list in appendix A column "m"); 8 quests have unnamed members
  (65684, 65801, 65855, 66098, 66601, 66611, 66613, 66629); 2 have members without placement (66629, 66630); 8 have no members at all
  (65646, 65797, 65798, 65824, 65843, 65889, 65917, 65939) - stay closed with that exact gap.

## 11. Live checklist lines (to add to work/e28/live-checklist.md by the implementer)

- event-enemies K2 (INFERRED, `OF_QUEST_EVENT_ENEMIES_K2=kill`): on 66604 seq 1 talk to 布呂斯蒙, kill the enemy; check the journal moves
  to "再次和布呂斯蒙對話" with no extra talk; alternative `kill-after-talk`.
- event-enemies members (INFERRED, `OF_QUEST_EVENT_ENEMIES_MEMBERS=lua`): on 65850 seq 3 look how many 平原闊步龍 appear and whether the step
  ends after the last; alternative `def` (one member).
- event-enemies spawn moment (INFERRED alternative): with `OF_QUEST_EVENT_ENEMIES_SPAWN=trigger` on 69389, check the baron appears only
  after entering the camp (434) and that nothing hangs; default `step`.
- event-enemies Level id (INFERRED, off): with `OF_QUEST_EVENT_ENEMIES_LEVELID=1` check whether a quest icon shows on the baron's name
  plate; compare with unset.
- event-enemies general serving (MEASURED-live mechanism, generalised data INFERRED): on one other K1 quest (e.g. 65951 seq 2 盧恩族拍岸手),
  check the name plate text equals the TC name and the journal advances on the kill.

## 12. OPEN

- Original spawn moment, and whether a range or object trigger re-arms after leaving the area (V1).
- K2 completion rule (V2) and how many Lua-listed members spawn / must die (V3), e.g. 65850 ENEMY0 = 5.
- NpcSpawn owner and Level-id fields (V4, V5); LogMessage 3240 text not read.
- 26 "lua-seq?" steps (Lua seq numbering vs lane seq numbering) need a per-quest check.
- Auto-battle after a credited step (L9) belongs to the quest-aware roam work; this capability only exposes the members (`event-enemies`
  query) for it.

## Appendix A. All 127 quests with the event-enemies token (arr-quest-status-v2.json)

Columns: id, name, kind, level, other closed tokens (`only` = none), v2 state, definition source used here (`lane:` = lane FINAL, `alt:` =
another lane's FINAL, `definitions-e25d` = data/original-client/quests/definitions-e25d.json, `+trial` = trial/<id>.json exists), steps
(`s<seq> K1|K2 <Lua-accepted triggers> m<definition rows>[/lua<Lua ENEMY rows>]`), blockers of this capability. Derived now from the lane
patches, definitions-e25d.json and data/story/scenes/<id>.json (MEASURED-static; trigger meaning INFERRED).

| id | name | kind | lv | other closed | v2 state | source | event-enemy steps | blockers |
|---|---|---|---|---|---|---|---|---|
| 65843 | 礦石狂 | main | 4 | only | waiting | none | - | no-members |
| 65850 | 斧術的基石 | class | 10 | only | waiting | lane:class-MRD | s3 K1 eobj m1/lua4 | ok |
| 65851 | 斧術的基石 | class | 10 | only | waiting | lane:class-MRD | s3 K1 eobj m1/lua4 | ok |
| 65904 | 帝國軍迎擊作戰 | main | 50 | only | waiting | lane:gap-data-6 | s3 K1 lua-seq? m3; s4 K1 lua-seq? m3 | ok |
| 65938 | 土地的希望 | main | 10 | only | waiting | definitions-e25d +trial | s1 K1 eobj m1/lua2 | ok |
| 65951 | 不見蹤影的造船師 | main | 10 | only | waiting | lane:gap-order-3 +trial | s2 K1 eobj+talk m1/lua3 | ok |
| 65959 | 臨時護衛 | main | 50 | only | waiting | lane:gap-data-2 | s4 K1 lua-seq? m1; s7 K1 lua-seq? m2; s10 K1 lua-seq? m1 | ok |
| 66039 | 奪回娜夏孔雀石！ | main | 10 | only | waiting | lane:gap-data-3 | s1 K1 eobj m1/lua3 | ok |
| 66054 | 遠方來客 | main | 35 | only | waiting | definitions-e25d | s1 K1 eobj m1 | ok |
| 66157 | 同謀之影 | main | 19 | only | waiting | definitions-e25d | s2 K2 eobj+range+talk m2 | K2 |
| 66246 | 誘人的特產 | main | 20 | only | waiting | lane:gap-order-4 | s2 K1 eobj m1 | ok |
| 66311 | 異邦的羈絆 | main | 27 | only | waiting | definitions-e25d | s3 K2 talk m1 | K2 |
| 66314 | 威爾雷德的邀請 | main | 27 | only | waiting | definitions-e25d | s1 K2 talk m2 | K2 |
| 66335 | 推理的熱情 | main | 28 | only | waiting | definitions-e25d | s1 K2 eobj+range+talk m1 | K2 |
| 66446 | 洗清嫌疑 | main | 38 | only | waiting | lane:gap-order-6 | s1 K2 talk m1 | K2 |
| 66463 | 炊事前線 | main | 39 | only | waiting | definitions-e25d | s1 K1 eobj m1/lua2 | ok |
| 66518 | 尋找畢格斯 | main | 44 | only | waiting | lane:gap-order-4 | s2 K1 eobj m1/lua3 | ok |
| 66586 | 破壁 | job | 35 | only | waiting | lane:job-WAR | s2 K1 eobj+range m1 | ok |
| 66587 | 原始熔岩 | job | 40 | only | missing-data | lane:job-WAR | s2 K1 eobj+talk m2/lua8 | ok |
| 66588 | 英雄巡禮 | job | 45 | only | waiting | lane:job-WAR | s1 K1 eobj+range m3; s4 K1 eobj+range m1 | ok |
| 66589 | 較量 | job | 45 | only | waiting | lane:job-WAR | s1 K1 eobj+range m1 | ok |
| 66592 | 敬仰的背影 | job | 35 | only | waiting | lane:job-PLD | s1 K1 eobj m1/lua5 | ok |
| 66593 | 失望、憤怒、責任 | job | 40 | only | waiting | lane:job-PLD | s1 K1 eobj m1/lua5 | ok |
| 66594 | 勾心鬥角 | job | 45 | only | waiting | lane:job-PLD | s1 K1 eobj+range m2/lua8 | ok |
| 66603 | 龍眼 | job | 30 | only | waiting | lane:gap-order-4 | s5 K1 eobj+range m1/lua2 | ok |
| 66604 | 戰神之槍 | job | 35 | only | waiting | lane:job-DRG | s1 K2 talk m1 | K2 |
| 66605 | 無法抹消的爪痕 | job | 40 | only | waiting | lane:job-DRG | s1 K2 talk m2/lua5 | K2 |
| 66607 | 邪龍之聲 | job | 45 | only | waiting | lane:job-DRG | s1 K1 eobj m1 | ok |
| 66616 | 森林的哀嘆 | job | 35 | only | waiting | definitions-e25d | s1 K1 eobj+range m1/lua3 | ok |
| 66617 | 角尊的榮譽 | job | 40 | only | missing-data | alt:blk-msq-missing | s2 K1 eobj+range+talk m3/lua4 | ok |
| 66619 | 惡徒的報應 | job | 45 | only | waiting | definitions-e25d | s3 K1 eobj+range+talk m3 | ok |
| 66622 | 弓兵的戰歌 | job | 35 | only | waiting | lane:job-BRD | s1 K1 eobj m3 | ok |
| 66623 | 光陰神的境地 | job | 40 | only | waiting | lane:job-BRD | s1 K1 eobj m2 | ok |
| 66629 | 黑色召喚士的暗影 | job | 40 | only | missing-data | lane:job-SMN | s1 K2 talk m0/lua3 NONAME NOPOS | unnamed,no-placement,K2 |
| 66637 | 軍事學治療法 | job | 45 | only | waiting | lane:job-SCH | s2 K2 talk m1/lua2 | K2 |
| 66882 | 水晶失竊事件 | main | 50 | only | waiting | definitions-e25d | s2 K1 eobj+talk m2/lua4 | ok |
| 66888 | 前往烏爾達哈 | main | 50 | only | waiting | definitions-e25d | s2 K1 eobj+talk m1 | ok |
| 66894 | 逝於海中的生命 | main | 50 | only | missing-data | lane:gap-data-3 | s2 K1 eobj+range+talk m3 | ok |
| 66995 | 風霜驟臨 | main | 50 | only | waiting | lane:gap-data-5 | s3 K1 lua-seq? m2 | ok |
| 67225 | 飛躍極限 | job | 50 | only | waiting | lane:job-DRG | s1 K2 eobj+range+talk m1 | K2 |
| 67249 | 一路向西 | job | 50 | only | waiting | lane:job-BRD | s4 K2 lua-seq? m1 | K2 |
| 67562 | 全新的脈輪 | job | 50 | only | waiting | lane:job-MNK | s3 K2 lua-seq? m1; s5 K2 lua-seq? m1 | K2 |
| 67568 | 尋找聖劍 | job | 50 | only | waiting | lane:job-PLD | s3 K1 lua-seq? m1 | ok |
| 69419 | 手握武器的人們 | main | 50 | only | waiting | lane:gap-cap-4 | s1 K2 talk m5/lua7 | K2 |
| 65571 | 勇氣之卵石 | class | 10 | eobj-interact | waiting | lane:class-LNC | s1 K1 eobj+range m2; s2 K1 eobj+range m2 | ok |
| 65583 | 無懼的尖槍 | class | 5 | eobj-interact | missing-data | lane:class-LNC | s1 K1 eobj m8; s3 K1 eobj m3 | ok |
| 65584 | 土之試煉 | class | 5 | eobj-interact | waiting | lane:class-CNJ | s2 K1 eobj m1 | ok |
| 65589 | 第四分隊的危機 | main | 50 | eobj-interact | waiting | lane:gap-data-3 | s3 K2 lua-seq? m3; s4 K1 lua-seq? m6 | K2 |
| 65610 | 剿滅特別行動隊 | main | 50 | eobj-interact | missing-data | alt:blk-msq-missing | s1 K1 eobj+range+talk m5 | ok |
| 65613 | 雪原追擊 | main | 50 | eobj-interact | waiting | lane:gap-data-5 | s5 K1 lua-seq? m1 | ok |
| 65629 | 希爾菲的試煉 | class | 20 | eobj-interact | waiting | lane:class-CNJ | s1 K1 eobj+talk m1; s3 K1 eobj+talk m1; s5 K1 eobj+talk m1 | ok |
| 65646 | 擊滅粉碎團 | class | 5 | eobj-interact | waiting | lane:gap-cap-2 (no members) | - | no-members |
| 65679 | 勇氣之卵石 | class | 10 | eobj-interact | waiting | lane:class-LNC | s1 K1 eobj+range m2; s2 K1 eobj+range m2 | ok |
| 65684 | 不動搖的決意 | class | 25 | quest-battle | missing-data | lane:gap-data-6 | s1 K1 eobj+range+talk m3 NONAME | unnamed |
| 65690 | 黑市商人之死 | class | 30 | eobj-interact | waiting | lane:gap-data-1 | s1 K1 eobj+range+talk m5 | ok |
| 65768 | 攻與守 | job | 45 | eobj-interact | waiting | lane:gap-data-5 | s1 K2 lua-seq? m1; s3 K2 lua-seq? m1; s5 K2 lua-seq? m1; s7 K2 lua-seq? m1; s9 K2 lua-seq? m1 | K2 |
| 65792 | 粉碎戰斧的劍風 | class | 5 | emote | waiting | definitions-e25d | s6 K1 eobj+talk m2 | ok |
| 65800 | 利劍與鐵拳的交鋒 | class | 25 | quest-battle | missing-data | lane:job-PLD | s1 K2 talk m1/lua3 | K2 |
| 65801 | 納爾札爾雙劍 | class | 30 | quest-battle | missing-data | lane:job-PLD | s2 K1 eobj m3/lua6 NONAME | unnamed |
| 65852 | 斧刃之聲 | class | 15 | eobj-interact | waiting | lane:class-MRD | s2 K1 eobj m1 | ok |
| 65853 | 移動山脈庫加塔 | class | 20 | quest-battle | waiting | lane:job-WAR | s5 K1 eobj m1/lua4 | ok |
| 65884 | 凋零之危 | class | 10 | eobj-interact | waiting | lane:gap-data-6 | s4 K1 eobj m2 | ok |
| 65885 | 凋零之危 | class | 10 | eobj-interact | waiting | lane:gap-data-1 | s4 K1 eobj m2 | ok |
| 65889 | 膽小之人的勇氣 | class | 30 | quest-battle | missing-data | lane:job-BLM (no members) | - | no-members |
| 65900 | 黑市交易 | main | 50 | eobj-interact | waiting | lane:gap-data-5 | s2 K2 lua-seq? m4 | K2 |
| 65917 | 調查飛行的魔物 | main | 10 | eobj-interact | waiting | lane:gap-cap-2 (no members) | - | no-members |
| 65923 | 取回遺留的貨物 | main | 10 | eobj-interact | waiting | lane:gap-cap-3 | s1 K1 eobj+range m1 | ok |
| 65939 | 燈塔異狀 | main | 10 | eobj-interact | waiting | none | - | no-members |
| 65954 | 交錯的思緒 | main | 50 | eobj-interact | waiting | lane:gap-cap-1 | s4 K1 lua-seq? m2; s5 K1 lua-seq? m2 | ok |
| 65958 | 大家都愛塔塔露 | main | 50 | eobj-interact | waiting | lane:gap-cap-3 | s3 K1 lua-seq? m1 | ok |
| 65974 | 功勳卓越之人 | class | 25 | eobj-interact | waiting | lane:class-LNC | s2 K1 eobj m1; s9 K1 eobj m1 | ok |
| 65991 | 創造現實的魔紋 | class | 5 | eobj-interact | waiting | lane:gap-data-4 | s3 K1 eobj m2 | ok |
| 66090 | 堅若磐石 | class | 5 | eobj-interact | waiting | definitions-e25d | s3 K1 eobj m1/lua4 | ok |
| 66154 | 背後的同謀 | main | 17 | eobj-interact | waiting | lane:gap-cap-4 | s1 K2 eobj+range+talk m1/lua2 | K2 |
| 66255 | 陌生人 | main | 21 | eobj-interact | waiting | lane:gap-cap-1 | s3 K1 eobj+range m4 | ok |
| 66274 | 穿針引線 | main | 23 | eobj-interact | waiting | lane:gap-cap-2 | s1 K1 eobj m3 | ok |
| 66292 | 佯動的狼煙 | main | 25 | eobj-interact | waiting | lane:gap-cap-3 | s1 K1 eobj m1 | ok |
| 66322 | 眼中的災禍之光 | main | 28 | eobj-interact | waiting | lane:gap-cap-4 | s1 K1 eobj m1 | ok |
| 66345 | 泰蛋討伐勇武傳 | main | 30 | eobj-interact | waiting | lane:gap-cap-2 | s1 K1 eobj m2/lua5 | ok |
| 66346 | 泰蛋討伐勇武後傳 | main | 30 | eobj-interact | waiting | lane:gap-cap-3 | s1 K1 eobj m1 | ok |
| 66348 | 維斯凱特的考驗 | main | 30 | eobj-interact | waiting | definitions-e25d | s2 K1 eobj m1 | ok |
| 66357 | 烏氏的試煉 | main | 31 | eobj-interact | waiting | definitions-e25d | s2 K1 eobj m1 | ok |
| 66358 | 蟲肉很美味 | main | 31 | eobj-interact | waiting | definitions-e25d | s3 K1 eobj+talk m1 | ok |
| 66386 | 人的命運，酒的命運 | main | 33 | eobj-interact | waiting | lane:gap-cap-2 | s2 K1 eobj m1 | ok |
| 66422 | 冰雪大地 | main | 36 | eobj-interact | waiting | lane:gap-cap-4 | s1 K2 eobj+range+talk m2 | K2 |
| 66425 | 回收遺失的貨物 | main | 36 | eobj-interact | waiting | lane:gap-cap-3 | s1 K1 eobj+range m3 | ok |
| 66475 | 埋藏在雪中的真相 | main | 40 | eobj-interact | waiting | definitions-e25d | s1 K1 eobj+range m1/lua3 | ok |
| 66522 | 變裝潛入作戰 | main | 44 | eobj-interact | waiting | lane:gap-order-6 | s1 K1 eobj m1/lua4 | ok |
| 66537 | 帝國頻道阻塞干擾 | main | 45 | eobj-interact | waiting | lane:gap-cap-1 | s1 K1 eobj m1/lua4 | ok |
| 66538 | 另一類軍禮 | main | 45 | eobj-interact | waiting | lane:gap-cap-2 | s1 K1 eobj+range m1/lua2 | ok |
| 66591 | 自由騎士的誓約 | job | 30 | eobj-interact | waiting | lane:job-PLD | s2 K1 eobj m2/lua3 | ok |
| 66598 | 藍色的戰場 | job | 35 | eobj-interact | waiting | lane:job-MNK | s1 K1 eobj m1/lua4 | ok |
| 66599 | 不和的旋律 | job | 40 | eobj-interact | waiting | lane:job-MNK | s2 K1 eobj m1/lua4 | ok |
| 66600 | 脈輪的波紋 | job | 45 | eobj-interact | waiting | lane:job-MNK | s1 K1 eobj m1/lua7 | ok |
| 66601 | 無明的內地 | job | 45 | eobj-interact | missing-data | lane:job-MNK | s4 K2 eobj+talk m3 NONAME | unnamed,K2 |
| 66606 | 雙龍邂逅 | job | 45 | eobj-interact | waiting | lane:job-DRG | s3 K2 talk m1; s5 K2 talk m1; s7 K2 talk m1; s10 K1 eobj m1 | K2 |
| 66609 | 罪人的低語，命運的神諭 | job | 30 | eobj-interact | waiting | lane:job-BLM | s1 K1 eobj m1/lua3 | ok |
| 66610 | 預言的時刻，獻祭的鮮血 | job | 35 | eobj-interact | waiting | lane:job-BLM | s1 K1 eobj m1/lua3 | ok |
| 66611 | 他鄉的知己，異族的友人 | job | 40 | eobj-interact | missing-data | lane:job-BLM | s3 K1 eobj+talk m1; s7 K1 eobj+talk m1/lua1 NONAME | unnamed |
| 66613 | 求索的旅途，綢繆的出路 | job | 45 | eobj-interact | missing-data | lane:job-BLM | s3 K1 eobj+talk m2/lua5 NONAME | unnamed |
| 66630 | 亞拉戈裝束 | job | 45 | eobj-interact | waiting | lane:job-SMN | s2 K2 talk m0/lua1 NOPOS; s4 K2 talk m0/lua1 NOPOS; s6 K2 talk m0/lua1 NOPOS | no-placement,K2 |
| 66636 | 還原古代設計 | job | 45 | eobj-interact | waiting | lane:job-SCH | s1 K1 eobj+talk m2/lua3 | ok |
| 66728 | 白與黑 | main | 50 | eobj-interact | waiting | definitions-e25d | s3 K1 eobj+range+talk m1/lua3; s4 K1 eobj+range+talk m1; s5 K1 eobj+range+talk m1/lua2; s6 K1 eobj+range+talk m2/lua4 | ok |
| 66895 | 超越之力與不滅之人 | main | 50 | eobj-interact | waiting | lane:gap-cap-1 | s1 K1 eobj+range+talk m2/lua4; s2 K1 eobj+range+talk m4/lua8; s3 K1 eobj+range+talk m3 | ok |
| 67207 | 再會石綠湖 | job | 50 | eobj-interact | waiting | lane:job-SCH | s2 K1 lua-seq? m1 | ok |
| 67255 | 不淨之物 | job | 50 | eobj-interact | waiting | lane:gap-order-3 | s3 K2 lua-seq? m1 | K2 |
| 69389 | 其名為屈伊伯龍男爵 | main | 10 | eobj-interact | waiting | lane:gap-cap-3 +trial | s1 K1 eobj+range m1 | ok |
| 69401 | 堅鋼龜的巨蛋 | main | 30 | eobj-interact | waiting | lane:gap-order-6 | s1 K1 eobj m1 | ok |
| 69406 | 最後的偏屬性水晶 | main | 43 | eobj-interact | waiting | lane:gap-cap-1 | s2 K1 eobj m1 | ok |
| 69410 | 追星 | main | 50 | eobj-interact | waiting | lane:gap-cap-3 | s5 K1 lua-seq? m1 | ok |
| 65627 | 風之試煉 | class | 10 | eobj-interact+quest-battle | waiting | lane:class-CNJ | s2 K1 eobj m1 | ok |
| 65683 | 風之試煉 | class | 10 | eobj-interact+quest-battle | waiting | lane:class-CNJ | s2 K1 eobj m1 | ok |
| 65797 | 折斷長槍的劍光 | class | 10 | eobj-interact+quest-battle | waiting | none | - | no-members |
| 65798 | 箭雨中的勝機 | class | 15 | eobj-interact+quest-battle | waiting | lane:gap-data-6 (no members) | - | no-members |
| 65824 | 折斷長槍的劍光 | class | 10 | eobj-interact+quest-battle | waiting | lane:gap-order-4 (no members) | - | no-members |
| 65855 | 斬斷宿怨之日 | class | 30 | eobj-interact+quest-battle | missing-data | lane:job-WAR | s3 K1 eobj+talk m1 NONAME; s4 K1 eobj+talk m1/lua1 NONAME; s5 K1 eobj+talk m1/lua1 NONAME | unnamed |
| 65883 | 迫近之危 | class | 5 | eobj-interact+event-npc | waiting | definitions-e25d | s3 K1 eobj m1 | ok |
| 65977 | 領悟自然 | class | 30 | eobj-interact+quest-battle | waiting | alt:class-CNJ | s1 K1 eobj+talk m1; s3 K1 eobj+talk m1; s5 K1 eobj+talk m1 | ok |
| 65994 | 淒慘的臨檢戰術 | class | 15 | eobj-interact+quest-battle | waiting | lane:gap-data-1 | s2 K2 eobj+talk m2 | K2 |
| 65996 | 灑脫的佯攻戰術 | class | 25 | emote+eobj-interact | waiting | lane:job-SCH | s6 K1 eobj m1/lua3 | ok |
| 66002 | 倒賣的疑惑 | main | 5 | emote+eobj-interact | waiting | definitions-e25d | s2 K2 eobj+range+talk m1/lua2 | K2 |
| 66098 | 點燃鬥魂 | class | 20 | eobj-interact+quest-battle | missing-data | lane:job-MNK | s2 K1 eobj m3/lua7 NONAME | unnamed |
| 66726 | 大逆不道 | main | 50 | eobj-interact+instance-duty | waiting | lane:gap-data-1 | s3 K2 talk m1; s4 K2 eobj+range+talk m8/lua14 | K2 |
| 69398 | 浮出水面的犯人 | main | 23 | eobj-interact+quest-battle | waiting | lane:gap-data-6 | s2 K2 eobj+talk m1 | K2 |
| 65591 | 實力的證明 | class | 15 | eobj-interact+quest-battle+wait-at-location | waiting | lane:class-LNC | s2 K1 eobj+talk m1 | ok |
| 65628 | 水之試煉 | class | 15 | eobj-interact+quest-battle+use-action | missing-data | lane:class-CNJ | s1 K1 eobj m1 | ok |
| 65682 | 消逝之星 | class | 20 | eobj-interact+quest-battle+use-action | waiting | lane:gap-data-5 | s4 K2 lua-seq? m2 | K2 |
