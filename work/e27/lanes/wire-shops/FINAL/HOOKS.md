# wire-shops: hooks the integrator adds (after `git apply work/e27/lanes/wire-shops/FINAL/wire-shops.patch`)

FINAL version, base HEAD 26eea7f6 (2026-12-12). Hook text unchanged from ../HOOKS.md; only the base and line numbers are refreshed.
Every hook is one line, anchored on an exact existing line (match the whole line; the files are CRLF in the working tree, keep CRLF). Each anchor
occurs exactly once in HEAD 26eea7f6 (MEASURED, scratch). Line numbers at 26eea7f6: H1 after 96, H2 after 183, H3 before 776, H4 after 4360,
F1 after 60, F2 before 1135, F3 after 1175. `FINAL/apply_hooks.py <copy-of-tree>` inserts all 7 (fails on a missing or duplicate anchor).
Note: `e27_shops_wire.apply_hooks(text)` splits on '\n' only, so on a CRLF file it finds 0 anchors. Pass it LF text and convert back
(FINAL/apply_hooks.py does this).

## Host: src/Reimagined.OriginalFront/Program.cs (4 lines)

H1. AFTER the anchor (Bridge fields, about line 96):
```
    private QuestHost? questHost;   // events lane: quest log / aetherytes / shops (RunService.Quests.cs), see work/lane-events/PATCH.md
```
insert
```
    private E27ShopsWire? e27Shops;     // E27 wire-shops: buy-back shop check, null unless OF_SHOP_BUYBACK_VALIDATE=1 (E27/E27ShopsWire.cs)
```

H2. AFTER the anchor (quest attach, about line 182; same block as the ShopCatalog.Load, so the wire exists only when quests/shops are attached):
```
            questHost = new QuestHost(runs, Op, Say, desired => fields.SetQuestSpawns(CharacterId, desired, originalClientEventEnemies: true));
```
insert
```
            e27Shops = E27ShopsWire.Attach(project, runs, Op, Say);   // E27 wire-shops (null unless OF_SHOP_BUYBACK_VALIDATE=1)
```

H3. BEFORE the anchor (front -> rules dispatch, about line 774 HEAD / 776 working tree):
```
            case "quest-op" or "shop-op" or "aetheryte-op":
```
insert
```
            case "shop-op" when e27Shops?.Guard(m) is { } e27ShopAnswer: Emit(e27ShopAnswer); break;   // E27 wire-shops: stale-shop buy-back refusal, else QuestHost below
```

H4. AFTER the anchor (SelfTest, about line 4232 HEAD / 4360 working tree):
```
        DutyOpeningChecks.Run(a, dir, Check);   // E26-duty (DutyOpeningChecks.cs): sets and restores its own switches
```
insert
```
        E27ShopsChecks.Run(a.ProjectRoot, Check);   // E27 wire-shops (E27/E27ShopsChecks.cs): sets and restores its own switch
```

## Front: work/original-client-run/event_flow.py (3 lines)

The same three lines are data in `e27_shops_wire.FRONT_HOOKS`; `e27_shops_wire.apply_hooks(text)` performs exactly these insertions.

F1. AFTER the anchor (optional-module imports):
```
    stn = None
```
insert (column 0)
```
e27sh = __import__('e27_shops_wire') if __import__('importlib.util').util.find_spec('e27_shops_wire') else None   # E27 wire-shops probe (every call is a no-op unless OF_E27_SHOPS_PROBE=1)
```

F2. BEFORE the anchor (first statement of `EventFlow._shop_request`):
```
        mode, a, b = (list(params) + [0, 0, 0])[:3]
```
insert
```
        if e27sh is not None: e27sh.on_request(self, s, step, params, via)   # E27 wire-shops probe (OF_E27_SHOPS_PROBE=1 only)
```

F3. AFTER the anchor (last line of `EventFlow._shop_reply`, inside its `else:`; the new line is at method level, 8 spaces):
```
            step.packets.append(pk('EventPlay', ep.event_play(s.target, s.handler, sc, params, SCENE_FLAG_SHOP)))
```
insert
```
        if e27sh is not None: e27sh.on_reply(self, s, step, params)   # E27 wire-shops probe (OF_E27_SHOPS_PROBE=1 only)
```

## Suite registration (optional, by the integrator)

- .NET: nothing to add. H4 puts the 21 checks into the existing OriginalFront self-test.
- Python: `work/original-client-run/e27_shops_replay_test.py` is deliberately not named `test_*.py`, so `run-suites.sh` does not pick it
  up until it is registered. Add it next to the `test_*.py` loop, or rename it to `test_e27_shops_replay.py`.
- Switches: `OF_SHOP_BUYBACK_VALIDATE` (host) and `OF_E27_SHOPS_PROBE` / `OF_E27_SHOPS_PROBE_LOG` (front) should be unset in run-suites.sh,
  like the other OF_* switches. Both test files set and restore the switches they use.

## Do not combine blindly with lane sys-shops

sys-shops-0001/0002 implement the same rule inside Runs (`RunService.ShopBuybackChecked`) and edit QuestHost.cs, using the same switch name.
Pick one. This lane needs no Runs or QuestHost change. If both are applied, the host wire answers first, and both give the same refusal
reason for the same input.
