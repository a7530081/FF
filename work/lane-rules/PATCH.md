# lane-rules patch (engineering checks only; nothing here is client-verified)

Baseline: `baseline.sha256` (346 files, hashed from the live tree at copy time). Drift check at hand-over: none of the changed files differs in the live tree from its baseline hash.
Layout: `changed/` mirrors the live layout; copy over the live tree. `Casting.cs` belongs to the other agent: apply `Casting.cs.diff` (2 lines) rather than overwriting if that file moved.

## Changed / new files
### Engine (src/Reimagined.Combat)
- NEW `ActorStatusEffects.cs` - data-driven effect kinds: damageTakenMultiplier (applied to real hits), alwaysBlock+blockFraction (Bulwark), healthFloor (Holmgang), maxHealthMultiplier+healFractionOfMax (Thrill of Battle), freeNextSpell (Thin Air), gapCloser (+charges, Onslaught, honours terrain, `gap-closed` event: additive event kind), attackHealPotency / attackRestoreManaFraction (Assize).
- `EncounterEffects.cs`, `Enemies.cs` - hit mitigation uses the status factor; death clamp via health floor.
- `Healing.cs` - heal forecast honours the floor.
- `Kit.cs` - status-applied hook, max-HP sync each kit update, gap-closer bound restriction.
- `RoleRotation.cs` - planner: Holmgang counts as invulnerability, Bulwark/Raw Intuition as mitigation (`mitigationTier`), Thrill rule `tank.thrill`, gap-close rule `tank.gap-close`, burst weave excludes gap closers unless charges full, healer Thin Air, party weave (Asylum / Temperance / Assize).
- `Casting.cs` (OTHER AGENT'S FILE) - two one-line hooks, see `Casting.cs.diff`: `FreeNextSpell` in `ManaCost`; `AfterAttackResolved` after `ConsumeStacks`.
### Runs
- `GameplayKeys.cs` - registered gapCloser, gapCloserStopMeters, attackHealPotency, attackRestoreManaFraction, mitigationTier.
- `Catalog.cs` - `JobDefinition.CompanionWeaponId` (+ `CompanionWeapon` = starter ?? companion weapon). Additive.
- `Companions.cs` - candidates include classes with a CompanionWeaponId (ROG); a base class of another role is offered after the same-role ones when its advanced job of the slot role is available at the level (ACN -> SCH in the healer slot); the advanced job is chosen by slot role.
- `RunService.cs` - companion weapon migration and recruit setup use `CompanionWeapon`.
### Data (data/jobs)
- `job-promotions.json` - war.equilibrium, war.upheaval, war.raw_intuition, whm.tetragrammaton, whm.asylum, whm.temperance, whm.assize (pending/legacy-blocked-additions) plus war.onslaught, whm.thin_air; WAR/WHM required and allowed lists.
- `marauder-starter.json` - mrd.holmgang, mrd.thrill_of_battle. `gladiator-starter.json` - pld.bulwark (blockFraction 0.15 = implementation_choice, consistent with Sheltron 0.85).
- `rogue-starter.json` - ROG `companionWeaponId` item.7952.
- `curated/{war,mrd,whm,pld}.json` - dispositions tactical / draft entries for 7387, 7386; `curated/{mrd,war,gla,pld,whm,cnj}.kit.json` - thresholds (thrillBelowFraction 0.6, thinAirMinCost 1000, partyMitigationWindowSeconds 5, partyMitigationBelowFraction 0.6, assizeAverageFraction 0.85; all implementation_choice).
### Tests / goldens
- NEW `tests/Reimagined.Combat.Checks/EngineEffectChecks.cs` (9 checks), registered in `Program.cs`.
- `tests/Reimagined.JobEngine.Checks/Program.cs` - `companions_can_be_rogue_and_scholar_with_a_visible_weapon`.
- `tests/Reimagined.JobSim/roles-golden.txt`, `starters-golden.txt` rebaselined.
- NEW `work/engine_jobs/golden.txt` - regenerated legacy golden (6 MB; the live tree had none at baseline).

## Results (engineering checks)
| suite | before | after |
|---|---|---|
| Combat.Checks | 104 pass / 0 fail | 113 / 0 |
| Runs.Checks | 37 / 0 | 37 / 0 |
| JobEngine.Checks | 54 / 0 | 55 / 0 |
| JobSim rotation golden | match | match (unchanged) |
| JobSim roles golden | match | rebaselined: 1 of 26 scenarios changed (healer regen timing/heal totals) |
| JobSim starters golden | match | rebaselined: 10 differing lines in the SCH and tank scenarios (SCH Physick->Ruin once healing is not needed; Rampart timing) |
| legacy golden | 736 scenarios | 736 (same keys); 239 changed: 174 loadout-line only, 65 behavioural, 497 identical |
Baseline Combat first read 100 because the territory collision pack was missing in the copy; with it, 104/0.
Legacy golden behavioural changes by job: ARC, BRD, MRD, THM, WAR (party shape, 5 each), BLM (3 builds x 5), CNJ (5), WHM (20: pack, pack-moving, party). Cause: the 11 newly supported ids enter the kits (whm.assize/asylum in WHM use, which displaces holy/cure; war/mrd gain mitigation actions) and the real damage-taken multiplier now changes hits; the other jobs shift by RNG/timing through shared party scenarios. Full text: `golden-diff-summary.txt`.
Legacy goldens have no kits, so the kit planner changes do not affect them (golden identical between stage 4 and stage 5).

## Not modelled / open
- Raw Intuition on-hit heal, Holmgang's enemy-bind part, Temperance's +20% healing: not modelled.
- Quests 66134, 66132, 67261, 67256, 67258, 67259 are not in the quest chain: `requiredQuestId` omitted for those abilities.
- `gatesAbilityIds` of quest 65855 not updated for Thrill of Battle.
- ROG weapon item.7952 (TC item, name verbatim in project nativeItems) is an adoption: no TC link from ROG to it (quest-rewards.json lists it as the fixed reward of quest 65638). Starter ids 1680, 1819, 2142 already exist in the equipment table.
- Server and JobQuests.Checks were not run. Part D (movement chain) not started.
- Incident: a robocopy variable collision created stray recursive `src\...\src` directories in the live Combat and Runs folders; they were removed and the live listings verified clean.
