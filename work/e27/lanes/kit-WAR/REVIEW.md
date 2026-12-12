# REVIEW kit-WAR (read-only; no suites, no game)
Verdict: integrate-after-fix (minor)

Checked
- git apply --check against current HEAD: OK. All 14 headers are new files (--- /dev/null), none modify existing files.
- Inert: hook anchors are present exactly once in HEAD (JobData.cs 24/38/53, Kit.cs 418/430, Casting.cs 300); none of the 6 `E28 kit-WAR hook` lines exist yet, so the switch OF_E28_KIT_WAR gates everything.
- No absolute user paths (grep for C:/D:/Users in the patch: none).
- Spot-check of 13 abilities against data/jobs/generated/war/actions.json (TC sheet export): name, source id, unlock level, recast all match (3549 Lv54, 3550 Lv60, 7389 Lv70/60 s, 16463 Lv72, 16465 Lv80, 25752 Lv86/30 s, 25753 Lv90, 36924 Lv96, 36925 Lv100, 7388 Lv68/90 s, 16464 Lv76/25 s, 25751 Lv82/25 s, 36923 Lv92/120 s). Potencies 520/180/200/660/150/700/700 match sheet text; traits 157 (Lv66), 218 (Lv70, quest 68440), 268 (Lv74) match traits.json.
- STATUS separates MEASURED / INFERRED / OPEN; engineering-only claim; web order (The Balance) labelled order-only; id 3901 labelled INFERRED. Test asserts real properties, with a negative control and 6 mutation checks reported.

Fix before integrating
1. 36925 Lv100 potency 780: the sheet export's Lv100 bracket text is mojibake, so 780 could not be confirmed from the local record. Re-verify it against the sheet or mark it OPEN.
2. 3901 is inferred by adjacency; confirm it from the Status sheet or leave it unresolved.
3. Hooks should be re-applied by the integrator, since HEAD is newer than d416723e, and the 6 test/hook marker counts re-run.
4. The AoE threshold of 3 and the x1.5 Inner Release multiplier remain labelled OPEN. This is acceptable, but keep the labels.
