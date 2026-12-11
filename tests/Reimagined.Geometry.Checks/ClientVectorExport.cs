using System.Diagnostics;
using System.Globalization;
using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Geometry;

/// <summary>
/// Additive export modes for the client port (src/Reimagined.Client/TerritoryCollision.gd).
///   --export-vectors &lt;gate-input.json&gt; &lt;out.json&gt; [seed]
///       Reference results of the C# library (ground, move, chained walks, raycast, line of sight, stand checks)
///       on a baked pack, for tests/client/TerritoryCollisionCheck.gd.
///   --export-routes &lt;gate-input.json&gt; &lt;out.json&gt; &lt;x,y,z&gt; [&lt;x,y,z&gt; ...]
///       A* routes over the PCB-derived walk graph from each given start to every ExitRange of the pack,
///       for tests/client/TerritoryTownCheck.gd. Engineering data, not a navmesh.
/// Neither mode changes any existing behaviour of this checks project.
/// </summary>
static class ClientVectorExport
{
    private static JsonArray V(Vector3 v) => new(v.X, v.Y, v.Z);

    private static (CollisionPack pack, CollisionWorld world, CharacterMover mover, JsonObject input) Open(string inputPath)
    {
        var input = JsonNode.Parse(File.ReadAllText(inputPath))!.AsObject();
        var pack = CollisionPack.Load(input["pack"]!.GetValue<string>());
        var world = new CollisionWorld(pack);
        return (pack, world, new CharacterMover(world, new MoveSettings()), input);
    }

    public static int Run(string[] args)
    {
        if (args[0] == "--export-vectors" && args.Length is 3 or 4)
            return Vectors(args[1], args[2], args.Length == 4 ? int.Parse(args[3], CultureInfo.InvariantCulture) : 17);
        if (args[0] == "--export-routes" && args.Length >= 4)
            return Routes(args[1], args[2], args.Skip(3).Select(Parse).ToList());
        Console.Error.WriteLine("usage: --export-vectors <gate-input> <out> [seed] | --export-routes <gate-input> <out> <x,y,z>...");
        return 2;
    }

    private static Vector3 Parse(string s)
    {
        var p = s.Split(',').Select(x => float.Parse(x, CultureInfo.InvariantCulture)).ToArray();
        return new Vector3(p[0], p[1], p[2]);
    }

    private static int Vectors(string inputPath, string outputPath, int seed)
    {
        var sw = Stopwatch.StartNew();
        var (pack, world, mover, input) = Open(inputPath);
        var settings = mover.Settings;
        var starts = GateReport.Points(input["starts"]!.AsArray());
        var graph = PcbDerivedWalkGraph.Flood(mover, starts, out var startNodes, validateSteps: []);
        var reach = graph.Reachable(startNodes);
        var nodes = Enumerable.Range(0, graph.NodeCount).Where(n => reach[n]).ToArray();
        var rng = new Random(seed);
        Vector3 Node() => graph.NodePosition(nodes[rng.Next(nodes.Length)]);
        Vector3 Dir() { var a = rng.NextSingle() * MathF.Tau; return new Vector3(MathF.Cos(a), 0, MathF.Sin(a)); }

        // Ground: graph positions with offsets (multi-level), and uniform points over the pack bounds.
        var ground = new JsonArray();
        for (var i = 0; i < 2000; i++)
        {
            Vector3 p;
            if (i % 4 == 3) p = new Vector3(pack.BoundsMin.X + rng.NextSingle() * (pack.BoundsMax.X - pack.BoundsMin.X), pack.BoundsMin.Y + rng.NextSingle() * (pack.BoundsMax.Y - pack.BoundsMin.Y),
                pack.BoundsMin.Z + rng.NextSingle() * (pack.BoundsMax.Z - pack.BoundsMin.Z));
            else p = Node() + new Vector3(rng.NextSingle() - 0.5f, (rng.NextSingle() - 0.3f) * 8f, rng.NextSingle() - 0.5f);
            var top = p.Y + (i % 2 == 0 ? settings.StepHeight : 0.1f);
            var bottom = p.Y - (i % 3 == 0 ? settings.MaxDrop : settings.SnapDown);
            var ok = world.TryGetGround(p.X, p.Z, top, bottom, settings.MinStandNormalY, out var gy, out var tri);
            ground.Add(new JsonObject { ["x"] = p.X, ["z"] = p.Z, ["top"] = top, ["bottom"] = bottom, ["ok"] = ok, ["y"] = ok ? gy : 0, ["tri"] = tri });
        }

        // Single moves: frame-sized to mount-sized displacements from reachable positions in random directions.
        float[] lengths = [0.0667f, 0.0667f, 0.133f, 0.2f, 0.333f, 0.667f, 1.5f];
        var moves = new JsonArray();
        var moveTicks = 0L; var moveCount = 0;
        for (var i = 0; i < 3000; i++)
        {
            var p = Node();
            if (i % 5 == 4) { var r0 = mover.Move(p, Dir() * 2.5f); p = r0.Position; } // start beside walls more often
            var d = Dir() * lengths[i % lengths.Length];
            var t0 = Stopwatch.GetTimestamp();
            var r = mover.Move(p, d);
            moveTicks += Stopwatch.GetTimestamp() - t0; moveCount++;
            moves.Add(new JsonObject { ["from"] = V(p), ["delta"] = new JsonArray(d.X, d.Z), ["to"] = V(r.Position), ["blocked"] = r.Blocked, ["dropped"] = r.Dropped, ["substeps"] = r.Substeps, ["grounded"] = r.Grounded });
        }

        // Chained walks at town speed (4 m/s, 60 Hz) with direction changes; every step recorded.
        var walks = new JsonArray();
        for (var w = 0; w < 24; w++)
        {
            var p = Node(); var dir = Dir(); var start = p;
            var steps = new JsonArray();
            for (var i = 0; i < 240; i++)
            {
                if (i % 40 == 0 && i > 0) dir = Dir();
                var r = mover.Move(p, dir * (4f / 60f));
                steps.Add(new JsonObject { ["delta"] = new JsonArray(dir.X * (4f / 60f), dir.Z * (4f / 60f)), ["to"] = V(r.Position), ["blocked"] = r.Blocked, ["dropped"] = r.Dropped, ["grounded"] = r.Grounded });
                p = r.Position;
            }
            walks.Add(new JsonObject { ["from"] = V(start), ["steps"] = steps });
        }

        // Segment raycasts (any solid face) and line of sight (0x4000), from eye height to nearby points.
        var rays = new JsonArray();
        for (var i = 0; i < 2000; i++)
        {
            var a = Node() + new Vector3(0, 0.5f + rng.NextSingle() * 2.5f, 0);
            var b = a + Dir() * (1 + rng.NextSingle() * 25) + new Vector3(0, (rng.NextSingle() - 0.5f) * 10, 0);
            var hit = world.Raycast(a, b, out var f, out var tri);
            var los = world.HasLineOfSight(a, b);
            rays.Add(new JsonObject { ["a"] = V(a), ["b"] = V(b), ["hit"] = hit, ["fraction"] = hit ? f : 1, ["tri"] = tri, ["los"] = los });
        }

        // Stand and snap checks.
        var stand = new JsonArray();
        for (var i = 0; i < 1000; i++)
        {
            var p = Node() + new Vector3((rng.NextSingle() - 0.5f) * 1.5f, (rng.NextSingle() - 0.5f) * 0.3f, (rng.NextSingle() - 0.5f) * 1.5f);
            var can = mover.CanStandAt(p);
            var snapped = mover.TrySnapToGround(p, out var feet);
            stand.Add(new JsonObject { ["p"] = V(p), ["canStand"] = can, ["snapOk"] = snapped, ["snapY"] = snapped ? feet.Y : 0 });
        }

        var output = new JsonObject
        {
            ["tool"] = "Reimagined.Geometry.Checks --export-vectors",
            ["pack"] = input["pack"]!.DeepClone(), ["bg"] = input["bgName"]!.DeepClone(), ["seed"] = seed,
            ["triangles"] = pack.TriangleCount,
            ["boundsMin"] = V(pack.BoundsMin), ["boundsMax"] = V(pack.BoundsMax),
            ["grid"] = new JsonObject { ["cellSize"] = world.CellSize, ["originX"] = world.OriginX, ["originZ"] = world.OriginZ, ["cellsX"] = world.CellsX, ["cellsZ"] = world.CellsZ },
            ["settings"] = JsonSerializer.SerializeToNode(new { settings.Radius, settings.Height, settings.StepHeight, settings.MaxSlopeDegrees, settings.SnapDown,
                settings.MaxSubstep, settings.StepDepth, Ledge = settings.Ledge.ToString(), settings.MaxDrop, settings.MinStandNormalY,
                settings.DescentSlope, settings.DescentMaxDrop }),
            ["csharpMicrosecondsPerMove"] = Math.Round(moveTicks * 1e6 / Stopwatch.Frequency / Math.Max(1, moveCount), 2),
            ["ground"] = ground, ["moves"] = moves, ["walks"] = walks, ["rays"] = rays, ["stand"] = stand,
            ["note"] = "Reference vectors from the C# library (float32). Engineering data for the client port check.",
        };
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(outputPath))!);
        File.WriteAllText(outputPath, output.ToJsonString());
        Console.WriteLine($"exported {ground.Count} ground, {moves.Count} moves, {walks.Count} walks, {rays.Count} rays, {stand.Count} stand to {outputPath} in {sw.ElapsedMilliseconds} ms");
        return 0;
    }

    private static int Routes(string inputPath, string outputPath, List<Vector3> from)
    {
        var (pack, world, mover, input) = Open(inputPath);
        var starts = GateReport.Points(input["starts"]!.AsArray());
        starts.AddRange(from);
        var graph = PcbDerivedWalkGraph.Flood(mover, starts, out var startNodes);
        var reach = graph.Reachable(startNodes);
        var exits = input["exits"]!.AsArray().Select(x => x!.AsObject()).ToList();
        var result = new JsonArray();
        for (var s = 0; s < from.Count; s++)
        {
            var startNode = startNodes[starts.Count - from.Count + s];
            var routes = new JsonArray();
            foreach (var exit in exits)
            {
                var m = exit["matrix"]!.AsArray().Select(x => x!.GetValue<float>()).ToArray();
                var centre = new Vector3(m[12], m[13], m[14]);
                // the reachable node inside the [-1,1]^3 exit box nearest to its centre
                var goal = GateReport.NodesInExit(graph, exit, reach, 1f).OrderBy(n => Vector3.Distance(graph.NodePosition(n), centre)).ThenBy(n => n).DefaultIfEmpty(-1).First();
                var path = startNode >= 0 && goal >= 0 ? graph.FindPath(startNode, goal) : null;
                var points = new JsonArray();
                if (path != null)
                {
                    // every graph node (each edge was validated by the flood from a node centre)
                    for (var i = 0; i < path.Length; i++) points.Add(V(graph.NodePosition(path[i])));
                }
                routes.Add(new JsonObject { ["exit"] = exit["id"]!.DeepClone(), ["territoryType"] = exit["territoryType"]?.DeepClone(), ["ok"] = path != null,
                    ["nodes"] = path?.Length ?? 0, ["points"] = points });
            }
            // routes to the other given starts (e.g. spawn -> plaza aetheryte)
            var toStarts = new JsonArray();
            for (var t = 0; t < from.Count; t++)
            {
                if (t == s) continue;
                var goal = startNodes[starts.Count - from.Count + t];
                var path = startNode >= 0 && goal >= 0 ? graph.FindPath(startNode, goal) : null;
                var points = new JsonArray();
                if (path != null) for (var i = 0; i < path.Length; i++) points.Add(V(graph.NodePosition(path[i])));
                toStarts.Add(new JsonObject { ["to"] = V(from[t]), ["ok"] = path != null, ["points"] = points });
            }
            result.Add(new JsonObject { ["start"] = V(from[s]), ["snapped"] = startNode >= 0, ["routes"] = routes, ["toStarts"] = toStarts });
        }
        var output = new JsonObject { ["tool"] = "Reimagined.Geometry.Checks --export-routes", ["pack"] = input["pack"]!.DeepClone(), ["bg"] = input["bgName"]!.DeepClone(),
            ["graphProvenance"] = PcbDerivedWalkGraph.Provenance, ["graphNodes"] = graph.NodeCount, ["starts"] = result };
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(outputPath))!);
        File.WriteAllText(outputPath, output.ToJsonString());
        Console.WriteLine($"exported routes for {from.Count} start(s) x {exits.Count} exits to {outputPath}");
        return 0;
    }
}
