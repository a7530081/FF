using System.Numerics;
using Reimagined.Geometry;
using Reimagined.Runs;

namespace Reimagined.Server;

/// <summary>
/// Walkable regions of a territory for route planning (rule "route-regions-v1", 2026-12-05). A territory is not one place: the airship-landing level
/// of 130 is joined to the town levels only by lift warps. A <see cref="Region"/> is the set of cells a body standing at a seed can walk to under
/// the player's mover rule (an uncapped flood fill, <see cref="PcbDerivedWalkGraph"/>, the graph the chain walker plans on). A point belongs to the
/// first known region that has a cell at it; otherwise a new region is flooded from it. Regions are kept for the life of the process (a town is
/// flooded about once per region). Edges of the flood are directed, so after a one-way drop two seeds of one connected area can read as two regions
/// (more edges than necessary, never fewer). Only town and indoor maps are flooded; open fields and unserved territories have no regions and every
/// query answers <see cref="Reach.Unknown"/>, which the router treats as reachable, as it does a flood that hit its node cap.
/// </summary>
public sealed class RouteReach
{
    public enum Reach { Yes, No, Unknown }

    public sealed class Region
    {
        public required int Territory { get; init; }
        public required int Id { get; init; }
        public required PcbDerivedWalkGraph Graph { get; init; }
        public required Vector3 Seed { get; init; }
        public required double BuildMs { get; init; }
        public override string ToString() => $"{Territory}#{Id} from {Seed} ({Graph.NodeCount} cells{(Graph.Truncated ? ", truncated" : "")})";
    }

    private readonly TerritoryCatalog territories;
    private readonly Dictionary<int, List<Region>> regions = [];
    private readonly Dictionary<int, object> gates = [];
    private readonly HashSet<int> pending = [];
    private readonly Dictionary<(int, int, int, int), Region> aliases = [];
    private static (int, int, int, int) AliasKey(int t, Vector3 p) => (t, (int)MathF.Round(p.X), (int)MathF.Round(p.Y), (int)MathF.Round(p.Z));
    /// <summary>Node cap of a region flood: the largest town measured is 170,000 cells; the Gridania map has an open plane that reaches the 3,000,000 default after 177 s. A capped region answers Unknown.</summary>
    public const int MaxCells = 250_000;
    public int Floods { get; private set; }
    /// <summary>Floods that found their start cell inside a known region (wasted, not stored).</summary>
    public int Duplicates { get; private set; }
    public double FloodMs { get; private set; }
    /// <summary>The regions built so far in a territory (checks and diagnostics).</summary>
    public IReadOnlyList<Region> Built(int territory) { lock (Gate(territory)) return regions.TryGetValue(territory, out var l) ? l.ToArray() : []; }

    public RouteReach(TerritoryCatalog territories) => this.territories = territories;

    /// <summary>True for town and indoor maps (flooded); false for open fields and unserved territories (answered Unknown).</summary>
    public bool Applies(int territory) => territories.Maps.ContainsKey(territory);

    private object Gate(int territory) { lock (gates) { if (!gates.TryGetValue(territory, out var g)) gates[territory] = g = new object(); return g; } }

    private static bool Holds(Region r, Vector3 p)
    {
        // A standing body is not always on a flooded cell (the flood skips a cell whose edges the mover refuses): look at the cells within 1 m as well.
        for (var dx = -2; dx <= 2; dx++)
            for (var dz = -2; dz <= 2; dz++)
                if (r.Graph.FindNode(p + new Vector3(dx * 0.5f, 0, dz * 0.5f), 1.5f) >= 0) return true;
        return false;
    }

    private Region? Known(int territory, Vector3 p)
    {
        lock (Gate(territory))
            return aliases.TryGetValue(AliasKey(territory, p), out var alias) ? alias : regions.TryGetValue(territory, out var list) ? list.FirstOrDefault(r => Holds(r, p)) : null;
    }

    /// <summary>The region the point lies in (flooded now when none is known; waits for a background build of the same territory). Null when the territory is not flooded or the point cannot be stood on.</summary>
    public Region? RegionOf(int territory, Vector3 p)
    {
        if (!Applies(territory)) return null;
        lock (Gate(territory))
        {
            if (Known(territory, p) is { } known) return known;
            var watch = System.Diagnostics.Stopwatch.StartNew();
            var graph = PcbDerivedWalkGraph.Flood(territories.Maps[territory].Collision.Mover, [p + new Vector3(0, 0.5f, 0)], out var nodes, maxNodes: MaxCells);
            if (nodes[0] < 0) return null;
            if (!regions.TryGetValue(territory, out var list)) regions[territory] = list = [];
            // The flood's own start cell may lie in a region already known (the seed was just not on a flooded cell): that flood was a duplicate.
            if (list.FirstOrDefault(r => r.Graph.FindNode(graph.NodePosition(nodes[0]), 0.3f) >= 0) is { } twin)
            {
                Duplicates++;
                aliases[AliasKey(territory, p)] = twin;
                return twin;
            }
            var region = new Region { Territory = territory, Id = list.Count + 1, Graph = graph, Seed = p, BuildMs = watch.Elapsed.TotalMilliseconds };
            list.Add(region);
            Floods++; FloodMs += region.BuildMs;
            if (Environment.GetEnvironmentVariable("FFXIV_SERVER_ROUTE_TRACE") == "1") Console.WriteLine($"ROUTE-REGION {region} {region.BuildMs:F0} ms");
            return region;
        }
    }

    /// <summary>Build the region around a standing body in the background (once per unknown region), so the first "go to" does not wait for the flood.</summary>
    public void Prewarm(int territory, Vector3 p)
    {
        // E14 (Server.Checks integration_failure, MEASURED with the tick split in work/e14/s1): Prewarm runs on the authority tick
        // (StoryQuestHost.Tick, 10 Hz). Known() takes the territory gate, and the background flood started by the previous Prewarm holds
        // that gate for its whole build (16-56 s for Ul'dah 130), so the tick thread waited on it: "Slow tick ... story 30351 ms". Now the
        // tick never waits: a running build of this territory (pending, or the gate held) means "try again at a later check".
        if (!Applies(territory)) return;
        lock (pending) { if (pending.Contains(territory)) return; }
        var gate = Gate(territory);
        if (!Monitor.TryEnter(gate)) return;
        try { if (Known(territory, p) is not null) return; }
        finally { Monitor.Exit(gate); }
        lock (pending) { if (!pending.Add(territory)) return; }
        ThreadPool.QueueUserWorkItem(_ =>
        {
            try { RegionOf(territory, p); }
            catch (Exception error) when (error is IOException or InvalidDataException or InvalidOperationException) { }
            finally { lock (pending) pending.Remove(territory); }
        });
    }

    /// <summary>Can a body in this region walk to within <paramref name="reach"/> of <paramref name="goal"/> (the chain walker's height rule)? A null region (not flooded) answers Unknown.</summary>
    public static Reach ToPoint(Region? region, Vector3 goal, float reach)
    {
        if (region is null) return Reach.Unknown;
        var g = region.Graph;
        for (var n = 0; n < g.NodeCount; n++)
        {
            var p = g.NodePosition(n);
            if (TerritoryNpcs.Planar(p, goal) < reach - 0.3f && MathF.Abs(p.Y - goal.Y) < StoryBook.VerticalTolerance - 1) return Reach.Yes;
        }
        return g.Truncated ? Reach.Unknown : Reach.No;
    }

    /// <summary>Can a body in this region walk into the trigger volume of an exit?</summary>
    public static Reach ToExit(Region? region, TerritoryExit exit)
    {
        if (region is null) return Reach.Unknown;
        var g = region.Graph;
        for (var n = 0; n < g.NodeCount; n++)
            if (exit.Contains(g.NodePosition(n) + new Vector3(0, 0.9f, 0))) return Reach.Yes;
        return g.Truncated ? Reach.Unknown : Reach.No;
    }

    /// <summary>From a standing point: the region of the point, then <see cref="ToPoint"/>.</summary>
    public Reach Walkable(int territory, Vector3 from, Vector3 goal, float reach) => ToPoint(RegionOf(territory, from), goal, reach);
}
