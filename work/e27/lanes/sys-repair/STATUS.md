# sys-repair (lane STATUS)

Patch: sys-repair.patch (1 patch, 4 NEW files, `git apply --check` OK against HEAD 501c7e7): tools/repair_rules/{repair_rules.py, test_repair_rules.py, register.json, ENTRY-SPEC.md}. Not queued for integration.

## What it does
Pure, inert repair/materia-slot rules (npc, personal, regular_slot, resend ledger) derived from Codex work/codex/systems/repair/isolated/repair.py. Switch OF_REPAIR (literal "1" enables; default off; nobody imports it). All unmeasured numbers (fee, level gate, gain) are required inputs, never defaulted. Differences from Codex: material_qty field, bool/None rejected on all ints, gil type check, RequestLedger. register.json = what the integrator merges (nothing else shared edited).

## Evidence
- MEASURED: ItemStack.Condition 30000=100% (ClientInventory.cs:34-41); SlotChange carries Condition (ClientInventory.cs:46); durability decay exists, DurabilityPerKo=600 (RunService.Items.cs:168,172-184); ChangeGil (ClientInventory.cs:362, RunService.Items.cs:197); buy pattern RunService.Quests.cs:296-310; ItemInfo +0x22 condition u16, +0x2c materia u16[5], +0x36 grades (inventory_packets.py:116-126; docs/original-client-inventory-packets.md:144). ItemStack has no materia field.
- MEASURED (Codex static, not re-run): 27,524 repair-resource links, Materia 1,410 rows, ItemRepairPrice 101 rows single u16 (work/codex/systems/repair/spec.md).
- Correction to systems-wiring.md: durability field and a decay source DO exist (KO decay), so the "nothing to repair" risk is narrower than stated; the Codex spec's Program.cs:2725 cite was not re-found at that line (not relied on).
- INFERRED: transaction flow in ENTRY-SPEC.md.
- OPEN: NPC fee formula (ItemRepairPrice index), personal-repair level gate/gain, melding/extraction/forbidden-meld rates, all client request/response opcodes for repair/materia, buyback durability reset (RunService.Quests.cs:370), whether values >30000 survive equip/save paths.

## Ran
python -I -B -X utf8 test_repair_rules.py in a scratch copy: 5/5 OK; `git apply --check` OK. Not run: .NET, suites, game, real-catalog replay (4.3 MB catalog not copied), any client.

## Must exist first
1. Live capture of client repair/materia requests (opcodes, offsets, failure codes). 2. Measured fee/gate/gain data. 3. C# host method (RunService.Repair) + ItemStack materia fields + persistence. 4. Front handler in work/original-client-run. 5. Window evidence per work/codex/systems/repair/live-checklist.md.
