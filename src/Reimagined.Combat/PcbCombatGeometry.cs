using System.Numerics;
using Reimagined.Geometry;

namespace Reimagined.Combat;

/// <summary>A combat scene bound to original collision: the route's local combat frame placed at Origin (FFXIV world metres) in a territory pack.</summary>
public sealed record CombatSceneBinding(string SceneKey, int TerritoryId, string BgName, Vector3 Origin, string OriginSource);

public static class CombatScenes
{
    /// <summary>Toto-Rak: the client places the scene so native (224,-39.29175,-144) is the local origin (Main.gd map_center, no rotation).</summary>
    public static readonly CombatSceneBinding TotoRak = new("totorak", 1039, "f1r1", new Vector3(224f, -39.29175f, -144f),
        "src/Reimagined.Client/Main.gd map_center (scene placed at native - map_center) for the default Toto-Rak scene");
    /// <summary>Flood radius of the derived walk graph around bound combat spawns (metres).</summary>
    public const float GraphRadius = 45f;
}

/// <summary>
/// One territory's baked original collision (RCOL pack from tools/territory/bake_collision.py), loaded once and
/// shared read-only by every party, town presence and check that uses the territory. The derived walk graph is
/// optional: it is built on demand (synchronously or in the background) and movement works without it.
/// </summary>
public sealed class TerritoryCollision
{
    private PcbDerivedWalkGraph? graph;
    private Task? graphTask;
    private readonly object graphSync = new();

    public string Name { get; }
    public string PackPath { get; }
    public CollisionWorld World { get; }
    public CharacterMover Mover { get; }
    public TimeSpan LoadTime { get; }
    public TimeSpan GraphBuildTime { get; private set; }

    private TerritoryCollision(string name, string packPath, CollisionWorld world, TimeSpan loadTime)
    {
        Name = name; PackPath = packPath; World = world; Mover = new CharacterMover(world); LoadTime = loadTime;
    }

    /// <summary>Wrap an already-built world (synthetic checks).</summary>
    public static TerritoryCollision FromWorld(CollisionWorld world, string name) => new(name, "", world, TimeSpan.Zero);

    public static TerritoryCollision Load(string packPath, string? name = null)
    {
        var watch = System.Diagnostics.Stopwatch.StartNew();
        var world = new CollisionWorld(CollisionPack.Load(packPath));
        return new TerritoryCollision(name ?? Path.GetFileName(Path.GetDirectoryName(Path.GetDirectoryName(Path.GetFullPath(packPath)))!) ?? "",
            packPath, world, watch.Elapsed);
    }

    /// <summary>The walk graph when it has been built, otherwise null (callers fall back to sliding straight moves).</summary>
    public PcbDerivedWalkGraph? WalkGraph => Volatile.Read(ref graph);

    /// <summary>Build the derived walk graph now (blocking). Later calls return the same graph.</summary>
    public PcbDerivedWalkGraph BuildWalkGraph(IReadOnlyList<Vector3> worldStarts, float maxRadius = float.PositiveInfinity)
    {
        Task? pending;
        lock (graphSync) pending = graphTask;
        pending?.Wait();
        lock (graphSync)
        {
            if (graph is not null) return graph;
            var watch = System.Diagnostics.Stopwatch.StartNew();
            var built = PcbDerivedWalkGraph.Flood(Mover, worldStarts, out _, maxRadius: maxRadius);
            GraphBuildTime = watch.Elapsed;
            Volatile.Write(ref graph, built);
            return built;
        }
    }

    /// <summary>Start building the walk graph on a pool thread (startup). Movement works before it finishes.</summary>
    public Task StartWalkGraph(IReadOnlyList<Vector3> worldStarts, float maxRadius = float.PositiveInfinity)
    {
        lock (graphSync)
        {
            if (graphTask is not null) return graphTask;
            if (graph is not null) return graphTask = Task.CompletedTask;
            var starts = worldStarts.ToArray();
            return graphTask = Task.Run(() =>
            {
                var watch = System.Diagnostics.Stopwatch.StartNew();
                var built = PcbDerivedWalkGraph.Flood(Mover, starts, out _, maxRadius: maxRadius);
                lock (graphSync)
                {
                    GraphBuildTime = watch.Elapsed;
                    Volatile.Write(ref graph, built);
                }
            });
        }
    }
}

/// <summary>
/// <see cref="ICombatGeometry3D"/> over original PCB collision. Combat coordinates are a per-scene local frame:
/// world = local + <see cref="Origin"/> (a translation; no rotation is needed for the scenes bound so far).
/// One instance per combat world (it owns A* scratch buffers); the <see cref="TerritoryCollision"/> is shared.
/// </summary>
public sealed class PcbCombatGeometry : ICombatGeometry3D
{
    /// <summary>Line of sight is tested between points this far above each character's feet (chest height).</summary>
    public const float SightHeight = 1.4f;
    private const float GroundAbove = 1f, GroundBelow = 6f;
    private readonly PcbDerivedWalkGraph.PathScratch scratch = new();
    private readonly List<int> nodePath = [];
    private readonly float minNormalY;

    public TerritoryCollision Territory { get; }
    /// <summary>World position (FFXIV native metres, Y up) of local combat point (0,0,0).</summary>
    public Vector3 Origin { get; }

    public PcbCombatGeometry(TerritoryCollision territory, Vector3 origin)
    {
        Territory = territory; Origin = origin;
        minNormalY = territory.Mover.Settings.MinStandNormalY;
    }

    /// <summary>
    /// Walk graphs built per region on demand (open-field territories, where one graph for the whole map is too
    /// costly). Used only when the territory has no single prebuilt graph.
    /// </summary>
    public RegionalWalkGraphs? Regions { get; init; }

    public Vector3 ToWorld(CombatPoint p) => new((float)(p.X + Origin.X), (float)(p.Y + Origin.Y), (float)(p.Z + Origin.Z));
    public CombatPoint ToLocal(Vector3 w) => new(Round(w.X - (double)Origin.X), Round(w.Z - (double)Origin.Z), Round(w.Y - (double)Origin.Y));
    // float world coordinates carry ~1e-5 m noise; 1e-4 m keeps snapshots stable without affecting movement.
    private static double Round(double value) => Math.Round(value, 4);

    public bool TryGround(CombatPoint near, out CombatPoint grounded)
    {
        grounded = near;
        if (!near.IsFinite) return false;
        var w = ToWorld(near);
        if (!Territory.World.TryGetGround(w.X, w.Z, w.Y + GroundAbove, w.Y - GroundBelow, minNormalY, out var y, out _)) return false;
        grounded = ToLocal(new Vector3(w.X, y, w.Z)) with { X = near.X, Z = near.Z };
        return true;
    }

    // The point itself counts when the mover can stand there: TryGround takes the highest walkable surface up to 1 m above,
    // which under a low overhang (branches, slopes) is not where a placed field monster's feet are (65865 光蚊群 m140.3928815).
    public bool CanStand(CombatPoint position) =>
        TryGround(position, out var feet) && Territory.Mover.CanStandAt(ToWorld(feet)) ||
        position.IsFinite && Territory.Mover.CanStandAt(ToWorld(position));

    public bool HasLineOfSight(CombatPoint from, CombatPoint to)
    {
        if (!from.IsFinite || !to.IsFinite) return false;
        var a = ToWorld(TryGround(from, out var fa) ? fa : from);
        var b = ToWorld(TryGround(to, out var fb) ? fb : to);
        a.Y += SightHeight; b.Y += SightHeight;
        return Territory.World.HasLineOfSight(a, b);
    }

    public CombatMove Move(CombatPoint from, double dx, double dz)
    {
        if (!from.IsFinite || !double.IsFinite(dx) || !double.IsFinite(dz)) return new(from, false, true, false);
        var feet = ToWorld(from);
        // Feet must be on the ground for the mover; re-ground a point whose Y is stale (for example a legacy Y=0).
        // A foot held only by the mover's support ring (no walkable triangle right under the centre, e.g. 141 at
        // 123.53, 11.38, 251.54) is on the ground for the mover too; re-grounding it there found nothing and froze the actor.
        if (!Territory.World.TryGetGround(feet.X, feet.Z, feet.Y + 0.05f, feet.Y - 0.05f, minNormalY, out _, out _) &&
            !Territory.Mover.CanStandAt(feet))
        {
            // TryGround looks for a standable face under the exact centre only. The mover's own rule (TryGetSupport: centre, else the
            // 8-point support ring) also holds a body over a crack or steep sliver; a body there (140 at 251.11, 53.36, 108.61, a
            // walker stuck for 80 s) must be re-grounded by that rule, not frozen.
            if (TryGround(from, out var g)) feet = ToWorld(g);
            else if (Territory.Mover.TrySnapToGround(feet, out var snapped)) feet = snapped;
            else return new(from, false, true, false);
        }
        var result = Territory.Mover.Move(feet, new Vector3((float)dx, 0, (float)dz));
        var moved = MathF.Abs(result.Position.X - feet.X) + MathF.Abs(result.Position.Z - feet.Z) > 1e-5f;
        return new(moved ? ToLocal(result.Position) : @from with { Y = ToLocal(feet).Y }, moved, result.Blocked, result.Dropped);
    }

    public bool TryFindPath(CombatPoint from, CombatPoint to, List<CombatPoint> waypoints)
    {
        waypoints.Clear();
        var graph = Territory.WalkGraph ?? Regions?.For(ToWorld(from));
        if (graph is null) return false;
        var start = NearestNode(graph, ToWorld(from), 1.5f);
        var goal = NearestNode(graph, ToWorld(to), 2.5f);
        if (start < 0 || goal < 0 || !graph.TryFindPath(start, goal, scratch, nodePath)) return false;
        CollapseTurns(graph, waypoints);
        return true;
    }

    /// <summary>E12 (rule original-front-native-path-v2): outcome of <see cref="TryFindPathToward"/>.</summary>
    public enum TowardResult { None, Full, Partial, Pending }

    /// <summary>
    /// E12 (rule original-front-native-path-v2, implementation_choice). Like <see cref="TryFindPath"/>, for goals beyond one regional
    /// graph (a tile graph covers <see cref="RegionalWalkGraphs.Radius"/> m around its seed): when the goal is not on the graph, the
    /// route goes to the reachable node nearest the goal (planar) if that is at least <paramref name="minGain"/> m closer than the
    /// start (Partial; the caller re-plans from its end, where the next tile's graph is used). Pending: the graph of the start's tile
    /// is still being flooded (regional graphs are built on a background worker; e11-c5 skipped 35 roam targets on consecutive
    /// ticks right after a walk into a new tile).
    /// </summary>
    public TowardResult TryFindPathToward(CombatPoint from, CombatPoint to, List<CombatPoint> waypoints, float minGain = 8f)
    {
        waypoints.Clear();
        var graph = Territory.WalkGraph ?? Regions?.For(ToWorld(from));
        var building = Territory.WalkGraph is null && Regions is { Building: true };
        if (graph is null) return building ? TowardResult.Pending : TowardResult.None;
        var start = NearestNode(graph, ToWorld(from), 1.5f);
        if (start < 0) return building ? TowardResult.Pending : TowardResult.None;
        var goalW = ToWorld(to);
        var goal = NearestNode(graph, goalW, 2.5f);
        if (goal >= 0)
            return graph.TryFindPath(start, goal, scratch, nodePath) ? Collapse(TowardResult.Full) : TowardResult.None;
        var reach = graph.Reachable([start]);
        var startPos = graph.NodePosition(start);
        // E22 (S152 review P2, implementation_choice): the partial goal is ranked by 3D distance (planar ranking chose a node on the
        // y -40 collision surface 46 m below the goal as "0.3 m short"; 19 of 147 MOVETO in e18-s152). No height cutoff: far goals
        // are often at another height and a cutoff would bring back the e11-c5 roam skips.
        float Pd(Vector3 p) => Vector3.Distance(p, goalW);
        var best = -1; var bestD = Pd(startPos) - minGain;
        for (var n = 0; n < reach.Length; n++)
        {
            if (!reach[n]) continue;
            var d = Pd(graph.NodePosition(n));
            if (d < bestD) { bestD = d; best = n; }
        }
        if (best < 0) return building ? TowardResult.Pending : TowardResult.None;
        return graph.TryFindPath(start, best, scratch, nodePath) ? Collapse(TowardResult.Partial) : TowardResult.None;

        TowardResult Collapse(TowardResult r) { CollapseTurns(graph, waypoints); return r; }
    }

    private void CollapseTurns(PcbDerivedWalkGraph graph, List<CombatPoint> waypoints)
    {
        // Keep only the cells where the direction changes (straight runs collapse to their end points).
        for (var i = 1; i < nodePath.Count; i++)
        {
            var last = i == nodePath.Count - 1;
            if (!last)
            {
                var a = graph.NodePosition(nodePath[i - 1]); var b = graph.NodePosition(nodePath[i]); var c = graph.NodePosition(nodePath[i + 1]);
                var d1 = new Vector2(b.X - a.X, b.Z - a.Z); var d2 = new Vector2(c.X - b.X, c.Z - b.Z);
                if (MathF.Abs(d1.X * d2.Y - d1.Y * d2.X) < 1e-4f && Vector2.Dot(d1, d2) > 0) continue;
            }
            waypoints.Add(ToLocal(graph.NodePosition(nodePath[i])));
        }
    }

    /// <summary>Graph node of the point's cell, or of the nearest cell within radius (rings of cells, deterministic order).</summary>
    public static int NearestNode(PcbDerivedWalkGraph graph, Vector3 p, float radius)
    {
        var node = graph.FindNode(p);
        if (node >= 0) return node;
        var cell = graph.CellSize;
        var rings = (int)MathF.Ceiling(radius / cell);
        for (var ring = 1; ring <= rings; ring++)
        {
            var best = -1; var bestD = float.PositiveInfinity;
            for (var dz = -ring; dz <= ring; dz++)
            for (var dx = -ring; dx <= ring; dx++)
            {
                if (Math.Max(Math.Abs(dx), Math.Abs(dz)) != ring) continue;
                var n = graph.FindNode(new Vector3(p.X + dx * cell, p.Y, p.Z + dz * cell));
                if (n < 0) continue;
                var q = graph.NodePosition(n);
                var d = (q.X - p.X) * (q.X - p.X) + (q.Z - p.Z) * (q.Z - p.Z);
                if (d < bestD) { bestD = d; best = n; }
            }
            if (best >= 0) return best;
        }
        return -1;
    }
}

/// <summary>
/// On-demand regional walk graphs over one territory's collision. The map is cut into square tiles; the first route
/// request from a tile floods (play-validated, <see cref="PcbDerivedWalkGraph.Flood"/>) a graph within
/// <see cref="Radius"/> of the requesting point on a single background worker, and later requests from that tile
/// use it. Until it is ready callers get null and fall back to straight moves. Least recently used tiles are dropped
/// beyond <see cref="Capacity"/>. Thread-safe: requests come from the tick thread, builds run on the pool.
/// </summary>
public sealed class RegionalWalkGraphs
{
    public const float TileSize = 32f;
    /// <summary>Covers the whole tile from any point inside it (the diagonal is 45 m) plus a margin for goals.</summary>
    public const float Radius = 56f;
    public const int Capacity = 24;
    /// <summary>
    /// A flood smaller than this was seeded on an isolated ledge or prop (the first requester's point decides the seed):
    /// it is discarded and the tile is rebuilt from a later requester after <see cref="RetryRequests"/> requests.
    /// </summary>
    public const int MinNodes = 64, RetryRequests = 120;
    /// <summary>
    /// A tile keeps up to this many floods (regional-graph-seeds-v2, 2026-12-05). A graph is returned only to a requester it
    /// contains (a node within <see cref="ContainRadius"/>, the same test TryFindPath uses for its start node); a requester outside
    /// every graph of its tile seeds another flood from its own point. Before, the first requester's flood served the whole tile:
    /// QB18's start sits in a 116-node pocket, and when it seeded the tile the golem outside it never found a route.
    /// </summary>
    public const int MaxSeedsPerTile = 4;
    public const float ContainRadius = 1.5f, SameSeedMeters = 2f;

    private sealed class Entry
    {
        public readonly List<PcbDerivedWalkGraph> Graphs = [];
        public readonly List<Vector3> Seeds = [];
        public PcbDerivedWalkGraph? Graph => Graphs.Count == 0 ? null : Graphs.MaxBy(g => g.NodeCount);
        public long LastUse, RetryAt;
        public bool Building;
    }

    private static bool Contains(PcbDerivedWalkGraph graph, Vector3 p) => PcbCombatGeometry.NearestNode(graph, p, ContainRadius) >= 0;

    private readonly TerritoryCollision territory;
    private readonly Dictionary<(int, int), Entry> tiles = [];
    private readonly object sync = new();
    private readonly SemaphoreSlim worker = new(1, 1);
    private long clock;

    public RegionalWalkGraphs(TerritoryCollision territory) => this.territory = territory;

    public int Built { get; private set; }
    public int Requested { get; private set; }
    public double TotalBuildMs { get; private set; }
    public double MaxBuildMs { get; private set; }
    public int MaxNodes { get; private set; }
    public int Discarded { get; private set; }
    public int Ready { get { lock (sync) return tiles.Values.Count(e => e.Graphs.Count > 0); } }
    /// <summary>True while any flood is being built.</summary>
    public bool Building { get { lock (sync) return tiles.Values.Any(e => e.Building); } }
    /// <summary>Floods started because the tile's graphs did not contain the requester (observation).</summary>
    public int ExtraSeeds { get; private set; }

    public static (int, int) Tile(Vector3 p) => ((int)MathF.Floor(p.X / TileSize), (int)MathF.Floor(p.Z / TileSize));

    /// <summary>
    /// The graph of the tile containing <paramref name="from"/> that contains the requester; while none does, a flood from the
    /// requester is started (bounded: one build at a time per tile, <see cref="MaxSeedsPerTile"/>, no second seed within
    /// <see cref="SameSeedMeters"/> of an earlier one, the discard backoff) and the tile's largest graph (or null) is returned.
    /// </summary>
    public PcbDerivedWalkGraph? For(Vector3 from)
    {
        var key = Tile(from);
        lock (sync)
        {
            if (tiles.TryGetValue(key, out var entry))
            {
                entry.LastUse = ++clock;
                foreach (var g in entry.Graphs) if (Contains(g, from)) return g;
                if (entry.Building || clock < entry.RetryAt || entry.Seeds.Count >= MaxSeedsPerTile ||
                    entry.Seeds.Any(s => Vector3.DistanceSquared(s, from) < SameSeedMeters * SameSeedMeters)) return entry.Graph;
                entry.Building = true; // a discarded seed is retried, or the requester is outside every graph of the tile
                if (entry.Graphs.Count > 0) ExtraSeeds++;
            }
            else
            {
                entry = new Entry { LastUse = ++clock, Building = true };
                tiles[key] = entry;
            }
            Requested++;
            entry.Seeds.Add(from);
            var anchor = from + new Vector3(0, 0.5f, 0);
            _ = Task.Run(() => Build(key, entry, from, anchor));
            return entry.Graph;
        }
    }

    /// <summary>Start (or keep) the graph of a tile without waiting (for example where a monster becomes active).</summary>
    public void Prewarm(Vector3 at) => For(at);

    /// <summary>Block until every requested build has finished (checks and measurements).</summary>
    public void WaitIdle(TimeSpan timeout)
    {
        var until = DateTime.UtcNow + timeout;
        while (DateTime.UtcNow < until)
        {
            lock (sync) if (tiles.Values.All(e => !e.Building)) return;
            Thread.Sleep(5);
        }
    }

    private void Build((int, int) key, Entry entry, Vector3 seed, Vector3 anchor)
    {
        worker.Wait();
        try
        {
            var watch = System.Diagnostics.Stopwatch.StartNew();
            var workers = Environment.GetEnvironmentVariable("OF_PARALLEL_WALK_GRAPH") == "1" ? 4 : 1;
            var graph = PcbDerivedWalkGraph.Flood(territory.Mover, [anchor], out _, maxRadius: Radius, workers: workers);
            var ms = watch.Elapsed.TotalMilliseconds;
            lock (sync)
            {
                entry.Building = false;
                Built++; TotalBuildMs += ms; MaxBuildMs = Math.Max(MaxBuildMs, ms); MaxNodes = Math.Max(MaxNodes, graph.NodeCount);
                // A discarded seed does not count toward the cap or block a later requester nearby (re-seeded after the backoff).
                if (graph.NodeCount < MinNodes) { Discarded++; entry.Seeds.Remove(seed); entry.RetryAt = clock + RetryRequests; return; }
                entry.Graphs.Add(graph);
                while (tiles.Count > Capacity)
                {
                    var oldest = tiles.Where(pair => !pair.Value.Building).OrderBy(pair => pair.Value.LastUse).Select(pair => pair.Key).FirstOrDefault();
                    if (oldest == key || !tiles.Remove(oldest)) break;
                }
            }
        }
        catch
        {
            lock (sync) { entry.Building = false; entry.Seeds.Remove(seed); }
        }
        finally { worker.Release(); }
    }
}
