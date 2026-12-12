# HOOKS: lane kit-PLD (騎士 PLD, Lv1-100 kit)

The patch adds NEW files only. Nothing is active until the integrator does the steps below; each step is independent of the lane's own checks.
Everything is one command per step. Order: 1, then 2 (data), then 3 (hooks, optional).

## 1. Apply the patch
`git apply work/e27/lanes/kit-PLD/FINAL/kit-PLD.patch` (repo root). New files: `data/jobs/e28-kits/PLD/*`, `src/Reimagined.Combat/PaladinKit.cs`, `src/Reimagined.Runs/SupersededAbilities.cs`,
`tests/Reimagined.KitPld.Checks/*`, `tools/e28_kits/{apply_pld_hooks.py,build_kit_pld.py}`. Both C# files compile with no hook (nothing calls them).

## 2. Data overlay (writes existing files; 5 steps, one command)
`dotnet run --project tests/Reimagined.KitPld.Checks -- <repo root> --apply`

It edits, and only these:
1. `data/jobs/catalog-manifest.json`: appends `"e28-kits/PLD/catalog.json"` (21 new abilities, new ids only; `pld.*`).
2. `data/jobs/gladiator-starter.json`: PLD job gets `allowedSkillIds` += the new active abilities, `requiredRoleAbilityIds` += the new tactical ones,
   `manaPerThreeSeconds: 200` (INFERRED: the project value of the other starting classes; PLD has none today, so MP would never regenerate);
   patches to existing abilities: `e28` extension objects (supersede, MP restore) on `gla.rage_of_halone`, `pld.spirits_within`, `pld.sheltron`, `gla.sentinel`,
   `gla.riot_blade`, `pld.prominence`; `pld.prominence` gets `comboApplyStatus` 神聖魔法效果提高 (0 s, the trait raises it to 30 s at Lv72);
   `gla.fight_or_flight` gets a second `applyStatus` 瀝血劍預備 (0 s; trait 665 raises it to 30 s at Lv54); `gla.circle_of_scorn` gets its 持續傷害 (30 x 15 s, sheet text).
3. `data/jobs/curated/pld.kit.json`: `projectAbilities` (pool false) for every new active ability (loader rule E-pool-undeclared), 17 `levelBindings` (sheet potency tables by level), 18 `traits`.
4. `data/jobs/spec-rotations/pld.json`: replaced by `e28-kits/PLD/spec-rotations.json` (22 brackets, Lv1-100). **Conflict:** the generated file says "do not edit by hand" and is rewritten by
   `tools/job_audit/spec_rotations.py`; see READY.md. Either keep this file as the PLD special case in the generator or run the apply step after the generator.
5. Nothing else (no curated `pld.json` change: the dispositions already list every sheet action).

## 3. Engine hooks (5 one-line sites; without them the data still loads and the legality checks pass, but the PLD-specific mechanics below do not act)
`python -I -B -X utf8 tools/e28_kits/apply_pld_hooks.py <repo root>` (idempotent; keeps CRLF or LF). The exact edits:

| # | file | edit | what it buys |
|---|---|---|---|
| 1a | `src/Reimagined.Combat/Planning.cs` | `NaturallyInstant`: drop `static` (it needs `Tick`) | |
| 1b | same line, end of the expression | `\|\| PaladinKit.InstantWithStatus(actor, ability, Tick)` | 聖靈 / 聖環 instant under 神聖魔法效果提高 or 安魂祈禱 |
| 2 | `src/Reimagined.Combat/Casting.cs` in `ManaCost`, after `var cost = Gameplay.Number(ability, "manaCost", 0);` | `cost = PaladinKit.ManaCostAt(actor, ability, cost);` | trait 207: spell MP -50% from Lv64 (sheet cost 2000 -> 1000) |
| 3 | `Casting.cs` `ResolveCast`, after the `potencyPerRank` line | `var pldStatus = PldStatusSnapshot(actor, ability); potency = PaladinKit.StatusPotency(actor, ability, potency, Tick);` | status potency (聖靈 400/600, 悔罪 chain +500) |
| 4 | `Casting.cs` `ResolveCast`, after `AfterAttackResolved(actor, ability, enemy, cast.Id);` | `PldAfterResolve(actor, ability, comboMet, cast.Id, pldStatus);` | stack spending, MP restore on combo, self heal |
| 5 | `src/Reimagined.Runs/RunService.cs` `PermanentlyEligible` (static) | `&& !SupersededAbilities.IsSuperseded(ability, level)` | 戰女神之怒 -> 王權劍 (60), 盾陣 -> 聖盾陣 (82), 深奧之靈 -> 償贖劍 (86), 預警 -> 極致防禦 (92), 安魂祈禱 -> 絕對統治 (96) |

Hook 5 also needs nothing else: `ReconcileGrantedAbilities` calls the same static method, so a superseded role ability (盾陣, 預警) is not re-granted.
Switch: none. Revert by `git checkout` of the 3 hooked files and the 4 data files (the overlay is deterministic: running `--apply` again on a clean tree gives the same bytes).

## 4. After the data overlay
- Rerun `tools/job_audit/spec_rotations.py` only if it is changed to skip PLD (otherwise it overwrites step 4).
- Rerun `tests/Reimagined.JobSim` golden for PLD/GLA starter sections (the spec and the PLD kit changed).
- Rerun `tools/suite` route_rotation for GLA/PLD at Lv1/10/20/30/50 and add 60/70/80/90/100 once the level cap (blk-level-cap) allows careers above 50.

## 5. Notes
- `--apply` is idempotent (every append is guarded by id). It re-serialises `catalog-manifest.json`, `gladiator-starter.json` and `curated/pld.kit.json` with indented JSON, so expect a formatting diff on first run.
- The spec has 22 brackets; the 64-65/66-67 and 84-85/86-89 splits exist because 干預 (Lv66) and 償贖劍 (Lv86, replacing 深奧之靈) unlock inside what would otherwise be one bracket. 聖盾陣 (82) and 極致防禦 (92) are tactical and need no spec entry.
