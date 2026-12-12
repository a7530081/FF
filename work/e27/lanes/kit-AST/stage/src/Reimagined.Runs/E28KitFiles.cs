namespace Reimagined.Runs;

/// <summary>
/// E28 kit lane kit-AST (work/e27/lanes/kit-AST): a job's curated override, kit, strategy and spec rotation may live together in
/// data/jobs/e28-kits/&lt;JOB&gt;/ (&lt;abbr&gt;.json, &lt;abbr&gt;.kit.json, strategy.json, &lt;abbr&gt;.spec.json) instead of data/jobs/curated,
/// data/jobs/strategies and data/jobs/spec-rotations. The curated / kit / spec file names are the ones kit-DRG's E28Kits.Resolve uses,
/// so both helpers agree when both land. The e28 file wins when it exists; otherwise the usual path is returned unchanged, so jobs
/// without an e28 folder load exactly as before. Switch: RULES_E28_KITS=0 returns every default path that exists (same switch as kit-DRG); a job with no default file keeps its e28 file.
/// </summary>
public static class E28KitFiles
{
    public const string Folder = "e28-kits";

    public static bool Enabled => Environment.GetEnvironmentVariable("RULES_E28_KITS") != "0";

    public static string Pick(string jobsDirectory, string abbr, string fileName, string fallback)
    {
        if (!Enabled && File.Exists(fallback)) return fallback;   // a job that only exists as an e28 kit (AST) still loads
        var path = Path.Combine(jobsDirectory, Folder, abbr.ToUpperInvariant(), fileName);
        return File.Exists(path) ? path : fallback;
    }
}
