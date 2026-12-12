# kit-PCT READY

Verdict: READY WITH HOOKS. 106/106 engineering checks pass on a fresh scratch rebuild (hooks + data applied), and the existing Combat (114/2 in both trees) and JobEngine checks are unchanged apart from 2 new passing PCT lines. Not client or human-play evidence.

Switch: `git apply work/e27/lanes/kit-PCT/kit-PCT.patch`, then `python tools/e28/pct_install.py <repo-root>`. The installer is idempotent: it copies the 4 loader files, adds the manifest line and inserts 10 marked one-line hooks. `--check` only verifies the anchors, which are all present exactly once in today's main tree. See HOOKS.md.

Unblocks:
- PCT 繪靈法師 as a loadable job, Lv1-100, with actions, traits and gauges owned by level.
- Automatic rotation for the player and AI companions at 18 merged brackets (ST and AoE lists plus oGCD; the opener and loop are the priority output). The brackets cover 1/5/10/14/15/25/30/35/45/50/60/70/80/86/90/92/96/100.
- `tests/Reimagined.PctKit.Checks` as the legality gate.
- A generic data-keyed status/canvas toolkit (`pct*` keys) that other caster kits could reuse.

Conflicts / merge notes:
- These existing files are also touched by other lanes:
  - `data/jobs/catalog-manifest.json`
  - `Kit.cs`: the GapCloserRestriction anchor is shared with DRG/VPR/WAR, and the TraitEffects gcdSeconds anchor with MCH.
  - `Casting.cs`, `RoleRotation.cs` (PlanDamageLoop line in PlanRole)
  - `GameplayKeys.cs`: the damageReduction line is shared with MCH.
  
  All PCT hooks are insert-only. Composition with kit-MCH is MEASURED in both install orders (build OK, MchKit 137/137, PctKit subset 19/19). With DRG/VPR/WAR and other lanes it is INFERRED from the insert-only design and not run.
- New gameplay keys (15, all `pct`-prefixed): pctForbidsStatus, pctRequiresStatuses, pctRequiresGauge, pctRequiresStacks, pctPaletteCost, pctSpendsStack, pctClearsStatuses, pctSetsGauge, pctLevelStatuses, pctHyperphantasia, pctInstantOutOfCombat, pctInstantWithStatus, pctPartyHeal, pctCastUtility, pctDashMeters. A grep of work/e27/lanes found no other lane using these names or the `Pct*` C# members.
- `QuestCatalog.ClassJobIds` ends at NIN, so ClassJob 42 / quest 70390 still need mapping before the unlock quest is playable. The `blk-level-cap` lane's level caps affect play above 50.
- Ability ids use the `pct.` prefix, and each PCT action is its own family (FullKit keeps only the highest rank of a family). The role actions use their own `pct.addle/sleep/lucid_dreaming/swiftcast/surecast` copies in the shared `caster.*` families.
