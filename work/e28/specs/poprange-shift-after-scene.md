# Spec: capability `poprange-shift-after-scene` (E28, read-only spec writer, 2026-12-13)

Lane-reported token, status missing, blocks 1: 65963 漫長的慶功會 (lane msq2x-255). Sources: work/e28/capabilities.json (order 27, `"quests": [65963]`),
work/e28/plan.md:50 (evidence "none"), work/e27/lanes/msq2x-255/FINAL/READY.md:32.

Nothing was built, run or played for this spec. Marks:
- **MEASURED-live** = a live trace line. `C` = work/original-client-run/logs/play-1797116599-front.log (live3 session C); `CR` = play-1797116599-rules.log.
- **MEASURED-static** = local data or code, read for this spec.
- **REF** = the reference folder D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10 (Sapphire copy). It is a clue only: nothing was executed, and every id was re-checked locally.
- **INFERRED** = reasoned from the above. **OPEN** = needs a live session.

Engineering checks never prove client behaviour.

## 0. Summary

After scene 4 (seq 1, 娜娜莫的侍女) and scene 8 (seq 2, 皮平) of 65963, the original server moves the character to the quest's PopRange Level rows:
- POPRANGE0 5608625 in 141 中薩納蘭
- POPRANGE1 5608535 in 155 庫爾札斯中央高地

The binding of a scene to a PopRange is server-side. No client script references it: none of the 79 POPRANGE-define quests of the 521 reference a POPRANGE define in any decoded scene step or hook (MEASURED-static, scan of data/story/scenes/<id>.json for the 521 quests of work/e27/lanes/arr-quest-status-v2.json).

**No dedicated client packet exists.** The trigger is the client's normal scene return (710/486). The move reuses two carriers that are already MEASURED-live:
- the same-territory ActorSetPos 937 after EventFinish;
- the cross-territory zone change (PrepareZoning 474 + InitZone 916) after EventFinish, answered by the client's FinishLoading 866.

Both 65963 moves cross territories: 131 → 141, then 141 (a field) → 155. So the host path is `ArriveTravel`, not the in-place lift `TrialMoveInside`. That method refuses `mv.Territory != territory` and `fields.Present` (src/Reimagined.OriginalFront/Program.cs:2077-2078).

The capability as a whole is **INFERRED**: the carriers are measured, but the scene → PopRange binding and its timing are not.

## 1. Evidence

### 1.1 Quest data (MEASURED-static unless marked)

| Fact | Source |
| --- | --- |
| Defines POPRANGE0 = 5608625, POPRANGE1 = 5608535; no scene step or hook uses them | data/story/scenes/65963.json `defines` (scan above) |
| Level 5608625: territory 141, map 21, (76.3533, -0.4727, -169.6790), **Yaw 0.7644**, radius 1, type 40 | local Level sheet via tools/story/build_msq.py `rd("Level")` (EXD named_tables, schema tools/engine_route/town_schemas/Level.yml) |
| Level 5608535: territory 155, map 53, (222.870, 252.333, 119.038), **Yaw 3.1277**, radius 1, type 40 | same |
| Layout PopRange marker 5608625 (layer QST_GaiUse615, layerSets [3], popType 1) at (76.3533, -0.4727, -169.6791). 5608535 has no marker | data/original-client/territories-supplement.json `territories[5].popPoints.markerPopRanges[12]`; data/story/msq/quests/65963.json `content.popRanges[1].sceneMarker = null` |
| 皮平 1010998 = Level 5608517 in 141 at (78.421, -0.636, -166.331), **3.94 m** from POPRANGE0. The lane's figure of 2.6 m is wrong; 3.94 m is computed from the Level rows | Level sheet; lane def seq 2 `targetEnpc` |
| 娜娜莫的侍女 1010997 = Level 5608170 in **131** at (-22.334, 38.010, 83.423) | Level sheet; lane def seq 1 |
| 奧爾什方 1006384 (receiver, seq 255) in 155 at (263.6, 303.1, -199.969). That is 325.6 m from POPRANGE1, in the same territory | lane def `receiver` |
| Lane plans: seq 1 1010997 [3, 4], completesStep; seq 2 1010998 [7, 8], completesStep. Scene 4 = 18 cutscenes, scene 8 = cutscenes 751/752. Neither has `fadeOutWithoutFadeIn`. Both end `EndCutScene, DisableSceneSkip, ContinueEventBGM, PlayBGM, EnableSceneSkip, Skip, return` | FINAL patch data/original-client/quests/e27-msq2x-255/{65963.json, scenes/65963.json} (applied in scratch); data/story/scenes/65963.json scenes 4, 8 |
| Scene 3 (YesNo 要前往娜娜莫的房間嗎？) runs `CancelEventScene` when `ret#8 == false`. Scene 4 therefore plays only after Yes | data/story/scenes/65963.json scene 3 |
| The lane already carries the rows (`e27_255Relocations` in the scene map, `e27_255.relocations` in the def), with `afterScene` INFERRED and `relocationStatus: OPEN` | FINAL patch tools/quest_e27_255/build_e27_255.py:2122-2127 (patch line numbers) |

`ContinueEventBGM` before `return` is a weak hint that the event BGM is meant to run on across a move (INFERRED).

### 1.2 Client → server (MEASURED-live)

| Packet | Layout | Source |
| --- | --- | --- |
| EventReturn 710 / 486 | u32 handler, u16 scene, u8 status, u8 count, u32 params[count]. Quest handlers append 2 tail dwords, which are stripped | C1040-1043 (486 scene 5 `[1,0,0]`); C1728 (710 scene 1 `[0,0]`); event_flow.py:851-862 |
| Cutscene scene return | 710 status 0, params [0, 0] (65643 scene 11 cutscene) | live3.md:145 |
| Status ≠ 0 = aborted. 0x32 was seen for a declined lift choice, 0x38 for interrupted by travel, 0x39 for refused/released. The front finishes the session and does not call `SceneRun.on_return` | live3.md:143, 83, 86; event_flow.py:851-858 |
| FinishLoading 866 (72 B) arrives 0.31 s after the InitZone | C1759 |
| UpdatePosition 911 after an ActorSetPos reports the new point with `moved=0.00`, so the client took the position | C1063-1075 (x 10.234 y 40.000 z 14.455, first at C1065) |

### 1.3 Server → client

| Packet | Layout | Mark |
| --- | --- | --- |
| EventFinish 177 (16 B) then Conditions 792 (16 B zero), before any move | `6c000100 01 01 0000 00000000 00000000` | MEASURED-live C1732-1734 |
| **ActorSetPos 937, 24 B**: u16 rot (`e3.quant_rot`), u8 warp type, u8 flag, u32 0, f32 x, y, z, u32 0 | Live bytes 0-15 `8081 00 00 00000000 77be2341 00002042` (rot 0x8180 → 0.037, warp 0, x 10.234, y 40.0). The front logger caps the bundle dump at 88 B, so bytes 16-23 (z, u32) are not in the log. The builder is bridge_front.py:286-287 and the WARP line C1051 gives z 14.455 | MEASURED-live C1050-1051 (bytes 0-15); MEASURED-static (16-23) |
| **PrepareZoning 474, 16 B** `00000000 8000 0000 00 00 01 01 01 08 0000` | u32 0, u16 territory, u16 0, u8×6 (0, 0, 1, 1, 1, 8), u16 0 | MEASURED-live C1739; builder zone_c.py:118-119 |
| **InitZone 916, 112 B**: u16 @2 territory (0x80 = 128), u16 @0x10 weather (1), f32×3 @0x50 position (17.845, 40.216, -5.548), all else 0 | — | MEASURED-live C1739 (full 112 B decoded); builder zone_c.py:84-91 |
| Order: EventFinish → 792 → `ZONE change` → 474 → 916 → PlayerStats; the client answers with 866 and the front sends PlayerSpawn (BURST-B) | — | MEASURED-live C1732-1761 |
| Sapphire's `warpMgr().requestWarp` / `requestMoveTerritory` packet sequence | — | **OPEN**: WarpMgr is not in the reference copy (searched). Not reconstructed |

### 1.4 Host and front precedents (MEASURED-static)

| Piece | Where | Reuse |
| --- | --- | --- |
| `ArriveTravel(dest, x, y, z, rot, why)`: field → `fields.ArriveByClient`; town → also `SaveTownLocation`; then `ZoneChanged()` → `zone` message → front `zone_change` | Program.cs:2016-2043, 2530-2535; bridge_front.py:4590-4650 | Cross-territory branch |
| Cross-territory arrival into fields 141 / 148 / 134 via `travel to` | live3.md:38, 45, 91 | MEASURED-live that the arrival path works for fields |
| `TrialMoveInside`: host owns the point, keyed on the career's current seq; town position and exit arming move; location saved; `warp` → front `r_warp` → 937 | Program.cs:2071-2086; QuestTrial.cs:20-41; quest_trial.py:137-166 | Same-territory town branch and the after-rules timing. Live: C1049-1051, CR31 |
| `RoomWarpInside`: field → `ArriveTravel` even for the same territory; town → `warp` + saved location. `RoomWarpHost.Resolve` refusal order and `FieldTerritory.Stand` floor check | Program.cs:2057-2065; RoomWarpHost.cs:95-107 | Refusal order, floor check |
| `opening_exit.py` / OpeningExit.cs pending → "ready" handshake (host holds the move until the front reports EventFinish) | opening_exit.py:1-80; OpeningExit.cs:24-143 | Variant `pending`. Not live: session C did not set OF_OPENING_EXIT, and the 65644 zone change (CR37) came from the accept-time path |
| `scene-zone-move` is in `SUPPORTED_CAPABILITIES`, but SceneRun's travel request is dropped with a note | event_flow.py:376, 717-718; scene_flow.py:264-266 | Do not route this capability through `sst.travel` |
| `Step.travel` items go to `_travel_op` (aetheryte menu) after the packets | bridge_front.py:935-941 | Not used (wrong lane) |

### 1.5 REF clue (Sapphire quest scripts, clue only)

`ManFst404.cpp` (66055) and `ManFst405.cpp` (66056) call `travelToPoprange` / `requestWarp` from a **scene's Return handler**, after the client returned that scene.
- Same territory uses `requestWarp`; another territory uses `requestMoveTerritory` with the PopRange's position and rotation.
- Some handlers gate on `result.getResult(0) == 1` (ManFst404 scenes 2, 4, 5; ManFst405 scenes 2, 3). Others are unconditional (ManFst408 66058 scene 2).
- ManFst405 scene 3 warps and then plays scene 4 **inside the same event**.

The local scene numbering of 66056 and 66058 does not match REF. For example, the local plan of 66058 never plays scene 2: data/original-client/quests/scenes/66058.json plans [0, 1], [4], [5], [6]. So the REF bindings do not transfer to local data; they only shape the variants below.

## 2. Design (default variant `finish`)

### 2.1 Data: a quest-definition field `relocations`

The field goes in the playable.json quest object and is loaded by both ends. It replaces the lane-private `e27_255.relocations` and `e27_255Relocations`; the integrator copies the rows. QuestCatalog ignores extra keys (no strict schema found in src/Reimagined.Runs/ClientQuests.cs).

```json
"relocations": [
  {"define": "POPRANGE0", "popRange": 5608625, "seq": 1, "actorId": 1010997, "afterScene": 4, "nextSeq": 2,
   "territory": 141, "position": [76.3533, -0.4727, -169.6791], "yaw": 0.7644, "positionSource": "markers", "yawSource": "level",
   "when": "returned", "label": "INFERRED binding (lane msq2x-255); Level row client-sheet"},
  {"define": "POPRANGE1", "popRange": 5608535, "seq": 2, "actorId": 1010998, "afterScene": 8, "nextSeq": 255,
   "territory": 155, "position": [222.87, 252.333, 119.038], "yaw": 3.1277, "positionSource": "level", "yawSource": "level",
   "when": "returned", "label": "INFERRED binding (lane msq2x-255); Level row client-sheet"}
]
```

Position source precedence follows tools/original-client/travel/build_room_warps.py:116-123: the baked PopRange marker first, then the Level row. The Level row must have `Territory == territory`.

Yaw comes from the Level sheet `Yaw`, or from the marker matrix `atan2(m[8], m[10])` when a marker with a matrix exists. **Do not** reuse `townFacing`, which `TrialMoveInside` does.

The rows are generated by a small builder, which then checks itself (§5.3). No row is invented: `popRange` must be a define of the quest's decoded script.

### 2.2 Front (new module work/original-client-run/poprange_move.py, switch-gated, no import-time side effects)

1. **Arm.** Hook in `SceneRun.on_return` (scene_flow.py:196). That method is reached only for status 0 (event_flow.py:851-858).
   - If (quest, interaction seq, actor, scene) matches a row and `when` holds, set `s.ctx['relocate'] = row` on the EventFlow session.
   - `when` is `returned` (any status-0 return) by default. With `yes`, the row needs params[0] == 1.
   - A non-zero status, a declined offer or a refused rules op never arms.
2. **Release.** In `bridge._events_apply`, after the packets (bridge_front.py:914-952, the same place as `oex.after_step`), send exactly one message when all three hold:
   - a session with `relocate` has just closed: its handler is in `step.finished` and EventFinish is on the wire;
   - the step's rules answer was an accepted `quest-result` (`talk`/`complete`) for that quest;
   - the 792 release went out.

   The message:

   `{"type":"quest-relocate","questId":65963,"seq":1,"scene":4,"npc":1010997,"popRange":5608625}`

   Log `POPRANGE quest 65963 scene 4 -> asked the host for PopRange 5608625 (INFERRED binding)`.
3. **Forget.** On a zone change (`_events_reset`), a session abort, a rules refusal or an expiry timer, drop the armed row and log it. No retry happens on its own.
4. The front never moves the character itself. It only executes the host's `zone` / `warp`.

### 2.3 Rules host (new src/Reimagined.OriginalFront/QuestRelocateHost.cs, plus one `case` in Program.cs next to `RoomWarpHost.MessageType`, Program.cs:809-811)

Message `quest-relocate`, handled only when `OF_QUEST_POPRANGE` is set on the host. Otherwise it falls to `default`, with zero output (same rule as room-warp).

`Resolve` refuses with the first matching reason, in this order:
`unknown-quest` → `no-relocation` (no row for questId/seq/scene) → `quest-not-active` → `seq-mismatch` (career seq ≠ row.nextSeq: the host keys on its **own** current seq, never on the front's) → `already-moved` (in-memory set of (career, quest, popRange, nextSeq)) → `zone-change-pending` (`!clientReady`) → `in-duty` → `death-return` → `in-combat` → `mounted` → `destination-not-served` → `no-floor-at-destination` (`FieldTerritory.Stand(field.Collision, position) is null` for a field; a town is checked against its `territories.Maps` entry).

A refusal sends `Say("POPRANGE ... not moved: <reason>")`, one console line, and `{"type":"quest-relocate-result","questId","scene","accepted":false,"reason"}`. The quest stays at nextSeq and the player can still walk.

Accepted:
- `dest != territory || fields.Present(CharacterId)` → `ArriveTravel(dest, x, y, z, yaw, "quest poprange <q>/<define>")`. That leaves the party on a territory change, saves the town location for a town, and sends the `zone` message.
- Same-territory town → the `TrialMoveInside` body: townFeet, townArmed, SaveTownLocation, `warp` with the row's yaw.

Both branches then send `quest-relocate-result accepted:true territory:<dest>` and add the key to `already-moved`.

TEST AID (labelled, control file only): `questrelocate <quest> <scene>` runs the same Resolve, skipping only `already-moved`.

### 2.4 State machine (one per row and career)

```
IDLE --(trigger scene returned, status 0, `when` holds)--> ARMED (front, session ctx)
ARMED --(rules accepted the step AND the session's EventFinish + 792 are on the wire)--> REQUESTED (one quest-relocate sent)
ARMED --(zone change / abort / refusal / non-zero status)--> IDLE (logged, nothing sent)
REQUESTED --(host Resolve ok)--> MOVING (zone: 474+916 -> client 866 -> PlayerSpawn; or warp: 937)
REQUESTED --(host refusal)--> REFUSED (Say line; quest at nextSeq; TEST AID retry)
MOVING --(client 866 / FinishZoning CT 201, or the next 911 near the point)--> DONE (host key in already-moved)
```

For 65963 (INFERRED order of play):
1. Seq 1: the lady (131) plays scene 3, Yes, then scene 4. The front sends talk, the host moves the quest to seq 2, the front sends EventFinish and then quest-relocate. The host arrives the character in 141 at POPRANGE0, 3.9 m from 皮平.
2. Seq 2: 皮平 plays scenes 7 and 8. Talk moves the quest to seq 255, then the character arrives in 155 at POPRANGE1.

### 2.5 Interplay

- **event-abort-cleanup** (work/e28/specs/event-abort-cleanup.md): this capability never sends a zone change while an event is open. The request leaves only after EventFinish.
  - If the player opens another event between the request and the host's `zone` (a millisecond window), the abort-cleanup rule must finish it first.
  - The test in §5.1 covers our side.
- **Scene hold**: the quest cutscene hold is released at EventFinish (bridge_front.py:927-928), before the move. `zone_change` also clears it (bridge_front.py:4609-4610).
- **Weakness / status resend**: not touched. The live3 timer-inflation defect also appears on this path.

## 3. Variants (OPEN points, each selectable by a switch value)

| Switch | Values (first = Play-Trial default) | What changes |
| --- | --- | --- |
| `OF_QUEST_POPRANGE` | unset / `0` = off (byte-identical to today); **`finish`** = §2; `pending` = host-held handshake; `mid` = in-event warp | `pending` (variant B, opening-exit shape): the host, on accepting the talk op that reaches `nextSeq` of a row, sends `{"type":"quest-relocate","state":"pending",...}`. The front answers `quest relocate ready <q>` after EventFinish, and only then does the host move. Use it if the front-side arming misfires. `mid` (variant C, the REF ManFst405 shape): for **same-territory** rows whose trigger scene is not the plan's last, send 937 between the scene's return and the next EventPlay. Cross-territory rows fall back to `finish`. For 65963 `mid` == `finish` |
| `OF_QUEST_POPRANGE_WHEN` | **`returned`** / `yes` | `yes` arms only on params[0] == 1 (the REF `getResult(0) == 1` shape). For cutscene scenes (return [0, 0], live3.md:145) `yes` never fires, so it is wrong for 65963 |
| `OF_QUEST_POPRANGE_SAME` | **`setpos`** / `rezone` | Same-territory town branch: 937 in place (MEASURED-live carrier C1050) or a same-territory zone change (`ArriveTravel` to the current territory, as RoomWarpInside does for fields). It does not affect 65963 |

All switches are read on every call, never cached.

## 4. Launcher and checklist

- Play-Trial.cmd gets one line after `set OF_QUEST_SCENE_FLAGS=1`:

  `set OF_QUEST_POPRANGE=finish`

  It is INFERRED, so it needs the checklist entry. Play-Original.cmd stays unchanged. Both the host and the front read the same variable, which the launcher passes to both processes the same way as the existing OF_* switches.
- Proposed line for work/e28/live-checklist.md (this writer may not create it):

  `- poprange-shift-after-scene (INFERRED): 65963 after the lady's long cutscene (scene 4) the screen loads into 中薩納蘭 next to 皮平, and after 皮平's scene 8 it loads into 庫爾札斯中央高地 (POPRANGE1). Check no black screen, the character faces the Level yaw and can move, BGM/HUD normal. Alternatives: OF_QUEST_POPRANGE=pending (host-held move) or =0 (walk); OF_QUEST_POPRANGE_WHEN=yes only if the client returns [1,...] from scene 4.`

## 5. Offline tests to write

### 5.1 Front: work/original-client-run/test_poprange_move.py (fake bridge and link, as test_quest_trial.py / test_opening_exit.py)

1. Switch off: replay the 65963 seq 1 interaction (scene 3 `[]`, scene 4 `[0,0]`, accepted talk). Packets and log lines are byte-identical to the module-absent run, and nothing is sent to the link.
2. `finish`: exactly one `quest-relocate` with questId 65963, seq 1, scene 4, npc 1010997, popRange 5608625.
   - It is sent **after** EventFinish and 792 on the wire.
   - Nothing is sent before the rules' quest-result.
3. Scene 3 return with status 0x32 (No), or a zero-status No that the rules refuse: no message.
4. Scene 4 return with status 0x38: no message.
5. Rules refusal of the talk: no message.
6. Zone change between ARMED and release: the row is dropped and the drop is logged.
7. Seq 2 (皮平, scenes 7 then 8): one message for scene 8 / 5608535. Scene 7 alone arms nothing.
8. The host's `zone` / `warp` reply goes through the existing `zone_change` / `r_warp`. No 937 or 474 originates in poprange_move.
9. `WHEN=yes` with scene 4 `[0,0]`: no message. With `[1,0]`: one message.
10. `mid` on a synthetic same-territory row whose scene is not last: 937 sits between the return and the next EventPlay, with no EventFinish in between. On a cross-territory row it behaves like `finish`.
11. `pending`: the front sends `quest relocate ready 65963` only after it sees the host's pending message **and** EventFinish, and only once.

### 5.2 Host: tests/Reimagined.QuestRelocate.Checks (new, modelled on Reimagined.RoomWarp.Checks), plus one self-test line in OriginalFront

1. Switch off: a `quest-relocate` message produces zero output, and the accept/snapshot JSON is identical.
2. The rows load from the merged playable.json (msq2x-24-25 + msq2x-255 applied).
3. 141 and 155 are in `territories.FieldMaps`, and `FieldTerritory.Stand` finds a floor within 1 m of both points. 131 is a town map.
4. Refusal order, one case per reason in §2.3, with the exact reason strings and the Say text.
5. Accepted 131 → 141: `ArriveTravel` is called with (141, 76.353, -0.473, -169.679, 0.7644). One `zone` message carries territory 141. The party leaves. The career reports territory 141.
6. Accepted 141 (field) → 155: one `zone` with 155.
7. A repeated message: `already-moved`, no second `zone`. The TEST AID `questrelocate 65963 4` moves again.
8. `seq-mismatch`: the front claims seq 1 / scene 4 while the career is still at seq 1 (talk not yet applied). It is refused.
9. A front that does not know the message never sends it, and a host without the switch ignores it. Both mixes are no-ops.
10. `OF_QUEST_POPRANGE_SAME=setpos`: a same-territory town row emits `warp` with the row's yaw (not townFacing) and saves the town location.

### 5.3 Data check: tools/original-client/quests/check_relocations.py (venv, `-I -X utf8`)

For every `relocations` row, check that:
- `popRange` is a POPRANGE* define of data/story/scenes/<q>.json;
- the Level row exists, with Territory == territory, |position − Level| < 0.01 m (or the marker) and yaw == Level.Yaw ± 1e-4;
- the quest name is verbatim from the Quest sheet;
- the actorId is the ENpcResident of that seq's interaction in the scene map;
- the trigger scene is in that interaction's playPlan;
- nextSeq is the next step's seq;
- the territory is served.

Run it with the merged-tree tests: `E27_255_MERGED=1` and `check_e27_255.py --merged`. Spawn sources do not change, so check_enemy_names.py is not required by this capability.

### 5.4 Fast tier

Run `sh work/e14/run-suites.sh work/e28/w-poprange fast` after integration. Add the new .NET checks project and the Python test to the suite list in the same change.

## 6. Quests

### 6.1 Unblocked

| Quest | Name | Definition source lane | Rows | Remaining gate |
| --- | --- | --- | --- | --- |
| 65963 | 漫長的慶功會 | msq2x-255: work/e27/lanes/msq2x-255/FINAL/0001-e27-msq2x-255-FINAL.patch (data/original-client/quests/e27-msq2x-255/65963.json, scenes/65963.json). Apply after msq2x-24-25 (INTEGRATION-MANIFEST.md:231-239) | 2 (§2.1) | Still `needsTestGrant [65962]`: 65962 廢棄月臺的偶遇 waits on eobj-interact. Reachable naturally only once that and the earlier gates close (READY.md:27) |

"Blocks" is itself **OPEN**. Without the move, 皮平 (141) and 奧爾什方 (155) look reachable on foot. The question is whether the client stays black or event-locked after scenes 4 and 8 when no move follows, and live3 has no case of this. The 33 installed quests with POPRANGE defines play without any move. 66104 and 66105 (POPRANGE0 4110794) were completed live by the owner (arr-quest-status-v2 `playable-live-verified`), so a missing move does not stall the client in every case (INFERRED).

### 6.2 Binding-OPEN candidates (not unblocked; no rows until a binding is evidenced)

These are POPRANGE-define quests already installed (`playable-untested`) that get no move today:
65590, 65621, 65622, 65638, 65659, 65660, 65906, 65908, 65961, 65964, 65984, 66045, 66056, 66106, 66177, 66219, 66220, 66221, 66489, 66498, 66511, 66711, 66725, 66727, 66892, 66896, 66984, 66989, 69411, 69423, 69424; live-verified 66104, 66105.

The other 46 POPRANGE quests are behind other capabilities (instance-duty, eobj-interact, event-enemies, equip-check, quest-battle) or are out of scope or missing data.

REF has bindings for 66055/66056/66057/66058, but the scene numbering does not match the local plans (§1.5), so those bindings stay OPEN. Each candidate needs a per-quest binding with evidence: a live observation, or a local scene/Level relation as strong as 65963's (the PopRange next to the next step's NPC, or the cutscene location).

## 7. OPEN items for the live session

1. After scene 4 and scene 8, does the client accept a zone change sent right after EventFinish following a long cutscene (black screen? HUD?) The carrier was measured after a talk (C1732-1761), not after a cutscene.
2. Without the move (`OF_QUEST_POPRANGE=0`), does the client stall? This settles whether "blocks 1" is real.
3. Does the facing match the Level yaw on arrival? The 937 rotation quantisation is MEASURED (rot 0x8180 → 0.037, C1050/C1065); the InitZone rotation field is not set by zone_c.p_init_zone, so arrival facing may come from PlayerSpawn.
4. Are both bindings right? Is POPRANGE0 really after scene 4 rather than after scene 3's Yes, and is POPRANGE1 after scene 8?
5. Sapphire's exact warp packets: OPEN, because WarpMgr is not in the reference copy.
