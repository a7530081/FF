# kit-RPR hooks (integrator)

Patch: `rpr-kit.patch` (new files only; `git apply --check` from the repo root passes). After applying it, run in this order:

1. Eight one-line engine hooks (exact insertion after an anchor line, idempotent, keeps line endings; `--check` verifies only):
   `python -I -B -X utf8 tools/e28-kit-rpr/apply_hooks.py <repo-root>`
   - `src/Reimagined.Runs/GameplayKeys.cs`, after `["damageReduction"] = Kind.Behaviour, ["mitigationDurationMultiplier"] = Kind.Behaviour,`:
     `["statusPotencyBonus"] = Kind.Parameter, ["gaugePotencyScale"] = Kind.Parameter, ["transitionStatus"] = Kind.Parameter, ["removesStatuses"] = Kind.Parameter, ["boundGauges"] = Kind.Parameter, ["fillGauges"] = Kind.Parameter,`
   - `src/Reimagined.Combat/Casting.cs`, after the `potencyPerRank` line: `potency += ReaperPotencyBonus(actor, ability);`
   - `Casting.cs`, after `var taken = EnemyTakenMultiplier(target);`: `taken *= OwnTargetMultiplier(actor, target);`
   - `Casting.cs`, after `AfterAttackResolved(actor, ability, enemy, cast.Id);`: `ReaperAfterHit(actor, ability, targets, cast.Id);`
   - `src/Reimagined.Combat/Kit.cs`, after the `consumesStatus` removal line in GaugeTransactions: `ReaperTransactions(actor, ability);`
   - `Kit.cs`, after `GenerateGauges(actor);` in UpdateKit: `ExpireBoundGauges(actor);`
   - `Kit.cs`, after `if (id.Length == 0) continue;` in ApplyStatuses: `if (!StatusLevelWindow(actor, definition)) continue;`
   - `Kit.cs`, first line inside the `if (target == "target" && enemy is { Attackable: true })` block: `until = ExtendTargetUntil(actor, enemy, id, definition, until);`
   Every hook line ends with `// E28 kit-RPR hook`. All methods live in the new `src/Reimagined.Combat/ReaperGauges.cs` (partial `CombatWorld`); with no RPR ability owned each is a no-op (a key lookup that finds nothing).
2. Data install (copies `data/jobs/e28-kits/RPR/{curated,strategies,spec-rotations}/rpr*.json` next to the other jobs, adds `e28-kits/RPR/rpr-kit.json` to `data/jobs/catalog-manifest.json` `files`; idempotent):
   `python -I -B -X utf8 tools/e28-kit-rpr/install_rpr_kit.py <repo-root>`
   (`tools/e28-kit-rpr/build_rpr_kit.py <repo-root>` regenerates the four data files from `data/jobs/generated/rpr/actions.json`.)
3. Checks: `dotnet run --project tests/Reimagined.RprKit.Checks -- <repo-root> [result.json]` (env `RPR_SECONDS`, `RPR_LEVELS`); expects `RPR KIT 60/60`.
4. Not hooked (OPEN, listed in STATUS): the job unlock flow (`jobquest.69609` + `RunService.UnlockJob("RPR")`) and the Career start level 70 are done by the host; the check does it with `GrantCareerExperience` on PGL first.

Conflicts: the hooks touch Casting.cs / Kit.cs / GameplayKeys.cs at three distinct anchor lines; any other lane that inserts a line at the same anchors must be ordered after this one (apply_hooks fails loudly on a moved anchor).
