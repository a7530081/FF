# c5-sys-grand-company (patch lane; main tree untouched)

Topic: 大國防聯軍與軍票 (Grand Company and seals). Codex row: work/codex/systems/task25-coverage.md:18 ->
work/codex/systems/solo-round1/company/{README.md, company.py, company.patch, checks.py, sample.json}.
Sibling lane on the same topic: work/e27/lanes/open-grand-company (REVIEW: integrate). Related: open-chocobo (needs seals and the
voucher price), open-hunting-log (GC hunting logs), sys-housing (GC rank as a purchase gate), sys-shops (no GC shop work), c5-sys-chocobo-companion (parallel lane, not read: its voucher/seal needs should use gc-shop.json from here).

## One rule set: open-grand-company, not Codex
Chosen: `open-grand-company/gc_rules.py` + `gc-table.json`. This lane adds no second membership/seal/promotion rule; it imports
gc_rules through register.json "rulesDir". Why not Codex `company.py` (decision 要改, not adopted, left as clue data):
- `promote(new, price, quest_ok)` takes the price and quest result from the caller, so it encodes no rule.
- `award` entries and `exchange` orders share one `used` set: award entry N blocks exchange order N, and each exchange order can be
  bought only once (the sheet has no once-only marker for these rows).
- `exchange(...cost...)` takes the cost from the caller; the sheet has it (below).
- `sample.json` says 19 rows with named columns; the local sheet has rows 0-19 with `Column0..10` only. MaxSeals/RequiredSeals/
  Order/QuestFlames are the reference schema's names (REFERENCE), and the values agree with the local rows (MEASURED, re-read here).
- It lives at proposals/systems/company.py, outside our front/host layout, and has no packet side.

## Decisions
| # | Item | Decision | Reason / evidence |
|---|---|---|---|
| 1 | Codex Company class | 要改 (not adopted) | see above; open-grand-company is the one rule set |
| 2 | GC seal exchange list (GCScripShopItem) | 接 (data) | MEASURED: `GCScripShopItem` is a subrow sheet that local_excel refuses. It is read here with tools/job_audit/_skilldefs_sheets.read_subrow_sheet: 911 subrows over 36 `GCScripShopCategory` rows (GrandCompany, Tier, SubCategory). Layout by offset: +0 u32 seals, +4 i32 item, +8 i32 required rank, +12 u8 sort key. The names are REFERENCE (xivdev EXDSchema copy, work/world-evidence-pack/v2/research_completion/combat_stats/repositories/xivdev__EXDSchema/source/GCScripShopItem.yml); the builder asserts the types. Item names come verbatim from Item.Column0. Example: 6017/6018/6019 黑渦團/雙蛇黨/不滅隊陸行鳥券 = 200 seals, rank 1, closing open-chocobo gap (b) on price and rank. The open-grand-company STATUS said "no GCShopItem sheet": correct, but the list is in GCScripShopItem. |
| 3 | Purchase check (company match, sheet rank gate, sheet cost, seal debit) | 接 (default-off) | `e27_grand_company_wire.buy`, an extension next to gc_rules and not a copy. The item grant is not done (inventory flow); quantity > 1 is allowed arithmetically, and stack rules are OPEN. |
| 4 | Enlist on completing 66219/66220/66221 | 接 (default-off, dry-run ledger) | It uses gc_rules.enlist and ENLIST_QUESTS. MEASURED: quest ids/names in msq-arr. INFERRED: the effect, and the state lives in the front session only. |
| 5 | Seal balance packet (835 on container 2000) | 先留 (code inert) | 835 layout MEASURED (docs/original-client-inventory-packets.md 2.1, 4.5). The container-2000 slot of each seal item 20/21/22 is OPEN: the docs give gil = slot 0 only, and work/inventory-re has no disassembly of the 298 handler 0xa836e0 slot use (only commit_82ac40.asm/sigscan.txt mention the address). Kawari gives no answer: its CurrencyStorage field order (gil, seal, wolf mark, ...) disagrees with its own get_slot_for_id (wolf mark 4, MGP 9), so neither is used. The adapter has one slot per company, all unset, and produces no packet. |
| 6 | GrandCompanyInfo (membership/rank display) | 先留 OPEN | No TC 7.3 opcode in data/original-client/opcodes-tc-7.3.json and no packet doc. Kawari layout is REFERENCE only (core/src/ipc/zone/server/mod.rs:434). |
| 7 | GC shop window (handler type 0x16, GCShop 1441793-1441795) | 先留 OPEN | Handler type 0x16 is REFERENCE (Kawari game.rs; ClientStructs EventHandler.cs:470 GrandCompanyShop = 0x16). The event/window packets for it are not in docs/original-client-event-packets.md. |
| 8 | Promotion (cost basis) | 先留 (owner) | gc_rules requires the basis as an argument. REFERENCE (web search summary; pages not opened): Private Third Class -> Second costs 2000 and Second -> First 3000. That matches GrandCompanyRank row 1 Column1 = 2000 and row 2 = 3000, so the cost is read from the row of the rank being LEFT ('current'). Rows 10-19 Column1 = 0 (MEASURED): those promotions stay refused. |
| 9 | Host C# (E27/*.cs): persisted GC field, EquipContext.GrandCompany (ClientInventory, today 0), rank gates for quests | 先留 | No store field exists, and existing source may not be edited from a lane. A C# copy of the rules would be a second rule set. |
| 10 | Supply duty (GCSupplyDuty/Reward), expeditions (GcArmy*), GC transfer, barracks entry CustomTalk 721221 | 先留 | Column meanings OPEN; Lua 5.1 bytecode not decoded (gap-ledger P04); out of the 2.0-first priority. |

Counts: 接 3, 要改 1, 先留 6.

## Delivered
- `c5-sys-grand-company-0001.patch` (5 NEW files; `git apply --check` from the repo root: OK, against HEAD 31931bf2):
  - data/original-client/e27-sys-grand-company/build_gc_shop.py: reads only GCShop, GCShopItemCategory, GCScripShopCategory, GCScripShopItem and Item rows from the install, read-only.
  - data/original-client/e27-sys-grand-company/gc-shop.json: generated, with source sha256s.
  - data/original-client/e27-sys-grand-company/register.json: defaultEnabled false, rulesDir, dependsOn, owner decisions.
  - work/original-client-run/e27_grand_company_wire.py: the front adapter.
  - work/original-client-run/test_e27_grand_company_wire.py: offline replay, 28 checks, 835 only. The name follows the wire-teleport precedent (test_e27_teleport_wire.py), not the lane's `e27_grand_company_*.py` pattern, because work/e14/run-suites.sh:87/150 globs `test_*.py` (read, not run). If open-grand-company is not applied, it prints SKIP for the rule-dependent part and exits 0, so the shared glob stays green.
- HOOKS.md: 2 one-line front hooks in event_flow.py; no host hook.
- stage/: the same files unpacked.

## Switches
`OF_E27_GC=1` turns the hooks on (default unset = no notes, no packets, the rules are not even imported, and this is checked).
`OF_E27_GC_SEAL_SLOTS=s1,s2,s3` (slots for GC 1/2/3) is only for the live slot measurement; unset or empty means no packet for that company. Module import does no I/O: register.json is read only when the switch is on. The test proves this with an empty REPO_ROOT. Nothing is registered in shared lists.

## Ran (exactly)
- Sheet reads with tools/job_audit/local_excel.py and _skilldefs_sheets.read_subrow_sheet (venv python -I -B -X utf8) in scratch: GrandCompany, GrandCompanyRank, GCShop, GCShopItemCategory, GCScripShopCategory, GCScripShopItem, GCRankLimsaMaleText, Item rows 1/20-22/5594/6017-6019.
- `REPO_ROOT=D:/Download/remake python build_gc_shop.py`: 36 categories, 911 entries, 622 distinct items.
- `git apply --check` of this patch and of open-grand-company-0001.patch from the repo root: both OK.
- Scratch tree (HEAD inventory_packets.py + both patches applied with `git apply`): `test_e27_grand_company_wire.py` printed OK 28 checks.
- Scratch tree with all HEAD front .py files, repo npcs/quests/items.json copied in, both patches and hooks F1/F2: the test printed OK 28 checks and `check_open_grand_company.py` printed OK 30 checks.
- F2 executed: `EventFlow._apply_quest_msg` with `{questId 66220, completeFlag}`. With OF_E27_GC=1 the note is "enlisted 1 rank 1 ... seal slot OPEN, no packet", the packets are [QuestCompleteFlag] and the state is active 1. With the switch unset the notes are [] and the packets the same, with no state.
- Scratch tree without open-grand-company: the test printed "SKIP rule-dependent checks ... OK 12 checks".
- Hook anchors are unique in both the HEAD and the working-tree copies of event_flow.py.
- One web search (promotion cost basis). Only the search-result summary was read; the pages were not opened.
- Not run: test_event_flow.py (needs the full repo tree), .NET (nothing in src/), game, any server or listener.

## Live measurements (shortest)
1. Seal slots: enlisted state is not needed for this. In the login container-2000 batch, send three 298 CurrencyCrystalInfo `{2000, slot 1, qty 1111, item 20}`, `{2000, slot 2, qty 2222, item 21}`, `{2000, slot 3, qty 3333, item 22}` (or three 835 after load). Then open the currency window (貨幣) and check which seals show which amounts. If none show, move the candidates (the slots are a guess to test). Record the slots in register.json "sealSlots" and set OF_E27_GC_SEAL_SLOTS.
2. Membership display: find the TC 7.3 opcode of GrandCompanyInfo (Kawari layout: active id + 3 rank bytes) by the recorder/opcode method used for opcodes-tc-7.3.json, then send it and check the character window's company/rank line.
3. Shop window: talk to 補給負責人 (GCShop 1441793/4/5) with the event handler 0x16 and record which EventStart/scene the client requests.

## Owner decisions (conservative default taken)
- Promotion basis: default = promotion closed (no basis passed). The REFERENCE web answer is 'current' (the rank being left); accept to enable it.
- Enlistment effect of 66219-21 (rank 1, zero seals, no transfer): INFERRED, dry-run only.
- Whether a second company (transfer) is allowed and at what cost: refused (gc_rules).
- Seal slots: unset, so no packet.
- Inert-check routing: the adapter reads the open-grand-company folder from register.json "rulesDir", so that lane's "nothing in the front imports the lane" check stays green while a front file can load it with OF_E27_GC=1. The integrator should accept this or change that check's wording to "nothing loads it with the switches unset".

Sources (web, REFERENCE; search-result summary only, pages not opened; the summary noted that one source lists the costs shifted by one rank): https://ffxiv.gamerescape.com/wiki/Grand_Company , https://ffxiv.consolegameswiki.com/wiki/Grand_Company ,
https://www.thonky.com/final-fantasy-xiv/how-to-rank-up-in-grand-company . Live check for the basis: with rank 1 and 2000 seals, the promotion screen at 人事負責人 shows the requirement.
