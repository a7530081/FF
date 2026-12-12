# HOOKS rotation-GLA (shared with rotation-MRD, rotation-ARC, rotation-THM)

All four rotation lanes hook the same few lines of `src/Reimagined.Runs/JobData.cs` `LoadManifest`, at HEAD cd242cec lines 53-58.

## The GLA hook (FINAL/0002-optional-loader-hook.patch, 1 line, 1 line of context)
Anchor: inside `if (File.Exists(specPath)) {`. Replace
```
                kit.Spec = StrategyConditions.ReadSpec(specPath);
```
with
```
                kit.Spec = GlaSpecOverlay.Apply(StrategyConditions.ReadSpec(specPath), jobsDirectory, abbr);   // E27 lane rotation-GLA: inert unless OF_GLA_SPEC_OVERLAY=1
```
The line must stay before `ValidateSpec`, so the overlaid entries and their questLocks are validated.

## Composition with the other rotation lanes
- **rotation-MRD FINAL/0002.** It inserts one line after `var specPath = ...`. Both FINAL hook patches use 1 line of context, so they apply in either order with the same result. I checked this in scratch: same diff hash both ways. `git apply --check` of both from the repo root passes.
- **rotation-ARC 02.** It replaces the same line, so it conflicts textually. Compose by nesting the calls:
  `kit.Spec = ArcherSpecOverlay.Apply(jobsDirectory, job.Id, GlaSpecOverlay.Apply(StrategyConditions.ReadSpec(specPath), jobsDirectory, abbr));`
  Each overlay returns the input unchanged for jobs it does not own (GLA: only gla/pld).
- **rotation-THM 0003.** It inserts `jobErrors.AddRange(SpecOverlay.Apply(kit.Spec, jobsDirectory, abbr));` after the ReadSpec line. Its context is the original ReadSpec line, so it fails after GLA. Insert it by hand after the composed `kit.Spec = ...` line, before `ValidateSpec`.
- I did not compile ARC and THM together with GLA; I only checked them textually. I did build and run the GLA + MRD composition: four checkers all pass, and JobSim validate and starters are OK.

## Composed block (all four lanes)
```
            var specPath = Path.Combine(jobsDirectory, "spec-rotations", abbr + ".json");
            if (Environment.GetEnvironmentVariable("OF_MRD_CLASS_SPEC") == "1" && File.Exists(Path.Combine(jobsDirectory, "spec-rotations-class", abbr + ".json"))) specPath = Path.Combine(jobsDirectory, "spec-rotations-class", abbr + ".json");   // rotation-MRD
            if (File.Exists(specPath))
            {
                kit.Spec = ArcherSpecOverlay.Apply(jobsDirectory, job.Id, GlaSpecOverlay.Apply(StrategyConditions.ReadSpec(specPath), jobsDirectory, abbr));   // rotation-ARC + rotation-GLA
                jobErrors.AddRange(SpecOverlay.Apply(kit.Spec, jobsDirectory, abbr));   // rotation-THM
                jobErrors.AddRange(StrategyConditions.ValidateSpec(catalog, job, kit.Spec));
            }
```

## Folder conventions (no file collision)
- GLA writes `data/jobs/spec-overlays/{gla,pld}.json`. CNJ writes `{cnj,whm}.json` in the same folder. `GlaSpecOverlay.Jobs` = gla/pld and CNJ's list = CNJ/WHM, so neither reads the other's files.
- ARC and THM use the other folder, `data/jobs/spec-rotations/overlays/`. GLA never reads it.
