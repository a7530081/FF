namespace Reimagined.Runs;

/// <summary>
/// E27 rotation-THM lane: hand-authored per-class spec overlay (data/jobs/spec-rotations/overlays/&lt;job&gt;.json, same schema as the
/// generated spec file). The generated file (tools/job_audit/spec_rotations.py) gives a class its job's brackets from Lv30 and drops the
/// job-only entries; for THM that left no way back to Umbral Ice and no MP recovery at Lv35-50 (the class owns neither 大暴雪 154 nor
/// 魔泉 158). An overlay bracket replaces the generated levels it covers; a generated bracket that is only partly covered keeps its
/// uncovered levels. Inert until JobData.LoadManifest calls <see cref="Apply"/> (one-line hook behind OF_THM_SPEC_OVERLAY=1, see work/e27/lanes/rotation-THM/FINAL/READY.md);
/// a job without an overlay file is unchanged. The result is validated by StrategyConditions.ValidateSpec like the generated file.
/// </summary>
public static class SpecOverlay
{
    /// <summary>Jobs this loader serves. Other lanes keep their own overlay files in the same folder (rotation-ARC: arc/brd via
    /// ArcherSpecOverlay); limiting the set keeps one overlay from being applied by two loaders.</summary>
    public static readonly IReadOnlySet<string> Jobs = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { "THM", "BLM" };

    public static string PathFor(string jobsDirectory, string abbr) =>
        Path.Combine(jobsDirectory, "spec-rotations", "overlays", abbr.ToLowerInvariant() + ".json");

    /// <summary>Applies the job's overlay file when it exists. Returns load errors (empty when there is no overlay).</summary>
    public static List<string> Apply(SpecRotationFile spec, string jobsDirectory, string abbr)
    {
        if (!Jobs.Contains(abbr)) return [];
        var path = PathFor(jobsDirectory, abbr);
        return File.Exists(path) ? Apply(spec, StrategyConditions.ReadSpec(path)) : [];
    }

    public static List<string> Apply(SpecRotationFile spec, SpecRotationFile overlay)
    {
        var errors = new List<string>();
        if (overlay.Job != spec.Job) { errors.Add($"E-spec-overlay-job {overlay.Job} != {spec.Job}"); return errors; }
        var added = overlay.Brackets.OrderBy(b => b.FromLevel).ToList();
        for (var i = 0; i < added.Count; i++)
        {
            if (added[i].ToLevel < added[i].FromLevel) errors.Add($"E-spec-overlay-bracket {added[i].FromLevel}-{added[i].ToLevel}");
            if (i > 0 && added[i].FromLevel <= added[i - 1].ToLevel)
                errors.Add($"E-spec-overlay-overlap {added[i - 1].FromLevel}-{added[i - 1].ToLevel} / {added[i].FromLevel}-{added[i].ToLevel}");
        }
        if (errors.Count > 0) return errors;
        bool Covered(int level) => added.Any(b => b.FromLevel <= level && level <= b.ToLevel);
        var kept = new List<SpecBracket>();
        foreach (var bracket in spec.Brackets)
        {
            // keep each maximal run of uncovered levels of a generated bracket (same lists, narrower range)
            var from = -1;
            for (var level = bracket.FromLevel; level <= bracket.ToLevel + 1; level++)
            {
                var free = level <= bracket.ToLevel && !Covered(level);
                if (free && from < 0) from = level;
                if (!free && from >= 0) { kept.Add(Narrow(bracket, from, level - 1)); from = -1; }
            }
        }
        spec.Brackets.Clear();
        spec.Brackets.AddRange(kept.Concat(added).OrderBy(b => b.FromLevel));
        return errors;
    }

    static SpecBracket Narrow(SpecBracket b, int from, int to) => from == b.FromLevel && to == b.ToLevel ? b : new SpecBracket
    {
        FromLevel = from, ToLevel = to, Source = b.Source, Fidelity = b.Fidelity, AoeMinTargets = b.AoeMinTargets,
        St = b.St, Solo = b.Solo, Ogcd = b.Ogcd, SoloOgcd = b.SoloOgcd, Aoe = b.Aoe
    };
}
