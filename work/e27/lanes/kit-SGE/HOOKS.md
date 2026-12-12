# kit-SGE HOOKS (for the integrator; this lane edited nothing in the main tree except this folder)

Apply the patch first: `git apply work/e27/lanes/kit-SGE/kit-sge.patch` (new files only; `git apply --check` from the repo root passes).

## Tier A (no engine edit; loads and runs on HEAD plus the patch)

1. Copy four data files to the names `JobData.Apply` reads for an abbreviation (`sge`):
   - `data/jobs/e28-kits/SGE/curated/sge.json` -> `data/jobs/curated/sge.json`
   - `data/jobs/e28-kits/SGE/curated/sge.kit.json` -> `data/jobs/curated/sge.kit.json`
   - `data/jobs/e28-kits/SGE/strategies/sge.json` -> `data/jobs/strategies/sge.json`
   - `data/jobs/e28-kits/SGE/spec-rotations/sge.json` -> `data/jobs/spec-rotations/sge.json`
2. One line in `data/jobs/catalog-manifest.json` (end of `files`): `"e28-kits/SGE/sge-catalog.json"`
3. Nothing else. The job is `SGE` (promotionLevel 70, `requiredUnlocks: ["jobquest.69603"]`, no base class).

## Tier B (adds the Eukrasian DoT / Eukrasian Diagnosis / Eukrasian Prognosis and Addersting; needs four one-line hooks)

Use the `tier-b/` files in place of the Tier A ones in steps 1 and 2 (`data/jobs/e28-kits/SGE/tier-b/...`), then run once from the repo root:

`python tools/e28_kits/sge/apply_hooks.py .`   (idempotent; anchored by quoted source lines, keeps CRLF)

It makes exactly these edits:

| file | line added | why |
|---|---|---|
| `src/Reimagined.Runs/GameplayKeys.cs` | `["dotOnly"] = Kind.Parameter, ["preludeActionIds"] = Kind.Metadata,` after the `damageReduction` row | the loader refuses unknown top-level gameplay keys |
| `src/Reimagined.Combat/Gameplay.cs` | `IsAttack` becomes `Number(ability,"potency") > 0 \|\| Flag(ability,"dotOnly")` | a DoT-only GCD (均衡注藥) has no direct hit; without this the planner treats it as an off-GCD utility |
| `src/Reimagined.Combat/Enemies.cs` | `SageShieldBroken(actor, blocked);` after `actor.Barrier -= blocked;` | 蛇刺 from a consumed Eukrasian shield (rule in `SageGauges.cs`) |
| `src/Reimagined.Combat/EncounterEffects.cs` | same line in `HurtActor` | same |

`src/Reimagined.Combat/SageGauges.cs` is in the patch (new file, compiles and is inert without the two `SageShieldBroken` call sites).

## After either tier

- `tests/Reimagined.SgeKit.Checks` (new): `dotnet run --project tests/Reimagined.SgeKit.Checks -- <repo root> A|B [result.json]` (env `SGE_LEVELS`, `SGE_SECONDS`). It composes its own temporary jobs directory from `data/jobs` + the overlay, so it does not depend on steps 1-2.
- The generator is `tools/e28_kits/sge/build_sge_kit.py <repo root> <out dir> [--tier A|B]` (regenerates every file under `data/jobs/e28-kits/SGE`).
- Adding the job changes catalog-wide counts: rerun the JobSim goldens / catalog count checks, and `tools/job_audit/check_kit_action_sheet.py`.
- Level 1-69: SGE has `promotionLevel 70` (TC ClassJob StartingLevel 70) but the engine has no "starts at level N / level sync floor" rule; below 70 only the harness (career experience) reaches those levels. See STATUS.md "engine lacks".
