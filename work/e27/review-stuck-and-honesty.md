# E27 review: stuck states and honesty (read-only review, 2026-12-12)

Scope: multi hand-over (WP-A), event objects / carriers (WP-B), quest battle instance, refuse zone-line aid, talk HUD flags (mode 3), and the docs and live step files for them. Static reading only; nothing was built or run.
Counts: must-fix 1, should-fix 8, note 6.

## Must-fix

M1. work/original-client-run/trade_multi.py:153-165 (pre_route) with src/Reimagined.Runs/QuestTradeMulti.cs:112 and :133 -- retry trap on single report trades (66003, 65938).
pre_route ignores the row mode, so for a "single" step it also treats a credited NPC as "already delivered" and finishes the event without a scene.
Failure: 66003 seq 255, the player confirms the trade (hand-over accepted, tradeDone=[1002631]), then presses Esc on reward scene 94 (SceneRun: rewardTaken false, stop, no `complete`). Talking to 1002631 again is finished silently by the front, so scene 94 never plays again. After a zone change the front list is gone; the window reopens, the confirm is refused `already-credited`, and the follow-up scene 94 is not played (the test at test_trade_multi.py:317-325 shows exactly that for per-npc). `complete` is unreachable in both cases, so the quest never finishes. Same for 65938 / 1003244.
Fix direction: for mode "single", pre_route must not short-circuit. A credited NPC should replay the reward scene only, and the rules should answer an already-credited single trade as accepted (idempotent) so the follow-up scene plays.

## Should-fix

S1. src/Reimagined.OriginalFront/QuestBattleInstanceHost.cs:186-191 -- a won battle whose prompt step is refused leaves the quest unchanged (only a `say` line). The client shows "won", the log says "unchanged", and every retry wins again without progress. Failure: a prompt played by a non-candidate actor, or a step type that is not talk / interact-eobj, gives `prompt-step-not-passable`, so the quest is stuck for good. Answer the client with a failure, or refuse the entry up front when the prompt step cannot be passed.

S2. work/e26/live/quest-battle.md:12-30 (preparation) and :40-43 -- with `noenemies` there is no KO and no stalemate (FieldWorld.QuestBattle.cs:243-248). The only exits are the client CT 808 leave (OPEN), a control-file `qb ...` (needs the coordinator) and the 30-minute limit. If CT 808 p2 is not 0x80000000, the owner is stuck in the battle zone for 30 minutes. Add `OF_QB_TIME_LIMIT_S='120'` to the preparation block and say what to do if the leave does not work.

S3. src/Reimagined.OriginalFront/Program.cs:2195-2197 -- `fields.Leave` runs before the `career.TownLocation` check. If it is null the refusal `quest-battle-no-launch` is returned after the character already left its field and with no ArriveTravel, so the client stays in the old zone with no field presence. The catch branch below it does recover (ArriveTravel). Check the launch point before leaving.

S4. src/Reimagined.Server/FieldWorld.QuestBattleInstance.cs:20-21 with instance-bindings.json (hostTerritoryId 141, start from TerritoryType 270's PopRange) -- the rules world uses the HOST field's collision (141) at coordinates of the battle territory (270). Standing and enemy positions need not match the client's geometry; enemies may be unreachable or the start may be mid-air. Only the 60 s stalemate guard (enemies present) or the time limit (noenemies) ends it. The docs list the world side as "build and source comparison only"; also state this geometry mismatch as an open risk.

S5. work/original-client-run/qb_front.py:79-82 (on_enter) -- when `on()` is false in the front (for example OF_DUTY unset there, or OF_QUEST_BATTLE set only for the rules host) it returns False, goes to r_unknown, and sends no `quest-battle-op leave`. The rules world has already moved the character into the battle, so it waits for the full limit (30 min) with the client never zoned. The `no duty lane` branch does send leave; this one should too.

S6. work/original-client-run/station_flow.py:448-475 (on_select, TEST AID) -- the dedupe is 3 s per object. If the client re-sends CT 3 while the object stays targeted (the code's own comment says it does), a cancelled or non-advancing scene restarts the event every 3 s with no way to untarget except moving. Dedupe per selection (clear on a different object or on deselect), not per time window.

S7. data/original-client/quests/trial/65856.json with station_flow.py apply (instance_quests waives the quest-battle capability) and trade_multi.apply -- with `OF_QUEST_TRADE_MULTI=1`, `OF_QUEST_BATTLE=instance` and `OF_QUEST_TRIAL=65856` the quest can become offered, and after the 4th child the docs say it stops at seq 3 with no scene (trade-multi.md section 2), with the prompt at seq 4 unreachable. A player can accept a quest that cannot be finished. Keep the closed capability for 65856 until seq 3 has a scene (or make instance mode not waive for it).

S8. work/e26/live/small-aids.md section B (OPEN note) -- HIDE_UI (0x800) is applied to offer scenes that contain the Yes/No answer. If the client hides the answer window under HIDE_UI, the event never returns and the HUD stays hidden; the only remedy given is "relog". Put the check "is the Yes/No visible in the first offer scene" first in B-1 and name `OF_TRIAL_SCENE_FLAGS` unset as the immediate fallback.

## Notes

N1. src/Reimagined.OriginalFront/Program.cs:2254 -- `fields.LevelSync.Remove(fields.TerritoryOf(CharacterId) ?? -1)` runs after `fields.Leave`, so TerritoryOf is probably null and the sync entry for the battle territory is never removed (leaks; harmless while only that territory uses it).

N2. src/Reimagined.OriginalFront/QuestTrial.cs (isolation probe) -- the probe folder is deleted only on the normal path, not in a finally; an exception while writing or loading leaves it behind. The probe copy has no quest-exp.json, so a file could load alone and fail in the merged load; that case is handled by the final merged load, but then the front (reads OF_QUEST_TRIAL itself) still offers quests the rules do not know (`unknown-quest`, the offer repeats). The line "rules load playable.json without trial quests" is logged but the front is not told.

N3. work/e26/live/quest-battle.md:40 (L-5) says return "to the original place (zone 141)". 141 is the battle's host field (hostTerritoryId) used for collision, not the launch zone of quest 66086. Do not use it as the expected return zone.

N4. `travel refusezone silent|refuse N` (bridge_front.py `_zoneline_refuse_set`) stays armed until the count is used or `off`. With the baseline (rescue off) step a swallowed 527 leaves the client black-screened by design (documented), but an unused remainder (count above the walks) silently eats a later real zone line. Say in small-aids.md A to send `travel refusezone off` after each step.

N5. Abandon through the client leave: the world returns the character (`duty-result abandon`, EndsAt = tick) while the client has already started its own leave. A double zone is possible; the live file only expects one return.

N6. PassPrompt (QuestBattleInstanceHost.cs:221-226) may pass a talk step through "its only target NPC" (INFERRED) when the prompt was played on an object. It is logged, so it is only a note, but it advances the quest through an actor that did not play the prompt.

## Honesty check of docs and live step files

Result: no sentence found that presents an offline result as client behaviour.
- docs/original-client-play.md new E27 sections, work/e26/live/{quest-battle,trade-multi,eobj-install,small-aids}.md and 00-merged-checklist.md each open with "engineering checks only / nothing was played", and tag values MEASURED-static, INFERRED or OPEN. The only MEASURED-live claim (66104 NpcTrade [] / [1]) was verified: work/original-client-run/logs/play-1797087540-front.log lines 3356, 3413 and 3457 show those returns.
- Checked numbers reproduce: scene flag mode 3 reports "applies 29 of 84 table rows"; 3,275 = 512 + 2,463 + 300.
- Wording to tighten (not false): "Play-Trial.cmd only equals ..." in the merged checklist now has an E27 exception appended on the same line (fine); L-5 "return to the original place" (N3) reads as a prediction but names a zone that is wrong.

## Names (verbatim from local data)

Read from the installed TC BNpcName sheet (tools/job_audit/local_excel.read_sheet, row ids): 30 = 泥土魔像, 750 = ？？？？, 942 = 布蘭伽的隨從, 945 = 布蘭伽. These equal the candidate names in data/original-client/quest-battles/instance-bindings.json for all four battles. NPC and eobj names in the live files match the definitions the docs cite; not re-derived here beyond these four rows.

## Unbound enemies keep content closed

Confirmed by reading: QuestBattleInstanceHost.AllBound needs every enemy status "bound" with BNpcNameId above 0; all 10 placements are status "candidate" with bnpcNameId null, so Enter returns `quest-battle-enemies-unbound` unless the labelled test tokens `names=candidate` or `noenemies` are set through OF_QB_WIRE (parsed per instance mode only; unknown tokens are dropped). The candidate path logs `QB NAME UNBOUND (candidate)` per enemy. The front's allow-list waiver applies in instance mode only and only when the quest has an instance-bindings row; three of the four quests (66086, 65665, 66005) have no trial file, so they are not installable. The residual hole is S7 (65856).
