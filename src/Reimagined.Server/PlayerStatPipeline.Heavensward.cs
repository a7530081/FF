using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class PlayerStatPipeline
{
    private static bool WithinReviewedLevels(string job, int level) =>
        job is not ("MCH" or "DRK" or "AST") || level is >= OptionalJobStats.FirstLevel and <= OptionalJobStats.LastLevel;

    // Called once during host initialization on the instance owned by this bridge.
    // Verify rebuilds all 63 estimates from the TC source and checks the witness.
    // AST traits 122/125 already live in ast.kit.json and apply in combat.
    public Func<string, int, int, bool> AttachHeavenswardStats(string project)
    {
        if (!HeavenswardJobs.Requested) throw new InvalidOperationException("OF_HW_JOBS disabled.");
        var stats = OptionalJobStats.Verify(project, File.ReadAllBytes(
            Path.Combine(project, "work/codex/integration/optional-stats/estimates.json")));
        foreach (var (job, id) in new[] { ("MCH", 31), ("DRK", 32), ("AST", 33) })
        {
            if (traits.ContainsKey(job)) throw new InvalidDataException($"Conflicting stat trait for {job}.");
            var first = stats.Find(job, id, OptionalJobStats.FirstLevel)
                ?? throw new InvalidDataException($"Missing {job} estimate.");
            MainOf.Add(job, first.MainAttribute);
            mods.Add(job, new Dictionary<string, int>(first.ClassJobModifiers, StringComparer.Ordinal));
            if (first.Tank) tanks.Add(job);
            var values = new double[OptionalJobStats.LastLevel];
            for (int level = OptionalJobStats.FirstLevel; level <= OptionalJobStats.LastLevel; level++)
            {
                if (stats.Find(job, id, level) is not { ReferenceHp: > 0, ReferenceK: > 0 } row ||
                    !Knows(job, level) || row.ReferenceHp != HpFor(job, level, BaseAttributes(job, level, 0)["VIT"]))
                    throw new InvalidDataException($"Invalid {job} estimate at level {level}.");
                values[level - 1] = row.ReferenceK;
            }
            kRef.Add(job, values);
        }
        return (job, id, level) => stats.Find(job, id, level) is { } row &&
            Knows(job, level) && ReferenceK(job, level) == row.ReferenceK;
    }
}
