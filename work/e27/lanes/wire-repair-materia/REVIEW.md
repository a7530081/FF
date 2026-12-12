# REVIEW: wire-repair-materia (2026-12-12, read-only review)

**Verdict: integrate.** The two nits below are documentation only and can be fixed when it lands.

## Checks
- `git apply --check work/e27/lanes/wire-repair-materia/wire-repair-materia.patch` from the repo root: rc 0. The patch adds 5 new files and modifies none: src/Reimagined.OriginalFront/E27/{RepairMateriaHost,RepairMateriaRunsAdapter,RepairMateriaChecks}.cs and work/original-client-run/e27_repair_materia_{front,test}.py.
- Inert by default. Nothing references the new files until the HOOKS.md lines are added. Every hook is gated by `OF_REPAIR == "1"`, and the Python tests check that `"true"` and an unset switch both count as off. Even with the switch on, every repair is refused, because no `NpcQuote` or `Commit` is attached. The test file is named `e27_*.py`, so the `test_*.py` globs in run-suites.sh (lines 87 and 150) do not pick it up.
- No absolute paths, user names or private data. There is no socket, subprocess or HTTP code. The front only calls the existing `bridge.link.send` and `_inv_send`.
- HOOKS.md anchors were checked in the working tree, and each occurs exactly once: Program.cs:97, :221, :766 and bridge_front.py:92, :972, :2406. `Emit`, `_inv_send`, `inv_mirror` and `link` all exist.
- The tests assert real behaviour. The C# checks cover every refusal reason, confirm that a refusal writes nothing, and cover resend and idempotency and view/commit exceptions. One golden string is shared between C# and Python, and the Python side parses it out of the .cs file. The Python tests check the 835 bytes at +0x22 and the gil slot.

## Spot-check against the TC sheets (named_tables/exd via tools/job_audit/local_excel.py): 25 entries, all match
- CustomTalk 720915 = 修理 / CmnDefNpcRepair_00019. 721253 = 鑲嵌魔晶石 / CmnDefMateriaMeld_00357. 721070 = 合成魔晶石 / CmnDefMateriaSlot_00174. 721071 = 關於魔晶石合成 / CmnDefMateriaSlotTalk_00175. 720980 = 摘除魔晶石 / RegWilMaterialize_00084. 720981 = RegWilMateriaCatalysts_00085. 721172 = RegWilReduce_00276.
- NPC data counts are 720915 ×64, 721253 ×3 and 1 each for the other five handlers, as STATUS.md claims.
- ENpcResident 1004416 修修扎諾, 1004420 阿維里特, 1001277 梅洛克. These match npcs/130, 131 and 133 (修理工). Position (32.88, 7.0, -81.30) matches.
- LogMessage 1385, 1387, 1388, 1392, 1394, 1396, 1399 and 1400: the text matches STATUS.md verbatim (with the parameters stripped).
- ItemRepairPrice has 101 rows. Rows 10, 20, …, 100 = 10, 30, 60, 120, 200, 300, 500, 600, 700, 800. Rows 0..10 are all 10.
- ItemRepairResource rows 1..8 = 5594..5598, 10386, 17837, 33916.
- Nothing is invented. Fee, self-repair, materia and the request packet are left as OPEN, and the code refuses them.

## Nits (documentation)
1. STATUS.md row 3 cites event_flow.py:73 for `SCENE_UNSAFE_KINDS`. In the working tree it is at line 77; the line number drifted. HOOKS.md anchor 1 quotes `    private InventoryHost? inventory;`, but the real line has a trailing comment, so it matches as a prefix, not as the full line.
2. STATUS.md says "in steps of 10 rows". Rows 0..10 are all 10, and the listed values start at row 10. That is accurate, but it should say so explicitly.

## STATUS honesty
The STATUS is honest. Runtime, client and live behaviour are explicitly marked as not run. Checks and builds ran only in a scratch copy. The pre-existing inventory_flow `_wire` cond-0 finding is confirmed at inventory_flow.py:92 (`not in (None, 0)`). It is outside this lane and should go to the owner of inventory_flow.
