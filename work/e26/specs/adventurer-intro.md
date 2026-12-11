# adventurer-intro

switch: OF_QUEST_TRIAL_CAPS=attune

# Spec: make the eight 冒險者入門 quests completable behind trial capability `attune`

Status of this spec: static investigation only. Nothing was built, run or edited. The result is "completable pending four live observations" (section 8), not "completable". Labels: MEASURED-static (file:line), INFERRED, OPEN (needs the client). The R10 Sapphire scripts are reference clues only (INFERRED).

## 1. Goal
With `OF_QUEST_TRIAL_CAPS=attune` (default unset = byte-identical to today), a new character can: accept the second MSQ in 181/182/183, be moved to the city, tick the three seq-1 ToDos (aetheryte, guild, merchant hand-over) independently and in any order, reach seq 255 only when all three are set, report and unlock station 3. Quests: 66104/66105/66106 (Ul'dah), 65621/65659/65660 (Gridania), 65644 (Limsa) and, as a separable step B, 65645 (Limsa ACN, not in playable.json).

## 2. Per-quest table (the data the new module needs)
Sources: `data/story/scenes/<id>.json:1` keys `defines`, `hooks.IsAcceptEvent.steps`, `hooks.GetTodoArgs.steps`, `hooks.GetEventItems.steps`, `scenes[].steps[method=NpcTrade]`; NPC territories from `data/original-client/quests/playable.json` targetEnpc and `data/original-client/npcs/<T>.json`.

| Quest (start class) | Issuer @opening | Aetheryte id / instance @terr / nibble | Guild NPC @terr / nibble | Merchant NPC @terr / nibble | ITEM0 (count nibble UI8CH at seq 1) | Receiver |
|---|---|---|---|---|---|---|
| 66104 (GLA 1) | 1003988 @182 | 9 / 3885037 @130 / UI8BL | 1002277 露露茨 @131 / UI8AL | 1003908 塞塞羅加 @131 / UI8BH | 2000386 | 1001353 @130 |
| 66105 (PGL 2) | same | same | 1001286 伽伽魯納 @130 / UI8AL | same / UI8BH | 2000387 | same |
| 66106 (THM 7) | same | same | 1002279 雅雅凱 @130 / UI8AL | same / UI8BH | 2000388 | same |
| 65621 (LNC 4) | 1001140 @183 | 2 / 3693652 @132 / UI8AL | 1000251 吉莉安 @133 / UI8BH | 1000768 帕瑟蒙特雷 @133 / UI8BL | 2000074 | 1000100 @132 |
| 65659 (ARC 5) | same | same | 1000197 艾塞麗娜 @132 / UI8BH | same / UI8BL | 2000119 | same |
| 65660 (CNJ 6) | same | same | 1000323 瑪代勒 @133 / UI8BH | same / UI8BL | 2000120 | same |
| 65644 (MRD 3) | 1002697 @181 | 8 / 3693860 @129 / UI8BL | 1000926 布拉烏托塔 @128 / UI8AL | 1001217 斯沃茲佈雷特 @129 / UI8BH | 2000104 | 1000972 @128 |
| 65645 (ACN 26) | same | same / UI8BL | 1000895 繆里 @129 / UI8AL | same / UI8BH | 2000105 | same |

Nibble mapping is MEASURED-static (each quest's `IsAcceptEvent` tests `1 <= GetQuestUI8xx` per actor; note the mapping differs by city). All target NPCs have spawn policy `standing` in the npcs files except 繆恩 1000100 @132 (quest-gated, its questIds include the three Gridania ids) — MEASURED-static; standing ENpcs are client-placed (docs/original-client-play.md E13 note quoted in `bridge_front.py:779-781`).

Scene plan per interaction:

| Interaction | Ul'dah (66104/5/6) | Gridania (65621/59/60) | Limsa (65644/45) |
|---|---|---|---|
| Accept at issuer | 0 (QuestOffer) → on [1]: 50 (contains QuestAccepted, ends FadeOut) | 0 → 50 | 0 → 1 (QuestAccepted, ends FadeOut) |
| Aetheryte | 1 (Wait 60) → 2 (奈奈巴露, ScreenImage, HowTo, ends FadeOut) | 51 (wait) → 1 (尼希亞, ends FadeOut) | 2 (empty) → 3 (ends FadeOut) |
| Guild NPC | 3 | 2 | 6 |
| Merchant | 4 (SetNpcTradeItem + NpcTrade; returns [1] on confirm, [] otherwise) → 5 | 3 (NpcTrade ITEM0 x1; returns [1,a,b,c] on confirm) → 100 on confirm / 99 on cancel | 4 → 5 |
| Report at receiver | 8 (QuestReward) | 5 | 7 |

Gridania scene numbers are MEASURED-static (defines `SEQ_1_ACTOR1=1`, `SEQ_1_ACTOR1_WAIT=51`, `SEQ_1_ACTOR2=2`, `SEQ_1_ACTOR3=3`, `SEQ_1_ACTOR3_NPCTRADEOK=100`, `_NPCTRADENO=99`, `SEQ_2_ACTOR4=5`, `SEQ_0_ACTOR0_LQ=50`). Ul'dah and Limsa bindings are INFERRED from speaker keys and NpcTrade presence in the scene steps (no SEQ_n defines), with the reference scripts agreeing.

Consequence, MEASURED-static: the seq-1 `interactions[]` in playable.json and `data/original-client/quests/scenes/66104.json` are wrong for these quests (66104: guild NPC bound to scene 2 = the aetheryte explanation, merchant bound to scene 3 = the guild talk, scene 50 bound to a seq-1 talk; no interaction has completesStep). The new module must NOT reuse them.

## 3. What each end does today (MEASURED-static)
Front (`work/original-client-run/event_flow.py`):
- `SUPPORTED_CAPABILITIES` :358 lacks `attune`; `_available` :386 keeps the seven off the offer list. In `OF_SCENES_NEW=1` mode (required for the first quests 66130/65575) seq 1 additionally gets `scenesBlocked` at :208 (no completing interaction) and `_available` :380 refuses, so adding the capability alone is not enough.
- `scene_interaction` :348 skips seq-1 interactions without completesStep; `_route_Quest` :953-956 only serves `talk`/`report` steps: a talk to either seq-1 NPC ends "nothing to do".
- `on_talk` :742 resolves only NPC targets; a 766 with the quest handler on an aetheryte gives `base=None` and ends at :954. `NpcTable.resolve_target` :316-324 has no aetheryte-instance lookup (aetherytes are client-placed; measured 766 target for shard 34 was `0x1003f9ac0` = instanceId 4168384 | 1<<32, docs/original-client-play.md:1452).
- `_route_Aetheryte` :1105 sends `aetheryte-op attune` only when the id is not in the mirror, then ACS 509 and the menu; no quest credit.
- Accept plays only scene 0 (Ul'dah/Gridania) and sends `accept` at the offer return; scene 50 never plays. For 65644 the plan is [0, 1] and the accept is sent after scene 0, so under `OF_OPENING=1` the host's `OpeningExitOnAccept` (`src/Reimagined.OriginalFront/Program.cs:727`, :2365) emits the zone change while scene 1 is being played: an existing collision (INFERRED from the code order; never run live).
- `on_client` :1172 forwards only `params` of a `return_ext` (512); the 32-byte block is dropped.
Rules host:
- `QuestRules.Talk` (`src/Reimagined.Runs/ClientQuests.cs:485-496`): on an attune-aetheryte step any target NPC passes once `log.Attuned.Count > 0` (any aetheryte anywhere) and `Credit(..., need 1)` advances straight to 255. No per-ToDo state.
- `HandOver` :503-511 refuses these steps (`not-a-hand-over-step`); `Accept`/`InitCounters` :424-440 never set UI8CH, so the client has no ITEM0 to trade (GetEventItems reads UI8CH at seq 1).
- `RunService.AetheryteAttune` (`RunService.Quests.cs:271-275`) registers any id, no quest link.
- `QuestCatalog.FrontServedCapabilities` (:101) lacks attune; it only feeds `Reachable`/`QuestPlayable` (job-action interim gating) and Codex's check; `QuestAccept` does not test capabilities, so it can stay unchanged.
- 65645 is absent from playable.json (definitions-e25d.json: type deliver-item, gate "deliver-item target 8 not placed"); its Lua is structurally identical to 65644.

## 4. Switch
`OF_QUEST_TRIAL_CAPS` = comma list, read by both processes; this spec defines the value `attune`. No "trial capability" convention exists in the tree (grep of docs/claude/now.md, codex-tasks/2*.txt, work/e26: none), so this name is a proposal; align it with whatever sibling specs choose. Unset/without `attune`: every hook below returns immediately. Required companions for the live flow: `OF_OPENING=1`, `OF_SCENES_NEW=1`.

## 5. Changes — front
New file `work/original-client-run/intro_tour.py` (table-driven, legacy flat-scene plumbing: `s.scenes` + `_play_next`, not SceneRun, so scene_flow.py is untouched):
- `enabled()`; `TABLE` loaded from new data file `data/original-client/quests/intro-tour.json` (section 2 rows: aetheryte id, npc ids, nibble names, scene plans, optional per-scene flags default 0, issuer, plus a full playable-schema record for 65645).
- `install(plans)`: when enabled, pop `scenesBlocked` from seq 1 of table quests (in memory) and inject the 65645 record if missing. Idempotent.
- `route(flow, s, step, qid, base, act) -> bool`:
  - not active: check `_available`; play scene 0; on return [1] play the accept scene (50 or 1); on its return send `quest-op accept` (npc = issuer). The existing generic quest-result branch then sends UpdateQuest and EventFinish; the host emits the result before its opening-exit `zone` message (Program.cs:725-727), which removes the scene/zone collision without a host change. Decline: finish.
  - seq 1, target resolves to the table aetheryte (type-1 object id == instanceId in `table.doc['aetherytes']`, or a spawned aetheryte entity, or — fallback — object id == aetheryte id) and its nibble is 0: send existing `aetheryte-op attune {id}` first; on result send ACS 509 only when newlyAttuned; play the two aetheryte scenes; after the last return send `quest-op intro-todo {kind:'aetheryte', aetheryte}`; finish. Credit even when the id was already attuned.
  - seq 1, base == guild NPC, nibble 0: play the guild scene; on return send `intro-todo {kind:'guild', npc}`; finish.
  - seq 1, base == merchant NPC, nibble 0: play the trade scene; confirm iff first param == 1 (any carrier); on confirm play the follow-up scene (5 / 100), then `intro-todo {kind:'merchant', npc}`; on cancel play 99 (Gridania) or finish. Log status, params and carrier kind on every trade return.
  - anything else for a table quest at seq 1: finish with a note. Seq 255 returns False so the existing report path runs.
- `route_aetheryte(flow, s, step, aid) -> bool` (fallback when the client sends handler 0x5000x instead of the quest handler): if a table quest is active at seq 1 with that aetheryte and nibble 0, do attune + `intro-todo` credit, then the normal menu; quest scenes are skipped and a note is logged.
- `on_return(flow, s, step, cur, params)` and `on_rules(flow, s, step, msg)` drive the state in `s.ctx['intro']`.
Hook lines in existing `event_flow.py` (all guarded, no-ops when disabled):
1. top: `try: import intro_tour as intro / except ImportError: intro = None` (next to the scene_flow import :45).
2. `unsupported_capabilities` :361-362: subtract `intro.trial_caps()` as well (literal `SUPPORTED_CAPABILITIES` stays, so tools/claude/check_capabilities.py and Codex's 05 checks keep passing with the switch unset).
3. `EventFlow.__init__` :587: `intro.install(plans)`.
4. `_route_Quest` after :926: `if intro and intro.route(self, s, step, qid, base, act): return`.
5. `_route_Aetheryte` after :1107: `if intro and intro.route_aetheryte(self, s, step, aid): return`.
6. `_on_return` :976 first line of the Quest branch: `if mode == 'intro': return intro.on_return(...)`.
7. `on_rules` inside the try at ~:831: `if s.ctx.get('mode') == 'intro': intro.on_rules(...)` before the type dispatch (covers quest-result and aetheryte-result).
Optional 1-line hunk: pass `d.get('extra')` for `return_ext` at :1172 so the trade branch can log the 512 block.

## 6. Changes — rules host
New file `src/Reimagined.Runs/IntroTour.cs`: `IntroTour.Enabled` (env), table loader for the same json, `Handles(questId)`.
New file `src/Reimagined.Runs/RunService.IntroTour.cs` (partial RunService, receipted like the other quest ops):
- `QuestIntroAccept(op, questId, npc)`: after a successful `QuestAccept`, set `Counters["UI8CH"] = 1` (ITEM0 count) and return the entry.
- `QuestIntroTodo(op, questId, kind, npc, aetheryte)`: quest active at seq 1 else refuse; aetheryte: id must equal the table id and be in `log.Attuned`; guild/merchant: npc must match; merchant also sets UI8CH = 0; set that ToDo's nibble to 1; refuse `already-credited`; self-heal invariant at seq 1: UI8CH = 1 - merchantNibble. When all three nibbles are 1: `Seq = NextSeq(1) ?? 255`, `Credited = null`, `Counters.Clear()` (INFERRED need: GetEventItems reads ITEM0 count from UI8BH at SEQ_FINISH, which is a ToDo nibble that would otherwise still be 1 and re-show the handed-over item).
Hook lines in `src/Reimagined.OriginalFront/QuestHost.cs` `Handle` switch (:98-112), all with `when IntroTour.Enabled && IntroTour.Handles(q)` placed before the existing arms: `"accept"` → `QuestIntroAccept`; `"intro-todo"` → `QuestIntroTodo`; `"talk"` → refusal `intro-uses-todo-op` (closes the early-advance hole). With the switch unset the existing arms answer exactly as today (`intro-todo` → `unknown-op`).
Step B (65645 only): `Program.cs:151` becomes `QuestCatalog.Load(IntroTour.Enabled ? IntroTour.MergedPlayable(questData, workDir) : questData)`; `MergedPlayable` writes playable.json + the 65645 record and a copy of quest-exp.json into a private work directory outside the repo data (the EXP table is set only inside `Load` from the sibling file, ClientQuests.cs:214-220, so rebuilding the catalog through its constructor would lose it). No edit to ClientQuests.cs, Quests.Checks/Program.cs, test_event_flow.py, test_scene_flow.py or scene_flow.py is needed.

## 7. New checks (new files only)
- `work/original-client-run/test_intro_tour.py`: per city one quest: accept order 0 → accept scene → accept op; each ToDo alone does not advance; all six ToDo orders reach 255; already-attuned aetheryte still credits; trade cancel leaves state; Gridania 4-value trade return; handler-0x5000x fallback; 65645 injected only when enabled; scenesBlocked cleared only when enabled.
- same file, off-state: with the switch unset, replay accept / guild talk / merchant talk / aetheryte talk for one quest per city and assert packets, rules and notes equal a run with the module absent.
- `tests/Reimagined.IntroTour.Checks/Program.cs` (new project): nibble-by-city, UI8CH 1 → 0, clear at 255, wrong aetheryte/NPC refused, talk refused when on; off-state answers of `accept`, `talk`, `hand-over`, `intro-todo` unchanged; merged catalog keeps QuestExp and adds only 65645.
- `work/e26/tools/check_intro_tour_table.py` (new): re-derive actor → nibble, aetheryte id, ITEM0 and the trade scene from `data/story/scenes/<id>.json` and compare with intro-tour.json.

## 8. Risks
- NpcTrade answer carrier (M2) has never been measured; all eight quests and 66207 depend on it.
- Event item: only UI8CH is set; whether the client also needs a key-item container packet is OPEN.
- Scenes ending in FadeOut (aetheryte, merchant follow-up, accept, report) are sent with flags 0; a black screen is possible. The data file carries per-scene flags so 0xC02 can be tried without code changes.
- A character at seq 1 that logs in with the switch off cannot progress (and the old `Talk` rule could then jump it to 255 if a talk op were sent; the front does not send one for these steps today).
- Accept is sent after the accept scene, so the client shows its QuestAccepted banner before the rules confirm.
- Limsa: 65644/65645 stay unreachable in play because 65643 is not in playable.json; the exit from 181 has no data support (no TERRITORYTYPE0/POPRANGE0 defines) and uses the same-coordinates rule only.
- No attune cast bar / EventNotice: docs/original-client-play.md:2192 reports them from run e21-eat, but no sender exists in the working tree; treated as cosmetic and out of scope.

## 9. Next stations (what blocks each)
- 66131 烏3 (issuer 1001353 @130 → 帕帕夏恩 1003995 @141, no capabilities): prerequisite any of 66104/5/6 (this spec) and level 4. Two level-1 MSQ at ExpFactor 400 give 800 original EXP against 300/450/630 (quest-exp.json), i.e. about level 3 (INFERRED: `QuestExpTable.Career` pays a share of the current level). The level-1 class quests in playable.json (e.g. 65789 + 65822, 65881/65880 + 65882; 400 each) or field kills supply the rest.
- 65564 格3 (繆恩 1000100 @132 → 加爾弗里德 1000421 @148): same two gates.
- 65998 利3 (巴德龍 1000972 @128 → 1002626 @134): same, plus Limsa upstream block (65643), and 65645 for ACN.
- 65737 格4 / 65999 利4 (issuer = receiver): the report scene runs a client-side `checkEquippedItemLevel` (item level 5 in head/body/hands/legs/feet, system text in scene 1) and returns [false] otherwise; the front already treats that as "declined". Armour shops exist in 148/134 (shops 262227 / 262292, cheapest five slots 588 gil); item levels of those wares and gil on hand were not verified — unchecked.
- 66207 烏4: not in playable.json (seq 1 mapped by order only), three NpcTrade hand-overs to quest-gated guards 1004599/600/601 @141, ITEM0 2000463 counted in UI8CH with a 3-step ToDo on UI8AH and per-guard nibbles AL/BH/BL. It needs the same per-target-nibble + event-item + NpcTrade machinery, so intro-tour.json should stay table-driven; add it only after M2 is measured.

## files_to_touch
- D:/Download/remake/work/original-client-run/event_flow.py (hooks: module import near :45; unsupported_capabilities :361; EventFlow.__init__ :587; _route_Quest after :926; _route_Aetheryte after :1107; _on_return :976; on_rules ~:831; optional return_ext extra at :1172)
- D:/Download/remake/src/Reimagined.OriginalFront/QuestHost.cs (Handle switch :98-112: three guarded arms accept / intro-todo / talk)
- D:/Download/remake/src/Reimagined.OriginalFront/Program.cs (step B only, :151: load the merged catalog path when the switch is on)

## new_files
- D:/Download/remake/work/original-client-run/intro_tour.py
- D:/Download/remake/data/original-client/quests/intro-tour.json
- D:/Download/remake/src/Reimagined.Runs/IntroTour.cs
- D:/Download/remake/src/Reimagined.Runs/RunService.IntroTour.cs
- D:/Download/remake/work/original-client-run/test_intro_tour.py
- D:/Download/remake/tests/Reimagined.IntroTour.Checks/Program.cs (plus its .csproj)
- D:/Download/remake/work/e26/tools/check_intro_tour_table.py

## live_observations
- Setup: new character, OF_OPENING=1, OF_SCENES_NEW=1, OF_QUEST_TRIAL_CAPS=attune; Ul'dah first, then Gridania. Limsa cannot be reached until 65643 is playable.
- 1. After accepting (scene 0 then scene 50): does the QuestAccepted banner show, does the zone change to 130/132 follow cleanly, and is ITEM0 visible in key items (only UI8CH=1 is sent)?
- 2. Click the main aetheryte (9 / 2) at seq 1: which handler does the 766 carry (quest id or 0x5000x) and what is the target value (expected instanceId | 1<<32)? Does the ToDo tick after the scenes?
- 3. Merchant trade window: opcode, status, params and raw payload of the return for 'hand over' and for 'cancel' (710/486/702 family or 512 with its 32-byte block).
- 4. After each scene that ends in FadeOut without a zone change (aetheryte explanation, merchant follow-up, report): does the screen come back with flags 0? If not, retry with 0xC02 for that scene.
- 5. Do the three ToDos tick independently in the journal in any order, and does the step move to 'report' only after the third?
- 6. At seq 255: is the handed-over item gone from key items and can the report to 莫莫蒂 1001353 / 繆恩 1000100 be completed; does station 3 (66131 / 65564) then appear once level 4 is reached?
- 7. Record the level after the two MSQ rewards (expected about 3) and whether the receiver NPC in the city is shown by the client while the quest is active.

## open_items
- NpcTrade answer carrier (M2) is unmeasured; every one of the eight quests and 66207 needs it.
- Whether the client needs more than UI8CH=1 to hold the event item (key-item container packet) is unknown.
- Which handler the client sends for the aetheryte during seq 1 is unknown; both paths are specified, the 0x5000x fallback skips the quest scenes.
- Scene flags for FadeOut-ending scenes (0 vs 0xC02) are unmeasured.
- No 'trial capability' convention exists in the tree; the switch name OF_QUEST_TRIAL_CAPS is a proposal to align with sibling specs.
- Ul'dah and Limsa seq-1 scene bindings are inferred from speakers and NpcTrade structure (Gridania's are from defines).
- 65645 is a separable step B (merged catalog copy so the EXP table survives); it and 65644 cannot be exercised live until 65643 is resolved, and Limsa's exit from 181 has no data support.
- Existing issue found: with OF_OPENING=1 the current 65644 accept sends the zone change while scene 1 is still playing (code-order inference, never run).
- Station 3 needs level 4; two level-1 MSQ leave the character at about level 3 (inferred), so level-1 class quests or field kills are required.
- Station 4 gear check (item level 5 in five slots) is client-side; item levels of shop wares and gil on hand were not verified.
- 66207 needs the same per-target nibble + event item + NpcTrade machinery and a measured scene order; not covered by this change.
- Attune cast bar and EventNotice reported for run e21-eat have no sender in the working tree; left out as cosmetic.
- Opening-exit arrival still uses same coordinates; switching to TERRITORYTYPE0/POPRANGE0 (4110794 / 2280858) is a separate refinement.

# CRITIQUE

verdict: Usable with corrections. The static data tables hold up, but the spec is not implementable as written: four points must be fixed first (items 1-4 under wrong_or_unsupported). Nothing was built, run or edited; everything below is from reading the working tree.

Confirmed by re-derivation (MEASURED-static):
- Per-city nibble mapping, aetheryte ids, ITEM0 ids and actor ids match `data/story/scenes/{66104,65621,65644,65645}.json` (IsAcceptEvent, GetTodoArgs, GetEventItems, defines).
- Aetheryte instances 9/3885037 @130, 2/3693652 @132, 8/3693860 @129 and all NPC territories and spawn policies match `data/original-client/npcs/*.json`; only 繆恩 1000100 @132 is quest-gated.
- The seq-1 `interactions[]` in playable.json are wrong for these quests and none has completesStep.
- `QuestRules.Talk` (ClientQuests.cs:485-496) advances an attune step on any attunement anywhere; `HandOver` refuses these steps; `InitCounters` never sets UI8CH.
- Program.cs:725-727 emits the quest answer before `OpeningExitOnAccept`, and `ExitCity` (OpeningData.cs:59-60) is satisfied for all three cities (181 maps to 128).
- 65643, 65645 and 66207 are absent from playable.json; stations 65564/65998/66131/65737/65999 are level 4 with no capabilities.
- Two 400-factor level-1 quests give 800 EXP against 300+450, so level 3.
- `QuestExp` has a private setter (ClientQuests.cs:81), so the claim that rebuilding the catalog through its constructor loses the EXP table is right.
- With the switch unset, Codex 05's two applied checks still pass under the proposed hooks.

## wrong_or_unsupported
- 1. NpcTrade carrier is not covered by the hook list. The spec says the trade answer is handled on 'any carrier' but only hooks `_on_return`. `EventFlow.on_yield` (event_flow.py:805-816) drops a yield for a Quest session that has no SceneRun ('yield for handler ... ignored') and sends nothing back. If the trade window answers through the 147 yield family, the intro module never sees it and the event stays open. `scene_flow.py:165` and `:273-277` state the carrier is unmeasured and only assume the 710 family. A hook in `on_yield` is missing, and live observation 3 does not list the yield family.
- 2. `QuestIntroAccept` cannot be 'QuestAccept, then set UI8CH'. `RunService.QuestAccept` (RunService.Quests.cs:61-75) is one receipted `store.Mutate` (SaveStore.cs:93-111) and returns an entry built before any later change. Setting the counter afterwards needs a second receipted mutation, and the answer sent to the client would still carry UI8CH=0 unless re-viewed. It must be a single new mutation in the partial class that repeats the accept checks, calls `rules.Accept`, sets the counter and views the entry.
- 3. Hook 7 (`on_rules`) as worded lets the existing dispatch run as well. If `intro.on_rules` is called 'before the type dispatch' without returning, a `quest-result` also hits `_play_next` at event_flow.py:841 (double finish), and an `aetheryte-result` hits `_aetheryte_result` at :1121, which plays menu scene 0 on the quest handler. The hook must be an exclusive branch.
- 4. Hook 2 edits `unsupported_capabilities` (event_flow.py:361-362), three lines below the `SUPPORTED_CAPABILITIES` literal at :358. Codex's clones (work/codex/apply-notes/clones/takeover-*/work/original-client-run/event_flow.py:358) already change that literal to add 'event-enemies', and apply-order.md rows 12-14 keep further capabilities 'off' for later. A later Codex hunk on :358 would have :361-362 in its context and fail to apply (INFERRED from the clones; no pending patch was read). The spec only cleared the five named files, not event_flow.py.
- 5. Line numbers for the host hook are off. The `quest-op` switch in QuestHost.cs is at :91-105 (`accept` :94, `talk` :95, default :104), not :98-112. `NpcTable.resolve_target` is at :319-329, not :316-324.
- 6. '65645's Lua is structurally identical to 65644' is wrong in two places (data/story/scenes/65645.json). Its `GetTodoArgs` returns [0, 0] for every index, so the journal ToDos will not tick from nibbles. Its `GetEventItems` has no SEQ_FINISH branch, so the clear-at-255 rationale does not apply to it. `IsAcceptEvent` and the scene layout are the same.
- 7. Limsa scene 2 is listed as '(empty)'. It is `Wait, return`, the same shape as Ul'dah scene 1 and Gridania scene 51.
- 8. The 'existing collision' for 65644 (zone change while scene 1 plays) is not reachable today. `_available` refuses the quest for the `attune` capability (event_flow.py:386), and 65643 is not in playable.json. It is a hypothetical about the flat path, not an existing fault.
- 9. 'Ul'dah bindings are INFERRED (no SEQ_n defines)' is too weak for the accept scene. 66104 does define `SEQ_0_ACTOR0_LQ=50`, `TERRITORYTYPE0=130` and `POPRANGE0=4110794`, so scene 50 as the accept scene is MEASURED-static by define. Only the seq-1 scene bindings for Ul'dah and all of Limsa's are inferred (Limsa has no SEQ_ defines at all).
- 10. 'Scenes ending in FadeOut': the scenes actually end `HowTo, return` or `Wait, return`. The accurate statement is that the last fade operation in scenes 2, 5, 8, 50 (Ul'dah), 1, 5, 50, 100 (Gridania) and 1, 3, 5, 7 (Limsa) is a FadeOut with no later FadeIn. That is the same pattern `scene_interaction` (event_flow.py:349-352) treats as unmeasured (M3) and refuses to play through SceneRun.
- 11. 'No trial capability convention exists in the tree' was only checked in docs/claude/now.md, codex-tasks/2*.txt and work/e26. It should be scoped to those files.

## missing
- A guarded hook in `EventFlow.on_yield` (event_flow.py:805) so a yield during an intro trade scene reaches the module and is at least logged with its id and params. Without it the measurement in observation 3 cannot be read from the flow log if the carrier is a yield.
- How the front reads a ToDo nibble. `Mirror.active[q]` holds `vars` (six bytes, event_flow.py:240, :260), not counter names. The module needs a nibble decoder using `UI8_VARS` (event_flow.py:57); the spec says 'its nibble is 0' without saying where the value comes from.
- The quest-return tail strip. `on_scene_return` (event_flow.py:783-785) removes the last two params of every Quest return before `_on_return`. The trade checks ('first param == 1', 'Gridania 4-value return') must be written against the stripped list and fed through `on_scene_return` with the two tail values, or they test a shape the module never receives.
- Long scenes on the flat path under `OF_SCENES_NEW=1`. The spec deliberately avoids SceneRun, but event_flow.py:388 notes that cutscene flags, world hold and the watchdog exist only on the SceneRun path. Scenes 50 (95-139 steps), the aetheryte explanation (78-83 steps) and the merchant follow-up (66-77 steps) would play with flags 0 and no hold. This is under-stated as a risk; it also affects the accept scene played inside the opening territory just before the zone change.
- No import-time side effects for hook 1. `import intro_tour` runs unconditionally, so the module must load `intro-tour.json` lazily and only when the switch is on; otherwise a missing or malformed data file changes behaviour with the switch off.
- How the env switch is read on the host. `OpeningData.SwitchOn` (OpeningData.cs:22) reads the environment per call and is documented as never cached in a static. `IntroTour.Enabled` should follow that, or the off-state checks in a test process that toggles the variable will be wrong.
- Step B side effects. Program.cs:3905, :4017 and :4069 load playable.json directly for the host's own checks, and bridge_front.py:768 loads it for the front; those will not contain 65645. The spec should say whether those paths stay on the repo file (they should) and that the merged copy is only for the live catalog at :151.
- Gridania seq-1 issuer scene. `SEQ_1_ACTOR0=4` and the final IsAcceptEvent branch (ACTOR0 accepted at SEQ_1) exist in 65621 and 66104. The issuer stands in the opening territory, so it is unreachable after the exit, but the spec's 'anything else: finish with a note' should name it so a login repair into the opening zone does not surprise.
- Station 4 item level and gil remain unchecked in the spec. That is correctly labelled, but it is the only blocker listed for 65737/65999 and needs a static check of the shop wares' item levels before those stations are called reachable.

## corrected_points
- Replace hook 2 with an in-memory change inside `intro.install(plans)`: when the switch is on, remove 'attune' from `capabilities` of the table quests in the loaded plans, next to the `scenesBlocked` pop it already does. `unsupported_capabilities` and the `SUPPORTED_CAPABILITIES` literal then stay untouched, the hook count in event_flow.py drops by one, and Codex's `arr_attune_intro_quests_stay_off_offer_list` check still passes with the switch unset.
- Make hook 7 exclusive: `if intro and s.ctx.get('mode') == 'intro': intro.on_rules(self, s, step, msg)` as the first branch of the if/elif chain at event_flow.py:833, after `s.pending_ctx = None`. `_apply_quest_msg` at :828 has already sent UpdateQuest by then, which is what the module wants.
- Add hook 8 in `on_yield` (event_flow.py:807-810), guarded the same way: a session in intro mode passes the yield to `intro.on_yield`, which logs it and, until M2 is measured, leaves the session waiting.
- Write `QuestIntroAccept` as one `store.Mutate` with its own payload kind (for example 'quest-intro-accept'): same checks as RunService.Quests.cs:63-72, then `rules.Accept`, then `p.Counters["UI8CH"] = 1`, then `QuestRules.View`. The outcome's op name must stay 'accept' and the wire op stays 'accept', so Program.cs:727 still triggers the opening exit.
- Host hook lines are QuestHost.cs:94-95 and :104 (insert the three guarded arms above :94). `resolve_target` is event_flow.py:319-329.
- Relabel in the spec: Ul'dah accept scene 50 is MEASURED-static (define `SEQ_0_ACTOR0_LQ`). Ul'dah seq-1 scenes 1-5 and every Limsa scene binding stay INFERRED. 'Ends FadeOut' becomes 'last fade is a FadeOut with no FadeIn after it'.
- 65645 record: note that its ToDo display will not follow the nibbles (GetTodoArgs returns zeros) and that the item does not reappear at seq 255 (no SEQ_FINISH branch), so observations 5 and 6 need a separate expectation for ACN.
- Live observation 3 should read: for 'hand over' and for 'cancel', record whether the answer is a return (710/486/702 family or 512 with its 32-byte block) or a yield (147 family), with id, status and raw params before the two-value tail strip.
- Off-state proof should include the yield path and the rules-answer path: with the switch unset, a yield on a quest session and a `quest-result`/`aetheryte-result` for a quest session must produce the same packets and notes as today.
- Drop the 'existing issue found' wording for 65644; keep it as a reason the module sends the accept op after the accept scene.