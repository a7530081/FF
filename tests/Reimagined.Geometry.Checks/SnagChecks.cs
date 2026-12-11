using System.Diagnostics;
using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Geometry;

/// <summary>
/// Step-size invariance of the movement rule on real packs. The walk graph accepts an edge when one
/// <see cref="CharacterMover.Move"/> of the whole edge (0.2 m substeps) arrives; play advances 0.02-0.075 m per tick.
/// Every graph edge is walked again in per-tick increments; an edge "snags" when the walker stops making progress
/// before reaching the target. The failing substep's branch is recorded (<see cref="CharacterMover.ProbeSubstep"/>).
/// </summary>
static class SnagChecks
{
    // On foot 4.5 m/s (75 mm), slower walks (50, 20 mm) and mounted ground speeds 6.0 / 7.5 m/s (100, 125 mm) at 60 Hz.
    public static readonly float[] TickSteps = [4.5f / 60, 0.05f, 0.02f, 0.1f, 0.125f];

    public sealed record Region(string Bg, string PackPath, Vector3[] Starts, float Radius);

    /// <summary>Residual share of raw (unvalidated) graph edges allowed to snag; the pre-fix mover snags 0.26 % (f1r1) and 0.065 % (w1t1).</summary>
    public const double RawResidualLimit = 0.0003;

    public static JsonObject Run(Region region, Action<bool, string, string> check, int maxFailuresListed = 12, bool require = true, bool playValidated = false, MoveSettings? settings = null)
    {
        var sw = Stopwatch.StartNew();
        var world = new CollisionWorld(CollisionPack.Load(region.PackPath));
        var mover = new CharacterMover(world, settings ?? new MoveSettings());
        var graph = PcbDerivedWalkGraph.Flood(mover, region.Starts, out _, maxRadius: region.Radius, validateSteps: playValidated ? null : []);
        var buildMs = sw.Elapsed.TotalMilliseconds;
        var label = region.Bg + (playValidated ? " play-validated" : " raw");
        var report = new JsonObject { ["bg"] = region.Bg, ["graph"] = playValidated ? "play-validated" : "raw", ["radius"] = region.Radius, ["graphNodes"] = graph.NodeCount, ["floodMs"] = Math.Round(buildMs) };
        var edges = 0;
        foreach (var step in TickSteps)
        {
            int snagged = 0; var why = new SortedDictionary<string, int>(StringComparer.Ordinal); var samples = new JsonArray();
            for (var n = 0; n < graph.NodeCount; n++)
            {
                var a = graph.NodePosition(n);
                foreach (var s in graph.Successors(n))
                {
                    if (step == TickSteps[0]) edges++;
                    var b = graph.NodePosition(s);
                    var (ok, end, failure) = Walk(mover, a, b, step);
                    if (ok) continue;
                    snagged++;
                    why[failure.ToString()] = why.GetValueOrDefault(failure.ToString()) + 1;
                    if (samples.Count < maxFailuresListed)
                        samples.Add(JsonValue.Create($"({a.X:F2},{a.Y:F2},{a.Z:F2})->({b.X:F2},{b.Y:F2},{b.Z:F2}) stop=({end.X:F3},{end.Y:F3},{end.Z:F3}) {failure}"));
                }
            }
            report[$"step{step * 1000:F0}mm"] = new JsonObject { ["snaggedEdges"] = snagged, ["byBranch"] = new JsonObject(why.Select(kv => KeyValuePair.Create(kv.Key, (JsonNode?)kv.Value))), ["samples"] = samples };
            // Zero snags is required at the step sizes the graph is validated at (on-foot AI). Mounted steps (100/125 mm) are
            // driven by the player, never routed on the graph, and are held to the raw residual limit.
            var exact = playValidated && PcbDerivedWalkGraph.PlayValidationSteps.Any(v => MathF.Abs(v - step) < 1e-4f);
            if (require)
                check(exact ? snagged == 0 : snagged <= Math.Ceiling(edges * RawResidualLimit),
                    $"{label} walk-graph edges walk at {step * 1000:F0} mm per tick ({(exact ? "no snag" : "residual <= 0.03 %")})",
                    $"{snagged}/{edges} edges snag{(why.Count > 0 ? " " + string.Join(",", why.Select(kv => kv.Key + "=" + kv.Value)) : "")}");
        }
        report["graphEdges"] = edges;
        report["totalMs"] = Math.Round(sw.Elapsed.TotalMilliseconds);
        return report;
    }

    /// <summary>Walk a to b in fixed increments with the real mover; false when it stops short.</summary>
    public static (bool Ok, Vector3 End, CharacterMover.StepFailure Why) Walk(CharacterMover mover, Vector3 a, Vector3 b, float step)
    {
        var p = a;
        for (var i = 0; i < 400; i++)
        {
            var rest = new Vector2(b.X - p.X, b.Z - p.Z);
            if (rest.Length() < 0.02f) return (true, p, CharacterMover.StepFailure.None);
            var d = Vector2.Normalize(rest) * MathF.Min(step, rest.Length());
            var r = mover.Move(p, new Vector3(d.X, 0, d.Y));
            if (MathF.Abs(r.Position.X - p.X) + MathF.Abs(r.Position.Z - p.Z) < 1e-5f)
                return (false, p, mover.ProbeSubstep(p, d.X, d.Y, out _));
            p = r.Position;
        }
        return (false, p, CharacterMover.StepFailure.None);
    }

    /// <summary>The recorded snag regions: Toto-Rak combat graph (route origin, 45 m) and the 130 spot toward exit 2377068.</summary>
    public static IEnumerable<Region> KnownRegions(string root)
    {
        var f1r1 = Path.Combine(root, "state/conversion-cache/territories/f1r1/collision/collision.rcol");
        if (File.Exists(f1r1)) yield return new Region("f1r1", f1r1, [new(224f, -39.29175f + 0.5f, -144f), new(224f + 0.2f, -39.29175f + 0.5f, -144f + 4f)], 45f);
        var w1t1 = Path.Combine(root, "state/conversion-cache/territories/w1t1/collision/collision.rcol");
        if (File.Exists(w1t1)) yield return new Region("w1t1", w1t1, [new(-17.46f, 8.51f, -111.28f)], 25f);
    }
}
