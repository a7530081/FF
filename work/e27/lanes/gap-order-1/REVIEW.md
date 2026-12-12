# REVIEW gap-order-1 (read-only review, 2026-12-12)

Verdict: INTEGRATE.

- `git apply --check` passes. The patch adds 5 new files, all under `data/original-client/quests/e27-gap-order-1/`. The data folder is not recursive-globbed by the loaders I saw (`StoryQuests` uses `*.json` on its own directory). The two definitions carry `enabled:false`, so the lane is inert until registered.
- No private data. The only absolute path is the read-only TC install path `D:/Download/FINAL FANTASY XIV TC/...` in the checker, which is acceptable under the project convention.
- Checked: all 14 analysed quest names match the Quest sheet and `definitions-e25d.json`. Issuer and receiver names for the 11 I printed match ENpcResident (65749, 65902, 65965, 66005, 66236, 66323 and the later ones up to the 66391 crash).
- All 150 order-dp rows were checked against ENpcResident. Names match for every named actor. The unnamed actors in 66005, 66391, 66540, 66888 and 69408 are blank in the sheet and null in the register, which agrees.
- All 215 `headScene` and Sapphire scene ids exist in `data/story/scenes/<id>.json`.
- The checker asserts content (`needs` has/lacks pins, key-invariant, name against sheet, register freshness, 6 unit tests). I did not run the checker, the tests or any suite.
- STATUS.md is honest: static only, labels the results MEASURED/INFERRED/OPEN, and claims no client behaviour. The corrections to existing head scenes rest on Sapphire (reference tier), and STATUS says so.
- Not checked: no BNpcName kill targets (the lane has no kill targets), and the INFERRED scene pairs (65965 scene 7, 66236 scene 2) were not independently re-derived.

Minor, not blocking: the checker hard-codes the TC install path, so it fails without `--no-sheets` on a machine without that path.
