namespace Reimagined.Runs;

/// <summary>
/// E27 rotation-ARC lane: per-class overlay for the ARC 弓術士 / BRD 吟遊詩人 spec rotations up to Lv51
/// (data/jobs/spec-rotations/overlays/&lt;job&gt;.json, built by tools/job_audit/arc_spec_overlay.py from the generated
/// spec). Each overlay bracket replaces exactly the base brackets it covers; its range must equal their union, so a regenerated base
/// with other bracket boundaries refuses to load instead of mixing rules. Jobs other than ARC/BRD and jobs without an overlay file are
/// returned unchanged. Inert until JobData.Apply calls <see cref="Apply"/> on the spec it reads (see work/e27/lanes/rotation-ARC/STATUS.md).
/// </summary>
public static class ArcherSpecOverlay
{
    public static readonly IReadOnlySet<string> Jobs = new HashSet<string>(StringComparer.Ordinal) { "ARC", "BRD" };

    public static string PathFor(string jobsDirectory, string jobId) =>
        Path.Combine(jobsDirectory, "spec-rotations", "overlays", jobId.ToLowerInvariant() + ".json");

    /// <summary>The spec with the overlay applied, or <paramref name="spec"/> itself when the job has no overlay.</summary>
    public static SpecRotationFile Apply(string jobsDirectory, string jobId, SpecRotationFile spec)
    {
        if (!Jobs.Contains(jobId)) return spec;
        var path = PathFor(jobsDirectory, jobId);
        return File.Exists(path) ? Merge(spec, StrategyConditions.ReadSpec(path)) : spec;
    }

    public static SpecRotationFile Merge(SpecRotationFile spec, SpecRotationFile overlay)
    {
        if (overlay.Job != spec.Job) throw new InvalidDataException($"E-spec-overlay job {overlay.Job} != {spec.Job}");
        var result = spec.Brackets.ToList();
        var added = new HashSet<SpecBracket>();
        foreach (var bracket in overlay.Brackets.OrderBy(b => b.FromLevel))
        {
            var covered = result.Where(b => b.FromLevel <= bracket.ToLevel && bracket.FromLevel <= b.ToLevel).ToList();
            if (covered.Count == 0 || covered.Any(added.Contains) || covered.Min(b => b.FromLevel) != bracket.FromLevel ||
                covered.Max(b => b.ToLevel) != bracket.ToLevel)
                throw new InvalidDataException($"E-spec-overlay {spec.Job} {bracket.FromLevel}-{bracket.ToLevel} does not match the base bracket boundaries");
            foreach (var old in covered) result.Remove(old);
            result.Add(bracket);
            added.Add(bracket);
        }
        return new SpecRotationFile
        {
            SchemaVersion = spec.SchemaVersion, Job = spec.Job, Rule = spec.Rule,
            Note = spec.Note + " | " + overlay.Note,
            Brackets = result.OrderBy(b => b.FromLevel).ToList()
        };
    }
}
