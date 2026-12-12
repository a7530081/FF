# c5-sys-grand-company FINAL / READY (2026-12-12, HEAD f61df076)

Verdict: ready (apply after open-grand-company-0001.patch; default-off; no playable content yet)
Codex version chosen: none. No takeover2/c5-sys-grand-company exists. solo-round1/company/company.py is not adopted (promote()/exchange() take price and cost from the caller; award entries and exchange orders share one `used` set; sample.json says 19 rows with named columns while the local sheet has rows 0-19 with Column0..10). open-grand-company gc_rules is the single rule set.

Fixes applied: REVIEW listed no must-fix; patch re-verified at f61df076 and left byte-identical. Integrator notes from REVIEW are carried in FINAL/HOOKS.md (rulesDir indirection, unset list, CRLF note for event_flow.py).

Files the patch adds (5, all new):
- data/original-client/e27-sys-grand-company/build_gc_shop.py
- data/original-client/e27-sys-grand-company/gc-shop.json (36 categories, 911 entries, 622 distinct items)
- data/original-client/e27-sys-grand-company/register.json
- work/original-client-run/e27_grand_company_wire.py
- work/original-client-run/test_e27_grand_company_wire.py
Prerequisite: work/e27/lanes/open-grand-company/open-grand-company-0001.patch (gc_rules.py, gc-table.json, checker). Without it the test prints SKIP for the rule part and exits 0.

Hooks the integrator must add: 2 front hooks in event_flow.py (F1 import before the "constants" divider, F2 inside the quest-result handler after `self.mirror.completed.add(q)`); event_flow.py is CRLF. No host hook. Add OF_E27_GC and OF_E27_GC_SEAL_SLOTS to the unset list of work/e14/run-suites.sh.
Switch: OF_E27_GC=1 (default off, read per call). OF_E27_GC_SEAL_SLOTS=s1,s2,s3 only for the live slot measurement; unset = no packet.

Playable after integration: 0. The only effect when on is a dry-run enlistment note/ledger for quests 66219/66220/66221 (the three 入隊 quests); the seal packet is off, there is no shop window and no GrandCompanyInfo.
Capability / live measurement still needed: (1) container-2000 slot of the seal items 20/21/22 (send 298/835 with slots 1-3 and read the currency window); (2) TC 7.3 opcode of GrandCompanyInfo; (3) GC shop window event handler 0x16 (GCShop 1441793-1441795) scene trace; (4) host persisted GC field. Owner decisions pending: promotion basis (default closed), transfer (refused), enlistment effect.

Checks run (scratch tree = HEAD subset + data/docs read-only copies; open-grand-company patch and this patch applied with git apply, autocrlf off):
- git apply --check from repo root at f61df076: OK (this patch alone; the pair applies in scratch).
- test_e27_grand_company_wire.py: OK 28 checks. check_open_grand_company.py: OK 30 checks.
- Rebuild of gc-shop.json from the TC sheets with build_gc_shop.py: byte-identical to the shipped file. Independent check: all 857 entries whose item exists in items.json have the same name as items.json; 54 are non-equipment items not in items.json (REVIEW checked 17 against the sheet incl. 6017-6019 at 200 seals rank 1).
- Hooks F1/F2 inserted with CRLF into scratch event_flow.py: py_compile OK; test_event_flow.py 65 passed, 2 failed with the switch 0 and 1 (the same 2 fail without hooks: data/story is absent from the scratch tree, FileNotFoundError).
- Not run: .NET (no src change), any server/front, the game, run-suites.sh, web research.

Conflicts with other lanes: none by path or id. register.json "rulesDir" points at open-grand-company; its "inert" scan stays green only through that indirection (integrator accepts or rewords). open-chocobo / c5-sys-chocobo-companion should read the voucher price and rank from gc-shop.json (6017-6019 = 200 seals, rank 1). No other lane's register.json defines GCShop, seal items 20-22 or quests 66219-66221 handling.
