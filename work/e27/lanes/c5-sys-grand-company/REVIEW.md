# Review: c5-sys-grand-company
Verdict: integrate (after open-grand-company-0001.patch, which is its declared dependency and is itself "integrate").

- `git apply --check` from the repo root: OK, 5 NEW files. Applied in scratch: content equals stage/ (line endings only differ). Targets do not exist in the tree yet.
- File placement: 3 files in the lane's own data folder data/original-client/e27-sys-grand-company/; 2 in work/original-client-run/ (front adapter + test), same pattern as the wire-teleport lane. No existing file is edited; the 2 event_flow.py hooks are in HOOKS.md for the integrator.
- Inert/default-off: register.json defaultEnabled false; every hook checks `on()` (OF_E27_GC=1), and nothing is imported or read at module import. The test checks this, including a run with an empty REPO_ROOT. Seal packet stays off unless OF_E27_GC_SEAL_SLOTS is set. Integration order matters: F1 is an unconditional import, so apply the patch before adding the hook.
- Paths/private data: the only absolute path is the read-only TC install path, in the builder and in gc-shop.json "sources" (same as existing data/jobs/*.json). No user paths, credentials or personal data.
- Network/process: none in the adapter. The test starts one child process (`sys.executable -c`) to check import with an empty REPO_ROOT. It opens no sockets.
- Names/values spot-check (re-read with local_excel + read_subrow_sheet): 17 GCScripShopItem entries, for example 密林魔導書 2970/6, 提督的肖像畫 19150/9, 堅鋼投斧, 演技教材・立正 40000/9, 甲兵棉甲, 碧海衣櫥, 皮革蠟油, 黃沙陸行鳥裝甲, 碧海指虎, 牙曹短袖罩衣, 鬥曹根杖, 甲兵皮甲, 黃沙士兵服, 大甲士短劍, and the vouchers 黑渦團/雙蛇黨/不滅隊陸行鳥券 6017-6019 at 200 seals, rank 1. Name, seals, item and rank all match the sheet. Seal items 20-22 黑渦團/雙蛇黨/不滅隊軍票 and GrandCompany names match. All 36 categories match GCScripShopCategory, and the 911-entry count matches the sheet.
- One rule set: membership, seal cap and enlistment come from open-grand-company gc_rules (new_state/enlist/add_seals/ENLIST_QUESTS exist in that patch). This lane adds only the shop list and the purchase check. Codex company.py is not copied, and the reasons STATUS gives (shared `used` set, costs passed in by the caller) are confirmed in company.py.
- No multi-human features. The test asserts concrete values: names, costs, rank gate, other-company refusal, and the 835 bytes against the inventory_packets builder.
- STATUS.md is honest: INFERRED/OPEN/REFERENCE are labelled, the seal slot is unknown so no packet is sent, promotion stays closed, nothing claims client behaviour, and the not-run items are listed.

Notes for the integrator (not blockers):
1. The rulesDir indirection keeps open-grand-company's literal "inert" scan green while the front can still load the rules. Decide whether to accept this or reword that check (STATUS already flags it).
2. Add OF_E27_GC and OF_E27_GC_SEAL_SLOTS to the suite runner's unset list (HOOKS.md).
3. test_e27_grand_company_wire.py is picked up by the shared test_*.py glob. Without the dependency it prints SKIP and exits 0.
