# c5-sys-loot-coffers: hooks for the integrator

Apply first, from the repo root: `git apply work/e27/lanes/c5-sys-loot-coffers/c5-sys-loot-coffers.patch`. The patch only adds 4 new files:
- `work/original-client-run/e27_loot_coffers_front.py`
- `work/original-client-run/e27_loot_coffers_check.py`
- `work/original-client-run/e27_loot_coffers_test.py`
- `data/original-client/e27-sys-loot-coffers/pool-evidence.json`

Nothing registers the data file. It is evidence that the checker rebuilds and compares.

Every hook below is one inserted line, placed AFTER an anchor. Match the anchor as a whole line. Each anchor occurs exactly once at HEAD c8be4ac6 and once in the dirty working tree of 2026-12-12; the counts were MEASURED with `grep -cF`. The three host files had no local changes against HEAD at that time. All four files are CRLF, so keep CRLF.

**Enable all four hooks together.** Each one is inert while `OF_E27_LOOT_COFFERS` is unset, which is the default. With F1 alone, the host still spends the coffer, and a second click draws from the next coffer row (MEASURED, repro case A). With H1–H3 alone, the front still fades the chest.

## H1: `src/Reimagined.Runs/ClientDuties.cs` (HEAD line 124, in `DutySession`)

Anchor:
```
    /// <summary>Wipe (implementation_choice): every member revives at the room entrance, the current boss resets; the timer keeps running.</summary>
```
Insert this line BEFORE the anchor (it must stay outside the summary):
```
    public void ReturnCoffer(int index, int item) { CoffersOpened.Remove(index); given.Remove(item); }   // E27 c5-sys-loot-coffers H1: undo an OpenCoffer refused for lack of room
```
H1 is a plain method. It only runs when H2 calls it.

## H2: `src/Reimagined.OriginalFront/DutyHost.cs` (HEAD line 166, `coffer` case)

Anchor:
```
                        var (ok, reason) = grant(item, $"{s.Duty.Cfc}-{s.Instance}-{index}");
```
Insert AFTER:
```
                        if (!ok && reason is "bag-full" or "stack-full" && Environment.GetEnvironmentVariable("OF_E27_LOOT_COFFERS") == "1") s.ReturnCoffer(index, item);   // E27 c5-sys-loot-coffers H2: a full bag does not spend the coffer
```
`tests/Reimagined.Duty.Checks` compiles this file directly. H1 is in Runs, which that project references, so the file still compiles.

## H3: `src/Reimagined.OriginalFront/InventoryHost.cs` (HEAD line 95, `OnCofferItem`)

Anchor:
```
            var o = runs.GrantItem(op("inv-coffer"), itemId, 1);
```
Insert AFTER:
```
            if (!o.Result.Accepted && o.Result.Reason is "bag-full" or "stack-full" && Environment.GetEnvironmentVariable("OF_E27_LOOT_COFFERS") == "1") lootKeys.Remove("coffer/" + cofferKey);   // E27 c5-sys-loot-coffers H3
```

## F1: `work/original-client-run/bridge_front.py` (HEAD line 3091 / working tree 3123, `_director_on_result`)

Anchor:
```
        op, act = m.get('op'), m.get('action')
```
Insert AFTER:
```
        if op == 'coffer' and os.environ.get('OF_E27_LOOT_COFFERS') == '1' and __import__('e27_loot_coffers_front').hold_chest(self, st, m): return   # E27 c5-sys-loot-coffers: a refused (bag-full) coffer keeps its chest
```
- The module is only imported when the switch is on. `os` is already imported.
- `st` is already set and checked for None just above the anchor.

## How H1–H3 were verified

I compiled the exact lines in scratch copies of `src/Reimagined.Runs`, `DutyHost.cs` and `InventoryHost.cs`, with warnings as errors: 0 errors. Outputs are in `repro-coffer-consume/`:
- Switch on: the retry gives 31423 from coffer 0 (`out-with-W1-W3-switch-on.txt`).
- Switch off: the output equals the unchanged host (`out-with-W1-W3-switch-off.txt` vs `out-unchanged-host.txt`, apart from the registration log lines).

The file names say W1–W3; that is the same set as H1–H3.

## Checks to run after applying (repo root; no game, no server)
```
work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/e27_loot_coffers_test.py
work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/e27_loot_coffers_check.py
```
After H1–H3, rebuild `src/Reimagined.OriginalFront` and `tests/Reimagined.Duty.Checks` and run the Duty checks. I did not run those here.
