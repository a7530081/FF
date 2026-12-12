# kit-GNB REVIEW (read-only, 2026-12-13)

Verdict: integrate-after-fix (minor).

## Checked
- `git apply --check kit-GNB.patch` from repo root: OK. 10 `--- /dev/null` entries, 0 `--- a/` entries: new files only; edits no existing file.
- Inert: C# hooks H1-H4 are listed in HOOKS.md only (not in the patch); the catalog line D1/D2 is a manual install, so nothing is registered until the integrator hooks it. HOOKS.md itself admits that without H1-H4 the kit loads but behaves wrongly, so apply D1/D2 and H1-H4 together.
- Absolute user paths: grep for drive letters, /Users/ and the account name in the patch gave 0 hits.
- Sheet match: all 43 catalog abilities (sourceActionIds) match data/jobs/generated/gnb/actions.json on name and unlock level (0 diffs). Spot-check of 12: Fated Circle 16163 (Lv72, 300, 2.5 s), Rampart 7531 (Lv8, 90 s), Demon Slaughter 16149 (Lv40, 100), Danger Zone 16144 (Lv18, 250, 30 s), Sonic Break 16153 (Lv54, 300), Aurora 16151 (Lv45, 60 s), Camouflage 16140 (Lv6, 90 s), Heart of Light 16160 (Lv64, 90 s), No Mercy 16138 (Lv2, 60 s), Reign of Beasts 36937 (Lv100, 1000, cost status 3840), Burst Strike 16162 (Lv30, cost 1 cartridge), Low Blow 7540 (Lv12, 25 s): all match.
- Web-informed parts: rotation order is labelled INFERRED and web-informed in STATUS.md, citing data/jobs/rotations/gnb.json sources S2-S4. Sheet-vs-web conflicts (Double Down cost 1 vs 2, duplicate status ids) are listed under OPEN. Engine-only values (radius 5, shield multipliers, 30 s windows) are labelled.
- Nothing invented: hidden gnb_chain_* statuses are declared engine-internal with sourceStatusId 0. The Brutal Shell shield scale is flagged unverified.
- Tests assert: the checker has K1-K9 assertions, uses PASS/FAIL, and counts failures. It was run only by the lane (76/76 on its scratch copy); I did not rerun it.
- STATUS honest: it says engineering only, with no client or human-play evidence.

## Fix before integrating
1. Burst Strike (16162) has potency 380 at Lv30-93 but 460 at Lv94-100 in the sheet. The catalog and kit hold a single `potency` key, with no visible per-level bracket. Confirm that the loader's E-value path reads the level-94 bracket, or add the bracket. Same for any other action with multiple potency brackets.
2. Land the hooks H1-H4 and the data install D1/D2 as one change. Re-run the checker with GNB_KIT_INSTALLED=1 afterwards.

## Notes
- results-all-levels.json is a result artifact, not part of the patch. The lane's own 76/76 PASS claim is not independently verified here.
- Real-client display of ready statuses and the Continuation button is unverified (stated in OPEN).
