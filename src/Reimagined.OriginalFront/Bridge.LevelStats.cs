using Reimagined.Server;

namespace Reimagined.OriginalFront;

public sealed partial class Bridge
{
    // Share the same validated level range with field spawn, player, companion and food HP.
    private PlayerStatPipeline? OriginalStats()
    {
        if (statPipelineTried) return statPipeline;
        statPipelineTried = true;
        statPipeline = PlayerStatPipeline.LoadForOriginalHost(a.ProjectRoot, Console.WriteLine);
        Console.WriteLine(statPipeline is null ? "PLAYER STATS: pipeline not loaded (level-health.json v3 or thm-progression.json missing)" : $"PLAYER STATS: {PlayerStatPipeline.Rule}");
        return statPipeline;
    }
}
