# limsa-65643-testplay

switch: OF_QUEST_TRIAL (Topic A; comma list of quest ids, e.g. 65643; also needs OF_OPENING=1 and OF_SCENES_NEW=1) and OF_SCENE_PROBE=1 (Topic B)

# Spec: 65643 trial entry (Topic A) + scene test-play probe (Topic B)

Read-only investigation of the working tree; nothing was built, run or edited. The advisor tool was rate-limited, so this spec had no second review.

Labels: MEASURED-static = read from a project file or local data; INFERRED = deduced or reference-tier; OPEN = needs live measurement.

## Topic A — 65643 「歡迎來到海洋之都」 (territory 181)

### A1. What is known (MEASURED-static)
- 65643 is absent from `data/original-client/quests/playable.json`. `playable-blocked-e25d.json` blocked[20] gives the reason: "steps [1] are mapped by order alone (order-dp)". The gate is `work/e25d/tools/build_playable_e25d.py:194-196`.
- The front therefore answers 利斯弗洛 with "quest 65643 has no plan" (`event_flow.py:916-920`).
- 65644 lists 65643 as `previous` and under `needsTestGrant`.
- Scene map `data/original-client/quests/scenes/65643.json`:

| Seq | Actor | Scenes | Confidence |
|---|---|---|---|
| 0 | 1001028 利斯弗洛 | 0→1→2 | structure |
| 1 | 1002732 古雷海法爾 | 5 | order-dp |
| 1 | EObj 2001679 | 10 (empty) | order-dp |
| 1 | EObj 2001680 | 11 (cutscene 202) | order-dp |
| 255 | 1002697 巴德龍 | 12 (reward) | structure |
| 255 | 1002732 古雷海法爾 | 13 | order-dp |

- Scenes 5 and 13 have identical decoded step arrays. I compared `data/story/scenes/65643.json` scenes[5].steps and scenes[13].steps directly: equal.
  - Both are: Talk GREHFARR_110 → YesNo Q1_000_1 (乘坐／不乘坐) → on No, Talk 111 + CancelEventScene → return the YesNo result.
- Scenes 3, 6, 7, 8, 9, 10 are a bare `return`. Scene 4 is HowTo only.
- Scene 11 is CloseHowTo, BeginCutScene, PlayCutScene(CUT_EVENT=202, `ffxiv/mansea/mansea00110`), EndCutScene.
- Scene 12 is QuestReward → QuestCompleted → three SystemTalk lines → HowTo.
- Client hook `IsAcceptEvent`:
  - SEQ_1: ACTOR1 is accepted only while UI8AL < 1; EOBJECT0 and EOBJECT1 are accepted.
  - SEQ_FINISH: ACTOR2 and ACTOR1 are accepted.
  - `IsAnnounce` is false for both EObjs; their listener rows have todoIndex 255.
- The two EObjs are in `data/original-client/npcs/181.json`, layer `EVT_OP_ONLY_BOX`, unnamed:
  - 2001679 at (-57.40, 18.0, 0.06)
  - 2001680 at (-35.06, 20.0, -0.01)
  - They flank the new-career start (-46.98, 20.00, -0.06) given in `work/e26/opening-live-steps.md:89`.
- Defines `POPRANGE0=4127803`, `TERRITORYTYPE0=181` and `OPENING_EVENT_HANDLER=1245185` are referenced by no scene step, so they are server-side constants.
- PopRange 4127803 is at (10.234, 40.000, 14.455), layer EVT_OP_ONLY_ENPC (`state/conversion-cache/territories/s1t1/scene/markers.json` popRanges[1]).
- 古雷海法爾 stands at (11.19, 21.00, 13.35) and 巴德龍 at (20.30, 40.20, -6.10): the lift is a 20 m vertical move inside 181.
- A reference override already exists for the Ul'dah sibling: `work/lane-scenes/build_scenes.py:146-151` sets 66130 receiver = [4,5] with confidence `reference`. 66130 is in playable.json with capability `cutscene`.

### A2. Reference clue (INFERRED; Sapphire 3.3, R10 copy read as text only)
`ManSea001.cpp` onTalk:
- Actor1 at Seq1 with UI8AL != 1 → Scene 5. On Yes: UI8AL=1, BitFlag8(1), eventFinish, warp inside 181 to (9, 40, 14).
- Actor1 at SeqFinish → Scene 13.
- Actor2 at SeqFinish → Scene 11 → on return Scene 12 → finishQuest.
- No EObj branch exists.
- Flags used: scenes 1 and 11 = FADE_OUT|CONDITION_CUTSCENE|HIDE_UI (0xC02); scenes 0, 2, 5, 12 = HIDE_HOTBAR.
- After scene 2: setOpeningSequence(2).

### A3. What exactly is unknown
1. **5 vs 13 for 古雷海法爾 — not a real blocker (INFERRED from MEASURED identity).** The two scenes are step-identical, so either number gives the same picture and the same return. Only the server reaction to Yes matters. No live observation can or needs to separate them.
2. **Who starts scene 11 — the one real conflict.**
   - Generator: EOBJECT1 at seq 1. Sapphire: 巴德龍 at seq 255, before 12.
   - INFERRED 巴德龍, because the EObjs are unnamed boxes beside the spawn with no announce and no todo, while cutscene 202 is the mansea00110 registration cutscene and scene 12 follows it numerically.
   - OPEN: one play of 11→12 on 巴德龍 at seq 255.
3. **What the two box EObjs do at seq 1.** INFERRED nothing visible (all candidate scenes empty). OPEN whether the client sends any event start for them.
4. **Lift move mechanism after Yes.** Destination is MEASURED-static (PopRange 4127803). OPEN: whether an in-place ActorSetPos is enough or the client needs a re-zone or fade.
5. **Return carrier of scene 5.** INFERRED Yes = params[0]==1 after the quest tail strip (same rule as `scene_flow.py:258-262`, E21 P4). OPEN: what No sends, since CancelEventScene may arrive as a non-zero status.
6. **Scene 1 fades.** Scene 1 does FadeIn at step 12 and ends in FadeOut at step 38; the project plays it with flags 0. OPEN: whether the screen stays black into scene 2 (Sapphire sends 0xC02).
7. **Leaving the 6 m opening circle after accept.** OutsideRange type 11, range 4101785; Sapphire sets the opening sequence to 2. OPEN: whether the client pulls the player back on the 57 m walk to the lift.

### A4. The single resolving observation
At seq 255, talk to 巴德龍 with plan 11→12. Front log must show:
- `EventPlay` scene 11, then a return with status 0;
- `EventPlay` scene 12, then a return `[1, …]`;
- exactly one `EventFinish`.

On screen: cutscene 202 is the 沉溺海豚亭 registration scene with 巴德龍, and the reward window opens on a normal (not black) screen. That settles item 2 as "compatible and coherent". It is not proof of the official dispatch, and should be recorded that way. Items 4 and 5 are read from the same session at the 古雷海法爾 step.

### A5. Proposed change — switch `OF_QUEST_TRIAL`
Value is a comma list of quest ids, e.g. `OF_QUEST_TRIAL=65643`; unset or empty = off. It also needs `OF_OPENING=1` (to be in 181) and `OF_SCENES_NEW=1`, because cutscene quests are offered only on the SceneRun path (`event_flow.py:389-391`).

No generated data file changes. playable.json and scenes/65643.json stay byte-identical; the trial lives in overlay files.

**New data (hand-written, labelled INFERRED trial)**
- `data/original-client/quests/trial/65643.json` — one quest object in playable.json schema.
  - Copy the 65643 object from `definitions-e25d.json` quests[41], with these differences:
    - seq 1: interactions = only actor 1002732, headScene 5, playPlan [5], confidence `reference`, completesStep true.
    - seq 255: interactions = actor 1002697, headScene 11, playPlan [11, then 12 `when any`], hasCutscene true, confidence `reference`.
    - `capabilities: ["cutscene"]`, `tier: "B"`, `sceneDispatch: "trial-INFERRED"`.
  - Add a `trial` block:
    - `{"switch": "OF_QUEST_TRIAL", "order": "INFERRED", "source": "Sapphire 3.3 ManSea001 onTalk (reference) + client-lua-static scene content", "unverified": ["scene 11 starter", "lift move", "scene 1 flags"]}`
    - `"afterStep": [{"seq": 1, "op": "talk", "warp": {"territory": 181, "popRange": 4127803, "position": [10.234, 40.000, 14.455], "evidence": "client-layout markers.json; mechanism OPEN"}}]`
- `data/original-client/quests/trial/scenes/65643.json` — copy of `scenes/65643.json` with:
  - both EObj interactions removed and listed under a new `unverifiedEobj` key;
  - 古雷海法爾 seq 1 → confidence `reference`, basis `["trial:INFERRED", "override:reference-sapphire"]`;
  - 巴德龍 seq 255 → scenes [11, 12] (scene records taken unchanged from the existing file), headScene 11, playPlan 11 → 12, hasCutscene true, confidence `reference`;
  - 古雷海法爾 seq 255 → scene 13 kept, non-completing;
  - `override: {"why": …, "source": …, "trial": true}`.

**New front module `work/original-client-run/quest_trial.py`**
- `ids()` parses the env; `enabled()`.
- `apply(plans, log)`:
  - for each id with a trial file, `plans.quests[qid] = deepcopy(entry)`, then `QuestPlans._scenes_from_interactions(st)` per step;
  - refuses with a log line when `plans.scenes_new` is false.
- `TrialSceneDocs(sf.SceneDocs)`: `get()` reads `trial/scenes/<id>.json` first for trial ids.
- `after_rules(front, msg)`: on an accepted `quest-result` whose questId has an `afterStep` matching the seq just completed, call `front.r_warp({x, y, z, rot, reason: 'TRIAL lift 65643 (INFERRED)'})`.
  - This is the same ActorSetPos path as `travel setpos` (`bridge_front.py:4151`, `1612-1616`).
  - Confirm while implementing which field of quest-result carries the op and seq. The module can otherwise remember the last `quest-op talk` it saw in `step.rules`.

**Hooks in existing files (all no-ops when the switch is off)**
1. `bridge_front.py` import block (~line 29-65): `try: import quest_trial as qtr / except ImportError: qtr = None`.
2. `bridge_front.py` `_events_build` (lines 767-770):
   - after `plans = …load(…)`: `if qtr is not None and qtr.enabled(): qtr.apply(plans, self.L)`;
   - after `docs = …`: `if docs is not None and qtr is not None and qtr.enabled(): docs = qtr.TrialSceneDocs(docs.root)`.
3. `bridge_front.py` `_events_rules` (line 900-902): after `self._events_apply(self.evflow.on_rules(m))`, add `if qtr is not None and qtr.enabled(): qtr.after_rules(self, m)`. That places the warp after the EventFinish release, the same order as the reference.
4. `src/Reimagined.OriginalFront/Program.cs` line 148: one line after `var questData = …`: `questData = QuestTrial.Resolve(questData, project);`.
   - New file `src/Reimagined.OriginalFront/QuestTrial.cs`:
     - Env unset → return the input path and print nothing.
     - Env set → write `<temp>/of-quest-trial/playable.json` = original with the trial quest objects appended to `quests`, copy `quest-exp.json` beside it (QuestCatalog.Load reads it from the same directory, `ClientQuests.cs:211`), print `QUEST TRIAL: 65643 added (INFERRED scene order, OF_QUEST_TRIAL)`, return the temp path.
   - This avoids any edit to ClientQuests.cs. The rules host must know the quest to accept, credit the talk and pay the reward, so this single hook is unavoidable.

No edit to ClientQuests.cs, scene_flow.py, event_flow.py or the Codex test files. Do **not** add 65643 to `build_scenes.py` OVERRIDES until live-confirmed; that would change generated data with the switch off.

**Not covered by the trial**
- The lift replay at seq 255 (scene 13). `scene_interaction` skips non-completing interactions, so 古雷海法爾 just starts and finishes. Acceptable, because the player is already upstairs.
- Per-scene flags for scene 1. If item 6 shows a black screen, the follow-up is a small `scene_flags=` argument in `event_flow._scene_begin`; measure with the Topic B probe first.

### A6. Checks to write (new files only)
- `work/original-client-run/test_quest_trial.py`:
  - env off → `QuestPlans.load` result and SceneDocs output are identical to today, and 65643 has no plan;
  - env on + scenes_new → 65643 is offered by `_available` with an empty mirror;
  - full EventFlow walk with synthetic returns: accept 0→1→2, seq 1 scene 5 return [1,0,0] → `quest-op talk`, return [0,0,0] → no op, seq 255 11 → 12 → `quest-op complete`;
  - exactly one EventFinish per EventStart;
  - `after_rules` emits one warp to the PopRange and none for other quests;
  - the trial quest has the same key set as the 66130 entry;
  - scene numbers exist in `data/story/scenes/65643.json`;
  - the PopRange position equals markers.json.
- `tests/Reimagined.QuestTrial.Checks/Program.cs` (new project, optional):
  - `QuestTrial.Resolve` returns the same path with env unset;
  - with env set, `QuestCatalog.Load` finds 65643 `Reachable` and 65644's previous satisfied;
  - the original playable.json bytes are unchanged.

## Topic B — scene test-play probe — switch `OF_SCENE_PROBE=1`

### B1. Existing mechanism (MEASURED-static)
- Chat: `bridge_front.py:692-718`. `text = ch[1].strip().lstrip('!/').lower()`, then an if/elif chain with no final else. Each test aid is env-gated (`OF_DUTY`, `OF_OWNER_TEST`, `OF_QUEST_TEST_AID`).
- Control file: `--e3-control` (`e3_exp.py:236, 341, 413`) → `BridgeFront.command()` (`bridge_front.py:916`). Unknown words fall through to the rules host (line 1002-1004).
- Scene aids already exist, control-file only, gated only by `_travel_on()` — there is no dev switch:
  - `travel evscene <handler> <scene> [flags] [target]` (1572-1583)
  - `travel evtalk <base> <handler>` (1584-1597)
  - `travel evopen` (1598-1611)
  - `travel evreturn` (1620-1635)
  - `travel evfinish` (1636-1641)
- `evscene` builds a flat `evf.Session('TESTAID', …)` and calls `evflow._start` and `_play_next`. The client's return goes through `on_scene_return` → `_on_return` else-branch → `_play_next` → EventFinish.
- Gaps for measuring:
  - not reachable from chat;
  - the target defaults to the player, with no ENpc resolution;
  - one scene only;
  - the return params are never logged (only "quest return tail … stripped", `event_flow.py:784`);
  - no yield logging;
  - no world hold for cutscenes;
  - no way to put an unlisted quest into the client journal.

### B2. New module `work/original-client-run/scene_probe.py`
`on()` = `os.environ.get('OF_SCENE_PROBE') == '1'`, read at call time. Every entry point returns immediately when off.

Commands (chat `/say scenetest …` or a control-file line `scenetest …`):
- `scenetest play <questId> <scene[,scene…]> [flags=<f[,f…]>] [target=<ENpcBase|0xGameObjectId|player>] [type=<evtype>] [hold]`
  - handler = questId (quest handlers are 0x1xxxx, `event_flow.py:915`).
  - Target resolution is the same as `evtalk` lines 1588-1595: `(1<<32) | instanceId` from `evflow.table.by_base`; default is the player.
  - Builds `evf.Session('TESTAID', h, tgt, ev_type=type)`, sets `s.scenes = [{scene, flags, params: []}…]`, calls `evflow._start` and `_play_next`, then `front._events_apply(step)` under `front.lock`.
  - `hold` calls `front._scene_hold(True, 'scenetest')` and releases it when the session closes.
  - Refuses when another event is open or when `front.evflow is None`.
  - Flags are free integers (0, 0x2, 0x401, 0xC01, 0xC02, 0x2000 …). The value sent is always logged.
- `scenetest journal <questId> <seq> [slot]`
  - Packet-only UpdateQuest 718 via `ep.update_quest(slot, ep.quest_entry(...))`, default slot 29, so the client has the quest at that seq before a play.
  - Labelled "packet only, rules unaware; relog to clear".
  - `scenetest journal clear <slot>` sends the zero entry.
  - Needed because quest scene Lua and `IsAcceptEvent` read the client's own quest state. OPEN whether a scene of a quest not in the journal returns status 0x40.
- `scenetest finish` — close every open probe event (same as `travel evfinish`).
- `scenetest status` — list open sessions.

Logging:
- `tap(front, op, payload)` decodes with `evf.ep.decode_client`.
- For kinds `return`, `return_ext`, `yield`, `string_yield`, `string_yield_ext` and the client start kinds, while a probe session is open or within 5 s after one closed, it logs one line: `SCENEPROBE <kind> op=<n> handler=<h> scene=<s> status/yield=<b6> params=<raw list before tail strip> dt=<s since EventPlay>`.
- Also logs `SCENEPROBE play …` and `SCENEPROBE finish …` with the exact flags and target.
- Appends the same as JSON lines to `<run log dir>/scene-probe.jsonl` if the front exposes its log directory; otherwise front log only.

The probe sends no rules op. A probed reward or offer scene changes nothing on the rules host: a TESTAID session kind never reaches the Quest branch of `_on_return`.

### B3. Hooks in `bridge_front.py`
Each is a guarded line; behaviour is unchanged when off.
1. Import block: `try: import scene_probe as spr / except ImportError: spr = None`.
2. Chat chain: a new last `elif` after line 717-718: `elif spr is not None and spr.on() and text.split()[:1] == ['scenetest']: spr.command(self, text, 'owner /say TEST AID')`.
   - When off, a `scenetest` chat line is dropped exactly as any unknown chat line is today (no else branch).
3. `command()`: before the final `self.L('CMD …')` at line 1002: `if spr is not None and spr.on() and cmd.split()[0] == 'scenetest': return spr.command(self, cmd, why)`.
   - When off, it falls through to the rules host as an unknown command, as today.
4. `_events_client` (line 875), first statement: `if spr is not None and spr.on(): spr.tap(self, op, p)`. Log only; never consumes the packet.

"Impossible when off" holds because the verb is recognised nowhere else, all three entry points test `spr.on()` first, and `spr.command` re-checks `on()` itself. The older `travel ev*` aids stay as they are (control file only); the spec does not widen them.

### B4. Checks — `work/original-client-run/test_scene_probe.py` (new)
- Switch off: `command()` returns without packets for chat and control; `tap` returns None and logs nothing; a fake front records zero `ipc` calls.
- Switch on:
  - `play 65643 11,12 flags=0xc02,0 target=1002697` yields EventStart(target = 1<<32|4102072, handler 65643, type 1) + EventPlay(scene 11, flags 0xC02);
  - an injected 710 return yields EventPlay 12;
  - a second return yields exactly one EventFinish;
  - zero rules messages;
  - the tap line carries the raw params including the 2-dword tail.
- `journal` builds a 24-byte 718 with the given slot, quest and seq.
- A second `play` while one is open is refused.
- `finish` closes with one EventFinish per start.

## Live observations for the owner (short list)
1. (Probe) In 181 next to 巴德龍: `scenetest journal 65643 255`, then `scenetest play 65643 11 flags=0 target=1002697 hold`; repeat with 0xc02. Does cutscene 202 play, is it the registration scene, what return status, and is the screen normal afterwards?
2. (Probe) `scenetest play 65643 5 target=1002732` twice. What do Yes and No each return (params and status)?
3. (Probe) `scenetest play 65643 1 flags=0`, then `flags=0x2` / `0xc02` on 利斯弗洛. Is the screen black after the return?
4. (Trial, `OF_QUEST_TRIAL=65643`) Accept from 利斯弗洛. Is the quest in the journal at seq 1, and does walking to the lift get pulled back by the opening circle?
5. (Trial) 古雷海法爾 → 乘坐. Does the character arrive on the upper deck near (10.2, 40.0, 14.5) standing on the floor, with no black screen, and does the todo switch to 巴德龍?
6. (Trial) 巴德龍: cutscene 202, then the reward window, the reward paid once, the quest complete. Then 巴德龍 offers 65644, and accepting moves to 128 (existing rule, never live).
7. Do the two invisible boxes near the spawn ever produce an event start in the front log (`unhandled-event`)?

## Risks
- The trial order is reference-tier. If scene 11 really belongs elsewhere, the owner sees the registration cutscene at a wrong moment. Keep it out of generated data until observed.
- An ActorSetPos lift may leave the rules position stale until the next client move, or show the player falling or clipped. The fallback is a re-zone of 181 through the travel lane (not specified here).
- Scene 1 / FadeOut black screen (open for all three cities). The probe can strand the client in a black or locked state; `scenetest finish` or a relog recovers.
- The 1800 s cutscene hard limit applies only to SceneRun sessions; probe sessions never time out by design.
- `scenetest journal` desynchronises the client journal from the rules until relog. It is a labelled test aid, never acceptance evidence.
- `Program.cs` and `bridge_front.py` are already modified in the working tree by layers 05-16. The hooks are single lines, but they must be re-anchored if Codex's later patches move those regions.
- The temp merged playable.json leaves the three self-test `QuestCatalog.Load` calls (`Program.cs:3905, 4017, 4069`) on the original file — intended.
- A probe result shows what the client does with a server-chosen scene. It cannot prove which scene the official server chose; record results as compatibility.

## files_to_touch
- D:/Download/remake/work/original-client-run/bridge_front.py (import block ~29-65: guarded imports of quest_trial and scene_probe; _events_build 767-770: qtr.apply + TrialSceneDocs; _events_rules ~900-902: qtr.after_rules; on_client_ipc chat chain after 717-718: new last elif for 'scenetest'; command() before line 1002: 'scenetest' branch; _events_client 875: spr.tap)
- D:/Download/remake/src/Reimagined.OriginalFront/Program.cs (line 148: one line, questData = QuestTrial.Resolve(questData, project))

## new_files
- D:/Download/remake/work/original-client-run/quest_trial.py
- D:/Download/remake/work/original-client-run/scene_probe.py
- D:/Download/remake/work/original-client-run/test_quest_trial.py
- D:/Download/remake/work/original-client-run/test_scene_probe.py
- D:/Download/remake/src/Reimagined.OriginalFront/QuestTrial.cs
- D:/Download/remake/data/original-client/quests/trial/65643.json
- D:/Download/remake/data/original-client/quests/trial/scenes/65643.json
- D:/Download/remake/tests/Reimagined.QuestTrial.Checks/Program.cs (optional new check project)

## live_observations
- Probe, at 巴德龍 in 181 after 'scenetest journal 65643 255': play scene 11 with flags 0 and then 0xC02 — does cutscene 202 (registration scene) play, what return status, is the screen normal afterwards?
- Probe, at 古雷海法爾: play scene 5 twice — exact return params and status for 乘坐 (Yes) and 不乘坐 (No).
- Probe, at 利斯弗洛: play scene 1 with flags 0, 0x2 and 0xC02 — is the screen black after the return (the scene ends in FadeOut)?
- Trial: accept 65643 from 利斯弗洛 — is it in the journal at seq 1, and does walking to the lift get pulled back by the opening circle (OutsideRange)?
- Trial: 古雷海法爾 → 乘坐 — does the character land on the upper deck near (10.2, 40.0, 14.5) on the floor with no black screen, and does the todo switch to 巴德龍?
- Trial: 巴德龍 at seq 255 — front log shows EventPlay 11, return status 0, EventPlay 12, return [1,...], one EventFinish; reward paid once; then 65644 is offered and accepting moves to 128.
- Do the two unnamed box EObjs (2001679, 2001680) near the spawn ever produce a client event start (an 'unhandled-event' line in the front log)?
- Does a quest scene played for a quest that is not in the client journal return status 0x40 (decides whether 'scenetest journal' is always needed)?

## open_items
- OPEN: who starts scene 11 (cutscene 202) — generator says EObj 2001680 at seq 1, Sapphire 3.3 says 巴德龍 at seq 255 before scene 12; the trial uses the latter as INFERRED.
- OPEN: lift move mechanism after Yes — destination PopRange 4127803 (10.234, 40.000, 14.455) is MEASURED-static, but whether in-place ActorSetPos is enough or a re-zone/fade is needed is unmeasured.
- OPEN: return carrier of scene 5 on No (CancelEventScene may arrive as a non-zero status); Yes = params[0]==1 is INFERRED from the E21 P4 rule.
- OPEN: scene 1 flags — it ends in FadeOut and is played with flags 0; a black screen would need a small scene_flags argument in event_flow._scene_begin (not in this spec).
- OPEN: opening sequence / OutsideRange circle (range 4101785) after accept — whether the client pulls the player back on the way to the lift.
- OPEN: 65644 accept moving 181 → 128 is an existing rule that has never run live.
- Not covered: lift replay at seq 255 (scene 13); 古雷海法爾 just starts and finishes there.
- To confirm while implementing: which field of the rules quest-result carries the op and seq, so quest_trial.after_rules can match the completed step; and whether the front exposes its run log directory for scene-probe.jsonl.
- The older 'travel evscene/evtalk/evopen/evreturn/evfinish' aids are reachable from the control file with no dev switch (bridge_front.py:1000, 1572-1641); the spec leaves them unchanged.
- Not verified: rules-side talk credit for NPC 1002732 in territory 181 (ClientQuests.cs:492-495 was read, not run), and whether the rules host tolerates the front-only warp.
- The advisor review was unavailable (rate-limited); this spec was not second-checked.

# CRITIQUE

verdict: Mostly sound, with one wrong live expectation and a few gaps to fix before implementing. I checked the cited anchors in the working tree by reading only; nothing was built, run or edited.

Confirmed (MEASURED-static):
- **Hook anchors exist as described.** `bridge_front.py` chat chain 695-718 (if/elif, no else), `_events_build` 761-774 (plans at 768, docs at 770), `_events_rules` 902-910, `command()` fall-through 1002-1004, `r_warp` 4151, `travel setpos` 1612-1616; `Program.cs:148-151` is the only use of `questData`.
- **Off = unchanged.** Every proposed hook short-circuits on `x is not None and x.enabled()`.
- **Scenes 5 and 13 are step-identical** (`data/story/scenes/65643.json`, 9 steps each, compared directly).
- **Positions match.** PopRange 4127803 is at (10.234, 40.000, 14.455) in `markers.json` `/markers/popRanges[1]`; the two EObjs and the three NPC instance ids (4102039, 4107186, 4102072) are in `npcs/181.json`.
- **The Sapphire reading matches the source text** (R10 `ManSea001.cpp`, read as text): 5 at Seq1, 13 at SeqFinish, 巴德龍 11 then 12, no EObj branch, flags 0xC02 on scenes 1 and 11.
- **The overlay approach is necessary.** Three existing checks assert 65643 is absent from generated data: `test_event_flow.py:731-746`, `tests/Reimagined.Quests.Checks/Program.cs:586-587`, `test_opening.py:165`. Editing `playable.json`, `scenes/65643.json` or `build_scenes.py` OVERRIDES would break them.
- **No collision with Codex patches.** The arr-base patches touch neither `bridge_front.py` nor `event_flow.py`; `OriginalFront/Program.cs` is touched by one already-applied patch.
- **Rules side works for the trial.** `Talk()` (`ClientQuests.cs:485-495`) then `Credit()` (358-373) with need = 1 advances to 255; the leftover `targetEobj` on seq 1 does not hold the step. `OpeningRules.ExitCity` does not fire for 65643 (receiver territory is 181).
- **Probe sessions behave as claimed.** A `TESTAID` session with a quest handler gets its tail stripped (`event_flow.py:783-785`) but falls to the `else` of `_on_return`, so it sends no rules op and chains scenes through `_play_next`.
- **The rules host does not misread `scenetest`.** With the switch off, a control-file line is forwarded as an unknown command; the host matches only the exact strings "scene on" / "scene off" (`Program.cs:845`).

The items below are what is wrong or missing.

## wrong_or_unsupported
- Live observation 6 (and the trial walk-through) expects 巴德龍 to offer 65644 and the accept to move to 128. It will not happen. 65644 carries capability `attune` (playable.json), which is not in `SUPPORTED_CAPABILITIES` (`event_flow.py:358`), so `_available` returns False. `work/e26/opening-live-steps.md:21` already records this. 65644 is also the MRD-only variant (startClassJobId 3); the ACN variant 65645 is in `playable-blocked-e25d.json`, not in playable.json. After the trial the character stays in 181.
- A4 'single resolving observation' does not resolve the conflict. The server chooses the scene, so playing 11 then 12 on 巴德龍 succeeds under either hypothesis. The only observation that discriminates is whether the client ever sends an event start on EObj 2001680 (or 2001679) at seq 1. The spec concedes 'not proof of official dispatch', but it should say plainly that the 11-starter question stays INFERRED after the trial.
- The citation `build_playable_e25d.py:194-196` for the gate is stale (it comes from the Codex doc at its base commit). In the working tree those lines are kill-binding code. The reason string is at line 275, the RANK table at 207, and the quest-battle order-dp reason at 259.
- Observation 7 names the wrong log string. `unhandled-event` is only logged for non-Talk start kinds (434/364/506 and so on, `event_flow.py:1178-1183`) or when there is no flow. A Talk 766 on a box with the quest handler goes through `on_talk` and `_route_Quest`, and logs 'quest 65643 seq 1: nothing to do with NPC None' with the trial on, or 'quest 65643 has no plan' without it. The owner should search for all three.
- The A6 check 'the trial quest has the same key set as the 66130 entry' fails as the data is specified. The `definitions-e25d.json` entry has an extra `gates` key and lacks `needsTestGrant`, `order` and `prerequisitesInList`. The data description must say to drop the first and add the other three.
- A2/A3 item 4 understates the reference for the lift. Sapphire calls `warpMgr().requestMoveTerritory(..., WARP_TYPE_NORMAL, territory 181, {9, 40, 14})`, a territory-warp request, not an in-place set-position. The proposed ActorSetPos is the project's own choice (INFERRED); the reference leans toward the re-zone fallback.
- 'Scene 5 return: Yes = params[0]==1, No is OPEN' misses the consequence. In `SceneRun.on_return` (`scene_flow.py` ~258-265) an EMPTY return from a `talk` scene advances the step. Scene 5's decoded returns include a bare `[]` path. If 不乘坐 comes back as status 0 with no params, the trial would credit the talk and warp on No. Probe observation 2 must be done before the trial's seq 1 is trusted; if No returns empty, a guard is needed.
- The probe's `hold` option has no working release point. `tap` runs before the flow processes the return, and `_events_apply` only releases holds it set itself for SceneRun sessions (`bridge_front.py:836-850`, `quest_scene_hold`). A `_scene_hold(True, 'scenetest')` would leave the rules world paused until disconnect or zone change (lines 625, 4258).
- B2 says target resolution is 'the same as evtalk' and the probe is usable from chat. Observation 1 needs the character next to 巴德龍 on the upper deck, but the only move aid (`travel setpos`) is control-file only and the lift is not yet playable. The spec gives no way to get there from chat.
- 'Impossible to trigger when off' is true only for the new `scenetest` verb. The same capability (`travel evscene` / `evopen` / `evreturn`) remains reachable from the control file with no dev switch under default-on `OF_TRAVEL` (`bridge_front.py:1000`, 1533). The spec discloses this in its open items but claims the property without the caveat.

## missing
- Save-state residue. The trial writes 65643 into the career's active/completed quest log. Running later with the switch off leaves an active quest the catalog does not know. The code paths I read tolerate this (`Catalog.Find` null is skipped at `ClientQuests.cs:519`; the front says 'no plan'), but the spec should require a throwaway character and say so in the owner steps.
- Both processes must see `OF_QUEST_TRIAL`, and the rules DLL must be rebuilt (`Play-Original.ps1` builds only when the DLL is missing, per `opening-live-steps.md` section 2). If only the front has it, the accept is refused with `unknown-quest`. That is a safe failure, but it should be a listed log line to check.
- Location of the merged playable copy. The spec writes it to a system temp folder. It should go under the host's state dir (`a.StateDir`) so nothing is written outside the project's own state, and it must be rewritten on every start so it cannot go stale against playable.json.
- `after_rules` matching rule. The `quest-result` message carries `op`, `questId`, `accepted` and a post-advance `entry` (`QuestHost.cs:166`). Match on accepted `op == 'talk'` and `questId` in the trial set (optionally `entry.seq == 255`), not on 'the seq just completed'.
- `scene_probe.tap` must wrap `decode_client` in try/except. It runs as the first statement of `_events_client` for every client packet; an exception there would break the two live-verified flows whenever the switch is on.
- `scenetest journal` and the real trial can leave the same quest in two client slots (29 and the rules' slot). `update_quest` notes the client ignores a different id on an occupied slot. Require `journal clear` (or a relog) before a real accept, and refuse `journal` when the mirror already has that quest active.
- No check asserts that the existing suite is untouched with the env set. The new tests should set and unset `OF_QUEST_TRIAL` / `OF_SCENE_PROBE` inside themselves, as `test_opening.py:18` does, and confirm `QuestPlans.load` alone never reads the trial folder (the hook is in `bridge_front._events_build`, not in the loader).
- The seq-255 lift (scene 13) is left as 'starts and finishes'. Sapphire warps there too. If the owner drops off the upper deck after the lift, there is no way back up in the trial. Either add the same warp for scene 13 or list it as a known dead end.

## corrected_points
- Unknowns restated. (a) 5 vs 13 for 古雷海法爾 is indistinguishable and harmless (MEASURED-static identity). (b) The starter of scene 11 remains INFERRED even after a successful 11 then 12 play; only a client event start on 2001680 at seq 1 could contradict it. (c) The lift mechanism is OPEN; the reference is a territory-warp request to 181, and ActorSetPos is the project's first attempt. (d) Whether No returns `[0]`, empty, or a non-zero status is OPEN and decides whether the trial's seq 1 is safe.
- Order of live work: probe first, trial second. Probe observation 2 (Yes/No return of scene 5) gates the trial. If No returns status 0 with empty params, do not run the trial seq 1 until a guard exists. The smallest guard is a one-line hunk in `scene_flow.py` (unavoidable Codex-file edit) or a trial-side wrapper around the SceneRun return.
- Replace observation 6 with: 巴德龍 plays 202, then the reward window; reward paid once; quest complete (QuestCompleteFlag 419). Afterwards 巴德龍 does NOT offer 冒險者入門 (65644 needs `attune`; 65645 is not listed) and the character stays in 181. Expected front log on a second click: 'quest 65644 not available (level/prerequisites)'.
- Replace observation 7's search terms with three strings: 'nothing to do with NPC None' (trial on), 'has no plan' (trial off), and 'unhandled-event ... kind WithinRange?/OutsideRange?' for range packets.
- Probe `hold`: either drop it from the first version, or add a second guarded line at the end of `_events_client` (after `_events_apply`), e.g. `spr.after(self)`, that releases the hold when no probe session is left in `evflow.open`. Also release it in `scenetest finish`.
- Add `scenetest goto <x> <y> <z>` to the probe (a thin call to `front.r_warp`, the same as `travel setpos`), or state that the owner must use the control-file line `travel setpos 10.2 40.0 14.5` before observation 1.
- Trial quest object: start from `definitions-e25d.json` quests[41] (index verified), remove `gates`, add `needsTestGrant: []`, `order`, `prerequisitesInList`. Keep `targetEobj` on seq 1; it is harmless to the rules, since `Credit` with need 1 advances.
- Gate citation: `work/e25d/tools/build_playable_e25d.py:275` (reason string) and 207 (RANK). `markers.json` path is `/markers/popRanges[1]`.
- State the 'impossible when off' property precisely: the `scenetest` verb is unreachable from chat and control file when `OF_SCENE_PROBE` is not 1. The older `travel ev*` aids are a separate, pre-existing control-file path and are unchanged.
- Files touched stay as proposed: `bridge_front.py` (guarded lines only) and `OriginalFront/Program.cs:148` (one line). No edit to `ClientQuests.cs`, `scene_flow.py`, `event_flow.py` or the Codex test files is needed, unless the No-returns-empty case is observed.