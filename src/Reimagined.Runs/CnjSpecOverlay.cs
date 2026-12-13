using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// E27 rotation-CNJ lane (inert until registered): replaces the generated spec-rotation brackets of CNJ 幻術士 and WHM 白魔道士 inside
/// the overlay's <c>overlayRange</c> (Lv1-50 for CNJ, Lv30-50 for WHM) with data/jobs/spec-overlays/&lt;job&gt;.json. The overlay keeps the
/// generated vocabulary (Strategy.cs) and adds the time-to-kill gates the generated lists lacked: the DoT (勁風 / 中勁風) is used only when
/// the target lives long enough for its ticks to beat the filler (巨岩 / 中巨岩), Holy (神聖) counts enemies around the caster (its own
/// EffectRange), and Presence of Mind (神速詠唱) waits for a target worth the 120 s recast. Brackets of the generated file outside the
/// range are kept (a bracket that straddles the edge is trimmed). Every overlay entry is validated like a generated spec
/// (<see cref="StrategyConditions.ValidateSpec"/>: ability usable by the job, questLock = RequiredQuestId, conditions parse).
/// Register with one line after <c>JobData.LoadManifest</c>, e.g. <c>CnjSpecOverlay.Apply(catalog, jobsDirectory);</c>.
/// </summary>
public static class CnjSpecOverlay
{
    public static readonly string[] Jobs = ["CNJ", "WHM"];

    public sealed class OverlayFile
    {
        public string Job { get; init; } = "";
        public string? Rule { get; init; }
        public List<int> OverlayRange { get; init; } = [];
        public List<SpecBracket> Brackets { get; init; } = [];
    }

    /// <summary>Applies every present overlay; returns the jobs changed. Throws <see cref="JobDataException"/> on an invalid overlay.</summary>
    public static IReadOnlyList<string> Apply(SkillCatalog catalog, string jobsDirectory)
    {
        var changed = new List<string>();
        var errors = new List<string>();
        foreach (var jobId in Jobs)
        {
            var path = Path.Combine(jobsDirectory, "spec-overlays", jobId.ToLowerInvariant() + ".json");
            if (!File.Exists(path) || !catalog.Kits.TryGetValue(jobId, out var kit)) continue;
            var overlay = JsonSerializer.Deserialize<OverlayFile>(File.ReadAllText(path), Json.Options)
                ?? throw new InvalidDataException("Empty spec overlay " + path);
            var merged = Merge(kit.Spec, overlay, errors);
            if (merged is null) continue;
            var jobErrors = StrategyConditions.ValidateSpec(catalog, catalog.Job(jobId), merged);
            if (jobErrors.Count > 0) { errors.AddRange(jobErrors.Select(e => jobId + " overlay: " + e)); continue; }
            kit.Spec = merged;
            changed.Add(jobId);
        }
        if (errors.Count > 0) throw new JobDataException(errors);
        return changed;
    }

    /// <summary>Generated brackets outside the range, trimmed at its edges, plus the overlay brackets (which must tile the range).</summary>
    public static SpecRotationFile? Merge(SpecRotationFile? generated, OverlayFile overlay, List<string> errors)
    {
        if (overlay.OverlayRange.Count != 2 || overlay.OverlayRange[0] > overlay.OverlayRange[1])
        { errors.Add($"E-overlay-range {overlay.Job}: overlayRange must be [from, to]"); return null; }
        var (from, to) = (overlay.OverlayRange[0], overlay.OverlayRange[1]);
        var expect = from;
        foreach (var b in overlay.Brackets.OrderBy(b => b.FromLevel))
        {
            if (b.FromLevel != expect || b.ToLevel < b.FromLevel) errors.Add($"E-overlay-bracket {overlay.Job} {b.FromLevel}-{b.ToLevel} does not continue from Lv{expect}");
            expect = b.ToLevel + 1;
        }
        if (expect != to + 1) { errors.Add($"E-overlay-bracket {overlay.Job}: brackets end at Lv{expect - 1}, overlayRange ends at Lv{to}"); return null; }
        var kept = new List<SpecBracket>();
        foreach (var b in generated?.Brackets ?? [])
        {
            if (b.ToLevel < from || b.FromLevel > to) { kept.Add(b); continue; }
            if (b.FromLevel < from) kept.Add(Trim(b, b.FromLevel, from - 1));
            if (b.ToLevel > to) kept.Add(Trim(b, to + 1, b.ToLevel));
        }
        kept.AddRange(overlay.Brackets);
        return new SpecRotationFile
        {
            SchemaVersion = generated?.SchemaVersion ?? 1, Job = overlay.Job,
            Rule = (generated?.Rule is { } r ? r + " + " : "") + (overlay.Rule ?? "overlay"), Note = generated?.Note,
            Brackets = kept.OrderBy(b => b.FromLevel).ToList(),
        };
    }

    private static SpecBracket Trim(SpecBracket b, int from, int to) => new()
    {
        FromLevel = from, ToLevel = to, Source = b.Source, Fidelity = b.Fidelity, AoeMinTargets = b.AoeMinTargets,
        St = b.St, Solo = b.Solo, Ogcd = b.Ogcd, SoloOgcd = b.SoloOgcd, Aoe = b.Aoe,
    };
}
