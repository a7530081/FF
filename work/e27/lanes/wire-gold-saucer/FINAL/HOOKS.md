# wire-gold-saucer FINAL hooks (integrator)

Generated from the table in `apply_final_hooks.py` (the same table that was applied to a scratch copy of HEAD and built/tested; see READY.md).
Apply `wire-gold-saucer-FINAL.patch` first (new files only). Anchor on the quoted text: each occurs exactly once in HEAD (checked by the script, which asserts it).
Automatic form, on a COPY or at integration time: `python apply_final_hooks.py <tree-root> wire-gold-saucer`.

1. `src/Reimagined.OriginalFront/Program.cs`: Insert AFTER the line containing

```
    private RoomWarpHost? roomWarps;
```

the line(s):

```
    private readonly GoldSaucerHost? saucer = GoldSaucerHost.SwitchOn ? new GoldSaucerHost() : null;   // E27 wire-gold-saucer (OF_SAUCER=1, default off; E27/GoldSaucerHost.cs)
```

2. `src/Reimagined.OriginalFront/Program.cs`: Insert BEFORE the line containing

```
            case RoomWarpHost.MessageType when roomWarps is not null:
```

the line(s):

```
            case GoldSaucerHost.MessageType when saucer is not null: Emit(saucer.Handle(m)); break;   // E27 wire-gold-saucer: triad-talk record / mgp-sync (refusals are results)
```

3. `src/Reimagined.OriginalFront/Program.cs`: Insert AFTER the line containing

```
        TrialMoveChecks.Run(a, dir, Check);
```

the line(s):

```
        GoldSaucerChecks.Run(a.ProjectRoot, Check);   // E27 wire-gold-saucer (E27/GoldSaucerHost.cs): replays work/original-client-run/e27_gold_saucer_replay.json; sets and restores OF_SAUCER
```

4. `work/original-client-run/bridge_front.py`: Insert AFTER the line containing

```
    rwp = None
```

the line(s):

```
try:   # E27 wire-gold-saucer: Triple Triad talk -> rules host (OF_SAUCER=1, default off); every use below tests gsf.on() first
    import e27_gold_saucer_front as gsf
except ImportError:   # pragma: no cover
    gsf = None
```

5. `work/original-client-run/bridge_front.py`: Insert AFTER the line containing

```
            rwp.on_client(self, op, p)
```

the line(s):

```
        if gsf is not None and op == gsf.C_TALK and gsf.on(): gsf.on_client(self, op, p)   # E27 wire-gold-saucer: log + rules message only; the answer below is unchanged
```

6. `work/original-client-run/bridge_front.py`: Insert AFTER the line containing

```
            self.L('RULES %s' % m.get('text')); return
```

the line(s):

```
        if t == 'saucer-result' and gsf is not None: gsf.on_host(self, m); return   # E27 wire-gold-saucer: log only (window / MGP display OPEN)
```

7. `work/e14/run-suites.sh`: add `OF_SAUCER` to an `unset OF_...` line (none of the four E27 wire switches is unset there today), so a suite never inherits it from the shell.
