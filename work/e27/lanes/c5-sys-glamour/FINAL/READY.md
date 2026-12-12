# c5-sys-glamour FINAL / READY (2026-12-12, HEAD f61df076)

Verdict: ready (default-off display plumbing plus data; no playable content, no rule)
Codex version chosen: none. No takeover2/c5-sys-glamour exists. solo-round1/glamour Dresser stays not adopted (reasons in STATUS: caller-supplied owned/compatible/dye_cost, ignores measured prism 21800, DyeCount, IsGlamorous; would be a second rule set). takeover2/open-glamour is a different lane (open-glamour dossier) and was not touched.

Fixes applied (REVIEW nits): register.json now points to data/original-client/e27-open-dye/dye-table.json and data/original-client/e27-open-glamour/glamour-dossier.json (their post-integration paths); STATUS "Ran" line has no per-user path. The patch was regenerated from a scratch apply; the only content change is those two register.json strings.

Files the patch adds (5, all new, LF):
- data/original-client/e27-sys-glamour/glamour-items.json
- data/original-client/e27-sys-glamour/register.json
- work/original-client-run/e27_glamour_build.py
- work/original-client-run/e27_glamour_wire.py
- work/original-client-run/e27_glamour_test.py

Hooks the integrator must add: 7 one-line hooks in FINAL/HOOKS.md (I1-I4 inventory_flow.py LF, B1-B3 bridge_front.py CRLF). Anchors verified unique at f61df076; no other lane hooks them. Also add OF_E27_GLAMOUR to the unset list of work/e14/run-suites.sh.
Switch: OF_E27_GLAMOUR=1 (default off). Even on, output changes only when a slot/equipped dict carries glamour/stains keys (none does) or the labelled TEST AID `glamtest` is used.

Playable after integration: 0 quests/duties/items. (Display fields for 416/835/420 and a test aid only; no cast/dye/dispel request is decoded, no persistence field.)
Capability / live measurement still needed: (1) `glamtest 3 <body id> 5 101` with hooks and switch on: does the model/tooltip show the projected item and dye; (2) record the client opcodes for cast / dye / 驅幻晶 / plates at a placed 投影台 (EObj 2009439, not placed per open-glamour); (3) persistence fields (ItemStack/SlotChange/EquippedModel) are a writer decision. Owner decision pending: item-on-item projection with 幻象棱晶 (default) vs the legacy wardrobe ApplyAppearance.

Checks run (scratch tree = git archive HEAD subset + FINAL patch applied with autocrlf off; venv python -I -B -X utf8; nothing run in the main tree):
- git apply --check from repo root: OK.
- e27_glamour_test.py with TC_EXD set: 46 ok, 0 failed (includes the byte-identity-when-off checks, hook application on a temp copy of inventory_flow.py, and the full rebuild compare of glamour-items.json against the TC Item sheet).
- test_inventory_flow.py 51/51, test_inventory_packets.py 57/57 (HEAD files, hooks not in the main tree).
- Hook anchors counted once each in the current working tree (inventory_flow.py, bridge_front.py).
- Names: 19-row spot-check by REVIEW (Name/DyeCount/IsGlamorous/ItemGlamour); I re-ran the whole-table rebuild compare (identical), constants 21800 幻象棱晶 / 7621 驅幻晶 / 7671 純淨棱晶 are rebuilt from the sheet.
- Not run: .NET (no src change), any server/front, the game, run-suites.sh.

Conflicts with other lanes: none. No other lane patch adds these 5 paths; register.json defines no quest/duty/item ids of its own (item ids are read from sheets), no other lane's register.json lists 21800/7621. Data lanes open-dye and open-glamour are referenced by path, not duplicated; apply them before relying on the references (not required for the patch to apply or the test to pass).
