# c5-sys-treasure-hunt: hooks for the integrator

Apply first (from the repo root): `git apply work/e27/lanes/c5-sys-treasure-hunt/c5-sys-treasure-hunt.patch` (6 new files, nothing existing edited).
Everything below is inert unless the host and the front both run with `OF_TREASURE_HUNT=1` (default unset = off). With the switch off the
Bridge has no `TreasureHuntHost`, the `th-op` message has no case and the front never sends it, so the wire output is unchanged.
Line numbers are from the 2026-12-12 working tree (anchors re-counted at HEAD f61df076: each exactly once); anchor on the quoted text.

## Host: src/Reimagined.OriginalFront/Program.cs (class Bridge)

H1. Field, directly after `    private RoomWarpHost? roomWarps;` (line 113):

    private TreasureHuntHost? treasureHunt;   // E27 c5-sys-treasure-hunt (OF_TREASURE_HUNT=1, default off; E27/TreasureHuntHost.cs)

H2. Construction, directly after `            questHost = new QuestHost(runs, Op, Say, desired => fields.SetQuestSpawns(CharacterId, desired, originalClientEventEnemies: true));`
(line 183, inside the "quests loaded" block, so the unlock check always has a quest save), same indentation:

            if (TreasureHuntHost.SwitchOn) treasureHunt = TreasureHuntHost.Load(project, q => { try { return runs.GetQuestSnapshot(Op("th-unlock")).Completed.Contains(q); } catch (RuleException) { return false; } });   // E27 c5-sys-treasure-hunt: inventory delegates stay unbound (decipher refused, OPEN)

(`project` is the local `var project = a.ProjectRoot;` of line 136. `GetQuestSnapshot(Operation)` and `QuestSnapshot.Completed` are
RunService.Quests.cs / ClientQuests.cs:334 as of this HEAD; if the integrator prefers a cheaper completed-quest lookup, bind that instead.)

H3. Message case, directly before `            case RoomWarpHost.MessageType when roomWarps is not null:` (line 809, inside `switch (type)`):

            case TreasureHuntHost.MessageType when treasureHunt is not null: Emit(treasureHunt.Handle(m)); break;   // E27 c5-sys-treasure-hunt: dig (refusals are results)

H4. Self-test, in `SelfTest`, directly after `        TrialMoveChecks.Run(a, dir, Check);   // E26-fix ...` (line 4361):

        TreasureHuntChecks.Run(a.ProjectRoot, Check);   // E27 c5-sys-treasure-hunt (E27/TreasureHuntHost.cs): replays work/original-client-run/e27_treasure_hunt_replay.json; sets and restores OF_TREASURE_HUNT

(The SELFTEST total grows by 23 checks.)

## Front: work/original-client-run/bridge_front.py

F1. Import block, directly after the `rwp = None` block (lines 89-92):

    try:   # E27 c5-sys-treasure-hunt: 挖掘 473 -> rules host (OF_TREASURE_HUNT=1, default off); every use below tests thf.on() first
        import e27_treasure_hunt_front as thf
    except ImportError:   # pragma: no cover
        thf = None

F2. First line of `on_action` (`    def on_action(self, op, p):`, line 1848), before `if self._travel_action(op, p):`:

        if thf is not None and thf.on(): thf.on_client(self, op, p)   # E27 c5-sys-treasure-hunt: observe only (log + rules message); the 473 still goes down the existing path

F3. In `on_rules`, directly after `            self.L('RULES %s' % m.get('text')); return` (line 2375):

        if t == 'th-result' and thf is not None: thf.on_host(self, m); return   # E27 c5-sys-treasure-hunt: log + SystemLogMessage 488 only (chest/marker OPEN)

## Suite (optional): work/e14/run-suites.sh

The tests are named `e27_treasure_hunt_*.py` (lane naming rule), so the `ls test_*.py` loop does not pick them up. To run them with the
suite, add after that loop:

    [ -f e27_treasure_hunt_test.py ] && pyone e27_treasure_hunt_test.py
    [ -f e27_treasure_hunt_check_data.py ] && pyone e27_treasure_hunt_check_data.py

## Checks the integrator runs after the hooks

- `cd work/original-client-run && python -B e27_treasure_hunt_test.py` -> `PASS e27_treasure_hunt 42/42`.
- `cd work/original-client-run && python -B e27_treasure_hunt_check_data.py` -> `PASS e27_treasure_hunt_check_data 18/18` (SKIP when the TC export is absent).
- OriginalFront `--selftest` (or whatever runs `SelfTest`) shows 23 `E27-treasure` PASS lines.
