# kit-RPR READY

Verdict: READY for integration as an optional job (data + one C# file + 8 hook lines); engineering checks pass (`RPR KIT 60/60`, 57 sim cases at 24 levels, determinism, legality R1-R8, gauge rules G1-G6). Not client-verified.

Switch: the job is inert until `e28-kits/RPR/rpr-kit.json` is in `data/jobs/catalog-manifest.json` (install_rpr_kit.py adds it). Without the manifest line nothing loads; with it the RPR job appears behind `jobquest.69609` + `UnlockJob("RPR")` (PGL, LNC, ROG, etc. unaffected). Hooks are no-ops without RPR abilities (pure data-key lookups).

Unblocks: RPR as a playable and AI-companion job from Lv70 to 100 (single target and AoE auto rotation with Soul Reaver, Enshroud, Arcane Circle, Plentiful Harvest); the generic keys (statusPotencyBonus, gaugePotencyScale, transitionStatus, removesStatuses, fillGauges, boundGauges, gaugeOnDefeat, grantsSourceGauge, status level windows) are reusable by SAM/DRG/VPR kit lanes. A pattern for separate-ability follow-ups.

Conflicts / order:
- Touches `GameplayKeys.cs`, `Casting.cs`, `Kit.cs` at three anchor lines each (HOOKS.md); another lane adding a line at the same anchors must be applied after; apply_hooks.py fails loudly on a missing/duplicate anchor.
- The catalog id `RPR`, ability ids `rpr.*` and the status ids of the kit must not be reused by other lanes (c5-ew-jobs lists RPR quests 69609-69614 but defines no kit).
- `data/jobs/rotations/rpr.json` (research) has 24399/24400 swapped; do not copy from it.
- Not served yet: job unlock event, per-job start level, quest 69614 playable path (QuestLockInterim default treats it as satisfied on the route).
