# wire-repair-materia READY (2026-12-12, checked at HEAD 54c880c4)

**Verdict: ready** (default-off wiring). With the hooks and the switch on, the NPC talk is only observed and every repair or meld request is refused (`fee-open`, `commit-open`, `self-repair-open` or `materia-open`). Nothing is written. Engineering checks only.

**Codex version:** none (there is no work/codex/takeover2/wire-repair-materia). Our version is used unchanged.

## Patch
`FINAL/wire-repair-materia-FINAL.patch` has the same content as `../wire-repair-materia.patch`; only the index lines differ. `git apply --check` passes at 54c880c4. sha256 starts with 21b3d2dcce37667c.

Files it adds:
- src/Reimagined.OriginalFront/E27/RepairMateriaHost.cs
- src/Reimagined.OriginalFront/E27/RepairMateriaRunsAdapter.cs
- src/Reimagined.OriginalFront/E27/RepairMateriaChecks.cs
- work/original-client-run/e27_repair_materia_front.py
- work/original-client-run/e27_repair_materia_test.py

## Hooks the integrator adds
The hooks are listed in `FINAL/HOOKS.md` and `FINAL/apply_final_hooks.py`.

Program.cs:
- the field after `private InventoryHost? inventory;`
- the construction after `inventory = new InventoryHost(runs, Op, Say);`
- the three-message case before `case "inv-sync":`
- a self-test line after `TrialMoveChecks.Run(a, dir, Check);`. This line is changed from the lane's optional line: it now calls `Check`, so a failure counts in SELFTEST instead of only being printed.

bridge_front.py:
- the import block after `    rwp = None`
- the observe tap before the `if self.evflow is None and evf is not None ...` line in `_events_client`
- `r_e27_repair_result` before `def r_inv_loot`

run-suites.sh: add `OF_REPAIR` to an `unset` line. The lane says never to set it there.

## Switch
`OF_REPAIR=1` (literal), shared by host and front. It is off when unset; `"true"` also counts as off, and the test checks this. The name is shared with sys-repair's proposal, a Python library that has no caller.

## Playable after integration: 0
The 64 repair NPC placements (CustomTalk 720915 「修理」) are recognised only. Each piece still needs the following:
- **B1, a capability outside the lane.** A RunService partial that sets `ItemStack.Condition` and calls `ChangeGil(-fee)` in one `store.Mutate`. The pattern is `WearOnDeath`. After that comes one Commit hook line.
- **B2, the fee.** ItemRepairPrice has 101 rows, but its index and formula are unmeasured. Live: read the fee the window shows for 3 items with different levels.
- **B3 and the scene.** Does the repair window open with no server scene for 720915? What are the repair, repair-all and cancel request packets? Live: `OF_SCENE_PROBE=1 OF_REPAIR=1` at 修修扎諾 (130, about 32.9, 7.0, -81.3), wearing an item below 100 %. A `register_decoder` call then completes the front.
- **Gil display.** Does 835 on container 2000/0 update the gil display, or is 298 needed? Live, after the first accepted repair.
- **Self repair.** The level gate and dark matter rule are unmeasured.
- **Materia meld and extract.** ItemStack has no materia field.

## Checks run (scratch copy of HEAD outside the repo)
- `git apply`, alone and with the other three wire lanes, then the hooks. Every anchor was unique.
- `dotnet build Reimagined.OriginalFront`: lane alone gave 0 warnings and 0 errors; all four lanes with hooks also gave 0/0. The hooked build includes the new Check-based self-test line.
- Scratch harness on the hooked OriginalFront: `RepairMateriaChecks.Run()` returned 0 failures. Its 26 internal assertions are reported as one OK. `OF_REPAIR` was unset afterwards.
- `e27_repair_materia_test.py`: 10 tests OK, in the lane tree and in the combined hooked tree. The Golden string is parsed from the .cs file.
- Name spot-check (local_excel): CustomTalk 720915 contains 「修理」 / `CmnDefNpcRepair_00019`, 721253 「鑲嵌魔晶石」 / `CmnDefMateriaMeld_00357`, and ENpcResident 1004416 「修修扎諾」. All match.
- Existing front tests: 33 of 54 pass in both the unhooked and the hooked tree, with the same return codes. test_inventory_flow gave 51/51.
- Not run: the full Bridge `--self-test` (it needs `state/`), the hooked bridge_front at runtime, run-suites.sh, the client and any server.

## Review nits (documentation, not applied)
- STATUS cites event_flow.py:73 for SCENE_UNSAFE_KINDS; the line is now 77.
- ItemRepairPrice rows 0..10 are all 10.
- The `inventory` anchor is a prefix match; the HOOKS script uses substring matching, so it works.
- Outside the lane, for the inventory_flow owner: inventory_flow.py:92 `_wire` drops cond 0. As a result, gear worn to 0 % shows as 100 %.

## Conflicts with other lanes
- No other lane defines the `e27-repair*` messages, these files or classes, or handler 720915.
- open-materia uses handler 721253 (and the materia handlers) as data only. That is not duplicated here, and there is no code conflict.
- sys-repair shares the switch name only.
- Shared anchors: `rwp = None` (wire-gold-saucer) and `TrialMoveChecks.Run` (wire-gold-saucer, wire-mounts-minions). They compose: the combined tree built and was tested.
