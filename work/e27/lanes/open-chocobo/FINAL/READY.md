# READY: open-chocobo (2026-12-12, checked at HEAD 147766fd and 26eea7f6)

Engineering checks only. Nothing was played in the client, and no server or game was started.

1. **Verdict: ready-data-only.** The lane adds inert data (`enabled:false`), a builder, a checker, an inert offer-gate module and negative tests. Nothing imports any of it. Apply it after open-grand-company (WAVE2 group 6).

2. **Codex version: merged** (work/codex/takeover2/open-chocobo/replacement.patch). Decision per item:
   - **porters.json `placementAudit`: taken from Codex.** I verified it against repo data:
     - 9 stands are referenced by transports/*.json.
     - 7 of those have a layout instance. 1179669 利姆薩・羅敏薩 (s1t2.json) and 1179650 格里達尼亞 (f1t1.json) have empty `instances`.
     - 8 have the ChocoboTaxiStand handler in npcs/<t>.json. 1179661 白銀市集 (1002295, w1f1.json) has none in npcs/140.json.
     - Our build.py now derives the audit (`placement_audit()`) instead of copying it. Its output porters.json is byte-identical to Codex's file.
     - A new check asserts 9/7/8 and both id lists.
   - **unlock-quests.json, buddy-sheets.json: ours, which are identical to Codex's** (cmp).
   - **register.json: ours, with updates.** It keeps `tools` (Codex had emptied it). It adds test_check.py, the `porterPlacement` note and `dependsOn` open-grand-company.
   - **build.py, check.py, gate.py: keep ours.** Codex dropped them over the 2 absolute paths and the 1 subprocess.
     - The paths are the read-only TC install, the same convention as other repo tools, and FFXIV_TC_EXD overrides them.
     - The subprocess runs only the local builder into a temp folder.
     - Without the tools the data cannot be regenerated or checked.

3. **Own review** (there was no REVIEW.md):
   - The patch applies cleanly. All files are new, inert and default-off. There is no network code.
   - Nothing is invented. The data is sheet rows plus repo joins, labelled MEASURED, DERIVED or INFERRED.
   - Spot-check against the TC sheets with tools/job_audit/local_excel.py, which is a different reader than the builder uses: 16 of 16 verbatim.
     - Quest: 66236 我的專屬陸行鳥（雙蛇黨）, 66237 （黑渦團）, 66238 （不滅隊）, 66698 可靠的搭檔, 67096 培育陸行鳥的秘訣.
     - ENpcResident: 沃爾賽勒 1000168, 辛格爾 1000136, 爾・阿夏 1003281, 弗雷蓋姆 1001027, 斯威夫特 1004576, 米米古恩 1001978.
     - Item: 6018 雙蛇黨陸行鳥券, 6017 黑渦團陸行鳥券, 6019 不滅隊陸行鳥券, 6001 陸行鳥笛.
     - BNpcName 221 護巢席茲.
   - Fixes applied:
     - (a) The Codex placement audit, as described above.
     - (b) Single grand company rule. `gate.can_offer` now takes `active_gc`, the membership from open-grand-company `gc_rules` state['active']. The enlistment-order derivation remains only as the fallback for this inert module. Its pairing 66219→2, 66220→1, 66221→3 equals gc_rules.ENLIST_QUESTS. A new check covers this.
     - (c) New `test_check.py` with 11 cases: 1 clean run including byte regeneration, plus 10 negative mutations. Each mutation must make check.py report its own named FAIL.

4. **Files the patch adds** (`FINAL/open-chocobo-FINAL.patch`, sha256 7dcdf9f438cad844975686d951e63db9310a7140537c46793dc73c3616ec65bb, LF, 8 new):
   - data/original-client/e27-open-chocobo/unlock-quests.json
   - data/original-client/e27-open-chocobo/porters.json
   - data/original-client/e27-open-chocobo/buddy-sheets.json
   - data/original-client/e27-open-chocobo/register.json (copy in FINAL/register.json)
   - tools/e27_open_chocobo/build.py
   - tools/e27_open_chocobo/check.py
   - tools/e27_open_chocobo/gate.py
   - tools/e27_open_chocobo/test_check.py

5. **Hooks: none now.** Future wiring:
   - The quest offer must call gate.can_offer with the gc_rules membership.
   - A ChocoboTaxiStand handler is needed. event_flow.py lists it as unserved.

6. **Switch: none.** All data is `enabled:false`.

7. **Playable after integration: 0.** Each quest's remaining needs:
   - **66236/66237/66238 我的專屬陸行鳥:**
     - GC membership and rank state (open-grand-company plus c5-sys-grand-company)
     - a GCShop voucher purchase: the GCShopItem sheet is absent locally, so price and rank are OPEN
     - hand-over of the RITEM voucher (eventItemId null in the scene map)
     - the chocobo naming dialog result packet
     - order-dp scenes 3/4/5 measured live
   - **66698 可靠的搭檔:**
     - a quest definition (it is not in the 521-quest set)
     - eobj-interact
     - companion summon packets (the c5-sys-chocobo-companion lane; SpawnWired=false)
     - BNpcName 221 placements
   - **67096 培育陸行鳥的秘訣:** eobj-interact, and 66698.
   - **Porters:** a ChocoboTaxiStand handler, the menu/result packet, the arrival point per stand, and the unlock condition. Of the 9 stands, 7 have an instance and 8 a handler, so none is usable today.
   - Mount 1 itself is already served through item 6001 (`travel unlock-mount 1`).

8. **Checks run** (fresh apply of the FINAL patch into an empty scratch git directory, autocrlf off; venv python -I -B -X utf8; E27_REPO = the repo):
   - `git apply --check` from the repo root: OK at both heads.
   - `check.py`: 32 PASS, ALL PASS, including byte-identical regeneration from the TC sheets.
   - `test_check.py`: 11 tests OK.
   - Cross-lane check: in scratch this FINAL patch was applied together with c5-sys-chocobo-companion FINAL. Its `e27_chocobo_companion_check.py` passes and reports "cross-checked with open-chocobo buddy-sheets.json". The BuddyAction command ids and BuddyRank exp agree. Its own TC re-read was skipped there because that scratch tree has no schema folder.
   - Not run: .NET (no C#), the game, any server, run-suites.

9. **Conflicts with other lanes:**
   - **c5-sys-chocobo-companion:** it reads this lane's buddy-sheets.json when present. The format is unchanged and the cross-check passes. That lane owns the companion rules; this lane holds the raw sheets and the porter data.
   - **open-grand-company:** it owns the GC rule set (gc_rules). This lane now defers to it (fix b). No id is defined twice: that lane's register lists 66219-21 enlistment hooks, and this lane registers no quest.
   - **Quest definitions** live in other lanes. This lane defines no quest; it only supplies evidence data and the gate, so no id is defined twice. Their definitions take precedence:
     - gap-order-1 FINAL holds a definition for 66236 (`e27-gap-order-1/66236.json`, enabled false, hand-over).
     - gap-unlock-1 FINAL holds 66237 (CLOSED, hand-over).
     - gap-order-3 and gap-order-6 list 66238 and 67096 as open inventory rows, with no definition file.
     - gap-unlock-2 lists 66236/66238/67096 as "covered by" open-chocobo and gap-order-1/3, which is consistent.
     - The integrator should pair the gap-order-1 / gap-unlock-1 definitions with this lane's `gate.can_offer` (GC / QuestLock / MountRequired) when the GC capability exists.
   - 66698 is defined by no lane.
   - Do not apply Codex's replacement.patch together with this one: both add the same 4 data paths.
