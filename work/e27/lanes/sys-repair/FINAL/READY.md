# READY: sys-repair

Verdict: superseded-by wire-repair-materia (its C# host implements the same npc/self/slot/resend rules plus identity and atomic-commit checks, reviewed "integrate" with 25 sheet entries matching). The patch is a safe inert Python reference and may be applied if wanted.
Codex version chosen: none (no takeover2/sys-repair). Source was Codex work/codex/systems/repair/isolated/repair.py.
Patch: FINAL/repair-final.patch (LF, against HEAD 26eea7f6). `git apply --check`: OK.

## Review done here (no REVIEW.md existed)
Applies cleanly; 4 new files only; inert (OF_REPAIR literal "1", nothing imports it); no absolute paths/network/process code; every unmeasured number (fee, level gate, gain) is a required input; tests assert real behaviour (bool/None rejection, over-range, resend ledger). No must-fix found; no code change made except CRLF -> LF.
Minor note: npc() accepts fee 0 (a caller-supplied quote); intended, not a game value.

## Files the patch adds (4, under tools/repair_rules/)
repair_rules.py, test_repair_rules.py, register.json, ENTRY-SPEC.md.

## Hooks / switch
No hooks (no caller). Switch OF_REPAIR=1, default off. SAME name as wire-repair-materia's switch: harmless while this module has no caller, but integrate only one owner.

## Playable after integration
0 (quests 0, duties 0, items 0). Needs: live capture of repair/materia request opcodes, NPC fee formula (ItemRepairPrice index), self-repair gate/gain, a RunService writer for Condition+gil, ItemStack materia fields.

## Checks run (scratch, real apply)
- test_repair_rules.py 5/5 OK.
- Sheets: ItemRepairPrice 101 rows, rows 0,10..100 = 10,10,30,60,120,200,300,500,600,700,800; ItemRepairResource rows 1..8 = 5594,5595,5596,5597,5598,10386,17837,33916 (the table has 9 rows; the STATUS's "27,524 repair-resource links" is a Codex Item-sheet count, not re-measured); Materia 1,410 rows. Code cites verified: ItemStack.Condition default 30000 (ClientInventory.cs:34-41), DurabilityPerKo=600 (RunService.Items.cs:168), ChangeGil (ClientInventory.cs:362).
- Not run: .NET, client.

## Conflicts
- wire-repair-materia: same OF_REPAIR switch, disjoint files (src/.../E27/RepairMateria*.cs, work/original-client-run/e27_repair_materia_*). No other lane defines tools/repair_rules.
