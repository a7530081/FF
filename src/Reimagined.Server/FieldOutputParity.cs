// E21 original-front-class-output-parity-v1 (implementation_choice, owner pacing rule 2026-12-08: at-level kills 10-20 s for every class).
// The starter fillers keep their TC potencies (CNJ 巨岩 140, THM 冰結 180); at Lv1 a CNJ has nothing else, so with the shared hp-v3 table
// its at-level kill took 20-23 s live (e20-xcnj). A per-job output factor from data/original-client/field-output-parity.json fixes this
// on the damage side, applied to the player and AI companions alike (same rule). Missing file or job = 1.

using System.Collections.Concurrent;
using System.Text.Json;

namespace Reimagined.Server;

public sealed class FieldOutputParity
{
    public const string Rule = "original-front-class-output-parity-v1";
    public const string RelativePath = "data/original-client/field-output-parity.json";
    private static readonly ConcurrentDictionary<string, FieldOutputParity?> Cache = new(StringComparer.OrdinalIgnoreCase);
    private readonly Dictionary<string, double> byJob;

    private FieldOutputParity(Dictionary<string, double> byJob) => this.byJob = byJob;

    public double For(string jobId) => byJob.TryGetValue(jobId, out var f) ? f : 1.0;

    public static FieldOutputParity? Load(string projectRoot) =>
        Cache.GetOrAdd(Path.GetFullPath(Path.Combine(projectRoot, RelativePath)), Read);

    private static FieldOutputParity? Read(string path)
    {
        if (!File.Exists(path)) return null;
        try
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(path));
            var root = document.RootElement;
            if (root.GetProperty("rule").GetString() != Rule) return null;
            var map = new Dictionary<string, double>(StringComparer.OrdinalIgnoreCase);
            foreach (var p in root.GetProperty("byJob").EnumerateObject())
            {
                var v = p.Value.GetDouble();
                if (v is < 0.5 or > 2) return null;
                map[p.Name] = v;
            }
            return new FieldOutputParity(map);
        }
        catch (Exception error) when (error is JsonException or InvalidOperationException or KeyNotFoundException or FormatException)
        {
            return null;
        }
    }
}
