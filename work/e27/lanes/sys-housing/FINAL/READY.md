# READY: sys-housing

Verdict: ready (inert Python rules library; zero playable content by itself)
Codex version chosen: YES, work/codex/takeover2/sys-housing/proposal.patch. Reason: its 4 files are byte-for-byte equal (diff -r, after LF) to our corrected set, and it removes the stray root patch.diff that our housing.patch carried (the must-fix). So taking Codex's = ours minus patch.diff; it is also LF. FINAL patch is the regenerated copy of it against HEAD 26eea7f6.
Patch: FINAL/housing-final.patch. `git apply --check` from repo root: OK.

## Fix applied
- Stray repo-root patch.diff removed (REVIEW must-fix). Only the 4 files below remain.

## Files the patch adds (4, under tools/systems_pack/housing/)
housing_rules.py, test_housing_rules.py, register.json, ENTRY-SPEC.md. Nothing existing is edited.

## Hooks the integrator must add
None for this patch (no caller). Needed later (ENTRY-SPEC.md): housing-area territory loading, enter/exit scene reply (warp_warphousingenterhouse / exithouse), persistence slot, placement packets.
Switch: OF_HOUSING=1 (literal, default off). Same name as wire-housing's switch (that lane says it does not depend on this patch and covers warp only; this one covers the furniture/estate rules), so complementary, but only one switch owner at integration.

## Playable after integration
Quests 0, duties 0, items 0. Playable count: 0. Would later need: client-verified housing territory load and warp reply (wire-housing measures warps), decoded place/retrieve packets, persistence, furniture catalog/caps/prices (test ids 6601/6686 are labelled fixtures).

## Checks run (scratch, real apply, venv python -I -B -X utf8)
- test_housing_rules.py -> PASS. Both patches `git apply --check` OK at HEAD.
- TerritoryType rows 339/340/341/641/979 = s1h1, f1h1, w1h1, e1h1, r1h1 (housing levels) per TC sheet; data/story/scenes/system/warp_warphousingenterhouse.json and warp_warphousingexithouse.json exist. Doc cites inventory-packets:246 and travel-packets:72 match.
- Not re-verified: ENTRY-SPEC counts "HousingFurniture 1,609 non-zero rows / HousingYardObject 351" (raw sheet rows are 1,690 and 378; non-zero logic not re-run). Quoted from Codex, labelled as such in the spec.
- Not run: .NET, server, client.

## Conflicts
- wire-housing: same OF_HOUSING switch name, disjoint files and scope. No other lane defines tools/systems_pack/housing.
