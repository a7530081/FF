# c5-sys-leves hooks (integrator only; 2 one-line additions, no existing line changed)

Apply `c5-sys-leves-0001.patch` first (7 new files). Then add the two lines below. Anchors: each occurs exactly once in HEAD f61df076 and in the
2026-12-12 working tree (checked by grep -c). `harness/apply_hooks.py <copy-of-tree>` inserts exactly these lines and fails on a missing or duplicate anchor.
Both are inert unless `OF_E27_LEVES=1` (read per call in `e27lv.on()`). Even when on, emitted packets do not change; only one log note is added.
Add `OF_E27_LEVES` to the suite runner's unset list with the other OF_* switches.

Host: no hook. `src/Reimagined.OriginalFront/E27/LeveJournal.cs` compiles in with the SDK glob and nothing calls it (proved: HEAD + patch builds,
TreatWarningsAsErrors, 0 warnings). Its first caller must wait for the OPEN packets in STATUS.md.

## Front: work/original-client-run/event_flow.py

F1. BEFORE `# ---------------------------------------------------------------- constants` (after the optional-module imports; the wire-teleport
lane inserts its own import before the same anchor, both can coexist):
```
import e27_leves_talk as e27lv   # noqa: E402  (E27 c5-sys-leves: levemete talk note only when OF_E27_LEVES=1; packets unchanged)
```
F2. BEFORE `            step.notes.append('%s handler %#x: scene numbers are not traced, started and finished without a scene' % (kind, handler))`
(inside `if route is None:` of `EventFlow.on_talk`, same 12-space indent):
```
            if e27lv.on() and kind == 'GuildleveAssignment': step.notes.append(e27lv.talk_note(handler, base))   # E27 c5-sys-leves
```

Do NOT remove `GuildleveAssignment` from `SCENE_UNSAFE_KINDS`.

## After hooking
- `python -I -B -X utf8 work/original-client-run/e27_leves_replay.py`: 22 checks, including the EventFlow replay (packets identical on/off, base-id and live instance-id targets, broken data file still sends 177).
- `python -I -B -X utf8 data/original-client/e27-sys-leves/check_leve_journal.py`: 2,822 sheet comparisons (reads the installed TC sheets).
- Optional C# replay: `harness/Main.cs.txt` + `harness/Harness.csproj.txt` in a scratch dir (`-p:LeveJournalPath=<tree>/src/Reimagined.OriginalFront/E27/LeveJournal.cs`),
  run with the json path. Prints `LeveJournal.SelfCheck: OK`.

## FINAL addendum (2026-12-12, HEAD f61df076)
event_flow.py is CRLF: insert F1/F2 with CRLF (a plain LF insert makes a mixed-ending file). The F1 anchor is shared with c5-sys-leves and wire-teleport; the order of the three import lines does not matter. Anchors re-checked unique at f61df076.
