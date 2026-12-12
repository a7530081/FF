# c5-sys-glamour hooks (integrator only; 7 one-line additions, no existing line changed)

Apply `c5-sys-glamour-0001.patch` first (5 new files). Then add each line below. Anchors are exact full lines; each occurs exactly once
in HEAD f61df076 and in the 2026-12-12 working tree (checked by `e27_glamour_test.py` section 4 for inventory_flow, by a scratch
insert + py_compile for bridge_front). All hooks are inert unless `OF_E27_GLAMOUR=1`; with the switch on they still change nothing until a
slot/equipped dict carries `glamour` / `stains` keys (none does today) or the `glamtest` TEST AID is used.
Add `OF_E27_GLAMOUR` to the suite runner's unset list with the other OF_* switches. No host (src/) hook: no .cs file is shipped.

## Front: work/original-client-run/inventory_flow.py

I1. AFTER `import inventory_packets as ip  # noqa: E402  (same directory in the live tree)`:
```
import e27_glamour_wire as e27g  # noqa: E402  (E27 c5-sys-glamour, inert unless OF_E27_GLAMOUR=1)
```
I2. BEFORE `    return int(slot['item']) + (HQ_OFFSET if hq else 0), kw` (end of `_wire`; covers login batches, 835 replies, container requests):
```
    kw = e27g.slot_kwargs(slot, kw)   # E27 c5-sys-glamour (returns kw unchanged when off)
```
I3. AFTER `    charamake record uses: chara_lobby gear_off = starter weapon ModelSub)."""` (docstring end of `spawn_models`; covers the zone-in spawn, zone_c.py:506):
```
    if e27g.on(): return e27g.spawn_models(equipped)   # E27 c5-sys-glamour
```
I4. AFTER `    """ModelEquip 420, 72 B (inventory_packets.model_equip). Send with segment source = the player actor."""`:
```
    if e27g.on(): return e27g.model_equip_payload(equipped, class_job, level)   # E27 c5-sys-glamour
```

## Front: work/original-client-run/bridge_front.py (TEST AID only)

B1. AFTER `import inventory_flow as flow      # items lane (work/lane-items/PATCH.md)`:
```
import e27_glamour_wire as e27g   # noqa: E402  (E27 c5-sys-glamour, inert unless OF_E27_GLAMOUR=1)
```
B2. AFTER `        self.inv_mirror = flow.InventoryMirror(inv)` (in `set_inventory`):
```
        if e27g.on(): e27g.remember(inv)   # E27 c5-sys-glamour (TEST AID overlay reset at login)
```
B3. BEFORE `        if cmd.split()[0] == 'invtest':` (in `command`):
```
        if cmd.split()[0] == 'glamtest' and e27g.on(): self._inv_send(e27g.testaid_packets(cmd, self.inv_mirror.slots if self.inv_mirror else {}, self.a.char_class, self.L)); return   # E27 c5-sys-glamour TEST AID
```

## Persistence (NOT a one-line hook; writer decision, not done here)
For a real glamour/dye state the rules side needs, with default 0 for old saves:
- `ItemStack` (src/Reimagined.Runs/ClientInventory.cs:35): `int GlamourId`, `int Stain1`, `int Stain2`, and the same three in `Copy()` and `Same()`.
- `SlotChange` (ClientInventory.cs:46) and `EquippedModel` (RunService.Items.cs:8): the same three values plus the glamour item's `ModelMain`/`ModelSub` text.
- `InventoryHost.Slot` / `InventoryHost.Equipped` (src/Reimagined.OriginalFront/InventoryHost.cs:22-23): emit them as `glamour`, `stains`,
  `glamourMain`, `glamourSub`; e27_glamour_wire reads exactly these keys.
A side map keyed by container/slot is deliberately not shipped: it would go stale on every move/exchange.

## After hooking
- `python -I -B -X utf8 work/original-client-run/e27_glamour_test.py` (46 checks; with `TC_EXD=<named_tables/exd>` also the data rebuild compare).
- Existing suites unchanged with the switch unset (not run by this lane: test_inventory_packets.py, test_inventory_flow*.py).

## FINAL addendum (2026-12-12, HEAD f61df076)
Line endings: bridge_front.py is CRLF, inventory_flow.py is LF. Insert each hook line with the file's own ending (B1-B3 with CRLF). Anchors re-checked unique at f61df076. No other lane hooks these anchors.
