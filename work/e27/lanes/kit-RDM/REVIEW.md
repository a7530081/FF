# kit-RDM review (read-only, 2026-12-13)

Verdict: integrate (install data + hooks together; keep only one of kit-GNB H1 / RDM H4).

Checked
- `git apply --check kit-RDM.patch` OK. 11 diffs, all `new file`; no existing file touched.
- Inert until hooked: the only C# is `RedMageKit.cs` (`Rdm*` members); the manifest entry is not in the patch (D1 is manual). READY.md correctly warns that the data fails to load without the hooks.
- No absolute user paths (D:\, C:\, /Users) in stage/ or the patch.
- Sheet spot-check (47 of 47 sourceActionIds against data/jobs/generated/rdm/actions.json): name and unlock level match on all. Cast and recast match on all spot rows (Riposte 7504, Enchanted Riposte 7527, Verthunder 7505, Fleche 7517, Contre Sixte 7519 recast 45, Embolden 7520 recast 120, Manafication 7521 recast 120, Swiftcast 7561 recast 60, Verflare 7525 Lv68, Grand Impact 37006 from the supplement). Catalog potency is the first-bracket value (for example 7527 is 220 and the sheet has 220/280/340 by level; 7505 is 300 and the sheet goes to 360 at Lv62). Level-scaled values are carried in the kit's bracket tables, and the checker verifies them against sheet text.
- Web-informed parts are labelled: STATUS INFERRED/OPEN lists gauge cap 100, status 1249 as Dualcast, Manafication stack counts, and rotation order from the existing rotations/rdm.json (S4-S6 sources).
- Nothing invented without a label: 37006 is missing from generated/rdm and is covered by sheet-supplement.json with its source stated.
- Tests assert: Program.cs checks gauge deltas, ownership by level, rule chains and cooldown windows against sheet-text literals, and exits 1 on failure. check-result.json shows 124/124 passed. Mutation check is claimed. I did not rerun (read-only brief).
- STATUS is honest: engineering-checked only, OPEN list of 8 gaps (opener, imbalance penalty, magic-only buffs, shapes, Vercure/Verraise unplanned, Acceleration at two NaturallyInstant call sites, no moving case, no client check).

Notes for the integrator
- Base potencies in the catalog are not the Lv100 values. Do not read them as sheet mismatches.
- The Kit.cs H4 line duplicates kit-GNB H1; apply_hooks.py already skips it when present.
- Known gaps (no moving case, Acceleration at client-walking test) mean a human-played RDM may see refused casts; AI use is the tested path.
- RDM quests 68112/68118/68123 are not in playable.json, so the interim quest-lock rule applies (both states pass).
