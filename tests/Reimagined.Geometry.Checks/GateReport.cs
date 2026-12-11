using System.Diagnostics;
using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Geometry;

/// <summary>
/// Gate report for tools/territory/check_collision.py. Runs the PCB-derived flood fill under each
/// movement-rule variant and evaluates exits and Level-sheet points with the same mover the server will use.
/// </summary>
static class GateReport
{
    public static Vector3 Vec(JsonArray a) => new(a[0]!.GetValue<float>(), a[1]!.GetValue<float>(), a[2]!.GetValue<float>());
    public static List<Vector3> Points(JsonArray items) => items.Select(x => Vec(x!["position"]!.AsArray())).ToList();

    private static Matrix4x4 Mat(JsonObject exit)
    {
        var m = exit["matrix"]!.AsArray().Select(x => x!.GetValue<float>()).ToArray();
        return new Matrix4x4(m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7], m[8], m[9], m[10], m[11], m[12], m[13], m[14], m[15]);
    }

    /// <summary>Feet or body centre inside the exit box (cube [-half,half]^3 times the instance matrix; the client ColliderBox uses half = 1).</summary>
    public static bool InsideExit(JsonObject exit, Vector3 feet, float half)
    {
        if (!Matrix4x4.Invert(Mat(exit), out var inv)) return false;
        foreach (var lift in new[] { 0f, 0.9f })
        {
            var l = Vector3.Transform(feet + new Vector3(0, lift, 0), inv);
            if (MathF.Abs(l.X) <= half && MathF.Abs(l.Y) <= half && MathF.Abs(l.Z) <= half) return true;
        }
        return false;
    }

    public static IEnumerable<int> NodesInExit(PcbDerivedWalkGraph g, JsonObject exit, bool[] reach, float half)
    {
        for (var n = 0; n < g.NodeCount; n++) if (reach[n] && InsideExit(exit, g.NodePosition(n), half)) yield return n;
    }

    /// <summary>Pack without the given source kinds / labels (diagnostic re-floods only).</summary>
    private static CollisionPack Filter(CollisionPack pack, HashSet<CollisionSourceKind> kinds, HashSet<string> labels)
    {
        var keep = new List<int>();
        for (var t = 0; t < pack.TriangleCount; t++)
        {
            var s = pack.Sources[pack.SourceIndex[t]];
            if (!kinds.Contains(s.Kind) && !labels.Contains(s.Label)) keep.Add(t);
        }
        var v = new float[keep.Count * 9]; var m = new ulong[keep.Count]; var si = new uint[keep.Count];
        for (var i = 0; i < keep.Count; i++) { Array.Copy(pack.Vertices, keep[i] * 9, v, i * 9, 9); m[i] = pack.Materials[keep[i]]; si[i] = pack.SourceIndex[keep[i]]; }
        return new CollisionPack(v, m, si, pack.Sources);
    }

    public static int Run(string inputPath, string outputPath)
    {
        var input = JsonNode.Parse(File.ReadAllText(inputPath))!.AsObject();
        var sw = Stopwatch.StartNew();
        var pack = CollisionPack.Load(input["pack"]!.GetValue<string>());
        var loadMs = sw.Elapsed.TotalMilliseconds;
        var starts = input["starts"]!.AsArray();
        var startPoints = Points(starts);
        var exits = input["exits"]!.AsArray().Select(x => x!.AsObject()).ToList();
        var levels = input["levelPoints"]!.AsArray().Select(x => x!.AsObject()).ToList();
        var results = new JsonArray();
        var worlds = new Dictionary<string, CollisionWorld>();
        foreach (var vNode in input["variants"]!.AsArray())
        {
            var v = vNode!.AsObject();
            var policy = new MaterialPolicy { RequireAnyMask = v["requireAnyMask"]?.GetValue<ulong>() ?? 0, IgnoreAnyMask = v["ignoreAnyMask"]?.GetValue<ulong>() ?? 0 };
            var dropKinds = v["dropSourceKinds"]?.AsArray().Select(x => (CollisionSourceKind)x!.GetValue<int>()).ToHashSet() ?? [];
            var dropLabels = v["dropSources"]?.AsArray().Select(x => x!.GetValue<string>()).ToHashSet(StringComparer.Ordinal) ?? [];
            var pkey = $"{policy.RequireAnyMask}/{policy.IgnoreAnyMask}/{string.Join(',', dropKinds)}/{dropLabels.Count}/{v["name"]}";
            if (!worlds.TryGetValue(pkey, out var world))
                worlds[pkey] = world = new CollisionWorld(dropKinds.Count + dropLabels.Count == 0 ? pack : Filter(pack, dropKinds, dropLabels), policy);
            var settings = new MoveSettings
            {
                StepHeight = v["stepHeight"]?.GetValue<float>() ?? new MoveSettings().StepHeight,
                MaxSlopeDegrees = v["maxSlopeDegrees"]?.GetValue<float>() ?? new MoveSettings().MaxSlopeDegrees,
                Ledge = (v["ledge"]?.GetValue<string>() ?? "Drop") == "Block" ? LedgePolicy.Block : LedgePolicy.Drop,
                Radius = v["radius"]?.GetValue<float>() ?? new MoveSettings().Radius,
                Height = v["height"]?.GetValue<float>() ?? new MoveSettings().Height,
            };
            settings = settings with { SnapDown = MathF.Max(settings.SnapDown, settings.StepHeight + 0.1f), MaxSubstep = MathF.Min(settings.MaxSubstep, settings.Radius / 2) };
            // Optional flood-only pack (tools/territory/flood_bound.py: the pack clipped to the Map-sheet extent). Level points,
            // standability and support classes below still use the unclipped `world`.
            var floodWorld = world;
            if (v["floodPack"]?.GetValue<string>() is { } floodPackPath)
                floodWorld = new CollisionWorld(CollisionPack.Load(floodPackPath), policy);
            var mover = new CharacterMover(floodWorld, settings);
            var t0 = Stopwatch.GetTimestamp();
            var graph = PcbDerivedWalkGraph.Flood(mover, startPoints, out var startNodes, 0.5f, v["maxNodes"]?.GetValue<int>() ?? 3_000_000, validateSteps: []);
            var floodMs = Stopwatch.GetElapsedTime(t0).TotalMilliseconds;
            var all = graph.Reachable(startNodes);
            if (v["dumpNodes"]?.GetValue<string>() is { } dump)
            {
                // reachable node centres as float32 x,y,z (diagnostics only)
                Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(dump))!);
                using var bw = new BinaryWriter(File.Create(dump));
                for (var n = 0; n < graph.NodeCount; n++)
                    if (all[n]) { var p = graph.NodePosition(n); bw.Write(p.X); bw.Write(p.Y); bw.Write(p.Z); }
            }
            var cells = new HashSet<(int, int)>();
            var landCells = new HashSet<(int, int)>();
            var waterCells = new HashSet<(int, int)>();
            for (var n = 0; n < graph.NodeCount; n++)
            {
                var p = graph.NodePosition(n); var key = ((int)MathF.Floor(p.X * 2), (int)MathF.Floor(p.Z * 2));
                cells.Add(key);
                // support class of the node's floor triangle: water (0x800/0x8000 flag, or an LGB CollisionBox plane = sea-level plane) or other.
                // A cell counts as land when at least one node in it has a non-water floor; water-only when every node in it is water support.
                var water = world.TryGetGround(p.X, p.Z, p.Y + 0.1f, p.Y - 0.1f, settings.MinStandNormalY, out _, out var sft)
                    && ((pack.Materials[sft] & 0x8800UL) != 0 || pack.Sources[pack.SourceIndex[sft]].Label.EndsWith("|collisionbox-plane", StringComparison.Ordinal));
                if (water) waterCells.Add(key); else landCells.Add(key);
            }
            var waterOnlyCells = waterCells.Count(k => !landCells.Contains(k));
            // exits
            var exitOut = new JsonArray(); var exitNodes = new List<HashSet<int>>();
            foreach (var e in exits)
            {
                var strict = NodesInExit(graph, e, all, 1f).ToHashSet();   // ColliderBox: local bounds [-1,1]^3 (FFXIVClientStructs Collider.cs)
                var half = NodesInExit(graph, e, all, 0.5f).Count();
                exitNodes.Add(strict);
                var centre = new Vector3(Mat(e).M41, Mat(e).M42, Mat(e).M43);
                var nearest = float.PositiveInfinity;
                for (var n = 0; n < graph.NodeCount; n++) if (all[n]) nearest = MathF.Min(nearest, Vector3.Distance(graph.NodePosition(n), centre));
                exitOut.Add(new JsonObject { ["id"] = e["id"]!.DeepClone(), ["territoryType"] = e["territoryType"]?.DeepClone(),
                    ["reachedStrict"] = strict.Count > 0, ["nodesInsideStrict"] = strict.Count, ["nodesInsideHalfCube"] = half,
                    ["nearestReachableToCentreM"] = float.IsFinite(nearest) ? Math.Round(nearest, 2) : null });
            }
            // per start
            var startOut = new JsonArray();
            var startExtra = new (int nodes, JsonArray? others)[startNodes.Length];
            for (var i = 0; i < startNodes.Length; i++)
            {
                var reached = new JsonArray();
                if (startNodes[i] >= 0)
                {
                    var r = graph.Reachable([startNodes[i]]);
                    var otherStarts = new JsonArray();
                    for (var k = 0; k < startNodes.Length; k++) if (k != i && startNodes[k] >= 0 && r[startNodes[k]]) otherStarts.Add(JsonValue.Create(k));
                    startExtra[i] = (r.Count(x => x), otherStarts);
                    for (var k = 0; k < exits.Count; k++) if (exitNodes[k].Any(n => r[n])) reached.Add(exits[k]["id"]!.DeepClone());
                }
                startOut.Add(new JsonObject { ["id"] = starts[i]!["id"]!.DeepClone(), ["snapped"] = startNodes[i] >= 0, ["exitsReached"] = reached,
                    ["reachableNodes"] = startExtra[i].nodes, ["startsReached"] = startExtra[i].others ?? new JsonArray() });
            }
            // Level points
            var levelOut = new JsonArray(); var byType = new SortedDictionary<int, int[]>();
            foreach (var l in levels)
            {
                var p = Vec(l["position"]!.AsArray());
                var floor = world.TryGetGround(p.X, p.Z, p.Y + 0.1f, p.Y - 0.1f, settings.MinStandNormalY, out var fy, out var ft);
                var any = world.TryGetNearestSurface(p.X, p.Y, p.Z, 0.1f, out var sy, out var st);
                var node = graph.FindNode(floor ? new Vector3(p.X, fy, p.Z) : p, 1f);
                var reachable = node >= 0 && all[node];
                var type = l["type"]!.GetValue<int>();
                if (!byType.TryGetValue(type, out var c)) byType[type] = c = new int[4];
                c[0]++; if (floor) c[1]++; if (any) c[2]++; if (reachable) c[3]++;
                levelOut.Add(new JsonObject { ["row"] = l["row"]!.DeepClone(), ["type"] = type, ["standableFloorWithin0_1"] = floor,
                    ["anySurfaceWithin0_1"] = any, ["anySurfaceNormalY"] = any ? Math.Round(world.NormalY(st), 3) : null,
                    ["floorNormalY"] = floor ? Math.Round(world.NormalY(ft), 3) : null,
                    ["floorSource"] = floor ? pack.Sources[pack.SourceIndex[ft]].Label : null, ["reachable"] = reachable });
            }
            results.Add(new JsonObject
            {
                ["name"] = v["name"]!.DeepClone(), ["settings"] = JsonSerializer.SerializeToNode(new { settings.Radius, settings.Height, settings.StepHeight, settings.MaxSlopeDegrees,
                    settings.SnapDown, settings.MaxSubstep, settings.StepDepth, Ledge = settings.Ledge.ToString(), settings.MaxDrop }),
                ["policy"] = new JsonObject { ["requireAnyMask"] = policy.RequireAnyMask, ["ignoreAnyMask"] = policy.IgnoreAnyMask },
                ["graphNodes"] = graph.NodeCount, ["truncated"] = graph.Truncated, ["reachableNodes"] = all.Count(x => x),
                ["areaM2"] = cells.Count * 0.25, ["areaLandSupportM2"] = landCells.Count * 0.25, ["areaWaterOnlyM2"] = waterOnlyCells * 0.25, ["floodPack"] = v["floodPack"]?.DeepClone(), ["floodMs"] = Math.Round(floodMs), ["exits"] = exitOut,
                ["exitsReachedStrict"] = exitOut.Count(e => e!["reachedStrict"]!.GetValue<bool>()), ["starts"] = startOut,
                ["levelByType"] = JsonSerializer.SerializeToNode(byType.ToDictionary(k => k.Key.ToString(), k => new { rows = k.Value[0], standableFloorWithin0_1 = k.Value[1], anySurfaceWithin0_1 = k.Value[2], reachable = k.Value[3] })),
                ["levelPoints"] = levelOut,
            });
            Console.WriteLine($"{v["name"]}: nodes={graph.NodeCount} area={cells.Count * 0.25}m2 exits={exitOut.Count(e => e!["reachedStrict"]!.GetValue<bool>())}/{exits.Count} flood={floodMs:F0}ms");
        }
        var output = new JsonObject { ["tool"] = "Reimagined.Geometry.Checks --report", ["packLoadMs"] = Math.Round(loadMs), ["variants"] = results,
            ["graphProvenance"] = PcbDerivedWalkGraph.Provenance };
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(outputPath))!);
        File.WriteAllText(outputPath, output.ToJsonString(new JsonSerializerOptions { WriteIndented = false }));
        return 0;
    }
}
