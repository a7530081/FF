# kit-MCH READY

Verdict: READY WITH HOOKS. 137/137 engineering checks pass on a clean scratch rebuild (hooks + data applied). Not client or human-play evidence.

Switch: `git apply work/e27/lanes/kit-MCH/kit-MCH.patch` then `python tools/e28/mch_install.py <repo-root>` (idempotent; copies the 4 loader files, adds the manifest line, applies 9 marked one-line hooks; exits non-zero if an anchor is missing). See HOOKS.md.

Unblocks: MCH (Lv30-100) as a loadable job with owned-by-level actions/traits/gauges, quest-gated actions, and automatic rotation at the 21 brackets (ST and AoE, opener/loop via spec lists); `tests/Reimagined.MchKit.Checks` as the legality gate; the MCH ability tables of lane c5-hw-jobs (`data/original-client/e27-hw-abilities/MCH.json`) are not duplicated.

Conflicts / merge notes:
- Same existing files as other lanes: `data/jobs/catalog-manifest.json`, `Casting.cs`, `Kit.cs`, `GameplayKeys.cs`, possibly `curated/auto-rotation-models.json` (rotation-PGL and other kit lanes hook the same files at different lines; no semantic overlap, hunks may need merging; hook markers are `E28 kit-MCH hook`).
- `blk-level-cap`: career cap 100 already in AddExperienceToTrack, engine level-50 caps elsewhere affect >50 play.
- `QuestCatalog.ClassJobIds` ends at NIN: quest mapping for ClassJob 31 still needed before the quests are playable.
- New gameplay keys added by this lane (12): consumesStatusStack, overheatedGcdSeconds, cooldownReduction, freeWithStatus, summonFromGauge, endsSummon, petPotencyScalesWithGauge, startsWildfire, wildfirePotencyPerHit, wildfireMaxHits, detonates, levelStatus. Grepped work/e27/lanes/kit-*, rotation-*, c5-* (md/patch/cs/py): no sibling lane uses any of these names at this time. All new C# members are prefixed `Machinist`.
- Ability ids use the `mch.` prefix, statuses are keyed by id/name; no overlap with other jobs.
