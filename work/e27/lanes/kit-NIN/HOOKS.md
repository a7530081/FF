# HOOKS: lane kit-NIN (ROG 雙劍士 1-50 / NIN 忍者 30-100)

`kit-NIN.patch` adds **new files only**. Nothing changes behaviour until the steps below run.
Apply the patch from the repo root with `git apply work/e27/lanes/kit-NIN/kit-NIN.patch`.

## C. Engine hooks (3 lines, all required together with D)

The data in D uses eight new gameplay keys. JobData refuses unknown keys (E-handler), so **D without C3 refuses to load**.

- **C1, `src/Reimagined.Combat/Casting.cs`, `ResolveCast`.**
  - Directly after `            potency = Value(actor, ability, "positionalPotency", potency);` (the body of the `if (... PositionalMet ...)` line).
  - Insert at 8-space indent:
    `        potency = NinjaPotency(actor, ability, potency);   // E28 kit-NIN hook (NinjaGauges.cs)`
- **C2, `src/Reimagined.Combat/Kit.cs`, `GaugeTransactions`.**
  - Directly after `        foreach (var (id, amount) in GaugeMap(ability, "gaugeGain")) AddGauge(actor, id, amount);`
  - Insert:
    `        NinjaGaugeTransactions(actor, ability, combo);   // E28 kit-NIN hook (NinjaGauges.cs)`
- **C3, `src/Reimagined.Runs/GameplayKeys.cs`.**
  - Directly after the row `        ["damageReduction"] = Kind.Behaviour, ["mitigationDurationMultiplier"] = Kind.Behaviour,`
  - Insert:
    `        ["spendGaugeForPotency"] = Kind.Parameter, ["potencyMultiplierWithStatus"] = Kind.Parameter, ["potencyInStatus"] = Kind.Parameter, ["potencyInStatusId"] = Kind.Parameter, ["potencyInStatusFromLevel"] = Kind.Parameter, ["comboGaugeGainByLevel"] = Kind.Parameter, ["gaugeGainFromLevel"] = Kind.Parameter, ["clearsGauge"] = Kind.Parameter,   // E28 kit-NIN (NinjaGauges.cs)`

C1-C3 are no-ops for every ability without these keys. `NinjaGauges.cs` compiles without the hooks, because nothing calls it.

## D. Data hooks (one copy each; run from the repo root, after C)

These copies overwrite existing files with supersets. Every existing id is kept: `rog.*`, `nin.assassinate`, `melee.*`, the builds and the dispositions.

- D1 `cp data/jobs/e28-kits/NIN/overlay/rogue-starter.json data/jobs/rogue-starter.json`
- D2 `cp data/jobs/e28-kits/NIN/overlay/curated/rog.json data/jobs/curated/rog.json`
- D3 `cp data/jobs/e28-kits/NIN/overlay/curated/nin.json data/jobs/curated/nin.json`
- D4 `cp data/jobs/e28-kits/NIN/overlay/curated/rog.kit.json data/jobs/curated/rog.kit.json`
- D5 `cp data/jobs/e28-kits/NIN/overlay/curated/nin.kit.json data/jobs/curated/nin.kit.json`
- D6 `cp data/jobs/e28-kits/NIN/overlay/spec-rotations/rog.json data/jobs/spec-rotations/rog.json`
- D7 `cp data/jobs/e28-kits/NIN/overlay/spec-rotations/nin.json data/jobs/spec-rotations/nin.json`

`catalog-manifest.json` needs no change, because `rogue-starter.json` keeps its name.

## After C + D

- **E1. Regenerate the JobSim starters golden.** Run `Reimagined.JobSim starters <repo> --update`. Only `## NIN L50 dummy` and `## NIN L50 pack` change, both measured. The cause is TC Trait 584 (Lv45, 戰技 GCD -15 %), so the E21 planner now runs a 2.125 s GCD and the section has 61 lines instead of 52. No other section changes.
- **E2. Keep `tools/job_audit/spec_rotations.py` from overwriting `spec-rotations/{rog,nin}.json`.** That script regenerates them from `work/lane-rotations/derive`. Either add ROG/NIN to its skip list or rerun D6/D7 after it. kit-PLD has the same conflict.
- **E3. Rerun `evidence/jobs/spec-rotation-coverage.json`** if it is kept. Its ROG/NIN rows change.
- **E4. Lane checker.** Run `dotnet run --project tests/Reimagined.NinKit.Checks -- <repo>`.
  - It applies D1-D7 itself in a temp copy, so it runs before or after D.
  - It needs C. Without C it prints `HOOKS MISSING` and exits 2.
  - Optional environment variables: `NIN_KIT_SECONDS` (default 90) and `NIN_KIT_ONLY=NIN70x1`.

## Revert

- `git checkout` the 3 hooked source files and the 7 data files.
- Then delete `data/jobs/e28-kits/NIN`, `src/Reimagined.Combat/NinjaGauges.cs` and `tests/Reimagined.NinKit.Checks`.
