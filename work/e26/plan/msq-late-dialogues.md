# Late-MSQ multi-person dialogues and the Waking Sands doors: implementation specs

Scope: items 1-3 of "優先交給 Claude Code" in `work/codex/reference/r10-task25-replay/STATUS.md` (66711 five-person dialogue; the five other three-person dialogues; the four 砂之家 / 拂曉之間 doors). Spec only; nothing was built, run, or played. Labels: MEASURED (file:line, static read) / INFERRED / OPEN. Codex material under `work/codex` and the R10 folder is clue data; every claim used below was re-read against our own tree where stated, otherwise it is marked "per codex STATUS" and needs a re-check before use.

Tree state read: `src/Reimagined.Runs/ClientQuests.cs` (550 lines), `src/Reimagined.OriginalFront/QuestHost.cs`, `work/original-client-run/event_flow.py` (1315 lines), `room_warp.py`, `RoomWarpHost.cs`, `data/original-client/quests/playable.json`, `data/original-client/travel/room-warps.json`.

## 0. Summary

| # | Item | Current behaviour (MEASURED) | Needed | Default-off switch |
| --- | --- | --- | --- | --- |
| A | Multi-person talk steps: 66711 s1 (5 people), 66245 s1, 66433 s1 (3 each), later 65855 s7, 66638 s2 | One talk advances the step to the next sequence (bug, section 1) | Per-target counters; advance only when all targets are credited | `OF_QUEST_TALK_EACH=1` (rules host and front both read it) |
| B | 66714-class follow-ups sharing NPC 1007478 (66583 and 66711) | 66583 not in playable.json | Only a re-check; no code | none |
| C | 66614 (3 people, scene unknown) | not in playable.json | Keep refused; OPEN | none |
| D | Doors 2001711 / 2001716 / 2001715 / 2001717 | `OF_ROOM_WARP=1` already moves the character (never run live); only 66045 is enforced for 2001715 | Add the 65879 half of condition 21; add a door-arrival log; do not gate quest progress on doors | reuse `OF_ROOM_WARP`, plus one new log-only sub-switch |

## 1. Multi-person talk steps (A)

### 1.1 Current behaviour

- `data/original-client/quests/playable.json`, quest 66711 step seq 1 (type `talk`): five targets in order (1007533 雅・修朵拉 / Level 4497361, 1007534 桑克瑞德 / 4497356, 1007531 帕帕力莫 / 4497357, 1007530 伊達 / 4309304, 1007478 尤里安傑 / 4330030) and five todos with counters UI8AL, UI8BH, UI8BL, UI8CH, UI8CL; every todo has `qty: 0, counterMax: 0`. Interactions: scenes 2-6 are the five talks (`completesStep: true`), scene 7 is the issuer 1006693 (`completesStep: false`). Seq 255 report: target 1007722 阿爾菲諾, scene 8; todo counter UI8AL again (nibble reuse across steps). Quest 66711 has `capabilities: ["cutscene"]`, `previous: [70058]`, `needsTestGrant: [70058]`, `sceneDispatch: "incomplete"`, so it is only reachable through a test grant today (70058 and 66583 are absent from playable.json).
- 66245 s1 and 66433 s1 have the same shape (3 targets, counters UI8AL/UI8BH/UI8BL, qty 0). Both are in playable.json and reachable (`previous` 69392 / 66426 are not in the list either: `needsTestGrant` shows [] for 66245 and [66426] for 66433).
- `ClientQuests.cs` ~174-186: step `Qty` = largest todo qty > 0 whose counter is valid; here every todo qty is 0 so `Qty = 0`, `TodoCounter = null`.
- `ClientQuests.cs` ~485-495 `Talk`: accepts any NPC in `st.TargetNpcs`, then `Credit(q, p, st, npc, need)` with `need = Math.Min(st.Qty, Math.Max(1, st.TargetNpcs.Count))` = 0 for these steps. `Credit` (~358) only takes the counting branch when `need > 1 && st.TodoCounter != null`; otherwise it calls `Advance` at once. Result: the first successful talk to any one of the five (or three) people advances to seq 255. MEASURED-static by reading; matches codex's finding that the formal rules reach 255 on the first person. The existing IC-QSTEP-1 ("distinct targets share one counter") also does not fit these steps, because the client script reads one counter per person (below).
- Front: `event_flow.py` `_route_Quest` (~987): in an active quest it looks up the step by `act['seq']`, finds the scene via `scene_interaction(...)` for the clicked base NPC, and runs it; `_on_return` mode `talk` (~1074): a non-Yes return does not advance, otherwise `quest-op talk {questId, seq, npc}`. `QuestHost.cs:107` maps this to `runs.QuestTalk(op, q, npc)` and ignores `seq`. The front never learns whether this was the 1st or 5th person; the rules reply (`UpdateQuest` with counters via `_apply_quest_msg`) is the only source of progress.
- Native script reads (per codex `five-sages/verified.json`, script SHA256 4468d9f2...): `IsAnnounce` / `IsAcceptEvent` read GetQuestUI8AL, BH, BL, CH, CL in that order (one nibble per person); `GetTodoArgs`/`IsTodoChecked` read the same five. INFERRED: a person whose nibble is already 1 is not offered again, so the rules must write the per-person nibble, not a shared count. OPEN: the actual client behaviour.

### 1.2 Data available

- playable.json step `todos[i]` text ("和<name>對話") and `counter`; `targetEnpc[i]` order matches `todos[i]` for 66711, 66245, 66433 (read above). Names are verbatim TC.
- Codex counter map for the other steps (per codex three-talks STATUS/verified.json, needs re-verification against local Quest sheet before use): 65855 s7 (NPC 1002689/1002714/1002715, scenes 24/25/26, AL/BH/BL, territory 135; earlier steps 3-5 have empty kill names and are unresolved), 66638 s2 (scenes 8/9/10), 66614 s3 (counter order BL, AL, BH, scenes OPEN).
- Reward/gating data unchanged: 66711 optional rewards 4523/4524/4520/5824 are already in playable.json.

### 1.3 What must be added (all default off)

Switch `OF_QUEST_TALK_EACH=1`, read once per `RunService`/`QuestHost` instance (pattern: `OF_QUEST_RANGE`, `OF_ROOM_WARP`). Off: byte-identical behaviour to today, including the early-advance bug (known, documented, not fixed by default).

1. `ClientQuests.cs`: a derived property on `QuestStepDef`, `EachTalkCounters : IReadOnlyDictionary<int npc, string counter>?`, built at load only when ALL of: `Type == "talk"`, `TargetNpcs.Count >= 2`, `todos.Count == TargetNpcs.Count`, every todo has a valid distinct counter and every todo qty is 0, and todo i text contains target i's name (fail closed, log "unmapped"). Quests not meeting this keep the old path. Do not change `Qty`/`TodoCounter` for them.
2. `Talk`: when the switch is on and the step has `EachTalkCounters`: refuse `wrong-npc` unless the NPC is in the map; refuse `already-credited` if that NPC's nibble is already >= 1 (or in `Credited`); otherwise set that NPC's counter to 1, add to `Credited`, and `Advance` only when every counter in the map is >= 1. Return `(true, null, View(...))` for partial progress so the front sends `UpdateQuest` with the partial nibbles.
3. `InitCounters` (~433): when the step has `EachTalkCounters`, initialise every mapped counter to 0 (so the log shows 0/n; MEASURED that today only `Kills`/`Qty>1` do this).
4. Seq guard: `quest-op talk` already carries `seq`; in `QuestHost.cs:107` refuse `seq-mismatch` when `seq` != current `p.Seq` (only with the switch on). This blocks a late/duplicate return crediting the next step.
5. Front: no new logic is required for 66711/66245/66433 (scenes 2-6 / 2-4 are already mapped per person). One change: with the switch on, `event_flow._on_return` talk branch must treat a rules refusal (`already-credited`, `wrong-npc`) as "finish the event without reward", not fall back to a generic path (codex requirement: never fall back to the general talk path after a refusal). Check what the existing refusal path does at `_rules`/`on_rules` (~755/889) before editing.
6. Scene 7 (issuer 1006693 re-talk in step 1, `completesStep: false`): must never call `quest-op talk`. Verify the existing `completesStep` handling honours this when counters are partial.
7. Do not enable 66614 (OPEN) and keep 65855/66638 out until their earlier steps/ids are verified; add them as table rows later with a test.

### 1.4 Tests (offline; do not run in this task)

- `tests/Reimagined.Quests.Checks/Program.cs`: with switch on, for each of 66711 (5! = 120 orders), 66245, 66433 (3! = 6 orders): after k < n distinct talks the entry is still seq 1 and the k nibbles are 1 (check packed bytes via `VarBytes`); a repeat of the same NPC is refused `already-credited` and changes nothing; an NPC outside the step is `wrong-npc`; the n-th talk gives seq 255 and clears the step nibbles (UI8AL reused at 255 starts at 0); save/reload (SaveStore round trip) keeps the nibbles and `Credited`. With the switch off: assert the legacy single-talk advance still happens (guards the default).
- Report order: talking to 1007478 first, then reporting a completed 66583 must not advance 66711 (separate quest logs, check both orders), per codex request.
- `work/original-client-run/test_event_flow.py`: with a fake rules link, two talks leave the front's mirror at seq 1 with nibbles from the answer; refusal ends the event with no 177 loop.
- QuestHost seq-mismatch test.
- Engineering only: none of this proves client behaviour.

### 1.5 Live measurement (owner, later; do not start from an agent)

Needs 70058 granted via the existing test grant (`needsTestGrant`), `OF_QUEST_TALK_EACH=1` on both host and front, `OF_SCENES_NEW=1` as the existing talk scenes use. Steps: (1) record the quest log after accepting 66711 (expect 0/5 todos; OPEN whether the client prints counts); (2) talk to one person, watch whether the step stays and the todo ticks (the key OPEN: does the client re-offer the same person, does the todo list tick without the server also sending a todo update); (3) talk to the same person again; (4) the fifth person: does the quest move to "report 阿爾菲諾" and does the issuer's scene 7 appear in between; (5) talk to 1006693 (issuer) mid-step; (6) relog mid-step and confirm nibbles persist. Record front log lines (`quest-op talk` ctx, rules answer) and a screenshot per step in `work/e26/live/`. 66583 / 66711 shared NPC: with both active, click 尤里安傑 and note which quest event the client dispatches (handler id in `on_talk`).

## 2. 66583 / 66711 coexistence (B)

MEASURED: neither 66583 nor 70058 is in playable.json (quests list = 187). Codex says 66583's reporter 尤里安傑 (1007478) is also the 5th person of 66711 and that 1006692 (Level 4259227, reports 70058) and 1006693 (Level 4497337, issuer of 66711/66583) are two different ENpcBase rows about 0.029 apart in territory 212. Our `NpcTable.resolve_target` resolves by layout instance, so the two are already distinct; the risk is name or proximity matching, which we do not use (INFERRED from `on_talk` code, not re-read in the table loader). Action: add a data assertion in the playable build/check that the 66711 issuer base id is 1006693 (it is, MEASURED above) and nothing else; no code change. Live: see 1.5 last sentence.

## 3. Three-person dialogues: per-quest notes (A/C)

| Quest | Step | In playable.json | Notes |
| --- | --- | --- | --- |
| 66245 另類的招呼 | 1 | yes | map AL/BH/BL; offline replay target |
| 66433 四大名門 | 1 | yes | same |
| 65855 斬斷宿怨之日 | 7 | no | earlier steps 3-5 have empty kill names (codex: formal load fails) - do not add until fixed |
| 66638 新時代的學者 | 2 | no | scenes 8/9/10 per codex; re-verify |
| 66614 黑魔的引導，法師的真實 | 3 | no | counter order BL, AL, BH and scenes OPEN: stay refused |

## 4. The four doors (D)

### 4.1 Current behaviour (MEASURED)

- `work/original-client-run/room_warp.py` (`OF_ROOM_WARP=1`): front hook on client Talk 766 (`on_client`), looks up the clicked layout instance in `data/original-client/travel/room-warps.json`, logs `ROOM door click ...` and sends `{type: room-warp, warpRow, instance, handler, targetType}`. Quest handlers are never warped (`lookup`). `OF_ROOM_WARP_SPAWN=1` can spawn the door EObjs (byte2 0, handler 0, `OF_ROOM_WARP_SPAWN_HANDLER=1` sends handler). No question window; the move happens at once.
- `src/Reimagined.OriginalFront/RoomWarpHost.cs` (127 lines): `Resolve` checks territory, distance (`MaxDistance` 8 m), combat/duty/mount state and `RequiredQuestsEnforced` (line ~100); `Handle` (~112) arrives via `ArriveTravel` (other territory) or `RoomWarpInside` (same territory, 212 -> 212).
- Records for 140/212 (room-warps.json): 2001711 warp 131088 inst 4148333 -> 212 pop 4107477; 2001716 warp 131089 inst 4148346 -> 140 pop 4132388; 2001715 warp 131090 inst 4146647 -> 212 pop 4148347, required [66045, 65879], **enforced [66045]** (65879 not in playable.json); 2001717 warp 131091 inst 4148349 -> 212 pop 4148350.
- Never run in the client; `work/e26/live/ranges.md` section B steps B-2a..B-2e are the written but unexecuted plan.

### 4.2 Data available (per codex `waking-sands-doors`, re-check lines before use)

`doors.json`: per door: warp row, condition id, destination PopRange and LGB hash, question text ("要進入砂之家嗎？" etc.), `byDoor` interaction counts (2001711:42, 2001715:15, 2001717:10, 2001716:4 = 71), 71 step records keyed by R10 step id with `{door, quest, seq, line, skip, target}`; 16 steps have a skip condition (StepIf ExtraCondition e.g. WakingSandsSolar). Condition 21: RequiredQuest1 66045, RequiredQuest4 65879 (no stated and/or; our current code treats as all). Key points: the two 212 -> 212 doors are only distinguishable by PopRange 4148347 (enter 拂曉之間) vs 4148350 (leave); the first array members are equal (1703937) so do not tell direction apart by Map/territory; native markers do not prove the character moved.

### 4.3 What must be added

1. 65879 enforcement: extend the door condition so a required quest absent from playable.json is not silently dropped when `OF_ROOM_WARP_COND` is on. Smallest safe form: new sub-switch `OF_ROOM_WARP_COND_STRICT=1` (default off) making `RequiredQuestsEnforced` equal `RequiredQuests` and treating a quest not in playable as "completed only if the save lists it complete" (the save's completed list can hold quests the catalog does not list; check `ClientQuestLog.Completed` first). Default off keeps today's behaviour.
2. Door-arrival log: sub-switch `OF_ROOM_WARP_LOG=1` (default off). On `ArriveTravel`/`RoomWarpInside` success, log one line `ROOM arrive door <base> warp <row> pop <PopRange> territory <t>` with the PopRange, so live runs can match against `doors.json` by (door, PopRange). Log only. Do not feed `quest-op`, do not mark steps done, and do not make quest steps require a door (per codex: markers are route hints, 16 steps skip the door, the main area may already be reached).
3. Direction check in tests: assert that for territory 212 the two inside doors resolve to different PopRanges and that enter/leave never swap on identical territory/map.
4. No change to quest progress for the 71 route steps: door use is orthogonal to `Talk`/`Credit`.
5. Out of scope here (OPEN): confirm window, 198/204/205/210/433 entries (see `ranges.md`), minimap, party leaving on zone change.

### 4.4 Tests

- Extend `src/Reimagined.OriginalFront/RangeRoomChecks.cs` (self-test block): strict mode refuses 2001715 with 66045 done but 65879 not complete; allows with both; default (strict off) still enforces 66045 only; all four doors map to the PopRanges above; log-only switch emits the line and changes no state (compare serialized save before/after).
- `work/original-client-run/test_room_warp.py`: unchanged hook behaviour with every new switch unset (off-path equality).
- No quest-state change from door arrival (assert `ClientQuestLog` identical).

### 4.5 Live measurement

Follow `work/e26/live/ranges.md` section B (B-2a..B-2e) with `OF_ROOM_WARP=1` and a character in 140 near the 砂之家 door, adding `OF_ROOM_WARP_LOG=1`. Extra for this spec: (1) does the client show 進入砂之家 as selectable without `OF_ROOM_WARP_SPAWN` (OPEN); (2) does Talk 766 carry the layout instance id in the target (INFERRED); (3) with 66045 complete and 65879 not (strict on) the inner door is refused with a chat line; (4) after entering, compare the arrival PopRange with 4107477 / 4148347 / 4148350 / 4132388 and the character's position against the LGB range; (5) with 66711 active, do the quest steps work without having used a door (confirms the route hints are optional). Keep one screenshot per door and the front log in `work/e26/live/`.

## 5. Order of work

1. Section 1 (switch, `EachTalkCounters`, seq guard) with the offline tests; it is the only item that changes quest outcomes.
2. Section 4.3 items 1-3 (small, isolated, default off).
3. Live runs in the order 66245 or 66433 first (reachable without 70058), then 66711, then doors.
4. Update `docs/original-client-play.md` (new E26 section), `docs/tasks.md` coverage and the live checklist; mark everything engineering-only until a live run exists.

## 6. OPEN list

Client reaction to partial per-person nibbles; whether the client re-offers a person after the nibble is set; the exact meaning of scene 7 (issuer re-talk) mid-step; 66614 scenes and counter order; 65855 steps 3-5 names; and/or relation of condition 21's two quests; door click form and confirm window; which quest the client dispatches for 尤里安傑 when 66583 and 66711 are both active.
