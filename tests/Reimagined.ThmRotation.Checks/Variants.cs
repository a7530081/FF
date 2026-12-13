using Reimagined.Runs;

/// <summary>
/// Variant comparison used to choose the overlay order (STATUS.md): &lt;project&gt; variants LEVELS file.json|base ... Each file is an overlay
/// for its own job, applied to the generated spec only (not the repository overlay). Prints idle seconds and dummy damage per level for a
/// single target and three targets. Env: THM_JOB (default THM), THM_QUESTS=none (gate quests absent), THM_SECONDS (default 90).
/// </summary>
static class Variants
{
    public static SkillCatalog WithOverlay(string project, string? overlayPath)
    {
        var catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        if (overlayPath is null) return catalog;
        var overlay = StrategyConditions.ReadSpec(overlayPath);
        var spec = catalog.Kits[overlay.Job].Spec!;
        var errors = SpecOverlay.Apply(spec, overlay);
        errors.AddRange(StrategyConditions.ValidateSpec(catalog, catalog.Job(overlay.Job), spec));
        if (errors.Count > 0) throw new InvalidOperationException(string.Join("; ", errors));
        return catalog;
    }

    public static int Run(string project, string[] args)
    {
        foreach (var file in args.Skip(3))
        {
            var catalog = WithOverlay(project, file == "base" ? null : file);
            foreach (var level in args[2].Split(',').Select(int.Parse))
            foreach (var (mode, n) in new[] { ("st", 1), ("aoe", 3) })
            {
                var job = Environment.GetEnvironmentVariable("THM_JOB") ?? "THM";
                int[]? quests = Environment.GetEnvironmentVariable("THM_QUESTS") == "none" ? job == "BLM" ? [66609] : [] : null;
                var r = Harness.Drive(catalog, job, level, quests, int.Parse(Environment.GetEnvironmentVariable("THM_SECONDS") ?? "90"), false, n);
                var used = r.Rules.GroupBy(s => s.Ability).Select(g => g.Key.Replace("thm.", "").Replace("blm.", "B.").Replace("caster.", "c.") + "x" + g.Count());
                Console.WriteLine($"{Path.GetFileNameWithoutExtension(file),-5} L{level} {mode,-6} idle={r.IdleSeconds,5:F1}s dmg={r.Damage,6} | {string.Join(" ", used)}");
            }
        }
        return 0;
    }
}
