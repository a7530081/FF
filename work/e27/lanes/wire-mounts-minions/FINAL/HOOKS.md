# wire-mounts-minions FINAL hooks (integrator)

Generated from the table in `apply_final_hooks.py` (the same table that was applied to a scratch copy of HEAD and built/tested; see READY.md).
Apply `wire-mounts-minions-FINAL.patch` first (new files only). Anchor on the quoted text: each occurs exactly once in HEAD (checked by the script, which asserts it).
Automatic form, on a COPY or at integration time: `python apply_final_hooks.py <tree-root> wire-mounts-minions`.

1. `src/Reimagined.OriginalFront/Program.cs`: REPLACE (inside its line) the text

```
if (travelHost.Handle(m) is { } travelAnswer)
```

with

```
if (E27MountsMinionsHost.Wrap(runs, Op, m, travelHost.Handle, Say) is { } travelAnswer)   // E27 wire-mounts-minions: same as travelHost.Handle(m) unless OF_E27_MOUNTS_MINIONS=1
```

2. `src/Reimagined.OriginalFront/Program.cs`: Insert AFTER the line containing

```
        TrialMoveChecks.Run(a, dir, Check);
```

the line(s):

```
        E27MountsMinionsChecks.Run(a.ProjectRoot, dir, Check);   // E27 wire-mounts-minions: sets and restores its own switch
```

3. `work/original-client-run/bridge_front.py`: Insert BEFORE the line containing

```
try:   # E17 flight / dive / pillion
```

the line(s):

```
import e27_mounts_minions_front as e27mm   # E27 wire-mounts-minions: inert unless OF_E27_MOUNTS_MINIONS=1 (read per call)
```

4. `work/original-client-run/bridge_front.py`: Insert BEFORE the line containing

```
        if op == 'water' and meta.get('dive') is not None and ffl is not None:
```

the line(s):

```
        if op == 'water' and (e27s := e27mm.water_result_steps(m, self.player, self._travel_actor_ids(), self.__dict__.setdefault('pillion_seats', {}), ffl if ffl is not None and ffl.on('OF_PILLION') else None)): self._tsteps(e27s, e27mm.describe(m))   # E27 wire-mounts-minions
```

5. `work/e14/run-suites.sh`: add `OF_E27_MOUNTS_MINIONS` to an `unset OF_...` line (none of the four E27 wire switches is unset there today), so a suite never inherits it from the shell.

Composes with wire-teleport FINAL H3 (inserted after `if (travelHost is null) ...`, two lines above hook 1): the teleport guard runs first, then Wrap. Do not also apply `work/codex/systems/handoff/default-off/mounts.patch` (alternative fix of the same defect).
