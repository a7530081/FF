# wire-gold-saucer: hooks for the integrator

Apply first: `git apply work/e27/lanes/wire-gold-saucer/wire-gold-saucer.patch` (4 new files, nothing existing edited).
Everything below is inert unless the host and the front both run with `OF_SAUCER=1` (default unset = off). With the switch off the host
has no `GoldSaucerHost`, the `saucer-op` message has no case and the front never sends it, so the wire output is unchanged.
Line numbers are those of HEAD 63e94e35; anchor on the quoted text.

## Host: src/Reimagined.OriginalFront/Program.cs (class Bridge)

H1. Field, directly after `    private RoomWarpHost? roomWarps;` (line 113):

    private readonly GoldSaucerHost? saucer = GoldSaucerHost.SwitchOn ? new GoldSaucerHost() : null;   // E27 wire-gold-saucer (OF_SAUCER=1, default off; E27/GoldSaucerHost.cs)

H2. Message case, directly before `            case RoomWarpHost.MessageType when roomWarps is not null:` (line 809, inside `switch (type)` of line 693):

            case GoldSaucerHost.MessageType when saucer is not null: Emit(saucer.Handle(m)); break;   // E27 wire-gold-saucer: triad-talk record / mgp-sync (refusals are results)

H3. Self-test, in `SelfTest`, directly after `        TrialMoveChecks.Run(a, dir, Check);   // E26-fix ...` (line 4361):

        GoldSaucerChecks.Run(a.ProjectRoot, Check);   // E27 wire-gold-saucer (E27/GoldSaucerHost.cs): replays work/original-client-run/e27_gold_saucer_replay.json; sets and restores OF_SAUCER

(The SELFTEST total grows by 12 checks.)

## Front: work/original-client-run/bridge_front.py

F1. Import block, directly after the `rwp = None` block (lines 89-92):

    try:   # E27 wire-gold-saucer: Triple Triad talk -> rules host (OF_SAUCER=1, default off); every use below tests gsf.on() first
        import e27_gold_saucer_front as gsf
    except ImportError:   # pragma: no cover
        gsf = None

F2. In `_events_client`, directly after the two `rwp` lines (`        if rwp is not None and op == rwp.C_TALK and rwp.on(): ...` / `            rwp.on_client(self, op, p)`, lines 970-971), same indentation as that `if`:

        if gsf is not None and op == gsf.C_TALK and gsf.on(): gsf.on_client(self, op, p)   # E27 wire-gold-saucer: log + rules message only; the answer below is unchanged

F3. In `on_rules`, directly after `            self.L('RULES %s' % m.get('text')); return` (line 2375):

        if t == 'saucer-result' and gsf is not None: gsf.on_host(self, m); return   # E27 wire-gold-saucer: log only (window / MGP display OPEN)

## Suite (optional): work/e14/run-suites.sh

The test is named `e27_gold_saucer_test.py` (lane naming rule), so the `ls test_*.py` loop of line 87 does not pick it up. To run it with
the suite, add after line 87:

    [ -f e27_gold_saucer_test.py ] && pyone e27_gold_saucer_test.py

## Checks the integrator runs after the hooks

- `cd work/original-client-run && python -B e27_gold_saucer_test.py` -> `PASS e27_gold_saucer 28/28`.
- OriginalFront self-test -> includes `E27-saucer ...` lines, all ok.
- Not covered offline (needs the hooks in place): bridge_front `_events_client` / `on_rules` with a fake connection, i.e. that F2 runs before
  the existing answer and F3 before the generic handling. A `test_room_warp.py`-style case can be added once the hooks exist.
