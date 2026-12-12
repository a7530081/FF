# kit-BRD hooks (existing files; the patch itself only adds NEW files)

Apply the patch (`git apply 01-kit-brd.patch`), then run the eight edits with one command from the repo root (idempotent, CRLF/LF safe):

    work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 hooks/apply_hooks.py .

Each hook is one line (marker `// E28 kit-BRD hook Hn`):

| # | File | Anchor (unique) | Line added |
|---|------|-----------------|-----------|
| H1 | src/Reimagined.Runs/GameplayKeys.cs | after the `["damageReduction"] ... ["mitigationDurationMultiplier"]` row | 3 rows registering gaugePotency, grantsStatusAtGauge, statusStackPotency, potencyWithStatus, hitsWithStatus, refreshesDots, triggersRepertoire, repertoireProcGaugeGain, requiresStatusCount, codaBuff, applyStatusFrom62/90/96/98/100 (Kind.Parameter) |
| H2 | src/Reimagined.Combat/BardSong.cs | after the `repertoireGaugeGain` foreach in UpdateSong | `BardOnRepertoire(actor, song.Ability);` |
| H3 | src/Reimagined.Combat/Casting.cs | after the `potencyPerRank` line | `potency = BardPotency(actor, ability, potency);` |
| H4 | src/Reimagined.Combat/Casting.cs | after `AfterAttackResolved(actor, ability, enemy, cast.Id);` | `BardAfterHit(actor, ability, targets, cast.Id);` |
| H5 | src/Reimagined.Combat/Kit.cs | before `if (GapCloserRestriction(...))` in GaugeRestriction | `if (BardRestriction(actor, ability) is { } coda) return coda;` |
| H6 | src/Reimagined.Combat/Kit.cs | after `ExtendStatuses(actor, ability);` in FinishUtility | `BardAfterUtility(actor, ability, instance);` |
| H7 | src/Reimagined.Runs/JobData.cs | first line of Apply (before ApplyQuestLocks) | `BardKitE28.Merge(catalog, jobsDirectory);` |
| H8 | src/Reimagined.Runs/JobData.cs | after the `CheckValues` line | `if (errors.Count == 0) BardKitE28.Finish(catalog, jobsDirectory);` |

Data hook (optional, one row): `data/jobs/curated/auto-rotation-models.json` add `"BRD": "outline-v1"` (JobSim starters/validate read it; the kit already carries the autoRotation block, so planning works without it).

Run the checks: `dotnet build tests/Reimagined.BrdKit.Checks` then `dotnet Reimagined.BrdKit.Checks.dll <repo-root> [result.json]` (about 6 min; `BRD_KIT_SECONDS` shortens each simulation). Regenerate data: `python -I -B -X utf8 tools/job_audit/e28_kit_brd.py <repo-root> data/jobs/e28-kits/BRD`.
