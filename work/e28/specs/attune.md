# Spec: capability `attune` (2.0) - finish the 冒險者入門 tour by adding 65645

Read-only spec, written 2026-12-13. No game, server or test was run to write it. One builder dry run held everything in memory and wrote no file.
Labels:
- **MEASURED-live**: a local trace or an owner observation, cited as file:line.
- **MEASURED-static**: code or data read now, cited as file:line.
- **INFERRED**: not seen in the client.
- **OPEN**: unknown.

## 0. Verdict and scope

- The `attune` token means one step: the seq-1 step `attune-aetheryte` of the 冒險者入門 variants. That step has three ToDos in any order: touch the city aetheryte, visit the guild, and hand the event item to the merchant.
- A scan of playable.json, definitions-e25d.json and every per-quest definition folder finds this step in exactly 8 quests. Seven are served today: 65621, 65644, 65659, 65660, 66104, 66105, 66106. The eighth is 65645.
- The seven are served through `work/original-client-run/intro_tour.py` and `src/Reimagined.Runs/RunService.IntroTour.cs` under `OF_QUEST_INTRO=1`. That switch is already set in Play-Trial.cmd (`Play-Trial.cmd:7`).
- **No generic attune step machine is needed. No new packet and no new rules op are needed.** The only quest still closed is **65645 冒險者入門 (Limsa, ACN)**. Its definition lives in lane gap-data-2.
- To open 65645:
  - add one `playable.json` entry;
  - add one row to `intro-tour.json`, through the builder;
  - fix one generator gate;
  - update every hard-coded "seven" assertion;
  - optionally add two small switches (an exclude list and a fallback that skips the aetheryte scenes);
  - optionally add a default-off cast/notice variant.
- **Owned elsewhere, not duplicated here:**
  - Putting the attune bits and home point into the login PlayerSetup belongs to `login-unlock-state` (work/e28/plan.md:23, item 6). Today only the mount orders are applied there (`zone_c.py:299-314`).
  - The generic interaction cast bar belongs to `interact-castbar-combat-block` (plan.md item 8).

## 1. Evidence

| # | Fact | Label | Source |
| --- | --- | --- | --- |
| E1 | While an intro quest waits for its aetheryte, clicking the aetheryte makes the client send the Talk event with the **quest** handler: 66105, aetheryte 9, handler 0x00010239, target 0x1003b47ed. | MEASURED-live | `work/original-client-run/logs/play-1797094550-front.log:5570-5573`; live1 `docs/original-client-play.md:4457` |
| E2 | Packet order on that path: EventStart → ACS 509 {9, 1} → EventPlay scene 1 → 710 return [0,0] → EventPlay scene 2 → 710 return [0,0] → UpdateQuest → QuestTracker → EventFinish → Conditions 792. Vars become [0, 1, 16, 0, 0, 0]. | MEASURED-live | same log :5572, :5578, :5579, :5582-5585, :5680-5688 |
| E3 | When no quest waits, the same aetheryte object is answered by its own handler 0x50009 (Talk 766, raw `ed473b00 01000000 09000500 00000000`). The menu return is op 710 scene 0. | MEASURED-live | `work/e28/live3.md:178` |
| E4 | The merchant NpcTrade scene returns `[1]` when the item is handed over and `[]` when cancelled, on the scene-return carrier. live3 also measured a single NpcTrade confirm as op 702 flag 0x06 `[1, itemId, qty]`. `on_return` only tests `params[0] == 1`, so both shapes credit. | MEASURED-live | `docs/original-client-play.md:4458`; `work/e28/live3.md:211`; `intro_tour.py:253-258` |
| E5 | 66105 was walked whole: accept, aetheryte, guild, merchant in 131, report, Lv3. | MEASURED-live | `docs/original-client-play.md:4510` |
| E6 | Limsa 65644 (MRD): the offer at 巴德龍 in 181, Esc gives [0], accept gives [1], then scene 1, UpdateQuest `6c000100 03000000`, then the zone change to 128 at the same coordinates. | MEASURED-live | `work/e28/live3.md:147` |
| E7 | 65643 (the prerequisite) was played whole under `OF_QUEST_TRIAL=65643`. | MEASURED-live | `work/e28/live3.md:136-145` |
| E8 | The 65645 Lua has the same structure as 65644. Scene speakers: 0 QuestOffer; 1 BADERON+SYSTEM; 2 Wait-only; 3 SUNDHIMAL+SYSTEM; 4 SWOZBLAET + NpcTrade (`ret#11 == 1`); 5 SWOZBLAET; 6 MURIE; 7 BADERON + QuestReward. IsAcceptEvent at SEQ_1 maps AETHERYTE0 → UI8BL, ACTOR1 1001217 → UI8BH, ACTOR2 1000895 → UI8AL. GetEventItems at SEQ_1 maps ITEM0 2000105 → UI8CH. | MEASURED-static | `data/story/scenes/65645.json` (scenes[], hooks.IsAcceptEvent, hooks.GetEventItems) |
| E9 | Aetheryte 8 (利姆薩・羅敏薩下層甲板) has its crystal at layout instance 3693860 (0x385D24), territory 129, (-84.001, 20.777, 0.034). It is listed in the npcs file the front loads. | MEASURED-static | `data/original-client/travel/aetherytes.json` (aetheryteId 8 crystal); `data/original-client/npcs/129.json` aetherytes[0] |
| E10 | 斯沃茲佈雷特 1001217 (instance 2093197) and 繆里 1000895 (instance 1673275) stand in 129. 巴德龍 1000972 stands in 128. All three are standing placements. | MEASURED-static | `data/original-client/npcs/129.json`, `128.json` |
| E11 | Paired town exits exist both ways: 128 → 129 (exit instances 2210364, 2210368, 2210376) and 129 → 128 (2210411, 2210427, 2210434). A Limsa 128↔129 crossing has never been measured; the town-to-town path is measured only for Ul'dah 130↔131. | MEASURED-static data / OPEN live | `data/original-client/travel/zone-lines.json`; `docs/original-client-play.md:4463` |
| E12 | The builder dry run with 65645 added (65645 in `CITIES['limsa']`, the gap-data-2 definition appended to an in-memory playable.json) passes every content assert in `derive()` (`build_intro_tour.py:97-100`). It produces exactly the gap-data-2 `introTourRow` except `sceneLabel`. | MEASURED-static | dry run 2026-12-13; `work/e27/lanes/gap-data-2/stage/data/original-client/quests/e27-gap-data-2/65645.json:9-71` |
| E13 | The ACS 509 handler only sets the attune bit (UIState+0x19e88). It prints no LogMessage and plays no VFX. | MEASURED-static | `work/lane-attune/findings.md:12,27` |
| E14 | A zero-input probe showed the cast bar 「共鳴」 and, after notice 484, 「習得'傳送'」 and 「到達了乙太之光！」. The shots log that would tell whether ACS 522 or AC 921 carried the cast is not on disk. | MEASURED-live (display) / OPEN (carrier) | `docs/original-client-play.md:2192`; `work/e16/live-batch.ps1:78-84` |
| E15 | The teleport list stays empty after a relog: the rules know attuned [9, 125], but the login PlayerSetup carries no attune bits. | MEASURED-live | `work/e28/live3.md:176`; `zone_c.py:299-314`; `travel_flow.py:62-77` has no caller |

Stale labels to correct when the code is touched:
- The "OPEN: which handler the client sends for the aetheryte at seq 1" note in `intro_tour.py:17-18`, `data/original-client/quests/intro-tour.json` `labels.OPEN` and `work/e26/live/intro.md:30` is answered by E1 (quest handler) and E3 (Aetheryte handler when no quest waits).
- Applied to 65645 and to Limsa scenes 2-7, both answers stay INFERRED (the same Lua shape as 65644; Limsa itself was measured only for scenes 0 and 1).

## 2. Packets for 65645 (both directions)

Constants for 65645:
- quest handler 0x0001006D (65645 = 0x1006D; the 65644 handler 0x1006C was MEASURED-live in UpdateQuest `6c00...`, E6);
- Aetheryte handler 0x00050008;
- aetheryte target u64 0x0000000100385D24, bytes `24 5d 38 00 01 00 00 00`.

Every layout below is MEASURED-static from `event_packets.py`. Every value for 65645 is INFERRED by substitution into the MEASURED-live 66105 bytes.

| Dir | Op (size) | Layout | 65645 bytes / values |
| --- | --- | --- | --- |
| C→S | ClientTrigger 119 (32) | cmd u32 3 (select), object u32, type u32 1, rest 0 | `03000000 245d3800 01000000 ...`. Targeting only; no answer (log :5560-5562) |
| C→S | Talk 766 (16) | target u64, handler u32, u32 0 (`decode_client`, event_packets.py:170-175) | `245d3800 01000000 6d000100 00000000` |
| S→C | EventStart 721 (24) | target u64, handler u32, type u8 1, flags u8 0, pad, arg u32 0 (event_packets.py:75-79) | `245d3800 01000000 6d000100 01 00 0000 00000000` |
| front→rules | `{"type":"aetheryte-op","op":"attune","id":8}` | QuestHost.cs:139-142 | → `{"type":"aetheryte-result","accepted","newlyAttuned","id":8}` |
| S→C | ACS 509 via ActorControlSelf 522 (32), only when newlyAttuned | cat u32 509, p1 aetheryte, p2 1 (event_packets.py:340; intro_tour.py:294-296) | `fd010000 08000000 01000000 00000000 ...` |
| S→C | EventPlay 502 (40) | target u64, handler u32, scene u16, flags u64 @0x10, count u8 @0x18, params @0x1c (event_packets.py:82-93) | scene 2, flags 0, params []; after its return, scene 3, flags 0 or `OF_QUEST_INTRO_FADE_FLAGS` (scene 3 is in lastFadeIsFadeOut) |
| C→S | EventReturn 710 (16) | handler u32, scene u16, status u8, count u8, params u32[] | `6d000100 0200 00 02 00000000 00000000`. The two-value quest tail is stripped (log :5585) |
| front→rules | `{"type":"quest-op","op":"intro-todo","questId":65645,"kind":"aetheryte","npc":0,"aetheryte":8}` | QuestHost.cs:104; RunService.IntroTour.cs:45-87 | entry seq 1, vars [0, 1, 16, 0, 0, 0] |
| S→C | UpdateQuest 718 (24) | slot u8, entry 16 B: quest u16 (id - 0x10000), seq, flags, acceptJob, markerA u16, markerB u16, vars[6] @0xa (event_packets.py:247-274) | `<slot> 000000 6d00 01 00 1a 00 0000 0000 00 01 10 00 00 00` (acceptJob 26) |
| S→C | QuestTracker 820, EventFinish 177 (16): handler, type 1, result 1, arg 0; Conditions 792 zero | event_packets.py:95-99 | `6d000100 01 01 0000 00000000` |

**Fallback when the client sends the Aetheryte handler 0x50008** (`route_aetheryte`, intro_tour.py:212-226):
- The front sends attune, then intro-todo, then the menu scene 0 with flags SCENE_FLAG_MENU (event_flow.py:1204-1206).
- The two quest scenes are skipped.
- The menu returns are handled as today (event_flow.py:1222-1241).

**Guild and merchant targets** are unchanged code paths (intro_tour.py:189-204):
- 繆里: Talk 766 with the quest handler on the ENpc instance 1673275 (0x19883B), target `3b881900 01000000`. Scene 6 follows; its return sends intro-todo with kind guild and npc 1000895. Vars become [1, 1, 16, 0, 0, 0] if the aetheryte was done first.
- 斯沃茲佈雷特: instance 2093197 (0x1FF08D), scene 4 (NpcTrade).
  - Return [1] or `[1, item, qty]`: scene 5, then intro-todo with kind merchant and npc 1001217. Byte 1 gets the UI8BH nibble (0x10) and the item counter UI8CH drops to 0.
  - Return [] (cancel): EventFinish, nothing credited (tradeCancel is empty, as for 65644).
- The third ToDo moves the quest to seq 255 with the counters cleared (RunService.IntroTour.cs:80-85).

**Report:** 巴德龍 1000972 in 128, scene 7, on the existing report path. Reward 107 gil, expFactor 400 (definition `rewards`, client-sheet).

## 3. Rules-host protocol additions

- **Required: none.** `QuestIntroAccept` and `QuestIntroTodo` are table-driven. `IntroTourTable.Load` (IntroTour.cs:31-54) reads any row with four distinct counter names; 65645 uses UI8BL, UI8AL, UI8BH and UI8CH. The start-class refusal comes from `rules.AcceptBlock` (RunService.IntroTour.cs:32), read from playable.json `requirements.startClassJobId` 26.
- **Optional A (switch `OF_QUEST_INTRO_EXCLUDE`)**: comma list of quest ids, default empty.
  - In `IntroTourTable.Load`, rows whose id is listed are dropped after parsing.
  - `QuestSwitches.Names` (IntroTour.cs:61) and `intro_tour.QUEST_SWITCHES` (intro_tour.py:42) gain the name, so both start lines show it. This changes the `QUEST switches:` text, so update the tests that compare it.
  - The `INTRO switch on` line (Program.cs:198) then lists the effective ids.
- **Optional B (defensive)**: `QuestHost.State` (QuestHost.cs:52-55) adds `firstClassJobId` (the career's `OriginalClassJobId`). The front uses it only in `intro_tour.route`'s offer branch (see §5). If the field is absent, the front keeps today's behaviour.

## 4. Quest-definition fields and data

1. **playable.json**: append `work/e27/lanes/gap-data-2/stage/data/original-client/quests/e27-gap-data-2/65645.json` `.definition` (lines 89-423).
   - Add `"order": <max existing order + 1>` for schema uniformity. No loader reads `order` from playable.json (MEASURED-static grep: `StoryQuests.cs:548` reads `order` from data/story/msq, a different file).
   - Keep `capabilities: ["attune"]`. With `OF_QUEST_INTRO` unset, the quest is still never offered (event_flow.py:404, unsupported capability). Play-Original.cmd behaviour therefore does not change.
   - `targetAetheryte` and `gates` are informational: nothing in `src/` or `work/original-client-run` reads them. The intro-tour row is the operative data.
   - Do not add 65644/65645 to `aliases`. They are start-class variants and `AcceptBlock` separates them; 65998 joins them with `any`.
2. **intro-tour.json**: do not append the row by hand.
   - Set `build_intro_tour.py` `CITIES['limsa']` (line 29) to `quests=[65644, 65645]`.
   - Update the comment at :25.
   - Set `SCENE_LABEL['limsa']` (:42) to `'INFERRED from scene content (the Lua has no SEQ_n defines); content-checked by derive() (Wait-only, ScreenImage, NpcTrade, Talk, QuestReward)'`.
   - Change `labels.OPEN` (:143) to drop the handler question. Add `MEASURED-live: quest handler at seq 1 (66105), Aetheryte handler 0x5000x without a waiting quest (live3)`.
   - Regenerate after the playable.json entry lands. `--check` must then pass.
   - The row will equal gap-data-2 `introTourRow` except `sceneLabel` (E12).
3. **Generator gate**: `work/e25d/tools/build_playable_e25d.py:295-298`.
   - Today a `deliver-item`/`talk` target that is not an ENpc becomes `"<type> target <id> not placed"`. This is how 65645 was dropped (`data/original-client/quests/playable-blocked-e25d.json:348-352`; `small_gaps_e25d.py:103` says the step is mistyped in the records).
   - Change: skip the placement test for a target that is an Aetheryte row. Use the actor's `kind` when the record has one; otherwise use an id below 1,000,000 that resolves in `data/original-client/travel/aetherytes.json` with a `crystal` entry. Also skip actors whose `kind` is EObj (gap-data-2 HOOKS.md item 5).
   - Map such a step to type `attune-aetheryte` (line 233 already adds the capability).
   - If the integrator does not rerun the generator, a check must assert that the playable.json 65645 entry exists, so a later rerun cannot silently drop it (test T10).
4. **check_gap_data_2.py --merged** after merging (HOOKS.md item 6).

## 5. State machine (per character, per intro quest)

```
not-offered ──(client Talk, quest handler, prerequisite 65643 done, start class ACN)──> OFFER(scene 0)
OFFER ──return [1]──> ACCEPT(scene 1) ──return──> rules accept (seq 1, UI8CH=1) ──> EventFinish; rules opening exit 181→128
OFFER ──return [0] / Esc──> EventFinish (nothing)
SEQ1 { aetheryte: 0|1 (UI8BL), merchant: 0|1 (UI8BH), guild: 0|1 (UI8AL) }, item UI8CH = 1 - merchant
  aetheryte target + quest handler + nibble 0 ─> attune ─> [ACS 509 if new] ─> scenes 2,3 (or none, OF_QUEST_INTRO_AETHERYTE_SCENES=0) ─> intro-todo ─> EventFinish
  aetheryte target + Aetheryte handler 0x50008 + nibble 0 ─> attune ─> intro-todo ─> menu scene 0 (normal aetheryte session)
  aetheryte target, nibble 1 ─> EventFinish (quest handler) / normal menu (Aetheryte handler)
  繆里 + nibble 0 ─> scene 6 ─> intro-todo guild ─> EventFinish ; nibble 1 ─> EventFinish
  斯沃茲佈雷特 + nibble 0 ─> scene 4 ─ [1]/[1,item,qty] ─> scene 5 ─> intro-todo merchant ─> EventFinish
                                     └ [] ─> EventFinish (not credited, re-talk allowed)
                                     └ YIELD ─> release after OF_QUEST_INTRO_YIELD_RELEASE_S (existing)
  issuer 巴德龍 1002697 at seq 1 ─> EventFinish (intro_tour.py:205-208)
  all three nibbles 1 ─> rules seq 255, counters cleared
SEQ255 ──Talk 1000972 in 128──> scene 7 (reward) ──> rules complete ──> QuestCompleteFlag; 65998 needs level 4
```

Refusals come from RunService.IntroTour.cs:43: wrong-aetheryte, attune-first, wrong-npc, already-credited, not-at-intro-step. A refusal is logged and finished with result 0 (intro_tour.py:289-291, 307-317).

**Offer guard (Optional B)**: in `route()`'s `act is None` branch, if `row['startClassJobId']` differs from `flow.mirror.first_class` and that value is known, finish the event with the note `intro: quest <q> start class <a> != character first class <b>: not offered`.
- Without the guard, an MRD who somehow sent 65645's handler would see the offer and accept scenes and then get the rules refusal `class`.
- The client is INFERRED to filter by start class itself: live3 F1561 shows only 65644's handler for an MRD.

## 6. Switches and variants

| Switch | Values (default) | Effect | Play-Trial.cmd | Label |
| --- | --- | --- | --- | --- |
| `OF_QUEST_INTRO` (exists) | 1 / unset | Serves all 8 intro quests, 65645 included | already `set OF_QUEST_INTRO=1` (line 7); no new line | E1-E6 MEASURED-live for Ul'dah/Limsa accept; 65645 INFERRED |
| `OF_QUEST_INTRO_EXCLUDE` (new, both ends) | comma ids (empty) | Drops listed rows from the table on both ends; the quest falls back to "not offered" (capability attune) | add the comment line `rem set OF_QUEST_INTRO_EXCLUDE=65645  (turns off only the ACN tour)` | implementation_choice |
| `OF_QUEST_INTRO_AETHERYTE_SCENES` (new, front) | 1 / 0 (1) | 0: after the attune result on the quest handler, play no aetheryte scene; send intro-todo at once, then EventFinish. Fallback for the INFERRED Limsa scenes 2/3 (camera at LOC_POS_CAM1) | not set (1) | INFERRED alternative |
| `OF_QUEST_INTRO_FADE_FLAGS` (exists) | int (unset = 0) | Flags for the scenes in lastFadeIsFadeOut [1, 3, 5, 7] | not set | INFERRED |
| `OF_QUEST_INTRO_TRADE_AID` (exists, TEST AID) | 1 (unset) | Counts the trade as handed over | never in acceptance play | TEST AID |
| `OF_ATTUNE_CAST` (new, front, optional; may be deferred to interact-castbar) | 0 / ac / acs (0) | See below | not set | INFERRED sequence; carrier OPEN |

**`OF_ATTUNE_CAST` sequence** (from `work/lane-attune/findings.md:45`, INFERRED in quest context):
1. Before the attune op, send category 3 {1, 19}: as AC 921 from the player actor (`ac`, the statically traced entry, findings.md:21) or as ACS 522 (`acs`).
2. Hold for 5 s (EventAction 19 CastTime, findings.md:28).
3. Then send the attune op and continue as today.
4. After a new attune (ACS 509), send notice opcode 484 with the Aetheryte handler: `<handler u32 0x00050008><notice u8 0><count u8 1><pad 2><arg u32 1>`. These are the probe bytes of live-batch.ps1:83 with 9 replaced by 8.
5. If the client sends a position update of 1 m or more during the 5 s, send AC 15 {0x219, 4, 19, 0}, finish with result 0 and do not attune.

## 7. Offline tests to write or update

Use ephemeral loopback ports and temp save dirs. Never touch state/original-client or careers.json.
- **T1 builder**: `build_intro_tour.py --check` passes after the regeneration. The 65645 row equals gap-data-2 `introTourRow` except `sceneLabel`. The limsa tour lists [65644, 65645].
- **T2 test_intro_tour.py**:
  - `SEVEN` (:57) becomes `EIGHT` including 65645.
  - :84-85: the table equals the attune quests of playable.json, and 65645 is now in PLAYABLE.
  - :353-357: "serves 8 quests" in the install line and log line.
  - :468: all 8 quests take 6 rules ops each.
  - :580-582: drop 65645 from the "not in playable.json" list.
  - PREV (:286) gets 65645: 65643.
  - New cases:
    - every one of the 6 ToDo orders for 65645 reaches 255 only on the third ToDo;
    - vars after each step: [0,0,16,0,0,0] → aetheryte [0,1,16,...] → merchant [0,17,0,...] → guild seq 255;
    - an already-attuned aetheryte 8 still credits;
    - trade cancel [] leaves the state unchanged;
    - the `[1, 2000105, 1]` shape credits.
- **T3 byte replay** (new, INFERRED): build the 766 payload `245d3800010000006d00010000000000` for a mirror with 65645 at seq 1. Assert the opcode sequence 721 → (rules attune) → 522 cat 509 {8,1} → 502 scene 2 → (710 scene 2 [0,0]) → 502 scene 3 → (710 [0,0]) → (intro-todo) → 718, 820, 177 result 1, 792. Assert the payload bytes per §2. This is the same order as the 66105 log lines :5572-5686.
- **T4 fallback**: a 766 with handler 0x00050008 while 65645 waits gives attune → intro-todo → menu scene 0 flags SCENE_FLAG_MENU, with no quest scene. With the nibble already set it gives the plain menu.
- **T5 tests/Reimagined.IntroTour.Checks/Program.cs**:
  - `seven` (:60) gains 65645;
  - :115 asserts `IntroHandles(65645)`;
  - :335 drops 65645 from "not listed";
  - add: ACN career accept 65645 is accepted and MRD is refused `class`; MRD accept 65644 is accepted and ACN is refused;
  - add: ToDo permutations for 65645.
- **T6 tests/Reimagined.Quests.Checks/Program.cs:1080-1081**: the opening-exit fired list becomes [65621, 65644, 65645, 65659, 65660, 66104, 66105, 66106]; update the comment.
- **T7 IntroSelfTest.cs:38**: `== 8`, or better `table.Quests.Keys` equals the playable.json quests with capability attune minus `OF_QUEST_INTRO_EXCLUDE`. Update the message text.
- **T8 test_quest_trial.py:227-228**: 65645 is now in plans but not `_available` (attune, switch off).
- **T9 test_opening.py:163-164**: "8 of them are in playable.json".
- **T10 switch off**: with `OF_QUEST_INTRO` unset, 65645 is not offered and the front and rules outputs for every other quest are byte-identical to HEAD (the existing off-path comparisons in test_intro_tour.py and IntroTour.Checks). Also assert that the playable.json 65645 entry exists and that `build_playable_e25d` no longer reports `target 8 not placed`, if the generator is touched.
- **T11 `OF_QUEST_INTRO_EXCLUDE=65645`**: both ends drop the row (the rules `INTRO switch on` line lists 7; the front install line lists 7); `QUEST switches:` shows the value on both ends.
- **T12 `OF_QUEST_INTRO_AETHERYTE_SCENES=0`**: the quest handler path sends attune → intro-todo → EventFinish with no 502.
- **T13 (only if implemented) `OF_ATTUNE_CAST`**:
  - `ac` and `acs` each produce the category 3 {1,19} packet on the stated opcode, then the 5 s timer, then attune and notice 484 bytes.
  - Moving 1 m or more gives AC 15 and no attune.
  - `0` gives byte-identical output to today.
- **T14**: `check_gap_data_2.py --merged`; `sh work/e14/run-suites.sh work/e28/w-attune fast`; `sh work/original-front-build.sh test` (SELFTEST).
- **Not needed**: `check_enemy_names.py`, because no spawn source changes.

Docs to touch with the code:
- the `intro_tour.py` docstring (:1-20, "seven", and the OPEN note);
- `work/e26/live/intro.md` "7 quests" log lines (:72, :89);
- docs/original-client-play.md, a new E28-attune section.

## 8. Live-checklist lines (implementer appends to work/e28/live-checklist.md)

- `attune 65645 (Play-Trial, OF_QUEST_INTRO=1, OF_QUEST_TRIAL=65643): new ACN in Limsa → finish 65643 → 巴德龍 offers 冒險者入門 → walk 128→129 (first Limsa town crossing) → aetheryte 8: look for front "intro: quest 65645 aetheryte 8 on the quest handler (target 0x100385d24)" and scenes 2,3; INFERRED scenes - if scene 3 misplays set OF_QUEST_INTRO_AETHERYTE_SCENES=0; to drop the ACN tour only: OF_QUEST_INTRO_EXCLUDE=65645.`
- `attune 65645 trade/guild: 斯沃茲佈雷特 hand-over shows 陳舊的八分儀 in the trade window (scene 4 → 5, vars byte1 0x11), 繆里 scene 6 ticks 拜訪巴術士行會; third tick → report 巴德龍 in 128 scene 7, 107 gil; screen back after scenes 3/5/7 (else OF_QUEST_INTRO_FADE_FLAGS=0xC02).`
- `attune teleport list after the tour (and after relog): empty = login-unlock-state not landed (owned by that spec), not an attune defect.`
- Only if `OF_ATTUNE_CAST` is implemented: `attune cast: OF_ATTUNE_CAST=ac shows 「共鳴」 5 s cast and 「到達了乙太之光！」; no cast → try OF_ATTUNE_CAST=acs; player stuck after cast → OF_ATTUNE_CAST=0.`

## 9. Quests unblocked and their definition source

| Quest | Name | Effect | Definition source |
| --- | --- | --- | --- |
| 65645 | 冒險者入門 (ACN, startClassJobId 26) | becomes playable under `OF_QUEST_INTRO=1` | gap-data-2 FINAL (READY.md exists; there is no Codex alternative, `work/codex/takeover2/gap-data-2` is absent): `work/e27/lanes/gap-data-2/FINAL/gap-data-2.patch` → `data/original-client/quests/e27-gap-data-2/65645.json` |
| 65998 | 前往盛夏農莊 (previous 65644 or 65645, Lv4) | becomes reachable for ACN starters; MRD starters already reach it through 65644 | already in playable.json |

Dependencies outside this capability, none of which this capability can satisfy:
- **65643 歡迎來到海洋之都** is still served only by `OF_QUEST_TRIAL=65643`, which is not set in Play-Trial.cmd. live3 measured it whole (E7). Its owner should decide whether to add `if not defined OF_QUEST_TRIAL set OF_QUEST_TRIAL=65643`. The value is a comma list (quest_trial.py:31-36).
- **ACN character creation** in the lobby and the rules career: the owner saw 巴術士 in the class list (live3.md:132). The rules creation path for class 26 has not been exercised (OPEN).
- **Limsa 128↔129 town crossing**: exit data exists (E11), live OPEN. The same dependency already applies to 65644, whose aetheryte and merchant are in 129.
- **Attune bits at login** (teleport list, home-point name): login-unlock-state.

## 10. Decision: keep `attune` out of both served-capability lists

`SUPPORTED_CAPABILITIES` (event_flow.py:376) and `FrontServedCapabilities` (ClientQuests.cs:105) stay at four names. Reasons:
1. The step is served only for rows of the intro table; listing it would also offer a future attune quest that has no row.
2. `Reachable` (ClientQuests.cs:110-121) feeds only the interim skill lock (RunService.cs:927-930). An unreachable gate quest counts as satisfied, so the downstream skills stay unlocked, which is the lenient direction. Listing `attune` would lock those skills until the tour is done.
3. Five tests assert the four-name set: test_eobj_install.py:282, test_intro_tour.py:355, test_station_flow.py:165 and :270, test_trade_multi.py:181.

The in-memory lift in `intro_tour.install` (intro_tour.py:84-106) stays the mechanism.

## 11. OPEN (each is a live question; none blocks the offline implementation)

1. Limsa scenes 2-7 for 65645: INFERRED. The fallback is `OF_QUEST_INTRO_AETHERYTE_SCENES=0`.
2. Whether a scene whose last fade is a FadeOut returns the screen with flags 0 (M3): scenes 3, 5 and 7.
3. Whether the event item 陳舊的八分儀 shows in the trade window from the counter alone. It worked for the Ul'dah items in live1 and live2.
4. The 128↔129 crossing.
5. ACN creation.
6. The cast carrier (ACS 522 vs AC 921) and whether notice 484 duplicates scene 3's ScreenImage on the quest path.
7. Whether ACS 509 at runtime fills the teleport window within the same session (live3 tested only after a relog).
