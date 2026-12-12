# c5-sys-beast-tribes: hooks for the integrator

Apply first: `git apply work/e27/lanes/c5-sys-beast-tribes/c5-sys-beast-tribes-0001.patch` (8 new files, nothing existing edited).
Everything below is inert unless the host runs with `OF_TRIBE=1` (default unset = off). With the switch off `BeastTribeHost.Attach` returns
null, so `e27Tribes` stays null and every `?.` hook is a no-op; the front hook also tests `btf.on()`. Line numbers are those of HEAD f61df076 (re-verified by FINAL/apply_hooks.py; line numbers drift, anchors are what count);
anchor on the quoted text (each occurs exactly once; `FINAL/apply_hooks.py` checks this on a copy).

## Host: src/Reimagined.OriginalFront/Program.cs (class Bridge)

H1. Field, directly after `    private RoomWarpHost? roomWarps;` (line 112):

    private E27.BeastTribeHost? e27Tribes;   // E27 c5-sys-beast-tribes (OF_TRIBE=1 only): 友好部族 ledger, work/e27/lanes/c5-sys-beast-tribes/HOOKS.md

H2. Attach, directly after `            questHost = new QuestHost(runs, Op, Say, desired => fields.SetQuestSpawns(CharacterId, desired, originalClientEventEnemies: true));` (line 182):

            e27Tribes = E27.BeastTribeHost.Attach(project, Say);   // E27 c5-sys-beast-tribes: null unless OF_TRIBE=1

H3. Accept gate, directly BEFORE `                if ((questHost is not null ? questHost.Handle(m) : QuestHost.NotAttached(m)) is { } questAnswer)` (line 776, inside `case "quest-op" or "shop-op" or "aetheryte-op":`):

                if (type == "quest-op" && e27Tribes?.BeforeAccept(m, DateTimeOffset.UtcNow) is { } tribeRefused) { Emit(tribeRefused); break; }   // E27 c5-sys-beast-tribes: allowance / rank refusal

H4. Ledger, directly after `                    Emit(questAnswer);` (line 778):

                    if (type == "quest-op" && e27Tribes?.AfterQuest(m, questAnswer, DateTimeOffset.UtcNow) is { } tribeResult) Emit(tribeResult);   // E27 c5-sys-beast-tribes: ledger after the quest host

H5. Self-test, directly after `        TrialMoveChecks.Run(a, dir, Check);` (line 4233):

        E27.BeastTribeChecks.Run(a.ProjectRoot, Check);   // E27 c5-sys-beast-tribes (E27/BeastTribeHost.cs): replays e27_beast_tribes_replay.json; sets and restores OF_TRIBE

(The SELFTEST total grows by 86 checks: 2 attach checks + 84 replay steps (the lane harness prints 87/87 because it adds one "switch restored" check of its own).)

## Front: work/original-client-run/bridge_front.py

F1. Import block, directly after `    rwp = None` (line 88):

    try:   # E27 c5-sys-beast-tribes: tribe-result log (OF_TRIBE=1, default off); every use below tests btf.on() first
        import e27_beast_tribes_front as btf
    except ImportError:   # pragma: no cover
        btf = None

F2. In `on_rules`, directly after `            self.L('RULES %s' % m.get('text')); return` (line 2351):

        if t == 'tribe-result' and btf is not None and btf.on(): btf.on_host(self, m); return   # E27 c5-sys-beast-tribes: log only (display OPEN)

Without F1/F2 a tribe-result is logged by `r_unknown` as `RULES unhandled ...`; nothing reaches the client either way.

## Suite (optional): work/e14/run-suites.sh

The front test is named `e27_beast_tribes_test.py` (lane naming rule), so the `ls test_*.py` loop does not pick it up. To run it with the
suite, add `[ -f e27_beast_tribes_test.py ] && pyone e27_beast_tribes_test.py` next to that loop.

## Checks the integrator runs after the hooks

- `python -I -B -X utf8 data/original-client/e27-sys-beast-tribes/check_beast_tribes.py` -> `PASS check_beast_tribes 31/31` (reads the TC sheets).
- `cd work/original-client-run && python -I -B -X utf8 e27_beast_tribes_test.py` -> `PASS e27_beast_tribes 17/17`.
- OriginalFront self-test -> `E27-tribe ...` lines, all PASS.
- Not covered offline: a live quest-op of a tribe quest (none is in quests/playable.json, so H3/H4 never fire on current data).
