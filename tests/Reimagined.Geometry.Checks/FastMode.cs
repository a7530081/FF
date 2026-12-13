using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Geometry;

/// <summary>
/// Run-time knobs of the real-data geometry checks (new file; hooked from RealData.Run, see work/e27/lanes/bug-geometry-a2f1/HOOKS.md).
///   default (fast)   1. flood from all starts, capped at 250,000 nodes. Towns and dungeons fit, so the result is identical to the full flood.
///                    2. if that was truncated (large fields; the full flood hit its 3,000,000 cap on a2f1 too), flood again only from the
///                       start nearest to each exit centre, bounded to (distance to the farthest exit + 40 m, at least 60 m) around those
///                       starts, capped at 1,000,000 nodes. Route, NPC, wall and mount-timing checks are unchanged.
///   FFXIV_GEOMETRY_FULL=1   the original behaviour: flood up to 3,000,000 nodes from all starts (3.5-4 min per large pack).
///   FFXIV_GEOMETRY_FLOOD_NODES=n / FFXIV_GEOMETRY_FLOOD_MARGIN=m   phase-1 cap and phase-2 margin.
/// </summary>
static class FastMode
{
    public static bool Full => Environment.GetEnvironmentVariable("FFXIV_GEOMETRY_FULL") is "1" or "true";
    public static int NodeCap => int.TryParse(Environment.GetEnvironmentVariable("FFXIV_GEOMETRY_FLOOD_NODES"), out var n) && n > 0 ? n : 250_000;

    /// <summary>The three starts nearest to each exit centre (what the route checks need) and the flood radius around them.</summary>
    public static (List<Vector3> Starts, float Radius) Select(IReadOnlyList<Vector3> starts, JsonArray exits)
    {
        var margin = float.TryParse(Environment.GetEnvironmentVariable("FFXIV_GEOMETRY_FLOOD_MARGIN"), out var m) ? m : 40f;
        var picked = new SortedSet<int>(); var r = 0f;
        foreach (var e in exits)
        {
            var mat = e!["matrix"]!.AsArray(); // row-major 4x4, translation in M41/M43
            var cx = mat[12]!.GetValue<float>(); var cz = mat[14]!.GetValue<float>();
            var near = Enumerable.Range(0, starts.Count)
                .Select(i => (i, d: MathF.Sqrt((starts[i].X - cx) * (starts[i].X - cx) + (starts[i].Z - cz) * (starts[i].Z - cz))))
                .OrderBy(t => t.d).ThenBy(t => t.i).Take(3).ToList();
            foreach (var (i, _) in near) picked.Add(i);
            r = MathF.Max(r, near[0].d); // radius from the nearest start only: a far third start just adds its own neighbourhood
        }
        return (picked.Select(i => starts[i]).ToList(), MathF.Max(60f, r + margin));
    }

    /// <summary>Drop-in for the Flood call in RealData.Run.</summary>
    public static PcbDerivedWalkGraph Flood(CharacterMover mover, IReadOnlyList<Vector3> starts, out int[] startNodes, JsonObject input)
    {
        if (Full || starts.Count == 0) return PcbDerivedWalkGraph.Flood(mover, starts, out startNodes, validateSteps: []);
        var g = PcbDerivedWalkGraph.Flood(mover, starts, out startNodes, maxNodes: NodeCap, validateSteps: []);
        var exits = input["exits"]!.AsArray();
        if (!g.Truncated || exits.Count == 0) { Console.WriteLine($"   fast flood: phase 1 {(g.Truncated ? "truncated, no exits to route" : "complete")} ({g.NodeCount} nodes)"); return g; }
        var (sel, radius) = Select(starts, exits);
        Console.WriteLine($"   fast flood: phase 1 truncated at {NodeCap}; phase 2 from {sel.Count} of {starts.Count} starts (3 nearest to each exit), radius {radius:F0} m (FFXIV_GEOMETRY_FULL=1 for the full flood)");
        return PcbDerivedWalkGraph.Flood(mover, sel, out startNodes, maxNodes: 1_000_000, maxRadius: radius, validateSteps: []);
    }
}

/// <summary>Wall-sample crossing measure anchored where the probe actually meets the face (new file; HOOKS.md hook 2).</summary>
static class WallPlane
{
    /// <summary>
    /// Horizontal distances (positive = on the standing side) of the start and end feet from the vertical plane through the point
    /// where the probe ray (waist height, along the wall normal) meets the face. The earlier check measured from a vertical
    /// plane through the triangle centre. For a face that leans (|normal.Y| up to 0.15; a2f1_v1_wall1.pcb tri 960058 has 0.14)
    /// and is sampled far below its centre (6 m), that plane is 0.87 m off the face at the body, so a body correctly stopped at
    /// the face (0.40 m clear, mover blocked, sight blocked) was scored as crossed. Vertical faces give the same values as before.
    /// </summary>
    public static (float Before, float After) Sides(CollisionWorld world, Vector3 feet, Vector3 end, Vector3 nrm, float side, Vector3 centre)
    {
        var waist = feet + new Vector3(0, 1.0f, 0); var far = waist - nrm * side * 2.4f;
        var anchor = world.Raycast(waist, far, out var f, out _, 0) ? waist + (far - waist) * f : centre;
        var up = new Vector3(0, 1.0f, 0);
        return (Vector3.Dot(feet + up - anchor, nrm) * side, Vector3.Dot(end + up - anchor, nrm) * side);
    }
}
