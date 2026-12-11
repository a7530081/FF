# trial-caps

switch: OF_QUEST_TRIAL_CAPS

# Spec: default-off trial capability override (OF_QUEST_TRIAL_CAPS)

Labels: MEASURED-static = read from the working tree or local data; INFERRED = my reasoning or model; OPEN = needs a live session. Nothing was built, run or edited.

## 1. Goal
Let one owner session trial several closed quest capabilities with `OF_QUEST_TRIAL_CAPS=attune[,name...]`, instead of one source edit and one session per gate. With the variable unset, both ends behave byte-identically to today.

## 2. Evidence

### 2.1 The two lists (still 4 names after layers 05-16)
- MEASURED-static: `work/original-client-run/event_flow.py:358` has `SUPPORTED_CAPABILITIES = {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene'}`.
- MEASURED-static: `src/Reimagined.Runs/ClientQuests.cs:101` has `FrontServedCapabilities` with the same 4 names, as an `IReadOnlySet` backed by a `HashSet`.
- MEASURED-static: `event_flow.py` is not modified in the working tree (`git status`); `ClientQuests.cs` is.
- MEASURED-static: the self-check named in the task (3808-3817) is now at `src/Reimagined.OriginalFront/Program.cs:3897-3908`.

### 2.2 Every place capabilities are consulted
Front (Python):
- `event_flow.py:361-362` `unsupported_capabilities(q)` reads the module global at call time.
- `event_flow.py:386` in `_available()` is the offer gate.
- `event_flow.py:382` is the separate hand-over gate (`OF_QUEST_ALLOW_HANDOVER`).
- `event_flow.py:389` is the separate cutscene gate (needs SceneRun docs).
- `event_flow.py:352` in `scene_interaction()` rejects any interaction with `startsQuestBattle`, whatever the capability set says.
- `_available` callers are `event_flow.py:314` (marker logic) and `:928` (offer); `bridge_front.py` and `zone_c.py` have no direct capability reads (grep).

Rules host (.NET):
- `ClientQuests.cs:112` `QuestCatalog.Reachable` requires every capability to be in `FrontServedCapabilities`, plus a reachable chain.
- `RunService.cs:930` `QuestPlayable`, `:927` `InterimSatisfied` and `:933-935` `QuestLockInterimList` build the interim skill lock on `Reachable`; the list is printed at `Program.cs:155-161`.
- `QuestHost.cs:26` `EventEnemiesEnabled` is used at `:29` (spawn sync), `:93` (the `abandon` op exists only when on), `:201` (event-kill identity) and `:214` (refresh after a kill).
- Accept does not consult capabilities: `ClientQuests.cs:299-313` `AcceptBlock` checks completed, active, level, prerequisite, class and log space only. `ClientQuests.cs:202` only loads the field.

Static tools that regex-parse the two literals:
- `tools/claude/check_capabilities.py:20-21`
- `work/e25c/tools/build_playable_e25c.py:75`
- `work/e25d/tools/build_playable_e25d.py:85`
- `work/e25c/tools/quest_coverage_e25c.py:25`

Tests and self-check that assert the closed state:
- `tests/Reimagined.Quests.Checks/Program.cs:581, 811, 838, 954, 959, 1096`; `:1038-1065` temporarily mutate the set through a `HashSet` cast.
- `work/original-client-run/test_event_flow.py:664-666, 702, 726, 1217`.
- `work/original-client-run/test_opening.py:187-189`.
- Host self-test `Program.cs:3903` and `:3907`.

### 2.3 How env reaches both processes
- MEASURED-static: `Play-Original.ps1:38` and `:44` start the rules host and the front with `Start-Process` and no environment argument, so both inherit the launching shell.
- MEASURED-static: `work/e26/opening-live-steps.md:35-41` documents exactly this for `OF_OPENING` and `OF_SCENES_NEW`.
- MEASURED-static: `OF_QUEST_ALLOW_HANDOVER` is already read independently on both ends (`QuestHost.cs:102`, `event_flow.py:382`).
- So nothing is passed over the bridge: each end reads the same variable.
- MEASURED-static: `Play-Original.ps1:27` builds the host only when the dll is missing, so a stale host build silently ignores a new switch.
- MEASURED-static: `work/e16/live-batch.ps1` (the "E21" lines) saves and clears every `OF_*` variable per run, so the new name needs no edit there.

### 2.4 Capability strings in the data
`playable.json` (187 quests, 102 with none):

| Capability | Count | State |
|---|---|---|
| cutscene | 29 | served |
| scene-zone-move | 25 | served |
| hand-over | 15 | served |
| guild-join | 9 | served |
| quest-battle | 8 | closed |
| attune | 7 | closed |
| eobj-interact | 6 | closed |
| emote | 1 | closed |

Unserved combinations in `playable.json`: none 171; attune 7; eobj-interact + quest-battle 6; quest-battle 2; emote 1.

`definitions-e25d.json` (518 quests, 123 with none):

| Capability | Count | State |
|---|---|---|
| eobj-interact | 143 | closed |
| event-enemies | 127 | closed |
| quest-battle | 99 | closed |
| hand-over | 72 | served |
| scene-zone-move | 69 | served |
| cutscene | 68 | served |
| instance-duty | 62 | closed |
| emote | 10 | closed |
| guild-join | 9 | served |
| attune | 7 | closed |
| use-action | 2 | closed |
| event-npc | 2 | closed |

- 12 distinct strings in total, 8 of them closed.
- `scene-order` is not a capability string in either file; it is a layer name.
- `event-enemies`, `instance-duty`, `use-action` and `event-npc` appear in 0 listed quests, and both ends load only `playable.json` (`Program.cs:148`, `bridge_front.py:768`). Trialling them cannot offer anything until a trial list exists.

### 2.5 What a trial would open today
INFERRED, from a Python mirror of `Reachable` over `playable.json`; not the C# run.
- Base reachable: 37.
- `+attune`: 46. The 9 new ones are 65564, 65621, 65659, 65660, 65737, 66104, 66105, 66106, 66131.
- `+quest-battle`, `+eobj-interact`, `+emote`, alone or combined: +0. Their prerequisites are unreachable (66079 needs 65999, 66347 needs 66346, and so on).
- The 57 gate quests in `evidence/jobs/quest-lock-interim.json` include 3 listed in `playable.json` (66608, 66620, 66633). None becomes reachable under any trial combination, so the interim lock list would not change today.
- The front offer gate uses `mirror.completed`, not `Reachable` (`event_flow.py:391-395`), so a deep quest can still be offered once its prerequisites are completed, for example with the `OF_QUEST_TEST_AID` grant.

### 2.6 Wiring behind each closed capability
| Capability | Front | Host | Verdict |
|---|---|---|---|
| attune | sends `aetheryte-op attune` (`event_flow.py:1108-1109`) | `attune-aetheryte` step ends on a talk, needs `log.Attuned` non-empty (`ClientQuests.cs:489-492`) | plausibly complete; INFERRED |
| quest-battle | SceneRun emits `battle-enter` (`scene_flow.py:235`); `event_flow.py:352` rejects the prompt; no `enter-quest-battle` handling in `bridge_front.py` (grep) | handles `battle-result` only (`QuestHost.cs:98`); no `battle-enter` handler (grep) | hollow |
| eobj-interact | never sends `interact` (grep) | op exists (`QuestHost.cs:96`) | stalls after accept |
| emote | never sends `emote` (grep) | op exists (`QuestHost.cs:97`) | stalls after accept |
| instance-duty | never sends `duty-cleared` (grep) | op exists (`QuestHost.cs:99`) | no listed quests |
| event-enemies | none found | 4 paths in `QuestHost.cs` | no listed quests; also changes host behaviour for every quest |
| use-action, event-npc | none | none | data only |

For attune the step data is present: 66104 seq 1 is `attune-aetheryte` with NPCs 1002277 and 1003908; 65621 seq 1 has 1000251 and 1000768.

## 3. Design
D1. Leave both literals untouched. The verified lists stay the single source of truth, `check_capabilities.py` keeps its meaning, and the generators (which regex the C# literal) cannot be changed by an environment variable.

D2. Use a two-tier allowlist, identical in both new files.
- `KNOWN_CLOSED` = attune, quest-battle, eobj-interact, emote, event-enemies, instance-duty, use-action, event-npc.
- `TRIALABLE` = attune only, for now. Each later wiring layer adds its name to `TRIALABLE` in the two new files, never in Codex-touched files.
- Parsing: split on comma, trim, lower-case, de-duplicate, sort.
- Names already served are ignored as redundant; known but not trialable as `not-wired`; anything else as `unknown`.
- Both ends print one canonical line: `QUEST TRIAL caps (OF_QUEST_TRIAL_CAPS): active=[a,b] ignored=[x:not-wired,y:unknown]`.
- Unset or empty prints nothing and changes nothing.

D3. Front applies at runtime, not at import.
- A new module rebinds `event_flow.SUPPORTED_CAPABILITIES` to `base | active`, only when `active` is non-empty.
- The base is captured once, so the call is idempotent.
- `unsupported_capabilities` reads the global at call time, so `_available` and the marker logic follow with no `event_flow.py` edit.
- Import-time application is rejected: it would flip `test_event_flow.py:726` and `test_opening.py:189` whenever the variable is set in the shell.
- The hand-over (`:382`) and cutscene (`:389`) gates stay independent; trial names never lift them.

D4. Host keeps the trial set separate and does not feed it into `Reachable`. The interim skill lock is unchanged whether the switch is on or off.
- A capability on trial is by definition not verified, so it must not lock a skill behind a quest that may stall.
- A gate quest actually completed during a trial still unlocks its skill through `AbilityQuestDone` (`RunService.cs:917`).
- The self-check at `Program.cs:3903/3907` and the `Quests.Checks` assertions on the static set stay true with the variable set, with no skip logic.
- For attune the host needs no behaviour change, because accept ignores capabilities. Its only job is to log the canonical line for cross-checking.
- Rejected alternative: add the trial names to the static set through the `HashSet` cast. This makes `Reachable` follow the trial, but the self-test creates `Bridge` instances in-process (`Program.cs:3447`, `:3770`), so it would break `:3903` unless guarded by the `of-selftest-` state-dir test (precedent `:257`, `:518`). The lock list would also become session-dependent. Use it only if the owner wants trial quests to lock skills.

D5. Defer the event-enemies host hook until that name becomes trialable. Then change `QuestHost.cs:26` to also accept `QuestTrialCapabilities.Active.Contains(EventEnemyCapability)`. `QuestHost.cs` is not on the avoid list. It also needs a trial quest list, which is a separate piece of work.

D6. Run trial sessions on a `-State` copy (`Play-Original.ps1:17-18` supports `-State`). The `abandon` op exists only when event-enemies is enabled (`QuestHost.cs:93`), so a stalled trial quest cannot be dropped from the log.

## 4. Exact changes

New files:
- N1 `work/original-client-run/quest_trial_caps.py`
  - Constants `ENV`, `KNOWN_CLOSED`, `TRIALABLE`.
  - `parse(text, served) -> (active, ignored)`; `line(active, ignored)`.
  - `apply(evf, log=None, env=os.environ)`: returns an empty set and touches nothing when unset; otherwise rebinds `evf.SUPPORTED_CAPABILITIES` and logs the line.
  - `restore(evf)` for tests.
- N2 `src/Reimagined.Runs/QuestTrialCapabilities.cs`
  - Static class with the same constants and `Parse`.
  - `Active`, empty by default and set only by an explicit `Apply(string? envValue)`; never read from the environment in a static initializer.
  - `Line()` returns the canonical text, or null when off.
- N3 `work/original-client-run/test_quest_trial_caps.py` (checks in section 5).
- N4 `tools/claude/check_trial_caps.py`
  - Static: regex both new files and require `KNOWN_CLOSED` and `TRIALABLE` identical on both ends.
  - Require `TRIALABLE` within `KNOWN_CLOSED`, and `KNOWN_CLOSED` disjoint from both verified literals (reuse the regexes of `check_capabilities.py`).
  - Require every `KNOWN_CLOSED` name to occur in `definitions-e25d.json`.
  - Optional `--logs <rules.log> <front.log>`: the `QUEST TRIAL caps` lines must be equal, or absent in both. This catches a stale host build.
- N5 (optional) `work/e26/Play-TrialCaps.cmd`, modelled on `work/e19/Play-OwnerTest.cmd`: sets the variables and calls `Play-Original.ps1 -State <copy>`.

Hooks in existing files (minimal):
- H1 `work/original-client-run/bridge_front.py`
  - Guarded optional import next to the other lane imports (about lines 29-62), as a try/except import that falls back to None.
  - In `_events_build` (def at `:761`), one line before `plans = evf.QuestPlans.load(...)` (`:768`) that calls `qtc.apply(evf, self.L)` when the module is present. No output and no state change when off.
- H2 `src/Reimagined.OriginalFront/Program.cs`, `Bridge.Load`, right after the quest attach block (`:154`).
  - Skip when the state dir name starts with `of-selftest-`.
  - Otherwise call `Apply` with the environment value and print `Line()` if it is not null.
  - This file has uncommitted Codex changes but is not on the avoid list; the hunk is two lines.
- H3 (deferred, see D5) `src/Reimagined.OriginalFront/QuestHost.cs:26`.

Not touched: `event_flow.py`, `scene_flow.py`, `ClientQuests.cs`, `tests/Reimagined.Quests.Checks/Program.cs`, `test_event_flow.py`, `test_scene_flow.py`, `check_capabilities.py`, the generators, `Play-Original.ps1`.

## 5. New checks
Python, N3 (each test restores module state and never leaves the variable set):
1. Unset or empty: `apply` returns an empty set, `evf.SUPPORTED_CAPABILITIES` is the same object with the same 4 names, and nothing is logged.
2. `parse(' Attune, attune ,foo,emote,cutscene')` gives active `[attune]`, ignored `[cutscene:redundant, emote:not-wired, foo:unknown]`, and the exact canonical line.
3. On with `attune`, real `playable.json`, a mirror with 66130 completed and scene docs attached: `_available` is true for 66104, 66105 and 66106; without the trial it is false.
4. On with `attune`: 66079 (needs quest-battle and eobj-interact) stays unavailable.
5. On with `attune,hand-over`: a hand-over quest is still refused without `OF_QUEST_ALLOW_HANDOVER=1`.
6. `apply` twice equals `apply` once; `restore` returns the original set.
7. A subprocess with the variable set that only imports `event_flow` shows the 4-name set (no import-time effect).

C# (the avoid list rules out `Quests.Checks`): one self-test block next to `Program.cs:3909`.
- `Parse` cases identical to check 2.
- `Active` is empty before any `Apply`.
- After `Apply("attune")`, `FrontServedCapabilities` still has 4 names and the synthetic catalog still gives `!Reachable(2)`.
- Reset in a `finally`, following the save/restore pattern at `:3765`.

Static: N4, and the existing `check_capabilities.py`, must both return OK with the variable set or unset.

## 6. Risks
- A trial quest accepted and then stalled stays in the save: use a `-State` copy (D6).
- Stale host dll: the front trials while the host is silent. Harmless for attune because accept ignores capabilities; the `--logs` check reports it.
- The allowlist admits only attune. A `quest-battle` trial is refused as `not-wired`, which is correct today (section 2.6); the orchestrator should not expect this switch alone to open quest-battle, eobj-interact, emote, event-enemies or instance-duty.
- Rebinding a module global is process-wide. That is fine for the single live front; the tests in section 5 guard isolation.
- If a later layer adds a name to the verified literals, it becomes `redundant` in the trial parser; N4 fails until it is removed from `KNOWN_CLOSED`, which is the intended reminder.
- The +9 reachability and unchanged lock-list figures are INFERRED from a Python model; D4 makes the lock independent of them.

## files_to_touch
- D:/Download/remake/work/original-client-run/bridge_front.py (guarded import near lines 29-62; one line in _events_build before line 768)
- D:/Download/remake/src/Reimagined.OriginalFront/Program.cs (Bridge.Load after line 154: two-line Apply and log hook, skipped for of-selftest- state dirs; one new self-test block next to line 3909)
- D:/Download/remake/src/Reimagined.OriginalFront/QuestHost.cs (deferred: line 26 EventEnemiesEnabled, only when event-enemies becomes trialable)

## new_files
- D:/Download/remake/work/original-client-run/quest_trial_caps.py
- D:/Download/remake/src/Reimagined.Runs/QuestTrialCapabilities.cs
- D:/Download/remake/work/original-client-run/test_quest_trial_caps.py
- D:/Download/remake/tools/claude/check_trial_caps.py
- D:/Download/remake/work/e26/Play-TrialCaps.cmd (optional owner wrapper: sets the variables and calls Play-Original.ps1 -State <copy>)

## live_observations
- Session setup: same PowerShell window, a -State copy, OF_SCENES_NEW=1 (plus OF_OPENING=1 for the opening route) and OF_QUEST_TRIAL_CAPS=attune. Confirm play-<stamp>-rules.log and the front log both show the identical 'QUEST TRIAL caps ... active=[attune]' line; if the rules log has none, the host dll is stale and needs a rebuild.
- After the first quest (66130 or 65575) is done, is the second quest (66104/66105/66106 or 65621/65659/65660) offered, with its marker, at the opening NPC? Without the switch it must not be.
- After accepting: does the journal show the attune objective, and does touching the city aetheryte play the attune scene and advance or tick the objective in the client?
- Talking to the two step NPCs (66104: 1002277 and 1003908): does each talk update its own objective line, and what happens if the owner talks before attuning (the host answers attune-first)?
- Report at the receiver (66104: 1001353): reward window, completion, and the follow-up quests offered (66131 / 65564 / 65737 chain).
- With E26-opening: does accepting the second quest still move the character from the opening territory to the city as designed?
- Control run with the variable unset on the same save copy: offers and logs identical to the previously verified flows.

## open_items
- OPEN (owner or orchestrator decision): the spec keeps trial names out of QuestCatalog.Reachable, so the interim skill lock never changes. If trial quests should lock skills, the alternative (HashSet-cast mutation in Bridge.Load, skipped for of-selftest- state dirs, plus a startup line diffing the lock list) is described in D4.
- OPEN: the attune flow end to end in the client (objective credit, per-NPC updates, report). Layer 05's own notes still list per-target update and report as unverified (work/codex/arr-base/README.md, row 05).
- INFERRED, not run: '+9 reachable with attune' and 'no gate quest becomes reachable under any trial combination' come from a Python mirror of Reachable over playable.json, not from the C# code.
- quest-battle cannot be trialled by a gate switch alone. MEASURED-static: event_flow.py:352 rejects startsQuestBattle interactions; the host has no handler for the 'battle-enter' op that scene_flow.py:235 emits; bridge_front.py has no enter-quest-battle travel handling. It needs its own wiring layer before it joins TRIALABLE.
- eobj-interact and emote have host ops (QuestHost.cs:96-97) but no front sender (grep), so a trial would accept and then stall. Kept out of TRIALABLE.
- event-enemies, instance-duty, use-action and event-npc occur in 0 quests of playable.json, the only list both ends load. Trialling them also needs a trial quest list (the generators hard-read the C# literal at build_playable_e25d.py:85); that is a separate design.
- The task cites the self-check at Program.cs:3808-3817; in the working tree it is at 3897-3908.
- 'scene-order' is not a capability string in playable.json or definitions-e25d.json; it is a Codex layer name. No gate with that name exists to open.
- Play-Original.ps1:27 rebuilds the host only when the dll is missing, so the host must be rebuilt through the owner's usual approved step after H2 lands, or the host side of the switch is silently absent. I did not build anything.
- A C# check in tests/Reimagined.Quests.Checks would need a hunk in an avoid-listed file, so the spec puts the C# checks in the host self-test (Program.cs) instead.

# CRITIQUE

verdict: Mechanism sound, payload hollow: do not implement as written. The switch design (each end reads the same inherited env var, literals untouched, runtime rebinding of event_flow.SUPPORTED_CAPABILITIES, trial set kept out of QuestCatalog.Reachable) holds up and is byte-identical when off. But the only capability the spec declares trialable, attune, cannot be trialled by a gate switch: I ran the real event_flow module in memory against the working-tree data and the spec's own check 3 fails. With OF_SCENES_NEW=1 the 7 attune quests stay unavailable; without it they are offered and then stall at seq 1 with no abandon op. TRIALABLE is therefore empty today, and live observations 2-6 cannot occur. A second real defect: the of-selftest- guard in H2 does not match the nested self-test bridges. Counts, line numbers, env inheritance and the 37/46 reachability figures all re-derive correctly. Nothing was built, edited or started; checks were read-only (file reads, git diff/status, short in-memory Python with -I -B).

## wrong_or_unsupported
- WRONG (MEASURED-static, real module run in memory): spec section 2.6 'attune: plausibly complete' and check 3 ('_available is true for 66104/66105/66106 with 66130 completed and scene docs attached'). With QuestPlans.load(playable.json, scenes_new=True), plans.scene_docs set, mirror.completed={66130,65575,65643} and SUPPORTED_CAPABILITIES | {'attune'}, _available is False for all 7 attune quests (65621, 65644, 65659, 65660, 66104, 66105, 66106). Cause: QuestPlans._scenes_from_interactions (work/original-client-run/event_flow.py:199-209) marks seq 1 (type attune-aetheryte) scenesBlocked because neither target NPC has an interaction with completesStep (both are confidence 'order-dp', completesStep False); scene_interaction (event_flow.py:347-348) rejects seq != 0 without completesStep; the gate at event_flow.py:380 then returns False before the capability gate at :386 is reached.
- WRONG consequence: the recommended live setup (OF_SCENES_NEW=1 + OF_OPENING=1 + OF_QUEST_TRIAL_CAPS=attune) is a no-op for offers. OF_SCENES_NEW=1 is mandatory for the prerequisite quests 66130/65575 (cutscene gate event_flow.py:389), so live observations 2-6 in the spec cannot happen.
- MISSED HAZARD (MEASURED-static): in default scene mode (OF_SCENES_NEW unset) the same trial makes all 7 attune quests available (seq 1 has no scenesBlocked there, scenes list empty). On a save where 66130/65575 are already completed, the quest is offered and accepted (seq 0 has 1 scene), then at seq 1 event_flow.py:953 only routes step types 'talk'/'report' and answers 'nothing to do with NPC'. The quest stalls in the log, and 'abandon' exists only when event-enemies is served (src/Reimagined.OriginalFront/QuestHost.cs:93). With OF_OPENING=1 the accept also moves the character to the city (Program.cs:727). The spec's apply() has no guard for this.
- WRONG guard in H2 and in the D4 alternative: 'skip when the state dir name starts with of-selftest-'. Path.GetFileName(StateDir) matches only the bridge at Program.cs:3523. The nested self-test bridges use Path.Combine(dutyDir,'off'/'on'/'world') (:3770, :3778, :3812), 'e19world' (:3916) and 'opening*' (:3961 onward), and each calls Load() (:3772, :3779, :3813, :3917, :3963, :3976, :4055...). With the variable set in the shell, Apply would run at :3772/:3779/:3813 before the proposed self-test block near :3909, so the proposed assertion 'Active is empty before any Apply' fails.
- MISCITED: spec D3 names test_event_flow.py:726 as an assertion import-time application would flip for attune. Line 726 asserts 'event-enemies' not in SUPPORTED_CAPABILITIES; the attune assertion is :702. test_opening.py:189 is correct.
- UNSUPPORTED claim 'QuestHost.cs is not on the avoid list' as a reason H3 is safe: Codex layer patches 05, 06, 08, 09, 10 and 11 under work/codex/arr-base reference QuestHost.cs, so later layers may touch it again. INFERRED risk, not a measured collision.
- OVERSTATED: live observation 'each talk updates its own objective line'. Host Talk for an attune-aetheryte step credits with need 1 (src/Reimagined.Runs/ClientQuests.cs:487-495), so the first target NPC talk advances the sequence (INFERRED from the Credit call; client behaviour OPEN). The attune precondition is only log.Attuned.Count > 0 (:491), i.e. any aetheryte on that save, not the quest's city aetheryte.

## missing
- Front wiring for attune-aetheryte steps is the real prerequisite and is absent from the spec: (a) the scenesBlocked gate for such steps (event_flow.py:199-209 and :380), (b) routing at event_flow.py:948-957 so a target-NPC talk plays that NPC's interaction scene and sends quest-op talk. event_flow.py is not on the avoid list; scene_flow.py is. Until this exists, no capability is trialable by the switch alone.
- A mode guard in quest_trial_caps.apply(): refuse or flag a trial name whose step type the current scene mode cannot route, at minimum print which scene mode is active next to the canonical line, so a default-mode accept-then-stall is not silent.
- Consumers not listed in spec section 2.2: work/e25b/tools/quest_coverage_arr.py:21 (regex-parses the Python literal); tools/claude/tests/test_capabilities.py (fixtures for check_capabilities.py); stale hard-coded 3-name copies at work/e24/quest-tools/build_playable_general.py:59 and work/e24/quest-tools/merge_install.py:28; tests/Reimagined.Quests.Checks/Program.cs:579, :587, :963 (Reachable assertions).
- _available at event_flow.py:314 also decides quest-gated NPC spawns (NpcTable.visible), not only markers: a trial changes which quest-gated NPCs spawn when OF_NPC_SPAWN=1.
- apply(evf, self.L) in _events_build would print the canonical line on every flow build (every zone-in), not once per session; the --logs comparison in check_trial_caps.py must tolerate repeats or apply must log once.
- A working self-test isolation pattern: the opening switch precedent (instance field read once at Program.cs:100, env save/restore at :3939) rather than a state-dir name test; or match 'of-selftest-' against the full StateDir path.
- Honest statement of yield: today the switch unlocks nothing playable. +attune adds 9 reachable quests on paper only; quest-battle, eobj-interact and emote add 0; event-enemies, instance-duty, use-action and event-npc occur in 0 quests of playable.json.

## corrected_points
- CONFIRMED (MEASURED-static): both literals hold 4 names (work/original-client-run/event_flow.py:358; src/Reimagined.Runs/ClientQuests.cs:101). event_flow.py is unmodified in the working tree; layer 05's patch touches only tests/Reimagined.Quests.Checks/Program.cs and test_event_flow.py.
- CONFIRMED counts, playable.json (187 quests, 102 with no capability): cutscene 29, scene-zone-move 25, hand-over 15, guild-join 9, quest-battle 8, attune 7, eobj-interact 6, emote 1. Unserved combinations: none 171, attune 7, eobj-interact+quest-battle 6, quest-battle 2, emote 1.
- CONFIRMED counts, definitions-e25d.json (518 quests, 123 with no capability): eobj-interact 143, event-enemies 127, quest-battle 99, hand-over 72, scene-zone-move 69, cutscene 68, instance-duty 62, emote 10, guild-join 9, attune 7, use-action 2, event-npc 2. 12 distinct strings, 8 closed; 'scene-order' is not a capability string in either file.
- CONFIRMED consumers: front event_flow.py:361-362, :386, :382, :389, :352, callers :314 and :928; host ClientQuests.cs:112 (Reachable), RunService.cs:927/930/933-935, Program.cs:155-161, QuestHost.cs:26/29/93/201/214; AcceptBlock (ClientQuests.cs:299-313) does not consult capabilities. No other 'Capabilities' reads in src.
- CONFIRMED env path: Play-Original.ps1:38 and :44 use Start-Process without an environment argument, so both processes inherit the launching shell; the host is built only when the dll is missing (:27-31); work/e16/live-batch.ps1:559-560, :575, :611-612 save and clear every OF_* variable; work/e26/opening-live-steps.md:33-41 documents the same-window rule.
- CONFIRMED self-check location: Program.cs:3897-3908 (Reachable synthetic catalog :3903, live 66633 :3907). Bridge.Load is a real method (:112); the quest attach block ends at :154. Codex's uncommitted Program.cs change is only around :2532-2536, so H2 and the self-test block do not overlap it.
- CONFIRMED reachability figures with an independent Python mirror of Reachable (still INFERRED relative to the C# run): base 37, +attune 46 (adds 65564, 65621, 65659, 65660, 65737, 66104, 66105, 66106, 66131); quest-battle, eobj-interact, emote alone or together add 0. evidence/jobs/quest-lock-interim.json has 57 gate quests, 3 listed in playable.json (66608, 66620, 66633), none reachable even with all 12 capabilities, so the interim lock list would not change today.
- CONFIRMED off-path byte-identity of the proposed hooks: unsupported_capabilities reads the module global at call time and no other module imports the name, so a runtime rebind in a new module needs no event_flow.py edit; a guarded import plus an apply() that returns early when the variable is unset changes no output.
- CORRECTED design point: set TRIALABLE to empty for now (attune moves to KNOWN_CLOSED / not-wired). Add attune only together with the front attune-aetheryte routing layer, and gate it on OF_SCENES_NEW=1 because the prerequisites 66130/65575 only complete on the SceneRun path.
- CORRECTED H2 guard: use a guard that covers nested self-test state dirs (full-path contains 'of-selftest-', or an instance field read once like openingOn at Program.cs:100 with env save/restore in the self-test like :3939).
- CORRECTED live list (OPEN, only after attune wiring exists): whether the attune-aetheryte step is credited after touching the city aetheryte; whether the first target-NPC talk advances the sequence or each NPC updates its own line; report and reward at the receiver; and that with the switch unset the two verified flows log identically.