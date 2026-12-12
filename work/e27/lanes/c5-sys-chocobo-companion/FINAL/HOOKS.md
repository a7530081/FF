# c5-sys-chocobo-companion hooks (integrator only; 3 one-line additions to one file, no existing line changes)

Apply `c5-sys-chocobo-companion-0001.patch` first (6 new files). Then add each line below. The anchor text is what counts: each anchor
occurs exactly once in HEAD f61df076 (rechecked by FINAL/apply_hooks.py). `FINAL/apply_hooks.py <copy-of-tree>` inserts exactly these
lines and fails on a missing or duplicate anchor.

All hooks are inert unless `OF_E27_CHOCOBO_COMPANION=1` when the host starts (`ChocoboCompanion.Attach` returns null otherwise, so every
`e27Chocobo?.` call is skipped). Add `OF_E27_CHOCOBO_COMPANION` to the unset list of the suite runner with the other OF_* switches.

No front hook: the front already forwards a client 473 type-2 use as the `item-use` message (bridge_front.py `_item_action`) and turns any
refused `item-result` into ACS 700 (bridge_front.py `r_item_result`). With the switch on, the only change the client can see is none:
item 4868 is refused either way (switch off: generic ItemUse "no-item-action"; switch on: this hook, reason `e27-chocobo-spawn-open` or a rule reason).

## Host: src/Reimagined.OriginalFront/Program.cs

H1. AFTER the line containing `private StoreHost? storeHost;`:
```
    private E27.ChocoboCompanion? e27Chocobo;   // E27 c5-sys-chocobo-companion (OF_E27_CHOCOBO_COMPANION=1 only), work/e27/lanes/c5-sys-chocobo-companion/HOOKS.md
```
H2. AFTER the line containing `if (Environment.GetEnvironmentVariable("OF_CLASS_CHANGE") != "0") inventory.ClassChange = ChangeClassByWeapon;` (constructor, `project` in scope):
```
        e27Chocobo = E27.ChocoboCompanion.Attach(project, Console.WriteLine);   // E27 chocobo companion: null unless OF_E27_CHOCOBO_COMPANION=1
```
H3. BEFORE the line containing `if (storeHost?.ItemUse(m) is { } storeUse)` (case "item-use"):
```
                if (e27Chocobo?.ItemUse(m, () => { try { return runs.GetQuestSnapshot(Op("e27-chocobo-unlock")).Completed; } catch (RuleException) { return System.Array.Empty<int>(); } }, InDuty, wantAllies, Now()) is { } e27Bird) { Emit(e27Bird); break; }   // E27 chocobo companion (summon item only; always a refusal while the spawn is OPEN; a failed snapshot = not unlocked)
```
Note on H3 (try/catch RuleException added at final review, matching Program.cs line ~2289; Codex takeover2 proposed the same fix, merged in one-line form): `GetQuestSnapshot` goes through `store.Mutate` (it records a "quest-snapshot" operation, as the login batches do). It is only called
for item 4868 and only with the switch on.

Do NOT merge Codex's `work/codex/systems/solo-round1/buddy/buddy.patch` (`proposals/systems/buddy.py`) as well: this lane is the one rule set
for the companion; chocobo porter fares belong to the open-chocobo lane's porters.json and a future ChocoboTaxiStand handler.
